from src.storage_service import files_metadata

def test_tiering_with_corruption(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    # corrupt internal state
    del files_metadata[file_id]

    response = client.post("/admin/tiering/run")

    # system should NOT crash
    assert response.status_code == 200
    assert response.json()["status"] == "success"
