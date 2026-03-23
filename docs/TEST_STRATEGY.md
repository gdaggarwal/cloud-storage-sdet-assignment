# Test Strategy

## Overview
The objective of this test is to validate the core functionality of the Cloud Storage Tiering System. The system manages file storage across different tiers (HOT, WARM, COLD) based on access and defined policies.


## 1. Functional Testing

The following functionalities are covered:

- File upload with valid input (>= 1MB)
- File deletion and verification
- File metadata retrieval
- Tiering process execution via API
- Tier transitions:
  - HOT → WARM after 30 days of inactivity
  - WARM → COLD after 90 days of inactivity


## 2. Edge and Boundary Testing

The following edge cases are tested:

- Uploading a 0-byte file (invalid case)
- Uploading file just under 1MB
- Uploading file exactly 1MB (boundary case)
- Invalid file ID handling for GET and DELETE APIs
- Tiering execution when no files are present

These tests ensure proper validation and error handling.


## 3. Performance and Reliability

Basic performance testing is performed:

- Multiple file uploads sequentially
- Measuring execution time for bulk upload operations

Reliability considerations:

- System should consistently handle repeated API calls
- Data integrity is verified after upload and delete operations
- Tiering logic works correctly across multiple runs

---

## 4. Security Testing

Basic input validation scenarios are tested:

- Invalid file IDs return proper error responses (404)
- File size validation prevents invalid uploads
- API endpoints handle incorrect inputs safely


## Conclusion

The test strategy focuses on validating core functionality, handling edge cases, and ensuring system stability under normal usage conditions. The implemented tests provide good coverage of API behavior and tiering logic.