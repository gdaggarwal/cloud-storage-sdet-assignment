import time
from src.storage_service import files_metadata

def test_bulk_upload(client):
    start = time.time()

    for i in range(100):
        file_data = {"file": (f"file{i}.txt", b"x" * (2 * 1024 * 1024))}
        response = client.post("/files", files=file_data)
        assert response.status_code == 201

    duration = time.time() - start

    assert duration < 5
    assert len(files_metadata) == 100
