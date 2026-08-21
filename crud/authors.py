import uuid
from datetime import UTC, datetime

from fastapi.concurrency import run_in_threadpool
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import ReturnDocument

from auth import hash_password
from crud.posts import check_author_has_no_posts
from enums import Role
from exceptions import (
    AuthorNotFoundError,
    EmailAlreadyExistsError,
    SameEmailError,
)
from schemas.author import AuthorCreate, AuthorUpdate
from utils.image_utils import delete_profile_image


async def get_author_by_email(authors_collections: AsyncIOMotorCollection, email: str) -> dict | None:
    result = await authors_collections.find_one({"email": email})
    return result

async def get_author_by_id(authors_collections: AsyncIOMotorCollection, id: str) -> dict | None:
    result = await authors_collections.find_one({"id": id})
    
    return result

async def author_find_one_update(authors_collections: AsyncIOMotorCollection, update_data: dict, author_id):
    update_data["updated_at"] = datetime.now(UTC)
    update_author = await authors_collections.find_one_and_update(
        {"id": author_id},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER
    )
    if not update_author:
        raise AuthorNotFoundError()
    update_author.pop("_id", None)
    return update_author

async def create_author(authors_collections: AsyncIOMotorCollection, author: AuthorCreate) :
    author_data = author.model_dump()
    author_data["email"] = author_data["email"].lower()
    plain_password = author_data["password"].get_secret_value()
    author_data["password"] = hash_password(plain_password)
    author_data["id"] = str(uuid.uuid4())
    author_data["role"] = Role.author.value

    await authors_collections.insert_one(author_data)
    author_data.pop("_id", None)
    return author_data

async def get_authors_list(authors_collections: AsyncIOMotorCollection, skip: int, limit: int):
    authors_list =  await authors_collections.find({}).skip(skip).limit(limit).to_list(length=limit)
    for author in authors_list:
        author.pop("_id", None)
    return authors_list


async def get_authors_stats_list(authors_collections: AsyncIOMotorCollection, skip: int, limit: int):
    pipline = [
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
                "localField": "id",
                "foreignField": "author_id",
                "as": "author_comments"
            }
        },
        {
            "$addFields": {
                "posts_count": {"$size": "$author_posts"},
                "comments_count": {"$size": "$author_comments"}
            }
        },
        {
            "$project": {
                "author_posts": 0,
                "author_comments": 0,
                "_id": 0,
                "password": 0,
                "email": 0
            }
        },
        {
            "$sort": {
                "posts_count": -1,
                "comments_count": -1
            }
        },
        {
            "$skip": skip
        },
        {
            "$limit": limit
        }
    ]
    cursor = authors_collections.aggregate(pipline)
    authors_list = await cursor.to_list(length=limit)
    return authors_list


async def update_author(*, authors_collections: AsyncIOMotorCollection, author_update: AuthorUpdate, author_id: str) -> dict:
    update_data = author_update.model_dump(exclude_unset=True)

    author_to_update = await get_author_by_id(authors_collections, author_id)
    if not author_to_update:
        raise AuthorNotFoundError()
    if "email" in update_data:
        email_update = update_data["email"].lower()
        if email_update == author_to_update["email"]:
            raise SameEmailError()
        email_exists = await get_author_by_email(authors_collections, email_update)
        if email_exists:
            raise EmailAlreadyExistsError()
    
    

    updated_author = await author_find_one_update(authors_collections, update_data, author_id)

    return updated_author


async def delete_author(
        *, authors_collections: AsyncIOMotorCollection, posts_collections: AsyncIOMotorCollection, author_id: str) -> None:
    
    await check_author_has_no_posts(posts_collections, author_id)
    deleted_author = await authors_collections.find_one_and_delete({"id": author_id})

    if not deleted_author:
        raise AuthorNotFoundError()
    old_filename = deleted_author.get("image_filename")
    if old_filename:
        await delete_profile_pic(old_filename)
    deleted_author.pop("_id", None)

async def delete_profile_pic(
        image_filename: str
) -> None:
    await run_in_threadpool(delete_profile_image, image_filename)
