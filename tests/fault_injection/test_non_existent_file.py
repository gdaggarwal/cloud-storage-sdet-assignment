import pytest

def test_repeated_invalid_file_access(client):
    for _ in range(10):
        response = client.get("/files/invalid-id")
        assert response.status_code == 404
        assert response.json()["detail"] == "File not found"


@pytest.mark.xfail(reason="Enhancement: current service does not validate file format")
def test_upload_invalid_file_format(client):
    # Enhancement to be worked on:
    # validate unsupported file formats and reject them with a clear 400 response.
    file_data = {"file": ("invalid.exe", b"x" * (2 * 1024 * 1024))}

    response = client.post("/files", files=file_data)

    assert response.status_code == 400
