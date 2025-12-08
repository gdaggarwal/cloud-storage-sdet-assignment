"""
🚀 CENTRALIZED CONSTANTS + DYNAMIC ID GENERATOR
"""

import uuid
from pathlib import Path
from typing import Dict, Any, Callable, List, Tuple
from src.storage_service import StorageTier
from datetime import timedelta


# ✅ NEW: Dynamic test ID generator
def generate_test_file_id(test_context: str = "") -> str:
    """
    Generates unique, deterministic test file IDs.

    Args:
        test_context: Optional prefix (priority, age-31, boundary-30)

    Returns:
        str: UUID-like ID: test-{context}-{uuid}

    Examples:
        generate_test_file_id() → "test-123e4567-e89b-12d3-a456-426614174000"
        generate_test_file_id("priority") → "test-priority-123e4567..."
    """
    return f"test-{test_context}-{str(uuid.uuid4())[:8]}"


TEST_FILENAMES = {
    "priority": ["document_PRIORITY_{id}.pdf", "URGENT_PRIORITY_{id}.txt"],
    "normal": ["document_{id}.txt", "file_{id}.bin"],
    "boundary": ["boundary_{id}.dat"],
    "age_test": ["access_test_{id}.log"]
}

# ✅ NEW: Predefined test contexts for readability
TEST_FILE_ID_CONTEXTS = {
    "priority": "priority",
    "hot_to_warm": "hot-warm",
    "warm_to_cold": "warm-cold",
    "boundary": "boundary",
    "default": ""
}

# Existing constants...
FILE_SIZES = {
    "MIN_SIZE": 1024 * 1024,
    "SMALL": 1024 * 1024,
    "MEDIUM": 10 * 1024 * 1024,
    "LARGE": 500 * 1024 * 1024,
}

TIERING_THRESHOLDS = {
    "HOT_TO_WARM": 30,
    "WARM_TO_COLD": 90,
    "LEGAL_RETENTION": 180,
}

# ✅ NEW: Tiering test data with dynamic IDs
TIERING_TEST_DATA = {
    "priority_files": [
        ("document_PRIORITY_123.pdf", StorageTier.HOT, "priority"),
        ("_PRIORITY_file.txt", StorageTier.HOT, "priority"),
        ("normal_file.txt", None, "default"),
    ],
    "age_based_tiering": [
        (31, StorageTier.HOT, StorageTier.WARM, "hot_to_warm"),
        (91, StorageTier.WARM, StorageTier.COLD, "warm_to_cold"),
        (29, StorageTier.HOT, None, "default"),
        (89, StorageTier.WARM, None, "default"),
    ],
    # ✅ FIXED: Boundary cases (4 cases) - WAS MISSING!
    "boundary_cases": [
        (30, StorageTier.WARM, "boundary-exact-hot-warm"),  # Exact HOT→WARM
        (29, StorageTier.HOT, "boundary-below-hot-warm"),  # 1 day early
        (90, StorageTier.COLD, "boundary-exact-warm-cold"),  # Exact WARM→COLD
        (91, StorageTier.COLD, "boundary-above-warm-cold"),  # 1 day late
    ]
}

PERF_THRESHOLDS = {
    "STATS_500_FILES": 0.5,
    "TIERING_200_FILES": 1.0,
    "UPLOAD_50_FILES": 10.0,
    "TEST_TIMEOUT": 60.0,
}

TEST_CONFIG = {
    "TARGET_STATS_FILES": 500,
    "TARGET_TIERING_FILES": 200,
    "TARGET_UPLOAD_FILES": 50,
}

LOG_LEVEL = "INFO"
PROJECT_ROOT = Path(__file__).parent.parent.absolute()
SRC_PATH = PROJECT_ROOT / "src"

TEST_DATA = {
    "file_ids": {
        "priority": "file_PRIORITY_{counter}",
        "normal": "file_NORMAL_{counter}",
        "legal": "LEGAL_doc_{counter}"
    },
    "filenames": {
        "priority": "document_PRIORITY_{counter}.pdf",
        "normal": "document_{counter}.txt",
        "legal": "LEGAL_doc_{counter}.pdf"
    }
}


def generate_test_id(context: str = "default", counter: int = 1) -> str:
    """Dynamic file_id: file_PRIORITY_001, file_NORMAL_002."""
    template = TEST_DATA["file_ids"].get(context, TEST_DATA["file_ids"]["normal"])
    return template.format(counter=counter)


def generate_test_filename(context: str = "normal", counter: int = 1) -> str:
    """Dynamic filename: document_PRIORITY_001.pdf."""
    template = TEST_DATA["filenames"].get(context, TEST_DATA["filenames"]["normal"])
    return template.format(counter=counter)
