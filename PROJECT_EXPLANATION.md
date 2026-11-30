# 🏥 MediKiosk (SIH26047) — Complete Project Guide

A simple, clear, and complete explanation of the MediKiosk Smart Hospital Intake & Clinical Intelligence System.

---

## 📌 1. What is the Problem? (Problem Statement)

In busy government and private hospitals:
1. **Long Waiting Lines**: Hundreds of patients wait for hours just to speak with the doctor for 2-3 minutes.
2. **Language Barrier**: Many rural patients speak regional languages (Telugu, Hindi, Odia) and struggle to explain their health problems in English.
3. **Lost Medical Papers**: Patients bring old physical lab reports, handwritten prescriptions, and bills in plastic bags that doctors don't have time to read.
4. **Doctor Burnout**: Doctors spend 70% of their time asking basic routine questions and writing down notes rather than treating patients.
5. **Missed Emergencies**: Serious patients (like severe chest pain or breathing issues) wait in the same queue as common cold patients because there is no automatic early triage.

---

## 💡 2. What is Our Solution? (What We Did)

We built **MediKiosk** — an AI-powered smart intake kiosk and hospital workspace:
1. **Voice AI Intake Kiosk**: Patients can talk naturally in their mother tongue (English, Telugu, Hindi, Odia). The AI asks dynamic clinical questions and converts speech to structured medical facts.
2. **Instant Emergency Triage**: Detects dangerous symptoms immediately (RED flag) and alerts hospital staff for priority care.
3. **Medical Document OCR Scanner**: Patients upload or scan old lab reports and prescriptions. The AI extracts test values, spots abnormal results, and adds them to the patient's record.
4. **Doctor Clinical Copilot**: Gives doctors an instant 10-second summary (SBAR/SOAP format) of the patient, lab trends over time, AI voice prescription dictation, and medical record search (RAG).
5. **Digital Pharmacy & Staff Queue**: Pharmacists verify extracted medicines before dispensing, and staff manage OPD queues with automated patient registration.

---

## 🛠️ 3. Tech Stack Used

| Layer | Technologies Used | What It Does |
|---|---|---|
| **Frontend UI** | **React 18 + TypeScript + Vite + Tailwind CSS** | Ultra-fast, modern web app for Patient, Doctor, Pharmacist, and Staff |
| **Kiosk Dashboard** | **Streamlit + Python** | Alternative touch-screen kiosk interface |
| **Backend API** | **FastAPI (Python 3.11) + Uvicorn** | High-speed REST API handling auth, clinical engines, OCR, and AI |
| **Database & Vector DB** | **Neon Cloud PostgreSQL + pgvector** | Stores patient records, visits, prescriptions, and vector embeddings |
| **LLM & Generative AI** | **Groq API (Llama-3.3-70b / GPT-OSS)** | Clinical history taking, doctor summaries, prescription parsing, and RAG |
| **Speech & Voice AI** | **Web Speech API + Microsoft Edge Neural TTS** | Live voice streaming and real human-sounding Indian regional audio |
| **OCR & Vision** | **EasyOCR + Tesseract OCR + PyMuPDF** | Reads printed & handwritten prescriptions and lab reports |
| **Embeddings & Search** | **BGE Embeddings (BAAI) + Cosine Distance** | Patient-isolated RAG search across medical records |

---

## 👥 4. Role-by-Role: What Everyone Does

```
┌──────────────┐      ┌──────────────┐      ┌───────────────┐      ┌────────────────┐
│   PATIENT    │ ───► │  STAFF / OPD │ ───► │    DOCTOR     │ ───► │   PHARMACIST   │
│ Talks to AI  │      │ Queue Triage │      │ Review & Dict │      │ Dispense Meds  │
└──────────────┘      └──────────────┘      └───────────────┘      └────────────────┘
```

---

### 🩺 A. What the Patient Does:

1. **Chooses Language & Mode**:
   - Selects English, Telugu (తెలుగు), Hindi (हिन्दी), or Odia (ଓଡ଼ିଆ).
   - Selects Voice AI (talking to microphone) or Touch/Text.
2. **Answers AI Health Questions**:
   - The AI asks: *"What brings you to the hospital today?"*
   - Patient talks naturally. If they say *"I have chest pain"*, the AI dynamically asks relevant follow-up questions:
     - How many days? (Quick duration chips)
     - How severe is the pain on a scale of 0 to 10? (Interactive severity scale)
     - Does the pain spread to the left arm?
     - Do you have sweating or breathlessness?
3. **Uploads Old Medical Documents**:
   - Uploads blood test reports, urine reports, discharge papers, or old prescriptions.
   - The AI scans the document and highlights high/low abnormal values.
4. **Asks Questions to Health Records (AI Chat)**:
   - Patient can ask: *"What were my blood sugar levels last time?"* or *"What medicines did the doctor give me?"*
5. **Downloads Prescriptions**:
   - Views past visit history and downloads official signed PDF prescriptions.

---

### 👨‍⚕️ B. What the Doctor Does:

1. **Views Live Outpatient Queue**:
   - Sees waiting patients sorted by priority (`RED EMERGENCY` or `ROUTINE`).
   - One-click switches between patients.
2. **Reads 10-Second Groq AI Clinical Briefing**:
   - No need to read messy papers. The AI provides a clean structured summary:
     - **Chief Complaint** (Why the patient came)
     - **HPI** (History of Present Illness: duration, severity, triggers)
     - **Past Medical & Surgical History**
     - **Current Medications**
     - **⚠️ Red Drug Allergy Warning Cards** (Prevents dangerous drug reactions)
     - **EMR Citations**
3. **Searches Patient Records (RAG Search)**:
   - Doctor types: *"Does this patient take Beta-blockers?"*
   - Vector search instantly retrieves the exact past record and answers with citations.
4. **Reviews Diagnostic Reports & Key Findings**:
   - Automatic red box highlights all out-of-range lab parameters (e.g. Hemoglobin low at 8.2 g/dL).
   - One-click button to download or inspect the original lab PDF.
5. **Inspects Longitudinal Biomarker Trend Charts**:
   - Selects parameters like Hemoglobin, Fasting Glucose, or Creatinine.
   - Views baseline vs latest value, delta change, and reference ranges.
6. **Dictates Prescriptions with Voice AI**:
   - Doctor speaks into mic: *"Paracetamol 650mg twice daily for 3 days after food. Amoxicillin 500mg thrice daily for 5 days."*
   - Groq AI converts speech into a clean table with medication, dose, frequency, duration, and instructions.
   - Doctor edits any rows if needed, clicks **Finalize**, and an official signed PDF is generated and sent to the pharmacy.
7. **Marks Consultation Complete**:
   - Discharges the patient and moves to the next person in queue.

---

### 💊 C. What the Pharmacist Does:

1. **Monitors Dispensation Queue**:
   - Sees prescriptions waiting for verification.
2. **Verifies OCR Prescriptions**:
   - Compares raw OCR text from scanned prescriptions with structured medicine items.
3. **Confirms or Rejects**:
   - Clicks **Confirm & Verify Dispensation** with digital audit timestamp.
   - Gives the correct medicine packets to the patient.

---

### 🏥 D. What the Hospital Staff Does:

1. **Registers New Walk-in Patients**:
   - Enters full name, phone number, gender, and preferred language.
   - System automatically generates a sequential Patient ID (e.g., `PAT-000002`).
2. **Monitors OPD Queue & Triage Status**:
   - Identifies emergency cases highlighted in RED.
   - Completes visits or clears queue as patients leave.

---

## 🧠 5. How the Core Technical Systems Work

### 1. 🎙️ Continuous Voice AI & Neural Regional TTS
- **Speech-to-Text**: Uses continuous Web Speech recognition with an auto-restart loop and buffer accumulator so patients can speak for 5+ minutes without earlier sentences disappearing.
- **Text-to-Speech**: Uses Microsoft Edge Neural voice synthesis (`/voice/tts`) configured with Indian regional neural voices (`te-IN-ShrutiNeural` for Telugu, `hi-IN-SwaraNeural` for Hindi, `en-IN-NeerjaNeural` for English).

### 2. ⚡ Adaptive Clinical Question Engine
- Configured with clinical YAML decision trees (`part1/config/symptoms/`).
- Matches chief complaints (e.g. Chest Pain, Fever, Abdominal Pain, Cough, Headache, Diarrhea) and asks the top missing required questions first.
- If red flag criteria are met (e.g. Chest pain + Breathlessness + Sweating), it immediately sets `Triage = RED` and alerts nursing staff.

### 3. 📄 Document OCR & Biomarker Extraction
- Scans uploaded PDFs/images using **EasyOCR / Tesseract**.
- Extracts key-value lab test pairs (Test Name, Numeric Value, Unit, Reference Range).
- Flags values outside normal clinical ranges (`HIGH`, `LOW`, `CRITICAL`).

### 4. 🔍 Patient-Isolated RAG Vector Search
- Chunks all past clinical notes, OCR reports, and visit records.
- Converts text into vector embeddings using `BAAI/bge-small-en-v1.5`.
- Stores vectors in PostgreSQL with `pgvector`.
- When a doctor or patient asks a question, it queries **only that specific patient's vectors** (preventing data leakage) and synthesizes an answer via Groq LLM.

---

## 🚀 6. How to Run the Project

### One-Click Start (PowerShell):
```powershell
.\run_medikiosk.ps1
```

### URLs:
- **React Frontend**: [http://localhost:5173](http://localhost:5173)
- **FastAPI Backend**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Streamlit Kiosk UI**: [http://localhost:8501](http://localhost:8501)

### Demo Login Accounts:
- **Patient**: `patient1` / `patient123`
- **Doctor**: `doctor1` / `doctor123`
- **Pharmacist**: `pharm1` / `pharm123`
- **Staff**: `staff1` / `staff123`
