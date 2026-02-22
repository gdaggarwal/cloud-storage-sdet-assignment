# Bug Reports and Improvment Suggestions

## Bug 1

**Title:** Unused and incorrect Functions

**Severity:** HIGH/CRITICAL

**Description:**  
There are two functions in the FileMetaData class that are never used and have incorrect logic since they use file_id rather than filename, rendering them useless.

**Location:**  
- File: `src/storage_service.py`
- Lines: 35-41 (method definitions)
- Lines: 171-181 (actual working logic)


## Bug 2

**Title:** Race Condition in File delete route

**Severity:** HIGH/CRITICAL

**Description:**  
The file deletion process involves two steps that are not synchronised, which may result in problems with data integrity and consistency.

**Steps to reproduce**
### Step 1 : Upload a file and note the file ID.
### Step 2 : Delete the file from several threads by sending multiple concurrent DELETE requests.
### Step 3 : Look for any possible data discrepancies between the content and file metadata.

**Potential Issues**

### A : Metadata is deleted, after that thread failed and content is still there, so it can cause orphaned content and memory leak issues

### B : Another thread tries to download a file during deletion process and get 404 rror but still content exists