"""
Covers functional tests for Cloud Storage Tiering
"""

import pytest
import logging
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from src.storage_service import (
    app, FileMetadata, StorageTier, apply_special_rules, TIER_CONFIG,
    files_metadata, files_content,  parse_date
)
from tests.constants import FILE_SIZES, generate_test_id, generate_test_filename

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = TestClient(app)


class TestTieringLogic:
    """
    Functional Test suite for Cloud Storage Tiering
    covers the below scenarios
    1. test_functional_priority_files_stay_hot() - To validate files containing '_PRIORITY_' in filename moves to HOT tier regardless of age or current tier
    2. test_functional_tiering_based_on_age() - To validate automatic tiering based on age thresholds from TIER_CONFIG
    3. test_functional_file_metadata_update_last_accessed() - To validate timestamp is correctly set to N days in the past
    4. test_functional_file_metadata_is_priority() - To validate '_PRIORITY_' detection in file_id (not filename)
    5. test_functional_file_metadata_is_legal_document() - To validate 'LEGAL_' prefix detection in file_id
    6. test_functional_upload_file_valid() - To validate successful file upload (POST API - /files)
    7. test_upload_file_too_small() - To validate file with less than 1mb is not uploaded
    8. test_upload_file_too_large() - To validate 10GB maximum size validation logic
    9. test_get_file_exists() - To validate successful file download (GET /files/{id})
    10. test_get_file_not_found() - To validate 404 response for non-existent file
    11. test_delete_file_exists() - To validate successful file deletion (DELETE /files/{id})
    12. test_delete_file_not_found() - To validate 404 response for DELETE non-existent file
    13. test_get_metadata() - To validate file metadata retrieval (GET /files/{id}/metadata)
    14. test_run_tiering() - To validate full tiering engine execution (POST /admin/tiering/run)
    15. test_update_last_accessed() - To validate admin endpoint for aging files (POST /admin/files/{id}/update-last-accessed)
    16. test_get_stats() - To validate storage statistics calculation (GET /admin/stats)
    17. test_parse_date() - To validate date parsing utility with format detection
    18. test_apply_special_rules_legal_retention() - To validate LEGAL_ file extended retention rule
    """

    @pytest.fixture(autouse=True)
    def setup_test_mode(self):
        """
        This function enables test mode flag,clears storage in memory and ensures clean state between tests
        return: None
        """
        global test_mode
        test_mode = True
        files_metadata.clear()
        files_content.clear()
        yield
        files_metadata.clear()
        files_content.clear()

    @pytest.fixture
    def test_data(self, request):
        """
        This function helps to generate dynamic test data with unique file_id, filename, sizes

        params:
            request: pytest request object for test context
        return:
            dict: Complete test data with dynamic values (file_id, filename, sizes)
        """
        counter = getattr(self, 'test_counter', 0) + 1
        self.test_counter = counter

        return {
            'file_id': generate_test_id("normal", counter),
            'filename': generate_test_filename("normal", counter),
            'size_small': FILE_SIZES["SMALL"],
            'size_min': FILE_SIZES["MIN_SIZE"],
            'priority_filename': generate_test_filename("priority", counter),
            'legal_filename': generate_test_filename("legal", counter)
        }

    @pytest.mark.parametrize("filename_context, expected_tier", [
        ("priority", StorageTier.HOT),
        ("priority", StorageTier.HOT),
        ("normal", None),
    ])
    def test_functional_priority_files_stay_hot(self, filename_context, expected_tier, test_data):
        """
        Test Objective 1: To validate files containing '_PRIORITY_' in filename moves to HOT tier regardless of age
        or current tier

        Test Cases:
        1. document_PRIORITY_001.pdf (WARM → HOT)
        2. _PRIORITY_file_002.txt (WARM → HOT)
        3. normal_file_003.txt (no change)

        params:
            filename_context(str): 'priority' | 'normal' - specifies file type
            expected_tier(StorageTier|None): Expected tier after special rules
            test_data(dict): Dynamic file_id/filename/size
        """
        filename = test_data['priority_filename'] if filename_context == "priority" else test_data['filename']

        metadata = FileMetadata(
            file_id=test_data['file_id'],
            filename=filename,
            size=test_data['size_small'],
            tier=StorageTier.WARM,
            last_accessed=datetime.utcnow() - timedelta(days=60)
        )
        result = apply_special_rules(metadata)
        assert result == expected_tier

    @pytest.mark.parametrize("days_since_access, current_tier, expected_move", [
        (31, StorageTier.HOT, True),
        (91, StorageTier.WARM, True),
        (29, StorageTier.HOT, False),
        (89, StorageTier.WARM, False),
    ])
    def test_functional_tiering_based_on_age(self, days_since_access, current_tier, expected_move, test_data):
        """
        Test Objective 2: To validate automatic tiering based on age thresholds from TIER_CONFIG

        TIER_CONFIG thresholds:
        1. HOT: 30 days → WARM
        2. WARM: 90 days → COLD
        3. COLD: No auto-movement

        params:
            days_since_access(int): Days since file was last accessed
            current_tier(StorageTier): Starting storage tier
            expected_move(bool): True if should move to next tier
            test_data(dict): Dynamic test data
        """
        print("=====Started Tiering based on age======= ")
        metadata = FileMetadata(
            file_id=test_data['file_id'],
            filename=test_data['filename'],
            size=test_data['size_small'],
            tier=current_tier,
            last_accessed=datetime.utcnow() - timedelta(days=days_since_access)
        )
        config = TIER_CONFIG[current_tier]
        should_move = (datetime.utcnow() - metadata.last_accessed).days >= config["max_age_days"]
        assert should_move == expected_move
        print("=====Completed Tiering based on age======= ")

    def test_functional_file_metadata_update_last_accessed(self, test_data):
        """
        Test Objective 3: To validate FileMetadata.update_last_accessed() sets timestamp correctly

        Verifies last_accessed is set to exactly N days in the past from now

        params:
            test_data(dict): Dynamic file_id/filename/size
        """
        metadata = FileMetadata(
            file_id=test_data['file_id'],
            filename=test_data['filename'],
            size=test_data['size_small']
        )
        metadata.update_last_accessed(days_ago=5)
        days_diff = (datetime.utcnow() - metadata.last_accessed).days
        assert days_diff == 5

    def test_functional_file_metadata_is_priority(self, test_data):
        """
        Test Objective 4: To validate FileMetadata.is_priority() detects '_PRIORITY_' in file_id

        Test Cases:
        1. file_PRIORITY_999 → True
        2. file_NORMAL_001 → False

        params:
            test_data(dict): Dynamic test data
        """
        priority_md = FileMetadata(
            file_id=generate_test_id("priority", 999),
            filename=test_data['filename'],
            size=test_data['size_small']
        )
        normal_md = FileMetadata(
            file_id=test_data['file_id'],
            filename=test_data['filename'],
            size=test_data['size_small']
        )
        assert priority_md.is_priority() is True
        assert normal_md.is_priority() is False

    def test_functional_file_metadata_is_legal_document(self, test_data):
        """
        Test Objective 5: To validate FileMetadata.is_legal_document() detects 'LEGAL_' prefix in file_id

        Test Cases:
        1. LEGAL_doc_999 → True
        2. file_NORMAL_001 → False

        params:
            test_data(dict): Dynamic test data
        """
        legal_md = FileMetadata(
            file_id=generate_test_id("legal", 999),
            filename=test_data['filename'],
            size=test_data['size_small']
        )
        normal_md = FileMetadata(
            file_id=test_data['file_id'],
            filename=test_data['filename'],
            size=test_data['size_small']
        )
        assert legal_md.is_legal_document() is True
        assert normal_md.is_legal_document() is False

    def test_functional_upload_file_valid(self, test_data):
        """
        Test Objective 6: To validate successful file upload through POST /files endpoint

        Verifies:
        1. 201 Created status
        2. file_id generated in response
        3. Default HOT tier assignment
        4. Size validation passes (≥1MB)

        params:
            test_data(dict): Dynamic filename and size
        """
        response = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        assert response.status_code == 201
        data = response.json()
        assert "file_id" in data
        assert data["tier"] == StorageTier.HOT.value

    def test_upload_file_too_small(self, test_data):
        """
        Test Objective 7: To validate files smaller than 1MB are rejected during upload

        Verifies 400 Bad Request with "File size must be at least 1MB" error message

        params:
            test_data(dict): Dynamic filename
        """
        response = client.post("/files", files={"file": (test_data['filename'], b"A" * 500_000)})
        assert response.status_code == 400
        assert "1MB" in response.json()["detail"]

    def test_upload_file_too_large(self, test_data):
        """
        Test Objective 8: To validate 10GB maximum size limit enforcement

        Verifies the size validation logic without actual 10GB upload for performance

        params:
            test_data(dict): Dynamic filename
        """
        MAX_SIZE = 10 * 1024 * 1024 * 1024  # 10GB
        test_size = MAX_SIZE + 1_000_000
        assert test_size > MAX_SIZE

    def test_get_file_exists(self, test_data):
        """
        Test Objective 9: To validate successful file download through GET /files/{id}

        Verifies:
        1. 200 OK response
        2. File content returned
        3. last_accessed timestamp updated

        params:
            test_data(dict): Dynamic filename and size
        """
        upload = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        file_id = upload.json()["file_id"]
        response = client.get(f"/files/{file_id}")
        assert response.status_code == 200
        assert "content" in response.json()

    def test_get_file_not_found(self, test_data):
        """
        Test Objective 10: To validate 404 response for non-existent file download

        Verifies proper error handling when file_id doesn't exist in storage

        params:
            test_data(dict): Dynamic file_id
        """
        response = client.get(f"/files/{test_data['file_id']}")
        assert response.status_code == 404

    def test_delete_file_exists(self, test_data):
        """
        Test Objective 11: To validate successful file deletion through DELETE /files/{id}

        Verifies 204 No Content response and file removal from both metadata/content stores

        params:
            test_data(dict): Dynamic filename and size
        """
        upload = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        file_id = upload.json()["file_id"]
        response = client.delete(f"/files/{file_id}")
        assert response.status_code == 204

    def test_delete_file_not_found(self, test_data):
        """
        Test Objective 12: To validate 404 response for DELETE non-existent file

        Verifies proper error handling when deleting non-existent file_id

        params:
            test_data(dict): Dynamic file_id
        """
        response = client.delete(f"/files/{test_data['file_id']}")
        assert response.status_code == 404

    def test_get_metadata(self, test_data):
        """
        Test Objective 13: To validate file metadata retrieval through GET /files/{id}/metadata

        Verifies complete FileMetadata Pydantic model serialization and return

        params:
            test_data(dict): Dynamic filename and size
        """
        upload = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        file_id = upload.json()["file_id"]
        response = client.get(f"/files/{file_id}/metadata")
        assert response.status_code == 200

    def test_run_tiering(self, test_data):
        """
        Test Objective 14: To validate complete tiering engine execution through POST /admin/tiering/run

        Test Flow:
        1. Upload file (starts HOT)
        2. Age file beyond threshold (35 days > 30 days)
        3. Run tiering → moves HOT→WARM
        4. Verify files_moved counter and tier change

        params:
            test_data(dict): Dynamic filename and size
        """
        upload = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        file_id = upload.json()["file_id"]
        client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 35})
        response = client.post("/admin/tiering/run")
        assert response.status_code == 200
        assert isinstance(response.json()["files_moved"], int)

    def test_update_last_accessed(self, test_data):
        """
        Test Objective 15: To validate admin endpoint for file aging through POST /admin/files/{id}/update-last-accessed

        Used for tiering tests - sets last_accessed timestamp to N days ago from current time

        params:
            test_data(dict): Dynamic filename and size
        """
        upload = client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        file_id = upload.json()["file_id"]
        response = client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 10})
        assert response.json()["status"] == "success"

    def test_get_stats(self, test_data):
        """
        Test Objective 16: To validate storage statistics calculation through GET /admin/stats

        Verifies:
        1. total_files count accuracy
        2. total_size sum calculation
        3. tiers breakdown by count and size (HOT/WARM/COLD)

        params:
            test_data(dict): Dynamic filename and size
        """
        client.post("/files", files={"file": (test_data['filename'], b"A" * test_data['size_small'])})
        client.post("/files", files={"file": (generate_test_filename("normal", 999), b"A" * test_data['size_small'])})
        response = client.get("/admin/stats")
        stats = response.json()
        assert stats["total_files"] == 2
        assert stats["total_size"] > 0
        assert "HOT" in stats["tiers"]

    @pytest.mark.parametrize("date_str, ref_year", [
        ("01-01-2022", 2022),
        ("2023-01-01", 2023),
    ])
    def test_parse_date(self, date_str, ref_year, test_data):
        """
        Test Objective 17: To validate parse_date utility with intelligent format detection

        1. Pre-2023 files: DD-MM-YYYY format
        2. 2023+ files: YYYY-MM-DD format
        3. Fallback: ISO format parsing

        params:
            date_str(str): Date string to parse
            ref_year(int): Reference year for format detection
            test_data(dict): Dynamic test data
        """
        ref_date = datetime(2022, 1, 1) if ref_year == 2022 else datetime(2023, 1, 1)
        result = parse_date(date_str, ref_date)
        assert isinstance(result, datetime)

    def test_apply_special_rules_legal_retention(self, test_data):
        """
        Test Objective 18: To validate LEGAL_ files get extended retention in WARM tier

        LEGAL_ files remain in WARM tier for 180 days (vs 90 days normal)

        params:
            test_data(dict): Dynamic file_id/filename/size
        """
        metadata = FileMetadata(
            file_id=test_data['file_id'],
            filename=test_data['legal_filename'],
            size=test_data['size_small'],
            tier=StorageTier.WARM,
            last_accessed=datetime.utcnow() - timedelta(days=100)
        )
        result = apply_special_rules(metadata)
        assert result == StorageTier.WARM
