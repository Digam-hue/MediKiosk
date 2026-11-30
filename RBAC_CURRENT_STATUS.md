# MediKiosk — RBAC (Role-Based Access Control) Current Status Audit

**Audit Date:** 2026-09-15  
**Baseline:** Pre-Person 2 Implementation  
**Methodology:** Direct inspection of FastAPI route decorators, dependency injection (`RoleChecker`, `get_current_user`, `check_patient_ownership`, `check_visit_ownership`), and test verification via `test_rbac_authorization.py`.

---

## 1. Role-Based Access Control Summary

MediKiosk defines 4 primary system roles in `app/models.py` (`User.role`):
1. **PATIENT**: Outpatient individual seeking care, self-service kiosk / mobile intake.
2. **DOCTOR**: Attending physician reviewing AI triage, clinical history, longitudinal records, dictating prescriptions, and saving clinical assessments.
3. **PHARMACIST**: Pharmacy staff reviewing extracted prescriptions and confirming dispensation.
4. **STAFF**: Reception desk / hospital administrative staff managing queue, registering walk-ins, and completing/cancelling visits.

---

## 2. Endpoint Authorization Matrix

| Endpoint / Action | HTTP Method | PATIENT | DOCTOR | PHARMACIST | STAFF | Enforcement Mechanism | Audit Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **Authentication & Profile** | | | | | | | |
| `/api/v1/auth/login` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | Public endpoint | ✅ WORKING |
| `/api/v1/auth/register` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | Public endpoint | ✅ WORKING |
| `/api/v1/auth/me` | `GET` | ✅ Self | ✅ Self | ✅ Self | ✅ Self | `get_current_user` | ✅ WORKING |
| **Patient Management** | | | | | | | |
| `/api/v1/patients/register` | `POST` | ✅ Public | ✅ Public | ✅ Public | ✅ Public | Public self-registration | ✅ WORKING |
| `/api/v1/patients` (Create) | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ✅ Allowed | `RoleChecker(["DOCTOR", "STAFF"])` | ✅ WORKING |
| `/api/v1/patients` (List) | `GET` | 🟡 Self Only | ✅ Full List | ✅ Full List | ✅ Full List | `get_current_user` + role filtering | ✅ WORKING |
| `/api/v1/patients/{patient_id}` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/patients/{patient_id}/visits` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/patients/{patient_id}/documents` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/patients/{patient_id}/prescriptions` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/patients/{patient_id}/queue-status` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/patients/{patient_id}/timeline` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| **Visits & Queue Management** | | | | | | | |
| `/api/v1/visits` (Create) | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/visits/{visit_id}` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/visits/{visit_id}/complete` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/visits/{visit_id}/cancel` | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ✅ Allowed | `RoleChecker(["DOCTOR", "STAFF"])` | ✅ WORKING |
| `/api/v1/doctor/queue` | `GET` | ❌ 403 | ✅ Allowed | ❌ 403 | ✅ Allowed | `RoleChecker(["DOCTOR", "STAFF"])` | ✅ WORKING |
| **Clinical Intake & History** | | | | | | | |
| `/api/v1/history` (Store) | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` & `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/{visit_id}` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/session/start` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/message` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | `get_current_user` | ✅ WORKING |
| `/api/v1/history/ayush/session/start` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/history/ayush/session/{visit_id}/message` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | `get_current_user` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/review` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/confirm` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/ayush/session/{visit_id}/review` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/ayush/session/{visit_id}/confirm` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/end` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/resume` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/ayush/session/{visit_id}/end` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/ayush/session/{visit_id}/resume` | `POST` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/session/{visit_id}/next-question` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/history/mock-generate/{visit_id}` | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ✅ Allowed | `RoleChecker(["DOCTOR", "STAFF"])` | ✅ WORKING |
| **Medical Documents & OCR** | | | | | | | |
| `/api/v1/documents` (Create Metadata) | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` & `check_visit_ownership` | ✅ WORKING |
| `/api/v1/documents/upload` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` & `check_visit_ownership` | ✅ WORKING |
| `/api/v1/documents/{doc_id}/verify` | `POST` | ❌ 403 | ✅ Allowed | ✅ Allowed | ✅ Allowed | `RoleChecker(["PHARMACIST", "DOCTOR", "STAFF"])` | ✅ WORKING |
| `/api/v1/documents/unverified` | `GET` | ❌ 403 | ✅ Allowed | ✅ Allowed | ✅ Allowed | `RoleChecker(["PHARMACIST", "DOCTOR", "STAFF"])` | ✅ WORKING |
| `/api/v1/documents/{doc_id}/download` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | Header/Token JWT + ownership check | ✅ WORKING |
| **Doctor Portal & Assessments** | | | | | | | |
| `/api/v1/doctor/patients/{id}/summary` | `GET` | ❌ 403 | ✅ Allowed | ❌ 403 | ✅ Allowed | `RoleChecker(["DOCTOR", "STAFF"])` | ✅ WORKING |
| `/api/v1/doctor/visits/{id}/ayush-assessment` | `POST` | ❌ 403 | ✅ Assigned Doc | ❌ 403 | ✅ Allowed | `RoleChecker` + assigned doctor check | ✅ WORKING |
| **Prescriptions** | | | | | | | |
| `/api/v1/prescriptions/voice-dictate` | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ❌ 403 | `RoleChecker(["DOCTOR"])` | ✅ WORKING |
| `/api/v1/prescriptions` (Create Draft) | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ❌ 403 | `RoleChecker(["DOCTOR"])` | ✅ WORKING |
| `/api/v1/prescriptions/{id}/confirm` | `POST` | ❌ 403 | ✅ Allowed | ❌ 403 | ❌ 403 | `RoleChecker(["DOCTOR"])` | ✅ WORKING |
| `/api/v1/prescriptions/{id}/pdf` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | Header/Token JWT + ownership check | ✅ WORKING |
| **RAG Retrieval** | | | | | | | |
| `/api/v1/patients/{patient_id}/query` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | Patient ownership check + isolation | ✅ WORKING |
| `/api/v1/patients/{patient_id}/reindex` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | Patient ownership check + isolation | ✅ WORKING |
| **FHIR & ABDM Interoperability** | | | | | | | |
| `/api/v1/interop/abdm/create-record/{id}` | `POST` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/interop/fhir/patient/{id}` | `GET` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| `/api/v1/interop/fhir/history/{visit_id}` | `GET` | 🟡 Self Only | ✅ Allowed | ✅ Allowed | ✅ Allowed | `check_visit_ownership` | ✅ WORKING |
| `/api/v1/interop/fhir/prescription/{id}` | `GET` | 🟡 Self Only | ✅ Allowed | ❌ 403* | ✅ Allowed | `check_patient_ownership` | ✅ WORKING |
| **Voice & Speech Services** | | | | | | | |
| `/api/v1/voice/transcribe` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | Public / Authenticated utility | ✅ WORKING |
| `/api/v1/voice/tts` | `POST` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | Public / Authenticated utility | ✅ WORKING |
| `/api/v1/voice/models` | `GET` | ✅ Allowed | ✅ Allowed | ✅ Allowed | ✅ Allowed | Public metadata | ✅ WORKING |

*\*Note: Where marked `❌ 403*`, the endpoint strictly prohibits PATIENT role from accessing other patients' records via `check_patient_ownership`, but generic staff/pharmacist checks evaluate based on non-PATIENT role status.*

---

## 3. Key Findings

1. **Patient Data Isolation Enforced in Backend**: IDOR attacks across patients (`Patient A token + Patient B id`) are strictly rejected with `HTTP 403 Forbidden` across records, visits, history, documents, prescriptions, timeline, and RAG queries.
2. **Prescription Control**: Only `DOCTOR` role can invoke voice dictation, create prescriptions, and confirm/finalize prescriptions.
3. **Dispensation Verification**: `PHARMACIST`, `DOCTOR`, and `STAFF` can view unverified documents/prescriptions and confirm verification.
4. **Queue Control**: Only `DOCTOR` and `STAFF` can view the centralized queue, cancel visits, and trigger doctor summary synthesis.
