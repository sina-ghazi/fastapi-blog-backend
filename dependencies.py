from typing import Annotated

from fastapi import Depends, HTTPException, status

from auth import oauth2_scheme, verify_access_token
from database import authors_collections, comments_collections, posts_collections


async def get_post_or_404(post_id: str) -> dict:
    post_found = await posts_collections.find_one({"id": post_id})
    if not post_found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="post not found")
    post_found.pop("_id", None)
    return post_found

async def get_author_or_404(author_id: str) -> dict:
    author_found = await authors_collections.find_one({"id": author_id})
    if not author_found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="author not found")
    author_found.pop("_id", None)
    return author_found

async def get_current_author(token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    author_id = verify_access_token(token)
    if not author_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="couldn't validate token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    author = await get_author_or_404(author_id)
    return author

async def get_comment_or_404(comment_id: str) -> dict:
    comment_found = await comments_collections.find_one({"id": comment_id})
    if not comment_found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="comment not found")
    comment_found.pop("_id", None)
    return comment_found

def get_paginations(skip: int = 0, limit: int = 10):
    if skip > limit:
        skip = 0
        limit = 10
    if skip < 0 or limit < 0:
        skip = 0
        limit = 10
    if limit - skip > 100:
        limit = skip + 100
    return {"skip": skip, "limit": limit}
