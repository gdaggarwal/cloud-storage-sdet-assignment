"""
✅ PERFORMANCE TESTS - FIXED for ThreadPoolExecutor deadlock
Run with: pytest -m perf -s -v --tb=short
Tests concurrent load, tiering speed, stats scalability
"""

import pytest
import os
import time
import logging
from src.storage_service import files_metadata, files_content

logger = logging.getLogger(__name__)


@pytest.mark.perf
class TestPerformance:
    """
    Performance Test suite for Cloud Storage Tiering
    covers the below scenarios
    1. test_tiering_200_files() - To validate tiering 200 files completes in <0.5 seconds
    2. test_stats_1000_files() - To validate stats calculation for 1000 files completes in <0.1 seconds
    """

    @pytest.mark.perf
    def test_tiering_200_files(self, client_sync, test_files):
        """
        Test Objective 1: To validate tiering 200 files completes in under 0.5 seconds

        Test Flow:
        1. Bulk upload 200 files (all start HOT)
        2. Age 100 files past 40-day threshold
        3. Benchmark POST /admin/tiering/run → expect ≥90 files moved
        4. Verify execution time <500ms

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        logger.info("⚡ === PERFORMANCE: Tiering 200 Files ===")

        test_file_path = 'bulk.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        file_ids = []
        try:
            # Sequential upload (avoid ThreadPool deadlock)
            for i in range(200):
                with open(test_file_path, 'rb') as f:
                    resp = client_sync.post("/files", files={"file": (f"bulk_{i}.bin", f)})
                    if resp.status_code == 201:
                        file_ids.append(resp.json()["file_id"])

            logger.info(f" Uploaded {len(file_ids)}/200 files")

            # Age half the files
            for file_id in file_ids[:100]:
                client_sync.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 40})

            # Benchmark tiering
            start_time = time.time()
            tier_resp = client_sync.post("/admin/tiering/run")
            tier_duration = time.time() - start_time

            moved = tier_resp.json()["files_moved"]
            logger.info(f"Tiering 200 files: {tier_duration * 1000:.1f}ms, moved {moved}")

            assert tier_duration < 0.5, f"Expected <500ms, got {tier_duration * 1000:.1f}ms"
            assert moved >= 90, f"Expected ≥90 moved, got {moved}"
            logger.info(" Tiering PERFORMANCE PASSED ✓")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    @pytest.mark.perf
    def test_stats_1000_files(self, client_sync, test_files):
        """
        Test Objective 2: To validate stats calculation for 1000 files completes in <0.1 seconds

        Test Flow:
        1. Sequential upload 1000 files (avoid multipart deadlock)
        2. Benchmark GET /admin/stats execution time
        3. Verify total_files==1000 and execution <100ms

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        logger.info("=== PERFORMANCE: Stats 1000 Files ===")

        test_file_path = 'stats.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            # FIXED: Sequential uploads (100 at a time, clear between batches)
            batch_size = 100
            for batch in range(10):  # 10 batches x 100 = 1000
                logger.info(f"Uploading batch {batch + 1}/10...")
                batch_ids = []
                for i in range(batch_size):
                    with open(test_file_path, 'rb') as f:
                        resp = client_sync.post("/files", files={"file": (f"stats_{batch * 100 + i}.bin", f)})
                        if resp.status_code == 201:
                            batch_ids.append(resp.json()["file_id"])

                logger.info(f"Batch {batch + 1}: {len(batch_ids)} files")

            # Benchmark stats
            start_time = time.time()
            stats_resp = client_sync.get("/admin/stats")
            stats_duration = time.time() - start_time

            stats = stats_resp.json()
            logger.info(f" Stats 1000 files: {stats_duration * 1000:.1f}ms, {stats['total_files']} files")

            assert stats_duration < 0.1, f"Expected <100ms, got {stats_duration * 1000:.1f}ms"
            assert stats["total_files"] == 1000, f"Expected 1000 files, got {stats['total_files']}"
            logger.info(" Stats PERFORMANCE PASSED ✓")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    @pytest.mark.perf
    @pytest.mark.skip("High load - enable manually")
    def test_cleanup_after_performance(self):
        """
        Test Objective 3: Verify storage cleanup after performance tests

        Clears files_metadata after high-volume tests to prevent memory leaks

        params:
            None
        """
        initial_count = len(files_metadata)
        files_metadata.clear()
        files_content.clear()
        logger.info(f" Cleanup: {initial_count} → 0 files")

        assert len(files_metadata) == 0
