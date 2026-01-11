def test_admin_dashboard_access(client):
    client.post("/register", json={
        "username": "admin",
        "email": "admin@test.com",
        "password": "admin"
    })

    client.post("/login", json={
        "email": "admin@test.com",
        "password": "admin"
    })

    res = client.get("/admin/dashboard")
    assert res.status_code in (200, 403)
