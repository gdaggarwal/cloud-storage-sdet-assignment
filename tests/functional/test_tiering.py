"""
Functional tests for tiering logic.
"""

import logging
logger = logging.getLogger(__name__)

def test_hot_to_warm(client):
    """Test file moves from HOT to WARM after 30+ days inactivity."""

    logger.info("Testing HOT to WARM transition")
    res = client.post("/files", files={"file": ("file.txt", b"x" * (1024 * 1024))})
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 31})
    client.post("/admin/tiering/run")

    meta = client.get(f"/files/{file_id}/metadata")
    assert meta.json()["tier"] == "WARM"


def test_warm_to_cold(client):
    """Test file moves from WARM to COLD after 90+ days inactivity"""

    logger.info("Testing WARM to COLD transition")
    res = client.post("/files", files={"file": ("file.txt", b"x" * (1024 * 1024))})
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 91})
    client.post("/admin/tiering/run") # HOT to WARM
    client.post("/admin/tiering/run") # WARM to COLD

    meta = client.get(f"/files/{file_id}/metadata")

    logger.info(meta.json())

    assert meta.json()["tier"] == "COLD"