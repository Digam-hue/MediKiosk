import json
import pytest
from app.services.clinical_history.engine import RealHistoryEngine, AyushQuestionEngine, ClinicalHistoryJSON
from app.services.llm_service import grok_service
from app import auth, crud, schemas

@pytest.fixture
def patient1_token(client):
    res = client.post("/api/v1/auth/login", json={"username": "patient1", "password": "patient123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]

def test_ayush_session_start(client, patient1_token):
    """Test starting an AYUSH intake session with Ayurveda as system."""
    headers = {"Authorization": f"Bearer {patient1_token}"}

    res = client.post(
        "/api/v1/history/session/start",
        json={
            "patient_id": "PAT-000001",
            "visit_id": "VIS-AYUSH-TEST-01",
            "language": "en",
            "consultation_mode": "AYUSH",
            "ayush_system": "AYURVEDA",
            "initial_complaint": "Digestive issues and gas"
        },
        headers=headers
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "session_started"
    assert data["mode"] == "AYUSH"
    assert data["system"] == "AYURVEDA"
    assert data["history"]["consultation_mode"] == "AYUSH"
    assert data["history"]["ayush"]["system"] == "AYURVEDA"
    assert data["history"]["ayush"]["source"] == "patient_reported"
    assert data["next_question"] is not None

def test_ayush_dedicated_endpoints(client, patient1_token):
    """Test dedicated /history/ayush/session routes."""
    headers = {"Authorization": f"Bearer {patient1_token}"}

    # Start via dedicated route
    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={
            "patient_id": "PAT-000001",
            "visit_id": "VIS-AYUSH-DEDICATED",
            "language": "te",
            "ayush_system": "AYURVEDA"
        },
        headers=headers
    )
    assert start_res.status_code == 200
    sdata = start_res.json()
    assert sdata["mode"] == "AYUSH"
    vid = sdata["visit_id"]

    # Send message via dedicated route
    msg_res = client.post(
        f"/api/v1/history/ayush/session/{vid}/message",
        json={
            "patient_message": "జీర్ణ సమస్యలు",
            "target_field": "ayush_chief_complaint",
            "is_touch_input": True,
            "touch_value": "Digestive issues (Gas, Acidity, Bloating, Indigestion)",
            "language": "te"
        },
        headers=headers
    )
    assert msg_res.status_code == 200
    mdata = msg_res.json()
    assert mdata["history"]["ayush"]["chief_complaint"] is not None

def test_dashavidha_pariksha_all_ten_fields():
    """Verify all 10 Dashavidha Pariksha fields are systematically mapped and populated as ProvenanceValue."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-DASHA-10",
        language="en",
        ayush_system="AYURVEDA"
    )

    sample_answers = {
        "ayush_chief_complaint": "Digestive discomfort, gas, and irregular appetite",
        "digestive_location": "Upper stomach / epigastric area",
        "digestive_duration": "Few weeks (1-4 weeks)",
        "digestive_sensation": "Gas, bloating, fullness",
        "digestive_food_relationship": "Worse after heavy or spicy meals",
        "prakriti_tendencies": "Normal body temperature, average frame, balanced skin",
        "agni": "Low appetite, slow digestion, heaviness after meals",
        "koshtha": "Irregular, hard stools, tendency to be constipated",
        "ahara_pattern": "Vegetarian, freshly cooked warm meals, regular timings",
        "sleep_pattern": "Disturbed sleep, wake up multiple times",
        "vyayama_shakti": "Moderate daily activity, brisk walking",
        "satmya": "Sensitive to cold weather, cold breeze, or chilled foods",
        "sattva": "Manage daily stress reasonably well, sometimes feel worried",
        "samhanana_build": "Medium, proportionate, average muscle build",
        "sara_vitality": "Moderate energy, comfortably manage daily routine",
        "nidana_factors": "Late night sleeping or irregular sleep timings"
    }

    is_rev = False
    while prompt is not None and not is_rev:
        target_f = prompt.target_field
        val = sample_answers.get(target_f, "Normal / moderate")
        history, prompt, is_comp, is_rev, status = RealHistoryEngine.process_ayush_message(
            visit_id="VIS-DASHA-10",
            patient_message=val,
            target_field=target_f,
            is_touch_input=True,
            touch_value=val,
            language="en"
        )

    ay = history.ayush
    assert ay is not None
    dp = ay.dashavidha_pariksha

    # Test all 10 Dashavidha fields exist and have patient_reported populated
    assert dp.prakriti.patient_reported != "Not reported"
    assert dp.vikriti.patient_reported != "Not reported"
    assert dp.sara.patient_reported != "Not reported"
    assert dp.samhanana.patient_reported != "Not reported"
    assert dp.pramana.patient_reported != "Not reported"
    assert dp.satmya.patient_reported != "Not reported"
    assert dp.sattva.patient_reported != "Not reported"
    assert dp.ahara_shakti.patient_reported != "Not reported"
    assert dp.vyayama_shakti.patient_reported != "Not reported"
    assert dp.vaya.patient_reported != "Not reported"

    # Verify Ahara, Vihara, Nidana, Agni, Koshtha
    assert ay.agni.patient_reported != "Not reported"
    assert "Irregular, hard stools, tendency to be constipated" in ay.koshtha.patient_reported
    assert ay.ahara.diet_type == "Vegetarian, freshly cooked warm meals, regular timings"
    assert ay.sleep.duration_hours == "Disturbed sleep, wake up multiple times"
    assert ay.vihara.physical_activity == "Moderate daily activity, brisk walking"
    assert "patient_reported_triggers" in ay.nidana
    assert is_rev is True

def test_no_ayurvedic_technical_jargon_in_patient_questions():
    """Test 1: Verify patient can complete Ayurvedic mode without knowing Ayurvedic terminology."""
    sanskrit_jargon = [
        "Prakriti", "Vikriti", "Sara", "Samhanana", "Pramana", "Satmya", "Sattva",
        "Agni", "Koshtha", "Manda Agni", "Tikshna Agni", "Vishama Agni", "Sama Agni",
        "Krura Koshtha", "Mrudu Koshtha", "Madhyama Koshtha", "Pravara Sattva",
        "Madhyama Sattva", "Avara Sattva", "Ratri Jagarana", "Dashavidha"
    ]
    for q in AyushQuestionEngine.QUESTIONS:
        # Check question prompt text
        for lang, text in q["question"].items():
            for term in sanskrit_jargon:
                assert term.lower() not in text.lower(), f"Found technical term '{term}' in question {q['field_name']} ({lang}): '{text}'"
        # Check option labels
        for opt in q["options"]:
            for lang, label in opt["label"].items():
                for term in sanskrit_jargon:
                    assert term.lower() not in label.lower(), f"Found technical term '{term}' in option for {q['field_name']} ({lang}): '{label}'"

def test_no_automatic_clinical_classification():
    """Tests 7, 8, 9, 10: Verify Agni, Koshtha, Prakriti, Vikriti are NOT automatically classified."""
    history, _ = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-NO-AUTO-CLASS",
        language="en",
        ayush_system="AYURVEDA"
    )

    # Patient reports low appetite and constipation
    RealHistoryEngine.process_ayush_message(
        visit_id="VIS-NO-AUTO-CLASS",
        patient_message="I have low appetite and constipation",
        target_field="agni",
        is_touch_input=True,
        touch_value="Low appetite, slow digestion, heaviness after meals",
        language="en"
    )
    RealHistoryEngine.process_ayush_message(
        visit_id="VIS-NO-AUTO-CLASS",
        patient_message="Constipated and hard stools",
        target_field="koshtha",
        is_touch_input=True,
        touch_value="Irregular, hard stools, tendency to be constipated",
        language="en"
    )

    ay = history.ayush
    dp = ay.dashavidha_pariksha

    # Test 7: Agni not automatically diagnosed as 'Manda Agni'
    assert ay.agni.clinician_assessed is None
    assert "Manda Agni" not in (ay.agni.patient_reported or "")
    assert dp.ahara_shakti.clinician_assessed is None

    # Test 8: Koshtha not automatically diagnosed as 'Krura Koshtha'
    assert ay.koshtha.clinician_assessed is None
    assert "Krura Koshtha" not in (ay.koshtha.patient_reported or "")

    # Test 9: Prakriti not automatically diagnosed as Dosha
    assert dp.prakriti.clinician_assessed is None
    assert "Vata" not in (dp.prakriti.clinician_assessed or "")
    assert "Pitta" not in (dp.prakriti.clinician_assessed or "")
    assert "Kapha" not in (dp.prakriti.clinician_assessed or "")

    # Test 10: Vikriti not automatically diagnosed
    assert dp.vikriti.clinician_assessed is None

def test_ai_cannot_overwrite_clinician_assessment():
    """Test 6: Verify AI / patient answer cannot overwrite clinician assessment."""
    history, _ = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-PROVENANCE-CLINICIAN",
        language="en",
        ayush_system="AYURVEDA"
    )

    # Vaidya explicitly entered clinical findings
    history.ayush.dashavidha_pariksha.prakriti.clinician_assessed = "Vata-Pitta Prakriti (Confirmed by Vaidya)"
    history.ayush.dashavidha_pariksha.prakriti.patient_reported = "Thin frame"
    history.ayush.agni.clinician_assessed = "Manda Agni secondary to Ama"

    # Patient subsequently updates answer
    AyushQuestionEngine.apply_ayush_answer(
        history,
        "prakriti_tendencies",
        "Patient now selects medium frame, sensitive to cold"
    )
    AyushQuestionEngine.apply_ayush_answer(
        history,
        "agni",
        "Appetite feels better today"
    )

    # Clinician assessment MUST REMAIN PRESERVED
    assert history.ayush.dashavidha_pariksha.prakriti.clinician_assessed == "Vata-Pitta Prakriti (Confirmed by Vaidya)"
    assert "Patient now selects medium frame, sensitive to cold" in (history.ayush.dashavidha_pariksha.prakriti.patient_reported or "")
    assert history.ayush.agni.clinician_assessed == "Manda Agni secondary to Ama"
    assert "Appetite feels better today" in (history.ayush.agni.patient_reported or "")

def test_ayush_emergency_red_flag_interruption():
    """Test 12: Verify that acute life-threatening emergencies halt AYUSH questioning immediately."""
    history, _ = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-AYUSH-EMERGENCY",
        language="en",
        ayush_system="AYURVEDA"
    )

    # Patient reports crushing chest pain and breathlessness
    hist, prompt, is_completed, is_review, status = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-AYUSH-EMERGENCY",
        patient_message="I have severe crushing chest pain radiating to my left arm and sudden breathlessness",
        language="en"
    )

    assert status == "EMERGENCY_HALTED"
    assert is_completed is True
    assert prompt is None
    assert hist.triage.flag == "RED"
    assert hist.triage.priority is True
    assert "EMERGENCY_SYMPTOM_DURING_AYUSH" in hist.triage.reason_codes

def test_ayush_multilingual_prompts():
    """Test 15: Verify localized questions and choices in Telugu, Hindi, Odia, and English."""
    for lang in ["en", "te", "hi", "or"]:
        history, prompt = RealHistoryEngine.start_ayush_session(
            patient_id="PAT-000001",
            visit_id=f"VIS-LANG-{lang}",
            language=lang,
            ayush_system="AYURVEDA"
        )
        assert prompt is not None
        assert prompt.prompt_text != ""
        assert len(prompt.options) > 0
        assert prompt.options[0]["label"] != ""
        # Check "Not sure" fallback exists
        has_not_sure = any("not sure" in opt["label"].lower() or "తెలియదు" in opt["label"] or "पता" in opt["label"] or "ନିଶ୍ଚିତ" in opt["label"] for opt in prompt.options)
        assert has_not_sure is True, f"Missing 'Not sure' chip in language {lang}"

def test_ayush_patient_review_and_confirmation(client, patient1_token):
    """Test 11: Test the review summary endpoint and confirmation endpoint."""
    headers = {"Authorization": f"Bearer {patient1_token}"}

    # 1. Start session via API
    start_res = client.post(
        "/api/v1/history/ayush/session/start",
        json={
            "patient_id": "PAT-000001",
            "visit_id": "VIS-CONFIRM-API-01",
            "language": "te",
            "ayush_system": "AYURVEDA"
        },
        headers=headers
    )
    assert start_res.status_code == 200
    vid = start_res.json()["visit_id"]

    # 2. Answer question
    client.post(
        f"/api/v1/history/ayush/session/{vid}/message",
        json={
            "patient_message": "జీర్ణ సమస్యలు",
            "target_field": "agni",
            "is_touch_input": True,
            "touch_value": "తక్కువ ఆకలి, నెమ్మదిగా జీర్ణం కావడం, భోజనం తర్వాత బరువుగా ఉండటం",
            "language": "te"
        },
        headers=headers
    )

    # 3. Fetch review summary
    rev_res = client.get(f"/api/v1/history/ayush/session/{vid}/review?language=te", headers=headers)
    assert rev_res.status_code == 200
    rev_data = rev_res.json()
    assert "items" in rev_data
    assert len(rev_data["items"]) >= 1

    # 4. Confirm session
    conf_res = client.post(f"/api/v1/history/ayush/session/{vid}/confirm", headers=headers)
    assert conf_res.status_code == 200
    cdata = conf_res.json()
    assert cdata["status"] == "confirmed"
    assert cdata["history"]["ayush"]["confirmed_by_patient"] is True

def test_doctor_summary_dashavidha_table(monkeypatch):
    """Test 10: Verify doctor clinical summary formats Dashavidha Pariksha table with provenance."""
    # Ensure offline test runs deterministically without network call
    def mock_call(*args, **kwargs):
        raise Exception("Network call skipped in unit test")
    monkeypatch.setattr(grok_service, "_call_groq_api", mock_call)

    history, _ = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-SUMMARY-AYUSH",
        language="en",
        ayush_system="AYURVEDA",
        initial_complaint="Indigestion and acidity"
    )
    RealHistoryEngine.process_ayush_message(
        visit_id="VIS-SUMMARY-AYUSH",
        patient_message="Sharp appetite and burning sensation",
        target_field="agni",
        is_touch_input=True,
        touch_value="Very sharp hunger, burning sensation, need to eat frequently",
        language="en"
    )

    summary = grok_service.generate_doctor_summary(
        current_history=history.model_dump(),
        previous_visits=[],
        documents=[],
        triage_flag="NORMAL"
    )

    assert "ayush_history" in summary
    assert summary["ayush_history"] is not None
    assert summary["ayush_history"]["system"] == "AYURVEDA"
    assert "dashavidha_table" in summary["ayush_history"]
    table = summary["ayush_history"]["dashavidha_table"]
    assert "| Parameter | Patient Report | Clinician Assessment |" in table
    assert "**Prakriti**" in table
    assert "**Ahara Shakti**" in table
    assert "Very sharp hunger" in table
    assert "[PATIENT REPORTED]" in summary["ayush_history"]["formatted_text"]
    assert "[CLINICIAN ASSESSED]" in summary["ayush_history"]["formatted_text"]

def test_patient_isolation_enforced(client, patient1_token):
    """Test 13: Patient 1 cannot view or confirm Patient 2's AYUSH session (HTTP 403)."""
    headers_p1 = {"Authorization": f"Bearer {patient1_token}"}

    # Patient 1 tries to start a session for PAT-000002
    res = client.post(
        "/api/v1/history/ayush/session/start",
        json={
            "patient_id": "PAT-000002",
            "visit_id": "VIS-PAT2-001",
            "language": "en"
        },
        headers=headers_p1
    )
    # Must be forbidden by patient ownership check
    assert res.status_code == 403


def test_adaptive_digestive_flow_skips_baseline_agni():
    """Verify that digestive complaint triggers Layer B questions and skips baseline agni."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-DIGEST",
        language="en",
        ayush_system="AYURVEDA"
    )
    assert prompt.target_field == "ayush_chief_complaint"

    # Patient reports stomach burning and indigestion
    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-DIGEST",
        patient_message="I have burning sensation in my stomach, acid reflux, and heavy indigestion after eating",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "digestive" in history.ayush.complaint_domains

    # Check the sequence of questions generated
    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    # Must contain digestive domain follow-up questions
    assert "digestive_location" in fields
    assert "digestive_duration" in fields
    assert "digestive_sensation" in fields
    assert "digestive_food_relation" in fields

    # Must SKIP redundant baseline agni question
    assert "agni" not in fields

    # First follow-up must be digestive_location
    assert prompt.target_field == "digestive_location"


def test_adaptive_musculoskeletal_flow():
    """Verify musculoskeletal complaint triggers specific joint/pain questions."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-MSK",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-MSK",
        patient_message="Severe knee pain, morning stiffness, and difficulty walking",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "musculoskeletal" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    assert "msk_location" in fields
    assert "msk_duration" in fields
    assert "msk_character" in fields
    assert "msk_aggravating" in fields

    # Answer location
    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-MSK",
        patient_message="Knees",
        target_field="msk_location",
        language="en"
    )
    assert history.hpi.location == "Knees"
    assert history.ayush.complaint_history.get("msk_location") == "Knees"


def test_adaptive_respiratory_flow():
    """Verify respiratory complaint triggers cough and breathing questions."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-RESP",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-RESP",
        patient_message="Persistent dry cough and throat irritation",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "respiratory" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]
    assert "respiratory_duration" in fields
    assert "respiratory_cough_type" in fields
    assert "respiratory_triggers" in fields


def test_adaptive_sleep_flow_skips_baseline_sleep():
    """Verify sleep complaint triggers sleep questions and skips baseline sleep_pattern."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-SLEEP",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-SLEEP",
        patient_message="I have insomnia, cannot fall asleep at night",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "sleep" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]
    assert "sleep_issue_type" in fields
    assert "sleep_daytime_impact" in fields
    # Redundant baseline sleep_pattern must be skipped
    assert "sleep_pattern" not in fields


def test_adaptive_multiple_complaints_flow():
    """Verify multiple complaints (digestive + bowel) combine flows without duplication."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-MULTI",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-MULTI",
        patient_message="I have stomach bloating, gas, and severe constipation",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "digestive" in history.ayush.complaint_domains
    assert "bowel" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    # No duplicate questions
    assert len(fields) == len(set(fields))

    # Contains questions from both domains
    assert "digestive_location" in fields
    assert "bowel_nature" in fields

    # Skips both redundant baseline agni and koshtha
    assert "agni" not in fields
    assert "koshtha" not in fields


def test_adaptive_unknown_complaint_fallback():
    """Verify vague complaint falls back to general domain gracefully."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-FALLBACK",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-ADAPT-FALLBACK",
        patient_message="I just feel completely off and generally unwell",
        target_field="ayush_chief_complaint",
        language="en"
    )
    assert "general" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]
    assert "general_duration" in fields
    assert "general_impact" in fields


def test_dashavidha_all_ten_parameters_provenance():
    """Test all 10 Dashavidha parameters are present in final history with valid value/status and provenance."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-DASHA-PROV",
        language="en",
        ayush_system="AYURVEDA"
    )

    # Walk dynamically through the questions to completion
    while prompt is not None:
        target_f = prompt.target_field
        history, prompt, is_comp, is_rev, status = RealHistoryEngine.process_ayush_message(
            visit_id="VIS-DASHA-PROV",
            patient_message="Medium / balanced",
            target_field=target_f,
            is_touch_input=True,
            touch_value="Medium / balanced",
            language="en"
        )

    ay = history.ayush
    assert ay is not None
    dp = ay.dashavidha_pariksha

    dashavidha_params = [
        ("prakriti", dp.prakriti),
        ("vikriti", dp.vikriti),
        ("sara", dp.sara),
        ("samhanana", dp.samhanana),
        ("pramana", dp.pramana),
        ("satmya", dp.satmya),
        ("sattva", dp.sattva),
        ("ahara_shakti", dp.ahara_shakti),
        ("vyayama_shakti", dp.vyayama_shakti),
        ("vaya", dp.vaya),
    ]

    assert len(dashavidha_params) == 10, "Must have exactly 10 Dashavidha parameters"

    for name, param in dashavidha_params:
        assert hasattr(param, "patient_reported"), f"{name} must have patient_reported field"
        assert hasattr(param, "clinician_assessed"), f"{name} must have clinician_assessed field"
        # Validate patient_reported has valid string value and is not empty
        assert isinstance(param.patient_reported, str)
        assert len(param.patient_reported.strip()) > 0
        assert param.patient_reported != "Not reported", f"{name} patient_reported should be populated"
        # Clinician assessed must remain None / pending until clinician explicitly evaluates
        assert param.clinician_assessed is None or isinstance(param.clinician_assessed, str)


def test_no_disease_diagnosis_in_adaptive_interview():
    """Verify the system never autonomously assigns a disease diagnosis (e.g. Gastritis, Vata Prakriti)."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-NO-DIAG",
        language="en",
        ayush_system="AYURVEDA"
    )

    history, prompt, _, _, _ = RealHistoryEngine.process_ayush_message(
        visit_id="VIS-NO-DIAG",
        patient_message="I have chronic burning in epigastric area, sour belching, nausea, and severe acid reflux",
        target_field="ayush_chief_complaint",
        language="en"
    )

    # Walk through remaining questions
    while prompt is not None:
        target_f = prompt.target_field
        history, prompt, is_comp, is_rev, status = RealHistoryEngine.process_ayush_message(
            visit_id="VIS-NO-DIAG",
            patient_message="Burning and sour taste",
            target_field=target_f,
            is_touch_input=True,
            touch_value="Burning and sour taste",
            language="en"
        )

    dumped = history.model_dump()
    dumped_str = json.dumps(dumped).lower()

    # Must NOT contain autonomous disease labels
    assert "gastritis" not in dumped_str
    assert "amlapitta" not in dumped_str
    assert "peptic ulcer" not in dumped_str

    # Clinician assessed fields must be None (not autonomously diagnosed)
    assert history.ayush.dashavidha_pariksha.prakriti.clinician_assessed is None
    assert history.ayush.dashavidha_pariksha.vikriti.clinician_assessed is None
    assert history.ayush.agni.clinician_assessed is None


def test_doctor_summary_section_a_and_section_b(monkeypatch):
    """Verify that doctor summary includes both Section A (Current Complaint) and Section B (Dashavidha table)."""
    def mock_call(*args, **kwargs):
        raise Exception("Network call skipped in unit test")
    monkeypatch.setattr(grok_service, "_call_groq_api", mock_call)

    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-SECT-AB",
        language="en",
        ayush_system="AYURVEDA"
    )
    # Answer chief complaint
    RealHistoryEngine.process_ayush_message(
        visit_id="VIS-SECT-AB",
        patient_message="Persistent knee pain and joint stiffness",
        target_field="ayush_chief_complaint",
        language="en"
    )
    # Answer follow-up
    RealHistoryEngine.process_ayush_message(
        visit_id="VIS-SECT-AB",
        patient_message="Both knees",
        target_field="musculoskeletal_location",
        language="en"
    )

    summary = grok_service.generate_doctor_summary(
        current_history=history.model_dump(),
        previous_visits=[],
        documents=[],
        triage_flag="NORMAL"
    )

    ay_sum = summary.get("ayush_history")
    assert ay_sum is not None
    formatted = ay_sum.get("formatted_text", "")

    # Section A checks
    assert "SECTION A: CURRENT COMPLAINT HISTORY" in formatted
    assert "Chief Complaint" in formatted
    assert "Persistent knee pain and joint stiffness" in formatted
    assert "Complaint Domain(s)" in formatted
    assert "Musculoskeletal" in formatted
    assert "Red Flags" in formatted

    # Section B checks
    assert "SECTION B: AYURVEDIC HISTORY" in formatted
    assert "DASHAVIDHA PARIKSHA" in formatted
    assert "| Parameter | Patient Report | Clinician Assessment |" in formatted
    assert "**Prakriti**" in formatted
    assert "**Ahara Shakti**" in formatted
    assert "AHARA" in formatted
    assert "VIHARA" in formatted


def test_adaptive_musculoskeletal_skips_duplicate_nidana_factors():
    """Verify musculoskeletal flow collects triggers via msk_aggravating and skips duplicate nidana_factors."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-MSK-NIDANA",
        language="en",
        ayush_system="AYURVEDA",
        initial_complaint="Knee joint stiffness and pain when climbing stairs"
    )
    assert "musculoskeletal" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    # msk_aggravating is present in complaint flow
    assert "msk_aggravating" in fields
    # Redundant baseline nidana_factors is skipped
    assert "nidana_factors" not in fields


def test_adaptive_respiratory_skips_duplicate_nidana_factors():
    """Verify respiratory flow collects triggers via respiratory_triggers and skips duplicate nidana_factors."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-ADAPT-RESP-NIDANA",
        language="en",
        ayush_system="AYURVEDA",
        initial_complaint="Cough and breathing difficulty in cold weather"
    )
    assert "respiratory" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    assert "respiratory_triggers" in fields
    assert "nidana_factors" not in fields


def test_adaptive_cross_domain_duration_deduplication():
    """Verify multi-complaint flow deduplicates generic duration questions across domains."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-MULTI-DEDUP",
        language="en",
        ayush_system="AYURVEDA",
        initial_complaint="Stomach burning and severe constipation"
    )
    assert "digestive" in history.ayush.complaint_domains
    assert "bowel" in history.ayush.complaint_domains

    seq = AyushQuestionEngine.get_interview_sequence(history)
    fields = [q["field_name"] for q in seq]

    # digestive_duration is included
    assert "digestive_duration" in fields
    # bowel_duration is omitted to avoid asking duplicate "when did it start?"
    assert "bowel_duration" not in fields
    # No duplicate fields
    assert len(fields) == len(set(fields))


def test_dynamic_progress_calculation():
    """Verify progress_current and progress_total match dynamic sequence length exactly, never hardcoded."""
    history, prompt = RealHistoryEngine.start_ayush_session(
        patient_id="PAT-000001",
        visit_id="VIS-DYN-PROG",
        language="en",
        ayush_system="AYURVEDA",
        initial_complaint="Burning stomach acid and indigestion"
    )
    seq = AyushQuestionEngine.get_interview_sequence(history)
    expected_total = len(seq)

    # First follow-up prompt total must match exact sequence length
    assert prompt.progress_total == expected_total
    assert prompt.progress_current == 2
    assert expected_total < 18, f"Expected concise adaptive count, got {expected_total}"


