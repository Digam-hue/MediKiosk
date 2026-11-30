# PROJECT STATUS REPORT: MEDIKIOSK (SIH26047)
**Integrated Clinical Intake, Medical Document Intelligence & Hospital EMR System**

*Audit Timestamp: September 2026*  
*Workspace Root: `c:\Users\saian\Desktop\Gen\hospital`*  
*Audit Target: MediKiosk Outpatient Clinical Intake System (SIH26047)*  

---

## 1. Project Overview

### Project Name
**MediKiosk: Smart Multilingual Outpatient Intake & Clinical Decision Support System (SIH26047)**

### Project Purpose
MediKiosk is an intelligent, multi-role clinical intake kiosk and outpatient hospital workflow platform. It replaces manual paperwork and chaotic outpatient department (OPD) queues with:
1. Multilingual conversational AI triage and symptom case-taking (English, Telugu, Hindi, Odia).
2. Computer vision / OCR document intelligence for digitizing physical lab reports, handwritten prescriptions, and radiology records.
3. Doctor clinical copiloting with automated non-diagnostic SBAR/SOAP briefings, longitudinal biomarker trends, and voice AI prescription dictation.
4. Pharmacist digital verification desks and front-desk staff triage queue management.
5. ABDM (Ayushman Bharat Digital Mission) and HL7/FHIR R4 health record interoperability.

### Problem Being Solved
1. **Severe OPD Wait Times & Doctor Burnout**: In busy public and private hospitals, doctors spend over 70% of consultation time asking repetitive intake questions and transcribing physical notes rather than examining patients.
2. **Language Barriers**: Millions of rural and non-English-speaking patients struggle to communicate acute symptoms effectively.
3. **Lost or Crumpled Physical Records**: Patients frequently arrive with loose plastic bags containing physical lab reports and old handwritten prescriptions that physicians lack the time to analyze systematically.
4. **Missed Clinical Emergencies in Waiting Queues**: Patients with acute coronary syndromes, strokes, or severe sepsis sit in ordinary waiting queues without timely triage.
5. **Medication Transcription Errors**: Illegible physician handwriting leads to dispensing errors at the hospital pharmacy.

### Current Overall Implementation Status
- **Overall Status**: **FUNCTIONAL PROTOTYPE / ADVANCED INTEGRATED SYSTEM**
- **Core Architecture**: The application consists of a unified FastAPI backend (`server.py`), a production-grade PostgreSQL 16 database with `pgvector` vector search extension running via Docker Compose (`docker-compose.yml`), a modern React 18 + TypeScript + Vite + Tailwind CSS frontend (`frontend/`), and an alternative unified Python Streamlit kiosk interface (`app.py`).
- **Clinical Capabilities**: Working end-to-end multilingual symptom interview engine, deterministic rule-based emergency triage, EasyOCR/Tesseract/PyMuPDF lab test parsing, Groq LLM (Llama-3.3-70b/GPT-OSS) briefing generator, patient-isolated RAG vector search, Edge-TTS regional voice synthesis, Groq Whisper ASR audio transcription, and ReportLab digital prescription PDF generation.

---

## 2. Technology Stack

The following technologies are verified as present and active in the codebase:

| Technology | Layer | Implemented Where | How & Why It Is Used |
|---|---|---|---|
| **Python 3.10+ / 3.11** | Backend Core | Entire Backend | Primary programming runtime for API, OCR, clinical engines, and scripts. |
| **FastAPI** | Backend Web Framework | `part3/backend/app/main.py`, `server.py` | Asynchronous REST API routing, Pydantic validation, CORS, and GZip middleware. |
| **Uvicorn** | ASGI Web Server | `server.py`, `part3/backend/app/main.py` | Production ASGI web server running on port 8000 with keep-alive timeouts. |
| **React 18** | Frontend Framework | `frontend/src/` | Component-based reactive user interface for web portals. |
| **TypeScript (v5.4+)** | Frontend Type Safety | `frontend/src/**/*.ts`, `*.tsx` | Strict compile-time typing for state, API responses, and DOM elements. |
| **Vite (v5.1+)** | Frontend Build Tool | `frontend/vite.config.ts` | Ultra-fast HMR dev server and production asset bundler. |
| **Tailwind CSS (v3.4+)** | UI Styling | `frontend/tailwind.config.js`, `index.css` | Utility-first responsive CSS styling with custom dark-mode glassmorphic theme. |
| **TanStack React Query (v5)** | Client State & Caching | `frontend/src/App.tsx`, portals | Asynchronous server-state synchronization, query caching (5m stale, 30m gc), and polling. |
| **Streamlit (v1.32+)** | Alternative Kiosk UI | `app.py` (2,049 lines) | Python-native standalone touch/voice kiosk interface with session-state caching. |
| **PostgreSQL 16** | Relational Database | `docker-compose.yml`, `database/init.sql` | ACID relational persistence for patients, doctors, visits, documents, and prescriptions. |
| **pgvector** | Vector Database Extension | `docker-compose.yml`, `database/init.sql` | Native vector data type `vector(384)` storing document embeddings for semantic search. |
| **SQLAlchemy (v2.0+)** | Python ORM | `part3/backend/app/database.py`, `models.py` | Object-Relational Mapping, connection pooling, and transactional database queries. |
| **Groq Cloud API** | AI / LLM Inference | `part3/backend/app/services/llm_service.py` | Ultra-fast LLM inference using `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `gpt-oss-20b`. |
| **Groq Whisper Large V3** | Speech-to-Text (ASR) | `part3/backend/app/routers/voice.py` | Voice transcription of patient audio and physician prescription dictation. |
| **Web Speech API** | Browser Speech | `frontend/src/pages/patient/PatientPortal.tsx` | Continuous client-side speech recognition with auto-restart loop and buffer accumulator. |
| **Microsoft Edge TTS** | Text-to-Speech (TTS) | `part3/backend/app/routers/voice.py`, `app.py` | Neural regional Indian voice synthesis (`te-IN-ShrutiNeural`, `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`). |
| **EasyOCR** | Vision / OCR | `part3/backend/app/services/document_processing/` | Deep learning OCR engine for images with background model pre-warming. |
| **Tesseract OCR (pytesseract)** | Vision / OCR | `pipeline.py`, `part3/backend/app/config.py` | High-speed local OCR engine for scanned medical receipts and reports. |
| **PyMuPDF (fitz)** | PDF Extraction & Rendering | `part3/backend/app/services/document_processing/` | Extracts selectable digital text or renders PDF pages to 150 DPI images for OCR. |
| **pypdf** | Fallback PDF Engine | `pipeline.py` | Lightweight pure-Python PDF reader fallback when PyMuPDF is not installed. |
| **Pillow (PIL)** | Image Preprocessing | `pipeline.py` | Grayscale conversion, bilinear upscaling to 1200px width, contrast enhancement (1.4x). |
| **Sentence-Transformers** | Local Vector Embeddings | `part3/backend/app/services/embedding_service.py` | Generates 384-dimensional dense vectors using `BAAI/bge-small-en-v1.5`. |
| **Hugging Face Inference API** | Cloud Vector Embeddings | `embedding_service.py` | Serverless cloud fallback provider for generating BGE embeddings. |
| **ReportLab** | PDF Generation | `part3/backend/app/services/prescription_service.py` | Programmatically generates printable digital medical prescription PDFs. |
| **Passlib & Bcrypt** | Security / Password Hashing | `part3/backend/app/auth.py` | Secure one-way hashing with salt for credentials. |
| **Python-Jose** | Authentication / JWT | `part3/backend/app/auth.py` | Encodes and verifies HMAC-SHA256 (HS256) JWT bearer access tokens. |
| **Pydantic (v2.6+)** | Schema Validation | `part3/backend/app/schemas.py` | Request/response data contract enforcement and JSON parsing. |
| **PyYAML (v6.0+)** | Configuration Parsing | `part3/backend/app/services/clinical_history/engine.py` | Parses clinical symptom questionnaires (`abdominal_pain.yaml`, `chest_pain.yaml`, etc.). |
| **Docker & Docker Compose** | Containerization | `docker-compose.yml` | Containerized PostgreSQL 16 instance with pgvector extension exposed on port 5433. |
| **pytest & pytest-asyncio** | Test Framework | `part1/tests/`, `part2/backend/tests/` | Automated unit and integration test suites. |

---

## 3. Complete Feature Inventory

| # | Feature | Status | Implemented Where | What It Does |
|---|---|---|---|---|
| 1 | JWT Authentication & Multi-Role Login | **IMPLEMENTED** | `part3/backend/app/routers/auth.py`, `AuthContext.tsx` | Issues HS256 JWT tokens for PATIENT, DOCTOR, PHARMACIST, STAFF roles. |
| 2 | Self-Registration for Patients | **IMPLEMENTED** | `part3/backend/app/routers/patients.py:register_patient` | Allows walk-in patients to create accounts; auto-generates sequential `PAT-XXXXXX` IDs. |
| 3 | Role-Based Access Control Guard | **IMPLEMENTED** | `frontend/src/components/common/RoleGuard.tsx`, `auth.py` | Protects routes and endpoints using `RoleChecker` and client-side route redirects. |
| 4 | Patient Data Isolation Enforcement | **IMPLEMENTED** | `part3/backend/app/auth.py:check_patient_ownership` | Prevents patients from querying, downloading, or viewing other patients' medical records. |
| 5 | Multilingual Symptom Questionnaire Engine | **IMPLEMENTED** | `part3/.../clinical_history/engine.py`, YAML files | Asks adaptive questions loaded from YAML decision trees based on chief complaints. |
| 6 | Deterministic Red-Flag Triage Rule Engine | **IMPLEMENTED** | `engine.py:RedFlagRuleEngine` | Evaluates symptom combinations to trigger `GREEN`, `YELLOW`, or `RED` emergency triage flags. |
| 7 | Continuous Web Speech Recognition | **IMPLEMENTED** | `frontend/src/pages/patient/PatientPortal.tsx` | Continuous speech recognition loop with interim text rendering and auto-restart. |
| 8 | Groq Whisper Audio Transcription (ASR) | **IMPLEMENTED** | `part3/backend/app/routers/voice.py:transcribe_audio` | Server-side audio transcription using `whisper-large-v3` and `whisper-large-v3-turbo`. |
| 9 | Neural Regional Text-to-Speech (TTS) | **IMPLEMENTED** | `part3/backend/app/routers/voice.py:generate_neural_tts` | Synthesizes Indian regional neural speech (Telugu, Hindi, Odia, English) with SHA-256 caching. |
| 10 | Interactive Touch Chips & Pain Scale | **IMPLEMENTED** | `PatientPortal.tsx`, `app.py` | UI input components (0-10 numeric scale slider, duration chips, yes/no buttons). |
| 11 | Real-Time Doctor Queue Position Tracker | **IMPLEMENTED** | `patients.py:get_patient_queue_status`, `PatientPortal.tsx` | Calculates patient's live numerical position, patients ahead, and estimated wait time. |
| 12 | Document Upload & Multi-Format Ingestion | **IMPLEMENTED** | `part3/backend/app/routers/documents.py:upload_document_file` | Ingests PDF, PNG, JPG, and WebM medical documents up to 50MB. |
| 13 | Multi-Engine OCR Pipeline | **IMPLEMENTED** | `pipeline.py:DocumentOCRProvider` | Multi-engine extraction using PyMuPDF, Tesseract OCR, EasyOCR, and Groq Vision fallback. |
| 14 | Key-Value Lab Biomarker Extraction | **IMPLEMENTED** | `pipeline.py:StructuredExtractor` | Extracts test names, observed values, measurement units, and reference ranges into structured JSON. |
| 15 | Out-of-Range Clinical Abnormal Value Flagging | **IMPLEMENTED** | `pipeline.py:AbnormalRangeEvaluator` | Compares numeric test results against reference bounds; assigns `HIGH`, `LOW`, `CRITICAL` flags. |
| 16 | Non-Test Reference / Citation Filter | **IMPLEMENTED** | `pipeline.py:DeterministicMedicalValidator` | Strips out DOIs, PMIDs, assay disclaimers, and laboratory legal notices from extracted tests. |
| 17 | Outpatient Doctor Queue Display | **IMPLEMENTED** | `part3/backend/app/routers/doctor.py:get_doctor_queue` | Displays waiting patients sorted by triage priority (`EMERGENCY`/`RED` at top). |
| 18 | 10-Second Groq AI Doctor Clinical Summary | **IMPLEMENTED** | `doctor.py:get_patient_summary`, `llm_service.py` | Formats SBAR/SOAP briefing (Chief Complaint, HPI, Past History, Meds, Allergies, Lab Findings). |
| 19 | Patient-Isolated RAG Vector Search | **IMPLEMENTED** | `part3/backend/app/services/rag_service.py` | Performs `patient_id`-isolated cosine similarity search over pgvector embeddings with Groq synthesis. |
| 20 | Longitudinal Biomarker Trend Charts | **IMPLEMENTED** | `frontend/src/pages/doctor/DoctorPortal.tsx` | Computes baseline vs. latest values, delta percentage change, and normal range bounds. |
| 21 | Voice AI Prescription Dictation | **IMPLEMENTED** | `part3/backend/app/routers/prescriptions.py:process_voice_dictation` | Transcribes spoken doctor prescription into structured items (Drug, Dose, Route, Frequency, Duration). |
| 22 | Interactive Prescription Item Editor | **IMPLEMENTED** | `DoctorPortal.tsx`, `app.py` | Allows doctor to add, remove, and modify medication rows before finalizing. |
| 23 | Digital PDF Prescription Generation | **IMPLEMENTED** | `part3/.../prescription_service.py:generate_prescription_pdf` | Generates official PDF prescriptions with clinic header, Rx table, and digital verification block. |
| 24 | Secure Document & PDF Download Streaming | **IMPLEMENTED** | `documents.py:download_document_file`, `prescriptions.py` | Streams files via FastAPI `FileResponse` with token authentication and ownership checks. |
| 25 | Pharmacist Verification Queue | **IMPLEMENTED** | `frontend/src/pages/pharmacist/PharmacistPortal.tsx` | Interface for verifying OCR-extracted prescription medications prior to dispensation. |
| 26 | Walk-in Patient Registration Desk | **IMPLEMENTED** | `frontend/src/pages/staff/StaffPortal.tsx` | Front-desk staff tool for registering walk-in patients and assigning initial triage priority. |
| 27 | Consultation Completion & Queue Discharge | **IMPLEMENTED** | `part3/backend/app/routers/visits.py:complete_visit` | Marks visit status as `COMPLETED` and removes patient from active outpatient queue. |
| 28 | Audit Logging Subsystem | **IMPLEMENTED** | `part3/backend/app/services/audit_service.py` | Records user actions, timestamps, and target resource IDs into the `audit_logs` table. |
| 29 | ABDM Health Record Linking Adapter | **PARTIAL** | `part3/backend/app/services/abdm_fhir.py:MockABDMService` | Mock simulation of Ayushman Bharat Digital Mission ABHA record generation and consent. |
| 30 | HL7/FHIR R4 JSON Exporters | **IMPLEMENTED** | `abdm_fhir.py`, `abdm_fhir_router.py` | Converts patient, encounter, and prescription records into valid FHIR R4 JSON schemas. |
| 31 | SQLite-to-PostgreSQL Migration Script | **IMPLEMENTED** | `scripts/migrate_sqlite_to_postgres.py` | Migrates legacy Part 1 SQLite records and users into unified PostgreSQL. |
| 32 | Marine / Oceanographic / PFZ Tracking | **NOT APPLICABLE** | None | Not part of this clinical hospital kiosk codebase. |
| 33 | GPS Off-shore Tracking / Marine Safety | **NOT APPLICABLE** | None | Not part of this clinical hospital kiosk codebase. |

---

## 4. Frontend Features

The project includes two complete frontend implementations:
1. **React 18 + TypeScript + Tailwind CSS Web Application** (`frontend/`)
2. **Streamlit Unified Kiosk & EMR Dashboard** (`app.py`)

### 1. Patient Portal (`frontend/src/pages/patient/PatientPortal.tsx`)
- **Status**: **IMPLEMENTED**
- **File**: [PatientPortal.tsx](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/patient/PatientPortal.tsx)
- **Features & Interactions**:
  - **Language Selector**: One-click switching between English (`en`), Telugu (`te`), Hindi (`hi`), and Odia (`or`). Dynamically re-renders question prompts and UI strings.
  - **Mode Toggle**: Seamless switching between Voice AI mode and Touch/Text mode.
  - **Real-Time Doctor Queue Position Card**: Polls `/patients/{id}/queue-status` every 5 seconds. Displays exact queue rank, number of patients ahead, estimated wait time in minutes, and localized advice.
  - **Interactive Intake Session**: Displays current clinical question, progress bar (`progress_current` / `progress_total`), quick duration chips (`1-2 days`, `3-5 days`, `1 week`), interactive 0-10 pain severity scale, and single/multiple-choice options.
  - **Voice AI Speech Recognition**: Continuous Web Speech API recognition loop with interim text rendering and microphone status indicator.
  - **Neural Audio Auto-Play**: Calls `/voice/tts` to play high-fidelity regional audio with mute/unmute and replay controls.
  - **Red-Flag Emergency Alert Banner**: When triage evaluates to `RED`, displays an animated pulsing alert directing the patient to proceed immediately to Emergency Triage.
  - **AI Health Record Chat (RAG)**: Dedicated tab where patients can ask questions about past visits or lab results. Renders markdown responses with grounded source citations.
  - **Medical Document Uploader**: File drop zone supporting lab reports, prescriptions, and radiology images. Displays upload progress, OCR confidence score, and extracted test values.
  - **Visits Timeline & Prescription Viewer**: Accordion-based history view of past consultations and downloadable signed prescription PDFs.

### 2. Doctor Portal (`frontend/src/pages/doctor/DoctorPortal.tsx`)
- **Status**: **IMPLEMENTED**
- **File**: [DoctorPortal.tsx](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/doctor/DoctorPortal.tsx)
- **Features & Interactions**:
  - **Outpatient Triage Queue**: Sidebar showing waiting patients sorted by triage priority (`EMERGENCY` / `HIGH` at top with pulsing red badge). Includes debounced search by name, ID, or visit number.
  - **All-Patients Directory Toggle**: Switches between active waiting queue and full historical hospital patient registry.
  - **10-Second Groq AI Clinical Briefing**: Structured clinical brief presenting Chief Complaint, HPI with duration and severity, Past Medical/Surgical History, Current Medications, and Highlighted Drug Allergies (`ShieldAlert` card).
  - **RAG Medical Record Search Tab**: Natural language query input with pre-built prompt chips (*"Show abnormal lab values"*, *"Current medications"*, *"Cardiac history"*). Returns grounded synthesis with clickable document citations.
  - **Diagnostic Reports Viewer**: Tabular view of patient's lab tests with automated red highlighting for `HIGH`, `LOW`, or `CRITICAL` results. Includes a button to download the original uploaded document.
  - **Longitudinal Biomarker Trend Charts**: Compares test values across historical visits. Displays baseline value, latest value, numeric delta change, percentage change, and standard reference ranges.
  - **Voice AI Prescription Dictation Studio**: Doctors record spoken prescription instructions. Whisper ASR transcribes the audio, and Groq AI converts speech into an editable medication table (Drug Name, Dosage, Route, Frequency, Duration, Instructions).
  - **Prescription Confirmation & PDF Generation**: Doctors can edit, add, or delete medication rows. Clicking "Finalize & Sign" generates an official ReportLab PDF and dispatches it to the pharmacy.
  - **Consultation Lifecycle Actions**: Buttons to complete consultation, discharge the patient, and auto-advance to the next patient in queue.

### 3. Pharmacist Portal (`frontend/src/pages/pharmacist/PharmacistPortal.tsx`)
- **Status**: **IMPLEMENTED**
- **File**: [PharmacistPortal.tsx](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/pharmacist/PharmacistPortal.tsx)
- **Features & Interactions**:
  - **Verification Queue**: Lists all uploaded prescriptions requiring human verification (`verification_required == True` and `verified == False`).
  - **Dual Inspection View**: Displays raw OCR text side-by-side with structured medication items.
  - **Dispensation Confirmation & Rejection**: Pharmacist clicks "Confirm & Verify Dispensation" to mark the document verified with an audit timestamp, or "Reject" to cancel.

### 4. Staff Portal (`frontend/src/pages/staff/StaffPortal.tsx`)
- **Status**: **IMPLEMENTED**
- **File**: [StaffPortal.tsx](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/staff/StaffPortal.tsx)
- **Features & Interactions**:
  - **Live Outpatient Triage Monitor**: Real-time view of all active consultations with visual indicators for emergency triage cases.
  - **Walk-in Patient Registration Form**: Form fields for Full Name, Username, Temporary Password, Phone, Gender, and Preferred Language. On submit, calls `/patients/register` and auto-generates a sequential `PAT-XXXXXX` ID.
  - **Queue Clearance / Discharge**: Allows reception staff to manually complete or cancel abandoned visits.

### 5. Login & Authentication Screen (`frontend/src/pages/LoginPage.tsx`)
- **Status**: **IMPLEMENTED**
- **File**: [LoginPage.tsx](file:///c:/Users/saian/Desktop/Gen/hospital/frontend/src/pages/LoginPage.tsx)
- **Features & Interactions**:
  - **Dual Tab Interface**: Switch between Account Login and Patient Self-Registration.
  - **One-Click Demo Account Selector**: Pre-fills credentials for Patient (`patient1`), Doctor (`doctor1`), Pharmacist (`pharm1`), and Staff (`staff1`).
  - **Error Toasting**: Captures and displays backend authentication errors.

### 6. Streamlit Unified Kiosk UI (`app.py`)
- **Status**: **IMPLEMENTED**
- **File**: [app.py](file:///c:/Users/saian/Desktop/Gen/hospital/app.py)
- **Features & Interactions**:
  - Complete standalone implementation of all 4 roles in Python Streamlit.
  - Embedded HTML5/JavaScript microphone recording component with live Web Speech transcription preview.
  - In-memory session state caching for synthesized Edge-TTS audio.
  - Interactive Streamlit Data Editor (`st.data_editor`) for modifying prescription rows.
  - Custom dark-mode CSS with glassmorphic cards and high-contrast typography.

---

## 5. Backend Features

### Complete API Endpoint Table

| Method | Endpoint | Purpose | Implemented? | File |
|---|---|---|---|---|
| `GET` | `/` | API root metadata, online status, and version | **YES** | `part3/backend/app/main.py` |
| `GET` | `/health` | Server and database health check | **YES** | `part3/backend/app/routers/health.py` |
| `POST` | `/api/v1/auth/login` | Authenticate user; returns JWT token & role metadata | **YES** | `part3/backend/app/routers/auth.py` |
| `POST` | `/api/v1/patients/register` | Public self-registration for walk-in patients | **YES** | `part3/backend/app/routers/patients.py` |
| `POST` | `/api/v1/patients` | Create patient (Doctor/Staff role restricted) | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients` | List patients (Patient sees self; Staff/Doc sees all) | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients/{patient_id}` | Retrieve patient demographic details | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients/{patient_id}/visits` | Retrieve all historical visits for a patient | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients/{patient_id}/documents` | Retrieve all uploaded medical documents for a patient | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients/{patient_id}/prescriptions` | Retrieve all prescriptions issued to a patient | **YES** | `part3/backend/app/routers/patients.py` |
| `GET` | `/api/v1/patients/{patient_id}/queue-status` | Get real-time queue position, wait time, and localized message | **YES** | `part3/backend/app/routers/patients.py` |
| `POST` | `/api/v1/patients/{patient_id}/query` | Patient-isolated RAG semantic record query | **YES** | `part3/backend/app/routers/rag.py` |
| `POST` | `/api/v1/patients/{patient_id}/reindex` | Force re-indexing of embeddings for a patient | **YES** | `part3/backend/app/routers/rag.py` |
| `POST` | `/api/v1/visits` | Create new outpatient consultation visit | **YES** | `part3/backend/app/routers/visits.py` |
| `GET` | `/api/v1/visits/{visit_id}` | Retrieve detailed visit record with history & prescriptions | **YES** | `part3/backend/app/routers/visits.py` |
| `POST` | `/api/v1/visits/{visit_id}/complete` | Mark consultation complete and discharge patient | **YES** | `part3/backend/app/routers/visits.py` |
| `POST` | `/api/v1/visits/{visit_id}/cancel` | Cancel visit and remove patient from active queue | **YES** | `part3/backend/app/routers/visits.py` |
| `POST` | `/api/v1/history` | Store structured clinical history JSON | **YES** | `part3/backend/app/routers/history.py` |
| `GET` | `/api/v1/history/{visit_id}` | Retrieve clinical intake history for a visit | **YES** | `part3/backend/app/routers/history.py` |
| `POST` | `/api/v1/history/session/start` | Start adaptive clinical intake session | **YES** | `part3/backend/app/routers/history.py` |
| `POST` | `/api/v1/history/session/{visit_id}/message` | Send answer to intake engine; extract facts & evaluate triage | **YES** | `part3/backend/app/routers/history.py` |
| `GET` | `/api/v1/history/session/{visit_id}/next-question` | Retrieve next required clinical intake question | **YES** | `part3/backend/app/routers/history.py` |
| `POST` | `/api/v1/history/mock-generate/{visit_id}` | Generate synthetic clinical history for testing | **YES** | `part3/backend/app/routers/history.py` |
| `POST` | `/api/v1/documents` | Create document record directly | **YES** | `part3/backend/app/routers/documents.py` |
| `POST` | `/api/v1/documents/upload` | Upload file; execute OCR, classification, and extraction | **YES** | `part3/backend/app/routers/documents.py` |
| `POST` | `/api/v1/documents/{document_id}/verify` | Verify or reject OCR document (Pharmacist/Staff) | **YES** | `part3/backend/app/routers/documents.py` |
| `GET` | `/api/v1/documents/unverified` | Get queue of documents requiring manual verification | **YES** | `part3/backend/app/routers/documents.py` |
| `GET` | `/api/v1/documents/{document_id}/download` | Stream original uploaded file (PDF/Image) to client | **YES** | `part3/backend/app/routers/documents.py` |
| `POST` | `/api/v1/prescriptions` | Create draft prescription record | **YES** | `part3/backend/app/routers/prescriptions.py` |
| `POST` | `/api/v1/prescriptions/voice-dictate` | Parse spoken doctor dictation into structured items | **YES** | `part3/backend/app/routers/prescriptions.py` |
| `POST` | `/api/v1/prescriptions/{prescription_id}/confirm` | Confirm prescription, update DB, and generate PDF | **YES** | `part3/backend/app/routers/prescriptions.py` |
| `GET` | `/api/v1/prescriptions/{prescription_id}/pdf` | Stream printable ReportLab prescription PDF | **YES** | `part3/backend/app/routers/prescriptions.py` |
| `GET` | `/api/v1/doctor/queue` | Retrieve live outpatient queue sorted by priority | **YES** | `part3/backend/app/routers/doctor.py` |
| `GET` | `/api/v1/doctor/patients/{patient_id}/summary` | Generate 10-second Groq AI doctor briefing (SBAR) | **YES** | `part3/backend/app/routers/doctor.py` |
| `POST` | `/api/v1/voice/transcribe` | Transcribe uploaded audio using Groq Whisper ASR | **YES** | `part3/backend/app/routers/voice.py` |
| `GET` | `/api/v1/voice/models` | List available ASR and TTS model capabilities | **YES** | `part3/backend/app/routers/voice.py` |
| `POST` | `/api/v1/voice/tts` | Synthesize regional neural speech audio with caching | **YES** | `part3/backend/app/routers/voice.py` |
| `POST` | `/api/v1/interop/abdm/create-record/{patient_id}` | Generate mock ABDM health record bundle | **YES** | `part3/backend/app/routers/abdm_fhir_router.py` |
| `GET` | `/api/v1/interop/fhir/patient/{patient_id}` | Export patient demographic resource as FHIR R4 JSON | **YES** | `part3/backend/app/routers/abdm_fhir_router.py` |
| `GET` | `/api/v1/interop/fhir/history/{visit_id}` | Export clinical intake encounter as FHIR R4 JSON | **YES** | `part3/backend/app/routers/abdm_fhir_router.py` |
| `GET` | `/api/v1/interop/fhir/prescription/{rx_id}` | Export prescription items as FHIR R4 JSON | **YES** | `part3/backend/app/routers/abdm_fhir_router.py` |

### Middleware & Cross-Cutting Concerns
- **CORS Middleware**: Configured with `allow_origins=["*"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.
- **GZip Middleware**: Compresses all responses larger than 1,000 bytes.
- **Global Exception Handler**: Suppresses internal Python tracebacks from leaking to end users, returning standardized `HTTP 500` JSON errors while logging full traces via Python `logging`.
- **Background OCR Warm-Up**: Starts an asynchronous background thread on application startup to load the EasyOCR reader model into memory, eliminating cold-start latency on user uploads.

---

## 6. Database

### Database Architecture
- **DBMS**: PostgreSQL 16
- **Vector Extension**: `pgvector` (stores 384-dimensional dense vectors)
- **Port**: `5433` (Docker container host mapping to avoid conflicting with local Postgres on 5432)
- **Connection URL Format**: `postgresql://medikiosk_user:medikiosk_pass_2026@localhost:5433/medikiosk_db`
- **Schema Initialization**: Automated via `database/init.sql` mounted into Docker `/docker-entrypoint-initdb.d/01_init.sql` on first boot, and backed by SQLAlchemy `Base.metadata.create_all(bind=engine)` on FastAPI startup.

### Relational Schema & Tables

```
                    ┌─────────────────────────┐
                    │         doctors         │
                    ├─────────────────────────┤
                    │ id (PK)                 │
                    │ doctor_id (UQ) ◄────┐   │
                    │ name, department    │   │
                    └────────────┬────────┘   │
                                 │            │
┌─────────────────────────┐      │            │
│       pharmacists       │      │            │
├─────────────────────────┤      │            │
│ id (PK)                 │      │            │
│ pharmacist_id (UQ) ◄─┐  │      │            │
│ name                 │  │      │            │
└────────────┬─────────┘  │      │            │
             │            │      │            │
             │     ┌──────┴──────┴──────┐     │
             │     │       users        │     │
             │     ├────────────────────┤     │
             │     │ id (PK)            │     │
             │     │ username (UQ)      │     │
             │     │ password_hash      │     │
             │     │ role               │     │
             │     │ patient_id (FK) ───┼──┐  │
             └─────┼─pharmacist_id (FK) │  │  │
                   │ doctor_id (FK) ────┼──┼──┘
                   └────────────────────┘  │
                                           │
┌──────────────────────────────────────────┴─────────────────────────┐
│                              patients                              │
├────────────────────────────────────────────────────────────────────┤
│ id (PK), patient_id (UQ) ◄──────────────────────┐                  │
│ name, date_of_birth, gender, phone, email, preferred_language      │
│ created_at, updated_at                                             │
└──────┬──────────────────────┬───────────────────┼──────────────────┘
       │                      │                   │
       ▼                      ▼                   ▼
┌──────────────┐      ┌───────────────┐   ┌────────────────┐
│    visits    │      │   documents   │   │   embeddings   │
├──────────────┤      ├───────────────┤   ├────────────────┤
│ id (PK)      │      │ id (PK)       │   │ id (PK)        │
│ visit_id(UQ) │◄──┐  │ document_id   │   │ patient_id(FK) │
│ patient_id(FK│   │  │ patient_id(FK)│   │ visit_id(FK)   │
│ doctor_id(FK)│   │  │ visit_id(FK)  │   │ document_id(FK)│
│ department   │   │  │ document_type │   │ source_type    │
│ status       │   │  │ raw_text      │   │ content        │
│ priority     │   │  │ structured_data   │ embedding (384)│
└──────┬───────┘   │  │ ocr_confidence│   └────────────────┘
       │           │  │ verified      │
       │           │  │ file_reference│
       │           │  └───────────────┘
       ├───────────┼───────────────────────────┐
       ▼           ▼                           ▼
┌─────────────────────────┐        ┌─────────────────────────┐
│   clinical_histories    │        │      prescriptions      │
├─────────────────────────┤        ├─────────────────────────┤
│ id (PK)                 │        │ id (PK)                 │
│ visit_id (FK, UQ)       │        │ prescription_id (UQ)◄─┐ │
│ patient_id (FK)         │        │ patient_id (FK)       │ │
│ history_json (JSONB)    │        │ visit_id (FK)         │ │
│ source                  │        │ doctor_id (FK)        │ │
│ created_at, updated_at  │        │ status                │ │
└─────────────────────────┘        └───────────┬─────────────┘ │
                                               │               │
                                               ▼               │
                                   ┌────────────────────────┐  │
                                   │   prescription_items   │  │
                                   ├────────────────────────┤  │
                                   │ id (PK)                │  │
                                   │ prescription_id (FK) ──┼──┘
                                   │ medicine_name, dose    │
                                   │ route, frequency       │
                                   │ duration, instructions │
                                   └────────────────────────┘
```

### Table Definitions & Primary/Foreign Keys
1. **`doctors`**: `id` (PK), `doctor_id` (Unique, index), `name`, `department`, `created_at`.
2. **`pharmacists`**: `id` (PK), `pharmacist_id` (Unique, index), `name`, `created_at`.
3. **`patients`**: `id` (PK), `patient_id` (Unique, index, e.g. `PAT-000001`), `name`, `date_of_birth`, `gender`, `phone`, `email`, `preferred_language`, timestamps.
4. **`users`**: `id` (PK), `username` (Unique, index), `password_hash`, `role` (`PATIENT`, `DOCTOR`, `PHARMACIST`, `STAFF`), `patient_id` (FK -> `patients.patient_id`), `doctor_id` (FK -> `doctors.doctor_id`), `pharmacist_id` (FK -> `pharmacists.pharmacist_id`), `created_at`.
5. **`visits`**: `id` (PK), `visit_id` (Unique, index, e.g. `VIS-000001`), `patient_id` (FK -> `patients.patient_id`), `doctor_id` (FK -> `doctors.doctor_id`), `department`, `visit_date`, `status` (`WAITING`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`), `priority` (`NORMAL`, `HIGH`, `EMERGENCY`), `created_at`.
6. **`clinical_histories`**: `id` (PK), `visit_id` (FK -> `visits.visit_id`, Unique, index), `patient_id` (FK -> `patients.patient_id`), `history_json` (`JSONB`), `source`, timestamps.
7. **`documents`**: `id` (PK), `document_id` (Unique, index, e.g. `DOC-000001`), `patient_id` (FK -> `patients.patient_id`), `visit_id` (FK -> `visits.visit_id`), `document_type` (`LAB_REPORT`, `XRAY`, `PRESCRIPTION`, `DISCHARGE_SUMMARY`), `document_date`, `raw_text` (`TEXT`), `structured_data` (`JSONB`), `ocr_confidence` (`FLOAT`), `extraction_confidence` (`FLOAT`), `verification_required` (`BOOLEAN`), `verified` (`BOOLEAN`), `file_reference` (`VARCHAR`), `created_at`.
8. **`prescriptions`**: `id` (PK), `prescription_id` (Unique, index, e.g. `RX-000001`), `patient_id` (FK -> `patients.patient_id`), `visit_id` (FK -> `visits.visit_id`), `doctor_id` (FK -> `doctors.doctor_id`), `status` (`DRAFT`, `FINAL`, `CANCELLED`), `created_at`.
9. **`prescription_items`**: `id` (PK), `prescription_id` (FK -> `prescriptions.prescription_id` with Cascade Delete), `medicine_name`, `dose`, `route`, `frequency`, `duration`, `instructions`.
10. **`audit_logs`**: `id` (PK), `user_id` (`VARCHAR`), `action` (`VARCHAR`, index), `target_id` (`VARCHAR`, index), `details` (`JSONB`), `timestamp`.
11. **`embeddings`**: `id` (PK), `patient_id` (FK -> `patients.patient_id`), `visit_id` (FK -> `visits.visit_id`), `document_id` (FK -> `documents.document_id`), `source_type`, `content` (`TEXT`), `embedding` (`vector(384)`).

### Performance Composite Indices
- `idx_visits_patient_date`: `(patient_id, visit_date DESC)`
- `idx_docs_patient_type`: `(patient_id, document_type)`
- `idx_prescriptions_patient`: `(patient_id, status)`
- `idx_embed_patient`: `(patient_id)`
- `idx_ch_visit`: `(visit_id)`

### Seed / Initial Data
Automated seed logic in `database/init.sql` and `part3/backend/app/crud.py:seed_default_users`:
- Doctor: `DOC-101` / `Dr. A. Sharma` / Cardiology (User: `doctor1` / `doctor123`)
- Pharmacist: `PHARM-101` / `Pharmacy Specialist` (User: `pharm1` / `pharm123`)
- Staff: User `staff1` / `staff123`
- Patient: `PAT-000001` / `Rajesh Kumar` / Telugu & English (User: `patient1` / `patient123`)

---

## 7. AI / Agentic AI Features

### Detailed AI Feature Breakdown

| AI Feature | Model Used | Prompt / Architecture | Input | Processing | Output | Implementation File | Status |
|---|---|---|---|---|---|---|---|
| **Clinical Entity Extraction** | `llama-3.3-70b-versatile` / `llama-3.1-8b` | Constrained JSON extraction prompt with strict grounding mandate | Patient message (English/Telugu/Hindi/Odia) | Extracts chief complaints, anatomical location, duration in days, severity (0-10), radiation, associated symptoms, negations | Structured JSON adhering to Pydantic schema | `part3/.../llm_service.py:extract_clinical_facts` | **IMPLEMENTED** |
| **Multi-Turn Conversational Intake Agent** | Groq Llama-3.3 + Decision Tree | Context-aware dialogue prompt tracking missing required fields | Dialogue history + current HPI state + patient utterance | Answers patient inquiries empathetically, determines next required clinical field | Localized next question prompt + interactive touch options | `llm_service.py:generate_conversational_turn` | **IMPLEMENTED** |
| **Doctor Clinical Copilot Summary** | `llama-3.3-70b-versatile` | Non-diagnostic clinical briefing prompt (SBAR/SOAP format) | Current HPI JSON + last 3 visits + last 5 lab documents + triage priority | Summarizes complaint, HPI, past history, medications, drug allergies, previous investigations | Structured JSON brief for physician dashboard | `llm_service.py:generate_doctor_summary` | **IMPLEMENTED** |
| **Grounded Medical RAG Record Search** | Groq LLM + BGE Small Embeddings | Strict context-grounding mandate ("Use ONLY supplied patient records; do not diagnose") | Physician/patient query + top-5 vector chunks | Cosine similarity ranking over pgvector embeddings; synthesizes citation-backed answer | Grounded answer with source document IDs & timestamps | `part3/.../services/rag_service.py` | **IMPLEMENTED** |
| **Prescription Voice Dictation Parser** | `llama-3.3-70b-versatile` | Medication entity parsing prompt | Spoken doctor dictation transcript | Parses drug name, strength, dosage form, frequency, duration, food relation | JSON array of `PrescriptionItem` objects | `part3/.../prescription_service.py:parse_voice_dictation` | **IMPLEMENTED** |
| **Regional Speech-to-Text (ASR)** | `whisper-large-v3` & `whisper-large-v3-turbo` | Medical vocabulary conditioning prompt | Audio file (WAV, WebM, MP3, OGG, FLAC) | Container magic-byte format detection + temperature 0.0 decoding | Verbatim transcribed text string | `part3/backend/app/routers/voice.py:transcribe_audio` | **IMPLEMENTED** |
| **Regional Neural Text-to-Speech (TTS)** | Microsoft Edge Neural Voices | Voice mapped to language (`te-IN-ShrutiNeural`, `hi-IN-SwaraNeural`) | Question text string + target language code | Fast streaming synthesis (+25% rate) with in-memory SHA-256 caching | High-fidelity MP3 audio stream | `part3/backend/app/routers/voice.py:generate_neural_tts` | **IMPLEMENTED** |
| **Medical Document Vision OCR** | Groq Vision AI (`qwen3.8-27b`) | Verbatim image transcription prompt | Scanned document image bytes | Multi-modal visual recognition (fallback when Tesseract/EasyOCR low conf) | Extracted text preserved with tables | `pipeline.py:DocumentOCRProvider` | **IMPLEMENTED** |

### Agentic Capabilities Matrix
- **RAG (Retrieval-Augmented Generation)**: **YES**. Patient-isolated vector retrieval utilizing `pgvector` and `BAAI/bge-small-en-v1.5`.
- **Tool Calling**: **PARTIAL / INTERNAL**. Coordinated via Python engine pipelines rather than open-ended autonomous agent loops (ensuring deterministic clinical safety).
- **Structured Output**: **YES**. Enforced using JSON schemas and Pydantic v2 models for extraction, summaries, and prescriptions.
- **LLM Reasoning**: **YES**. Used for conversational empathy, dialogue turn management, and clinical record summarization.
- **Classification**: **YES**. Document categorization (`LAB_REPORT`, `PRESCRIPTION`, `XRAY`, `DISCHARGE_SUMMARY`) and triage risk categorization.
- **Prediction / Medical Advice**: **STRICTLY DISABLED BY DESIGN**. System explicitly refrains from diagnosing or predicting diseases, adhering to medical safety requirements.

---

## 8. Marine / Ocean / PFZ Features

> [!NOTE]
> **Codebase Context Notice**: As confirmed during audit configuration, the currently active workspace (`c:\Users\saian\Desktop\Gen\hospital`) is **MediKiosk**, a hospital outpatient clinical intake platform. Marine and oceanographic features belong to the distinct **ORCA** project located outside this workspace directory.

| Marine / Ocean / PFZ Subsystem | Status | Current Codebase Finding |
|---|---|---|
| **Potential Fishing Zone (PFZ)** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **INCOIS Integration** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **Satellite Ocean Data (SST / Chlorophyll)** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **Oceanographic Weather / Wind / Waves / Tides** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **Offshore Fishing Zone Detection** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **Marine Direction / Bearing Calculation** | **NOT APPLICABLE** | Not present in hospital codebase. |
| **Marine Safety & Offshore Beacon** | **NOT APPLICABLE** | Not present in hospital codebase. |

---

## 9. GPS / Location Features

| Feature | Status | Implemented Where | Details |
|---|---|---|---|
| **GPS Acquisition** | **NOT APPLICABLE** | N/A | Hospital kiosks and web portals operate on fixed hospital hardware; physical GPS is neither required nor implemented. |
| **Location Tracking & Geofencing** | **NOT APPLICABLE** | N/A | No geofencing or outdoor satellite location tracking exists. |
| **Virtual Outpatient Queue Proximity** | **IMPLEMENTED** | `part3/.../routers/patients.py:get_patient_queue_status` | Implements indoor hospital queue tracking. Computes real-time queue rank, number of patients ahead, and estimated wait time based on consultation velocity. |

---

## 10. Safety / Emergency Features

### Clinical Safety & Emergency Subsystems

| Safety Subsystem | Status | Implemented Where | What It Does |
|---|---|---|---|
| **Deterministic Red-Flag Triage Rules** | **IMPLEMENTED** | `part3/.../clinical_history/engine.py:RedFlagRuleEngine` | Evaluates acute symptoms: Chest pain + radiation/breathlessness/sweating; stroke symptoms (face drooping, arm weakness, speech slurring); acute abdominal rigidity. Immediately escalates triage to `RED`. |
| **Emergency Waiting Queue Prioritization** | **IMPLEMENTED** | `engine.py`, `part3/.../routers/doctor.py:get_doctor_queue` | Automatically updates visit `priority = "HIGH"` / `flag = "RED"`. Doctor and staff queues display emergency cases at the top with pulsing red badges (`ShieldAlert`). |
| **Patient Emergency Notification Banner** | **IMPLEMENTED** | `frontend/src/pages/patient/PatientPortal.tsx` | Pulsing banner in patient's preferred language directing them immediately to the Emergency Room / Nursing Station. |
| **Critical Lab Value Out-of-Range Highlighting** | **IMPLEMENTED** | `pipeline.py:AbnormalRangeEvaluator`, `DoctorPortal.tsx` | Evaluates blood biomarkers against reference ranges (e.g. Troponin-I > 0.04 ng/mL, Platelets < 50,000 /cu.mm). Flags values as `HIGH`, `LOW`, or `CRITICAL` with visual red alert styling. |
| **Red Drug Allergy Warning Cards** | **IMPLEMENTED** | `frontend/src/pages/doctor/DoctorPortal.tsx` | Extracts known patient drug allergies and presents high-contrast red warning cards to preventing adverse drug events during prescribing. |
| **Strict Non-Diagnostic Safeguards** | **IMPLEMENTED** | `llm_service.py` (system prompts) | System prompts explicitly forbid the AI from offering medical diagnoses or prescribing treatments autonomously. |
| **Human-in-the-Loop Physician Verification** | **IMPLEMENTED** | `prescriptions.py`, `DoctorPortal.tsx` | AI-transcribed prescriptions are generated as editable drafts only; an authorized physician must review, edit, and click "Finalize" before PDF creation. |
| **Offshore SOS / VHF / AIS / EPIRB** | **NOT APPLICABLE** | N/A | Marine hardware interfaces are not part of this hospital EMR codebase. |

---

## 11. Communication / No-Network Features

### Offline & Local Network Resilience

| Capability | Status | Details |
|---|---|---|
| **Local Hospital Intranet Operation** | **IMPLEMENTED** | The complete MediKiosk stack (PostgreSQL, FastAPI, React/Streamlit) runs entirely within a hospital Local Area Network (LAN) without requiring public cloud connectivity. |
| **Offline Deterministic Fallbacks** | **IMPLEMENTED** | If the Groq Cloud LLM API is unreachable or rate-limited, the system falls back to: 1. Deterministic regex entity extractors (`_deterministic_extract_fallback`). 2. Deterministic rule-based doctor summarizer. 3. Local keyword-based grounding search. 4. Local Tesseract / EasyOCR engines. |
| **Deterministic Embeddings Fallback** | **IMPLEMENTED** | If Hugging Face Cloud Inference is unavailable, the system falls back to local Sentence-Transformers or a deterministic 384-dimensional vector generator (`embedding_service.py`). |
| **Offshore Marine Satellite Communication** | **NOT APPLICABLE** | Marine satellite comms (Iridium/Inmarsat) are not part of this hospital clinical codebase. |

---

## 12. Authentication and User Management

### Implementation Details
- **Architecture**: Token-based authentication using **JSON Web Tokens (JWT)** signed via **HS256**.
- **Password Security**: Passwords hashed using **bcrypt** with randomly generated salt (`auth.py:get_password_hash`).
- **Token Lifespan**: Configurable via `ACCESS_TOKEN_EXPIRE_MINUTES` (defaults to 24 hours).
- **Public Endpoints**:
  - `POST /api/v1/auth/login`: Authenticates username/patient_id and password.
  - `POST /api/v1/patients/register`: Self-registration endpoint for walk-in patients.

### Role-Based Access Control (RBAC)
Enforced via the `RoleChecker` dependency injection class (`part3/backend/app/auth.py`):

| Role | Permissions | Access Scope |
|---|---|---|
| **`PATIENT`** | View personal record, start intake session, upload documents, query personal RAG, download prescriptions | Restricted strictly to records where `patient_id == current_user.patient_id`. |
| **`DOCTOR`** | View outpatient queue, read AI briefings, query all patient records via RAG, dictate/finalize prescriptions, discharge patients | Full clinical access across all outpatient consultations. |
| **`PHARMACIST`** | View unverified prescription queue, inspect OCR text, verify or reject medication items | Access to document verification and dispensation queues. |
| **`STAFF`** | Monitor outpatient triage queue, register walk-in patients, clear/cancel visits | Front-desk patient onboarding and queue management. |

### Patient Data Isolation Guard
Implemented in `auth.py:check_patient_ownership`:
```python
if current_user.role == "PATIENT":
    if not current_user.patient_id or current_user.patient_id != patient_id:
        raise HTTPException(status_code=403, detail="Access denied: You are not authorized to access another patient's records.")
```

---

## 13. Maps and Visualization

| Visualization | Status | Implemented Where | Description |
|---|---|---|---|
| **Longitudinal Biomarker Trend Charts** | **IMPLEMENTED** | `frontend/src/pages/doctor/DoctorPortal.tsx:extractPatientLabTrends` | Historical trend lines for Hemoglobin, Fasting Glucose, Creatinine, etc., showing baseline vs. latest delta change. |
| **Interactive Triage Severity Badges** | **IMPLEMENTED** | `DoctorPortal.tsx`, `StaffPortal.tsx` | High-contrast visual badges (`RED EMERGENCY`, `YELLOW PRIORITY`, `GREEN ROUTINE`) with pulsating CSS keyframes. |
| **Real-Time Outpatient Queue Counter** | **IMPLEMENTED** | `PatientPortal.tsx`, `StaffPortal.tsx` | Live numerical position card indicating wait status and estimated minutes remaining. |
| **Biomarker Out-of-Range Highlighting** | **IMPLEMENTED** | `DoctorPortal.tsx`, `PatientPortal.tsx` | Red bounding containers and bold alert badges for lab parameters exceeding reference thresholds. |
| **GIS / Geographic Marine Maps** | **NOT APPLICABLE** | N/A | Marine GIS maps are not part of this hospital EMR codebase. |

---

## 14. External APIs and Integrations

| Service / API | Purpose | Endpoint / Integration | Live? | File |
|---|---|---|---|---|
| **Groq Cloud API** | Fast LLM inference for clinical intake, summarization, and prescription parsing | `https://api.groq.com/openai/v1/chat/completions` | **YES** (Requires API Key) | `part3/.../services/llm_service.py` |
| **Groq Whisper ASR** | High-accuracy medical speech transcription | `https://api.groq.com/openai/v1/audio/transcriptions` | **YES** (Requires API Key) | `part3/backend/app/routers/voice.py` |
| **Microsoft Edge Neural TTS** | High-clarity Indian regional voice synthesis | `edge_tts.Communicate` (WebSocket stream) | **YES** (Built-in) | `voice.py`, `app.py` |
| **Hugging Face Inference API** | Serverless vector embeddings for RAG | `https://api-inference.huggingface.co/models/{model}` | **YES** (Configurable) | `part3/.../embedding_service.py` |
| **Tesseract OCR** | Local image text extraction engine | Local binary executable (`tesseract.exe` / `tesseract`) | **YES** (Local CLI) | `pipeline.py` |
| **ABDM (Ayushman Bharat)** | National digital health ID and health record linking | Mock ABDM Service adapter | **SIMULATED** | `part3/.../services/abdm_fhir.py` |
| **HL7/FHIR R4 Standard** | Interoperable health data export format | Standard FHIR R4 JSON schemas (`Patient`, `Encounter`, `Prescription`) | **YES** | `abdm_fhir.py`, `abdm_fhir_router.py` |

---

## 15. Environment Variables / Configuration

Configuration is managed via Pydantic settings in `part3/backend/app/config.py` and `.env`:

| Variable Name | Required | Default Value | Purpose |
|---|---|---|---|
| `DATABASE_URL` | Yes | `postgresql://medikiosk_user:medikiosk_pass_2026@localhost:5433/medikiosk_db` | PostgreSQL connection string |
| `POSTGRES_USER` | Yes | `medikiosk_user` | PostgreSQL superuser username |
| `POSTGRES_PASSWORD` | Yes | `medikiosk_pass_2026` | PostgreSQL superuser password |
| `POSTGRES_DB` | Yes | `medikiosk_db` | PostgreSQL database name |
| `POSTGRES_PORT` | No | `5433` | Host port for containerized PostgreSQL |
| `GROQ_API_KEY` | Yes (for AI) | *(Empty)* | Authentication key for Groq LLM & Whisper API |
| `GROQ_API_BASE` | No | `https://api.groq.com/openai/v1` | Base URL for Groq OpenAI-compatible endpoints |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Default LLM model identifier |
| `SECRET_KEY` | Yes | `medikiosk_super_secret_jwt_key_2026_sih` | Secret key used for signing JWT access tokens |
| `STORAGE_DIR` | No | `./uploads` | Local disk directory for storing uploaded medical files and PDFs |
| `EMBEDDING_MODEL_NAME` | No | `BAAI/bge-small-en-v1.5` | Dense vector embedding model name |
| `USE_HF_EMBEDDINGS_API`| No | `false` | Toggle between Hugging Face cloud API and local SentenceTransformers |
| `HF_TOKEN` | No | *(Empty)* | Hugging Face user access token |
| `OCR_PROVIDER` | No | `tesseract` | Primary OCR engine (`tesseract` or `easyocr`) |
| `TESSERACT_CMD` | No | `C:\Program Files\Tesseract-OCR\tesseract.exe` | Absolute path to Tesseract binary executable |
| `MOCK_MODE` | No | `false` | Enables offline deterministic mock responses |
| `BACKEND_API_BASE` | No | `http://localhost:8000/api/v1` | API base URL consumed by frontend clients |

---

## 16. File / Folder Architecture

```
hospital/
├── .env                                  # Active environment configuration
├── .env.example                          # Template environment configuration
├── docker-compose.yml                    # PostgreSQL 16 + pgvector container definition
├── requirements.txt                      # Root unified Python dependencies
├── server.py                             # FastAPI backend launcher
├── app.py                                # Streamlit unified kiosk frontend (2,049 lines)
├── run_medikiosk.ps1                     # One-click Windows PowerShell launch script
├── run_medikiosk.sh                      # One-click Linux/macOS bash launch script
├── PROJECT_EXPLANATION.md                # System documentation and feature guide
├── README.md                             # Repository introduction and setup instructions
│
├── database/                             # Database models and migration assets
│   ├── connection.py                     # SQLAlchemy engine and session factory
│   ├── models.py                         # Unified SQLAlchemy ORM model definitions
│   └── init.sql                          # Idempotent PostgreSQL schema and seed script
│
├── frontend/                             # React 18 + TypeScript + Vite + Tailwind frontend
│   ├── package.json                      # NPM dependencies (@tanstack/react-query, lucide-react)
│   ├── vite.config.ts                    # Vite build configuration
│   ├── tailwind.config.js                # Tailwind CSS design system tokens
│   ├── index.html                        # HTML5 document entrypoint
│   └── src/
│       ├── App.tsx                       # React Router configuration and role guards
│       ├── main.tsx                      # DOM root mount
│       ├── api/client.ts                 # Axios API client, auth interceptors, download utilities
│       ├── context/AuthContext.tsx       # Authentication state, login, register, token persistence
│       ├── types/index.ts                # TypeScript interface definitions
│       ├── i18n/strings.ts               # Localized UI string dictionaries (en, te, hi, or)
│       ├── components/common/
│       │   ├── Header.tsx                # Role-aware navigation header
│       │   ├── RoleGuard.tsx             # RBAC route protection wrapper
│       │   ├── FormattedMarkdown.tsx     # Rich markdown renderer with syntax highlighting
│       │   └── Skeleton.tsx              # Loading skeleton placeholders
│       └── pages/
│           ├── LoginPage.tsx             # Multi-role authentication & registration portal
│           ├── patient/PatientPortal.tsx # Patient voice/touch intake, queue status, RAG chat (1,702 lines)
│           ├── doctor/DoctorPortal.tsx   # Doctor queue, SBAR briefing, voice dictation studio (1,953 lines)
│           ├── pharmacist/PharmacistPortal.tsx # Prescription verification and dispensation queue
│           └── staff/StaffPortal.tsx     # Outpatient triage monitor and walk-in patient registration
│
├── part1/                                # Multilingual Clinical Intake & Triage Engine
│   ├── app/                              # Standalone FastAPI service
│   ├── config/symptoms/                  # Clinical symptom questionnaire decision trees
│   │   ├── chest_pain.yaml               # Acute chest pain decision tree
│   │   ├── fever.yaml                    # Fever & infection decision tree
│   │   ├── abdominal_pain.yaml           # Abdominal discomfort decision tree
│   │   ├── stroke_symptoms.yaml          # FAST stroke protocol decision tree
│   │   ├── cough.yaml, diarrhea.yaml, headache.yaml, leg_pain.yaml, weakness.yaml
│   │   └── general_history.yaml          # Past history, allergies, chronic meds questionnaire
│   └── tests/                            # 9 test modules covering extraction, triage, and ASR
│
├── part2/                                # Document Intelligence & OCR Pipeline
│   ├── backend/app/services/             # OCR, preprocessing, and validation agents
│   └── backend/tests/                    # Test suite covering document parsing
│
├── part3/                                # Unified Core Backend & Doctor Portal
│   ├── backend/app/
│   │   ├── main.py                       # FastAPI application entrypoint with middleware
│   │   ├── config.py                     # Centralized settings manager
│   │   ├── database.py                   # SessionLocal and engine bindings
│   │   ├── models.py                     # Core ORM models (User, Patient, Visit, Document, Rx)
│   │   ├── schemas.py                    # Pydantic request and response contracts
│   │   ├── crud.py                       # Database query routines (463 lines)
│   │   ├── auth.py                       # JWT token handling and bcrypt utilities
│   │   ├── routers/                      # REST API route handlers
│   │   │   ├── auth.py, patients.py, visits.py, history.py, documents.py
│   │   │   ├── prescriptions.py, doctor.py, rag.py, health.py, voice.py, abdm_fhir_router.py
│   │   └── services/
│   │       ├── llm_service.py            # Groq LLM extraction, summarization, and turn manager
│   │       ├── embedding_service.py      # BGE vector embedding generator
│   │       ├── rag_service.py            # Patient-isolated vector retrieval pipeline
│   │       ├── prescription_service.py   # Voice prescription parsing and ReportLab PDF generator
│   │       ├── abdm_fhir.py              # ABDM simulation and FHIR R4 JSON exporters
│   │       ├── audit_service.py          # Security event logger
│   │       ├── clinical_history/engine.py# Real clinical interview and red-flag triage engine
│   │       └── document_processing/pipeline.py # OCR, lab extraction, and range evaluator
│   └── test_full_system.py               # End-to-end multi-part integration test script
│
├── scripts/                              # Maintenance and verification scripts
│   ├── migrate_sqlite_to_postgres.py     # SQLite-to-PostgreSQL database migration tool
│   ├── test_clinical_flow_direct.py      # Direct unit verification of clinical intake
│   └── test_intake_and_doctor_queue.py   # Integration verification of queue synchronization
└── uploads/                              # Persistent storage for uploaded files and generated PDFs
```

---

## 17. User Flow

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        PATIENT JOURNEY (IN-CLINIC)                       │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
                       Patient Arrives at Kiosk
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
           Existing Patient:             New Walk-In Patient:
             Enter Patient ID              Self-Register or Front-Desk
                    │                             │
                    └──────────────┬──────────────┘
                                   │
                                   ▼
             Select Preferred Language (English, Telugu, Hindi, Odia)
                                   │
                                   ▼
             Select Input Mode (Voice AI or Touch / On-Screen Text)
                                   │
                                   ▼
             AI Kiosk Speaks Greeting (Edge-TTS Neural Audio)
                                   │
                                   ▼
             Patient Speaks Chief Complaint (e.g. "Severe chest pain")
                                   │
                                   ▼
             ASR Transcribes Voice -> Groq LLM Extracts Clinical Entities
                                   │
                                   ▼
           Deterministic Decision Tree Evaluates Missing Clinical Fields
           (Prompts: Location -> Duration -> Severity 0-10 -> Radiation)
                                   │
                                   ▼
             Emergency Red-Flag Evaluation (RedFlagRuleEngine)
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
        [FLAG: RED EMERGENCY]             [FLAG: NORMAL / GREEN]
        - Alert Pulsing Screen Banner      - Assign Waiting Queue Number
        - Priority = "HIGH" in Queue       - Display Real-Time Queue Position
        - Immediate Nursing Notification   - Show Estimated Wait Minutes
                    │                             │
                    └──────────────┬──────────────┘
                                   │
                                   ▼
             Optional: Patient Scans / Uploads Old Lab Reports & Rx
                                   │
                                   ▼
             Patient Enters Waiting Lounge & Monitors Live Queue Rank
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                        DOCTOR JOURNEY (CONSULTATION)                     │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
             Doctor Logs In -> Views Live Outpatient Queue
             (Emergency RED cases automatically highlighted at top)
                                   │
                                   ▼
             Doctor Selects Patient -> Reads 10-Second Groq AI Briefing:
             - Chief Complaint & HPI
             - Past Medical / Surgical History
             - Current Medications & Highlighted Allergies
                                   │
                                   ▼
             Doctor Inspects Diagnostic Reports:
             - Abnormal lab parameters flagged in RED (e.g. Hemoglobin 8.2)
             - Longitudinal trend charts (baseline vs. latest delta)
                                   │
                                   ▼
             Optional: Doctor Queries RAG ("Does patient take Beta-blockers?")
                                   │
                                   ▼
             Doctor Dictates Prescription into Microphone
             (e.g., "Paracetamol 650mg twice daily for 3 days after food")
                                   │
                                   ▼
             Groq Whisper + LLM Parses Dictation into Structured Rx Table
                                   │
                                   ▼
             Doctor Modifies / Confirms Rows -> Clicks "Finalize & Sign"
                                   │
                                   ▼
             ReportLab Generates Official Signed PDF Prescription
                                   │
                                   ▼
             Doctor Clicks "Complete Consultation" -> Discharges Patient
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                     PHARMACIST JOURNEY (DISPENSATION)                    │
└──────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
             Pharmacist Monitors Dispensation Queue
                                   │
                                   ▼
             Inspects Prescription Details & Verifies Extracted OCR Items
                                   │
                                   ▼
             Clicks "Confirm & Verify Dispensation" -> Hands Medicine to Patient
```

---

## 18. End-to-End Features

### Detailed Trace: Multilingual Clinical Intake -> Doctor Briefing -> Prescription PDF

$$\text{Patient Speech} \xrightarrow{\text{Web Speech / Whisper}} \text{Transcript} \xrightarrow{\text{LLM Fact Extraction}} \text{Clinical Engine} \xrightarrow{\text{Red-Flag Triage}} \text{Doctor Queue}$$

$$\text{Doctor Briefing} \xrightarrow{\text{Groq Summarizer}} \text{Voice Dictation} \xrightarrow{\text{Whisper ASR}} \text{Structured Rx} \xrightarrow{\text{ReportLab}} \text{Signed PDF Prescription}$$

1. **Patient Intake & Triage Execution**:
   - **Frontend**: Patient speaks: *"నాకు నాలుగు రోజులుగా గుండె నొప్పిగా ఉంది, ఆయాసం కూడా వస్తుంది"* (Telugu: "I have chest pain for 4 days and breathlessness").
   - **ASR**: Captured via Web Speech API or streamed to `/voice/transcribe` via Groq Whisper Large V3.
   - **Fact Extraction**: Backend calls `llm_service.py:extract_clinical_facts`. Extracts `primary_complaint: chest_pain`, `duration_days: 4.0`, `breathlessness: true`.
   - **Decision Engine**: `RealHistoryEngine` routes through `chest_pain.yaml`. Evaluates `RedFlagRuleEngine`.
   - **Triage Result**: Rule `CHEST_PAIN_WITH_DYSPNEA` fires -> `flag: "RED"`, `priority: "HIGH"`.
   - **Persistence**: Saved to `clinical_histories` table; visit `priority` updated to `HIGH` in `visits` table.
   - **UI Response**: Patient UI displays pulsing red emergency banner; Edge-TTS speaks instructions in Telugu.
2. **Document OCR & Lab Biomarker Parsing**:
   - **Frontend**: Patient uploads scanned blood report PDF (`/documents/upload`).
   - **Pipeline**: `DocumentProcessingPipeline` renders page images via PyMuPDF. Tesseract OCR extracts raw text.
   - **Entity Extraction**: `StructuredExtractor` extracts `Hemoglobin: 9.1 g/dL (Range: 13.0 - 17.0)`.
   - **Range Check**: `AbnormalRangeEvaluator` compares 9.1 < 13.0 -> assigns status `LOW` and flag `#`.
   - **RAG Indexing**: Document text is chunked and embedded via `BAAI/bge-small-en-v1.5` into `embeddings` table.
3. **Doctor Consultation & Prescription Issuance**:
   - **Queue**: Doctor selects patient marked with red alert badge at the top of the queue.
   - **AI Summary**: `/doctor/patients/{id}/summary` aggregates HPI, past visits, and lab findings. Groq generates structured SBAR brief.
   - **RAG Retrieval**: Doctor types *"Check previous cardiac tests"*. System runs cosine similarity search over `embeddings` where `patient_id = :id` and returns grounded excerpt.
   - **Voice Prescription**: Doctor records: *"Aspirin 75mg once daily for 30 days. Atorvastatin 20mg once at night."*
   - **Parsing**: `/prescriptions/voice-dictate` converts speech to JSON prescription items.
   - **Confirmation**: Doctor reviews table and clicks "Confirm". Backend calls `generate_prescription_pdf()`. ReportLab compiles printable PDF to `uploads/prescriptions/RX-XXXXXX.pdf`.
   - **Discharge**: Visit status updated to `COMPLETED`. Patient removed from active queue.

---

## 19. Error Handling

1. **Input Validation**: Pydantic models in `schemas.py` enforce strict field types, regex patterns on IDs (`PAT-XXXXXX`, `VIS-XXXXXX`), and required payload keys.
2. **API Failures & Global Exception Shielding**: Global FastAPI exception handler intercepts unhandled exceptions, logs full stack traces internally, and returns a safe HTTP 500 JSON payload preventing information leakage.
3. **LLM & External API Fallbacks**:
   - If Groq LLM is rate-limited (HTTP 429), the client automatically cascades through fallback models (`llama-3.1-8b-instant`, `llama-3.3-70b-versatile`, `gpt-oss-20b`).
   - If all cloud LLMs fail, the engine triggers deterministic regex/keyword fallback parsers (`_deterministic_extract_fallback`), ensuring the kiosk never freezes.
4. **OCR Engine Cascading**: If Tesseract OCR fails or yields empty text (<15 chars), the pipeline cascades to Groq Vision AI (`qwen3.8-27b`), then to EasyOCR, and finally produces a partial confidence record.
5. **Speech Recognition (ASR) Resilience**: Browser Web Speech auto-restarts on unexpected silence or network disconnects. If browser speech fails, audio blobs are uploaded to Groq Whisper Large V3.
6. **Database Connection Guard**: On application boot, connection is tested against PostgreSQL. If unreachable, detailed instructions for launching the Docker container are logged without crashing the process.

---

## 20. Security

1. **Authentication**: All protected endpoints require a valid JWT bearer token. Tokens are verified on every request using `python-jose`.
2. **Password Storage**: Passwords are never stored in plaintext. They are salted and hashed using `bcrypt` (12 rounds).
3. **Patient Record Isolation**: Rigid authorization check (`check_patient_ownership`) verifies that users with role `PATIENT` can only access records where `patient_id == token.patient_id`. Access to another patient's records triggers an immediate HTTP 403 Forbidden.
4. **SQL Injection Protection**: All database queries utilize SQLAlchemy ORM parameterized statements or `sqlalchemy.text()` with bound parameters; raw string formatting in SQL is strictly prohibited.
5. **Cross-Site Scripting (XSS) Sanitization**: Text and markdown rendered in the frontend pass through sanitization layers in React and `FormattedMarkdown.tsx`.
6. **Audit Trail**: Every sensitive operation (login, record view, document upload, prescription generation, RAG query) logs user ID, action type, target ID, and timestamp into `audit_logs`.
7. **Secret Isolation**: Configuration variables and API keys are loaded via `.env` and are excluded from version control via `.gitignore`.

---

## 21. Testing

The codebase contains automated test suites and end-to-end verification scripts:

| Test Suite / Script | Location | Type | Test Focus |
|---|---|---|---|
| **Part 1 Clinical Intake Suite** | `part1/tests/test_api.py`, `test_extraction.py`, `test_triage.py`, etc. (9 files) | Unit & Integration | Pydantic contracts, multilingual entity extraction, red-flag triage rules, session isolation, question engine logic. |
| **Part 2 Document Pipeline Suite**| `part2/backend/tests/test_pipeline.py` | Unit & Integration | Preprocessing, OCR extraction, lab parameter normalization, reference range checking, non-test filter. |
| **Full System Integration Test** | `part3/test_full_system.py` | End-to-End System Test | Complete live multi-part workflow: Health -> Auth -> Visit -> Intake Session -> Red Flag -> Document Upload -> Doctor Queue -> SBAR Brief -> Voice Prescription -> PDF Generation. |
| **Direct Clinical Flow Script** | `scripts/test_clinical_flow_direct.py` | Integration Script | Direct Python execution verifying `RealHistoryEngine` without HTTP overhead. |
| **Queue Synchronization Script** | `scripts/test_intake_and_doctor_queue.py` | Integration Script | Verifies that intake session answers immediately reflect in doctor queue priorities. |

---

## 22. Deployment

### Deployment Infrastructure
- **Containerization**: `docker-compose.yml` provides a production-ready PostgreSQL 16 container with the `pgvector` extension enabled (`pgvector/pgvector:pg16`).
- **Data Persistence**: Uses a named Docker volume (`medikiosk_pgdata`) mounted to `/var/lib/postgresql/data` ensuring database records persist across container restarts.
- **Port Mapping**: Container PostgreSQL port 5432 is mapped to host port **5433** to prevent collisions with existing local PostgreSQL installations.
- **Automated Launch Scripts**:
  - Windows: `run_medikiosk.ps1` (starts Docker PostgreSQL, checks virtual environment, installs requirements, launches FastAPI on 8000 and Streamlit on 8501).
  - Linux/macOS: `run_medikiosk.sh` (POSIX-compliant equivalent).
- **Production Build Configuration**:
  - React Frontend: Configured via `frontend/package.json` (`npm run build` runs `tsc && vite build` outputting optimized static bundles to `dist/`).
  - Backend: Production ASGI deployment supported via `uvicorn` with configurable worker threads and keep-alive parameters.

---

## 23. Implemented vs Partial vs Planned

| Feature / Subsystem | Implemented | Partial | Planned | Notes |
|---|---|---|---|---|
| **JWT Multi-Role Authentication** | ✅ YES | | | Complete for PATIENT, DOCTOR, PHARMACIST, STAFF. |
| **Patient Self-Registration** | ✅ YES | | | Auto-generates sequential `PAT-XXXXXX` IDs. |
| **Multilingual Voice Intake** | ✅ YES | | | English, Telugu, Hindi, Odia with Web Speech and Whisper. |
| **Deterministic Red-Flag Triage** | ✅ YES | | | Rules evaluate acute chest pain, stroke, and sepsis symptoms. |
| **Interactive Touch UI (Scale/Chips)**| ✅ YES | | | 0-10 pain slider, duration chips, single/multi choices. |
| **Live Queue Position Tracking** | ✅ YES | | | Numerical rank, wait time estimation, and localized messages. |
| **Document OCR Pipeline** | ✅ YES | | | PyMuPDF, Tesseract, EasyOCR, Groq Vision fallback. |
| **Lab Biomarker Range Flagging** | ✅ YES | | | Evaluates bounds; assigns `HIGH`, `LOW`, `CRITICAL` flags. |
| **Academic Citation & DOI Filter** | ✅ YES | | | Strips DOIs, PMIDs, and disclaimers from test results. |
| **Doctor Outpatient Queue** | ✅ YES | | | Prioritizes emergency cases; debounced search. |
| **10-Second Groq AI Clinical Brief**| ✅ YES | | | Non-diagnostic SBAR/SOAP brief with allergy warning cards. |
| **Patient-Isolated RAG Search** | ✅ YES | | | Dense vector retrieval over `pgvector` embeddings. |
| **Longitudinal Biomarker Charts** | ✅ YES | | | Delta calculations, baseline vs latest values, reference ranges. |
| **Voice AI Prescription Dictation** | ✅ YES | | | Transcribes speech to structured table with manual editing. |
| **Digital PDF Prescription Engine** | ✅ YES | | | Programmatic ReportLab PDF generator with clinic header & Rx table. |
| **Pharmacist Verification Queue** | ✅ YES | | | Human-in-the-loop verification desk for OCR prescriptions. |
| **Staff Walk-in Patient Desk** | ✅ YES | | | Registration modal, queue monitor, and visit completion. |
| **ABDM / ABHA Record Integration** | | ⚠️ PARTIAL | | Functional mock simulation; production NDHM gateway planned. |
| **HL7 / FHIR R4 JSON Export** | ✅ YES | | | Schema-compliant export for Patient, Encounter, and Rx. |
| **Security Audit Logging** | ✅ YES | | | Logs security and clinical actions to `audit_logs` table. |
| **PostgreSQL + pgvector DB** | ✅ YES | | | Dockerized PostgreSQL 16 with composite indexes. |
| **Production SMS / WhatsApp Alerts**| | | 📋 PLANNED | Planned Twilio / Gupshup integration for patient queue SMS. |
| **Biometric / Fingerprint Intake** | | | 📋 PLANNED | Planned Aadhaar biometric scanner integration for kiosks. |
| **Marine / PFZ / Ocean Features** | | | ❌ N/A | Not applicable to this hospital EMR system. |

---

## 24. Current System Capabilities

### What Can the Application Actually Do RIGHT NOW?
1. **Authenticate Users by Role**: Log in as Patient, Doctor, Pharmacist, or Staff with distinct interfaces, permissions, and session lifespans.
2. **Conduct Multilingual AI Clinical Intake**: Guide patients through structured clinical case-taking in English, Telugu, Hindi, or Odia using both voice and interactive touch controls.
3. **Instantly Flag Clinical Emergencies**: Detect acute life-threatening symptoms (chest pain + sweating/breathlessness, stroke signs) and escalate triage priority to `RED` in real time.
4. **Digitize Medical Documents via OCR**: Ingest PDF and image lab reports, extract key-value test parameters, flag out-of-range abnormal results, and filter out non-test academic citations.
5. **Provide Doctors with 10-Second AI Summaries**: Summarize complex medical histories into clean SBAR/SOAP briefings with prominent drug allergy warning cards.
6. **Execute Patient-Isolated Semantic Searches (RAG)**: Search past clinical encounters and diagnostic reports with citation-backed LLM synthesis without cross-patient data leakage.
7. **Dictate & Generate Official Prescriptions**: Convert doctor speech into structured medication tables, allow manual row edits, and compile signed digital PDFs.
8. **Manage Outpatient Queues**: Allow reception staff to register walk-ins, track queue velocity, and display real-time waiting position and estimated wait times to patients.
9. **Support Pharmacist Medication Verification**: Provide a dedicated desk for verifying OCR-extracted prescription medications prior to physical dispensation.
10. **Export FHIR R4 Health Records**: Generate valid HL7 FHIR R4 JSON resources for patients, clinical encounters, and prescriptions.

---

## 25. Current Limitations

1. **Simulated ABDM Gateway**: The Ayushman Bharat Digital Mission (ABDM) integration currently operates via a mock adapter (`MockABDMService`) rather than the live National Health Authority (NHA) production gateway.
2. **Local Storage of Uploaded Documents**: Files are stored on the local filesystem (`./uploads`) rather than in an S3-compatible cloud object store (e.g. AWS S3, MinIO).
3. **No Direct SMS / WhatsApp Gateway**: Queue position updates and emergency notifications are displayed in-app; SMS gateway integration (e.g. Twilio/Gupshup) is not yet connected.
4. **Single-Node In-Memory Audio Cache**: The neural TTS audio cache is stored in memory (`_tts_audio_cache`); in a horizontally scaled multi-worker cluster, this would require Redis.
5. **Dependency on External Groq API for Cloud LLM**: While deterministic fallbacks are implemented, optimal conversational quality and briefing synthesis rely on active Groq API connectivity.

---

## 26. Missing Features

1. **Production ABDM M1/M2/M3 Gateway Integration**: Direct connection to NHA sandbox APIs for verified ABHA creation and consent-based health data exchange.
2. **S3 / Blob Storage Adapter**: Cloud-native storage abstraction for uploaded radiographs and prescription PDFs.
3. **Automated SMS Queue Dispatcher**: SMS/WhatsApp alerts notifying patients when their turn is approaching (e.g., *"You are 2 patients away"*).
4. **Aadhaar / Biometric Hardware Integration**: Integration with optical fingerprint or iris scanners for instant patient lookup at physical kiosk stations.
5. **Multi-Hospital Tenancy**: Support for segregating patient data across multiple distinct clinic and hospital branches within a single deployment.

---

## 27. Bugs / Issues Found

1. **EasyOCR Background Initialization Warning**: If PyTorch or EasyOCR is not installed in the host environment, a benign warning is logged on startup before falling back to Tesseract.
2. **Hardcoded Fallback Doctor ID**: In certain intake endpoints (`history.py`), if no specific doctor is assigned, `doctor_id` defaults to `'DOC-101'`.
3. **Tesseract Binary Path on Windows**: Default candidate paths assume standard installation locations (`C:\Program Files\Tesseract-OCR\tesseract.exe`). If installed in non-standard directories, `TESSERACT_CMD` must be set in `.env`.
4. **Session Start Fallback Handling**: In `PatientPortal.tsx`, if the backend is restarting during session creation, the client catches the error and provides a client-side question prompt fallback.
5. **File Reference Path Normalization**: In `documents.py:download_document_file`, Windows backslash vs POSIX forward-slash path differences require a fallback candidate path search routine.

---

## 28. Recommended Next Steps

### P0 - Critical (Immediate Production Readiness)
- **Configure Production S3 Storage**: Replace local `./uploads` directory with an S3/MinIO bucket abstraction for document persistence.
- **Implement Centralized Redis Cache**: Migrate the in-memory TTS cache and session state to a shared Redis cluster to support multi-worker Uvicorn deployments.

### P1 - Important (Clinical & Operational Polish)
- **Complete ABDM Sandbox Certification**: Connect the mock ABDM service to the official National Health Authority (NHA) Sandbox APIs for live ABHA verification.
- **Add SMS / WhatsApp Queue Notifications**: Connect Twilio or Gupshup API to dispatch queue status messages when patients step away from the waiting area.
- **Enhanced Radiology Extraction**: Add specialized DICOM viewer and structured report extraction for X-ray and CT scan documents.

### P2 - Nice to Have (Enhancements & Scale)
- **Aadhaar Biometric Hardware Integration**: Support USB fingerprint scanners for instant kiosk check-in.
- **Multi-Tenant Hospital Federation**: Implement tenant isolation keys for multi-hospital deployments.

---

## 29. Final Implementation Scorecard

| Area | Status | Completion Estimate | Evidence from Codebase |
|---|---|:---:|---|
| **Frontend UI (React + Streamlit)** | **COMPLETE** | **95%** | `frontend/` (Vite, React 18, TS, Tailwind, TanStack Query) and `app.py` (2,049 lines) both fully functional. |
| **Backend API (FastAPI)** | **COMPLETE** | **95%** | 41 REST endpoints across 11 routers in `part3/backend/app/routers/` with full CRUD support. |
| **Database & Persistence** | **COMPLETE** | **90%** | PostgreSQL 16 + pgvector schema in `init.sql`, 11 relational tables, composite indices, seed logic. |
| **AI / Agentic Intelligence** | **COMPLETE** | **90%** | Groq Llama-3.3 summarizer, entity extractor, Whisper ASR, BGE vector embeddings, Edge-TTS. |
| **Clinical Intake & Triage** | **COMPLETE** | **95%** | 12 YAML decision trees, deterministic red-flag rule engine, multilingual prompt engines. |
| **Document OCR & Extraction** | **COMPLETE** | **85%** | PyMuPDF, Tesseract, EasyOCR, Groq Vision, out-of-range flag evaluator, citation filter. |
| **Doctor Copilot & Prescriptions** | **COMPLETE** | **95%** | SBAR briefing, longitudinal biomarker trends, voice dictation studio, ReportLab PDF generator. |
| **Authentication & RBAC** | **COMPLETE** | **95%** | JWT HS256 tokens, bcrypt password hashing, 4 user roles, strict patient data isolation checks. |
| **Testing & Verification** | **COMPLETE** | **85%** | 9 pytest modules in Part 1, Part 2 test suite, full system integration script (`test_full_system.py`). |
| **Deployment Configuration** | **COMPLETE** | **90%** | Docker Compose for pgvector on port 5433, PowerShell and Bash one-click startup scripts. |
| **Marine / Ocean / PFZ** | **NOT APPLICABLE**| **N/A** | Confirmed clinical healthcare system; marine features belong to separate ORCA project. |

---

## 30. Executive Summary

### What is Already Working
- Full end-to-end patient lifecycle: self-registration, multilingual voice/touch clinical interview, emergency triage evaluation, and real-time waiting queue ranking.
- Medical document digitization pipeline extracting structured lab parameters, highlighting abnormal values in red, and stripping non-test academic citations.
- Doctor consultation workspace featuring 10-second Groq AI briefings, longitudinal biomarker charts, citation-backed RAG search, voice prescription dictation, and ReportLab PDF generation.
- Pharmacist verification desk for approving OCR prescriptions and staff outpatient triage monitoring.
- Multi-role JWT authentication with strict patient data isolation.
- Docker Compose deployment for PostgreSQL 16 with native `pgvector` vector embeddings.

### What is Partially Working
- **ABDM / ABHA Interoperability**: The FHIR R4 exporters are fully functional, but ABDM record linking currently runs against a local mock adapter rather than the live NHA production gateway.
- **Document Storage**: File uploads and PDF generation work reliably, but files reside on the local filesystem rather than in cloud S3 buckets.

### What is Only Planned
- Production SMS/WhatsApp queue dispatch gateway.
- Hardware-level Aadhaar biometric fingerprint scanner integration for physical kiosk check-in.
- Multi-hospital multi-tenancy.

### Biggest Technical Gaps
1. Migration from local filesystem storage (`./uploads`) to scalable cloud S3/MinIO object storage.
2. Official NHA Sandbox certification for live Ayushman Bharat Digital Mission (ABDM) integration.
3. Redis-backed shared cache for horizontal multi-worker deployments.

### Best Next 5 Tasks
1. **Connect Cloud S3 Object Storage**: Replace local file writes in `documents.py` and `prescriptions.py` with an S3 client.
2. **Add Redis Caching Layer**: Migrate in-memory TTS and session caches to Redis.
3. **Integrate SMS / WhatsApp Dispatcher**: Implement automated notifications when a patient's queue number is called.
4. **Connect Live ABDM Sandbox Gateway**: Replace `MockABDMService` with live NHA Milestone 1/2/3 REST endpoints.
5. **Deploy Containerized Frontend**: Add Dockerfile configurations for the React frontend and FastAPI backend to enable full multi-container orchestration.

---

## WHAT HAVE WE BUILT SO FAR?

- **Multilingual Patient Intake Kiosk**: Voice and touch interview engine supporting English, Telugu, Hindi, and Odia with neural Indian regional speech.
- **Deterministic Red-Flag Emergency Triage**: Instant triage classification (`GREEN`, `YELLOW`, `RED`) that detects chest pain and stroke symptoms and reorders hospital queues.
- **Real-Time Outpatient Queue Tracking**: Patient queue tracker with live rank position, countdown of patients ahead, and estimated wait times.
- **Medical Document OCR Pipeline**: Dual-engine (Tesseract + EasyOCR + PyMuPDF) document scanner that converts lab PDFs and images into structured test parameters.
- **Automated Biomarker Range Evaluator**: Clinical analyzer that flags abnormal lab test values (`HIGH`, `LOW`, `CRITICAL`) against medical reference ranges.
- **Non-Test Citation & Noise Filter**: Deterministic validator that eliminates research DOIs, PMIDs, and legal disclaimers from patient medical records.
- **10-Second Doctor Clinical Briefing**: Groq LLM copilot that synthesizes complex patient histories into concise SBAR/SOAP briefings with drug allergy alerts.
- **Patient-Isolated RAG Search**: Vector search engine powered by `pgvector` and BGE embeddings allowing doctors to query past patient records with zero cross-patient leakage.
- **Longitudinal Biomarker Trend Visualizer**: Doctor dashboard tracking baseline vs. latest biomarker values with delta percentages and normal range bounds.
- **Voice AI Prescription Dictation Studio**: Speech-to-table prescription dictation converting spoken doctor instructions into structured medication orders.
- **Digital PDF Prescription Generator**: Automated ReportLab PDF compiler producing printable, digitally verified clinical prescriptions.
- **Pharmacist Verification Console**: Human-in-the-loop desk for reviewing and approving OCR medication extractions prior to dispensation.
- **Front-Desk Staff Triage Console**: Queue management tool for registering walk-ins and monitoring OPD priority cases.
- **Multi-Role JWT Authentication & Data Isolation**: Role-based access control (Patient, Doctor, Pharmacist, Staff) with ownership validation preventing unauthorized record access.
- **ABDM & FHIR R4 Interoperability**: FHIR converters for Patient, Encounter, and Prescription resources, paired with a mock ABDM gateway adapter.
- **Unified Dual Frontend**: Complete React 18 + TypeScript + Tailwind web application alongside an alternative standalone Python Streamlit kiosk application.  
- **Production PostgreSQL 16 + pgvector Database**: Dockerized database infrastructure with automated schema migrations and composite performance indexes.
