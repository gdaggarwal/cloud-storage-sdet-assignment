from src.storage_service import files_metadata

def test_missing_metadata(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    # corrupt metadata
    del files_metadata[file_id]

    response = client.get(f"/files/{file_id}/metadata")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"
