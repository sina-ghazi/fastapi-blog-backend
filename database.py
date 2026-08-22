import redis.asyncio as redis
from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

MONGO_URL = settings.mongo_url

mongo_client = AsyncIOMotorClient(MONGO_URL)
db = mongo_client[settings.db_name]

REDIS_URL = settings.redis_url
redis_db = redis.from_url(REDIS_URL, decode_responses=True)



authors_collections = db["authors"]
comments_collections = db["comments"]
posts_collections = db["posts"]

def get_authors_collection():
    return authors_collections

def get_comments_collection():
    return comments_collections

def get_posts_collection():
    return posts_collections

def get_redis():
    return redis_db

async def close_dbs():
    mongo_client.close()
    await redis_db.close()

