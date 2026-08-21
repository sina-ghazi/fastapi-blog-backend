import asyncio
import uuid

from auth import hash_password
from config import settings
from database import get_authors_collection
from enums import Role


async def create_first_admin():
    authors_collections = get_authors_collection()
    
    first_admin_existed = await authors_collections.find_one({"email": settings.first_superuser_email})
    await authors_collections.update_many({"role": {"$exists": False}}, {"$set": {"role": "author"}})
    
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


if __name__ == "__main__":
    asyncio.run(create_first_admin())