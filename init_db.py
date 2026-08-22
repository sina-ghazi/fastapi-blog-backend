import asyncio
import uuid

from auth import hash_password
from config import settings
from database import (
    get_authors_collection,
    get_comments_collection,
    get_posts_collection,
)
from enums import Role


async def init_indices():
    authors_collection = get_authors_collection()
    posts_collection = get_posts_collection()
    comments_collection = get_comments_collection()

    await authors_collection.create_index("email", unique=True)
    await authors_collection.create_index("id", unique=True)

    await posts_collection.create_index("author_id")
    await posts_collection.create_index("id",unique=True)

    await comments_collection.create_index("post_id")
    await comments_collection.create_index("author_id")
    await comments_collection.create_index("id", unique=True)

async def create_first_admin():
    authors_collections = get_authors_collection()
    
    await authors_collections.update_many({"role": {"$exists": False}}, {"$set": {"role": "author"}})
    first_admin_existed = await authors_collections.find_one({"email": settings.first_superuser_email})
    
    if not first_admin_existed:
        first_admin_data = {
            "name": "SinaAdmin",
            "bio": None,
            "image_filename": None,
            "updated_at": None,
            "email": settings.first_superuser_email,
            "password": hash_password(settings.first_superuser_password.get_secret_value()),
            "id": str(uuid.uuid4()),
            "role": Role.admin.value
        }
        await authors_collections.insert_one(first_admin_data)

async def init_data():
    await init_indices()
    await create_first_admin()

if __name__ == "__main__":
    asyncio.run(init_data())