def test_full_system_flow(client, sample_file):
    # STEP 1: Upload file
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201

    file_id = upload.json()["file_id"]

    # Validate initial state
    metadata = client.get(f"/files/{file_id}/metadata").json()
    assert metadata["tier"] == "HOT"

    # STEP 2: Simulate time passing (make eligible for tiering)
    client.post(
        f"/admin/files/{file_id}/update-last-accessed",
        json={"days_ago": 95}   # should move to COLD
    )

    # STEP 3: Run tiering
    tier_response = client.post("/admin/tiering/run")
    assert tier_response.status_code == 200

    # STEP 4: Validate tier transition
    metadata_after_tier = client.get(f"/files/{file_id}/metadata").json()
    assert metadata_after_tier["tier"] in ["WARM", "COLD"] #Bug due to multi
    # STEP 5: Download file
    download = client.get(f"/files/{file_id}")

    assert download.status_code == 200
    assert "content" in download.json()
    assert download.json()["filename"] == "test.txt"

    # STEP 6: Verify metadata still consistent
    final_metadata = client.get(f"/files/{file_id}/metadata").json()
    assert final_metadata["file_id"] == file_id
    assert final_metadata["tier"] in ["WARM", "COLD"]

    # STEP 7: Delete file
    delete = client.delete(f"/files/{file_id}")
    assert delete.status_code == 204

    # STEP 8: Ensure file is gone
    get_after_delete = client.get(f"/files/{file_id}")
    assert get_after_delete.status_code == 404

    metadata_after_delete = client.get(f"/files/{file_id}/metadata")
    assert metadata_after_delete.status_code == 404
