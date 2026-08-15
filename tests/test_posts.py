async def test_create_post(authenticated_client):
    post_response = await authenticated_client.post(
        "/posts/",
        json={
            "title": "title: post creation test",
            "content": "content: post creation test"
        }
    )
    assert post_response.json()["title"] == "title: post creation test"
    assert post_response.json()["author_id"] == authenticated_client["id"]