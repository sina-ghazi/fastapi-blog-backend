from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

MONGO_URL = settings.mongo_url

client = AsyncIOMotorClient(MONGO_URL)

db = client[settings.db_name]

authors_collections = db["authors"]
comments_collections = db["comments"]
posts_collections = db["posts"]

def get_authors_collection():
    return authors_collections

def get_comments_collection():
    return comments_collections

def get_posts_collection():
    return posts_collections