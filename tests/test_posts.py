import pytest

from database import comments_collections


async def test_create_post_success(authenticated_client):
    client, author_data = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={
            "title": "title: post creation test",
            "content": "content: post creation test"
        }
    )
    assert post_response.json()["title"] == "title: post creation test"
    assert post_response.json()["author_id"] == author_data["id"]

async def test_create_post_without_auth(client):

    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )

    assert post_response.status_code == 401

async def test_get_posts_list(authenticated_client):
    client, _ = authenticated_client

    await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    await client.post(
            "/posts/",
            json={"title": "title 2", "content": "content 2"}
        )
    await client.post(
            "/posts/",
            json={"title": "title 3", "content": "content 3"}
        )

    posts_response = await client.get("/posts/")
    posts_list = posts_response.json()
    assert posts_response.status_code == 200
    assert len(posts_list) == 3
    titles = [post["title"] for post in posts_response.json()]

    assert "title 1" in titles
    assert "title 2" in titles
    assert "title 3" in titles

async def test_get_posts_pagination(authenticated_client):
    client, _ = authenticated_client
    ALL_POSTS = 5
    for i in range(ALL_POSTS):
        await client.post("/posts/", json={"title": f"title {i + 1}", "content": f"content {i + 1}"})
    
    response = await client.get("/posts/?skip=2&limit=2")
    titles = [post["title"] for post in response.json()]
    assert titles == ["title 3", "title 2"]


async def test_get_posts_pagination_limit_exceeds_remaining(authenticated_client):
    client, _ = authenticated_client
    ALL_POSTS = 15
    for i in range(ALL_POSTS):
        await client.post("/posts/", json={"title": f"title {i + 1}", "content": f"content {i + 1}"})
    
    response = await client.get("/posts/?skip=5&limit=13")
    posts_list = response.json()
    
    
    assert len(posts_list) == 10

async def test_get_posts_filtered_by_tag(authenticated_client):
    client, _ = authenticated_client
    PYTHON_POSTS = 3
    JAVA_POSTS = 4
    BOTH_POSTS = 2

    for i in range(PYTHON_POSTS):
        await client.post(
            "/posts/",
            json={"title": f"title {i + 1}", "content": f"content {i + 1}", "tags": ["python"]}
        )

    for i in range(JAVA_POSTS):
        await client.post(
            "/posts/",
            json={"title": f"title {i + 1}", "content": f"content {i + 1}", "tags": ["java"]}
        )

    for i in range(BOTH_POSTS):
        await client.post(
            "/posts/",
            json={"title": f"title {i + 1}", "content": f"content {i + 1}", "tags": ["python", "java"]}
        )

    python_responses = await client.get("/posts/?tag=python")
    java_responses = await client.get("/posts/?tag=java")
    both_responses = await client.get("/posts/?tag=java, python")

    assert len(python_responses.json()) == PYTHON_POSTS + BOTH_POSTS
    assert len(java_responses.json()) == JAVA_POSTS + BOTH_POSTS
    assert len(both_responses.json()) == BOTH_POSTS 

async def test_get_post_not_found(client):
    post_response = await client.get("/posts/fakeid")

    assert post_response.status_code == 404

async def test_update_post_success(authenticated_client):
    client, _ = authenticated_client

    post_create_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    post_id = post_create_response.json()["id"]

    post_update_response = await client.patch(
        f"/posts/{post_id}",
        json={"title": "title changed"}
    )

    assert post_update_response.status_code == 200
    assert post_update_response.json()["title"] == "title changed"

async def test_update_post_forbidden(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 2"}
    )
    post_id = post_response.json()["id"]
    author_create_response = await client.post(
        "/authors/",
        json={"name": "test", "email": "sina@test.com", "password": "12345"}
    )
    second_author_email = author_create_response.json()["email"]
    author_login_response = await client.post(
        "/authors/token",
        data={"username": second_author_email, "password": "12345"}
    )

    token = author_login_response.json()["access_token"]

    client.headers["Authorization"] = f"Bearer {token}"

    post_update_response = await client.patch(
        f"/posts/{post_id}",
        json={"title": "title changed"}
    )

    assert post_update_response.status_code == 403


async def test_update_post_partial(authenticated_client):
    client, _ = authenticated_client

    post_response = await client.post(
        "/posts/",
        json={"title": "title unchanged", "content": "content unchanged"}
    )
    post_id = post_response.json()["id"]

    post_update_response = await client.patch(
        f"/posts/{post_id}",
        json={"title": "title changed"}
    )
    assert post_update_response.status_code == 200
    assert post_update_response.json()["title"] == "title changed"
    assert post_update_response.json()["content"] == "content unchanged"

@pytest.mark.parametrize("field", ["title", "content"])
async def test_update_posts_string_field_null(authenticated_client, field):
    client, _ = authenticated_client

    post_response = await client.post(
        "/posts/",
        json={"title": "title unchanged", "content": "content unchanged"}
    )

    post_id = post_response.json()["id"]

    post_update_response = await client.patch(
        f"/posts/{post_id}",
        json={field : None}
    )

    assert post_update_response.status_code == 422

async def test_update_post_tags_null(authenticated_client):
    client, _ = authenticated_client

    post_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    post_id = post_response.json()["id"]

    post_update_response = await client.patch(
        f"/posts/{post_id}",
        json = {"tags": None}
    )

    assert post_update_response.json()["tags"] == []

async def test_update_post_not_found(client):
    update_response = await client.patch(
        "/posts/fakeid",
        json={"title": "changed"}
    )

    assert update_response.status_code == 404

async def test_delete_post_success(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    post_id = post_response.json()["id"]

    delete_post_response = await client.delete(
        f"/posts/{post_id}"
    )
    assert delete_post_response.status_code == 204

async def test_delete_post_not_found(client):
    delete_post_response = await client.delete(
        "/posts/t"
    )

    assert delete_post_response.status_code == 404

async def test_delete_post_forbidden(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    post_id = post_response.json()["id"]
    second_author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "test@test.com", "password": "12345"}
    )
    second_author_email = second_author_response.json()["email"]
    second_login_response = await client.post(
        "/authors/token",
        data={"username": second_author_email, "password": "12345"}
    )
    token = second_login_response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"

    delete_post_response = await client.delete(
        f"/posts/{post_id}"
    )

    assert delete_post_response.status_code == 403


async def test_delete_post_comments(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title 1", "content": "content 1"}
    )
    post_id = post_response.json()["id"]
    for i in range (4):
        await client.post(
            f"/posts/{post_id}/comments",
            json={"content": "comment content"}
        )
    comments = await client.get(f"/posts/{post_id}/comments")
    assert len(comments.json()) == 4
    count = await comments_collections.count_documents({"post_id": post_id})
    assert count == 4
    delete_response = await client.delete(
        f"/posts/{post_id}"
    )
    count = await comments_collections.count_documents({"post_id": post_id})
    
    assert delete_response.status_code == 204
    assert count == 0 