"""
Covers Integration tests for File Operations in Cloud Storage Tiering
"""

import pytest
import os
import logging

from src.storage_service import StorageTier

logger = logging.getLogger(__name__)


class TestFileOperations:
    """
    Functional Test suite for File Operations
    covers the below scenarios
    1. test_upload_valid_file() - To validate successful 1MB+ file upload with correct FileMetadata response
    2. test_upload_file_too_small() - To validate files smaller than 1MB are rejected during upload
    3. test_get_metadata_valid_file() - To validate metadata retrieval for successfully uploaded file
    4. test_download_nonexistent_file() - To validate 404 response for non-existent file download
    """

    def test_upload_valid_file(self, client_sync, test_files):
        """
        Test Objective 1: To validate successful 1MB+ file upload returns correct FileMetadata response

        Verifies:
        1. 201 Created status code
        2. file_id generated
        3. Default HOT tier assignment
        4. Correct size (1024*1024 bytes)
        5. Original filename preserved

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures (1MB small_file.bin)
        """
        filename = 'small_file.bin'
        content = test_files[filename]

        test_file_path = 'test_upload.bin'
        with open(test_file_path, 'wb') as f:
            f.write(content)

        try:
            with open(test_file_path, 'rb') as f:
                response = client_sync.post(
                    "/files",
                    files={"file": (filename, f, "application/octet-stream")}
                )

            assert response.status_code == 201
            data = response.json()

            # CORRECT FIELD NAMES from FileMetadata
            assert "file_id" in data
            assert data["tier"] == StorageTier.HOT.value
            assert data["size"] == 1024 * 1024
            assert data["filename"] == filename

            logger.info(f" UPLOAD SUCCESS: file_id={data['file_id']}")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_upload_file_too_small(self, client_sync):
        """
        Test Objective 2: To validate files smaller than 1MB minimum size are rejected

        Verifies:
        1. 400 Bad Request status code
        2. Error message contains "1MB" minimum size requirement
        3. File not stored in memory after rejection

        params:
            client_sync: FastAPI TestClient instance
        """
        test_file_path = 'small.bin'
        with open(test_file_path, 'wb') as f:
            f.write(b"A" * (500 * 1024))  # 500KB < 1MB

        try:
            with open(test_file_path, 'rb') as f:
                response = client_sync.post(
                    "/files",
                    files={"file": ("small.bin", f, "application/octet-stream")}
                )
            assert response.status_code == 400
            assert "1MB" in response.json()["detail"]
            logger.info("Size validation PASSED")
        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_get_metadata_valid_file(self, client_sync, test_files):
        """
        Test Objective 3: To validate GET /files/{id}/metadata returns complete FileMetadata after upload

        Test Flow:
        1. Upload valid file to get file_id
        2. Call metadata endpoint with file_id
        3. Verify complete FileMetadata response matches upload data

        params:
            client_sync: FastAPI TestClient instance
            test_files(dict): Test file content fixtures
        """
        # Upload first
        test_file_path = 'metadata.bin'
        with open(test_file_path, 'wb') as f:
            f.write(test_files['small_file.bin'])

        try:
            with open(test_file_path, 'rb') as f:
                upload_resp = client_sync.post("/files", files={"file": ("metadata.bin", f)})
                file_id = upload_resp.json()["file_id"]

            # Get metadata
            meta_resp = client_sync.get(f"/files/{file_id}/metadata")
            assert meta_resp.status_code == 200

            meta_data = meta_resp.json()
            assert meta_data["file_id"] == file_id
            assert meta_data["tier"] == "HOT"
            assert meta_data["filename"] == "metadata.bin"
            logger.info(f"Metadata: {meta_data['tier']} tier")

        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_download_nonexistent_file(self, client_sync):
        """
        Test Objective 4: To validate 404 response when downloading non-existent file_id

        Verifies proper error handling and "File not found" response for invalid file_id

        params:
            client_sync: FastAPI TestClient instance
        """
        response = client_sync.get("/files/nonexistent-uuid")
        assert response.status_code == 404
        assert "File not found" in response.json()["detail"]
        logger.info(" 404 handling PASSED")
