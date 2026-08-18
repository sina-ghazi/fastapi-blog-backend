import os
from io import BytesIO

from PIL import Image

os.environ["DB_NAME"] = "weblog_test_db"


import httpx
import pytest

from database import authors_collections, comments_collections, posts_collections
from main import app
from utils.image_utils import PROFILE_PICS_DIR


@pytest.fixture(autouse=True, scope="function")
async def clear_db():
    await authors_collections.delete_many({})
    await comments_collections.delete_many({})
    await posts_collections.delete_many({})
    yield
    async for author in authors_collections.find({"image_filename": {"$ne": None}}):
        filepath = PROFILE_PICS_DIR / author["image_filename"]
        if filepath.exists():
            filepath.unlink()

    await authors_collections.delete_many({})
    await comments_collections.delete_many({})
    await posts_collections.delete_many({})

@pytest.fixture()
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.fixture()
async def authenticated_client(client):
    author_response = await client.post(
        "/authors/",
        json={
            "name": "sina",
            "email": "sina@example.com",
            "password": "sina123"
        }
    )
    author_data = author_response.json()

    token_response = await client.post(
        "/authors/token",
        data={"username": "sina@example.com", "password": "sina123"}
    )
    access_token = token_response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {access_token}"
    yield client, author_data

@pytest.fixture()
async def create_image_bytes() -> bytes:
    img = Image.new("RGB", (100,100), color="red")

    buffer = BytesIO()
    img.save(buffer, format="JPEG")
    return buffer.getvalue()
