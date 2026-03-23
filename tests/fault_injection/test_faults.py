"""
Fault injection tests for invalid and edge scenarios.
"""

import logging
logger = logging.getLogger(__name__)

def test_invalid_file_id(client):
    """Test fetching file with invalid ID."""

    logger.info("Testing invalid file ID fetch")
    res = client.get("/files/invalid123")
    assert res.status_code == 404


def test_delete_invalid_file(client):
    """Test deleting a non-existent file."""

    logger.info("Testing delete invalid(non-existent) file")
    res = client.delete("/files/invalid123")
    assert res.status_code == 404


def test_tiering_without_files(client):
    """Test tiering process when no files exist."""

    logger.info("Testing tiering with no files")
    res = client.post("/admin/tiering/run")
    assert res.status_code == 200
    assert res.json()["files_moved"] == 0