import pytest
from fastapi.testclient import TestClient
from httpx import Response

from database import authors_db, comments_db, posts_db
from main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_db():
    authors_db.clear()
    comments_db.clear()
    posts_db.clear()
    yield
    authors_db.clear()
    comments_db.clear()
    posts_db.clear()

def test_create_author():
    response: Response = client.post(
        "/authors",
        json={"name": "Sina", "email": "sina@example.com", "bio": "test"}
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Sina"
    assert str(response.json()["id"])

def test_create_post_invalid_author():
    response: Response = client.post(
        "/posts",
        json={
            "title": "Just Testing",
            "content": "...Testing",
            "author_id": "test"
        }
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Author not found"

def test_create_and_get_post():
    author_res: Response = client.post(
        "/authors/",
        json={
            "name": "Sina",
            "email": "sina@example.com"
        }
    )

    response: Response = client.post(
        "/posts/",
        json={
            "title": "Testing",
            "content": "Testing content",
            "author_id": author_res.json()["id"]
        }
    )
    
    assert response.status_code == 201
    assert response.json()["title"] == "Testing"    

def test_invalid_email():
    response: Response = client.post(
        "/authors/",
        json={
            "name": "Dean",
            "email": "@wrongmail.com"
        }
    )
    assert response.status_code == 422

def test_update_posts():
    response_author: Response = client.post(
        "/authors/",
        json={
            "name": "Sam",
            "email": "test@example.com"
        }
    )
    response_post: Response = client.post(
        "/posts/",
        json={
            "title": "test title",
            "content": "content test",
            "author_id": response_author.json()["id"]
        }
    )

    response_update_post: Response = client.patch(
        f'/posts/{response_post.json()["id"]}',
        json={
            "title": "title changed"
        }
    )
    assert response_update_post.status_code == 200
    assert response_update_post.json()["title"] == "title changed"
    assert response_update_post.json()["content"] == "content test"