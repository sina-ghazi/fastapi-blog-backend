async def test_create_author(client):
    response = await client.post (
        "/authors/",
        json={
            "name": "Sina", "email": "sina@example.com", "password": "sina123"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Sina"

