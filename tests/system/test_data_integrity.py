def test_cross_tier_validation(client):
    upload_hot = client.post("/files", files={"file": ("hot.txt", b"x" * (2 * 1024 * 1024))})
    assert upload_hot.status_code == 201
    hot_file_id = upload_hot.json()["file_id"]

    upload_warm = client.post("/files", files={"file": ("warm.txt", b"x" * (2 * 1024 * 1024))})
    assert upload_warm.status_code == 201
    warm_file_id = upload_warm.json()["file_id"]

    upload_cold = client.post("/files", files={"file": ("cold.txt", b"x" * (2 * 1024 * 1024))})
    assert upload_cold.status_code == 201
    cold_file_id = upload_cold.json()["file_id"]

    client.post(
        f"/admin/files/{warm_file_id}/update-last-accessed",
        json={"days_ago": 31}
    )
    client.post("/admin/tiering/run")

    client.post(
        f"/admin/files/{cold_file_id}/update-last-accessed",
        json={"days_ago": 31}
    )
    client.post("/admin/tiering/run")
    client.post(
        f"/admin/files/{cold_file_id}/update-last-accessed",
        json={"days_ago": 95}
    )
    client.post("/admin/tiering/run")

    stats = client.get("/admin/stats")
    assert stats.status_code == 200
    data = stats.json()

    assert data["total_files"] == 3
    assert data["tiers"]["HOT"]["count"] == 1
    assert data["tiers"]["WARM"]["count"] == 1
    assert data["tiers"]["COLD"]["count"] == 1
