import sys
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "part3" / "backend"

sys.path.insert(0, str(BACKEND_DIR))
sys.path = [p for p in sys.path if p not in (str(ROOT_DIR), "", ".")]

from app.services.clinical_history.engine import RealHistoryEngine, ClinicalQuestionEngine, RedFlagRuleEngine
from app.services.llm_service import grok_service

def run_tests():
    print("\n--- Test 1: Greeting / 'Hi hello' Edge Case ---")
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id="VIS-TEST-GREETING",
        patient_message="Hi hello",
        target_field="chief_complaint",
        language="en"
    )
    print(f"Status: {status}")
    print(f"Prompt field: {prompt.field_name}")
    print(f"Prompt text:  {prompt.prompt_text}")
    assert status == "needs_clarification"
    assert history.chief_complaint.text is None
    assert prompt.field_name == "chief_complaint"
    assert "What health problem or symptom" in prompt.prompt_text or "What" in prompt.prompt_text
    print("PASS: 'Hi hello' correctly returned default first question without assuming disease or asking duration.")

    print("\n--- Test 2: Multi-Fact Extraction & Skipping Known Questions ---")
    patient_text = "I have pain on the left side of my chest for four days."
    history, prompt, is_completed, status = RealHistoryEngine.process_message(
        visit_id="VIS-TEST-CHEST",
        patient_message=patient_text,
        target_field="chief_complaint",
        language="en"
    )
    print(f"Status: {status}")
    print(f"Extracted chief_complaint: {history.chief_complaint.canonical}")
    print(f"Extracted location:        {history.hpi.location}")
    print(f"Extracted duration_days:   {history.hpi.duration_days}")
    print(f"Next Predefined Question:  [{prompt.field_name}] {prompt.prompt_text}")

    assert status == "ok"
    assert not is_completed
    assert history.chief_complaint.canonical in ("chest pain", "chest_pain") or "chest" in (history.chief_complaint.text or "")
    assert history.hpi.location == "left"
    assert history.hpi.duration_days == 4.0
    assert prompt.field_name != "duration_days", "Failed: duration_days was re-asked!"
    assert prompt.field_name != "location", "Failed: location was re-asked!"
    assert prompt.field_name == "severity"
    assert prompt.input_type == "scale"
    print("PASS: Skipped location and duration, selected severity.")

    print("\n--- Test 3: Multi-Fact in Follow-Up Turn ---")
    facts_ext = grok_service.extract_clinical_facts("Four days ago, mostly on the left side.", target_field="duration_days")
    facts_map = {}
    if isinstance(facts_ext.get("facts"), list):
        for f in facts_ext["facts"]:
            facts_map[f["field"]] = f.get("normalized_value", f.get("value"))
    for k, v in facts_ext.items():
        if k not in ("response_status", "primary_complaint", "facts", "uncertain_information") and v is not None:
            facts_map[k] = v
    print(f"Extracted facts: {facts_map}")
    assert facts_map.get("location") == "left"
    assert facts_map.get("duration_days") == 4.0 or facts_map.get("duration_days") == 4
    print("PASS: Multi-fact extracted from follow-up turn.")

    print("\n--- Test 4: Fever & Cough Predefined Flow ---")
    history4, prompt4, is_completed4, status4 = RealHistoryEngine.process_message(
        visit_id="VIS-TEST-FEVER",
        patient_message="I have fever and cough for three days.",
        target_field="chief_complaint",
        language="en"
    )
    print(f"Status: {status4}")
    print(f"Chief Complaint: {history4.chief_complaint.canonical}")
    print(f"Duration Days:   {history4.hpi.duration_days}")
    print(f"Next Question:   [{prompt4.field_name}] {prompt4.prompt_text}")
    assert status4 == "ok"
    assert history4.chief_complaint.canonical in ("fever", "cough")
    assert history4.hpi.duration_days == 3.0
    assert prompt4.field_name != "duration_days"
    print("PASS: Fever & cough predefined flow loaded without asking duration.")

    print("\n--- Test 5: Unintelligible / Nonsense Input ---")
    history5, prompt5, is_completed5, status5 = RealHistoryEngine.process_message(
        visit_id="VIS-TEST-NONSENSE",
        patient_message="asdf ghjk random nonsense qwerty",
        target_field="chief_complaint",
        language="en"
    )
    print(f"Status: {status5}")
    print(f"Chief Complaint: {history5.chief_complaint.text}")
    print(f"Prompt field:    {prompt5.field_name}")
    assert status5 == "needs_clarification"
    assert history5.chief_complaint.text is None
    assert prompt5.field_name == "chief_complaint"
    print("PASS: Unintelligible input safely returned default first question without state corruption.")

    print("\n============================================================")
    print(" ALL 5 CLINICAL QUESTION TEST CASES PASSED SUCCESSFULLY! ")
    print("============================================================\n")

if __name__ == "__main__":
    run_tests()
