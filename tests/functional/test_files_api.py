import pytest
from fastapi.testclient import TestClient
from src.storage_service import app

client = TestClient(app)

#upload
def test_upload_valid_file():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)
    response = client.post("/files", files={"file": ("file.txt", file_data)})

    assert response.status_code == 201
    assert "file_id" in response.json()


def test_upload_exactly_1mb():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    response = client.post("/files", files={"file": ("file.txt", file_data)})

    assert response.status_code == 201


def test_upload_small_file():
    data = []
    for _ in range(1024 * 1024-1):
        data.append(b"a")
    file_data = b"".join(data)

    response = client.post("/files", files={"file": ("small.txt", file_data)})

    assert response.status_code == 400


def test_upload_without_file():
    response = client.post("/files")

    assert response.status_code == 422

#download
def test_download_existing_file():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    response = client.get(f"/files/{file_id}")

    assert response.status_code == 200


def test_download_invalid_file():
    response = client.get("/files/invalid-id")

    assert response.status_code == 404


#metadata

def test_get_metadata_existing_file():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    response = client.get(f"/files/{file_id}/metadata")

    assert response.status_code == 200
    assert response.json()["file_id"] == file_id


def test_get_metadata_invalid_file():
    response = client.get("/files/invalid-id/metadata")

    assert response.status_code == 404


#delete

def test_delete_existing_file():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"a" * (1024 * 1024)

    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    response = client.delete(f"/files/{file_id}")

    assert response.status_code == 204


def test_delete_invalid_file():
    response = client.delete("/files/invalid-id")

    assert response.status_code == 404


def test_delete_then_download():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    client.delete(f"/files/{file_id}")

    response = client.get(f"/files/{file_id}")

    assert response.status_code == 404