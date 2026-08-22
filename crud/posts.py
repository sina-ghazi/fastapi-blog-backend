import uuid
from datetime import UTC, datetime

from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import ReturnDocument

from exceptions import AuthorHasPostsError, PostNotFoundError
from schemas.post import PostCreate, PostUpdate


async def get_post(posts_collections: AsyncIOMotorCollection, post_id: str) -> dict:
    result = await posts_collections.find_one({"id": post_id})
    if not result:
        raise PostNotFoundError()
    result.pop("_id", None)
    return result

async def check_author_has_no_posts(posts_collection: AsyncIOMotorCollection, author_id: str):
    result = await posts_collection.find_one({"author_id": author_id})
    if result:
        raise AuthorHasPostsError()
    

async def post_find_one_update(post_collections: AsyncIOMotorCollection, post_data: dict, post_id: str) -> dict:
    post_data["updated_at"] = datetime.now(UTC)
    result = await post_collections.find_one_and_update(
        {"id": post_id},
        {"$set": post_data},
        return_document=ReturnDocument.AFTER
    )
    if not result:
        raise PostNotFoundError()
    result.pop("_id", None)
    return result
async def create_post(posts_collections: AsyncIOMotorCollection, post: PostCreate, author_id: str):
    post_data = post.model_dump()
    post_data["created_at"] = datetime.now(UTC)
    post_data["id"] = str(uuid.uuid4())
    post_data["author_id"] = author_id

    tag_list = []
    if post_data.get("tags"):
        tag_list = [t.strip() for t in post_data["tags"] if t.strip()]
    post_data["tags"] = tag_list

    await posts_collections.insert_one(post_data)
    post_data.pop("_id", None)
    return post_data

async def get_posts_list(
        posts_collections: AsyncIOMotorCollection, 
        skip: int,
        limit: int,
        author_id: str | None = None,
        tag : str | None = None
):
    query = {}
    if tag:
        tag_list = [t.strip() for t in tag.split(",") if t.strip()]
        if tag_list:
            query["tags"] = {"$all": tag_list}

    if author_id:
        query["author_id"] = author_id

    posts_cursor = posts_collections.find(query).sort("created_at", -1).skip(skip).limit(limit)
    posts_list = await posts_cursor.to_list(length=limit)
    for post in posts_list:
        post.pop("_id", None)

    return posts_list

async def get_posts_with_authors(posts_collections: AsyncIOMotorCollection, skip: int, limit: int):
    pipeline = [
        {
            "$lookup": {
                "from": "authors",
                "localField": "author_id",
                "foreignField": "id",
                "as": "author_info"
            }
        },
        {
            "$unwind": {
                "path": "$author_info",
                "preserveNullAndEmptyArrays": True
            }
        },
        {
            "$skip": skip
        },
        {
            "$limit": limit
        },
        
        {
            "$project": {
                "_id": 0,
                "author_info.password": 0,
                "author_info._id": 0
            }
        }
    ]
    cursor = posts_collections.aggregate(pipeline)
    posts_list = await cursor.to_list(length=limit)
    return posts_list

async def update_post(posts_collections: AsyncIOMotorCollection, post: PostUpdate, post_id: str):
    post_data = post.model_dump(exclude_unset=True)
    post_data["updated_at"] = datetime.now(UTC)
    if "tags" in post_data:
        tags = post_data["tags"]
        tag_list = [t.strip() for t in tags if t.strip()] if tags else []
        post_data["tags"] = tag_list

    result = await post_find_one_update(posts_collections, post_data, post_id)

    return result

async def delete_post(post_collections: AsyncIOMotorCollection, post_id) -> None:
    result = await post_collections.find_one_and_delete({"id": post_id})
    if not result:
        raise PostNotFoundError()
    result.pop("_id", None)