import time
from src.storage_service import files_metadata

def test_tiering_scalability(client, sample_file):
    file_ids = []

    # Create large dataset (scaling test)
    for i in range(200):
        res = client.post("/files", files={"file": sample_file})
        assert res.status_code == 201
        file_ids.append(res.json()["file_id"])

    # Make all files eligible for movement
    for fid in file_ids:
        client.post(
            f"/admin/files/{fid}/update-last-accessed",
            json={"days_ago": 120}
        )

    start = time.time()

    response = client.post("/admin/tiering/run")

    duration = time.time() - start

    assert response.status_code == 200
    assert response.json()["files_moved"] == len(file_ids)
    assert duration < 2.5
    assert all(metadata.tier == "WARM" for metadata in files_metadata.values())