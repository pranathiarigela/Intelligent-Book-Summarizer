import io

def test_txt_upload(client):
    client.post("/register", json={
        "username": "u",
        "email": "u@test.com",
        "password": "123"
    })
    client.post("/login", json={
        "email": "u@test.com",
        "password": "123"
    })

    data = {
        "file": (io.BytesIO(b"This is a test document. " * 20), "test.txt")
    }

    res = client.post("/upload/file", data=data, content_type="multipart/form-data")
    assert res.status_code == 200
