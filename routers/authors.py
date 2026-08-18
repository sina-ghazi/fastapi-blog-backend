import uuid
from datetime import UTC, datetime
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
from pymongo import ReturnDocument

from auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from config import settings
from dependencies import (
    AuthorsCollection,
    PostsCollection,
    get_author_or_404,
    get_current_author,
    get_paginations,
)
from schemas.author import (
    AuthorCreate,
    AuthorPrivateOut,
    AuthorPublicOut,
    AuthorUpdate,
    ChangePassword,
)
from schemas.token import Token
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
    author = await authors_collections.find_one({"email": form_data.username.lower()})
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
    author_found = await authors_collections.find_one({"email": author.email})
    if author_found:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    author_data = author.model_dump()
    author_data["email"] = author_data["email"].lower()
    author_data["password"] = hash_password(author_data["password"].get_secret_value())
    author_data["id"] = str(uuid.uuid4())
    await authors_collections.insert_one(author_data)
    author_data.pop("_id", None)
    return author_data

@router.get("/", response_model=list[AuthorPublicOut])
async def get_authors(
    skip_limit: Annotated[dict, Depends(get_paginations)],
    authors_collections: AuthorsCollection
):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    authors_list = await authors_collections.find({}).skip(skip).limit(limit).to_list(length=limit)
    for author in authors_list:
        author.pop("_id", None)
    return authors_list


@router.get("/stats")
async def get_authors_with_post_and_comment_counts(
        skip_limit: Annotated[dict, Depends(get_paginations)],
        authors_collections: AuthorsCollection
):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    pipeline = [
        {
            "$lookup": {
                "from": "posts", 
                "localField": "id",
                "foreignField": "author_id",
                "as": "author_posts"
            }
        },
        {
            "$lookup": {
                "from": "comments",
                "localField": "author_posts.id",
                "foreignField": "post_id",
                "as": "author_comments"
            }
        },
        {
            "$addFields": {
                "total_posts": {"$size": "$author_posts"},
                "total_comments": {"$size": "$author_comments"}
            }
        },
        {
            "$project": {
                "author_posts": 0,
                "author_comments": 0,
                "_id": 0
            }
        },
        {
            "$sort": {
                "total_posts": -1,
                "total_comments": -1
            }
        },
        {
            "$skip": skip
        },
        {
            "$limit": limit
        }
    ]
    
    
    cursor = authors_collections.aggregate(pipeline)
    result = await cursor.to_list(length=limit)
    return result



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
    if current_author["id"] != author_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access denied"
            )
    
    author_data_update = author.model_dump(exclude_unset=True)
    author_data_update["updated_at"] = datetime.now(UTC)
    if "password" in author_data_update:
        author_data_update["password"] = hash_password(author_data_update["password"].get_secret_value())
    if "email" in author_data_update:
        author_data_update["email"] = author_data_update["email"].lower()
        if author_data_update["email"] != current_author["email"]:
            email_exists = await authors_collections.find_one({"email": author_data_update["email"]})
            if email_exists:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already taken")
            
    updated_author_data = await authors_collections.find_one_and_update(
        {"id": author_id},
        {"$set": author_data_update},
        return_document=ReturnDocument.AFTER
    )
    if not updated_author_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="author not found"
        )
    updated_author_data.pop("_id", None)
    return updated_author_data

@router.patch("/{author_id}/avatar", response_model=AuthorPrivateOut)
async def upload_profile_pic(
    author_id: str,
    file: UploadFile,
    current_author: Annotated[dict, Depends(get_current_author)],
    authors_collection: AuthorsCollection
):
    if author_id != current_author["id"]:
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

    old_filename = current_author.get("image_filename")

    if old_filename:
        await run_in_threadpool(delete_profile_image, old_filename)

    author_to_return = await authors_collection.find_one_and_update(
    {"id": author_id},
    {"$set": {"image_filename": new_filename, "updated_at": datetime.now(UTC)}},
    return_document=ReturnDocument.AFTER
    )

    author_to_return.pop("_id", None)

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
    current_plain_password = change_password_data.current_password
    current_hashed_password = author_data["password"]
    if not verify_password(current_plain_password, current_hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong password"
        )

    if current_plain_password == change_password_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password cannot be the same as current password"
        )
    
    new_hashed_password = hash_password(change_password_data.new_password) 
    background_tasks.add_task(
        send_password_change_notif,
        author_data["email"],
        author_data["name"]
    )
    author_to_return = await authors_collections.find_one_and_update(
        {"id": author_data["id"]},
        {"$set": {"password": new_hashed_password}},
        return_document=ReturnDocument.AFTER
    )
    author_to_return.pop("_id", None)
    return author_to_return

@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_author(
    author_id: str,
    author_data: Annotated[dict, Depends(get_current_author)],
    posts_collections: PostsCollection,
    authors_collections: AuthorsCollection
):
    if author_data["id"] != author_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    author_has_posts = await posts_collections.find_one({"author_id": author_id})

    if author_has_posts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="cannot delete an author with existing posts")

    old_filename = author_data.get("image_filename")
    await authors_collections.delete_one({"id": author_id})

    if old_filename:
        await run_in_threadpool(delete_profile_image, old_filename)

@router.delete("/{author_id}/avatar", response_model=AuthorPrivateOut)
async def delete_profile_pic(
    author_id: str,
    current_author: Annotated[dict, Depends(get_current_author)],
    authors_collections: AuthorsCollection
):
    if author_id != current_author["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    old_filename = current_author.get("image_filename")
    author_to_return = await authors_collections.find_one_and_update(
        {"id": author_id},
        {"$set": {"image_filename": None}},
        return_document=ReturnDocument.AFTER
    )

    if old_filename:
        await run_in_threadpool(delete_profile_image, old_filename)

    author_to_return.pop("_id", None)
    return author_to_return