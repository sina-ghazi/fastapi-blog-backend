from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.security import OAuth2PasswordRequestForm
from PIL import UnidentifiedImageError
from pymongo.errors import DuplicateKeyError

from auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from config import settings
from crud.authors import (
    author_find_one_update,
    get_author_by_email,
    get_author_by_id,
    get_authors_list,
    get_authors_stats_list,
)
from crud.authors import create_author as create_author_crud
from crud.authors import delete_author as delete_author_crud
from crud.authors import delete_profile_pic as delete_pic_crud
from crud.authors import update_author as update_author_crud
from dependencies import (
    AuthorsCollection,
    GetRedis,
    PostsCollection,
    RateLimiter,
    get_author_or_404,
    get_current_author,
    get_paginations,
)
from enums import Role
from exceptions import (
    AuthorHasPostsError,
    AuthorNotFoundError,
    EmailAlreadyExistsError,
    SameEmailError,
)
from schemas.author import (
    AuthorCreate,
    AuthorPrivateOut,
    AuthorPublicOut,
    AuthorUpdate,
    ChangePassword,
)
from schemas.token import Token
from utils.cache_manager import fetch_with_cache
from utils.image_utils import delete_profile_image, process_profile_image
from utils.notif import send_password_change_notif

router = APIRouter(
    prefix="/authors",
    tags=["authors"],
    responses={404: {"description": "author not found"}, 400: {"description": "(author) bad request"}}
)


@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    authors_collections: AuthorsCollection
):
    
    author = await get_author_by_email(authors_collections, form_data.username)
    if not author or not verify_password(form_data.password, author["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    access_token = create_access_token(data={"sub": author["id"]})
    return {"access_token": access_token, "token_type": "bearer"}



@router.post("/", response_model=AuthorPrivateOut, status_code=status.HTTP_201_CREATED)
async def create_author(
    author: AuthorCreate,
    authors_collections: AuthorsCollection
):
    author_found = await get_author_by_email(authors_collections, author.email)
    if author_found:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    try:
        author_data = await create_author_crud(authors_collections, author)
    except DuplicateKeyError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered") from e
    return author_data

@router.get("/", response_model=list[AuthorPublicOut])
async def get_authors(
    skip_limit: Annotated[dict, Depends(get_paginations)],
    authors_collections: AuthorsCollection
):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    authors_list = await get_authors_list(authors_collections, skip, limit)

    return authors_list


@router.get("/stats", dependencies=[Depends(RateLimiter(max_requests=10, expire_seconds=60))])
async def get_authors_with_post_and_comment_counts(
        skip_limit: Annotated[dict, Depends(get_paginations)],
        authors_collections: AuthorsCollection,
        redis: GetRedis
):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    cache_key = f"api:authors:stats:skip:{skip}:limit:{limit}"
    
    async def get_authors_stats_db():
        result = await get_authors_stats_list(authors_collections, skip, limit)
        return result
    
    stats_result = await fetch_with_cache(redis, cache_key, get_authors_stats_db)
    return stats_result

@router.get("/{author_id}", response_model=AuthorPublicOut)
async def get_a_author(
    author_id: str,
    author_found: Annotated[dict, Depends(get_author_or_404)]
):
    return author_found



@router.patch("/{author_id}", response_model=AuthorPrivateOut)
async def update_author(
    author_id: str,
    author: AuthorUpdate,
    current_author: Annotated[dict, Depends(get_current_author)],
    authors_collections: AuthorsCollection
    
):
    if current_author["id"] != author_id and current_author["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access denied"
        )
    
    try:
        updated_author_data = await update_author_crud(
            authors_collections=authors_collections, author_update=author, author_id=author_id)
    except (SameEmailError, EmailAlreadyExistsError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail= e.message)

    except AuthorNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    
    return updated_author_data

@router.patch("/{author_id}/avatar", response_model=AuthorPrivateOut)
async def upload_profile_pic(
    author_id: str,
    file: UploadFile,
    current_author: Annotated[dict, Depends(get_current_author)],
    authors_collection: AuthorsCollection
):
    if author_id != current_author["id"] and current_author["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    contents = await file.read()

    if len(contents) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large, maximum size: {settings.max_upload_size_bytes // (1024*1024)} MB"
        )

    try:
        new_filename = await run_in_threadpool(process_profile_image, contents)
    except UnidentifiedImageError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file"
        ) from err
    
    
    target_author = await get_author_by_id(authors_collection, author_id)
    if not target_author:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Author not found")
    
    to_update = {"image_filename": new_filename}
    try:
        author_to_return = await author_find_one_update(authors_collection, to_update, author_id)
    except AuthorNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    
    old_filename = target_author.get("image_filename")
    if old_filename:
        await delete_pic_crud(old_filename)
    return author_to_return


@router.patch("/{author_id}/changepassword", response_model=AuthorPrivateOut)
async def change_password(
    author_id: str,
    author_data: Annotated[dict, Depends(get_current_author)],
    authors_collections: AuthorsCollection,
    change_password_data: ChangePassword,
    background_tasks: BackgroundTasks
):
    if author_id != author_data["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    current_plain_password = change_password_data.current_password.get_secret_value()
    current_hashed_password = author_data["password"]
    if not verify_password(current_plain_password, current_hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong password"
        )

    if current_plain_password == change_password_data.new_password.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password cannot be the same as current password"
        )
    
    new_hashed_password = hash_password(change_password_data.new_password.get_secret_value()) 
    background_tasks.add_task(
        send_password_change_notif,
        author_data["email"],
        author_data["name"]
    )
    to_update = {"password": new_hashed_password}
    try:
        author_to_return = await author_find_one_update(authors_collections, to_update, author_id)
    except AuthorNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    return author_to_return

@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_author(
    author_id: str,
    author_data: Annotated[dict, Depends(get_current_author)],
    posts_collections: PostsCollection,
    authors_collections: AuthorsCollection
):
    if author_data["id"] != author_id and author_data["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    

    old_filename = author_data.get("image_filename")
    try:
        await delete_author_crud(authors_collections=authors_collections, posts_collections=posts_collections,author_id=author_id)
    except AuthorHasPostsError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
    except AuthorNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    if old_filename:
        await run_in_threadpool(delete_profile_image, old_filename)

@router.delete("/{author_id}/avatar", response_model=AuthorPrivateOut)
async def delete_profile_pic(
    author_id: str,
    current_author: Annotated[dict, Depends(get_current_author)],
    authors_collections: AuthorsCollection
):
    if author_id != current_author["id"] and current_author["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    to_update = {"image_filename": None}
    try:
        author_to_return = await author_find_one_update(authors_collections, to_update, author_id)
    except AuthorNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    await delete_pic_crud(author_to_return["image_filename"])
    return author_to_return