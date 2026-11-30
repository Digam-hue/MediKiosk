import requests

login = requests.post("http://localhost:8000/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"}).json()
headers = {"Authorization": f"Bearer {login['access_token']}"}
queue = requests.get("http://localhost:8000/api/v1/doctor/queue", headers=headers).json()
print("Active Doctor Queue Count:", len(queue))
for q in queue:
    print(f"  {q.get('visit_id')} | {q.get('patient_id')} | {q.get('patient_name')} | Status: {q.get('status')} | CC: {q.get('chief_complaint')}")
