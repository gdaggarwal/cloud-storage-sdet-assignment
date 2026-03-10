import time
from fastapi.testclient import TestClient
from src.storage_service import app

client = TestClient(app)


def test_upload_performance():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    start = time.time()

    for _ in range(50):
        client.post("/files", files={"file": ("file.txt", file_data)})

    duration = time.time() - start

    assert duration < 10


def test_bulk_upload_performance():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)

    start = time.time()

    for _ in range(100):
        client.post("/files", files={"file": ("file.txt", file_data)})

    duration = time.time() - start

    assert duration < 20