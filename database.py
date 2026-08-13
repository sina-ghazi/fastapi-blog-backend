from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = "mongodb://localhost:27017"

client = AsyncIOMotorClient(MONGO_URL)

db = client["weblog_db"]

authors_collections = db["authors"]
comments_collections = db["comments"]
posts_collections = db["posts"]
