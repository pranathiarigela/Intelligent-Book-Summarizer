def test_register_and_login(client):
    res = client.post("/register", json={
        "username": "test",
        "email": "test@test.com",
        "password": "password123"
    })
    assert res.status_code == 200

    res = client.post("/login", json={
        "email": "test@test.com",
        "password": "password123"
    })
    assert res.status_code == 200
    assert res.json["role"] == "user"
