"""
Tests for MediKiosk Doctor-Side Ayurvedic OPD Workflow
Covers all 20 clinical scenarios and verification criteria.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app import crud, models, schemas
from app.services.clinical_history.engine import (
    RealHistoryEngine,
    ClinicalHistoryJSON,
    AyushHistory,
    DashavidhaPariksha,
    ProvenanceValue,
    AharaDetails,
    ViharaDetails,
    SleepDetails,
    ClinicalMetadata,
    ChiefComplaint
)

client = TestClient(app)

@pytest.fixture
def doctor_token():
    res = client.post("/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture
def patient_token():
    res = client.post("/api/v1/auth/login", json={"username": "patient1", "password": "patient123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

def setup_history_in_db_and_engine(visit_id: str, history_obj: ClinicalHistoryJSON):
    """Stores history in RealHistoryEngine active sessions and DB."""
    RealHistoryEngine._active_sessions[visit_id] = history_obj
    db = SessionLocal()
    try:
        crud.create_or_update_clinical_history(
            db,
            schemas.ClinicalHistoryCreate(
                visit_id=visit_id,
                patient_id=history_obj.patient_id,
                history_json=history_obj.model_dump(),
                source="Part1_Engine"
            )
        )
    finally:
        db.close()

@pytest.fixture
def ayush_visit_completed():
    """Create an AYUSH completed visit with full Dashavidha and lifestyle data."""
    db = SessionLocal()
    try:
        visit_in = schemas.VisitCreate(
            patient_id="PAT-000001",
            department="AYURVEDA",
            priority="AMBER",
            doctor_id="DOC-101"
        )
        visit = crud.create_visit(db, visit_in)
        visit_id = visit.visit_id
    finally:
        db.close()

    history = ClinicalHistoryJSON(
        patient_id="PAT-000001",
        visit_id=visit_id,
        language="en",
        consultation_mode="AYUSH",
        ayush_system="AYURVEDA",
        chief_complaint=ChiefComplaint(text="Kasa (Dry cough with throat irritation) and fatigue"),
        ayush=AyushHistory(
            source="patient_reported",
            mode="AYUSH",
            system="AYURVEDA",
            chief_complaint="Kasa (Dry cough with throat irritation) and fatigue",
            complaint_history={
                "cough_character": "Dry, hacking cough",
                "aggravating_triggers": "Cold drinks, night air, dry weather",
                "relieving_factors": "Warm water, herbal tea"
            },
            dashavidha_pariksha=DashavidhaPariksha(
                prakriti=ProvenanceValue(patient_reported="Vata-Pitta tendency (dry skin, quick movements, intolerance to cold)"),
                vikriti=ProvenanceValue(patient_reported="Aggravated Vata with mild Pitta"),
                sara=ProvenanceValue(patient_reported="Madhyama Sara (Medium tissue strength)"),
                samhanana=ProvenanceValue(patient_reported="Madhyama Samhanana (Moderate compact body build)"),
                pramana=ProvenanceValue(patient_reported="Madhyama Pramana (Normal physical measurements)"),
                satmya=ProvenanceValue(patient_reported="Oka Satmya to warm, home-cooked food; intolerant to ice drinks"),
                sattva=ProvenanceValue(patient_reported="Madhyama Sattva (Moderate mental endurance, mild stress)"),
                ahara_shakti=ProvenanceValue(patient_reported="Abhyavaharana: moderate; Jarana: slow with fullness"),
                vyayama_shakti=ProvenanceValue(patient_reported="Avara (fatigues quickly with mild exertion)"),
                vaya=ProvenanceValue(patient_reported="Madhyama Vaya (34 years, adult)")
            ),
            ahara=AharaDetails(
                diet_type="Vegetarian",
                appetite="Variable (Vishamagni)",
                water_intake="1.5 L/day"
            ),
            vihara=ViharaDetails(
                sleep="6 hours, disturbed, difficulty falling asleep",
                physical_activity="Sedentary, desk work"
            ),
            nidana={
                "etiological_factors": "Exposure to air conditioning, irregular meal timings, late dinner"
            },
            agni=ProvenanceValue(patient_reported="Vishamagni (Irregular digestive fire)"),
            koshtha=ProvenanceValue(patient_reported="Krura Koshtha (Hard/dry stools with tendency to constipation)"),
            sleep=SleepDetails(duration_hours="6 hours", quality="Disturbed"),
            confirmed_by_patient=True
        ),
        metadata=ClinicalMetadata(
            completed=True,
            interview_status="COMPLETED",
            completed_questions=12,
            total_questions=12,
            answered_fields=["prakriti", "vikriti", "sara", "samhanana", "pramana", "satmya", "sattva", "ahara_shakti", "vyayama_shakti", "vaya", "ahara", "vihara"]
        )
    )
    setup_history_in_db_and_engine(visit_id, history)
    return visit_id

@pytest.fixture
def ayush_visit_incomplete():
    """Create an AYUSH incomplete visit."""
    db = SessionLocal()
    try:
        visit_in = schemas.VisitCreate(
            patient_id="PAT-000001",
            department="AYURVEDA",
            priority="NORMAL",
            doctor_id="DOC-101"
        )
        visit = crud.create_visit(db, visit_in)
        visit_id = visit.visit_id
    finally:
        db.close()

    history = ClinicalHistoryJSON(
        patient_id="PAT-000001",
        visit_id=visit_id,
        language="en",
        consultation_mode="AYUSH",
        ayush_system="AYURVEDA",
        chief_complaint=ChiefComplaint(text="Indigestion and bloating after meals"),
        ayush=AyushHistory(
            source="patient_reported",
            mode="AYUSH",
            system="AYURVEDA",
            chief_complaint="Indigestion and bloating after meals",
            complaint_history={
                "bloating_onset": "Immediate post-prandial",
                "aggravating_triggers": "Heavy lentils, wheat"
            },
            dashavidha_pariksha=DashavidhaPariksha(
                prakriti=ProvenanceValue(patient_reported="Kapha tendency (feels heavy, slow digestion)"),
                vikriti=ProvenanceValue(patient_reported="Mandagni with Kapha accumulation"),
                sara=ProvenanceValue(patient_reported="Not reported"),
                samhanana=ProvenanceValue(patient_reported="Not reported"),
                pramana=ProvenanceValue(patient_reported="Not reported"),
                satmya=ProvenanceValue(patient_reported="Not reported"),
                sattva=ProvenanceValue(patient_reported="Not reported"),
                ahara_shakti=ProvenanceValue(patient_reported="Low appetite, slow digestion"),
                vyayama_shakti=ProvenanceValue(patient_reported="Not reported"),
                vaya=ProvenanceValue(patient_reported="Madhyama Vaya (42 years)")
            ),
            ahara=AharaDetails(appetite="Mandagni (Low/sluggish digestion)"),
            vihara=ViharaDetails(),
            nidana={},
            agni=ProvenanceValue(patient_reported="Mandagni"),
            koshtha=ProvenanceValue(patient_reported="Madhyama Koshtha"),
            confirmed_by_patient=False
        ),
        metadata=ClinicalMetadata(
            completed=False,
            interview_status="INCOMPLETE",
            completed_questions=4,
            total_questions=10,
            answered_fields=["prakriti", "vikriti", "ahara_shakti", "vaya"]
        )
    )
    setup_history_in_db_and_engine(visit_id, history)
    return visit_id

@pytest.fixture
def modern_medicine_visit():
    """Create a modern medicine OPD visit without Ayurvedic data."""
    db = SessionLocal()
    try:
        visit_in = schemas.VisitCreate(
            patient_id="PAT-000001",
            department="CARDIOLOGY",
            priority="NORMAL",
            doctor_id="DOC-101"
        )
        visit = crud.create_visit(db, visit_in)
        return visit.visit_id
    finally:
        db.close()


# ── TEST 1: Completed AYUSH interview presentation in Doctor Summary ──────────────
def test_1_completed_ayush_interview_summary(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["interview_status"] == "COMPLETED"
    assert "ayush_history" in data
    ayush = data["ayush_history"]
    assert ayush["system"] == "AYURVEDA"
    assert ayush["source"].upper() == "PATIENT_REPORTED"

    # Current complaint structured details
    cc = ayush.get("current_complaint", {})
    assert "Kasa" in cc.get("chief_complaint", "")
    assert "Cold drinks" in cc.get("aggravating_factors", "")
    assert "Warm water" in cc.get("relieving_factors", "")


# ── TEST 2: Incomplete AYUSH interview presentation with missing sections ─────────
def test_2_incomplete_ayush_interview_summary(doctor_token, ayush_visit_incomplete):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_incomplete}", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["interview_status"] == "INCOMPLETE"
    ayush = data["ayush_history"]
    assert "missing_sections" in ayush
    missing = ayush["missing_sections"]
    assert any("Sara" in m for m in missing)
    assert any("Samhanana" in m for m in missing)


# ── TEST 3: Modern Medicine OPD isolation ────────────────────────────────────────
def test_3_modern_medicine_opd_isolation(doctor_token, modern_medicine_visit):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={modern_medicine_visit}", headers=headers)
    assert res.status_code == 200
    data = res.json()

    # Should have modern clinical summary fields
    assert "chief_complaint" in data
    assert "hpi" in data
    assert "current_triage_flag" in data
    # ayush_history should be None because modern visit never had AYUSH history
    assert data.get("ayush_history") is None


# ── TEST 4: All 10 Dashavidha Pariksha parameters rendered with valid structure ────
def test_4_ten_dashavidha_parameters_present(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    ayush = res.json().get("ayush_history", {})
    dp = ayush.get("dashavidha_pariksha", {})

    required_params = [
        "prakriti", "vikriti", "sara", "samhanana", "pramana",
        "satmya", "sattva", "ahara_shakti", "vyayama_shakti", "vaya"
    ]
    for param in required_params:
        assert param in dp, f"Missing Dashavidha parameter: {param}"
        val = dp[param]
        assert "patient_reported" in val


# ── TEST 5: Patient reported vs clinician assessed separation preserved ──────────
def test_5_patient_reported_vs_clinician_assessed(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    dp = res.json()["ayush_history"]["dashavidha_pariksha"]

    # Initial state: clinician_assessed is None, patient_reported has intake text
    assert dp["prakriti"]["patient_reported"] is not None
    assert dp["prakriti"]["clinician_assessed"] is None


# ── TEST 6: Ahara details displayed ──────────────────────────────────────────────
def test_6_ahara_details(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    ahara = res.json()["ayush_history"].get("ahara", {})
    assert ahara.get("diet_type") == "Vegetarian"
    assert "Vishamagni" in ahara.get("appetite", "")


# ── TEST 7: Vihara details displayed ──────────────────────────────────────────────
def test_7_vihara_details(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    vihara = res.json()["ayush_history"].get("vihara", {})
    assert "Sedentary" in vihara.get("physical_activity", "")


# ── TEST 8: Agni assessment displayed ─────────────────────────────────────────────
def test_8_agni_assessment(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    agni = res.json()["ayush_history"].get("agni", {})
    assert "Vishamagni" in str(agni.get("patient_reported", ""))


# ── TEST 9: Koshtha assessment displayed ──────────────────────────────────────────
def test_9_koshtha_assessment(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    koshtha = res.json()["ayush_history"].get("koshtha", {})
    assert "Krura Koshtha" in str(koshtha.get("patient_reported", ""))


# ── TEST 10: Nidana / aggravating factors displayed ──────────────────────────────
def test_10_nidana_factors(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    nidana = res.json()["ayush_history"].get("nidana", {})
    assert "air conditioning" in str(nidana.get("etiological_factors", ""))


# ── TEST 11: Red flag status visible ─────────────────────────────────────────────
def test_11_red_flag_status(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["current_triage_flag"] == "AMBER"


# ── TEST 12 & 13: Doctor assessment and clinician notes persistence ──────────────
def test_12_13_save_doctor_ayush_assessment(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}

    payload = {
        "dashavidha_assessments": {
            "prakriti": "Vata-Pitta Prakriti confirmed on clinical examination",
            "vikriti": "Vata-Kapha Dusti (Pranavaha Srotas involvement)",
            "sara": "Madhyama Twak & Asthi Sara",
            "samhanana": "Madhyama Samhanana",
            "pramana": "Pramana within normal anthropometric standards",
            "satmya": "Ushna Satmya",
            "sattva": "Madhyama Sattva",
            "ahara_shakti": "Madhyama Abhyavaharana Shakti, Manda Jarana Shakti",
            "vyayama_shakti": "Avara Vyayama Shakti",
            "vaya": "Madhyama Vaya (Taruna)"
        },
        "clinician_notes": {
            "clinical_assessment": "Patient presents with persistent dry cough triggered by cold exposure.",
            "ayurvedic_assessment": "Vataja Kasa manifesting with Ruksha guna vitiation in Uras.",
            "provisional_diagnosis": "Vataja Kasa (ICD-11 TM2)",
            "differential_diagnosis": "Kaphaja Kasa, Tamaka Shwasa",
            "treatment_plan": "Sitopaladi Churna 3g BD with Madhu, Kantakari Avaleha 5g BD, warm water gargle",
            "advice": "Avoid cold beverages, refrigerated food, direct air blower exposure",
            "follow_up": "Review after 7 days in AYUSH OPD",
            "additional_notes": "Spirometry may be considered if cough persists past 2 weeks"
        }
    }

    res_post = client.post(f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment", json=payload, headers=headers)
    assert res_post.status_code == 200, f"Save failed: {res_post.text}"
    post_data = res_post.json()
    assert post_data["status"] == "updated"

    # Now verify GET summary contains the saved doctor assessment & notes
    res_get = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res_get.status_code == 200
    data = res_get.json()

    # Patient reported values must still be intact!
    prakriti_field = data["ayush_history"]["dashavidha_pariksha"]["prakriti"]
    assert "Vata-Pitta tendency" in prakriti_field["patient_reported"]
    # Clinician assessed value must now reflect what doctor entered!
    assert prakriti_field["clinician_assessed"] == "Vata-Pitta Prakriti confirmed on clinical examination"

    # Verify clinician notes
    notes = data.get("clinician_notes", {})
    assert notes.get("provisional_diagnosis") == "Vataja Kasa (ICD-11 TM2)"
    assert notes.get("ayurvedic_assessment") == "Vataja Kasa manifesting with Ruksha guna vitiation in Uras."
    assert notes.get("assessed_by") == "doctor1"


# ── TEST 14: Doctor authorization check ──────────────────────────────────────────
def test_14_doctor_authorization(patient_token, doctor_token, ayush_visit_completed):
    # 1. Patient attempting to post clinician assessment should be 403 Forbidden
    patient_headers = {"Authorization": f"Bearer {patient_token}"}
    res = client.post(
        f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment",
        json={"dashavidha_assessments": {}, "clinician_notes": {}},
        headers=patient_headers
    )
    assert res.status_code == 403

    # 2. Doctor attempting to assess a visit assigned to a DIFFERENT doctor should be 403 Forbidden
    db = SessionLocal()
    try:
        other_visit = crud.create_visit(
            db,
            schemas.VisitCreate(
                patient_id="PAT-000001",
                department="AYURVEDA",
                priority="NORMAL",
                doctor_id="DOC-999"  # Assigned to another doctor
            )
        )
        other_vid = other_visit.visit_id
    finally:
        db.close()

    doc_headers = {"Authorization": f"Bearer {doctor_token}"}
    res_other = client.post(
        f"/api/v1/doctor/visits/{other_vid}/ayush-assessment",
        json={"dashavidha_assessments": {}, "clinician_notes": {}},
        headers=doc_headers
    )
    assert res_other.status_code == 403
    assert "Access denied: You are not the assigned doctor" in res_other.json().get("detail", "")


# ── TEST 15: Patient isolation / tenant privacy ──────────────────────────────────
def test_15_patient_isolation(doctor_token):
    # Test nonexistent patient returns 404
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get("/api/v1/doctor/patients/PAT-NONEXISTENT/summary", headers=headers)
    assert res.status_code == 404


# ── TEST 16: Visit switching consistency ─────────────────────────────────────────
def test_16_visit_switching(doctor_token, ayush_visit_completed, modern_medicine_visit):
    headers = {"Authorization": f"Bearer {doctor_token}"}

    # Fetch visit 1 (Ayush)
    res1 = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res1.status_code == 200
    assert res1.json().get("ayush_history") is not None

    # Fetch visit 2 (Modern)
    res2 = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={modern_medicine_visit}", headers=headers)
    assert res2.status_code == 200
    assert res2.json().get("ayush_history") is None

    # Fetch visit 1 again - state must remain consistent
    res3 = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res3.status_code == 200
    assert res3.json().get("ayush_history") is not None


# ── TEST 17: Multilingual patient reports handled cleanly ────────────────────────
def test_17_multilingual_handling(doctor_token):
    db = SessionLocal()
    try:
        visit_in = schemas.VisitCreate(
            patient_id="PAT-000001",
            department="AYURVEDA",
            priority="NORMAL",
            doctor_id="DOC-101"
        )
        visit = crud.create_visit(db, visit_in)
        visit_id = visit.visit_id
    finally:
        db.close()

    history = ClinicalHistoryJSON(
        patient_id="PAT-000001",
        visit_id=visit_id,
        language="hi",
        consultation_mode="AYUSH",
        ayush_system="AYURVEDA",
        chief_complaint=ChiefComplaint(text="गले में खराश और सूखी खांसी (Throat irritation)"),
        ayush=AyushHistory(
            source="patient_reported",
            mode="AYUSH",
            system="AYURVEDA",
            chief_complaint="गले में खराश और सूखी खांसी",
            dashavidha_pariksha=DashavidhaPariksha(
                prakriti=ProvenanceValue(patient_reported="वात प्रकृति (ठंड बर्दाश्त नहीं होती)"),
                vikriti=ProvenanceValue(patient_reported="कफ-वात विकार")
            ),
            ahara=AharaDetails(appetite="मंद भूख"),
            confirmed_by_patient=True
        ),
        metadata=ClinicalMetadata(
            completed=True,
            interview_status="COMPLETED",
            completed_questions=2,
            total_questions=2,
            answered_fields=["prakriti", "vikriti"]
        )
    )
    setup_history_in_db_and_engine(visit_id, history)

    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={visit_id}", headers=headers)
    assert res.status_code == 200
    prakriti = res.json()["ayush_history"]["dashavidha_pariksha"]["prakriti"]
    assert "वात प्रकृति" in prakriti["patient_reported"]


# ── TEST 18: RealHistoryEngine assessment updates preserve patient reported values
def test_18_engine_preserves_patient_reported(ayush_visit_completed):
    hist_before = RealHistoryEngine.get_session(ayush_visit_completed)
    assert hist_before is not None
    prakriti_before = hist_before.ayush.dashavidha_pariksha.prakriti.patient_reported

    RealHistoryEngine.update_clinician_ayush_assessment(
        ayush_visit_completed,
        dashavidha_assessments={"prakriti": "Vata dominant on pulse examination"},
        clinician_notes={"ayurvedic_assessment": "Vata dosha vriddhi"},
        doctor_username="doctor1"
    )

    hist_after = RealHistoryEngine.get_session(ayush_visit_completed)
    # Patient reported must remain IDENTICAL to what it was before
    assert hist_after.ayush.dashavidha_pariksha.prakriti.patient_reported == prakriti_before
    # Clinician assessed must be set
    assert hist_after.ayush.dashavidha_pariksha.prakriti.clinician_assessed == "Vata dominant on pulse examination"


# ── TEST 19: Grounded AI synthesis without autonomous diagnosis ───────────────────
def test_19_grounded_ai_synthesis_no_autonomous_diagnosis(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res.status_code == 200
    ai_syn = res.json()["ayush_history"].get("ai_synthesized_history", "")
    assert "During intake, the patient reported:" in ai_syn
    # Must explicitly state it reflects patient-reported data for physician evaluation
    assert "physician evaluation" in ai_syn


# ── TEST 20: Audit logging on clinician assessment update ────────────────────────
def test_20_audit_logging_on_clinician_update(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    payload = {
        "dashavidha_assessments": {"vaya": "Madhyama Vaya"},
        "clinician_notes": {"advice": "Daily warm water sip"}
    }
    res = client.post(f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment", json=payload, headers=headers)
    assert res.status_code == 200

    # Verify audit log in DB
    db = SessionLocal()
    try:
        logs = db.query(models.AuditLog).filter(
            models.AuditLog.action == "CLINICIAN_AYURVEDIC_ASSESSMENT_UPDATED",
            models.AuditLog.target_id == ayush_visit_completed
        ).all()
        assert len(logs) >= 1
        assert logs[-1].user_id == "doctor1"
    finally:
        db.close()


# ── TEST 21: Partial assessment: Doctor assesses only ONE parameter ──────────────
def test_21_partial_assessment_single_param(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    payload = {
        "dashavidha_assessments": {
            "prakriti": "Vata-Pitta"
        },
        "clinician_notes": {
            "ayurvedic_assessment": "Assessed constitutional baseline only"
        }
    }
    res = client.post(f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment", json=payload, headers=headers)
    assert res.status_code == 200

    # Verify summary
    res_get = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res_get.status_code == 200
    dp = res_get.json()["ayush_history"]["dashavidha_pariksha"]

    # Only prakriti is assessed
    assert dp["prakriti"]["clinician_assessed"] == "Vata-Pitta"
    # Others remain None ("Not assessed")
    assert dp["vikriti"]["clinician_assessed"] is None
    assert dp["sara"]["clinician_assessed"] is None
    assert dp["samhanana"]["clinician_assessed"] is None
    assert dp["ahara_shakti"]["clinician_assessed"] is None


# ── TEST 22: Partial assessment: Doctor assesses 3 parameters, 7 unassessed ──────
def test_22_partial_assessment_multiple_params(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    payload = {
        "dashavidha_assessments": {
            "prakriti": "Vata-Pitta",
            "vikriti": "Kaphaja Vriddhi",
            "ahara_shakti": "Madhyama"
        }
    }
    res = client.post(f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment", json=payload, headers=headers)
    assert res.status_code == 200

    res_get = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res_get.status_code == 200
    dp = res_get.json()["ayush_history"]["dashavidha_pariksha"]

    assert dp["prakriti"]["clinician_assessed"] == "Vata-Pitta"
    assert dp["vikriti"]["clinician_assessed"] == "Kaphaja Vriddhi"
    assert dp["ahara_shakti"]["clinician_assessed"] == "Madhyama"
    # Unassessed parameters remain None
    assert dp["sara"]["clinician_assessed"] is None
    assert dp["samhanana"]["clinician_assessed"] is None
    assert dp["vaya"]["clinician_assessed"] is None


# ── TEST 23: Doctor clears an assessed parameter back to Not assessed ─────────────
def test_23_clear_assessment_to_not_assessed(doctor_token, ayush_visit_completed):
    headers = {"Authorization": f"Bearer {doctor_token}"}
    # First assess prakriti
    client.post(
        f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment",
        json={"dashavidha_assessments": {"prakriti": "Vata-Pitta"}},
        headers=headers
    )
    # Now send "Not assessed"
    client.post(
        f"/api/v1/doctor/visits/{ayush_visit_completed}/ayush-assessment",
        json={"dashavidha_assessments": {"prakriti": "Not assessed"}},
        headers=headers
    )

    res_get = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={ayush_visit_completed}", headers=headers)
    assert res_get.status_code == 200
    dp = res_get.json()["ayush_history"]["dashavidha_pariksha"]
    assert dp["prakriti"]["clinician_assessed"] is None


# ── TEST 24: Longitudinal records: previous assessment visible but NOT auto-copied ──
def test_24_longitudinal_previous_assessment_not_auto_copied(doctor_token):
    # 1. Create previous visit with a clinician assessment
    db = SessionLocal()
    try:
        prev_visit = crud.create_visit(
            db,
            schemas.VisitCreate(
                patient_id="PAT-000001",
                department="AYURVEDA",
                priority="NORMAL",
                doctor_id="DOC-101"
            )
        )
        prev_id = prev_visit.visit_id
    finally:
        db.close()

    prev_history = ClinicalHistoryJSON(
        patient_id="PAT-000001",
        visit_id=prev_id,
        language="en",
        consultation_mode="AYUSH",
        ayush_system="AYURVEDA",
        chief_complaint=ChiefComplaint(text="Initial visit for joint stiffness"),
        ayush=AyushHistory(
            dashavidha_pariksha=DashavidhaPariksha(
                prakriti=ProvenanceValue(patient_reported="Feels cold easily", clinician_assessed="Vata-Pitta"),
                vikriti=ProvenanceValue(patient_reported="Stiffness in winter", clinician_assessed="Vataja Vriddhi")
            )
        )
    )
    setup_history_in_db_and_engine(prev_id, prev_history)

    # 2. Create current visit (new visit for same patient)
    db = SessionLocal()
    try:
        curr_visit = crud.create_visit(
            db,
            schemas.VisitCreate(
                patient_id="PAT-000001",
                department="AYURVEDA",
                priority="NORMAL",
                doctor_id="DOC-101"
            )
        )
        curr_id = curr_visit.visit_id
    finally:
        db.close()

    curr_history = ClinicalHistoryJSON(
        patient_id="PAT-000001",
        visit_id=curr_id,
        language="en",
        consultation_mode="AYUSH",
        ayush_system="AYURVEDA",
        chief_complaint=ChiefComplaint(text="Follow-up visit"),
        ayush=AyushHistory(
            dashavidha_pariksha=DashavidhaPariksha(
                prakriti=ProvenanceValue(patient_reported="Cold intolerance"),
                vikriti=ProvenanceValue(patient_reported="Mild ache")
            )
        )
    )
    setup_history_in_db_and_engine(curr_id, curr_history)

    # 3. Fetch summary for current visit
    headers = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={curr_id}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    ayush = data["ayush_history"]

    # Current visit clinician_assessed must remain None (NOT auto-copied)
    assert ayush["dashavidha_pariksha"]["prakriti"]["clinician_assessed"] is None
    assert ayush["dashavidha_pariksha"]["vikriti"]["clinician_assessed"] is None

    # But previous_assessments must be available for doctor reference
    assert "previous_assessments" in ayush
    prev_assessments = ayush["previous_assessments"]
    assert "prakriti" in prev_assessments
    assert prev_assessments["prakriti"]["value"] == "Vata-Pitta"
    assert prev_assessments["vikriti"]["value"] == "Vataja Vriddhi"
