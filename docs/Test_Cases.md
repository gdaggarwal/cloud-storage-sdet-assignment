## Overview
This document contains detailed test cases for validating Disk Tiering System. It covers API functionality, tier transitions, edge cases, negative scenarios, performance, and data integrity.

# Test Cases

## Functional Testing

### POST /files (Upload File)

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_POST_01 | Upload API | Valid file upload | 1. Call POST /files 2. Upload file | File size: 5MB | File uploaded successfully, file ID generated | `test_upload_valid_file` | Implemented |
| TC_POST_02 | Upload API | Minimum boundary case | Upload file | File size: 1MB | File accepted successfully | `test_upload_minimum_size_file` | Implemented |
| TC_POST_03 | Upload API | Maximum boundary case | Upload file | File size: 10GB | File accepted successfully | `test_upload_maximum_size_file` | Implemented |
| TC_POST_04 | Upload API | Below minimum size | Upload file | File size: 0.9MB | Request rejected with error | `test_upload_small_file` | Implemented |
| TC_POST_05 | Upload API | Above maximum size | Upload file | File size: 10.1GB | Request rejected with error | `test_upload_above_maximum_size_file` | Implemented |
| TC_POST_06 | Upload API | Duplicate file upload | Upload same file twice | Same file | System handles duplicate | `test_upload_duplicate_file` | Implemented |
| TC_POST_07 | Upload API | Concurrent uploads | Trigger multiple uploads | 10+ files | All uploads processed successfully | `test_concurrent_uploads` | Implemented |

### GET /files/{fileId} (Download File)

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_GET_01 | Download API | Valid file download | Call GET API | Valid file ID | File downloaded successfully | `test_download_file` | Implemented |
| TC_GET_02 | Download API | Invalid file ID | Call GET API | Random ID | 404 Not Found | `test_download_invalid_file` | Implemented |
| TC_GET_04 | Download API | File in cold tier | Download file | File ID | File retrieved successfully | `test_download_file_from_cold_tier` | Implemented |

### GET /files/{fileId}/metadata

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_META_01 | Metadata API | Valid metadata retrieval | Fetch metadata | File ID | Correct metadata returned | `test_metadata_retrieval_valid_file` | Implemented |
| TC_META_02 | Metadata API | Invalid file ID | Fetch metadata | Invalid ID | 404 Not Found | `test_metadata_invalid_file` | Implemented |
| TC_META_04 | Metadata API | Last accessed update | Fetch metadata | File ID | Last accessed timestamp updated | `test_metadata_last_accessed_update` | Exists but marked xfail - Enhancement to be worked on |

### DELETE /files/{fileId}

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_DEL_01 | Delete API | Valid file deletion | Call DELETE API | File ID | File deleted successfully | `test_delete_file` | Implemented |
| TC_DEL_02 | Delete API | Invalid file ID deletion | Call DELETE API | Invalid ID | 404 Not Found | `test_delete_invalid_file` | Implemented |
| TC_DEL_03 | Delete API | Post-delete access | Try GET API | Same ID | File not found error | `test_delete_file` | Implemented |
| TC_DEL_04 | Delete API | Tier cleanup validation | Delete file | File ID | File removed from all tiers | `test_delete_file_cleans_up_storage` | Implemented |

## Integration Testing

### Tier Transition Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_TIER_01 | Tier Engine | Hot -> Warm transition | Trigger tier evaluation | Age = 30 days | File moved to warm tier | `test_tiering_hot_to_warm` | Implemented |
| TC_TIER_02 | Tier Engine | Warm -> Cold transition | Trigger tier evaluation | Age = 90 days | File moved to cold tier | `test_tiering_warm_to_cold` | Exists but marked xfail |
| TC_TIER_03 | Tier Engine | Before threshold check | Trigger evaluation | Age = 29 days | File remains in hot tier | `test_tiering_before_threshold` | Implemented |

## Negative Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_NEG_01 | Upload API | Invalid file format | Upload invalid file | Unsupported format | Error returned | `test_upload_invalid_file_format` | Exists but marked xfail - Enhancement to be worked on |
| TC_NEG_02 | Download API | Non-existent file download | Call GET API | Invalid ID | 404 Not Found | `test_download_invalid_file` | Implemented |
| TC_NEG_03 | Delete API | Delete non-existent file | Call DELETE API | Invalid ID | 404 Not Found | `test_delete_invalid_file` | Implemented |
| TC_NEG_04 | Metadata API | Missing file metadata request | Fetch metadata | Invalid ID | 404 Not Found | `test_metadata_invalid_file` | Implemented |

## System Testing

### Admin API Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_ADMIN_01 | Tiering Admin API | Trigger tiering run | Call POST /admin/tiering/run | N/A | Files moved successfully | `test_tiering_hot_to_warm` | Implemented |
| TC_ADMIN_02 | Tiering Admin API | No eligible files | Run tiering | Empty system | filesMoved = 0 | `test_tiering_no_files` | Implemented |
| TC_ADMIN_03 | Stats API | Get system stats | Call GET /admin/stats | N/A | Correct file counts per tier | `test_stats_empty_system`, `test_stats_after_upload` | Implemented |
| TC_ADMIN_04 | Update Last Accessed API | Update last_accessed field | Call POST /admin/files/{fileId}/update-last-accessed | days_ago = 15 | last_accessed updated successfully | `test_update_last_accessed_admin_endpoint` | Implemented |

## Security Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_SEC_01 | API Access | Repeated invalid file access | Call GET API repeatedly | Invalid ID | 404 Not Found | `test_repeated_invalid_file_access` | Implemented |

## Performance Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_PERF_01 | Upload API | Bulk upload load | Upload multiple files | 100 files | System handles load | `test_bulk_upload` | Implemented |
| TC_PERF_02 | Tier Engine | Migration under load | Trigger tiering | 200 files | Acceptable processing time | `test_tiering_scalability` | Implemented |

## Data Integrity Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_DATA_01 | Tier Engine | File consistency check | Trigger tier move | Any file | File content unchanged | `test_full_system_flow` | Implemented |
| TC_DATA_02 | Metadata | Metadata consistency | Fetch metadata after migration | File ID | Correct tier + timestamps | `test_full_system_flow` | Implemented |
| TC_DATA_03 | System Integrity | Cross-tier validation | Check all tiers | System scan | File exists in only one tier | `test_cross_tier_validation` | Implemented |

## Fault Injection Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_FAULT_01 | Metadata API | Missing metadata request | Delete metadata entry manually | Valid file ID | 404 Not Found | `test_missing_metadata` | Implemented |
| TC_FAULT_02 | Download API | Missing file content | Delete content entry manually | Valid file ID | 404 / 500 or error response | `test_missing_file_content` | Implemented |
| TC_FAULT_03 | Tier Engine | Tiering with corrupted state | Delete metadata entry before tiering | Valid file ID | Tiering run should not crash | `test_tiering_with_corruption` | Implemented |

## Edge Case Testing

| Test ID | Module | Scenario | Test Steps | Test Data | Expected Result | Related Test Function | Status |
|--------|--------|----------|---------------|------------|-----------------|-----------------------|--------|
| TC_EDGE_01 | Tier Engine | Boundary time check | Evaluate at exact threshold | 30/90 days | Correct tier transition | `test_tiering_boundary_30_days`, `test_tiering_boundary_90_days` | Implemented |
| TC_EDGE_02 | Upload API | Extreme file size boundary | Upload file | 0.9MB / 10.1GB | Proper rejection | `test_upload_small_file`, `test_upload_above_maximum_size_file` | Implemented |
| TC_EDGE_04 | Access Pattern | Frequent access promotion | Simulate access spikes | 10+ accesses/day | Promotion to higher tier | `test_frequent_access_promotion` | Exists but marked xfail - Enhancement to be worked on |
