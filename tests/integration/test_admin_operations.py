"""
Covers integration tests for Admin operations in Cloud Storage Tiering
"""

import os
from tests.conftest import logger


class TestAdminOperations:
    """
    Integration Test suite for Admin Operations
    covers the below scenarios
    1. test_tiering_moves_old_hot_files() - To validate tiering moves old HOT files to WARM tier
    2. test_stats_after_upload() - To validate stats endpoint returns correct statistics after file upload
    """

    def test_tiering_moves_old_hot_files(self, client_sync, test_files):
        """
        Test Objective 1: To validate tiering moves old HOT files to WARM tier after threshold exceeded

        Test Flow:
        1. Upload the file
        2. To verify initial tier check (it should be in HOT)
        3. To get response when file is > 35 days
        4. Run tiering → moves to WARM
        5. Verify files_moved counter == 1 and final WARM tier

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        test_file_path = 'tier_test.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            # 1. Upload the file
            with open(test_file_path, 'rb') as f:
                upload_resp = client_sync.post("/files", files={"file": ("tier_test.bin", f)})
                file_id = upload_resp.json()["file_id"]

            # 2.  To verify initial tier check (it should be in HOT)
            meta_resp = client_sync.get(f"/files/{file_id}/metadata")
            assert meta_resp.json()["tier"] == "HOT"

            # 3. To get response when file is > 35 days
            age_resp = client_sync.post(
                f"/admin/files/{file_id}/update-last-accessed",
                json={"days_ago": 35}
            )
            assert age_resp.status_code == 200

            # 4. Run tiering
            tier_resp = client_sync.post("/admin/tiering/run")
            assert tier_resp.status_code == 200
            assert tier_resp.json()["files_moved"] == 1

            # 5. Verify file moved to WARM tier
            final_meta = client_sync.get(f"/files/{file_id}/metadata")
            assert final_meta.json()["tier"] == "WARM"
            logger.info("Tiering HOT→WARM PASSED")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_stats_after_upload(self, client_sync, test_files):
        """
        Test Objective 2: To validate stats endpoint returns accurate statistics after file upload

        Verifies:
        1. total_files count == 1 after single upload
        2. tiers["HOT"]["count"] == 1 (new files start HOT)
        3. total_size reflects uploaded file size
        4. tiers structure contains all tiers (HOT/WARM/COLD)

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        test_file_path = 'stats.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            with open(test_file_path, 'rb') as f:
                client_sync.post("/files", files={"file": ("stats.bin", f)})

            stats_resp = client_sync.get("/admin/stats")
            stats = stats_resp.json()

            assert stats["total_files"] == 1
            assert stats["tiers"]["HOT"]["count"] == 1
            assert stats["total_size"] > 0
            assert "HOT" in stats["tiers"]
            assert "WARM" in stats["tiers"]
            assert "COLD" in stats["tiers"]
            logger.info(f" Stats: {stats['total_files']} files")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
