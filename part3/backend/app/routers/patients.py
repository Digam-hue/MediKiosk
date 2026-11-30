from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import crud, schemas, models, auth
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/patients", tags=["Patients"])

@router.post(
    "/register", 
    response_model=schemas.PatientRegisterResponse, 
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "Patient and User account registered successfully"},
        400: {"description": "Validation error on registration fields"},
        409: {"description": "Username already exists"}
    }
)
def register_patient(
    reg_in: schemas.PatientRegisterRequest,
    db: Session = Depends(get_db)
):
    """Public self-registration endpoint for patients across all parts."""
    full_name = (reg_in.full_name or "").strip()
    username = (reg_in.username or "").strip()
    password = (reg_in.password or "").strip()

    if not full_name or not username or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name, username, and password are required."
        )

    try:
        patient, user = crud.register_patient_with_user(db, reg_in)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{str(e)}. Please choose another username or log in."
        )

    token = auth.create_access_token(data={"sub": user.username, "role": "PATIENT"})
    log_audit_event(db, user_id=user.username, action="PATIENT_SELF_REGISTERED", target_id=patient.patient_id)
    return {
        "patient_id": patient.patient_id,
        "username": user.username,
        "full_name": patient.name,
        "preferred_language": patient.preferred_language or "English",
        "access_token": token,
        "token_type": "bearer",
        "role": "PATIENT"
    }

@router.post("", response_model=schemas.PatientResponse)
def create_patient(
    patient_in: schemas.PatientCreate, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["DOCTOR", "STAFF"]))
):
    patient = crud.create_patient(db, patient_in)
    log_audit_event(db, user_id=current_user.username, action="PATIENT_CREATED", target_id=patient.patient_id)
    return patient

@router.get("", response_model=List[schemas.PatientResponse])
def list_patients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Patient role can only view self
    if current_user.role == "PATIENT":
        if not current_user.patient_id:
            return []
        p = crud.get_patient(db, current_user.patient_id)
        return [p] if p else []

    # Doctor role: only return patients who are assigned to this doctor or department
    if current_user.role == "DOCTOR" and current_user.doctor_id:
        doc = db.query(models.Doctor).filter(models.Doctor.doctor_id == current_user.doctor_id).first()
        dept = doc.department if doc else None

        v_query = db.query(models.Visit.patient_id)
        if dept:
            v_query = v_query.filter(
                (models.Visit.doctor_id == current_user.doctor_id) |
                ((models.Visit.doctor_id.in_(["DOC-101", None])) & (models.Visit.department == dept))
            )
        else:
            v_query = v_query.filter(models.Visit.doctor_id == current_user.doctor_id)

        assigned_pids = [r[0] for r in v_query.distinct().all()]
        if not assigned_pids:
            return []
        return db.query(models.Patient).filter(models.Patient.patient_id.in_(assigned_pids)).order_by(models.Patient.id.desc()).all()

    return crud.list_patients(db)

@router.get("/{patient_id}", response_model=schemas.PatientResponse)
def get_patient(
    patient_id: str, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(patient_id, current_user)

    patient = crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    log_audit_event(db, user_id=current_user.username, action="DOCTOR_VIEWED_RECORD" if current_user.role == "DOCTOR" else "PATIENT_VIEWED_RECORD", target_id=patient_id)
    return patient

@router.get("/{patient_id}/visits", response_model=List[schemas.VisitResponse])
def get_patient_visits(
    patient_id: str, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(patient_id, current_user)
    return crud.get_patient_visits(db, patient_id)

@router.get("/{patient_id}/documents", response_model=List[schemas.DocumentResponse])
def get_patient_documents(
    patient_id: str, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(patient_id, current_user)
    return crud.get_patient_documents(db, patient_id)

@router.get("/{patient_id}/prescriptions", response_model=List[schemas.PrescriptionResponse])
def get_patient_prescriptions(
    patient_id: str, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(patient_id, current_user)
    return crud.get_patient_prescriptions(db, patient_id)

@router.get("/{patient_id}/queue-status")
def get_patient_queue_status(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve real-time queue position, count of patients ahead, and estimated wait time."""
    auth.check_patient_ownership(patient_id, current_user)
    
    queue = crud.get_doctor_queue(db)
    
    # Locate patient in the doctor queue
    position = 0
    patient_item = None
    for idx, item in enumerate(queue):
        item_patient_id = item.get("patient_id") if isinstance(item, dict) else getattr(item, "patient_id", None)
        if item_patient_id == patient_id:
            position = idx + 1
            patient_item = item
            break
            
    total_in_queue = len(queue)
    if position > 0 and patient_item:
        patients_ahead = position - 1
        visit_id = patient_item.get("visit_id") if isinstance(patient_item, dict) else getattr(patient_item, "visit_id", "")
        status_val = patient_item.get("status") if isinstance(patient_item, dict) else getattr(patient_item, "status", "WAITING")
        priority = patient_item.get("priority") if isinstance(patient_item, dict) else getattr(patient_item, "priority", "NORMAL")
        dept = patient_item.get("department") if isinstance(patient_item, dict) else getattr(patient_item, "department", "General Medicine")
        doc_id = patient_item.get("doctor_id") if isinstance(patient_item, dict) else getattr(patient_item, "doctor_id", "DOC-101")
        
        est_minutes = max(3, patients_ahead * 6)
        
        return {
            "in_queue": True,
            "queue_position": position,
            "patients_ahead": patients_ahead,
            "total_in_queue": total_in_queue,
            "visit_id": visit_id,
            "status": status_val,
            "priority": priority,
            "department": dept,
            "doctor_id": doc_id,
            "estimated_wait_minutes": est_minutes,
            "message": f"You are #{position} in queue. {patients_ahead} patient{'s are' if patients_ahead != 1 else ' is'} ahead of you.",
            "message_te": f"మీరు క్యూలో {position}వ స్థానంలో ఉన్నారు. మీ ముందు {patients_ahead} మంది పేషెంట్లు ఉన్నారు.",
            "message_hi": f"आप कतार में #{position} स्थान पर हैं। आपके आगे {patients_ahead} मरीज हैं।",
            "message_or": f"ଆପଣ ଧାଡ଼ିରେ #{position} ନମ୍ବରରେ ଅଛନ୍ତି। ଆପଣଙ୍କ ଆଗରେ {patients_ahead} ଜଣ ରୋଗୀ ଅଛନ୍ତି।"
        }
    else:
        visits = crud.get_patient_visits(db, patient_id)
        latest_visit = visits[0] if visits else None
        v_status = latest_visit.get("status") if isinstance(latest_visit, dict) else getattr(latest_visit, "status", "NONE") if latest_visit else "NONE"
        v_id = latest_visit.get("visit_id") if isinstance(latest_visit, dict) else getattr(latest_visit, "visit_id", "") if latest_visit else ""
        
        return {
            "in_queue": False,
            "queue_position": 0,
            "patients_ahead": 0,
            "total_in_queue": total_in_queue,
            "visit_id": v_id,
            "status": v_status,
            "priority": "NORMAL",
            "department": "General Medicine",
            "doctor_id": "DOC-101",
            "estimated_wait_minutes": 0,
            "message": "You are not currently in the waiting queue.",
            "message_te": "మీరు ప్రస్తుతం వెయిటింగ్ క్యూలో లేరు.",
            "message_hi": "आप वर्तमान में प्रतीक्षा कतार में नहीं हैं।",
            "message_or": "ଆପଣ ବର୍ତ୍ତମାନ ଅପେକ୍ଷା ଧାଡ଼ିରେ ନାହାଁନ୍ତି।"
        }

@router.get("/{patient_id}/timeline")
def get_patient_timeline(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Chronological Medical Timeline.
    Aggregates outpatient visits, uploaded documents (labs, discharge summaries),
    and doctor prescriptions into an unified chronological record with source traceability.
    Strictly isolated by patient_id.
    """
    auth.check_patient_ownership(patient_id, current_user)
    
    events = []

    # 1. Outpatient Visits
    visits = crud.get_patient_visits(db, patient_id)
    for v in visits:
        v_dict = v if isinstance(v, dict) else v.__dict__
        v_date = v_dict.get("visit_date")
        iso_date = v_date.isoformat() if hasattr(v_date, "isoformat") else str(v_date or "")
        
        # Clinical history is already embedded in the visit dict via joinedload in get_patient_visits.
        # Avoid a separate per-visit SQL query (N+1 elimination).
        ch_json = v_dict.get("clinical_history") or {}
        chief_complaint = "General Checkup"
        triage_flag = "GREEN"
        if isinstance(ch_json, dict) and ch_json:
            cc_obj = ch_json.get("chief_complaint", {})
            if isinstance(cc_obj, dict):
                chief_complaint = cc_obj.get("canonical") or cc_obj.get("text") or "General Checkup"
            elif isinstance(cc_obj, str) and cc_obj:
                chief_complaint = cc_obj
            triage_flag = ch_json.get("triage", {}).get("flag", "GREEN")

        events.append({
            "event_type": "VISIT",
            "event_id": v_dict.get("visit_id"),
            "date": iso_date or "Date not available",
            "title": f"OPD Visit — {v_dict.get('department', 'General Medicine')}",
            "description": f"Complaint: {chief_complaint} | Status: {v_dict.get('status', 'WAITING')}",
            "triage": triage_flag,
            "source_id": v_dict.get("visit_id"),
            "doctor_id": v_dict.get("doctor_id", "DOC-101"),
            "details": {
                "department": v_dict.get("department", "General Medicine"),
                "priority": v_dict.get("priority", "NORMAL"),
                "chief_complaint": chief_complaint
            }
        })

    # 2. Uploaded Medical Documents
    docs = crud.get_patient_documents(db, patient_id)
    for d in docs:
        d_dict = d if isinstance(d, dict) else d.__dict__
        d_date = d_dict.get("document_date") or d_dict.get("created_at")
        iso_date = d_date.isoformat() if hasattr(d_date, "isoformat") else str(d_date or "")
        
        doc_type = d_dict.get("document_type", "LAB_REPORT")
        struct = d_dict.get("structured_data", {}) or {}
        tests = struct.get("tests", [])
        meds = struct.get("medications", [])
        
        abnormal_count = sum(1 for t in tests if str(t.get("status", "")).upper() in ("LOW", "HIGH", "CRITICAL", "ABNORMAL"))
        
        desc = f"{len(tests)} tests extracted ({abnormal_count} abnormal)" if tests else f"{len(meds)} medicines extracted" if meds else "Medical document archived"

        events.append({
            "event_type": "DOCUMENT",
            "event_id": d_dict.get("document_id"),
            "date": iso_date or "Date not available",
            "title": f"Medical Document — {doc_type.replace('_', ' ').title()}",
            "description": desc,
            "source_id": d_dict.get("document_id"),
            "confidence": "HIGH" if d_dict.get("ocr_confidence", 1.0) >= 0.85 else "MEDIUM",
            "has_abnormal": abnormal_count > 0,
            "details": {
                "document_type": doc_type,
                "verified": d_dict.get("verified", False),
                "tests_count": len(tests),
                "abnormal_count": abnormal_count,
                "download_url": f"/documents/{d_dict.get('document_id')}/download"
            }
        })

    # 3. Doctor Prescriptions
    prescriptions = crud.get_patient_prescriptions(db, patient_id)
    for rx in prescriptions:
        rx_dict = rx if isinstance(rx, dict) else rx.__dict__
        rx_date = rx_dict.get("created_at")
        iso_date = rx_date.isoformat() if hasattr(rx_date, "isoformat") else str(rx_date or "")
        
        items = rx_dict.get("items", [])
        med_names = [it.medicine_name if hasattr(it, "medicine_name") else it.get("medicine_name", "") for it in items]
        
        events.append({
            "event_type": "PRESCRIPTION",
            "event_id": rx_dict.get("prescription_id"),
            "date": iso_date or "Date not available",
            "title": f"Prescription — {len(items)} Medication(s)",
            "description": ", ".join(med_names[:3]) + ("..." if len(med_names) > 3 else ""),
            "source_id": rx_dict.get("prescription_id"),
            "doctor_id": rx_dict.get("doctor_id", "DOC-101"),
            "details": {
                "status": rx_dict.get("status", "FINAL"),
                "medications_count": len(items)
            }
        })

    # Sort chronologically descending (most recent first)
    events.sort(key=lambda e: e["date"], reverse=True)

    return {
        "patient_id": patient_id,
        "total_events": len(events),
        "events": events
    }
