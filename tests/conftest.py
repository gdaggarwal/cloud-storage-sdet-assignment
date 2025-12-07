"""
This file acts as centralized pytest configuration module that provides test data,test client and test isolation
for test

Methods provided :
1. test_files(): This method will generate test files for upload testing scenarios
2. client_sync(): This method will created and manages FAST API TestClient for synchronous API endpoint testing
3. reset_storage(): This function will reset the storage to empty state before/ after every test

"""

import pytest
import logging
from constants import TEST_FILENAMES, LOG_LEVEL,generate_test_file_id
from src.storage_service import app, files_metadata, files_content
from fastapi.testclient import TestClient

# Configure logging from constants
logging.basicConfig(level=getattr(logging, LOG_LEVEL), format='%(asctime)s [%(name)s] %(levelname)s %(message)s')
logger = logging.getLogger(__name__)


@pytest.fixture(scope="session")
def test_files():
    """
    This method will generate test files for upload testing scenarios
    returns:
        Dict[str, bytes]: Dictionary mapping filename to binary content
        example: {'small_file.bin': b'AAAA...'}
    """
    logger.info("🗂️ Generating test files")
    from constants import FILE_SIZES
    return {
        'small_file.bin': b'A' * FILE_SIZES["SMALL"]
    }


@pytest.fixture(scope="function")
def client_sync():
    """
    This method will created and manages FAST API TestClient for synchronous API endpoint testing
    """
    logger.debug("Starting TestClient server for endpoint testing")
    client = TestClient(app)
    yield client
    client.close()
    logger.debug(" Closing TestClient server after endpoint testing")


@pytest.fixture(scope="function", autouse=True)
def reset_storage():
    """
    This function will reset the storage to empty state before/ after every test
    """
    logger.debug("Resetting storage to empty state")
    files_metadata.clear()
    files_content.clear()


@pytest.fixture
def test_filename(request: pytest.FixtureRequest, test_context: str = "default") -> str:
    """
    Generates context-specific, unique test filenames.

    Args:
        request: pytest fixture request (auto-injected)
        test_context: "priority", "normal", "boundary", "age_test"

    Returns:
        str: "document_PRIORITY_test123.pdf" or "access_test_abc123.log"
    """

    templates = TEST_FILENAMES.get(test_context, TEST_FILENAMES["normal"])
    template = templates[0]

    # Generate unique ID
    file_id_short = generate_test_file_id(test_context)[-8:]

    # Format with unique ID
    return template.format(id=file_id_short)
