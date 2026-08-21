
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from crud.comments import create_comment as create_comment_crud
from crud.comments import delete_comment, get_comments_list
from crud.posts import get_post
from dependencies import (
    CommentsCollection,
    PostsCollection,
    get_comment_or_404,
    get_current_author,
    get_paginations,
    get_post_or_404,
)
from enums import Role
from exceptions import CommentNotFoundError, PostNotFoundError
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
    
    comment_data = await create_comment_crud(comments_collections, comment, author, post_id)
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
    comments = await get_comments_list(comments_collections, skip, limit, post_id)
    return comments

@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_a_comment(
    comment_id: str,
    posts_collections: PostsCollection,
    comments_collections: CommentsCollection,
    stored_comment: Annotated[dict, Depends(get_comment_or_404)],
    author: Annotated[dict, Depends(get_current_author)]
):
    try:
        post = await get_post(posts_collections, stored_comment["post_id"])
    except PostNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)

    if (author["id"] != stored_comment["author_id"]) and (author["id"] != post["author_id"]) and (author["role"] != Role.admin.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    try:
        await delete_comment(comments_collections, comment_id)
    except CommentNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
