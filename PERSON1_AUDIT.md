# MEDIKIOSK — PERSON 1 ARCHITECTURAL AUDIT (CORE PLATFORM)

**Role**: Clinical AI + Patient Kiosk + Medical Document Intelligence Lead Developer  
**Project**: MediKiosk — Smart India Hackathon  
**Target Scope**: Person 1 (Core Platform: Patient Kiosk, Adaptive Clinical History, Deterministic Red Flags, Multilingual Voice/Touch, Document Intelligence, Timeline, Patient RAG, Physician Summary)  
**AYUSH Scope**: Out-of-scope (strictly preserved without modification).

---

## 1. Executive Summary

MediKiosk addresses the severe clinical history-taking bottleneck in Indian outpatient departments (OPDs). In busy government and district hospitals, physicians have 2–3 minutes per consultation, leading to incomplete history-taking, overlooked red flags, illegible paper records, and cognitive overload.

MediKiosk solves this by having patients provide their history at a multimodal kiosk before meeting the doctor.

This audit assesses the active MediKiosk codebase against the **Person 1** SIH requirements, identifies existing strengths, documents architectural gaps and regressions, and outlines a prioritized implementation roadmap.

---

## 2. Comprehensive Status Matrix

| SIH Core Area | MediKiosk Feature | Current Status | Responsible Files | Gaps / Issues Identified |
|---|---|:---:|---|---|
| **Patient Identification** | JWT auth, Patient ID resolution | ✅ **FUNCTIONAL** | `auth.py`, `models.py`, `PatientPortal.tsx` | Auto-resolves active visit or creates WAITING visit; secure role validation. |
| **Language Selection** | EN, TE, HI, OR early selection | 🟡 **PARTIAL** | `strings.ts`, `PatientPortal.tsx` | All 4 languages supported in i18n dictionary, but some screens have hardcoded fallback strings and intake lacks explicit initial Language Selection step before intake. |
| **Consent & Privacy** | Patient consent explanation | ❌ **MISSING** | `PatientPortal.tsx` | Intake starts immediately without a dedicated, patient-friendly consent explanation ("Your answers will be recorded and shared with the healthcare team..."). |
| **Chief Complaint** | Voice + touch quick options | 🟡 **PARTIAL** | `PatientPortal.tsx`, `engine.py` | Starts with free-form text/voice prompt; lacks large visual touch tiles for common symptoms (Fever, Cough, Pain, Headache, Stomach, Breathing, etc.). |
| **Adaptive History** | Domain-based question engine | ✅ **FUNCTIONAL** | `engine.py`, `part1/config/symptoms/*.yaml` | 12 YAML flows (chest pain, headache, fever, abdominal, diarrhea, cough, eye, leg, stroke, weakness, general). Adaptive question selection works via `ClinicalQuestionEngine`. |
| **HPI Structuring** | Onset, duration, severity, character | ✅ **FUNCTIONAL** | `engine.py`, `HPIState` | Captures duration, severity (0–10 scale), triggers, relieving factors, radiation, associated symptoms. |
| **Red-Flag Engine** | Deterministic emergency rules | 🟡 **PARTIAL** | `engine.py` (`RedFlagRuleEngine`) | Covers Stroke (FAST), Cardiac/Chest pain, Fever+Respiratory, Acute Vision Loss. **Missing**: Abdominal emergencies (hematemesis, melena, rigidity), Anaphylaxis/Allergic swelling, Severe infection with altered consciousness. |
| **Emergency Halt** | RED triage interrupts questioning | ✅ **FUNCTIONAL** | `engine.py`, `PatientPortal.tsx` | When RED is detected, questioning halts immediately, priority becomes HIGH, emergency message displays. |
| **Triage Feedback** | GREEN, YELLOW, RED tiers | 🟡 **PARTIAL** | `engine.py`, `PatientPortal.tsx` | RED is handled prominently. YELLOW ("Your information will be given priority for clinical review") is not visibly messaged to the patient. |
| **Voice Interaction** | Whisper ASR + Web Speech + TTS | ✅ **FUNCTIONAL** | `voice.py`, `client.ts`, `PatientPortal.tsx` | Dual-engine: Web Speech API for live transcription + Groq Whisper Large V3 Turbo for high-accuracy multilingual ASR + Edge TTS audio read-aloud. |
| **Voice + Touch Dual Mode** | Non-voice alternatives for all | ✅ **FUNCTIONAL** | `PatientPortal.tsx` | 0–10 scale, duration chips, yes/no buttons, touch options provided for all questions. |
| **Review & Confirmation** | Pre-submission summary & edit | 🟡 **PARTIAL** | `history.py`, `PatientPortal.tsx` | Implemented for AYUSH (`/history/ayush/session/{id}/review`), but **MISSING for Modern OPD intake**. Modern intake jumps straight to completion without a review/confirm modal. |
| **End Interview** | Graceful early exit & save | ✅ **FUNCTIONAL** | `history.py`, `engine.py`, `PatientPortal.tsx` | Explicit `⏹ End Interview` saves partial intake as `INCOMPLETE`, tracks answered questions, and allows `▶️ Resume Interview`. |
| **Data Provenance** | Source attribution | ✅ **FUNCTIONAL** | `engine.py`, `schemas.py` | `PATIENT_REPORTED`, `CLINICIAN_ASSESSED`, `AI_SUMMARIZED`, `NOT_REPORTED`. |
| **Document OCR** | PyMuPDF, Tesseract, EasyOCR | ✅ **FUNCTIONAL** | `pipeline.py`, `documents.py` | Multi-engine OCR with image preprocessing and CPU fallback. |
| **Lab Report Extraction** | Structured lab tests & ranges | ✅ **FUNCTIONAL** | `pipeline.py` | Deterministic regex parser + Groq AI fallback; extracts test name, value, unit, reference range, status (LOW, NORMAL, HIGH, ABNORMAL, CRITICAL). |
| **Prescription Extraction** | Medication, dose, frequency, duration | ❌ **MISSING / WEAK** | `pipeline.py` | `pipeline.py` is tailored for lab reports; lacks dedicated prescription parser extracting medication name, strength, route, frequency, duration, and instructions with confidence scoring. |
| **Document Verification** | Confidence rating & warnings | ✅ **FUNCTIONAL** | `pipeline.py`, `models.py` | Tags tests with HIGH, MEDIUM, LOW confidence; filters citations, DOI, PMID, formulas. |
| **Medical Timeline** | Chronological patient history | ❌ **MISSING IN V3** | `documents.py` (Part 2 had prototype; missing in Part 3 backend) | No unified API endpoint or frontend tab weaving visits, documents, and prescriptions chronologically with source links. |
| **Document Traceability** | Source document link | ✅ **FUNCTIONAL** | `documents.py`, `DoctorPortal.tsx` | Documents linked by `document_id` and downloadable via `/documents/{id}/file`. |
| **Patient-Isolated RAG** | Scoped health Q&A | ✅ **FUNCTIONAL** | `rag_service.py`, `PatientPortal.tsx` | Strict `patient_id` scoping in SQL and embedding lookup. Zero cross-patient leakage. |
| **Physician-Ready Summary** | Concise, non-diagnostic brief | ✅ **FUNCTIONAL** | `llm_service.py`, `doctor.py` | Non-diagnostic Groq summary citing patient statements; strict guardrails preventing AI diagnosis. |
| **Accessibility & Kiosk UX** | Touch targets, contrast, audio | 🟡 **PARTIAL** | `PatientPortal.tsx` | Large touch buttons exist, but the start flow needs a unified Kiosk wizard (`Language -> Consent -> Complaint -> Questions -> Review -> Done`). |

---

## 3. Detailed Audit of Gaps & Weaknesses

### Gap 1: Missing Consent & Privacy Explanation (SIH Req #7)
- **Current Behavior**: Upon logging in or switching to intake, the patient is immediately presented with the chief complaint input.
- **Required Behavior**: Before collecting sensitive clinical information, display a welcoming, simple consent card:
  > *"Your answers will be recorded and shared with your doctor to assist in your consultation today. Your privacy is protected."*
  with clear `[ Continue ]` and `[ Cancel / Back ]` actions.

### Gap 2: Chief Complaint Visual Touch Tiles (SIH Req #8 & #38)
- **Current Behavior**: Modern intake begins with an open text box / microphone.
- **Required Behavior**: Kiosk users (especially elderly or low-literacy patients) need instant touch tiles for the most common reasons for visit:
  - 🌡️ **Fever / Temperature**
  - 🤧 **Cough / Cold**
  - 🤕 **Headache**
  - 🤢 **Stomach / Abdominal Pain**
  - 🫀 **Chest Pain / Discomfort**
  - 🫁 **Breathing Problem**
  - 🦵 **Body / Joint Pain**
  - 🩺 **Other / General Problem**
  along with voice and free-text typing.

### Gap 3: Review & Confirmation for Modern Clinical History (SIH Req #21)
- **Current Behavior**: Only AYUSH OPD has a `/review` and `/confirm` modal. When a Modern medicine patient answers the final question, the session flips immediately to `is_completed: True`.
- **Required Behavior**: Prior to final submission, modern intake must present a clean, localized summary:
  ```text
  You told us:
  • Main problem: Chest pain
  • Started: 3 days ago
  • Severity: 7/10
  • Difficulty breathing: Yes
  Is this correct?
  [ Confirm & Submit ]  [ Edit / Change Answers ]
  ```
  with backend endpoints:
  - `GET /api/v1/history/session/{visit_id}/review`
  - `POST /api/v1/history/session/{visit_id}/confirm`

### Gap 4: Extended Deterministic Red-Flag Rules (SIH Req #13)
- **Current Behavior**: `RedFlagRuleEngine.evaluate` checks FAST stroke, cardiac chest pain, and fever with breathlessness.
- **Required Behavior**: Extend deterministic rules for critical life-threatening OPD presentations:
  1. **Abdominal Emergency**: Severe abdominal pain (severity >= 7) accompanied by vomiting blood (*hematemesis*), black/tarry stool (*melena*), or abdominal rigidity.
  2. **Severe Allergic Emergency / Anaphylaxis**: Sudden breathing difficulty combined with facial, lip, or tongue swelling or hives.
  3. **Severe Systemic Infection / Sepsis warning**: High fever with confusion, altered consciousness, or extreme lethargy.
  4. **Acute Respiratory Distress**: Inability to speak full sentences due to severe breathlessness or blue/grey lips (*cyanosis*).

### Gap 5: Dedicated Prescription Document Extraction (SIH Req #27)
- **Current Behavior**: `DocumentProcessingPipeline` in `pipeline.py` is specialized for lab reports (`tests` table with ranges). Prescriptions uploaded either produce empty medication arrays or get forced into the lab report schema.
- **Required Behavior**: Add a dedicated `extract_prescription_data` pipeline:
  - Extracts structured medications:
    `medicine_name`, `strength`, `dosage_form` (tablet, syrup, injection), `route` (oral, topical), `frequency` (OD, BD, TDS), `duration`, `instructions` (before/after food).
  - Flags low OCR confidence with `"Needs verification"` and provides warnings on suspicious dosages.

### Gap 6: Unified Medical Timeline (SIH Req #29 & #30)
- **Current Behavior**: Part 2 had a standalone timeline prototype; Part 3 has separate endpoints for visits, documents, and prescriptions.
- **Required Behavior**:
  - Implement `GET /api/v1/patients/{patient_id}/timeline`:
    Merges all past visits, uploaded medical documents (lab reports, discharge summaries, prescriptions), and doctor consultations in chronological order with dates, document types, summaries, and source IDs.
  - Expose a dedicated **Medical Timeline** tab in the patient portal and doctor portal with direct document viewing/download links.

### Gap 7: Triage Level Feedback (SIH Req #15)
- **Current Behavior**: Only RED triage triggers a banner (`Emergency Triage Interruption`).
- **Required Behavior**:
  - `YELLOW` priority: Inform patient gently: *"Please continue. Your information will be given priority for clinical review."*
  - `GREEN` priority: Seamless standard continuation.

---

## 4. Architectural Compatibility & AYUSH Isolation

- **Non-Interference Rule**: Person 1 enhancements MUST NOT touch:
  - `part3/backend/app/services/clinical_history/flows/ayurveda/`
  - `AyushHistory`, `DashavidhaPariksha`, `ClinicianNotes`
  - `/doctor/visits/{visit_id}/ayush-assessment`
  - Doctor portal Ayurvedic assessment tables
- **Shared Infrastructure**:
  - `RealHistoryEngine` routes `consultation_mode == "AYUSH"` to `start_ayush_session` and `process_ayush_message`.
  - Person 1 improvements to `start_session`, `process_message`, and `RedFlagRuleEngine` strengthen Modern OPD while preserving AYUSH isolation.

---

## 5. Recommended Implementation Roadmap

1. **Phase 1: Deterministic Safety & Red-Flag Expansion**:
   - Add abdominal emergency, anaphylaxis, severe respiratory distress, and sepsis rules to `RedFlagRuleEngine`.
   - Update tests in `test_clinical_history.py` and `test_end_interview.py`.
2. **Phase 2: Modern Clinical Review & Confirmation**:
   - Add `get_review_data` and `confirm_session` to `RealHistoryEngine` and expose endpoints in `history.py`.
3. **Phase 3: Prescription Document Intelligence**:
   - Add dedicated prescription parsing in `pipeline.py` with medicine, dose, frequency, duration, route, instructions, and confidence ratings.
4. **Phase 4: Unified Medical Timeline API**:
   - Add `GET /patients/{patient_id}/timeline` endpoint in `documents.py` or `patients.py` aggregating visits, documents, and prescriptions chronologically.
5. **Phase 5: Patient Portal UI/UX Polish**:
   - Implement Consent Step before intake.
   - Add visual Chief Complaint Touch Tiles.
   - Add Modern Review & Confirmation Modal.
   - Integrate Medical Timeline tab with source document links.
   - Localize all prompts and messages across English, Telugu, Hindi, and Odia.
6. **Phase 6: Verification & Validation**:
   - Run backend test suite.
   - Run frontend `npm run build`.
   - Validate live demo flows.
