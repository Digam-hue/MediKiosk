import pytest
from app.services.clinical_history.engine import (
    RealHistoryEngine,
    ClinicalQuestionEngine,
    AyushQuestionEngine,
    ClinicalHistoryJSON
)
from app.services.llm_service import grok_service

@pytest.fixture
def patient_token(client):
    res = client.post("/api/v1/auth/login", json={"username": "patient1", "password": "patient123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture
def doctor_token(client):
    res = client.post("/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

# ── 1. End Interview at First Question (Modern Mode) ──────────────────────────
def test_modern_end_interview_at_first_question(client, patient_token):
    """End interview immediately after the first question (chief complaint)."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start session
    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-END-Q1-MODERN", "language": "en", "initial_complaint": "Headache"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # End interview immediately
    end_res = client.post(f"/api/v1/history/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    data = end_res.json()

    assert data["status"] == "INCOMPLETE"
    assert data["interview_status"] == "INCOMPLETE"
    assert data["is_completed"] is False
    assert data["completed_questions"] == 1
    assert data["total_questions"] >= 1
    assert data["history"]["chief_complaint"]["text"] == "Headache"

# ── 2. End Interview at First Question (AYUSH Mode) ───────────────────────────
def test_ayush_end_interview_at_first_question(client, patient_token):
    """End AYUSH interview immediately after chief complaint."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start AYUSH session
    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-END-Q1-AYUSH", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Joint stiffness"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # End interview
    end_res = client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    data = end_res.json()

    assert data["status"] == "INCOMPLETE"
    assert data["interview_status"] == "INCOMPLETE"
    assert data["completed_questions"] == 1
    assert data["history"]["ayush"]["chief_complaint"] == "Joint stiffness"

# ── 3. End Interview Mid-Interview & Verify Answer Preservation (Modern Mode) ──
def test_modern_end_interview_midway_preserves_answers(client, patient_token):
    """Answers collected before ending must be preserved; status must be INCOMPLETE."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start
    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-END-MID-MODERN", "language": "en", "initial_complaint": "Fever"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Answer question 2 (duration)
    client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "3 days", "target_field": "duration_days", "is_touch_input": True, "touch_value": "3"},
        headers=headers
    )

    # Answer question 3 (severity)
    client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "Moderate 5", "target_field": "severity", "is_touch_input": True, "touch_value": "5"},
        headers=headers
    )

    # End interview mid-way
    end_res = client.post(f"/api/v1/history/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    data = end_res.json()

    assert data["status"] == "INCOMPLETE"
    assert data["completed_questions"] >= 2
    # Verify answers preserved
    assert data["history"]["chief_complaint"]["text"] == "Fever"
    assert data["history"]["hpi"]["duration_days"] == 3.0
    assert data["history"]["hpi"]["severity"] == 5

# ── 4. End Interview Mid-Interview & Verify Answer Preservation (AYUSH Mode) ───
def test_ayush_end_interview_midway_preserves_answers(client, patient_token):
    """AYUSH answers collected must be preserved without data loss."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start
    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-END-MID-AYUSH", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Digestive issues"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Answer digestive location
    client.post(
        f"/api/v1/history/ayush/session/{vid}/message",
        json={"patient_message": "Upper stomach", "target_field": "digestive_location", "language": "en"},
        headers=headers
    )

    # Answer digestive duration
    client.post(
        f"/api/v1/history/ayush/session/{vid}/message",
        json={"patient_message": "2 weeks", "target_field": "digestive_duration", "language": "en"},
        headers=headers
    )

    # End interview
    end_res = client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    data = end_res.json()

    assert data["status"] == "INCOMPLETE"
    assert data["completed_questions"] >= 2
    ch = data["history"]["ayush"]["complaint_history"]
    assert ch["digestive_location"] == "Upper stomach"
    assert ch["duration"] == "2 weeks"

# ── 5. Unanswered Fields Remain NOT_REPORTED (No Fabrication / Guessing) ──────
def test_unanswered_fields_remain_not_reported(client, patient_token):
    """Never infer, guess, fabricate, or fill unasked questions with fake clinical facts."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-NO-FABRICATION", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Joint ache"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # End immediately
    end_res = client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    history_json = end_res.json()["history"]
    ay = history_json["ayush"]
    dp = ay["dashavidha_pariksha"]

    # Dashavidha questions not asked must remain Not reported
    assert dp["prakriti"]["patient_reported"] == "Not reported"
    assert dp["sara"]["patient_reported"] == "Not reported"
    assert dp["satmya"]["patient_reported"] == "Not reported"
    assert dp["sattva"]["patient_reported"] == "Not reported"
    assert dp["ahara_shakti"]["patient_reported"] == "Not reported"

# ── 6. Resume Support: Continue from Next Unanswered Question ─────────────────
def test_resume_incomplete_interview_continues_from_next_question(client, patient_token):
    """Patient can resume incomplete interview; does not repeat answered questions."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start
    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-RESUME-FLOW", "language": "en", "initial_complaint": "Cough"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Answer duration
    msg_res = client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "5 days", "target_field": "duration_days", "language": "en"},
        headers=headers
    )
    first_next_q = msg_res.json()["next_question"]["field_name"]

    # End interview
    client.post(f"/api/v1/history/session/{vid}/end", headers=headers)

    # Resume interview
    resume_res = client.post(f"/api/v1/history/session/{vid}/resume", headers=headers)
    assert resume_res.status_code == 200
    res_data = resume_res.json()

    assert res_data["status"] == "resumed"
    assert res_data["interview_status"] == "ACTIVE_INTAKE"
    assert res_data["next_question"] is not None
    # Next question must NOT be duration_days again
    assert res_data["next_question"]["field_name"] != "duration_days"
    assert res_data["next_question"]["field_name"] == first_next_q

# ── 7. AYUSH Resume Support ───────────────────────────────────────────────────
def test_ayush_resume_interview_continues_flow(client, patient_token):
    """Resume AYUSH intake seamlessly without losing complaint domain or previous answers."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-AYUSH-RESUME", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Stomach burning"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # End
    client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=headers)

    # Resume via dedicated AYUSH route
    resume_res = client.post(f"/api/v1/history/ayush/session/{vid}/resume", headers=headers)
    assert resume_res.status_code == 200
    rdata = resume_res.json()
    assert rdata["status"] == "resumed"
    assert rdata["next_question"] is not None

# ── 8. Doctor Summary Displays INCOMPLETE and Question Counts ─────────────────
def test_doctor_summary_displays_incomplete_status(client, patient_token, doctor_token):
    """Doctor summary clearly displays Interview Status: INCOMPLETE and Completed X / Y."""
    p_headers = {"Authorization": f"Bearer {patient_token}"}
    d_headers = {"Authorization": f"Bearer {doctor_token}"}

    # Start and answer 1 question
    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-DOC-INCOMPLETE", "language": "en", "initial_complaint": "Backache"},
        headers=p_headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    client.post(f"/api/v1/history/session/{vid}/end", headers=p_headers)

    # Doctor fetches summary
    sum_res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={vid}", headers=d_headers)
    assert sum_res.status_code == 200
    sdata = sum_res.json()

    assert sdata["interview_status"] == "INCOMPLETE"
    assert "completed_questions" in sdata
    assert "total_questions" in sdata
    assert sdata["completed_questions"] >= 1
    assert "INCOMPLETE" in sdata["hpi"]

# ── 9. AYUSH Doctor Summary Markdown Includes Incomplete Alert ────────────────
def test_ayush_doctor_summary_markdown_alert(client, patient_token, doctor_token):
    """AYUSH formatted summary markdown includes prominent Incomplete Alert banner."""
    p_headers = {"Authorization": f"Bearer {patient_token}"}
    d_headers = {"Authorization": f"Bearer {doctor_token}"}

    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-AYUSH-DOC-INC", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Digestion"},
        headers=p_headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=p_headers)

    sum_res = client.get(f"/api/v1/doctor/patients/PAT-000001/summary?visit_id={vid}", headers=d_headers)
    assert sum_res.status_code == 200
    ay_sum = sum_res.json().get("ayush_history")
    assert ay_sum is not None
    assert ay_sum["interview_status"] == "INCOMPLETE"
    assert "Interview Status: INCOMPLETE" in ay_sum["formatted_text"]

# ── 10. Red-Flag Safety Priority: Emergency Always Supersedes End Interview ───
def test_red_flag_priority_over_end_interview(client, patient_token):
    """Acute red flag symptoms immediately halt intake with RED_FLAGGED; ending cannot dismiss it."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Start
    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-RED-FLAG-PRIORITY", "language": "en"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Report emergency symptom
    msg_res = client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "crushing chest pain radiating to left arm and sweating with severe breathlessness", "target_field": "chief_complaint"},
        headers=headers
    )
    mdata = msg_res.json()
    assert mdata["triage"]["flag"] == "RED"
    assert mdata["history"]["metadata"]["interview_status"] == "RED_FLAGGED"

    # Attempting to end session must NOT clear RED_FLAGGED status
    end_res = client.post(f"/api/v1/history/session/{vid}/end", headers=headers)
    edata = end_res.json()
    assert edata["interview_status"] == "RED_FLAGGED"
    assert edata["history"]["triage"]["flag"] == "RED"

    # Attempting to resume must be prevented while in red-flag emergency
    resume_res = client.post(f"/api/v1/history/session/{vid}/resume", headers=headers)
    assert resume_res.json()["next_question"] is None

# ── 11. Multilingual Support: End and Resume in Telugu, Hindi, Odia ────────────
@pytest.mark.parametrize("lang", ["te", "hi", "or", "en"])
def test_end_interview_multilingual(client, patient_token, lang):
    """Feature works consistently across all supported languages."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": f"VIS-TEST-LANG-{lang.upper()}", "language": lang, "initial_complaint": "Headache"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    end_res = client.post(f"/api/v1/history/session/{vid}/end", headers=headers)
    assert end_res.status_code == 200
    assert end_res.json()["status"] == "INCOMPLETE"

    resume_res = client.post(f"/api/v1/history/session/{vid}/resume", headers=headers)
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] == "resumed"

# ── 12. Touch and Voice Inputs Preserved on End Interview ──────────────────────
def test_touch_and_voice_inputs_preserved_on_end(client, patient_token):
    """Both touch button answers and voice/text messages are saved before ending."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    start_res = client.post(
        "/api/v1/history/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-TOUCH-VOICE", "language": "en", "initial_complaint": "Knee pain"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Touch input for severity
    client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "7", "target_field": "severity", "is_touch_input": True, "touch_value": "7"},
        headers=headers
    )

    # Voice / text input for character
    client.post(
        f"/api/v1/history/session/{vid}/message",
        json={"patient_message": "Sharp throbbing pain when climbing stairs", "target_field": "character"},
        headers=headers
    )

    end_res = client.post(f"/api/v1/history/session/{vid}/end", headers=headers)
    hpi = end_res.json()["history"]["hpi"]
    assert hpi["severity"] == 7
    assert "throbbing" in hpi["character"].lower()

# ── 13. Question ID Tracking (Not Raw Database Fields) ─────────────────────────
def test_question_id_tracking_not_db_fields(client, patient_token):
    """Question count tracks presented & answered question IDs, not database fields populated."""
    headers = {"Authorization": f"Bearer {patient_token}"}

    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={"patient_id": "PAT-000001", "visit_id": "VIS-TEST-Q-COUNT-TRACKING", "language": "en", "ayush_system": "AYURVEDA", "initial_complaint": "Gas and bloating"},
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # Answering digestive_sensation populates multiple DB fields (agni, ahara, ahara_shakti, etc.)
    client.post(
        f"/api/v1/history/ayush/session/{vid}/message",
        json={"patient_message": "Gas, bloating, fullness", "target_field": "digestive_sensation"},
        headers=headers
    )

    end_res = client.post(f"/api/v1/history/ayush/session/{vid}/end", headers=headers)
    edata = end_res.json()
    # Distinct questions answered: 'ayush_chief_complaint' + 'digestive_sensation' = 2
    assert edata["completed_questions"] == 2
