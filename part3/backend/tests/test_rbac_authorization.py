import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import crud, auth, schemas

client = TestClient(app)

@pytest.fixture
def patient1_token():
    res = client.post("/api/v1/auth/login", json={"username": "patient1", "password": "patient123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture
def doctor1_token():
    res = client.post("/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture
def pharm1_token():
    res = client.post("/api/v1/auth/login", json={"username": "pharm1", "password": "pharm123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture
def staff1_token():
    res = client.post("/api/v1/auth/login", json={"username": "staff1", "password": "staff123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


# ── TEST 1: Patient logs in & accesses permitted patient resources ───────────────
def test_1_patient_access_own_resources(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res = client.get("/api/v1/patients/PAT-000001", headers=headers)
    assert res.status_code == 200
    assert res.json()["patient_id"] == "PAT-000001"

    res_visits = client.get("/api/v1/patients/PAT-000001/visits", headers=headers)
    assert res_visits.status_code == 200

    res_docs = client.get("/api/v1/patients/PAT-000001/documents", headers=headers)
    assert res_docs.status_code == 200


# ── TEST 2: Patient attempts doctor queue / summary -> 403 Forbidden ────────────
def test_2_patient_attempt_doctor_endpoints_denied(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res_queue = client.get("/api/v1/doctor/queue", headers=headers)
    assert res_queue.status_code == 403

    res_summary = client.get("/api/v1/doctor/patients/PAT-000001/summary", headers=headers)
    assert res_summary.status_code == 403


# ── TEST 3: Patient attempts pharmacist endpoints -> 403 Forbidden ──────────────
def test_3_patient_attempt_pharmacist_endpoints_denied(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res_unverified = client.get("/api/v1/documents/unverified", headers=headers)
    assert res_unverified.status_code == 403

    res_verify = client.post("/api/v1/documents/DOC-000001/verify", headers=headers, json={"verified": True})
    assert res_verify.status_code == 403


# ── TEST 4: Patient attempts staff / administrative endpoints -> 403 Forbidden ──
def test_4_patient_attempt_staff_endpoints_denied(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res_create = client.post("/api/v1/patients", headers=headers, json={"name": "Attacker", "phone": "1234567890"})
    assert res_create.status_code == 403

    res_cancel = client.post("/api/v1/visits/VIS-000001/cancel", headers=headers)
    assert res_cancel.status_code == 403


# ── TEST 5: Doctor accesses doctor-specific endpoints -> 200 Success ─────────────
def test_5_doctor_authorized_access(doctor1_token):
    headers = {"Authorization": f"Bearer {doctor1_token}"}
    res_queue = client.get("/api/v1/doctor/queue", headers=headers)
    assert res_queue.status_code == 200

    res_dictate = client.post("/api/v1/prescriptions/voice-dictate", headers=headers, json={
        "patient_id": "PAT-000001",
        "visit_id": "VIS-000001",
        "doctor_id": "DOC-000001",
        "transcript": "Paracetamol 500mg once daily"
    })
    assert res_dictate.status_code == 200


# ── TEST 6: Patient A requests Patient B's records -> 403 Forbidden ──────────────
def test_6_patient_idor_other_patient_record_denied(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    # patient1 is PAT-000001. Requesting PAT-000002 must be rejected with 403.
    res = client.get("/api/v1/patients/PAT-000002", headers=headers)
    assert res.status_code == 403

    res_visits = client.get("/api/v1/patients/PAT-000002/visits", headers=headers)
    assert res_visits.status_code == 403

    res_docs = client.get("/api/v1/patients/PAT-000002/documents", headers=headers)
    assert res_docs.status_code == 403

    res_rx = client.get("/api/v1/patients/PAT-000002/prescriptions", headers=headers)
    assert res_rx.status_code == 403


# ── TEST 7: Patient A requests Patient B's visit -> 403 Forbidden ────────────────
def test_7_patient_idor_other_patient_visit_denied(patient1_token, doctor1_token):
    # Register patient 2
    reg_res = client.post("/api/v1/patients/register", json={
        "full_name": "Bob Patient",
        "username": "bob_patient_idor",
        "password": "password123",
        "date_of_birth": "1990-05-15",
        "gender": "Male",
        "phone": "9876543210"
    })
    if reg_res.status_code == 201:
        bob_pid = reg_res.json()["patient_id"]
    else:
        # Already registered
        bob_pid = "PAT-000002"

    doc_headers = {"Authorization": f"Bearer {doctor1_token}"}
    v_res = client.post("/api/v1/visits", headers=doc_headers, json={
        "patient_id": bob_pid,
        "department": "Cardiology"
    })
    assert v_res.status_code == 200, f"Failed creating visit: {v_res.text}"
    other_visit_id = v_res.json()["visit_id"]

    # patient1 (PAT-000001) attempting to access Bob's visit must be 403
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res = client.get(f"/api/v1/visits/{other_visit_id}", headers=headers)
    assert res.status_code == 403

    res_complete = client.post(f"/api/v1/visits/{other_visit_id}/complete", headers=headers)
    assert res_complete.status_code == 403


# ── TEST 8: Patient A attempts clinical session for Patient B -> 403 Forbidden ───
def test_8_patient_cannot_start_session_for_other_patient(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res = client.post("/api/v1/history/session/start", headers=headers, json={
        "patient_id": "PAT-000002",
        "visit_id": "VIS-000001",
        "language": "en"
    })
    assert res.status_code == 403


# ── TEST 9: Patient A attempts RAG query for Patient B -> 403 Forbidden ──────────
def test_9_patient_cannot_query_rag_for_other_patient(patient1_token):
    headers = {"Authorization": f"Bearer {patient1_token}"}
    res = client.post("/api/v1/patients/PAT-000002/query", headers=headers, json={
        "patient_id": "PAT-000002",
        "query": "What medications am I taking?"
    })
    assert res.status_code == 403


# ── TEST 10: Unauthenticated user requests protected API -> 401 Unauthorized ────
def test_10_unauthenticated_request_rejected():
    res1 = client.get("/api/v1/patients/PAT-000001")
    assert res1.status_code == 401

    res2 = client.get("/api/v1/doctor/queue")
    assert res2.status_code == 401

    res3 = client.get("/api/v1/documents/unverified")
    assert res3.status_code == 401


# ── TEST 11: Pharmacist accesses unverified documents -> 200 Success ─────────────
def test_11_pharmacist_authorized_access(pharm1_token):
    headers = {"Authorization": f"Bearer {pharm1_token}"}
    res = client.get("/api/v1/documents/unverified", headers=headers)
    assert res.status_code == 200


# ── TEST 12: Staff accesses doctor queue -> 200 Success ──────────────────────────
def test_12_staff_authorized_queue_access(staff1_token):
    headers = {"Authorization": f"Bearer {staff1_token}"}
    res = client.get("/api/v1/doctor/queue", headers=headers)
    assert res.status_code == 200
