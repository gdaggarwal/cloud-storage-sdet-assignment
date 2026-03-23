# Bug Report

## Title
Files in COLD tier are not going back to WARM & HOT tier after accessing them


## Description
As mensioned in the requirement, frequently accessed files should change the tiers (Cold → Warm → Hot).
The issue is files in the COLD tier are not moving into another tier even after access.


## Steps to Reproduce
1. Upload a file (size > 1MB)
2. Update last accessed to simulate 90+ days:
   POST /admin/files/{file_id}/update-last-accessed
3. Run tiering:
   POST /admin/tiering/run
4. Verify file is in COLD tier
5. Access the file using:
   GET /files/{file_id}
6. Run tiering again
7. Check metadata:
   GET /files/{file_id}/metadata


## Expected Result
File should move from COLD → WARM → HOT after access.


## Actual Result
File remains in COLD tier even after access and tiering run.
