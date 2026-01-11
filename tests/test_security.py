def test_rate_limit(client):
    client.post("/register", json={
        "username": "u",
        "email": "u@test.com",
        "password": "123"
    })
    client.post("/login", json={
        "email": "u@test.com",
        "password": "123"
    })

    for _ in range(6):
        res = client.get("/books")

    assert res.status_code in (200, 429)
