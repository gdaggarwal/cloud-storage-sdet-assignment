# Test Strategy - Cloud Storage Tiering System

## What I'm Testing

This document explains the details test strategy for the cloud storage tiering system that manages the files accrss three storage tiers named HOT, WARM, COLD.

The main goal is to assure the system handles all the operations correctly and maintains the data integrity and reliablity under various cases.

## Test Scenarios

### FUnctional Tests

**Upload a file (POST /files)**
- Upload a file that is the right size (between 1MB and 10GB)
- Upload a file that is less than 1MB (you should get a 400 error)
- Upload a file that is bigger than 10GB (you should get a 400 error)
- Upload a file that is exactly 1MB (boundary test)
- Upload a file that is exactly 10GB (boundary test)
- Upload a file that is 1MB minus 1 byte (it should fail)
- Upload a file that is 10GB plus 1 byte (it should fail)
- Upload file just below the lower limit
- Check that the uploaded file is in the HOT tier
- Make sure the file's metadata is stored correctly

**Download File (GET /files/{fileId})**
- Get an existing file
- Download a file that doesn't exist (you'll get a 404 error)
- Download with a file_id format that is not valid
- Check that the last_accessed timestamp is updated after the download

**File Metadata (GET /files/{fileId}/metadata)**
- Get metadata for a file that already exists
- Get metadata for a file that doesn't exist (expect a 404 error)
- Check that all metadata fields are there and correct

**Delete File (DELETE /files/{fileId})**
- Remove the file that is already there
- Remove file that doesn't exist (you'll get a 404 error)
- Check that the file and metadata have been deleted from storage

**The Tiering Process (POST /admin/tiering/run)**
- Files that haven't been opened in 30 days move from HOT to WARM- Files that haven't been opened in 29 days stay in HOT (boundary test)
- Files that haven't been opened in 31 days go to WARM
- Files that haven't been opened in 90 days go from WARM to COLD
- Files not accessed for 89 days remain in WARM (boundary test)
- Files that haven't been opened in 91 days move to COLD
- Files in the COLD tier don't move on their own
- Files with "_PRIORITY_" in their name stay in the HOT tier no matter how old they are
- The WARM tier keeps files with the "LEGAL_" prefix for 180 days instead of 90.
- Test priority files that are more than 30 days old (should stay in HOT)
- Check legal papers in the WARM tier that are between 90 and 180 days old

**System Statistics (GET /admin/stats)**
- Get statistics without any files in the system
- Get statistics from files in different tiers
- Check the counts for total_files, total_size, and per-tier## Tests of Performance

### Performance Tests
- Upload 100 files at the same time
- Download 100 files at the same time
- Use 1000 files to run the tiering process
- Check how long it takes to respond to all requests## Tests for Concurrency

### Concurrency Tests
- Uploading multiple files at the same time
- Uploading and downloading at the same time
- File download during tiering process execution
- Multiple downloads of the same file

### Fault Injection Tests
- Use corupted metadata to test behavour
- During the upload of file, simulate a storage failure 
- During the download of file, simulate a storage failure 

## Data for Testing

**File Sizes**
- 500KB
- 1MB
- 5MB
- 10GB
- 11GB
- 0.9 MB

**Files Name**:
- normal_file.txt
- test_PRIORITY_file.txt
- LEGAL_document.pdf
- file_with_special_chars_@#$`.txt

Time scenarios (using the update-last-accessed endpoint):
- Files 0, 29, 30, 31, 89, 90, 91, and 180 days old

Things that could be broken:
- Concurrency: no locking, which could lead to race conditions
- Files in COLD can't go back up, even if you use them a lot.
- What happens if you download a file at the same time as tiering?
- No checks on the length of the filename or special characters
- If you restart, everything in memory is lost.

Success Criteria
- All API endpoints have been tested, both for happy paths and errors.
- Edge cases are covered (limits, special rules)
- Found and wrote down all the bugs
- Tests that run in CI/CD
- Coverage is more than 80%