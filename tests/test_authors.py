import pytest


async def test_create_author(client):
    response = await client.post (
        "/authors/",
        json={
            "name": "Sina", "email": "sina@example.com", "password": "sina123"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Sina"
    assert response.json()["role"] == "author"


async def test_create_author_duplicate_email(client):

    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "test@example.com", "password": "1234"}
    )
    author_data = author_response.json()

    used_email = author_data["email"]

    author_response = await client.post(
        "/authors/",
        json={
            "name": "second_author", "email": used_email, "password": "second_author123"
        }
    )
    assert author_response.status_code == 400


@pytest.mark.parametrize("invalid_email", [
    "@wrongmail.com",
    "wrong.com",
    "wrong@mail",
    " ",
    ""
])
async def test_create_author_invalid_email(client, invalid_email):

    
    first_response = await client.post(
        "/authors/",
        json={
            "name": "test", "email": invalid_email, "password": "1234"
        }
    )
    

    assert first_response.status_code == 422
    


async def test_login(client):

    author_response = await client.post(
        "/authors/",
        json={
            "name": "sina", "email": "test@mail.com", "password": "sina123"
        }
    )
    login_response = await client.post(
        "/authors/token",
        data={"username": author_response.json()["email"], "password": "sina123"}
    )

    assert "access_token" in login_response.json()
    assert login_response.json()["access_token"] is not None
    assert login_response.json()["token_type"] == "bearer"


async def test_login_nonexisted_email(client):

    login_response = await client.post(
        "/authors/token",
        data={"username": "wrong@mail.com", "password": "sina123"}
    )

    assert login_response.status_code == 401

async def test_get_author_by_id(client):

    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "test@example.com", "password": "12345"}
    )
    author_id = author_response.json()["id"]

    get_response = await client.get(
        f"/authors/{author_id}"
    )

    assert get_response.status_code == 200

async def test_get_author_not_found(client):

    get_response = await client.get(
        "/authors/fake_id"
    )

    assert get_response.status_code == 404

async def test_get_authors_stats(client):
    author_a_response = await client.post(
        "/authors/",
        json={"name": "author_a", "email": "author_a@example.com", "password": "12345"}
    )
    author_a_id = author_a_response.json()["id"]
    login_a_response = await client.post(
        "/authors/token",
        data={"username": "author_a@example.com", "password": "12345"}
    )
    token_a = login_a_response.json()["access_token"]

    author_b_response = await client.post(
        "/authors/",
        json={"name": "author_b", "email": "author_b@example.com", "password": "12345"}
    )
    author_b_id = author_b_response.json()["id"]
    login_b_response = await client.post(
        "/authors/token",
        data={"username": "author_b@example.com", "password": "12345"}
    )
    token_b = login_b_response.json()["access_token"]

    post_a1_response = await client.post(
        "/posts/",
        json={"title": "a1", "content": "content a1"},
        headers={"Authorization": f"Bearer {token_a}"}
    )
    await client.post(
        "/posts/",
        json={"title": "a2", "content": "content a2"},
        headers={"Authorization": f"Bearer {token_a}"}
    )
    post_b1_response = await client.post(
        "/posts/",
        json={"title": "b1", "content": "content b1"},
        headers={"Authorization": f"Bearer {token_b}"}
    )

    post_a1_id = post_a1_response.json()["id"]
    post_b1_id = post_b1_response.json()["id"]

    for _ in range(3):
        await client.post(
            f"/posts/{post_a1_id}/comments",
            json={"content": "comment"},
            headers={"Authorization": f"Bearer {token_a}"}
        )

    await client.post(
        f"/posts/{post_b1_id}/comments",
        json={"content": "comment"},
        headers={"Authorization": f"Bearer {token_b}"}
    )

    stats_response = await client.get("/authors/stats")
    stats = stats_response.json()
    stats_by_id = {author["id"]: author for author in stats}

    assert stats_response.status_code == 200
    assert stats_by_id[author_a_id]["posts_count"] == 2
    assert stats_by_id[author_a_id]["comments_count"] == 3
    assert stats_by_id[author_b_id]["posts_count"] == 1
    assert stats_by_id[author_b_id]["comments_count"] == 1

    ids_in_order = [author["id"] for author in stats]
    assert ids_in_order.index(author_a_id) < ids_in_order.index(author_b_id)

async def test_get_authors_stats_no_posts(client):
    await client.post(
        "/authors/",
        json={"name": "author", "email": "author@example.com", "password": "12345"}
    )

    stats_response = await client.get("/authors/stats")
    stats = stats_response.json()
    author_stats = stats[0]

    assert author_stats["posts_count"] == 0
    assert author_stats["comments_count"] == 0

async def test_get_authors_stats_pagination(client):
    for i in range(3):
        await client.post(
            "/authors/",
            json={"name": f"author {i}", "email": f"author{i}@example.com", "password": "12345"}
        )

    stats_response = await client.get("/authors/stats?skip=1&limit=1")

    assert stats_response.status_code == 200
    assert len(stats_response.json()) == 1

async def test_get_authors_stats_no_auth_required(client):
    await client.post(
        "/authors/",
        json={"name": "author", "email": "author@example.com", "password": "12345"}
    )

    stats_response = await client.get("/authors/stats")

    assert stats_response.status_code == 200

async def test_update_author_success(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]
    author_update_response = await client.patch(
        f"/authors/{author_id}",
        json={"name": "changed"}
    )
    assert author_update_response.status_code == 200
    assert author_update_response.json()["name"] == "changed"

@pytest.mark.parametrize("field", ["name", "email"])
async def test_update_string_field_null(authenticated_client, field):
    client, author_data = authenticated_client
    author_id = author_data["id"]
    author_update_response = await client.patch(
        f"/authors/{author_id}",
        json={field: None}
    )
    assert author_update_response.status_code == 422
    

async def test_update_author_without_auth(client):

    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "test@example.com", "password": "12345"}
    )

    author_id = author_response.json()["id"]

    author_update_response = await client.patch(
        f"/authors/{author_id}",
        json={"name": "changed"}
    )

    assert author_update_response.status_code == 401

async def test_update_author_forbidden(authenticated_client):
    client, authenticated_author_data = authenticated_client
    first_author_id = authenticated_author_data["id"]

    second_author_response = await client.post(
        "/authors/",
        json={"name": "second author", "email": "secondemail@example.com", "password": "12345"}
    )
    second_author_email = second_author_response.json()["email"]
    second_author_login_response = await client.post(
        "/authors/token",
        data={"username": second_author_email, "password": "12345"}
    )

    second_author_token = second_author_login_response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {second_author_token}"

    first_author_update_response = await client.patch(
        f"/authors/{first_author_id}",
        json={"name": "first author changed"}
    )

    assert first_author_update_response.status_code == 403

async def test_update_author_duplicate_email(authenticated_client):
    client, author_data = authenticated_client

    first_author_id = author_data["id"]

    second_author_response = await client.post(
        "/authors/",
        json={"name": "second_author", "email": "secondemail@example.com", "password": "12345"}
    )
    second_author_email = second_author_response.json()["email"]

    first_author_update_response = await client.patch(
       f"/authors/{first_author_id}",
       json={"name": "first author changed", "email": second_author_email}
    )

    assert first_author_update_response.status_code == 400


async def test_delete_author_success(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]
    delete_author_response = await client.delete(
        f"/authors/{author_id}"
    )
    assert delete_author_response.status_code == 204

async def test_delete_author_with_posts(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]

    await client.post(
        "/posts/",
        json={"title": "title test", "content": "content test"}
    )

    delete_author_response = await client.delete(
        f"authors/{author_id}"
    )
    assert delete_author_response.status_code == 400

async def test_delete_author_without_auth(client):

    author_response = await client.post(
        "/authors/",
        json={"name": "sina", "email": "test@example.com", "password": "12345"}
    )
    author_id = author_response.json()["id"]

    delete_author_response = await client.delete(
        f"/authors/{author_id}"
    )
    assert delete_author_response.status_code == 401

async def test_upload_profile_pic(authenticated_client, create_image_bytes):
    client, author_data = authenticated_client

    author_id = author_data["id"]

    response = await client.patch(
        f"/authors/{author_id}/avatar",
        files={"file": ("test.jpg", create_image_bytes, "image/jpeg")}
    )

    assert response.status_code == 200
    assert response.json()["image_filename"] is not None
    assert response.json()["image_filename"].endswith(".jpg")

async def test_upload_profile_without_auth(client, create_image_bytes):

    response = await client.patch(
        "/authors/test/avatar",
        files={"file": ("test.jpg", create_image_bytes, "image/jpeg")}
    )

    assert response.status_code == 401


async def test_upload_profile_invalid_file(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]

    response = await client.patch(
        f"/authors/{author_id}/avatar",
        files={"file": ("test.jpg", b"just test bytes", "image/jpeg")}
    )
    
    assert response.status_code == 400


async def test_delete_profile_pic(authenticated_client, create_image_bytes):
    client, author_data = authenticated_client
    author_id = author_data["id"]

    await client.patch(
        f"/authors/{author_id}/avatar",
        files={"file": ("test.jpg", create_image_bytes, "image/jpeg")}
    )
    

    delete_response = await client.delete(
        f"/authors/{author_id}/avatar"
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["image_filename"] == None

async def test_delete_profile_without_auth(client, create_image_bytes):

    response = await client.delete(
        "/authors/test/avatar"
    )
    assert response.status_code == 401

async def test_delete_profile_forbidden(authenticated_client, create_image_bytes):
    client, author_data = authenticated_client
    author_a_id = author_data["id"]

    await client.patch(
        f"/authors/{author_a_id}/avatar",
        files={"file": ("test.jpg", create_image_bytes, "image/jpeg")}
    )

    author_b_response = await client.post(
        "/authors/",
        json={"name": "test", "email": "email@test.com", "password": "12345"}
    )
    b_email = author_b_response.json()["email"]
    login_b_response = await client.post(
        "/authors/token",
        data={"username": b_email, "password": "12345"}
    )
    token_b = login_b_response.json()["access_token"]

    delete_response = await client.delete(
        f"/authors/{author_a_id}/avatar",
        headers={"Authorization": f"Bearer {token_b}"}
    )

    assert delete_response.status_code == 403

async def test_large_file_upload(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]
    SIX_MB: int = 6 * 1024 * 1024
    LARGE_FILE = b"a" * SIX_MB


    response = await client.patch(
        f"/authors/{author_id}/avatar",
        files={"file": ("test.jpg", LARGE_FILE, "image/jpeg")}
    )

    assert response.status_code == 400
    assert "File too large" in response.json()["detail"]


async def test_change_password_success(authenticated_client):
    old_password = "sina123"
    new_password = "12345"
    client, author_data = authenticated_client
    author_email = author_data["email"]
    author_id = author_data["id"]

    change_password_response = await client.patch(
        f"authors/{author_id}/changepassword",
        json={
            "current_password": old_password,
            "new_password": new_password
        }
    )

    assert change_password_response.status_code == 200

    login_again_response = await client.post(
        "/authors/token",
        data={"username": author_email, "password": new_password}
    )

    assert login_again_response.status_code == 200

async def test_change_password_wrong_password(authenticated_client):
    client, author_data = authenticated_client
    author_id = author_data["id"]
    response = await client.patch(
        f"/authors/{author_id}/changepassword",
        json={
            "current_password": "wrongPassword",
            "new_password": "newPassword"
        }
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Wrong password"

async def test_change_password_without_auth(client):
    response = await client.patch(
        "/authors/id/changepassword",
        json={
            "current_password": "oldpassword",
            "new_password": "newPassword"
        }
    )
    assert response.status_code == 401


async def test_change_password_forbidden(authenticated_client):
    client, _ = authenticated_client
    author_response = await client.post(
        "/authors/",
        json={"name": "newAuthor", "email": "email@example.com", "password": "123"}
    )
    second_author_id = author_response.json()["id"]

    change_password_response = await client.patch(
        f"/authors/{second_author_id}/changepassword",
        json={
            "current_password": "123",
            "new_password": "12345"
        }
    )

    assert change_password_response.status_code == 403