import requests

login = requests.post('http://localhost:8000/api/v1/auth/login', json={'username': 'patient1', 'password': 'patient123'})
token = login.json().get('access_token', '')
headers = {'Authorization': 'Bearer ' + token}
print('[1] Login OK')

hosps = requests.get('http://localhost:8000/api/v1/recommendations/hospitals', headers=headers)
print('[2] Hospitals:', hosps.status_code,
      hosps.json()[0]['hospital_name'] if hosps.status_code == 200 and hosps.json() else hosps.text[:80])

docs_resp = requests.get('http://localhost:8000/api/v1/recommendations/doctors', headers=headers)
print('[3] Doctors:', docs_resp.status_code,
      f'{len(docs_resp.json())} doctors listed' if docs_resp.status_code == 200 else docs_resp.text[:80])
if docs_resp.status_code == 200:
    for d in docs_resp.json()[:4]:
        print(f'    {d["name"]} | {d["department"]} | Room {d["room_number"]}')

rec = requests.get('http://localhost:8000/api/v1/recommendations/visit/VIS-BENCH-AYUSH-001', headers=headers)
print('[4] AYUSH Recommendation:', rec.status_code)
if rec.status_code == 200:
    d = rec.json()
    print(f'    Dept: {d["recommended_department"]} | Doctor: {d["doctor_name"]} | Room: {d["room_number"]}')
    print(f'    Reason: {d["reason"][:80]}')
else:
    print('    Error:', rec.text[:200])

eval_r = requests.post('http://localhost:8000/api/v1/recommendations/evaluate', headers=headers, json={
    'chief_complaint': 'knee pain and joint swelling',
    'hpi': 'pain in both knees for 2 weeks',
    'symptoms': ['joint pain', 'stiffness'],
    'consultation_mode': 'MODERN',
    'triage_flag': 'NORMAL'
})
print('[5] Symptom Eval (Orthopedic):', eval_r.status_code)
if eval_r.status_code == 200:
    d = eval_r.json()
    print(f'    Dept: {d["recommended_department"]} | Doctor: {d["doctor_name"]}')
