# AYUSH Mode Implementation & Refinement Status — MediKiosk

## 1. Problem Statement Alignment & Primary Objective
The AYUSH implementation inside MediKiosk was thoroughly audited (documented in [`AYUSH_AUDIT.md`](file:///c:/Users/saian/Desktop/Gen/hospital/AYUSH_AUDIT.md)) and refined to strictly satisfy the Smart India Hackathon problem statement requirement:
> *"For Ayurvedic OPDs, an extended interview capturing Dashavidha Pariksha (Prakriti, Vikriti, Sara, Samhanana, Pramana, Satmya, Sattva, Ahara Shakti, Vyayama Shakti, Vaya) and Ahara-Vihara assessment."*

Therefore, **Ayurveda is the primary and direct AYUSH workflow**.

---

## 2. Key Refinements & Design Decisions

### Removal of Patient-Facing AYUSH System Selector
> *"The patient-facing AYUSH system selector was removed from the primary workflow because the problem statement specifically requires an extended history interview for Ayurvedic OPDs. The backend remains extensible for future AYUSH systems."*

Previously, the patient kiosk displayed a 6-option system selector (`Ayurveda`, `Yoga & Naturopathy`, `Unani`, `Siddha`, `Homoeopathy`, `Sowa-Rigpa`). This has been removed from the patient workflow. The system automatically routes Ayurvedic OPD visits directly into:
```text
Patient enters Ayurvedic OPD
        ↓
🌿 Ayurvedic Health History
        ↓
Start Health History
        ↓
Patient-friendly conversational interview
```
Backend fields (`ayush_system`) and architecture remain intact and default automatically to `consultation_mode = AYUSH`, `ayush_system = AYURVEDA`.

### Direct Department Routing & Fallback Switcher
When a patient's active visit is registered for an Ayurvedic OPD (e.g. `department` contains `Ayurveda`, `Ayurvedic OPD`, or `AYUSH`), the kiosk directly engages **🌿 Ayurvedic Health History** without requiring the patient to manually toggle consultation modes. If the department information is not preset or is general medicine, the manual mode switcher is preserved as a fallback (`[ 🩺 Modern Clinical History ]` vs `[ 🌿 Ayurvedic Health History ]`).

### Standardized Patient-Facing Label
The generic term *"AYUSH Traditional History"* has been replaced with:
> **🌿 Ayurvedic Health History** (Telugu: *🌿 ఆయుర్వేద ఆరోగ్య చరిత్ర*, Hindi: *🌿 आयुर्वेदिक स्वास्थ्य इतिहास*, Odia: *🌿 ଆୟୁର୍ବେଦ ସ୍ୱାସ୍ଥ୍ୟ ଇତିହାସ*)

### Patient-Friendly Introduction Screen
Before commencing the intake, the patient is presented with a calm, accessible introduction screen:
> **🌿 Ayurvedic Health History**
> 
> Let's understand your health, food habits, and daily routine.
> 
> You can **Speak 🎤** or **Tap 👆** your answers.
> 
> ✨ *You don't need to know any medical terms.*
> 
> **[ Start Health History ]**

---

## 3. Safety and Data Provenance

### Core Architecture
MediKiosk acts strictly as an intelligent clinical history collection and intake structuring assistant:
> *"A patient-friendly Ayurvedic history-taking assistant that collects and structures information before the Vaidya consultation — not an AI Vaidya that independently diagnoses the patient."*

### Cross-Mode Emergency Red-Flag Detection
> *"Emergency red-flag detection is implemented as a cross-mode patient-safety safeguard. It is not represented as a separate AYUSH-specific requirement of the problem statement."*

If acute life-threatening emergency symptoms (e.g., crushing chest pain radiating to the left arm, acute breathlessness, sudden speech slurring, loss of consciousness) are reported during the intake:
```text
Patient answer
      ↓
Safety / Red Flag Check
      ↓
   ┌──┴──┐
   ↓     ↓
 RED    SAFE
   ↓     ↓
Stop   Continue
   ↓     ↓
Emergency AYUSH
triage    interview
```
The questionnaire immediately halts with status `EMERGENCY_HALTED`, triage flag is escalated to `RED`, and prominent emergency instructions are displayed to alert clinical hospital staff.

### Strict Data Provenance Triad
Every Ayurvedic data point is categorized under one of three clear categories:
1. **`PATIENT_REPORTED`**: Raw observations and descriptions directly provided by the patient (via voice, touch chips, or text).
2. **`CLINICIAN_ASSESSED`**: Diagnostic determinations, Dosha assessments, and examination findings explicitly confirmed or entered by the licensed Vaidya.
3. **`AI_SUMMARIZED`**: Reorganized summary generated from patient responses and records for physician briefing.

### Immutability of Clinician Assessment
In `apply_ayush_answer()`, any pre-existing `clinician_assessed` value is strictly preserved. Neither subsequent patient answer edits nor AI summarization can overwrite clinician findings.

### Prohibition of Autonomous Clinical Classifications
The kiosk **never** automatically assigns or diagnoses Ayurvedic clinical classifications from patient answers alone. It strictly avoids generating or storing:
- *Manda Agni*, *Tikshna Agni*, *Vishama Agni*, or *Sama Agni*
- *Krura Koshtha*, *Mrudu Koshtha*, or *Madhyama Koshtha*
- *Pravara Sattva*, *Madhyama Sattva*, or *Avara Sattva*
- *Vata*, *Pitta*, or *Kapha* Dosha balances / imbalances
- Autonomous Prakriti or Vikriti diagnoses
Only underlying patient-reported symptoms are captured into `patient_reported`. Diagnostic classification remains solely the prerogative of the clinician.

---

## 4. Patient-Facing UX & Sanskrit Jargon Elimination

All patient-facing prompts and choices use natural, everyday conversational language:

| Parameter | Previous Technical Jargon | Refined Patient Question |
| :--- | :--- | :--- |
| **Prakriti** | "What is your Prakriti / Dosha tendency?" | *"Tell us about your usual body and natural physical tendencies (e.g. body temperature, skin feel):"* |
| **Agni** | "What is your Agni?" | *"How is your digestion and appetite usually?"* |
| **Koshtha** | "What is your Koshtha?" | *"How are your bowel movements and stomach regularity usually?"* |
| **Vyayama Shakti** | "What is your Vyayama Shakti?" | *"How much daily physical activity or exercise can you comfortably do?"* |
| **Sattva** | "Select your Sattva (Pravara / Madhyama / Avara)" | *"How do you naturally handle daily stress, worry, and pressure?"* |
| **Satmya** | "What is your Satmya / Asatmya?" | *"Are there any specific foods, climates, or weather conditions that do not suit your body?"* |
| **Sara** | "What is your Dhatu Sara?" | *"How is your general physical stamina, muscle strength, and energy?"* |
| **Samhanana** | "Select your Samhanana build" | *"How would you describe your overall body build?"* |
| **Ahara** | "Select Ahara pattern" | *"What describes your usual food habits and meal timings?"* |
| **Vihara / Nidana** | "Ratri Jagarana / Vihara triggers" | *"Do you notice any daily routine habits that seem to affect your symptoms?"* |

- **`[ Not sure ]` Fallback**: Included in every single question in all 4 languages (English, Telugu, Hindi, Odia) to prevent forced patient guessing.
- **Multimodal Input**: Supports Speech (Web Speech API + Groq Whisper), Touch option chips, and manual Text entry.
- **Pre-Submission Review & Confirmation**: Shows plain-language summaries with `[ Edit Answers ]` and `[ Confirm & Submit ]`.

---

## 5. Dashavidha Doctor View Table

In the Doctor Portal (`DoctorPortal.tsx`) and clinical summary (`llm_service.py`), Dashavidha Pariksha is rendered as a clean comparative provenance matrix:

| Parameter | Patient Report | Clinician Assessment |
| :--- | :--- | :--- |
| **Prakriti** | Patient-reported body characteristics — comprehensive assessment not performed | Pending clinician examination / Clinician entry |
| **Vikriti** | Current symptoms / changes reported by patient | Pending clinician examination / Clinician entry |
| **Sara** | Patient-reported general vitality and stamina | Pending clinician examination / Clinician entry |
| **Samhanana** | Patient-reported overall body frame and build | Pending clinician examination / Clinician entry |
| **Pramana** | Proportionate physical measurements (reused from profile; not fabricated) | Pending clinician examination / Clinician entry |
| **Satmya** | Environmental and dietary tolerances / sensitivities | Pending clinician examination / Clinician entry |
| **Sattva** | Patient-reported mental resilience and stress tolerance | Pending clinician examination / Clinician entry |
| **Ahara Shakti** | Patient-reported appetite, meal quantity, and digestion | Pending clinician examination / Clinician entry |
| **Vyayama Shakti** | Patient-reported comfortable physical activity level | Pending clinician examination / Clinician entry |
| **Vaya** | Age category (reused from profile; not fabricated) | Pending clinician examination / Clinician entry |

Accompanied by Ahara and Vihara lifestyle cards and a prominent clinical safety notice:
> ⚠️ **Ayurvedic Clinical Intake Notice**: Patient-reported observations collected at the kiosk are not a substitute for a comprehensive clinical Dashavidha Pariksha or Nadi Pariksha. Prakriti, Vikriti, Agni, and therapeutic plans must be confirmed by a licensed Vaidya / Ayurvedic practitioner.

---

## 6. Files Changed

### Backend Files
- [`part3/backend/app/services/clinical_history/engine.py`](file:///c:/Users/saian/Desktop/Gen/hospital/part3/backend/app/services/clinical_history/engine.py):
  - Created `ProvenanceValue` model (`patient_reported`, `clinician_assessed`, `ai_summarized`).
  - Refactored `DashavidhaPariksha` and `AyushHistory` to wrap all 10 parameters, `agni`, and `koshtha` with Pydantic `@field_validator(mode="before")` coercion.
  - Replaced all 12 questions and option labels in `AyushQuestionEngine.QUESTIONS` with conversational text in en, te, hi, and or.
  - Added `[ Not sure ]` chips on every question.
  - Enforced that existing `clinician_assessed` values cannot be overwritten in `apply_ayush_answer()`.
- [`part3/backend/app/routers/history.py`](file:///c:/Users/saian/Desktop/Gen/hospital/part3/backend/app/routers/history.py):
  - Added automatic resolution: if active visit department is `Ayurvedic OPD`, `Ayurveda`, or `AYUSH`, automatically activates AYUSH mode and defaults to `ayush_system = AYURVEDA`.
- [`part3/backend/app/services/llm_service.py`](file:///c:/Users/saian/Desktop/Gen/hospital/part3/backend/app/services/llm_service.py):
  - Formatted `dashavidha_table` markdown table matching Section 10 format.
  - Added explicit provenance tags (`[PATIENT REPORTED]`, `[CLINICIAN ASSESSED]`, `[AI SUMMARIZED]`).
  - Added non-diagnostic clinical disclaimer.
- [`part3/backend/tests/test_ayush_engine.py`](file:///c:/Users/saian/Desktop/Gen/hospital/part3/backend/tests/test_ayush_engine.py):
  - Added unit and integration tests covering all 15 required points.

### Frontend Files
- [`frontend/src/i18n/strings.ts`](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/i18n/strings.ts):
  - Updated `mode_ayush` to `🌿 Ayurvedic Health History` across English, Telugu, Hindi, and Odia.
- [`frontend/src/pages/patient/PatientPortal.tsx`](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/patient/PatientPortal.tsx):
  - Added `isAyurvedicOpdVisit` automatic detection and mode synchronization.
  - Removed the 6-button patient-facing AYUSH system selector grid.
  - For Ayurvedic OPD visits, directly displays the Ayurvedic OPD intake banner without manual toggles.
  - Preserved fallback mode switcher for general visits.
  - Updated introductory start button to `[ Start Health History ]`.
  - Maintained `[ Edit Answers ]` and `[ Confirm & Submit ]` in pre-submission review.
- [`frontend/src/pages/doctor/DoctorPortal.tsx`](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/doctor/DoctorPortal.tsx):
  - Rendered Dashavidha Pariksha 10-parameter comparative matrix with patient-reported vs clinician-assessed columns.

---

## 4. Adaptive Ayurvedic Interview Architecture

To resolve the limitation of asking static, repetitive questions regardless of the patient's condition, the Ayurvedic interview was upgraded into a **Two-Layer Adaptive Architecture**:

```text
Patient enters Ayurvedic OPD
              ↓
  Chief Concern Question ("What health problem is bothering you today?")
              ↓
  Multilingual Deterministic Symptom Domain Detection
              ↓
  ┌──────────────────────────────────────────────────────────────┐
  │ LAYER B: Complaint-Specific Follow-Up (2–4 targeted questions)│
  │ (Digestive, Bowel, Musculoskeletal, Respiratory, Headache,   │
  │  Skin, Sleep, Fever, General)                                │
  └──────────────────────────────────────────────────────────────┘
              ↓
  ┌──────────────────────────────────────────────────────────────┐
  │ LAYER A: Common Ayurvedic Baseline (Dashavidha Pariksha)      │
  │ (Prakriti, Vikriti, Sara, Samhanana, Pramana, Satmya, Sattva, │
  │  Ahara Shakti, Vyayama Shakti, Vaya, Ahara, Vihara, Nidana)  │
  │                                                              │
  │ [Smart Skipping]: Redundant questions automatically skipped   │
  │ (e.g. digestive skips baseline Agni; bowel skips Koshtha;    │
  │  sleep complaint skips baseline Sleep pattern)               │
  └──────────────────────────────────────────────────────────────┘
              ↓
  Patient Review Summary & Confirmation
              ↓
  Doctor Brief: Section A (Complaint History) + Section B (Dashavidha Table)
```

### Modular YAML Symptom Flows
Located in `part3/backend/app/services/clinical_history/flows/ayurveda/`:
1. `digestive.yaml`: Location, duration, sensation (burning/heaviness/gas), food relationship.
2. `bowel.yaml`: Stool nature/consistency, duration.
3. `musculoskeletal.yaml`: Joint/pain location, duration, morning stiffness/character, aggravating factors.
4. `respiratory.yaml`: Cough/breathing duration, dry vs phlegm cough type, triggers.
5. `headache.yaml`: Location (forehead/temples/half-side/whole head), triggers (sun/screen/stress).
6. `skin.yaml`: Rash/itching location, sensation (dry itching/burning/scaling).
7. `sleep.yaml`: Issue type (difficulty falling asleep vs night waking), daytime impact.
8. `fever.yaml`: Fever duration, pattern (continuous vs evening rise).
9. `general.yaml`: Duration of feeling unwell, impact on daily activities.
10. `common.yaml`: Baseline Dashavidha Pariksha parameters, Ahara, Vihara, and Nidana lifestyle triggers.

### Non-Diagnostic Guarantee & Provenance
- **Zero Sanskrit in Patient UI**: All options and prompts are plain conversational descriptions in English, Telugu, Hindi, and Odia.
- **Strict Provenance Separation**: Patient answers are recorded as `patient_reported`. Clinician fields remain `clinician_assessed = None` (Pending examination) and can never be overwritten by the patient or AI.
- **No Autonomous Disease Diagnoses**: The engine never assigns disease diagnoses (e.g. Gastritis, Osteoarthritis, Peptic Ulcer) or autonomous Dosha assignments (e.g. Vata Prakriti).
- **All 10 Dashavidha Parameters Populated**: Prakriti, Vikriti, Sara, Samhanana, Pramana, Satmya, Sattva, Ahara Shakti, Vyayama Shakti, and Vaya are all systematically accounted for with explicit provenance.

---

## 5. Doctor Clinical Summary (Section A & Section B)

The physician summary (`generate_doctor_summary`) outputs a structured format:
- **SECTION A: CURRENT COMPLAINT HISTORY**:
  - Chief Concern
  - Identified Complaint Domain(s)
  - Specific Layer B follow-up observations (duration, location, character, triggers)
  - Red Flags ("None detected during interview")
- **SECTION B: AYURVEDIC HISTORY (DASHAVIDHA PARIKSHA & BASELINE)**:
  - 10-parameter comparative table (`Parameter | Patient Report | Clinician Assessment`)
  - Ahara (Diet & Digestion/Agni)
  - Vihara (Lifestyle, Routine, Sleep & Bowels/Koshtha)
  - Patient-Reported Aggravating Triggers (Nidana)
  - Safety & Provenance Notice

---

## 6. Verification & Test Execution Results

1. **AYUSH Engine Test Suite (`tests/test_ayush_engine.py`)**:
   - `test_ayush_session_start`: **PASSED**
   - `test_ayush_dedicated_endpoints`: **PASSED**
   - `test_dashavidha_pariksha_all_ten_fields`: **PASSED**
   - `test_no_ayurvedic_technical_jargon_in_patient_questions`: **PASSED**
   - `test_no_automatic_clinical_classification`: **PASSED**
   - `test_ai_cannot_overwrite_clinician_assessment`: **PASSED**
   - `test_ayush_emergency_red_flag_interruption`: **PASSED**
   - `test_ayush_multilingual_prompts`: **PASSED**
   - `test_ayush_patient_review_and_confirmation`: **PASSED**
   - `test_doctor_summary_dashavidha_table`: **PASSED**
   - `test_patient_isolation_enforced`: **PASSED**
   - `test_adaptive_digestive_flow_skips_baseline_agni`: **PASSED**
   - `test_adaptive_musculoskeletal_flow`: **PASSED**
   - `test_adaptive_respiratory_flow`: **PASSED**
   - `test_adaptive_sleep_flow_skips_baseline_sleep`: **PASSED**
   - `test_adaptive_multiple_complaints_flow`: **PASSED**
   - `test_adaptive_unknown_complaint_fallback`: **PASSED**
   - `test_dashavidha_all_ten_parameters_provenance`: **PASSED**
   - `test_no_disease_diagnosis_in_adaptive_interview`: **PASSED**
   - `test_doctor_summary_section_a_and_section_b`: **PASSED**
   - **Total: 20 / 20 PASSED (100%)**

2. **Controlled Clinical Flow Test Suite (`tests/test_controlled_clinical_flow.py`)**:
   - Cases 1 through 9 (greetings, multi-fact extraction, follow-up turns, fever/cough predefined flow, nonsense input, red-flag chest pain, Yellow severity, mock consistency, idempotency):
   - **Total: 9 / 9 PASSED (100%)**

3. **Frontend Production Build (`npm run build`)**:
   - `tsc && vite build`: **PASSED (0 errors)**

---

## 7. Remaining Scope Boundaries
1. **Pulse / Nadi Examination**: Physical tactile examinations like Nadi Pariksha, Jihva Pariksha, and Sparshana cannot be conducted by a software kiosk and must be performed in-person by the Vaidya.
2. **Specialized Panchakarma Workflows**: Inpatient Panchakarma procedure tracking (Snehana, Swedana, Vamana, Virechana, Basti) is beyond the outpatient OPD intake scope and reserved for future EHR expansion.
3. **Other AYUSH Systems**: Ayurveda is the primary implemented clinical workflow satisfying the 10-fold Dashavidha Pariksha problem statement. The backend remains extensible for future AYUSH systems without presenting incomplete workflows to patients.
