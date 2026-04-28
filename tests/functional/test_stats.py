def test_stats_empty_system(client):
    response = client.get("/admin/stats")

    assert response.status_code == 200
    data = response.json()

    assert data["total_files"] == 0
    assert data["total_size"] == 0
    assert data["tiers"]["HOT"]["count"] == 0
    assert data["tiers"]["WARM"]["count"] == 0
    assert data["tiers"]["COLD"]["count"] == 0


def test_stats_after_upload(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    assert upload.status_code == 201

    response = client.get("/admin/stats")

    assert response.status_code == 200
    data = response.json()

    assert data["total_files"] == 1
    assert data["total_size"] == 2 * 1024 * 1024
    assert data["tiers"]["HOT"]["count"] == 1
    assert data["tiers"]["HOT"]["size"] == 2 * 1024 * 1024
