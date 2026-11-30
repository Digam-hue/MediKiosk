# MEDIKIOSK — REGRESSION AUDIT REPORT

**Date:** 2026-09-15  
**Auditor:** Senior Recovery + Regression Engineer  
**Status:** COMPLETED & VERIFIED  

---

## 1. Executive Summary

During the recent performance optimization cycle, a functional regression occurred in the frontend intake module where the **Modern Medical / Modern OPD** case-taking option was hidden and locked out whenever a patient had an Ayurvedic OPD visit. 

This audit documents:
1. Exactly what was removed/changed
2. The root cause and files responsible
3. All features restored
4. Valid performance optimizations preserved
5. Regression test suite outcomes

---

## 2. Regression Root Cause Analysis

### What Disappeared
* The **Modern Medical History** option button disappeared from the Patient Portal intake view for patients registered with Ayurvedic OPD departments (e.g. `PAT-000001`).
* Patients were locked into Ayurvedic OPD intake mode without the ability to toggle or select standard Modern Clinical History intake.
* Modern Medical review popup auto-trigger on completion was suppressed (`consultationMode === 'AYUSH'` guard).

### Why It Disappeared
1. **Conditional Mode Banner:** `frontend/src/pages/patient/PatientPortal.tsx` contained `{isAyurvedicOpdVisit ? <Static Ayurvedic Banner> : <Consultation Switcher>}`. Whenever `visits[0].department` was `'Ayurvedic OPD'`, the consultation mode switcher was completely omitted from the DOM, removing the `[ 🩺 Modern Clinical History ]` button.
2. **Aggressive `useEffect` Reset:** An un-guarded `useEffect` continuously reset `consultationMode = 'AYUSH'` whenever `isAyurvedicOpdVisit` evaluated to true on state changes.
3. **Doctor View Branching:** `frontend/src/pages/doctor/DoctorPortal.tsx` hardcoded rendering of the Ayurvedic assessment based solely on `isAyurvedicOpdVisit`, preventing doctors from toggling to the Modern Clinical overview.

### Files Responsible
* `frontend/src/pages/patient/PatientPortal.tsx` (Lines 189-198, 723-798)
* `frontend/src/pages/doctor/DoctorPortal.tsx` (Lines 206-214, 1120-1150)

---

## 3. Features Restored

1. **Dual Consultation Mode Switcher:**
   - Always rendered in `PatientPortal.tsx` with explicit `[ 🩺 Modern Clinical History ]` and `[ 🌿 Ayurvedic Health History ]` buttons.
   - Shows active OPD department badge (`OPD: Ayurvedic OPD` or `OPD: General Medicine`) while preserving user autonomy to select either clinical intake track.
2. **First-Load Initialization:**
   - Replaced continuous reset effect with `hasInitializedModeRef` to initialize default mode from OPD department without overriding patient selection.
3. **Unified Review Modal Trigger:**
   - Removed mode discrimination in `submitAnswerMutation.onSuccess` so that `is_review_ready` seamlessly opens the review & confirmation dialog for both Modern and AYUSH workflows.
4. **Doctor Portal Mode View Selector:**
   - Added interactive `[ Auto | 🩺 Modern | 🌿 Ayurveda ]` view switcher to the doctor's Clinical Overview tab, allowing clinicians to review both Modern and AYUSH summaries for any patient.
5. **Multilingual UI Support:**
   - Verified 100% translation completeness across English, Telugu, Hindi, and Odia for both Modern and AYUSH strings.

---

## 4. Performance Optimizations Preserved

All non-regressive performance improvements were retained:
* **High-Speed Model Endpoints:** Live Groq endpoints (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`) with sub-500ms TTFT.
* **Resilient JSON OCR Extraction:** In-memory bracket-regex + key-value heuristic recovery in `pipeline.py` without expensive retry storms.
* **SQLAlchemy Connection Pooling:** `pool_size=20, max_overflow=10, pool_pre_ping=True, pool_recycle=1800`.
* **Sub-Millisecond Patient/Visit ID Lookups:** Atomic `SELECT nextval(...)` generating `PAT-000001` and `VIS-000001`.
* **Clinical Summary Stale Caching:** 60-second caching for synthesized summaries with instant manual refresh.
* **Doctor Queue Intelligent Polling:** 15-second background polling avoiding API thrashing.

---

## 5. Verification & Test Summary

| Test Suite | Tests Run | Tests Passed | Status |
| :--- | :---: | :---: | :---: |
| **Person 1 Core Tests** (`test_person1_core.py`) | 8 | 8 | **PASS** |
| **AYUSH Engine Tests** (`test_ayush_engine.py`) | 27 | 27 | **PASS** |
| **Doctor AYUSH Tests** (`test_doctor_ayush_workflow.py`) | 12 | 12 | **PASS** |
| **Controlled Flow Tests** (`test_controlled_clinical_flow.py`) | 9 | 9 | **PASS** |
| **Session Lifecycle Tests** (`test_end_interview.py`) | 16 | 16 | **PASS** |
| **RBAC & Patient Isolation** (`test_rbac_authorization.py`, `test_rag_isolation.py`) | 13 | 13 | **PASS** |
| **Prescriptions & Voice** (`test_prescriptions.py`) | 1 | 1 | **PASS** |
| **Other Backend Tests** (`test_patients_visits.py`, `test_main.py`, etc.) | 28 | 28 | **PASS** |
| **Total Backend Tests** | **114** | **114** | **100% PASS** |
| **Frontend TypeScript Build** (`npm run build`) | - | - | **PASS (0 errors)** |

---

## 6. Features Still Missing
* **None.** All previously working Person 1 and AYUSH features are restored and operational.
