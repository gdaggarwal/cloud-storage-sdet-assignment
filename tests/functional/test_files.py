"""
Functional tests for file operations APIs.
Covers upload, download, metadata, and delete operations.
"""

import logging
logger = logging.getLogger(__name__)

def test_upload_file(client):
    """Test uploading a valid file (>= 1MB)."""

    logger.info("Testing valid file upload size > 1MB")
    response = client.post("/files", files={"file": ("test.txt", b"x" * (1024 * 1024 * 10))})

    assert response.status_code == 201
    assert response.json()["tier"] == "HOT"

def test_upload_empty_file(client):
    """Test uploading a 0-byte file (should fail)."""

    logger.info("Testing upload of empty file")
    response = client.post("/files", files={"file": ("empty.txt", b"")})

    assert response.status_code == 400

def test_upload_just_under_1mb(client):
    """Test uploading file just under 1MB (boundary case)."""

    logger.info("Testing upload just under 1MB")
    response = client.post("/files", files={"file": ("small.txt", b"x" * (1024 * 1024 - 1))})

    assert response.status_code == 400

def test_upload_exact_1mb(client):
    """Test uploading file exactly 1MB (valid boundary case)."""

    logger.info("Testing upload exactly 1MB")
    response = client.post("/files", files={"file": ("valid.txt", b"x" * (1024 * 1024))})

    assert response.status_code == 201

def test_delete_file(client):
    """Test deleting a file and verifying it is removed."""

    logger.info("Testing file deletion")
    res = client.post("/files", files={"file": ("file.txt", b"x" * (1024 * 1024))})
    file_id = res.json()["file_id"]

    delete = client.delete(f"/files/{file_id}")
    assert delete.status_code == 204

    # verify deleted
    meta = client.get(f"/files/{file_id}/metadata")
    assert meta.status_code == 404

def test_get_metadata(client):
    """Test fetching metadata of an uploaded file."""

    logger.info("Testing metadata")
    res = client.post("/files", files={"file": ("file.txt", b"x" * (1024 * 1024))})
    file_id = res.json()["file_id"]

    meta = client.get(f"/files/{file_id}/metadata")
    assert meta.status_code == 200
    assert meta.json()["file_id"] == file_id