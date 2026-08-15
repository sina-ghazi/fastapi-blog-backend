import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from dependencies import (
    CommentsCollection,
    PostsCollection,
    get_comment_or_404,
    get_current_author,
    get_paginations,
    get_post_or_404,
)
from schemas.comment import CommentCreate, CommentOut

router = APIRouter(
    tags=["comments"],
    responses={404: {"description": "Comment not found"}, 400: {"description": "(comment) bad request"}}
)

@router.post("/posts/{post_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
async def create_comment(
    post_id: str,
    stored_post: Annotated[dict, Depends(get_post_or_404)],
    author: Annotated[dict, Depends(get_current_author)],
    comments_collections: CommentsCollection,
    comment: CommentCreate
):
    
    comment_data = comment.model_dump()
    comment_data["author_name"] = author["name"]
    comment_data["author_id"] = author["id"]
    comment_data["created_at"] = datetime.now(UTC)
    comment_data["post_id"] = post_id
    comment_data["id"] = str(uuid.uuid4())
    
    await comments_collections.insert_one(comment_data)
    
    comment_data.pop("_id", None)
    return comment_data

@router.get("/posts/{post_id}/comments", response_model=list[CommentOut])
async def get_comments(
    post_id: str,
    stored_post: Annotated[dict, Depends(get_post_or_404)],
    comments_collections: CommentsCollection,
    skip_limit: Annotated[dict, Depends(get_paginations)]
):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    comments = await comments_collections.find({"post_id": post_id}).skip(skip).limit(limit).to_list(length=limit)
    for comment in comments:
        comment.pop("_id", None)
    return comments

@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_a_comment(
    comment_id: str,
    posts_collections: PostsCollection,
    comments_collections: CommentsCollection,
    stored_comment: Annotated[dict, Depends(get_comment_or_404)],
    author: Annotated[dict, Depends(get_current_author)]
):
    post = await get_post_or_404(stored_comment["post_id"], posts_collections)

    if (author["id"] != stored_comment["author_id"]) and (author["id"] != post["author_id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    await comments_collections.delete_one({"id": comment_id})
    
