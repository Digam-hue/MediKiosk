import pytest
from app.services.clinical_history.engine import RealHistoryEngine, RedFlagRuleEngine, HPIState, ClinicalHistoryJSON
from app.services.document_processing.pipeline import StructuredDataExtractor

# ─────────────────────────────────────────────────────────────────────────────
# 1. Deterministic Red-Flag Safety Tests (Person 1 Emergency Protocols)
# ─────────────────────────────────────────────────────────────────────────────

def test_red_flag_abdominal_hematemesis():
    """Vomiting blood (hematemesis) must immediately trigger RED triage."""
    hpi = HPIState(severity=8, vomiting=True, hematemesis=True)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="Severe stomach pain",
        hpi=hpi,
        canonical_complaint="abdominal_pain"
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "ABDOMINAL_EMERGENCY_HEMATEMESIS" in triage.reason_codes

def test_red_flag_abdominal_melena():
    """Black or bloody stool with abdominal pain must trigger RED triage."""
    hpi = HPIState(severity=7, melena=True)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="Stomach pain and black stool",
        hpi=hpi,
        canonical_complaint="abdominal_pain"
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "ABDOMINAL_EMERGENCY_MELENA" in triage.reason_codes

def test_red_flag_anaphylaxis_facial_swelling():
    """Facial/tongue swelling with breathlessness must trigger RED triage."""
    hpi = HPIState(facial_swelling=True, breathlessness=True)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="Severe allergy reaction with swelling",
        hpi=hpi,
        canonical_complaint="allergies"
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "ANAPHYLAXIS_AIRWAY_EMERGENCY" in triage.reason_codes

def test_red_flag_sepsis_altered_consciousness():
    """High fever with confusion or delirium must trigger RED triage."""
    hpi = HPIState(fever=True, altered_consciousness=True)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="High fever and confused state",
        hpi=hpi,
        canonical_complaint="fever"
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "SEVERE_INFECTION_SEPSIS_WARNING" in triage.reason_codes

def test_red_flag_acute_respiratory_distress():
    """Severe breathlessness with cyanosis must trigger RED triage."""
    hpi = HPIState(breathlessness=True, cyanosis=True)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="Difficulty breathing and blue lips",
        hpi=hpi,
        canonical_complaint="cough"
    )
    assert triage.flag == "RED"
    assert triage.priority is True
    assert "ACUTE_RESPIRATORY_DISTRESS_CYANOSIS" in triage.reason_codes

def test_yellow_triage_severe_pain():
    """Severity >= 8 without red-flag criteria must produce YELLOW priority review."""
    hpi = HPIState(severity=8, breathlessness=False, vomiting=False)
    triage = RedFlagRuleEngine.evaluate(
        chief_complaint="Joint pain",
        hpi=hpi,
        canonical_complaint="general"
    )
    assert triage.flag == "YELLOW"
    assert triage.priority is False

# ─────────────────────────────────────────────────────────────────────────────
# 2. Modern Clinical Review & Confirmation Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_modern_review_data_and_confirmation():
    """Verify modern intake review summary generation and patient confirmation."""
    visit_id = "VIS-TEST-MODERN-REV-001"
    
    # 1. Start modern session
    history, _ = RealHistoryEngine.start_session(
        patient_id="PAT-TEST-001",
        visit_id=visit_id,
        language="en",
        initial_complaint="Chest pain"
    )
    
    # 2. Answer questions
    history, _, _, _ = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message="4 days",
        target_field="duration_days",
        language="en"
    )
    
    # 3. Retrieve modern review data
    review = RealHistoryEngine.get_modern_review_data(visit_id, language="en")
    assert review["visit_id"] == visit_id
    assert review["patient_id"] == "PAT-TEST-001"
    assert len(review["items"]) >= 1
    
    item_fields = [it["field_name"] for it in review["items"]]
    assert "chief_complaint" in item_fields
    
    # 4. Confirm modern session
    confirmed = RealHistoryEngine.confirm_modern_session(visit_id)
    assert confirmed.metadata.completed is True
    assert confirmed.metadata.interview_status == "COMPLETED"

# ─────────────────────────────────────────────────────────────────────────────
# 3. Dedicated Prescription Extraction Intelligence Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_prescription_extraction_fallback_and_structure():
    """Verify prescription OCR extraction parser yields structured medication rows."""
    rx_raw_text = """
    APOLLO HOSPITALS
    Dr. Ramesh Varma, MBBS, MD
    Patient: Rajesh Kumar  Age: 45
    Rx:
    1. Tab Paracetamol 650 mg TDS 3 days
    2. Cap Amoxicillin 500 mg BD 5 days
    3. Tab Pantoprazole 40 mg OD 7 days
    """
    result = StructuredDataExtractor.extract_structured_data(rx_raw_text, document_type="PRESCRIPTION")
    
    assert result["document_type"] == "PRESCRIPTION"
    assert "medications" in result
    meds = result["medications"]
    assert len(meds) >= 1
    
    med_names = [m["medicine_name"].lower() for m in meds]
    assert any("paracetamol" in m or "amoxicillin" in m or "pantoprazole" in m for m in med_names)
    
    # Check medication schema fields
    first = meds[0]
    assert "medicine_name" in first
    assert "strength" in first
    assert "dosage_form" in first
    assert "frequency" in first
    assert "confidence" in first
