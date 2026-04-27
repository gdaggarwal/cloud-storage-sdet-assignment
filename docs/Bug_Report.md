# Bug Report - File Storage Tiering System

This document lists bugs found during validation of Disk Tiering System. 

## Bug 1: Tiering does not support multi-step transition in single run

## Summary
Files do not move from HOT to COLD directly even when age exceeds 90 days in one tiering run.

## Severity
Low / Design issue (not a functional failure)

## Steps to Reproduce
1. Upload a file (starts in HOT tier)
2. Set last_accessed to 95 days ago
3. Call `/admin/tiering/run` once
4. Check file metadata

## Expected Result
File should move from HOT -> COLD in a single tiering run since it exceeds 90 days.

## Actual Result
File moves only from HOT -> WARM and stays in WARM tier.
System processes the tier movement in a single step per run (one tier at a time). Multi-tier jumps are not supported in the current flow.

## Impact
Requires multiple runs to reach final tier


## Bug 2: KeyError when file content is missing

## Summary
When the file metadata exists but the file content is missing in `files_content`, the API throws a `KeyError`.

## Severity
High

## Steps to Reproduce
1. Upload a file
    upload = client.post("/files", files={"file": sample_file})
2. Extract `file_id` from response.
    file_id = upload.json()["fileId"]
3. Manually delete file content
    del files_content[file_id]
4. Call download API:
    response = client.get(f"/files/{file_id}")

## Expected Result
API should return a error response.
404 File not found OR 500 File corrupted

## Actual Result
KeyError: <file_id>

## Impact
Breaks API stability
Causes unhandled exception
Breaks system stability during partial corruption

## Root Cause
The API directly accesses:
    files_content[file_id]
without checking if the key exists.

## Suggested Fix
```python
if file_id not in files_content:
    raise HTTPException(status_code=500, detail="File content missing or corrupted")
```

## Enhancement 1: Metadata fetch should update last_accessed

## Summary
The metadata behavior expects `last_accessed` to be refreshed whenever metadata is fetched, but the current metadata endpoint only returns stored metadata without updating it.

## Severity
Enhancement

## Related Test
`test_metadata_last_accessed_update`

## Steps to Reproduce
1. Upload a file using `POST /files`
2. Capture the returned `file_id`
3. Call `GET /files/{file_id}/metadata`
4. Note the `last_accessed` value
5. Call `GET /files/{file_id}/metadata` again
6. Compare the second `last_accessed` value with the first one

## Actual Result
`last_accessed` value remains unchanged across metadata requests.

## Suggested Fix
```python
@app.get("/files/{file_id}/metadata", response_model=FileMetadata)
async def get_file_metadata(file_id: str):
    if file_id not in files_metadata:
        raise HTTPException(status_code=404, detail="File not found")

    files_metadata[file_id].last_accessed = datetime.utcnow()
    return files_metadata[file_id]
```

## Enhancement 2: Invalid file format validation

## Summary
The current implementation accepts unsupported file formats because there is no file format validation.

## Severity
Medium / Enhancement

## Related Test
`test_upload_invalid_file_format`

## Steps to Reproduce
1. Upload the file of unsupported extension like `.exe` in using `POST /files`
2. Check the API response

## Expected Result
Uploading an unsupported file format should return `400 Bad Request`.

## Actual Result
The system currently accepts the file because format validation is not implemented.

## Suggested Fix
- Add a supported file format allowlist or validation rule
```python
allowed_extensions = {".txt", ".pdf", ".json", ".csv"}
file_ext = os.path.splitext(file.filename)[1].lower()

if file_ext not in allowed_extensions:
    raise HTTPException(status_code=400, detail="Unsupported file format")
```
