import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument

from dependencies import (
    CommentsCollection,
    PostsCollection,
    get_current_author,
    get_paginations,
    get_post_or_404,
)
from schemas.post import PostCreate, PostOut, PostUpdate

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
    post_dict = post.model_dump()
    post_dict["id"] = str(uuid.uuid4())
    post_dict["created_at"] = datetime.now(UTC)
    tag_list = []
    if post_dict.get("tags"):
        tag_list = [t.strip() for t in post_dict["tags"] if t.strip()]
        
    post_dict["tags"] = tag_list
    post_dict["author_id"] = author["id"]
    await posts_collections.insert_one(post_dict)
    post_dict.pop("_id", None)
    return post_dict

@router.get("/", response_model=list[PostOut])
async def get_posts(
    skip_limit : Annotated[dict, Depends(get_paginations)],
    posts_collections: PostsCollection,
    tag: str | None = None, 
    author_id: str | None = None
    ):
    query: dict = {}
    
    if tag:
        tag_list = [t.strip() for t in tag.split(",") if t.strip()]
        if tag_list:
            query["tags"] = {"$all": tag_list}
    if author_id:
        query["author_id"] = author_id
    skip: int = skip_limit["skip"]
    limit: int = skip_limit["limit"]
    found_posts = await posts_collections.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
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
    stored_post: Annotated[dict, Depends(get_post_or_404)],
    author: Annotated[dict, Depends(get_current_author)],
    posts_collections: PostsCollection
):
    if stored_post["author_id"] != author["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
        
    post_update_data = post.model_dump(exclude_unset=True)
    if "tags" in post_update_data:
        tags = post_update_data["tags"]
        tag_list = [t.strip() for t in tags if t.strip()] if tags else []
        post_update_data["tags"] = tag_list

    post_update_data["updated_at"] = datetime.now(UTC)
    updated_post = await posts_collections.find_one_and_update(
        {"id": post_id},
        {"$set": post_update_data},
        return_document=ReturnDocument.AFTER
    )
    
    if updated_post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="post not found")
    updated_post.pop("_id", None)
    return updated_post

@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: str,
    target_post: Annotated[dict, Depends(get_post_or_404)],
    author: Annotated[dict, Depends(get_current_author)],
    comments_collections: CommentsCollection,
    posts_collections: PostsCollection
):
    if target_post["author_id"] != author["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    await comments_collections.delete_many({"post_id": target_post["id"]})
    
    await posts_collections.delete_one({"id": post_id})
