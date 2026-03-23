"""
Common test configuration and fixtures.
"""

import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest

from fastapi.testclient import TestClient
from src.storage_service import app


@pytest.fixture
def client():
    """
    Fixture to create a test client for the FastAPI app.
    """
    return TestClient(app)
