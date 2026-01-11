import io

def test_export_summary(client):
    # 1. Register & login
    client.post("/register", json={
        "username": "u",
        "email": "u@test.com",
        "password": "123"
    })
    client.post("/login", json={
        "email": "u@test.com",
        "password": "123"
    })

    # 2. Upload a book
    data = {
        "file": (io.BytesIO(b"This is a test document. " * 20), "test.txt")
    }
    upload_res = client.post(
        "/upload/file",
        data=data,
        content_type="multipart/form-data"
    )
    assert upload_res.status_code == 200

    # 3. Get uploaded book ID
    books_res = client.get("/books")
    books = books_res.get_json()["books"]
    book_id = books[0]["book_id"]

    # 4. Generate summary
    summarize_res = client.post(
        f"/books/{book_id}/summarize",
        json={
            "length": "medium",
            "type": "paragraph",
            "level": "concise"
        }
    )
    assert summarize_res.status_code == 200
    summary_id = summarize_res.get_json()["summary_id"]

    # 5. Export summary
    export_res = client.get(
        f"/summaries/{summary_id}/export?format=txt"
    )

    assert export_res.status_code == 200
