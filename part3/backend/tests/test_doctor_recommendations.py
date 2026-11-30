import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app import models, crud
from app.database import get_db, SessionLocal
from app.services.recommendation_service import DoctorRoutingService, seed_hospital_and_routing_data

client = TestClient(app)

@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    seed_hospital_and_routing_data(session)
    yield session
    session.close()

def get_auth_headers(username="doctor1", password="doctor123"):
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_seed_hospital_and_doctors_present(db: Session):
    """Verify master hospital and doctors are seeded correctly."""
    hosp = db.query(models.Hospital).filter(models.Hospital.hospital_id == "HOSP-001").first()
    assert hosp is not None
    assert hosp.hospital_name == "MediKiosk Demo Hospital"

    expected_doctors = [
        ("DOC101", "Dr. Anil Kumar", "Dermatology", "204"),
        ("DOC102", "Dr. Priya Sharma", "Orthopedics", "205"),
        ("DOC103", "Dr. Ravi Teja", "Pulmonology", "206"),
        ("DOC104", "Dr. Meena Reddy", "Dentistry", "207"),
        ("DOC105", "Dr. Arjun Rao", "Cardiology", "208"),
        ("DOC106", "Dr. Kavya Singh", "ENT", "209"),
        ("DOC107", "Dr. Suresh Babu", "General Medicine", "201"),
        ("DOC108", "Dr. Rajesh Vaidya", "Ayurvedic Medicine", "108"),
    ]

    for doc_id, name, spec, room in expected_doctors:
        doc = db.query(models.Doctor).filter(models.Doctor.doctor_id == doc_id).first()
        assert doc is not None, f"Doctor {doc_id} not found"
        assert doc.name == name
        assert doc.room_number == room

def test_dermatology_routing_rule(db: Session):
    """Skin rash and itching should route to Dermatology (Dr. Anil Kumar, Room 204)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Patient has severe skin rash and red itchy patches on face.")
    assert rule.recommended_department == "Dermatology"
    assert "dermatology" in reason.lower()

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC101"
    assert doc.name == "Dr. Anil Kumar"
    assert doc.room_number == "204"

def test_orthopedics_routing_rule(db: Session):
    """Joint and knee pain should route to Orthopedics (Dr. Priya Sharma, Room 205)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Severe knee pain and joint swelling after a fall.")
    assert rule.recommended_department == "Orthopedics"
    assert "orthopedics" in reason.lower()

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC102"
    assert doc.room_number == "205"

def test_pulmonology_routing_rule(db: Session):
    """Cough and breathlessness should route to Pulmonology (Dr. Ravi Teja, Room 206)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Continuous dry cough and breathing difficulty for 5 days.")
    assert rule.recommended_department == "Pulmonology"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC103"
    assert doc.room_number == "206"

def test_dentistry_routing_rule(db: Session):
    """Toothache and bleeding gums should route to Dentistry (Dr. Meena Reddy, Room 207)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Sharp toothache in lower molar with gum pain.")
    assert rule.recommended_department == "Dentistry"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC104"
    assert doc.room_number == "207"

def test_cardiology_routing_rule(db: Session):
    """Chest pain and palpitations should route to Cardiology (Dr. Arjun Rao, Room 208)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Chest pain with irregular palpitations and heaviness.")
    assert rule.recommended_department == "Cardiology"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC105"
    assert doc.room_number == "208"

def test_ent_routing_rule(db: Session):
    """Earache and sore throat should route to ENT (Dr. Kavya Singh, Room 209)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Severe ear pain with sore throat and nasal blockage.")
    assert rule.recommended_department == "ENT"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC106"
    assert doc.room_number == "209"

def test_ayurvedic_routing_rule(db: Session):
    """AYUSH consultation mode routes to Ayurvedic OPD (Dr. Rajesh Vaidya, Room 108)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "General digestive imbalance", consultation_mode="AYUSH")
    assert rule.recommended_department == "Ayurvedic OPD"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC108"
    assert doc.room_number == "108"

def test_general_medicine_fallback_rule(db: Session):
    """Unclear symptoms route to General Medicine (Dr. Suresh Babu, Room 201)."""
    rule, reason = DoctorRoutingService.match_specialization_rule(db, "Feeling mild malaise and unspecific weakness.")
    assert rule.recommended_department == "General Medicine"

    doc = DoctorRoutingService.get_active_doctor_for_department(db, rule.recommended_department)
    assert doc.doctor_id == "DOC107"
    assert doc.room_number == "201"

def test_api_doctor_directory_and_hospitals():
    """Verify /recommendations/hospitals and /recommendations/doctors endpoints."""
    headers = get_auth_headers()
    
    # 1. Hospitals
    hosp_resp = client.get("/api/v1/recommendations/hospitals", headers=headers)
    assert hosp_resp.status_code == 200
    hosps = hosp_resp.json()
    assert len(hosps) >= 1
    assert hosps[0]["hospital_id"] == "HOSP-001"

    # 2. Doctors
    docs_resp = client.get("/api/v1/recommendations/doctors", headers=headers)
    assert docs_resp.status_code == 200
    docs = docs_resp.json()
    assert len(docs) >= 8
    derm = next((d for d in docs if d["doctor_id"] == "DOC101"), None)
    assert derm is not None
    assert derm["specialization"] == "Dermatology"
    assert derm["room_number"] == "204"

def test_api_symptom_evaluate_preview():
    """Verify /recommendations/evaluate endpoint with on-demand symptoms."""
    headers = get_auth_headers()
    
    payload = {
        "chief_complaint": "itching and red skin rash",
        "hpi": "started 3 days ago with itching",
        "triage_flag": "GREEN",
        "consultation_mode": "MODERN"
    }
    resp = client.post("/api/v1/recommendations/evaluate", json=payload, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["recommended_department"] == "Dermatology"
    assert data["doctor_id"] == "DOC101"
    assert data["doctor_name"] == "Dr. Anil Kumar"
    assert data["room_number"] == "204"
    assert "skin" in data["reason"].lower() or "dermatology" in data["reason"].lower()
    assert "routing only" in data["disclaimer"].lower()

def test_api_evaluate_red_flag_emergency():
    """Verify that RED triage flag triggers an urgent emergency warning."""
    headers = get_auth_headers()
    
    payload = {
        "chief_complaint": "crushing chest pain and severe breathlessness",
        "triage_flag": "RED",
        "consultation_mode": "MODERN"
    }
    resp = client.post("/api/v1/recommendations/evaluate", json=payload, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["triage_alert"] is not None
    assert "EMERGENCY" in data["triage_alert"]
