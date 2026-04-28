def test_download_file(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    response = client.get(f"/files/{file_id}")

    assert response.status_code == 200
    data = response.json()

    assert data["filename"] == "test.txt"
    assert "content_type" in data
    assert "content" in data


def test_download_invalid_file(client):
    response = client.get("/files/invalid-file-id")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


def test_download_file_from_cold_tier(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 31}
    )
    client.post("/admin/tiering/run")

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 95}
    )
    client.post("/admin/tiering/run")

    response = client.get(f"/files/{file_id}")

    assert response.status_code == 200
    data = response.json()

    assert data["filename"] == "test.txt"
    assert "content" in data
