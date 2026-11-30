"""
part1_mock.py — Demo/Test Mock for Part 1 Clinical History Output

IMPORTANT: This mock is intentionally isolated for demo and testing only.
It now uses the SAME RedFlagRuleEngine as the production pipeline so that
mock output is consistent with live triage rules.

Do NOT add independent clinical triage logic here.
"""
from typing import Dict, Any

from app.services.clinical_history.engine import (
    HPIState,
    RedFlagRuleEngine,
    SymptomLoader,
)


class Part1HistoryEngineMock:
    @staticmethod
    def generate_clinical_history(
        patient_id: str,
        visit_id: str,
        chief_complaint_text: str = "Chest pain",
        is_red_flag: bool = False,
    ) -> Dict[str, Any]:
        """
        Simulate Part 1 output JSON structure.

        Triage priority is determined by the SAME RedFlagRuleEngine used in
        production — not by independent string matching — so that mock and
        live behaviour are always consistent.

        Parameters
        ----------
        is_red_flag : bool
            When True, forces breathlessness=True so the canonical engine
            triggers a RED flag for chest-related complaints.  This makes the
            is_red_flag override explicit rather than a separate code path.
        """
        complaint_lower = chief_complaint_text.lower()

        # Build a minimal HPIState representative of the complaint
        hpi = HPIState(
            severity=7 if is_red_flag else 4,
            breathlessness=True if is_red_flag else False,
            sweating=True if is_red_flag else False,
            radiation="left arm" if is_red_flag else None,
        )

        # Resolve canonical complaint using the same SymptomLoader as production
        canonical = SymptomLoader.match_symptom(chief_complaint_text)
        canonical_str = canonical.replace("_", " ") if canonical not in ("general", "dynamic") else None

        # Evaluate triage using the production rule engine
        triage_result = RedFlagRuleEngine.evaluate(
            chief_complaint=chief_complaint_text,
            hpi=hpi,
            canonical_complaint=canonical_str,
        )

        is_high = triage_result.flag in ("RED", "YELLOW") or triage_result.priority

        return {
            "patient_id": patient_id,
            "visit_id": visit_id,
            "chief_complaint": {
                "complaint": chief_complaint_text,
                "duration": "4 days",
                "severity": "7/10" if is_high else "4/10",
            },
            "hpi": {
                "onset": "Gradual",
                "character": "Squeezing / Pressure" if is_high else "Dull ache",
                "radiation": "Left arm" if is_high else "None",
                "associated_symptoms": ["Breathlessness", "Diaphoresis"] if is_high else ["Mild fatigue"],
            },
            "past_history": {
                "hypertension": True if is_high else False,
                "diabetes": False,
                "previous_episodes": "Similar mild pain 6 months ago",
            },
            "medications": ["Aspirin 75mg daily"] if is_high else [],
            "allergies": ["Penicillin"],
            "family_history": {
                "cad": "Father had MI at age 55",
            },
            "personal_history": {
                "smoking": "Non-smoker",
                "alcohol": "Occasional",
            },
            "review_of_systems": {
                "cardiovascular": "Positive for chest discomfort",
                "respiratory": "Mild shortness of breath" if is_high else "Normal",
            },
            "triage": {
                "priority": "HIGH" if is_high else "NORMAL",
                "red_flag_detected": triage_result.flag == "RED",
                "triage_flag": triage_result.flag,
                "reason_codes": triage_result.reason_codes,
                "reason": (
                    ", ".join(triage_result.reason_codes)
                    if triage_result.reason_codes
                    else "Standard routine consultation"
                ),
            },
        }
