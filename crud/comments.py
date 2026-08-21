import uuid
from datetime import UTC, datetime

from motor.motor_asyncio import AsyncIOMotorCollection

from exceptions import CommentNotFoundError
from schemas.comment import CommentCreate


async def create_comment(comments_collections: AsyncIOMotorCollection, comment: CommentCreate, author: dict, post_id):
    comment_data = comment.model_dump()

    comment_data["author_name"] = author["name"]
    comment_data["author_id"] = author["id"]
    comment_data["created_at"] = datetime.now(UTC)
    comment_data["post_id"] = post_id
    comment_data["id"] = str(uuid.uuid4())

    await comments_collections.insert_one(comment_data)
    comment_data.pop("_id", None)

    return comment_data

async def get_comments_list(comments_collections: AsyncIOMotorCollection, skip, limit, post_id):
    comments_cursor = comments_collections.find({"post_id": post_id}).skip(skip).limit(limit)
    comments_list = await comments_cursor.to_list(length=limit)
    for c in comments_list:
        c.pop("_id", None)
    return comments_list

async def delete_comment(comments_collections: AsyncIOMotorCollection, comment_id) -> None:
    result = await comments_collections.find_one_and_delete({"id": comment_id})
    if not result:
        raise CommentNotFoundError()

async def delete_many_comments(comments_collections: AsyncIOMotorCollection, post_id) -> None:
    await comments_collections.delete_many({"post_id": post_id})