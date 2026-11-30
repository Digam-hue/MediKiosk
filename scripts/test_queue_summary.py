import requests

res = requests.post("http://localhost:8000/api/v1/auth/login", json={"username": "doctor1", "password": "doctor123"})
print("Login status:", res.status_code)
token = res.json().get("access_token")
headers = {"Authorization": f"Bearer {token}"}

res_queue = requests.get("http://localhost:8000/api/v1/doctor/queue", headers=headers)
print("Queue status:", res_queue.status_code)
queue = res_queue.json()
print("Queue items count:", len(queue))
if queue:
    for q in queue[:3]:
        print("Queue item:", q)

res_summary = requests.get("http://localhost:8000/api/v1/doctor/patients/PAT-000001/summary", headers=headers)
print("Summary status:", res_summary.status_code)
print("Summary response:", res_summary.json())
