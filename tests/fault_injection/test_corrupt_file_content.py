import pytest
from src.storage_service import files_content

@pytest.mark.xfail(reason="Known bug: download raises KeyError when file content is missing")
def test_missing_file_content(client, sample_file):
    upload = client.post("/files", files={"file": sample_file})
    file_id = upload.json()["file_id"]

    # simulate corruption
    del files_content[file_id]

    response = client.get(f"/files/{file_id}")

    assert response.status_code in [404, 500]
