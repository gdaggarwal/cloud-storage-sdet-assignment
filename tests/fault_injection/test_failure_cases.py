from fastapi.testclient import TestClient
from src.storage_service import app

client = TestClient(app)


def test_tiering_with_no_files():
    response = client.post("/admin/tiering/run")

    assert response.status_code == 200


def test_stats_empty_system():
    response = client.get("/admin/stats")

    assert response.status_code == 200
    assert response.json()["total_files"] == 0


def test_invalid_file_id_metadata():
    response = client.get("/files/random-id/metadata")

    assert response.status_code == 404


def test_invalid_delete():
    response = client.delete("/files/random-id")

    assert response.status_code == 404


def test_hot_to_warm_after_30_days():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)
    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 30})

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata")

    assert metadata.json()["tier"] == "WARM"


def test_warm_to_cold_after_90_days():
    data = []
    for _ in range(1024 * 1024):
        data.append(b"a")
    file_data = b"".join(data)
    upload = client.post("/files", files={"file": ("file.txt", file_data)})
    file_id = upload.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 100})

    client.post("/admin/tiering/run")
    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata")

    assert metadata.json()["tier"] == "COLD"
