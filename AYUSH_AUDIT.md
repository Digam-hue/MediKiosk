# AYUSH Clinical Workflow Audit: Patient-Friendly Ayurvedic Intake for MediKiosk
**MediKiosk AI Clinical History Software Platform (SIH26047)**
*Audit Timestamp: September 2026*  
*Workspace: `c:\Users\saian\Desktop\Gen\hospital`*

---

## 1. Existing Relevant Files

### Backend (Python / FastAPI)
* **`part3/backend/app/services/clinical_history/engine.py`**:
  * Core clinical history state machine (`ClinicalHistoryJSON`), triage logic (`RedFlagRuleEngine`), and the initial AYUSH data models (`AyushHistory`, `DashavidhaPariksha`, `AharaDetails`, `ViharaDetails`, `SleepDetails`, `BowelDetails`).
  * `AyushQuestionEngine` defining questions, adaptive branching, and review formatting.
* **`part3/backend/app/routers/history.py`**:
  * Clinical session endpoints: `/history/session/start`, `/history/session/{visit_id}/message`, `/history/ayush/session/start`, `/history/ayush/session/{visit_id}/message`, `/history/ayush/confirm`, `/history/ayush/review/{visit_id}`.
* **`part3/backend/app/routers/voice.py`**:
  * Voice pipeline endpoints: `/voice/transcribe` (Groq Whisper Large V3 ASR), `/voice/tts` (Microsoft Edge Neural regional TTS).
* **`part3/backend/app/services/llm_service.py`**:
  * Multi-turn conversational clinical intelligence (`grok_service`), fact extraction, SBAR/SOAP doctor clinical briefing generator with structured AYUSH documentation.
* **`part3/backend/app/database.py` & `part3/backend/app/models.py`**:
  * PostgreSQL database models including `visits` and `clinical_histories` storing full JSON state inside the `history_json` JSONB column.
* **`part3/backend/app/routers/doctor.py`**:
  * Doctor dashboard APIs delivering formatted clinical records and triage status.
* **`part3/backend/tests/test_ayush_engine.py`**:
  * Unit and integration tests covering the initial AYUSH intake engine.

### Frontend (React / TypeScript / Vite / TailwindCSS)
* **`frontend/src/pages/patient/PatientPortal.tsx`**:
  * Patient intake kiosk interface: mode switcher (`Modern` vs `AYUSH`), AYUSH system selector, live speech-to-text recording, neural TTS playback, touch choice chips, and pre-submission confirmation modal.
* **`frontend/src/pages/doctor/DoctorPortal.tsx`**:
  * Clinician portal displaying SBAR briefings and structured AYUSH Dashavidha Pariksha summaries.
* **`frontend/src/i18n/strings.ts`**:
  * Multilingual localization dictionary for English, Telugu, Hindi, and Odia (`en`, `te`, `hi`, `or`).
* **`frontend/src/types/index.ts`**:
  * TypeScript type definitions for clinical sessions, questions, and AYUSH states.

---

## 2. Existing Clinical Workflow
1. **Patient Authentication / Selection**: Patient logs into kiosk or selects active OPD visit token.
2. **Consultation Mode Selection**: Kiosk provides choice between "Modern Clinical Intake" (Allopathy) and "🌿 AYUSH Intake".
3. **Department / System Selection**: Under AYUSH, systems are listed (Ayurveda, Yoga & Naturopathy, Unani, Siddha, Homoeopathy) with primary deep clinical flow for **Ayurveda**.
4. **Adaptive Question Flow**: Single-question step-by-step interview capturing patient symptoms, health habits, daily routine, and body characteristics.
5. **Real-Time Safety Check**: Continuous deterministic triage via `RedFlagRuleEngine` evaluates red-flag emergency symptoms on every turn.
6. **Pre-Submission Review**: Patient reviews structured summary of answers before final submission.
7. **Doctor Review**: Clinician reviews structured summary in the Doctor Portal before consultation.

---

## 3. Existing Question Engine
* **Architecture**: The existing `ClinicalQuestionEngine` handles standard HPI branching. `AyushQuestionEngine` provides a deterministic state-driven questionnaire.
* **Current Limitation**: In the initial `AyushQuestionEngine.QUESTIONS`, questions and touch choices contained technical Sanskrit terms (e.g., `(Sama Agni)`, `(Vishama Agni)`, `(Tikshna Agni)`, `(Manda Agni)`, `(Krura Koshtha)`, `(Pravara Sattva)`, `(Divasvapna)`, `(Ratri Jagarana)`).
* **Clinical UX Mandate**: The patient must **never** be confronted with technical Sanskrit terms. The question engine must present everyday, natural questions about health, food, digestion, body build, and routine, while mapping responses internally into classical Dashavidha Pariksha, Ahara, and Vihara structures for the practitioner.

---

## 4. Existing Voice Pipeline
* **Speech-to-Text (ASR)**:
  * Browser-level Web Speech API for low-latency live streaming text feedback.
  * Server-side `/voice/transcribe` powered by Groq Whisper Large V3 (`whisper-large-v3`) with native multilingual support for Indian languages (Telugu, Hindi, Odia, English).
* **Text-to-Speech (TTS)**:
  * Server-side `/voice/tts` utilizing Microsoft Edge Neural regional voices (`te-IN-ShrutiNeural`, `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`, `en-US-JennyNeural`).
  * Auto-readout of each question prompt when voice mode is active.
* **Safety & Fallback**:
  * If microphone input fails or ambient clinic noise interferes, every question features large touch-selectable chips and a `[ Not sure ]` / skip option.

---

## 5. Existing Multilingual Pipeline
* **Coverage**: Full native 4-language support across English (`en`), Telugu (`te`), Hindi (`hi`), and Odia (`or`).
* **Localization Points**:
  * Frontend UI chrome and labels in `frontend/src/i18n/strings.ts`.
  * Each question definition in `AyushQuestionEngine` has localized `question` strings and localized option `label`s for all 4 languages.
  * Spoken voice output matches the selected language via appropriate neural TTS voices.

---

## 6. Existing Database Structures
* **Visits Table (`visits`)**: Contains `id`, `patient_id`, `doctor_id`, `department`, `status`, `triage_priority`, and timestamps.
* **Clinical Histories Table (`clinical_histories`)**:
  * `history_json`: PostgreSQL `JSONB` column storing the full `ClinicalHistoryJSON` document.
  * Natively stores the `ayush` sub-document containing:
    * `dashavidha_pariksha`: All 10 parameters.
    * `ahara`: Diet type, regularity, appetite, water intake, food discomforts.
    * `vihara`: Physical activity, daily routine, rest patterns.
    * `agni`: Digestive power.
    * `koshtha`: Bowel nature and regularity.
    * `sleep`: Duration, quality, daytime sleep.
    * `bowel_habits`: Frequency and consistency.
    * `provenance`: Distinction between `patient_reported`, `clinician_assessed`, and `ai_summarized`.
* **Zero Schema Migrations Needed**: Utilizing PostgreSQL `JSONB` guarantees backwards-compatibility without table locks or data loss.

---

## 7. Existing Doctor-Summary System
* **Backend Summary Generation**: `generate_doctor_summary` in `part3/backend/app/services/llm_service.py` formats SBAR/SOAP records.
* **Structured AYUSH Card**: Outputs clear Dashavidha Pariksha, Ahara, and Vihara sections.
* **Clinician Separation**: Explicit provenance tags distinguishing:
  * `[PATIENT REPORTED]`: Directly answered by the patient at the kiosk.
  * `[CLINICIAN ASSESSED]`: Confirmed or examined by the Vaidya/physician.
  * `[AI SUMMARIZED]`: Extracted/formatted by NLP.
  * `[NOT ASSESSED / NOT REPORTED]`: Default for unexamined parameters.

---

## 8. What Can Be Reused
1. **Deterministic Red Flag Engine (`RedFlagRuleEngine`)**: Reused to halt AYUSH intake immediately if life-threatening acute symptoms (chest pain, stroke signs, severe dyspnea) are mentioned.
2. **PostgreSQL JSONB Storage**: Reused to store the complete structured AYUSH intake state inside `clinical_histories.history_json`.
3. **Voice ASR & Edge-TTS Pipeline**: Fully reused for live streaming microphone input and neural spoken question readout.
4. **JWT Security & Patient Isolation**: Reused via `auth.check_patient_ownership` and `auth.check_visit_ownership`.
5. **Pre-Submission Confirmation Flow**: Reused and refined for patient review.

---

## 9. What Must Be Modified
1. **Eliminate All Patient-Facing Sanskrit & Technical Terms**:
   * Replace prompts and option labels in `AyushQuestionEngine` with natural everyday conversational language.
   * Strip terms like `(Sama Agni)`, `(Tikshna Agni)`, `(Krura Koshtha)`, `(Pravara Sattva)`, `(Divasvapna)`, `(Ratri Jagarana)` from the patient view.
2. **Complete 10-Parameter Dashavidha Pariksha Coverage**:
   * Ensure explicit, dedicated patient-friendly questions map cleanly to:
     1. `prakriti`: Natural physical tendencies / temperature & skin feel.
     2. `vikriti`: Current changes from usual normal health.
     3. `sara`: General physical stamina, muscle energy, tissue strength.
     4. `samhanana`: Body build `[ Thin / light ] [ Medium ] [ Broad / heavy ] [ Not sure ]`.
     5. `pramana`: Basic body measurements (Height/weight/BMI auto-populated from patient record or asked if missing).
     6. `satmya`: Foods, weather, and routines comfortably tolerated.
     7. `sattva`: Emotional wellbeing, coping with stress, mental resilience.
     8. `ahara_shakti`: Appetite and meal capacity.
     9. `vyayama_shakti`: Physical activity capacity `[ Very little ] [ Light activity ] [ Moderate activity ] [ High activity ] [ Not sure ]`.
     10. `vaya`: Age (auto-populated from patient profile; never fabricated).
3. **Dedicated Patient-Friendly Entry Screen**:
   * Add welcoming introductory screen in `PatientPortal.tsx`:
     *"🌿 Ayurvedic Health History — Let's understand your health, food habits, and daily routine. You can Speak 🎤 or Tap 👆 your answer. You don't need to know any medical terms. [ Start ]"*
4. **Touch & Skip Fallbacks**:
   * Ensure every question provides a `[ Not sure ]` option chip alongside voice recording.
5. **Provenance Tagging in Doctor Summary**:
   * Update formatting in `llm_service.py` and `DoctorPortal.tsx` to strictly label sections as `PATIENT REPORTED`, `CLINICIAN ASSESSED`, `AI SUMMARIZED`, and `Not reported / Not assessed`.

---

## 10. What Is Genuinely Missing
1. Dedicated introductory patient card before starting AYUSH questionnaire.
2. Direct auto-population of `vaya` (age) and `pramana` (height/weight/BMI) from existing patient demographics to avoid redundant questioning.
3. Explicit question for `sara` (physical tissue stamina/vitality) in simple words.
4. Clear categorization of provenance headers (`PATIENT REPORTED`, `CLINICIAN ASSESSED`, `AI SUMMARIZED`) in the doctor summary card.

---

## 11. Risks & Conflicts
* **Risk: Clinical Hallucination**: AI assigning Prakriti or Dosha diagnoses autonomously.
  * **Mitigation**: Deterministic mapping only. The AI is strictly prohibited from asserting diagnostic Dosha states. Prakriti is stored as `"Patient-reported tendencies; definitive Prakriti requires Vaidya Nadi Pariksha"`.
* **Risk: Delayed Emergency Care**: A patient presenting with myocardial infarction or stroke entering Ayurvedic OPD.
  * **Mitigation**: Every patient answer (voice or touch) passes through `AyushQuestionEngine.check_emergency()`. If acute red flags occur, the intake instantly halts, triggers `RED_FLAGGED` state, and displays an emergency alert to seek immediate emergency triage.
* **Risk: Cross-Patient Data Leak**: Patient A accessing Patient B's AYUSH history.
  * **Mitigation**: Existing JWT authentication and patient ownership verification (`check_patient_ownership`) guard all AYUSH endpoints.

---

## 12. Exact Implementation Plan
1. **Backend Engine Refinement (`engine.py`)**:
   * Rewrite `AyushQuestionEngine.QUESTIONS` with 100% everyday, patient-friendly phrasing in English, Telugu, Hindi, and Odia.
   * Add `[ Not sure ]` choices to all questions.
   * Auto-populate `vaya` and `pramana` from patient profile if available.
   * Internally map answers to `prakriti`, `vikriti`, `sara`, `samhanana`, `pramana`, `satmya`, `sattva`, `ahara_shakti`, `vyayama_shakti`, `vaya`, `ahara`, `vihara`, `agni`, `koshtha`, `sleep`, `bowel_habits`.
2. **Backend Doctor Summary Refinement (`llm_service.py` & `history.py`)**:
   * Ensure practitioner summary cleanly separates `PATIENT REPORTED`, `CLINICIAN ASSESSED`, `AI SUMMARIZED`, and `Not reported / Not assessed`.
3. **Frontend Patient Portal Enhancement (`PatientPortal.tsx`)**:
   * Add the welcoming entry screen: *"🌿 Ayurvedic Health History — Let's understand your health, food habits, and daily routine. You can Speak or Tap your answer. You don't need to know any medical terms."*
   * Refine question presentation: one question at a time with large touch buttons, voice button, audio playback, progress indicator, and back button.
   * Update review modal with clear categorized sections.
4. **Frontend Doctor Portal Enhancement (`DoctorPortal.tsx`)**:
   * Render structured AYUSH card with provenance headers.
5. **Testing & Verification**:
   * Run unit and integration tests (`pytest tests/test_ayush_engine.py -v`).
   * Test emergency interruption with red-flag input.
   * Verify frontend build (`npm run build`).
6. **Documentation**:
   * Create `AYUSH_IMPLEMENTATION_STATUS.md` with complete evidence.
