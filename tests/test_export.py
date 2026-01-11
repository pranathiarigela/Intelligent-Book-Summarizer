def test_export_summary(client):
    # must login first
    client.post("/register", json={
        "username": "u",
        "email": "u@test.com",
        "password": "123"
    })
    client.post("/login", json={
        "email": "u@test.com",
        "password": "123"
    })

    res = client.get("/summaries/1/export?format=txt")
    assert res.status_code in (200, 403)
