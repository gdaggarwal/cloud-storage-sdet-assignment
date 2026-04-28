from fastapi.testclient import TestClient
from src.storage_service import app, files_metadata, files_content
import pytest


@pytest.fixture(autouse=True)
def reset_storage():
    files_metadata.clear()
    files_content.clear()

@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_file():
    return ("test.txt", b"x" * (2 * 1024 * 1024))  # 2MB
