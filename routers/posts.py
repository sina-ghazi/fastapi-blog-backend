
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from crud.comments import delete_many_comments
from crud.posts import create_post, get_posts_list
from crud.posts import delete_post as delete_post_crud
from crud.posts import get_posts_with_authors as get_posts_with_authors_crud
from crud.posts import update_post as update_post_crud
from dependencies import (
    CommentsCollection,
    GetRedis,
    PostsCollection,
    get_current_author,
    get_paginations,
    get_post_or_404,
)
from enums import Role
from exceptions import PostNotFoundError
from schemas.post import PostCreate, PostOut, PostUpdate
from utils.cache_manager import fetch_with_cache

router = APIRouter(
            prefix="/posts",
            tags=["posts"],
            responses={404: {"description": "post not found"}, 400: {"description": "(post) bad request"}}
)

@router.post("/", response_model=PostOut, status_code=status.HTTP_201_CREATED)
async def create_new_post(
    post: PostCreate,
    author: Annotated[dict, Depends(get_current_author)],
    posts_collections: PostsCollection
):
    post_data = await create_post(posts_collections, post, author["id"])
    return post_data

@router.get("/", response_model=list[PostOut])
async def get_posts(
    skip_limit : Annotated[dict, Depends(get_paginations)],
    posts_collections: PostsCollection,
    tag: str | None = None, 
    author_id: str | None = None
    ):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    found_posts = await get_posts_list(posts_collections, skip=skip, limit=limit, author_id= author_id, tag=tag)
    return found_posts

@router.get("/with-authors")
async def get_posts_with_authors_stats(
    skip_limit: Annotated[dict, Depends(get_paginations)],
    posts_collections: PostsCollection,
    redis: GetRedis
    ):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    cache_key = f"api:posts:stats:skip:{skip}:limit:{limit}"
    async def get_posts_db():
        found_posts = await get_posts_with_authors_crud(posts_collections, skip, limit)
        return found_posts
    result = await fetch_with_cache(redis, cache_key, get_posts_db)
    return result

@router.get("/{post_id}", response_model=PostOut)
async def get_a_post(
    post_id: str,
    post: Annotated[dict, Depends(get_post_or_404)]
):
    return post

@router.patch("/{post_id}", response_model=PostOut)
async def update_post(
    post_id: str,
    post: PostUpdate,
    stored_post: Annotated[dict, Depends(get_post_or_404)],
    author: Annotated[dict, Depends(get_current_author)],
    posts_collections: PostsCollection
):
    if stored_post["author_id"] != author["id"] and author["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    try:
        updated_post = await update_post_crud(posts_collections, post, post_id)
    except PostNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    
    return updated_post


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: str,
    target_post: Annotated[dict, Depends(get_post_or_404)],
    author: Annotated[dict, Depends(get_current_author)],
    comments_collections: CommentsCollection,
    posts_collections: PostsCollection
):
    if target_post["author_id"] != author["id"] and author["role"] != Role.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    await delete_many_comments(comments_collections, target_post["id"])
    
    try:
        await delete_post_crud(posts_collections, post_id)
    except PostNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)