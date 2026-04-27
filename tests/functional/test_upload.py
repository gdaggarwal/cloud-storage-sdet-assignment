import asyncio
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from src.storage_service import app, upload_file


class FakeLargeContent:
    def __init__(self, size):
        self.size = size

    def __len__(self):
        return self.size


class FakeUploadFile:
    def __init__(self, filename, size, content_type="application/octet-stream"):
        self.filename = filename
        self.content_type = content_type
        self.size = size

    async def read(self):
        return FakeLargeContent(self.size)


def test_upload_valid_file(client, sample_file):
    file_data = {"file": sample_file}

    response = client.post("/files", files=file_data)

    assert response.status_code == 201
    data = response.json()

    assert "file_id" in data
    assert data["filename"] == "test.txt"
    assert data["size"] == 2 * 1024 * 1024
    assert data["tier"] == "HOT"


def test_upload_minimum_size_file(client):
    file_data = {"file": ("min.txt", b"x" * (1024 * 1024))}

    response = client.post("/files", files=file_data)

    assert response.status_code == 201
    data = response.json()

    assert data["filename"] == "min.txt"
    assert data["size"] == 1024 * 1024
    assert data["tier"] == "HOT"

def test_upload_maximum_size_file(client):
    file_data = FakeUploadFile("max.bin", 10 * 1024 * 1024 * 1024)

    response = asyncio.run(upload_file(file=file_data))

    assert response.filename == "max.bin"
    assert response.size == 10 * 1024 * 1024 * 1024
    assert response.tier == "HOT"


def test_upload_small_file(client):
    file_data = {"file": ("small.txt", b"x" * (500 * 1024))}

    response = client.post("/files", files=file_data)

    assert response.status_code == 400
    assert response.json()["detail"] == "File size must be at least 1MB"

def test_upload_file_above_10mb(client):
    file_data = {"file": ("ten_point_one_mb.txt", b"x" * int(10.1 * 1024 * 1024))}

    response = client.post("/files", files=file_data)

    assert response.status_code == 201
    data = response.json()

    assert data["filename"] == "ten_point_one_mb.txt"
    assert data["size"] == int(10.1 * 1024 * 1024)
    assert data["tier"] == "HOT"


def test_upload_above_maximum_size_file(client):
    file_data = FakeUploadFile("too_large.bin", int(10.1 * 1024 * 1024 * 1024))

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(upload_file(file=file_data))

    assert exc_info.value.status_code == 400


def test_upload_duplicate_file(client, sample_file):
    first_response = client.post("/files", files={"file": sample_file})
    second_response = client.post("/files", files={"file": sample_file})

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["filename"] == second_data["filename"]
    assert first_data["size"] == second_data["size"]
    assert first_data["file_id"] != second_data["file_id"]


def test_concurrent_uploads():
    def upload_single_file(index):
        with TestClient(app) as local_client:
            file_data = {"file": (f"file{index}.txt", b"x" * (2 * 1024 * 1024))}
            response = local_client.post("/files", files=file_data)
            return response

    with ThreadPoolExecutor(max_workers=10) as executor:
        responses = list(executor.map(upload_single_file, range(10)))

    file_ids = []

    for response in responses:
        assert response.status_code == 201
        file_ids.append(response.json()["file_id"])

    assert len(file_ids) == 10
    assert len(set(file_ids)) == 10
