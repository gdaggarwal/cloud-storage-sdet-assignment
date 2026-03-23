"""
Basic performance tests for file operations.
"""

import time
import logging

logger = logging.getLogger(__name__)

def test_multiple_uploads_performance(client):
    """Test multiple uploads and measure execution time."""

    logger.info("Testing multiple uploads")
    start = time.time()

    for i in range(10):
        res = client.post("/files", files={"file": (f"file{i}.txt", b"x" * (1024 * 1024))})
        assert res.status_code == 201

    end = time.time()

    # Should complete the operation within 10 sec
    logger.info(f"Total time taken: {end - start} seconds")
    assert (end - start) < 10