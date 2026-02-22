import pytest

#upload file test
def test_valid_file(client, make_file):
    f, fname = make_file(5*1024*1024, "doc.txt")
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})

    assert res.status_code == 201
    data = res.json()
    assert "file_id" in data
    assert data["tier"] == "HOT"

def test_below_limit_file(client, make_file) :
    #1MB is the lower valid limit so will use 500MB
    f, fname = make_file(500*1024)
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
    assert res.status_code ==400

def test_exceed_limit_file(client, make_file) :
    #11gb file that is above the upper limit of 10gb
    f, fname = make_file(11*1024*1024*1024)
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
    assert res.status_code ==400

def test_lower_limit(client, make_file) :
    #1MB is the lower limit
    f, fname = make_file(1024*1024)
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
    assert res.status_code ==201

def test_upper_limit(client, make_file):
    #10GB upper limit
    f, fname = make_file(10*1024*1024*1024)
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
    assert res.status_code ==201

def test_just_below_lower_limit(client, make_file) :
    f, fname = make_file(9*1024)
    res = client.post("/files", files={"file": (fname, f, "application/octet-stream")})
    assert res.status_code ==400



#Download file test
def test_download_existingFile(upload_helper, client) :
    upload = upload_helper()
    file_id = upload.json()["file_id"]

    res = client.get(f"/files/{file_id}")
    assert res.status_code == 200

def test_non_exist_file(client) :
    res = client.get("/files/xyz")
    assert res.status_code == 404

def test_accessTimeUpdate(upload_helper, client) :
    upload = upload_helper()
    file_id = upload.json()["file_id"]

    #get meta data for file upload
    meta1 = client.get(f"/files/{file_id}/metadata").json()
    #access the file to update the meta data
    client.get(f"/files/{file_id}")
    #get the updated meta data
    meta2 = client.get(f"/files/{file_id}/metadata").json()

    assert meta2["last_accessed"] >= meta1["last_accessed"]


#Metadata tests
def test_getMetadata(upload_helper, client) :
    upload = upload_helper()
    file_id = upload.json()["file_id"]

    meta_res = client.get(f"/files/{file_id}/metadata")
    assert meta_res.status_code == 200

    meta = meta_res.json()
    assert meta["file_id"] == file_id

def test_metadata_notFound(client):
    meta_res = client.get("/files/fake-id/metadata")
    assert meta_res.status_code == 404


#Delete tests

def test_file_deletion(upload_helper, client) :
    upload = upload_helper()
    file_id = upload.json()["file_id"]

    res = client.delete(f"/files/{file_id}")
    assert res.status_code == 204

    res = client.get(f"/files/{file_id}")
    assert res.status_code == 404

def test_deletion_nonExistentFile(client) :
    res = client.delete(f"/files/xyy")
    assert res.status_code == 404






    






