import os, sys
sys.path.insert(0, 'part3/backend')
os.chdir('part3/backend')
from dotenv import load_dotenv
load_dotenv('../../.env')
from app.database import SessionLocal
from app import crud
db = SessionLocal()
crud.seed_default_users(db)
print('Seeding complete')

import requests
tests = [
    ('dr_anil',   'doctor123'),
    ('dr_priya',  'doctor123'),
    ('dr_arjun',  'doctor123'),
    ('dr_suresh', 'doctor123'),
    ('dr_rajesh', 'doctor123'),
    ('patient_derma', 'patient123'),
    ('patient_ortho', 'patient123'),
    ('patient_cardio', 'patient123'),
    ('patient_ayush', 'patient123'),
]
for u, p in tests:
    r = requests.post('http://localhost:8000/api/v1/auth/login', json={'username': u, 'password': p})
    if r.status_code == 200:
        d = r.json()
        print('  OK ', u, '->', d.get('full_name'), '| role:', d.get('role'), '| doctor_id:', d.get('doctor_id'))
    else:
        print('  FAIL', u, '->', r.status_code, r.text[:80])
