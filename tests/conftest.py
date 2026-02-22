import pytest
import io
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi.testclient import TestClient
from src.storage_service import app, files_metadata, files_content

# Clean the storage between tests
@pytest.fixture(autouse=True)
def cleanup():
    files_metadata.clear()
    files_content.clear()
    yield
    files_metadata.clear()
    files_content.clear()

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def make_file():
    #Generate files with specific sizes
    def _make(size, name="test.txt"):
        data = b"a" * size
        return io.BytesIO(data), name
    return _make

@pytest.fixture
def upload_helper(client, make_file):
    # upload files in tests
    def _do_upload(size=5*1024*1024, name="test.txt"):
        f, fname = make_file(size, name)
        resp = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
        return resp
    return _do_upload
