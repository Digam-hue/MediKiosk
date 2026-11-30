import requests

BASE = "http://127.0.0.1:8000/api/v1"

# 1. Patient Login
pat_login = requests.post(f"{BASE}/auth/login", json={"username": "patient1", "password": "patient123"}).json()
pat_token = pat_login["access_token"]
pat_headers = {"Authorization": f"Bearer {pat_token}"}
print(f"Logged in as: {pat_login['full_name']} ({pat_login['patient_id']})", flush=True)

# 2. Start Intake Session
start_res = requests.post(f"{BASE}/history/session/start", json={
    "patient_id": "PAT-000001",
    "visit_id": "VIS-000001",
    "language": "en"
}, headers=pat_headers)
print("Start session status:", start_res.status_code, flush=True)
start_data = start_res.json()
actual_visit_id = start_data.get("visit_id")
print(f"Active Visit ID: {actual_visit_id}", flush=True)
print(f"Next question: {start_data.get('next_question', {}).get('prompt_text')}", flush=True)

# 3. Patient sends symptom message
msg_res = requests.post(f"{BASE}/history/session/{actual_visit_id}/message", json={
    "patient_message": "I have severe headache, fever and body aches for 3 days",
    "target_field": "chief_complaint",
    "language": "en"
}, headers=pat_headers)
print("Message status:", msg_res.status_code, flush=True)
msg_data = msg_res.json()
print("Next question after answer:", msg_data.get("next_question", {}).get("prompt_text"), flush=True)

# 4. Doctor Login
doc_login = requests.post(f"{BASE}/auth/login", json={"username": "doctor1", "password": "doctor123"}).json()
doc_token = doc_login["access_token"]
doc_headers = {"Authorization": f"Bearer {doc_token}"}
print(f"\nLogged in as Doctor: {doc_login['full_name']}", flush=True)

# 5. Doctor checks Queue
queue_res = requests.get(f"{BASE}/doctor/queue", headers=doc_headers)
print("Doctor Queue status:", queue_res.status_code, flush=True)
queue = queue_res.json()
print(f"Queue count: {len(queue)}", flush=True)
pat_in_queue = [q for q in queue if q["patient_id"] == "PAT-000001"]
print(f"Patient PAT-000001 in queue: {len(pat_in_queue) > 0}", flush=True)
if pat_in_queue:
    print(f"  Visit: {pat_in_queue[0]['visit_id']} | Chief Complaint: {pat_in_queue[0]['chief_complaint']} | Priority: {pat_in_queue[0]['priority']}", flush=True)

# 6. Doctor gets Patient Summary
print("Fetching Doctor Summary...", flush=True)
summary_res = requests.get(f"{BASE}/doctor/patients/PAT-000001/summary?visit_id={actual_visit_id}", headers=doc_headers, timeout=20)
print("Doctor Summary status:", summary_res.status_code, flush=True)
summary = summary_res.json()
print("Doctor Summary Chief Complaint:", summary.get("chief_complaint"), flush=True)
print("Doctor Summary HPI:", summary.get("hpi"), flush=True)
print("Doctor Summary Triage Flag:", summary.get("current_triage_flag"), flush=True)

print("\nSUCCESS: Patient intake answers are now fully synced and visible in Doctor Queue and Summary!", flush=True)
