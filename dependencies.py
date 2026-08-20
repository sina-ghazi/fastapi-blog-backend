from typing import Annotated

from fastapi import Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorCollection

from auth import oauth2_scheme, verify_access_token
from crud.authors import get_author_by_id
from crud.posts import get_post
from database import (
    get_authors_collection,
    get_comments_collection,
    get_posts_collection,
)
from exceptions import PostNotFoundError

AuthorsCollection = Annotated[AsyncIOMotorCollection, Depends(get_authors_collection)]
CommentsCollection = Annotated[AsyncIOMotorCollection, Depends(get_comments_collection)]
PostsCollection = Annotated[AsyncIOMotorCollection, Depends(get_posts_collection)]

async def get_post_or_404(
        post_id: str,
        posts_collections: PostsCollection
) -> dict:
    try:
        post_found = await get_post(posts_collections, post_id)
    except PostNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=e.message)
    return post_found

async def get_author_or_404(
        author_id: str,
        authors_collections: AuthorsCollection
) -> dict:
    author_found = await get_author_by_id(authors_collections, author_id)
    if not author_found:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Author not found"
        )
    
    return author_found

async def get_current_author(
        token: Annotated[str, Depends(oauth2_scheme)],
        authors_collections: AuthorsCollection
) -> dict:
    author_id = verify_access_token(token)
    if not author_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="couldn't validate token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    author = await get_author_or_404(author_id, authors_collections)
    return author

async def get_comment_or_404(
        comment_id: str,
        comments_collections: CommentsCollection
) -> dict:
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
