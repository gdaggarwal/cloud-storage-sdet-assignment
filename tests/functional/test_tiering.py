import pytest

def test_hotTOWarm(upload_helper, client) :
    res = upload_helper()
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 31})

    tier_res = client.post("/admin/tiering/run")
    assert tier_res.json()["files_moved"] == 1

    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "WARM"

def test_hot_at_29Days(upload_helper, client) :
    res = upload_helper()
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 29})

    tier_res = client.post("/admin/tiering/run")
    assert tier_res.json()["files_moved"] == 0

    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "HOT"

def test_warmToCold(upload_helper, client) :
    res = upload_helper()
    file_id = res.json()["file_id"]

    # move to WARM first
    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 31})
    client.post("/admin/tiering/run")

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 91})
    tier_res = client.post("/admin/tiering/run")
    assert tier_res.json()["files_moved"] == 1

    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "COLD"

def test_warm_at89days(upload_helper, client) :
    res = upload_helper()
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 31})
    client.post("/admin/tiering/run")

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 89})
    tier_res = client.post("/admin/tiering/run")
    assert tier_res.json()["files_moved"] == 0

    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "WARM"

def test_priority_file(upload_helper, client) :
    res = upload_helper(name="xyz_PRIORITY_doc.txt")
    file_id = res.json()["file_id"]

    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 60})
    client.post("/admin/tiering/run")
    
    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "HOT"

def test_legal_doc(upload_helper, client):
    resp = upload_helper(name="LEGAL_contract.pdf")
    file_id = resp.json()["file_id"]
    
    # move to WARM
    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 31})
    client.post("/admin/tiering/run")
    
    # set to 120 days should stay in WARM
    client.post(f"/admin/files/{file_id}/update-last-accessed", json={"days_ago": 120})
    client.post("/admin/tiering/run")
    
    meta = client.get(f"/files/{file_id}/metadata").json()
    assert meta["tier"] == "WARM"
