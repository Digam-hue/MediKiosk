"""
Quick patch: add created_at to doctors table and any other missing columns.
"""
import os
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
except Exception:
    pass

DATABASE_URL = os.environ.get("DATABASE_URL", "")
import sqlalchemy
from sqlalchemy import text

engine = sqlalchemy.create_engine(DATABASE_URL, pool_pre_ping=True)

PATCHES = [
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT NOW()",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS patient_id VARCHAR(50)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS doctor_id VARCHAR(50)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pharmacist_id VARCHAR(50)",
]

with engine.connect() as conn:
    for sql in PATCHES:
        try:
            conn.execute(text(sql))
            conn.commit()
            print("[OK] " + sql[:80])
        except Exception as e:
            conn.rollback()
            print("[SKIP] " + str(e)[:80])

    result = conn.execute(text(
        "SELECT column_name FROM information_schema.columns WHERE table_name='doctors' ORDER BY ordinal_position"
    ))
    print("doctors columns:", [r[0] for r in result.fetchall()])

print("Patch done.")
