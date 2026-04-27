import pytest

def test_metadata_retrieval_valid_file(client, sample_file):
    # Upload file
    upload_response = client.post("/files", files={"file": sample_file})
    assert upload_response.status_code == 201

    file_id = upload_response.json()["file_id"]

    # Fetch metadata
    response = client.get(f"/files/{file_id}/metadata")

    # Validate response
    assert response.status_code == 200

    data = response.json()
    assert data["file_id"] == file_id
    assert data["filename"] == "test.txt"
    assert "size" in data
    assert "tier" in data
    assert data["tier"] == "HOT"
    assert "last_accessed" in data
    assert "created_at" in data

def test_metadata_invalid_file(client):
    response = client.get("/files/invalid-file-id/metadata")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


@pytest.mark.xfail(reason="Enhancement: current metadata endpoint does not update last_accessed")
def test_metadata_last_accessed_update(client, sample_file):
    # Enhancement to be worked on:
    # update last_accessed when metadata is fetched so access tracking stays consistent.
    upload_response = client.post("/files", files={"file": sample_file})
    assert upload_response.status_code == 201

    file_id = upload_response.json()["file_id"]

    first_response = client.get(f"/files/{file_id}/metadata")
    assert first_response.status_code == 200
    first_last_accessed = first_response.json()["last_accessed"]

    second_response = client.get(f"/files/{file_id}/metadata")
    assert second_response.status_code == 200
    second_last_accessed = second_response.json()["last_accessed"]

    assert second_last_accessed != first_last_accessed
