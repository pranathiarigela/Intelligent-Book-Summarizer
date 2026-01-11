def test_summarize_flow(client):
    client.post("/register", json={
        "username": "s",
        "email": "s@test.com",
        "password": "123"
    })
    client.post("/login", json={
        "email": "s@test.com",
        "password": "123"
    })

    # Upload first
    import io
    client.post("/upload/file", data={
        "file": (io.BytesIO(b"Very long text for summarization." * 50), "book.txt")
    }, content_type="multipart/form-data")

    res = client.post("/books/1/summarize", json={
        "length": "short",
        "type": "paragraph",
        "level": "concise"
    })

    assert res.status_code == 200
    assert "summary" in res.json
