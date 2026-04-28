## 1. Functional Test Scenarios

- Upload valid file
- Upload file exactly 1MB
- Upload file at 10GB boundary
- Upload file above 10GB
- Upload duplicate file
- Concurrent uploads
- Download valid file
- Download file in cold tier
- Download file with invalid file ID
- Request metadata for valid file
- Request metadata for invalid file ID
- Delete valid file
- Delete invalid file
- Delete file and validate cleanup from metadata and content
- Validate admin stats endpoint
- Validate update last_accessed admin endpoint

## 2. Tiering and System Flow Scenarios

- Hot -> Warm after 31 days inactivity
- Warm -> Cold after second tiering run
- No transition before threshold
- Boundary check at 30 days
- Boundary check at 90 days
- No tiering movement when no files exist
- Re-running tiering when nothing new is eligible
- Priority file stays in HOT tier
- Legal document handling during tiering
- End-to-end flow: upload -> tiering -> download -> metadata -> delete
- Cross-tier validation using system stats

## 3. Fault Injection and Negative Scenarios

- Missing metadata for an existing file
- Missing file content for an existing file
- Tiering with corrupted internal state
- Repeated invalid file access

## 4. Performance Scenarios

- Bulk upload of 100 files
- Bulk tiering of 200 files
