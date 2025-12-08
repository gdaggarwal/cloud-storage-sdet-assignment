"""
Covers System tests for Complete Tiering Workflow in Cloud Storage Tiering
"""

import os
import logging

logger = logging.getLogger(__name__)


class TestTieringWorkflow:
    """
    System Test suite for Complete Tiering Workflow
    covers the below scenarios
    1. test_complete_tiering_cycle() - To validate complete HOT→WARM→COLD tiering lifecycle with access promotion
    2. test_priority_file_never_demoted() - To validate PRIORITY files remain HOT regardless of age
    """

    def test_complete_tiering_cycle(self, client_sync, test_files):
        """
        Test Objective 1: To validate complete tiering lifecycle HOT→WARM→COLD with access-based promotion

        Complete Test Flow:
        1. Upload 3 files (all start HOT tier)
        2. Age all files 40 days → Run tiering → All move to WARM (files_moved=3)
        3. Age 2 files 100 days → Run tiering → 2 move to COLD (files_moved=2)
        4. Access 1 file (updates last_accessed timestamp)
        5. Final verification: 1 WARM (recently accessed), 2 COLD

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures (1MB small_file.bin)
        """
        logger.info(" === START: Complete Tiering Cycle ===")
        file_ids = []

        # 1. Upload 3 files (all start HOT)
        logger.info("📤 Step 1: Upload 3 files")
        test_file_path = 'workflow.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            for i in range(3):
                with open(test_file_path, 'rb') as f:
                    resp = client_sync.post("/files", files={"file": (f"workflow_{i}.bin", f)})
                    assert resp.status_code == 201
                    file_ids.append(resp.json()["file_id"])
                    logger.info(f" Uploaded file {i}: {file_ids[-1]}")

            # 2. Age files 40 days (HOT→WARM threshold)
            logger.info("Step 2: Age files 40 days")
            for file_id in file_ids:
                age_resp = client_sync.post(
                    f"/admin/files/{file_id}/update-last-accessed",
                    json={"days_ago": 40}
                )
                assert age_resp.status_code == 200

            # 3. Run tiering → All to WARM
            logger.info(" Step 3: Run tiering (HOT→WARM)")
            tier_resp = client_sync.post("/admin/tiering/run")
            assert tier_resp.json()["files_moved"] == 3
            logger.info(f"Tiering moved {tier_resp.json()['files_moved']} files")

            # 4. Verify all in WARM
            warm_count = 0
            for file_id in file_ids:
                meta = client_sync.get(f"/files/{file_id}/metadata").json()
                if meta["tier"] == "WARM":
                    warm_count += 1
            assert warm_count == 3, f"Expected 3 WARM, got {warm_count}"
            logger.info("Phase 1: All files in WARM ✓")

            # 5. Age 2 files to 100 days (WARM→COLD), keep 1 recent
            logger.info(" Step 4: Age 2 files for COLD tier")
            for i, file_id in enumerate(file_ids[:2]):  # First 2 files
                client_sync.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 100})

            # 6. Run tiering → 2 to COLD
            tier_resp2 = client_sync.post("/admin/tiering/run")
            assert tier_resp2.json()["files_moved"] == 2
            logger.info(f" Tiering moved {tier_resp2.json()['files_moved']} to COLD")

            # 7. Access file_ids[0] (should promote back toward HOT)
            logger.info(" Step 5: Access file to promote tier")
            access_resp = client_sync.get(f"/files/{file_ids[0]}")
            assert access_resp.status_code == 200  # Updates last_accessed

            # 8. Final tiering run
            final_tier = client_sync.post("/admin/tiering/run")
            logger.info(f" Final tiering: {final_tier.json()}")

            # 9. Verify final state: 1 WARM (accessed), 2 COLD
            final_tiers = []
            for file_id in file_ids:
                meta = client_sync.get(f"/files/{file_id}/metadata").json()
                final_tiers.append(meta["tier"])
                logger.info(f"Final tier {file_id}: {meta['tier']}")

            assert final_tiers.count("WARM") == 1
            assert final_tiers.count("COLD") == 2
            logger.info(" COMPLETE TIERING CYCLE PASSED ✓")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_priority_file_never_demoted(self, client_sync, test_files):
        """
        Test Objective 2: To validate PRIORITY files remain HOT tier regardless of extreme age

        Business Rule: Files with '_PRIORITY_' in filename bypass all tiering rules

        Test Flow:
        1. Upload PRIORITY file (URGENT_PRIORITY_doc.pdf)
        2. Age file 200 days (far beyond all thresholds)
        3. Run tiering 3x → Should stay HOT every time
        4. Verify final tier remains HOT

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures (1MB small_file.bin)
        """
        logger.info("=== Testing PRIORITY file protection ===")
        test_file_path = 'priority.bin'

        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            # Upload PRIORITY file
            with open(test_file_path, 'rb') as f:
                resp = client_sync.post(
                    "/files",
                    files={"file": ("URGENT_PRIORITY_doc.pdf", f)}
                )
                file_id = resp.json()["file_id"]

            # Age extremely old AND run tiering multiple times
            client_sync.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 200})
            for _ in range(3):
                client_sync.post("/admin/tiering/run")

            # Verify STILL HOT
            meta = client_sync.get(f"/files/{file_id}/metadata").json()
            assert meta["tier"] == "HOT"
            logger.info(f" PRIORITY stays HOT: {meta['tier']} ✓")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
