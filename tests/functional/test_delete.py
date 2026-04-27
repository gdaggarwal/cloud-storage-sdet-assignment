from src.storage_service import files_content, files_metadata

def test_delete_file(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    delete = client.delete(f"/files/{file_id}")
    assert delete.status_code == 204

    response = client.get(f"/files/{file_id}")
    assert response.status_code == 404

    metadata = client.get(f"/files/{file_id}/metadata")
    assert metadata.status_code == 404


def test_delete_invalid_file(client):
    response = client.delete("/files/invalid-file-id")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


def test_delete_file_cleans_up_storage(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    assert file_id in files_metadata
    assert file_id in files_content

    delete = client.delete(f"/files/{file_id}")

    assert delete.status_code == 204
    assert file_id not in files_metadata
    assert file_id not in files_content
