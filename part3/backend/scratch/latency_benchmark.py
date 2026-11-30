import time
import json
import statistics
import os
import sys

# Ensure backend root is on sys.path
_backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def time_request(name, func, runs=3):
    durations = []
    result = None
    for _ in range(runs):
        start = time.perf_counter()
        result = func()
        elapsed_ms = (time.perf_counter() - start) * 1000
        durations.append(elapsed_ms)
    median_ms = statistics.median(durations)
    min_ms = min(durations)
    max_ms = max(durations)
    print(f"{name:45s} : median={median_ms:7.2f} ms | min={min_ms:7.2f} ms | max={max_ms:7.2f} ms")
    return median_ms, result

print("=" * 80)
print("MEDIKIOSK REAL LATENCY BENCHMARK (PRE-OPTIMIZATION)")
print("=" * 80)

# 1. Health check
time_request("GET /health", lambda: client.get("/health"))

# 2. Patient Login
def test_login():
    return client.post("/api/v1/auth/login", json={"username": "patient1", "password": "patient123"})
_, login_res = time_request("POST /auth/login (Patient)", test_login)
patient_token = login_res.json()["access_token"]
pat_headers = {"Authorization": f"Bearer {patient_token}"}

# 3. Doctor Login
def test_doc_login():
    return client.post("/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"})
_, doc_login_res = time_request("POST /auth/login (Doctor)", test_doc_login)
doctor_token = doc_login_res.json()["access_token"]
doc_headers = {"Authorization": f"Bearer {doctor_token}"}

# 4. Patient Detail
time_request("GET /patients/PAT-000001", lambda: client.get("/api/v1/patients/PAT-000001", headers=pat_headers))

# 5. Patient Visits
time_request("GET /patients/PAT-000001/visits", lambda: client.get("/api/v1/patients/PAT-000001/visits", headers=pat_headers))

# 6. Patient Queue Status
time_request("GET /patients/PAT-000001/queue-status", lambda: client.get("/api/v1/patients/PAT-000001/queue-status", headers=pat_headers))

# 7. Patient Timeline
time_request("GET /patients/PAT-000001/timeline", lambda: client.get("/api/v1/patients/PAT-000001/timeline", headers=pat_headers))

# 8. Start Clinical Intake Session
time_request("POST /history/session/start", lambda: client.post("/api/v1/history/session/start", headers=pat_headers, json={
    "patient_id": "PAT-000001",
    "visit_id": "VIS-BENCH-001",
    "language": "te",
    "consultation_mode": "MODERN"
}))

# 9. Next Question Message Intake
time_request("POST /history/session/{vid}/message", lambda: client.post("/api/v1/history/session/VIS-BENCH-001/message", headers=pat_headers, json={
    "patient_message": "3 days",
    "target_field": "duration_days",
    "language": "te"
}))

# 10. AYUSH Session Start
time_request("POST /history/ayush/session/start", lambda: client.post("/api/v1/history/ayush/session/start", headers=pat_headers, json={
    "patient_id": "PAT-000001",
    "visit_id": "VIS-BENCH-AYUSH-001",
    "language": "te",
    "consultation_mode": "AYUSH",
    "ayush_system": "AYURVEDA"
}))

# 11. Doctor Queue Fetch
time_request("GET /doctor/queue", lambda: client.get("/api/v1/doctor/queue", headers=doc_headers))

# 12. Doctor Patient Summary
time_request("GET /doctor/patients/PAT-000001/summary", lambda: client.get("/api/v1/doctor/patients/PAT-000001/summary", headers=doc_headers))

# 13. Prescription Voice Dictate
time_request("POST /prescriptions/voice-dictate", lambda: client.post("/api/v1/prescriptions/voice-dictate", headers=doc_headers, json={
    "patient_id": "PAT-000001",
    "visit_id": "VIS-BENCH-001",
    "doctor_id": "DOC-101",
    "transcript": "Paracetamol 650mg TDS 3 days after food"
}))

# 14. Prescription Confirmation & PDF Rendering
def test_rx_confirm():
    create_res = client.post("/api/v1/prescriptions", headers=doc_headers, json={
        "patient_id": "PAT-000001",
        "visit_id": "VIS-BENCH-001",
        "doctor_id": "DOC-101",
        "items": [{"medicine_name": "Paracetamol", "dose": "650mg", "route": "Oral", "frequency": "TDS", "duration": "3 days", "instructions": "After food"}]
    })
    rx_id = create_res.json()["prescription_id"]
    return client.post(f"/api/v1/prescriptions/{rx_id}/confirm", headers=doc_headers, json={
        "items": [{"medicine_name": "Paracetamol", "dose": "650mg", "route": "Oral", "frequency": "TDS", "duration": "3 days", "instructions": "After food"}]
    })
time_request("POST /prescriptions/{id}/confirm (PDF)", test_rx_confirm)

# 15. FHIR Patient Export
time_request("GET /interop/fhir/patient/PAT-000001", lambda: client.get("/api/v1/interop/fhir/patient/PAT-000001", headers=pat_headers))

# 16. FHIR History Export
time_request("GET /interop/fhir/history/VIS-BENCH-001", lambda: client.get("/api/v1/interop/fhir/history/VIS-BENCH-001", headers=pat_headers))

# 17. Patient RAG Search
time_request("POST /patients/PAT-000001/query (RAG)", lambda: client.post("/api/v1/patients/PAT-000001/query", headers=pat_headers, json={
    "query": "What are my prescribed medications?"
}))

# 18. TTS Speech Synthesis (Cached vs Uncached)
time_request("POST /voice/tts (Uncached)", lambda: client.post("/api/v1/voice/tts", json={
    "text": "Hello, how are you feeling today?",
    "language": "en"
}), runs=1)

time_request("POST /voice/tts (Cached)", lambda: client.post("/api/v1/voice/tts", json={
    "text": "Hello, how are you feeling today?",
    "language": "en"
}), runs=3)

print("=" * 80)
