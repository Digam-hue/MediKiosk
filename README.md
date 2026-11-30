# MediKiosk

## Patient Records, Doctor Panel, RAG, Visit History & Integration Layer

MediKiosk is a multi-role hospital intake and clinical record management system. It brings patient registration, clinical history, medical document processing, doctor consultation, prescription workflows, and patient-specific AI-assisted retrieval into a unified platform.

The system integrates structured outputs from clinical intake and medical document processing into persistent patient records.

## Key Features

- **Multilingual Patient Intake:** Symptom capture supporting English, Telugu, and Hindi, with red-flag triage evaluation.
- **Medical Document Processing:** OCR-based extraction of structured information from laboratory reports and medical documents.
- **Patient-Specific RAG:** Retrieves relevant information from an individual patient's prescriptions, medical reports, clinical history, and other records.
- **Clinical Summarization:** Generates context-grounded summaries to help doctors review patient history.
- **Doctor Q&A:** Enables questions about an individual patient's stored medical information using retrieved context.
- **Prescription Workflow:** Converts doctor-provided dictation transcripts into structured prescription drafts, with physician review before confirmation and PDF generation.
- **Pharmacist Verification:** Review workflow for extracted prescription information.
- **Role-Based Interface:** Patient, Doctor, Pharmacist, and Staff workflows.
- **ABDM / FHIR Integration Layer:** Mock ABDM adapter and FHIR R4 resource converters.

## System Architecture

```text
                  STREAMLIT FRONTEND
                         |
        +----------------+----------------+
        |                |                |
     PATIENT           DOCTOR       PHARMACIST / STAFF
        |                |                |
        +----------------+----------------+
                         |
                   FASTAPI BACKEND
                         |
                    SERVICE LAYER
                         |
        +----------------+----------------+
        |                |                |
    RAG SERVICES    DOCUMENT SERVICES  PRESCRIPTION
        |                |                |
        +----------------+----------------+
                         |
                   POSTGRESQL
                 JSONB + pgvector
````

## **Technology Stack**

- **Frontend:** Streamlit
- **Backend:** FastAPI
- **Database:** PostgreSQL
- **Vector Storage:** pgvector
- **ORM:** SQLAlchemy
- **Migrations:** Alembic
- **Embeddings:** SentenceTransformers / Hugging Face
- **LLM:** Groq API
- **PDF Generation:** ReportLab
- **Testing:** Pytest
- **Containerization:** Docker Compose

## **Database Design**

The system uses PostgreSQL with relational tables for:

- Patients
- Visits
- Clinical histories
- Documents
- Prescriptions
- Prescription items
- Users
- Doctors
- Pharmacists
- Audit logs
- Embeddings

JSONB fields support flexible medical report structures.

## **Patient-Specific RAG Workflow**

1. Patient clinical records, prescriptions, and medical reports are collected.
2. Relevant information is processed and converted into embeddings.
3. Retrieved information is scoped to the relevant patient.
4. Relevant context is supplied to the LLM.
5. The system generates grounded summaries and answers to doctor queries.

The RAG workflow is intended to assist clinical record review, not replace professional medical judgment.

## **Prescription Workflow**

1. Doctor-provided dictation transcript is processed.
2. The LLM extracts structured medication information.
3. A prescription draft is generated.
4. The doctor reviews and confirms the draft.
5. A PDF prescription is generated.
6. Audit events record relevant workflow actions.

## **Quick Start**

### **Prerequisites**

- Python 3.10+
- PostgreSQL with pgvector
- Docker and Docker Compose (optional)
- Groq API key

### **1. Environment Setup**

```
cp .env.example .env
```

Update `.env` with your actual configuration and API keys.

### **2. Start PostgreSQL**

```
docker compose up -d postgres
```

### **3. Install Backend Dependencies**

```
pip install -r backend/requirements.txt
```

### **4. Run Database Migrations**

```
PYTHONPATH=backend alembic -c backend/alembic.ini upgrade head
```

### **5. Start FastAPI Backend**

```
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API documentation:

```
http://localhost:8000/docs
```

### **6. Start Streamlit Frontend**

Install frontend dependencies if required:

```
pip install -r frontend/requirements.txt
```

Run:

```
streamlit run frontend/app.py
```

### **Docker Deployment**

If the complete Docker configuration is available:

```
docker compose up --build
```

## **Testing**

Run the backend test suite:

```
pytest backend/tests -v
```

Run Part 1 tests:

```
PYTHONPATH=part1 pytest part1/tests -v
```

Run Part 2 tests:

```
PYTHONPATH=part2/backend pytest part2/backend/tests -v
```

## **Demo Accounts**

| Role       | Username   | Password     |
| ---------- | ---------- | ------------ |
| Patient    | `patient1` | `patient123` |
| Doctor     | `doctor1`  | `doctor123`  |
| Pharmacist | `pharm1`   | `pharm123`   |
| Staff      | `staff1`   | `staff123`   |

Use demo accounts only in a local development environment. Change or disable demo credentials before deployment.

## **Important Notes**

- Never commit `.env` or real API keys.
- Do not commit real patient records or confidential medical documents.
- The ABDM adapter is a mock integration layer, not a claim of live ABDM connectivity.
- AI-generated summaries are for clinical assistance and require professional review.

