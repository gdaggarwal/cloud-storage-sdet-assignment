"""
Covers performance tests for Cloud Storage Tiering Scalability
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
    Performance Test suite for Cloud Storage Tiering Scalability
    covers the below scenarios
    1. test_stats_scalability() - To validate stats endpoint performance with 500 files (<500ms)
    2. test_tiering_efficiency() - To validate tiering engine performance with 200 files (<1s)
    3. test_concurrent_upload_rate() - To validate upload throughput (50 files <10s)
    """

    @pytest.mark.timeout(30)
    @pytest.mark.perf
    def test_stats_scalability(self, client_sync, test_files):
        """
        Test Objective 1: To validate GET /admin/stats performance scales with 500 files

        Performance Targets:
        1. Stats endpoint execution: <500ms (isolated benchmark)
        2. Total test completion: <30s (including uploads)
        3. Accurate total_files count and tier breakdown

        Measurement:
        - Upload time tracked separately
        - Only final stats call benchmarked

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures (1MB small_file.bin)
        """
        logger.info(" === PERFORMANCE: Stats Scalability (500 files) ===")

        test_file_path = 'stats.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        total_start = time.time()
        upload_start = time.time()

        try:
            # Upload 500 files
            target_files = 500
            for i in range(target_files):
                with open(test_file_path, 'rb') as f:
                    client_sync.post("/files", files={"file": (f"stats_{i}.bin", f)})

            upload_duration = time.time() - upload_start
            logger.info(f"📦 Uploaded {target_files} files in {upload_duration:.2f}s")

            # MEASURE only stats endpoint performance
            stats_start = time.time()
            stats_resp = client_sync.get("/admin/stats")
            stats_duration = time.time() - stats_start

            stats = stats_resp.json()
            total_duration = time.time() - total_start

            logger.info(f" Stats performance: {stats_duration*1000:.1f}ms ({stats['total_files']} files)")
            logger.info(f"  Total test: {total_duration:.2f}s")

            #  REALISTIC THRESHOLDS
            assert stats_duration < 0.5, f"Stats too slow: {stats_duration*1000:.0f}ms"
            assert total_duration < 30.0, f"Total test too slow: {total_duration:.2f}s"
            assert stats["total_files"] == target_files

            logger.info(" Stats scalability PASSED ✓")

        finally:
            os.remove(test_file_path)
            files_metadata.clear()
            files_content.clear()

    @pytest.mark.perf
    def test_tiering_efficiency(self, client_sync, test_files):
        """
        Test Objective 2: To validate POST /admin/tiering/run performance with 200 files

        Performance Targets:
        1. Tiering execution: <1s (isolated benchmark)
        2. Total test completion: <25s (including uploads + aging)
        3. ≥140 files moved from HOT→WARM after aging

        Test Flow:
        1. Upload 200 files (all HOT)
        2. Age 150 files past 40-day threshold
        3. Benchmark tiering execution only

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        logger.info("⚡ === PERFORMANCE: Tiering Efficiency ===")
        total_start = time.time()

        test_file_path = 'tier.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        file_ids = []
        try:
            # Upload 200 files
            for i in range(200):
                with open(test_file_path, 'rb') as f:
                    resp = client_sync.post("/files", files={"file": (f"tier_{i}.bin", f)})
                    if resp.status_code == 201:
                        file_ids.append(resp.json()["file_id"])

            # Age files for tiering
            for file_id in file_ids[:150]:
                client_sync.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 40})

            # Benchmark tiering ONLY
            tier_start = time.time()
            tier_resp = client_sync.post("/admin/tiering/run")
            tier_duration = time.time() - tier_start

            total_duration = time.time() - total_start
            moved = tier_resp.json()["files_moved"]

            logger.info(f" Tiering: {tier_duration*1000:.1f}ms, moved {moved} files")
            logger.info(f" Total test: {total_duration:.2f}s")

            assert tier_duration < 1.0, f"Tiering too slow: {tier_duration*1000:.0f}ms"
            assert total_duration < 25.0
            assert moved >= 140

        finally:
            os.remove(test_file_path)
            files_metadata.clear()
            files_content.clear()

    @pytest.mark.perf
    def test_concurrent_upload_rate(self, client_sync, test_files):
        """
        Test Objective 3: To validate file upload throughput performance

        Performance Targets:
        1. 50 sequential uploads complete in <10s
        2. 100% success rate (all 50 files uploaded)
        3. Realistic throughput measurement (files/second)

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        logger.info("=== PERFORMANCE: Upload Rate ===")
        start_time = time.time()

        test_file_path = 'upload.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        success_count = 0
        try:
            for i in range(50):
                with open(test_file_path, 'rb') as f:
                    resp = client_sync.post("/files", files={"file": (f"upload_{i}.bin", f)})
                    if resp.status_code == 201:
                        success_count += 1

            duration = time.time() - start_time
            rate = success_count / duration if duration > 0 else 0

            logger.info(f"50 uploads: {duration:.2f}s ({rate:.1f} files/s)")

            assert success_count == 50
            assert duration < 10.0, f"Expected <10s, got {duration:.2f}s"

        finally:
            os.remove(test_file_path)
            files_metadata.clear()
            files_content.clear()
