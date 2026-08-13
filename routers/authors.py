import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from database import authors_collections, posts_collections
from dependencies import get_author_or_404, get_paginations
from schemas.author import AuthorCreate, AuthorOut, AuthorUpdate

router = APIRouter(
    prefix="/authors",
    tags=["authors"],
    responses={404: {"description": "author not found"}, 400: {"description": "(author) bad request"}}
)

@router.post("/", response_model=AuthorOut, status_code=status.HTTP_201_CREATED)
async def create_author(author: AuthorCreate):
    author_found = await authors_collections.find_one({"email": author.email})
    if author_found:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    author_data = author.model_dump()
    author_data["id"] = str(uuid.uuid4())
    await authors_collections.insert_one(author_data)
    author_data.pop("_id", None)
    return author_data

@router.get("/", response_model=list[AuthorOut])
async def get_authors(skip_limit: Annotated[dict, Depends(get_paginations)]):
    skip = skip_limit["skip"]
    limit = skip_limit["limit"]
    authors_list = await authors_collections.find({}).skip(skip).limit(limit).to_list(length=limit)
    for author in authors_list:
        author.pop("_id", None)
    return authors_list


@router.get("/stats")
async def get_authors_with_post_and_comment_counts(
        skip_limit: Annotated[dict, Depends(get_paginations)]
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



@router.get("/{author_id}", response_model=AuthorOut)
async def get_a_author(
    author_id: str,
    author_found: Annotated[dict, Depends(get_author_or_404)]
):
    return author_found



@router.patch("/{author_id}", response_model=AuthorOut)
async def update_author(
    author_id: str,
    author: AuthorUpdate,
    stored_author_data: Annotated[dict, Depends(get_author_or_404)]
):
    author_data_update = author.model_dump(exclude_unset=True)
    author_data_update["updated_at"] = datetime.now(UTC)
    await authors_collections.update_one(
        {"id": author_id},
        {"$set": author_data_update}
    )
    updated_author_data = await authors_collections.find_one({"id": author_id})
    if updated_author_data is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="author not found")
    updated_author_data.pop("_id", None)
    return updated_author_data


@router.delete("/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_author(
    author_id: str,
    author_data: Annotated[dict, Depends(get_author_or_404)]
):
    author_has_posts = await posts_collections.find_one({"author_id": author_id})

    if author_has_posts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="cannot delete an author with existing posts")
    await authors_collections.delete_one({"id": author_id})