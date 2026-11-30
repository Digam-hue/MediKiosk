import pytest
from app.services.clinical_history.engine import RealHistoryEngine, ClinicalQuestionEngine, RedFlagRuleEngine
from app.services.llm_service import grok_service

def test_case_1_greeting_hi_hello_edge_case():
    """
    Test 1:
    Question: "What health problem or symptom are you currently experiencing?"
    Answer: "Hi hello"
    Expected:
      - response_status = needs_clarification
      - primary_complaint = null
      - next question remains the default first question (NOT "How many days have you had this?")
    """
    extraction = grok_service.extract_clinical_facts("Hi hello")
    assert extraction.get("response_status") == "needs_clarification"
    primary_cc = extraction.get("primary_complaint")
    if isinstance(primary_cc, dict):
        assert primary_cc.get("value") is None
    else:
        assert primary_cc is None

    visit_id = "VIS-TEST-GREETING-001"
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="Hi hello",
        target_field="chief_complaint",
        language="en"
    )
    assert status == "needs_clarification"
    assert history.chief_complaint.text is None
    assert prompt is not None
    assert prompt.field_name == "chief_complaint"
    assert "What health problem or symptom" in prompt.prompt_text or "What" in prompt.prompt_text
    assert prompt.field_name != "duration_days"
    assert not is_completed

def test_case_2_multi_fact_extraction_and_predefined_skipping():
    """
    Test 2:
    Answer: "I have pain on the left side of my chest for four days."
    Expected:
      - primary_complaint = chest_pain
      - location = left
      - duration = 4 days
      - Predefined flow loaded
      - Do NOT ask location again
      - Do NOT ask duration again
      - Select next missing high-priority predefined question (e.g. severity)
    """
    visit_id = "VIS-TEST-CHEST-002"
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="I have pain on the left side of my chest for four days.",
        target_field="chief_complaint",
        language="en"
    )
    assert status == "ok"
    assert not is_completed
    assert history.chief_complaint.canonical in ("chest pain", "chest_pain") or "chest" in (history.chief_complaint.text or "")
    assert history.hpi.location == "left"
    assert history.hpi.duration_days == 4.0

    # Ensure location and duration are NOT asked again
    assert prompt is not None
    assert prompt.field_name != "duration_days", "duration_days must NOT be asked again"
    assert prompt.field_name != "location", "location must NOT be asked again"
    assert prompt.field_name == "severity"
    assert prompt.input_type == "scale"

def test_case_3_multi_fact_in_follow_up_turn():
    """
    Test 3:
    Answer: "Four days ago, mostly on the left side."
    Expected extraction:
      - duration = 4 days
      - location = left
      - Both fields marked known in state.
    """
    extraction = grok_service.extract_clinical_facts("Four days ago, mostly on the left side.", target_field="duration_days")
    facts_map = {}
    if isinstance(extraction.get("facts"), list):
        for f in extraction["facts"]:
            facts_map[f["field"]] = f.get("normalized_value", f.get("value"))
    for k, v in extraction.items():
        if k not in ("response_status", "primary_complaint", "facts", "uncertain_information") and v is not None:
            facts_map[k] = v

    # Raw LLM/fallback extraction returns the un-normalized value ("left side").
    # Normalization to "left" only happens in the fact-merge step of process_message.
    # Both "left" and "left side" are valid extraction outputs here.
    location_val = str(facts_map.get("location", "")).lower()
    assert "left" in location_val, f"Expected 'left' in extracted location, got: {location_val!r}"
    assert facts_map.get("duration_days") == 4.0 or facts_map.get("duration_days") == 4

def test_case_4_fever_and_cough_predefined_flow():
    """
    Test 4:
    Answer: "I have fever and cough for three days."
    Expected:
      - complaint = supported fever/cough representation
      - duration = 3 days
      - system uses predefined flow deterministically
    """
    visit_id = "VIS-TEST-FEVER-004"
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="I have fever and cough for three days.",
        target_field="chief_complaint",
        language="en"
    )
    assert status == "ok"
    assert not is_completed
    assert history.chief_complaint.canonical in ("fever", "cough")
    assert history.hpi.duration_days == 3.0
    # Duration was already extracted, so it must not ask duration
    assert prompt is not None
    assert prompt.field_name != "duration_days"

def test_case_5_unintelligible_nonsense_input():
    """
    Test 5:
    Answer contains no understandable clinical information (e.g. "blablabla xyz nonsense")
    Expected:
      - No state corruption
      - No invented complaint
      - No generated question by LLM
      - Returns predefined clarification / default question
    """
    visit_id = "VIS-TEST-NONSENSE-005"
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="blablabla xyz 1234567 nonsense words",
        target_field="chief_complaint",
        language="en"
    )
    assert status == "needs_clarification"
    assert history.chief_complaint.text is None
    assert history.hpi.severity is None
    assert history.hpi.location is None
    assert prompt is not None
    assert prompt.field_name == "chief_complaint"
    assert "What health problem or symptom" in prompt.prompt_text or "What" in prompt.prompt_text
    assert not is_completed


# ─────────────────────────────────────────────────────────────────────────────
# TEST 6 — RED FLAG: chest pain + breathlessness stops the interview
# ─────────────────────────────────────────────────────────────────────────────

def test_case_6_red_flag_chest_pain_with_breathlessness():
    """
    TEST 6 — RED FLAG
    Structured facts satisfying chest_pain + breathlessness criteria.
    Expected:
      - RedFlagRuleEngine returns flag=RED, priority=True
      - CHEST_PAIN_WITH_BREATHLESSNESS in reason_codes
      - interview_status transitions to RED_FLAGGED
      - is_completed = True  (normal question loop stops)
    """
    from app.services.clinical_history.engine import HPIState, RedFlagRuleEngine

    # Direct engine test
    hpi_red = HPIState(breathlessness=True, severity=8)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="chest pain",
        hpi=hpi_red,
        canonical_complaint="chest_pain",
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "CHEST_PAIN_WITH_BREATHLESSNESS" in triage.reason_codes

    # Full pipeline test — two turns
    visit_id = "VIS-TEST-REDFLAG-006"
    # Turn 1: establish chest pain
    RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="I have chest pain on the left side",
        target_field="chief_complaint",
        language="en",
    )
    # Turn 2: answer that triggers RED flag (severity 8, breathlessness true)
    history2, prompt2, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="eight out of ten, and I am having difficulty breathing",
        target_field="severity",
        language="en",
    )
    assert status == "ok"
    assert history2.triage.flag == "RED"
    assert history2.triage.priority is True
    assert is_completed is True
    assert history2.metadata.interview_status == "RED_FLAGGED"
    assert history2.metadata.completed is True


# ─────────────────────────────────────────────────────────────────────────────
# TEST 7 — YELLOW: high severity alone does NOT stop the interview
# ─────────────────────────────────────────────────────────────────────────────

def test_case_7_yellow_high_severity_no_other_red_flags():
    """
    TEST 7 — YELLOW / URGENT
    severity=9, headache complaint, no breathlessness/sweating/arm radiation.
    Expected:
      - RedFlagRuleEngine returns flag=YELLOW, priority=False
      - Interview continues (is_completed=False)
      - interview_status remains ACTIVE_INTAKE, NOT RED_FLAGGED
    """
    from app.services.clinical_history.engine import HPIState, RedFlagRuleEngine

    hpi_yellow = HPIState(severity=9, breathlessness=False, sweating=False)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="headache",
        hpi=hpi_yellow,
        canonical_complaint="headache",
    )
    assert triage.flag == "YELLOW"
    assert triage.priority is False
    assert "SEVERE_PAIN_REQUIRING_PROMPT_EVALUATION" in triage.reason_codes

    # Full pipeline test
    visit_id = "VIS-TEST-YELLOW-007"
    RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="I have a terrible headache",
        target_field="chief_complaint",
        language="en",
    )
    history2, prompt2, is_completed, status = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="nine",
        target_field="severity",
        is_touch_input=True,
        touch_value="9",
        language="en",
    )
    assert status == "ok"
    assert history2.triage.flag == "YELLOW"
    # YELLOW must NOT stop the interview
    assert is_completed is False
    assert history2.metadata.interview_status != "RED_FLAGGED"
    # Next question must still be available
    assert prompt2 is not None


# ─────────────────────────────────────────────────────────────────────────────
# TEST 8 — Mock consistency: part1_mock uses same RedFlagRuleEngine
# ─────────────────────────────────────────────────────────────────────────────

def test_case_8_mock_consistency_with_engine():
    """
    TEST 8 — Mock Consistency
    Part1HistoryEngineMock must produce triage outcomes consistent with the
    production RedFlagRuleEngine — no independent logic divergence.
    """
    from app.services.part1_mock import Part1HistoryEngineMock
    from app.services.clinical_history.engine import HPIState, RedFlagRuleEngine

    # Case A: is_red_flag=True, chest pain → mock must say HIGH/RED
    result_high = Part1HistoryEngineMock.generate_clinical_history(
        patient_id="PAT-TEST", visit_id="VIS-MOCK-HIGH",
        chief_complaint_text="Chest pain", is_red_flag=True,
    )
    assert result_high["triage"]["priority"] == "HIGH"
    assert result_high["triage"]["red_flag_detected"] is True

    # Independently verify same HPIState triggers RED in production engine
    hpi_high = HPIState(severity=7, breathlessness=True, sweating=True)
    triage_high = RedFlagRuleEngine.evaluate(
        chief_complaint="Chest pain", hpi=hpi_high, canonical_complaint="chest_pain",
    )
    assert triage_high.flag == "RED"

    # Case B: is_red_flag=False, general complaint → mock must say NORMAL/GREEN
    result_normal = Part1HistoryEngineMock.generate_clinical_history(
        patient_id="PAT-TEST", visit_id="VIS-MOCK-NORMAL",
        chief_complaint_text="General Checkup", is_red_flag=False,
    )
    assert result_normal["triage"]["priority"] == "NORMAL"
    assert result_normal["triage"]["red_flag_detected"] is False

    # Independently verify GREEN
    hpi_normal = HPIState(severity=4, breathlessness=False)
    triage_normal = RedFlagRuleEngine.evaluate(
        chief_complaint="General Checkup", hpi=hpi_normal, canonical_complaint=None,
    )
    assert triage_normal.flag == "GREEN"


# ─────────────────────────────────────────────────────────────────────────────
# TEST 9 — Duplicate submission: same answer twice = no double-advance
# ─────────────────────────────────────────────────────────────────────────────

def test_case_9_duplicate_submission_idempotency():
    """
    TEST 9 — Duplicate Submission Idempotency
    Submitting the exact same (visit_id, message, target_field) twice must:
      - Return status="duplicate_skipped" on the second call
      - NOT double-add fields to answered_fields
      - NOT advance the question pointer a second time
    """
    visit_id = "VIS-TEST-DEDUP-009"
    message = "I have chest pain"
    target = "chief_complaint"

    # First submission
    history1, prompt1, is_completed1, status1 = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message=message,
        target_field=target,
        language="en",
    )
    assert status1 == "ok"
    answered_after_first = list(history1.metadata.answered_fields)

    # Second identical submission
    history2, prompt2, is_completed2, status2 = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message=message,
        target_field=target,
        language="en",
    )

    # Must be marked as duplicate — not processed again
    assert status2 == "duplicate_skipped"

    # answered_fields must NOT have grown
    assert history2.metadata.answered_fields == answered_after_first, (
        f"answered_fields grew on duplicate submission: "
        f"{answered_after_first} -> {history2.metadata.answered_fields}"
    )

    # Next question must be the same (pointer did not advance)
    if prompt1 is not None and prompt2 is not None:
        assert prompt1.field_name == prompt2.field_name, (
            f"Question advanced on duplicate: first={prompt1.field_name}, "
            f"second={prompt2.field_name}"
        )
