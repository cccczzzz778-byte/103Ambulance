import os
from pathlib import Path

TEST_DB = Path(__file__).parent / "test103.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["SEED_DEMO"] = "true"
os.environ["SECRET_KEY"] = "test-secret-which-is-longer-than-32-bytes-103"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def auth(client, username, password):
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_workflow():
    with TestClient(app) as client:
        disp = auth(client, "dispatcher", "Dispatch103!")
        brig = auth(client, "brigade01", "Brigade103!")
        dpm = auth(client, "dpm1", "Dpm103!")

        brs = client.get("/api/v1/brigades", headers=disp).json()
        facs = client.get("/api/v1/facilities", headers=disp).json()
        brigade_id = next(x["id"] for x in brs if x["code"] == "01")
        facility_id = facs[0]["id"]

        r = client.post("/api/v1/calls", headers=disp, json={
            "patient_name": "Test Bemor", "patient_age": 55,
            "address": "Buxoro shahar", "district": "Buxoro",
            "complaint": "Ko‘krak og‘rig‘i", "priority": 1,
        })
        assert r.status_code == 200, r.text
        call_id = r.json()["id"]

        r = client.post(f"/api/v1/calls/{call_id}/assign", headers=disp, json={"brigade_id": brigade_id})
        assert r.status_code == 200, r.text

        for status in ["EN_ROUTE", "ARRIVED", "PATIENT_ACCEPTED"]:
            r = client.post(f"/api/v1/calls/{call_id}/status", headers=brig, json={"status": status})
            assert r.status_code == 200, r.text

        r = client.put(f"/api/v1/calls/{call_id}/clinical", headers=brig, json={
            "preliminary_diagnosis": "O‘tkir koronar sindrom", "systolic_bp": 90,
            "diastolic_bp": 60, "pulse": 110, "spo2": 92,
        })
        assert r.status_code == 200, r.text
        assert r.json()["preliminary_diagnosis"] == "O‘tkir koronar sindrom"

        r = client.post(f"/api/v1/calls/{call_id}/status", headers=brig, json={"status": "TO_FACILITY", "facility_id": facility_id})
        assert r.status_code == 200, r.text

        r = client.post(f"/api/v1/brigades/{brigade_id}/location", headers=brig, json={
            "lat": 39.77, "lon": 64.43, "speed_kmh": 45, "call_id": call_id,
        })
        assert r.status_code == 200, r.text

        # dpm1 user is tied to first seeded facility
        if facility_id == 1:
            r = client.post(f"/api/v1/calls/{call_id}/status", headers=dpm, json={"status": "HANDED_OVER"})
        else:
            r = client.post(f"/api/v1/calls/{call_id}/status", headers=disp, json={"status": "HANDED_OVER"})
        assert r.status_code == 200, r.text

        r = client.post(f"/api/v1/calls/{call_id}/status", headers=disp, json={"status": "COMPLETED"})
        assert r.status_code == 200, r.text
        assert r.json()["status"] == "COMPLETED"

        summary = client.get("/api/v1/dashboard", headers=disp)
        assert summary.status_code == 200
        assert summary.json()["completed"] >= 1

        tvh = auth(client, "tv", "Tv103!")
        tv = client.get("/api/v1/tv", headers=tvh)
        assert tv.status_code == 200
        assert "patient_name" not in tv.text
