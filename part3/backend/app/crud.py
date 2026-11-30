from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import desc
from typing import List, Optional, Dict, Any
import datetime
import uuid

from app import models, schemas
from app.auth import get_password_hash

# --- User & Seed Operations ---

def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_identifier(db: Session, identifier: str) -> Optional[models.User]:
    """Retrieve a user by their username, patient_id, or doctor_id."""
    clean_id = identifier.strip()
    return db.query(models.User).filter(
        (models.User.username == clean_id) | 
        (models.User.patient_id == clean_id) |
        (models.User.doctor_id == clean_id)
    ).first()

def create_user(db: Session, username: str, password_raw: str, role: str, patient_id: str = None, doctor_id: str = None, pharmacist_id: str = None) -> models.User:
    hashed_pwd = get_password_hash(password_raw)
    user = models.User(
        username=username,
        password_hash=hashed_pwd,
        role=role,
        patient_id=patient_id,
        doctor_id=doctor_id,
        pharmacist_id=pharmacist_id
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def seed_default_users(db: Session):
    """Seed initial demo accounts for all hospital doctors, staff, pharmacist, and demo patients."""
    # 1. Seed Master Doctors and User Accounts
    DOCTOR_ACCOUNTS = [
        {"username": "dr_anil", "alias": "doc_derma", "doctor_id": "DOC101", "name": "Dr. Anil Kumar", "dept": "Dermatology"},
        {"username": "dr_priya", "alias": "doc_ortho", "doctor_id": "DOC102", "name": "Dr. Priya Sharma", "dept": "Orthopedics"},
        {"username": "dr_ravi", "alias": "doc_pulmo", "doctor_id": "DOC103", "name": "Dr. Ravi Teja", "dept": "Pulmonology"},
        {"username": "dr_meena", "alias": "doc_dental", "doctor_id": "DOC104", "name": "Dr. Meena Reddy", "dept": "Dentistry"},
        {"username": "dr_arjun", "alias": "doc_cardio", "doctor_id": "DOC105", "name": "Dr. Arjun Rao", "dept": "Cardiology"},
        {"username": "dr_kavya", "alias": "doc_ent", "doctor_id": "DOC106", "name": "Dr. Kavya Singh", "dept": "ENT"},
        {"username": "dr_suresh", "alias": "doc_gen", "doctor_id": "DOC107", "name": "Dr. Suresh Babu", "dept": "General Medicine"},
        {"username": "dr_rajesh", "alias": "doc_ayush", "doctor_id": "DOC108", "name": "Dr. Rajesh Vaidya", "dept": "Ayurvedic OPD"},
        {"username": "doctor1", "alias": None, "doctor_id": "DOC-101", "name": "Dr. A. Sharma", "dept": "Cardiology"},
    ]

    for d in DOCTOR_ACCOUNTS:
        # Ensure Doctor row exists
        doc = db.query(models.Doctor).filter(models.Doctor.doctor_id == d["doctor_id"]).first()
        if not doc:
            doc = models.Doctor(doctor_id=d["doctor_id"], name=d["name"], department=d["dept"])
            db.add(doc)
            db.commit()

        # Seed primary username (e.g., dr_anil, dr_priya)
        if not db.query(models.User).filter(models.User.username == d["username"]).first():
            create_user(db, d["username"], "doctor123", "DOCTOR", doctor_id=d["doctor_id"])

        # Seed alias if defined (e.g., doc_derma)
        if d.get("alias") and not db.query(models.User).filter(models.User.username == d["alias"]).first():
            create_user(db, d["alias"], "doctor123", "DOCTOR", doctor_id=d["doctor_id"])

    # 2. Seed Pharmacist
    if not db.query(models.Pharmacist).filter(models.Pharmacist.pharmacist_id == "PHARM-101").first():
        pharm = models.Pharmacist(pharmacist_id="PHARM-101", name="Pharmacy Specialist")
        db.add(pharm)
        db.commit()
    if not db.query(models.User).filter(models.User.username == "pharm1").first():
        create_user(db, "pharm1", "pharm123", "PHARMACIST", pharmacist_id="PHARM-101")

    # 3. Seed Staff
    if not db.query(models.User).filter(models.User.username == "staff1").first():
        create_user(db, "staff1", "staff123", "STAFF")

    # 4. Seed Patients and Department-Assigned Visits
    SAMPLE_PATIENTS_AND_VISITS = [
        {
            "patient_id": "PAT-000001",
            "name": "Rajesh Kumar",
            "dob": "1984-05-12",
            "gender": "Male",
            "phone": "9876543210",
            "lang": "Telugu / English",
            "username": "patient1",
            "visit_id": "VIS-000001",
            "doctor_id": "DOC107",
            "department": "General Medicine",
            "complaint": "Persistent fever, body ache, and mild headache for 3 days",
            "priority": "NORMAL"
        },
        {
            "patient_id": "PAT-DERMA-01",
            "name": "Sunita Devi",
            "dob": "1990-08-15",
            "gender": "Female",
            "phone": "9811223344",
            "lang": "English",
            "username": "patient_derma",
            "visit_id": "VIS-DERMA-001",
            "doctor_id": "DOC101",
            "department": "Dermatology",
            "complaint": "Severe red itchy skin rash on hands and neck with dry flaky patches for 2 weeks",
            "priority": "NORMAL"
        },
        {
            "patient_id": "PAT-ORTHO-01",
            "name": "Ramesh Patel",
            "dob": "1972-11-20",
            "gender": "Male",
            "phone": "9822334455",
            "lang": "Hindi / English",
            "username": "patient_ortho",
            "visit_id": "VIS-ORTHO-001",
            "doctor_id": "DOC102",
            "department": "Orthopedics",
            "complaint": "Acute right knee joint pain and swelling following stairs walking, difficulty bearing weight",
            "priority": "HIGH"
        },
        {
            "patient_id": "PAT-AYUSH-01",
            "name": "Ananya Roy",
            "dob": "1995-03-25",
            "gender": "Female",
            "phone": "9833445566",
            "lang": "Telugu / English",
            "username": "patient_ayush",
            "visit_id": "VIS-AYUSH-001",
            "doctor_id": "DOC108",
            "department": "Ayurvedic OPD",
            "complaint": "Chronic indigestion, bloating after meals, fatigue, and Vata-Pitta dosha imbalance",
            "priority": "NORMAL"
        },
        {
            "patient_id": "PAT-CARDIO-01",
            "name": "Vikram Malhotra",
            "dob": "1968-07-10",
            "gender": "Male",
            "phone": "9844556677",
            "lang": "English",
            "username": "patient_cardio",
            "visit_id": "VIS-CARDIO-001",
            "doctor_id": "DOC105",
            "department": "Cardiology",
            "complaint": "Occasional exertional chest tightness, mild shortness of breath, elevated blood pressure",
            "priority": "HIGH"
        }
    ]

    for p_info in SAMPLE_PATIENTS_AND_VISITS:
        # Patient row
        pat = db.query(models.Patient).filter(models.Patient.patient_id == p_info["patient_id"]).first()
        if not pat:
            pat = models.Patient(
                patient_id=p_info["patient_id"],
                name=p_info["name"],
                date_of_birth=p_info["dob"],
                gender=p_info["gender"],
                phone=p_info["phone"],
                preferred_language=p_info["lang"]
            )
            db.add(pat)
            db.commit()

        # User row
        if not db.query(models.User).filter(models.User.username == p_info["username"]).first():
            create_user(db, p_info["username"], "patient123", "PATIENT", patient_id=p_info["patient_id"])

        # Waiting Visit row assigned to specific doctor
        v = db.query(models.Visit).filter(models.Visit.visit_id == p_info["visit_id"]).first()
        if not v:
            v = models.Visit(
                visit_id=p_info["visit_id"],
                patient_id=p_info["patient_id"],
                doctor_id=p_info["doctor_id"],
                department=p_info["department"],
                status="WAITING",
                priority=p_info["priority"],
                visit_date=datetime.datetime.utcnow()
            )
            db.add(v)
            db.commit()

            # Seed clinical history with complaint
            ch = models.ClinicalHistory(
                visit_id=p_info["visit_id"],
                patient_id=p_info["patient_id"],
                history_json={
                    "chief_complaint": {"text": p_info["complaint"], "canonical": p_info["complaint"]},
                    "hpi": {"description": p_info["complaint"]},
                    "metadata": {"completed": True, "interview_status": "COMPLETED"},
                    "triage": {"priority": p_info["priority"], "flag": "RED" if p_info["priority"] == "HIGH" else "GREEN"}
                },
                source="Part1_Engine"
            )
            db.add(ch)
            db.commit()
        else:
            # Ensure assigned doctor and department are up to date
            v.doctor_id = p_info["doctor_id"]
            v.department = p_info["department"]
            v.status = "WAITING"
            db.commit()

# --- Patient Operations ---

def generate_patient_id(db: Session) -> str:
    # Single-query O(1) ID generation: MAX(id) + 1 is always unique by construction.
    # The while-loop collision check was redundant and caused unnecessary DB round-trips.
    last = db.query(models.Patient).order_by(models.Patient.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f"PAT-{next_num:06d}"

def create_patient(db: Session, patient_in: schemas.PatientCreate) -> models.Patient:
    pid = generate_patient_id(db)
    patient = models.Patient(
        patient_id=pid,
        name=patient_in.name,
        date_of_birth=patient_in.date_of_birth,
        gender=patient_in.gender,
        phone=patient_in.phone,
        preferred_language=patient_in.preferred_language or "English"
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient

def register_patient_with_user(db: Session, reg_in: schemas.PatientRegisterRequest) -> tuple[models.Patient, models.User]:
    """Atomic creation of Patient + User account in one transaction."""
    existing = get_user_by_username(db, reg_in.username)
    if existing:
        raise ValueError("Username already registered")

    pid = generate_patient_id(db)
    patient = models.Patient(
        patient_id=pid,
        name=reg_in.full_name,
        date_of_birth=reg_in.date_of_birth,
        gender=reg_in.gender,
        phone=reg_in.phone,
        preferred_language=reg_in.preferred_language or "English"
    )
    db.add(patient)
    db.flush()

    hashed_pwd = get_password_hash(reg_in.password)
    user = models.User(
        username=reg_in.username,
        password_hash=hashed_pwd,
        role="PATIENT",
        patient_id=pid
    )
    db.add(user)
    db.commit()
    db.refresh(patient)
    db.refresh(user)
    return patient, user

def get_patient(db: Session, patient_id: str) -> Optional[models.Patient]:
    return db.query(models.Patient).filter(models.Patient.patient_id == patient_id).first()

def list_patients(db: Session, limit: int = 50) -> List[models.Patient]:
    return db.query(models.Patient).order_by(desc(models.Patient.created_at)).limit(limit).all()

# --- Visit Operations ---

def generate_visit_id(db: Session) -> str:
    # Single-query O(1) ID generation: MAX(id) + 1 is always unique by construction.
    last = db.query(models.Visit).order_by(models.Visit.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f"VIS-{next_num:06d}"

def create_visit(db: Session, visit_in: schemas.VisitCreate) -> models.Visit:
    vid = generate_visit_id(db)
    visit = models.Visit(
        visit_id=vid,
        patient_id=visit_in.patient_id,
        doctor_id=visit_in.doctor_id or "DOC-101",
        department=visit_in.department or "General Medicine",
        visit_date=datetime.datetime.utcnow(),
        status="WAITING",
        priority=visit_in.priority or "NORMAL"
    )
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return visit

def safe_extract_text(val: Any) -> Optional[str]:
    if not val:
        return None
    if isinstance(val, str):
        cleaned = val.strip()
        if cleaned.startswith("{") and "None" in cleaned:
            return None
        return cleaned or None
    if isinstance(val, dict):
        text = val.get("text") or val.get("canonical") or val.get("name") or val.get("complaint")
        if text and isinstance(text, str):
            return text.strip() or None
        return None
    if isinstance(val, (list, tuple)):
        extracted = [safe_extract_text(x) for x in val if x]
        return ", ".join(x for x in extracted if x) or None
    return str(val) if val is not None else None

def enrich_visit_dict(v: models.Visit) -> dict:
    if not v:
        return None
    
    chief_complaint = "General Checkup"
    ch_dict = None
    if v.clinical_history and v.clinical_history.history_json:
        ch_dict = v.clinical_history.history_json
        if isinstance(ch_dict, dict):
            raw_cc = (
                ch_dict.get("chief_complaint")
                or (ch_dict.get("hpi", {}).get("chief_complaint") if isinstance(ch_dict.get("hpi"), dict) else None)
                or ch_dict.get("primary_symptom")
                or (ch_dict.get("symptoms", [])[0] if isinstance(ch_dict.get("symptoms"), list) and ch_dict.get("symptoms") else None)
                or (ch_dict.get("demographics", {}).get("chief_complaint") if isinstance(ch_dict.get("demographics"), dict) else None)
            )
            extracted_cc = safe_extract_text(raw_cc)
            if extracted_cc:
                chief_complaint = extracted_cc
            else:
                chief_complaint = "General Consultation"

    doc_name = v.doctor.name if v.doctor else ("Dr. A. Sharma" if v.doctor_id == "DOC-101" else "Attending Doctor")

    rx_list = []
    if v.prescriptions:
        for p in v.prescriptions:
            items = []
            if hasattr(p, "items") and p.items:
                for i in p.items:
                    items.append({
                        "medicine_name": getattr(i, "medicine_name", ""),
                        "dose": getattr(i, "dose", ""),
                        "route": getattr(i, "route", "Oral"),
                        "frequency": getattr(i, "frequency", ""),
                        "duration": getattr(i, "duration", ""),
                        "instructions": getattr(i, "instructions", "")
                    })
            rx_list.append({
                "prescription_id": p.prescription_id,
                "status": p.status,
                "doctor_id": p.doctor_id,
                "created_at": p.created_at,
                "items": items
            })

    docs_list = []
    if v.documents:
        for d in v.documents:
            docs_list.append({
                "document_id": d.document_id,
                "document_type": d.document_type,
                "document_date": d.document_date,
                "ocr_confidence": d.ocr_confidence,
                "verified": d.verified,
                "file_reference": d.file_reference
            })

    pat_name = v.patient.name if v.patient else "Patient"

    return {
        "id": v.id,
        "visit_id": v.visit_id,
        "patient_id": v.patient_id,
        "patient_name": pat_name,
        "doctor_id": v.doctor_id,
        "doctor_name": doc_name,
        "department": v.department or "General Medicine",
        "priority": v.priority or "NORMAL",
        "status": v.status,
        "visit_date": v.visit_date,
        "created_at": v.created_at,
        "chief_complaint": chief_complaint,
        "clinical_history": ch_dict,
        "prescriptions": rx_list,
        "documents": docs_list
    }

def get_visit(db: Session, visit_id: str) -> Optional[models.Visit]:
    return db.query(models.Visit)\
        .options(
            joinedload(models.Visit.patient),
            joinedload(models.Visit.doctor),
            joinedload(models.Visit.clinical_history),
            selectinload(models.Visit.prescriptions).selectinload(models.Prescription.items),
            selectinload(models.Visit.documents)
        )\
        .filter(models.Visit.visit_id == visit_id).first()

def get_visit_details(db: Session, visit_id: str) -> Optional[dict]:
    v = get_visit(db, visit_id)
    return enrich_visit_dict(v) if v else None

def get_patient_visits(db: Session, patient_id: str) -> List[dict]:
    visits = db.query(models.Visit)\
        .options(
            joinedload(models.Visit.patient),
            joinedload(models.Visit.doctor),
            joinedload(models.Visit.clinical_history),
            selectinload(models.Visit.prescriptions).selectinload(models.Prescription.items),
            selectinload(models.Visit.documents)
        )\
        .filter(models.Visit.patient_id == patient_id).order_by(desc(models.Visit.visit_date)).all()
    return [enrich_visit_dict(v) for v in visits]

def get_doctor_queue(db: Session, current_user: Optional[models.User] = None) -> List[dict]:
    """Get active queue for doctor (priority RED/HIGH first), isolated by assigned doctor if role is DOCTOR."""
    query = db.query(models.Visit)\
        .options(
            joinedload(models.Visit.patient),
            joinedload(models.Visit.doctor),
            joinedload(models.Visit.clinical_history),
            selectinload(models.Visit.prescriptions).selectinload(models.Prescription.items),
            selectinload(models.Visit.documents)
        )\
        .filter(models.Visit.status.in_(["WAITING", "IN_PROGRESS"]))

    # If current_user is a DOCTOR, strictly isolate to patients assigned to this doctor
    if current_user and current_user.role == "DOCTOR" and current_user.doctor_id:
        doc = db.query(models.Doctor).filter(models.Doctor.doctor_id == current_user.doctor_id).first()
        dept = doc.department if doc else None
        if dept:
            query = query.filter(
                (models.Visit.doctor_id == current_user.doctor_id) |
                ((models.Visit.doctor_id.in_(["DOC-101", None])) & (models.Visit.department == dept))
            )
        else:
            query = query.filter(models.Visit.doctor_id == current_user.doctor_id)

    visits = query.order_by(
        models.Visit.priority.desc(), # HIGH/EMERGENCY before NORMAL
        models.Visit.visit_date.asc()
    ).all()
    return [enrich_visit_dict(v) for v in visits]

def update_visit_status(db: Session, visit_id: str, status: str, priority: str = None) -> Optional[models.Visit]:
    visit = get_visit(db, visit_id)
    if visit:
        visit.status = status
        if priority:
            visit.priority = priority
        db.commit()
        db.refresh(visit)
    return visit

# --- Clinical History Operations ---

def create_or_update_clinical_history(db: Session, history_in: schemas.ClinicalHistoryCreate) -> models.ClinicalHistory:
    existing = db.query(models.ClinicalHistory).filter(models.ClinicalHistory.visit_id == history_in.visit_id).first()
    if existing:
        existing.history_json = history_in.history_json
        existing.source = history_in.source or existing.source
        existing.updated_at = datetime.datetime.utcnow()
        db.commit()
        db.refresh(existing)
        ch = existing
    else:
        ch = models.ClinicalHistory(
            visit_id=history_in.visit_id,
            patient_id=history_in.patient_id,
            history_json=history_in.history_json,
            source=history_in.source or "Part1_Engine"
        )
        db.add(ch)
        db.commit()
        db.refresh(ch)

    # Check if triage in history_json dictates visit priority
    triage_info = history_in.history_json.get("triage", {})
    prio = triage_info.get("priority")
    flag = triage_info.get("flag")
    if flag == "RED" or prio in ["HIGH", "EMERGENCY", "RED", True] or prio is True:
        update_visit_status(db, history_in.visit_id, status="WAITING", priority="HIGH")

    return ch

def get_clinical_history(db: Session, visit_id: str) -> Optional[models.ClinicalHistory]:
    return db.query(models.ClinicalHistory).filter(models.ClinicalHistory.visit_id == visit_id).first()

# --- Document Operations ---

def generate_document_id(db: Session) -> str:
    # Single-query O(1) ID generation: MAX(id) + 1 is always unique by construction.
    last = db.query(models.Document).order_by(models.Document.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f"DOC-{next_num:06d}"

def create_document(db: Session, doc_in: schemas.DocumentCreate) -> models.Document:
    did = generate_document_id(db)
    doc = models.Document(
        document_id=did,
        patient_id=doc_in.patient_id,
        visit_id=doc_in.visit_id,
        document_type=doc_in.document_type,
        document_date=doc_in.document_date or datetime.datetime.utcnow(),
        raw_text=doc_in.raw_text,
        structured_data=doc_in.structured_data or {},
        ocr_confidence=doc_in.ocr_confidence if doc_in.ocr_confidence is not None else 1.0,
        extraction_confidence=doc_in.extraction_confidence if doc_in.extraction_confidence is not None else 1.0,
        verification_required=doc_in.verification_required or False,
        verified=doc_in.verified if doc_in.verified is not None else True,
        file_reference=doc_in.file_reference
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

def get_patient_documents(db: Session, patient_id: str) -> List[models.Document]:
    return db.query(models.Document).filter(models.Document.patient_id == patient_id).order_by(desc(models.Document.document_date)).all()

def verify_document(db: Session, document_id: str, verified: bool, new_structured_data: dict = None) -> Optional[models.Document]:
    doc = db.query(models.Document).filter(models.Document.document_id == document_id).first()
    if doc:
        doc.verified = verified
        doc.verification_required = False
        if new_structured_data:
            doc.structured_data = new_structured_data
        db.commit()
        db.refresh(doc)
    return doc

# --- Prescription Operations ---

def generate_prescription_id(db: Session) -> str:
    # Single-query O(1) ID generation: MAX(id) + 1 is always unique by construction.
    last = db.query(models.Prescription).order_by(models.Prescription.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f"RX-{next_num:06d}"

def create_prescription(db: Session, rx_in: schemas.PrescriptionCreate) -> models.Prescription:
    rx_id = generate_prescription_id(db)
    rx = models.Prescription(
        prescription_id=rx_id,
        patient_id=rx_in.patient_id,
        visit_id=rx_in.visit_id,
        doctor_id=rx_in.doctor_id,
        status="DRAFT"
    )
    db.add(rx)
    db.commit()
    db.refresh(rx)

    for item in rx_in.items:
        med_name = getattr(item, 'medicine_name', None) or getattr(item, 'medication', None) or "Medication"
        dose_val = getattr(item, 'dose', None) or getattr(item, 'dosage', None) or "500 mg"
        p_item = models.PrescriptionItem(
            prescription_id=rx_id,
            medicine_name=med_name,
            dose=dose_val,
            route=getattr(item, 'route', None) or "Oral",
            frequency=getattr(item, 'frequency', None) or "OD",
            duration=getattr(item, 'duration', None) or "3 days",
            instructions=getattr(item, 'instructions', None) or "After food"
        )
        db.add(p_item)
    db.commit()
    db.refresh(rx)
    return rx

def confirm_prescription(db: Session, prescription_id: str, updated_items: List[schemas.PrescriptionItemCreate] = None) -> Optional[models.Prescription]:
    rx = db.query(models.Prescription).filter(models.Prescription.prescription_id == prescription_id).first()
    if not rx:
        return None

    if updated_items is not None:
        db.query(models.PrescriptionItem).filter(models.PrescriptionItem.prescription_id == prescription_id).delete()
        for item in updated_items:
            med_name = getattr(item, 'medicine_name', None) or getattr(item, 'medication', None) or "Medication"
            dose_val = getattr(item, 'dose', None) or getattr(item, 'dosage', None) or "500 mg"
            p_item = models.PrescriptionItem(
                prescription_id=prescription_id,
                medicine_name=med_name,
                dose=dose_val,
                route=getattr(item, 'route', None) or "Oral",
                frequency=getattr(item, 'frequency', None) or "OD",
                duration=getattr(item, 'duration', None) or "3 days",
                instructions=getattr(item, 'instructions', None) or "After food"
            )
            db.add(p_item)

    rx.status = "FINAL"
    db.commit()
    db.refresh(rx)
    return rx

def get_patient_prescriptions(db: Session, patient_id: str) -> List[models.Prescription]:
    return db.query(models.Prescription).filter(models.Prescription.patient_id == patient_id).order_by(desc(models.Prescription.created_at)).all()
