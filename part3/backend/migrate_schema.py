"""
MediKiosk DB Migration Script
Applies missing columns and creates missing tables for the new Doctor Routing feature.
Safe to run multiple times (idempotent ALTER IF NOT EXISTS).
"""
import os
import sys

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
except Exception:
    pass

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if not DATABASE_URL:
    print("[ERROR] DATABASE_URL not set.")
    sys.exit(1)

import sqlalchemy
from sqlalchemy import text

engine = sqlalchemy.create_engine(DATABASE_URL, pool_pre_ping=True)

MIGRATIONS = [
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS specialization VARCHAR(100)",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS hospital_id VARCHAR(50)",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS room_number VARCHAR(50)",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS floor_number VARCHAR(50)",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS availability_status VARCHAR(50) DEFAULT 'AVAILABLE'",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS consultation_days VARCHAR(100) DEFAULT 'Mon-Sat'",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS consultation_time VARCHAR(100) DEFAULT '09:00 AM - 05:00 PM'",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE",
    "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT NOW()",
    "ALTER TABLE visits ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT 'NORMAL'",
    "ALTER TABLE visits ADD COLUMN IF NOT EXISTS department VARCHAR(100) DEFAULT 'General Medicine'",
    "CREATE INDEX IF NOT EXISTS idx_doctors_hospital_id ON doctors(hospital_id)",
    """
    CREATE TABLE IF NOT EXISTS hospitals (
        id SERIAL PRIMARY KEY,
        hospital_id VARCHAR(50) UNIQUE NOT NULL,
        hospital_name VARCHAR(200) NOT NULL,
        address VARCHAR(255),
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS symptom_specialization_rules (
        id SERIAL PRIMARY KEY,
        rule_id VARCHAR(50) UNIQUE NOT NULL,
        symptom_category VARCHAR(100) NOT NULL,
        keywords_or_conditions JSONB NOT NULL DEFAULT '[]',
        recommended_specialization VARCHAR(100) NOT NULL,
        recommended_department VARCHAR(100) NOT NULL,
        priority INTEGER DEFAULT 1,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS visit_doctor_recommendations (
        id SERIAL PRIMARY KEY,
        recommendation_id VARCHAR(50) UNIQUE NOT NULL,
        visit_id VARCHAR(50) NOT NULL REFERENCES visits(visit_id) ON DELETE CASCADE,
        hospital_id VARCHAR(50) REFERENCES hospitals(hospital_id),
        specialization VARCHAR(100) NOT NULL,
        department VARCHAR(100) NOT NULL,
        doctor_id VARCHAR(50) REFERENCES doctors(doctor_id),
        room_number VARCHAR(50),
        floor_number VARCHAR(50),
        reason TEXT NOT NULL,
        triage_alert VARCHAR(50),
        recommendation_status VARCHAR(50) DEFAULT 'SUGGESTED',
        created_at TIMESTAMP DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_rec_visit ON visit_doctor_recommendations(visit_id)",
    "CREATE INDEX IF NOT EXISTS idx_rules_category ON symptom_specialization_rules(symptom_category, is_active)",
]

def run_migrations():
    print("=" * 60)
    print("  MediKiosk Schema Migration")
    print("=" * 60)
    with engine.connect() as conn:
        for sql in MIGRATIONS:
            sql_preview = sql.strip()[:80].replace('\n', ' ')
            try:
                conn.execute(text(sql))
                conn.commit()
                print("[OK]   " + sql_preview)
            except Exception as e:
                print("[WARN] " + sql_preview)
                print("       -> " + str(e)[:120])
                conn.rollback()

        result = conn.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name='doctors' ORDER BY ordinal_position"
        ))
        cols = [r[0] for r in result.fetchall()]
        print("\n  doctors columns: " + str(cols))

        result2 = conn.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name"
        ))
        tables = [r[0] for r in result2.fetchall()]
        print("  tables: " + str(tables))

    print("\n  [DONE] Migration complete.")

if __name__ == "__main__":
    run_migrations()
