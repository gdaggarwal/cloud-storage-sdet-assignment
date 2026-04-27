import pytest
from src.storage_service import files_metadata

def test_tiering_hot_to_warm(client, sample_file):
    # Upload file
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201

    file_id = upload.json()["file_id"]

    # Simulate old access (31 days ago)
    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 31}
    )

    # Run tiering
    tier_response = client.post("/admin/tiering/run")
    assert tier_response.status_code == 200
    assert tier_response.json()["files_moved"] == 1

    # Validate metadata for tier transition
    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] == "WARM"

@pytest.mark.xfail(reason="Known bug: file moves only from HOT -> WARM and stays in WARM tier.")
def test_tiering_warm_to_cold(client, sample_file):
    # Upload file
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201

    file_id = upload.json()["file_id"]

    # Simulate access (95 days ago)
    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 100}
    )

    # Run tiering
    tier_response = client.post("/admin/tiering/run")
    assert tier_response.status_code == 200

    # Validate metadata for tier transition
    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] == "COLD"

def test_full_tiering_flow(client, sample_file):
    # upload file
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201

    file_id = upload.json()["file_id"]

    # HOT → WARM (31 days)
    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 31}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()
    assert metadata["tier"] == "WARM"

    # WARM → COLD (95 days)
    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 95}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()
    assert metadata["tier"] == "COLD"

def test_tiering_boundary_30_days(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 30}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] in ["WARM", "HOT"]


def test_tiering_before_threshold(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 29}
    )

    response = client.post("/admin/tiering/run")
    assert response.status_code == 200
    assert response.json()["files_moved"] == 0

    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] == "HOT"


@pytest.mark.xfail(reason="Enhancement: access-based shift to higher tier is not implemented")
def test_frequent_access_promotion(client, sample_file):
    # Enhancement:
    # Move frequently accessed files back to a higher tier based on access pattern.
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 31}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()
    assert metadata["tier"] == "WARM"

    for _ in range(10):
        response = client.get(f"/files/{file_id}")
        assert response.status_code == 200

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()
    assert metadata["tier"] == "HOT"

def test_tiering_boundary_90_days(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 90}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] in ["WARM", "COLD"]

def test_tiering_no_files(client):
    response = client.post("/admin/tiering/run")

    assert response.status_code == 200
    assert response.json()["files_moved"] == 0

def test_tiering_run_twice(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 31}
    )

    client.post("/admin/tiering/run")

    response = client.post("/admin/tiering/run")

    assert response.status_code == 200
    assert response.json()["files_moved"] == 0

def test_priority_file_stays_hot(client):
    file_data = ("_PRIORITY_test.txt", b"x" * (2 * 1024 * 1024))

    upload = client.post("/files", files={"file": file_data})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 100}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] == "HOT"

def test_legal_document(client, sample_file):
    file_data = ("LEGAL_contract.pdf", b"x" * (2 * 1024 * 1024))

    upload = client.post("/files", files={"file": file_data})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 100}
    )

    client.post("/admin/tiering/run")

    metadata = client.get(f"/files/{file_id}/metadata").json()

    assert metadata["tier"] == "WARM"

def test_tiering_safe_on_missing_file(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    del files_metadata[file_id]

    response = client.post("/admin/tiering/run")

    assert response.status_code == 200


def test_update_last_accessed_admin_endpoint(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201
    file_id = upload.json()["file_id"]

    response = client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 15}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert data["file_id"] == file_id
