async def test_create_comment_success(authenticated_client):
    client, author_data = authenticated_client

    post_response = await client.post(
        "/posts/",
        json={
            "title": "title test",
            "content": "content test"
        }
    )
    post_id = post_response.json()["id"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={
            "content": "comment content test"
        }
    )

    assert comment_response.status_code == 201
    assert comment_response.json()["content"] == "comment content test"
    assert comment_response.json()["post_id"] == post_id
    assert comment_response.json()["author_id"] == author_data["id"]
    assert comment_response.json()["author_name"] == author_data["name"]

async def test_create_comment_without_auth(client):
    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "sina@example.com", "password": "sina123"}
    )
    login_response = await client.post(
        "/authors/token",
        data={"username": author_response.json()["email"], "password": "sina123"}
    )
    token = login_response.json()["access_token"]

    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"},
        headers={"Authorization": f"Bearer {token}"}
    )
    post_id = post_response.json()["id"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"}
    )

    assert comment_response.status_code == 401

async def test_create_comment_post_not_found(client):
    comment_response = await client.post(
        "/posts/fakeid/comments",
        json={"content": "comment content test"}
    )

    assert comment_response.status_code == 404

async def test_get_comments_list(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    for i in range(3):
        await client.post(
            f"/posts/{post_id}/comments",
            json={"content": f"comment {i + 1}"}
        )

    comments_response = await client.get(f"/posts/{post_id}/comments")
    comments_list = comments_response.json()

    assert comments_response.status_code == 200
    assert len(comments_list) == 3
    contents = [comment["content"] for comment in comments_list]
    assert "comment 1" in contents
    assert "comment 2" in contents
    assert "comment 3" in contents

async def test_get_comments_pagination(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    ALL_COMMENTS = 5
    for i in range(ALL_COMMENTS):
        await client.post(
            f"/posts/{post_id}/comments",
            json={"content": f"comment {i + 1}"}
        )

    response = await client.get(f"/posts/{post_id}/comments?skip=2&limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2

async def test_get_comments_post_not_found(client):
    comments_response = await client.get("/posts/fakeid/comments")

    assert comments_response.status_code == 404

async def test_get_comments_no_auth_required(client):
    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "sina@example.com", "password": "sina123"}
    )
    login_response = await client.post(
        "/authors/token",
        data={"username": author_response.json()["email"], "password": "sina123"}
    )
    token = login_response.json()["access_token"]

    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"},
        headers={"Authorization": f"Bearer {token}"}
    )
    post_id = post_response.json()["id"]

    comments_response = await client.get(f"/posts/{post_id}/comments")

    assert comments_response.status_code == 200

async def test_delete_comment_success(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"}
    )
    comment_id = comment_response.json()["id"]

    delete_response = await client.delete(f"/comments/{comment_id}")

    assert delete_response.status_code == 204

async def test_delete_comment_not_found(client):
    delete_response = await client.delete("/comments/fakeid")

    assert delete_response.status_code == 404

async def test_delete_comment_without_auth(client):
    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "sina@example.com", "password": "sina123"}
    )
    login_response = await client.post(
        "/authors/token",
        data={"username": author_response.json()["email"], "password": "sina123"}
    )
    token = login_response.json()["access_token"]

    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"},
        headers={"Authorization": f"Bearer {token}"}
    )
    post_id = post_response.json()["id"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"},
        headers={"Authorization": f"Bearer {token}"}
    )
    comment_id = comment_response.json()["id"]

    delete_response = await client.delete(f"/comments/{comment_id}")

    assert delete_response.status_code == 401

async def test_delete_comment_forbidden(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"}
    )
    comment_id = comment_response.json()["id"]

    third_author_response = await client.post(
        "/authors/",
        json={"name": "third", "email": "third@example.com", "password": "12345"}
    )
    third_login_response = await client.post(
        "/authors/token",
        data={"username": third_author_response.json()["email"], "password": "12345"}
    )
    third_token = third_login_response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {third_token}"

    delete_response = await client.delete(f"/comments/{comment_id}")

    assert delete_response.status_code == 403

async def test_delete_comment_by_post_author(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    commenter_response = await client.post(
        "/authors/",
        json={"name": "commenter", "email": "commenter@example.com", "password": "12345"}
    )
    commenter_login_response = await client.post(
        "/authors/token",
        data={"username": commenter_response.json()["email"], "password": "12345"}
    )
    commenter_token = commenter_login_response.json()["access_token"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"},
        headers={"Authorization": f"Bearer {commenter_token}"}
    )
    comment_id = comment_response.json()["id"]

    delete_response = await client.delete(f"/comments/{comment_id}")

    assert delete_response.status_code == 204

async def test_delete_comment_by_comment_author(authenticated_client):
    client, _ = authenticated_client
    post_response = await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )
    post_id = post_response.json()["id"]

    commenter_response = await client.post(
        "/authors/",
        json={"name": "commenter", "email": "commenter@example.com", "password": "12345"}
    )
    commenter_email = commenter_response.json()["email"]
    commenter_login_response = await client.post(
        "/authors/token",
        data={"username": commenter_email, "password": "12345"}
    )
    commenter_token = commenter_login_response.json()["access_token"]

    comment_response = await client.post(
        f"/posts/{post_id}/comments",
        json={"content": "comment content test"},
        headers={"Authorization": f"Bearer {commenter_token}"}
    )
    comment_id = comment_response.json()["id"]

    client.headers["Authorization"] = f"Bearer {commenter_token}"

    delete_response = await client.delete(f"/comments/{comment_id}")

    assert delete_response.status_code == 204
