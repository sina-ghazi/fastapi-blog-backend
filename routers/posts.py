import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from database import authors_collections, comments_collections, posts_collections
from dependencies import get_paginations, get_post_or_404
from schemas.post import PostCreate, PostOut, PostUpdate

router = APIRouter(
            prefix="/posts",
            tags=["posts"],
            responses={404: {"description": "post not found"}, 400: {"description": "(post) bad request"}}
)

@router.post("/", response_model=PostOut, status_code=status.HTTP_201_CREATED)
async def create_new_post(post: PostCreate):
    author_exists = await authors_collections.find_one({"id": post.author_id})
    if not author_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Author not found")
    post_dict = post.model_dump()
    post_dict["id"] = str(uuid.uuid4())
    post_dict["created_at"] = datetime.now(UTC)
    post_dict["tags"] = list(post_dict["tags"])
    await posts_collections.insert_one(post_dict)
    post_dict.pop("_id", None)
    return post_dict

@router.get("/", response_model=list[PostOut])
async def get_posts(skip_limit : Annotated[dict, Depends(get_paginations)], tag: str | None = None, author_id: str | None = None):
    query: dict = {}
    if tag:
        query["tags"] = tag
    if author_id:
        query["author_id"] = author_id
    skip: int = skip_limit["skip"]
    limit: int = skip_limit["limit"]
    found_posts = await posts_collections.find(query).skip(skip).limit(limit).to_list(length=limit)
    for post in found_posts:
        post.pop("_id", None)
    return found_posts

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
    stored_post: Annotated[dict, Depends(get_post_or_404)]
):
    post_update_data = post.model_dump(exclude_unset=True)
    post_update_data["updated_at"] = datetime.now(UTC)
    await posts_collections.update_one(
        {"id": post_id},
        {"$set": post_update_data}
    )
    updated_post = await posts_collections.find_one({"id": post_id})
    if updated_post is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="post not found")
    updated_post.pop("_id", None)
    return updated_post

@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: str,
    target_post: Annotated[dict, Depends(get_post_or_404)]
):
    comment_ids = [comment["id"] for comment in target_post["comments"]]
    if comment_ids:
        await comments_collections.delete_many({"id": {"$in": comment_ids}})
    
    await posts_collections.delete_one({"id": post_id})
