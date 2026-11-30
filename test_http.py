import requests

BASE = "http://localhost:8000/api/v1"

doctors = [
    ('dr_anil',   'doctor123'),
    ('dr_priya',  'doctor123'),
    ('dr_arjun',  'doctor123'),
    ('dr_kavya',  'doctor123'),
    ('dr_meena',  'doctor123'),
    ('dr_ravi',   'doctor123'),
    ('dr_suresh', 'doctor123'),
    ('dr_rajesh', 'doctor123'),
    ('doctor1',   'doctor123'),
]
patients = [
    ('patient_derma', 'patient123'),
    ('patient_ortho', 'patient123'),
    ('patient_cardio','patient123'),
    ('patient_ayush', 'patient123'),
    ('patient1',      'patient123'),
]

print("=== DOCTOR LOGIN TESTS ===")
for u, p in doctors:
    r = requests.post(f"{BASE}/auth/login", json={"username": u, "password": p})
    if r.status_code == 200:
        d = r.json()
        print(f"  [OK]  {u:15} -> {d.get('full_name'):25} role={d.get('role')} doc_id={d.get('doctor_id')}")
    else:
        print(f"  [FAIL] {u:15} -> HTTP {r.status_code}: {r.text[:100]}")

print("\n=== PATIENT LOGIN TESTS ===")
for u, p in patients:
    r = requests.post(f"{BASE}/auth/login", json={"username": u, "password": p})
    if r.status_code == 200:
        d = r.json()
        print(f"  [OK]  {u:20} -> {d.get('full_name'):25} id={d.get('patient_id')}")
    else:
        print(f"  [FAIL] {u:20} -> HTTP {r.status_code}: {r.text[:100]}")

print("\n=== QUEUE ISOLATION TEST ===")
# Login as dr_anil and get queue
r = requests.post(f"{BASE}/auth/login", json={"username": "dr_anil", "password": "doctor123"})
if r.status_code == 200:
    token = r.json().get("access_token")
    hdr = {"Authorization": f"Bearer {token}"}
    q = requests.get(f"{BASE}/doctor/queue", headers=hdr)
    if q.status_code == 200:
        items = q.json()
        print(f"  dr_anil queue: {len(items)} items")
        for item in items:
            print(f"    - {item.get('patient_name')} | {item.get('department')} | visit={item.get('visit_id')}")
    else:
        print(f"  Queue request failed: {q.status_code} {q.text[:80]}")
