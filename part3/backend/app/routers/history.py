from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from pydantic import BaseModel

from app.database import get_db
from app import crud, schemas, models, auth
from app.services.clinical_history.engine import RealHistoryEngine, RedFlagRuleEngine, ClinicalHistoryJSON
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/history", tags=["Clinical History"])

class SessionStartRequest(BaseModel):
    patient_id: str
    visit_id: str
    language: str = "en"
    initial_complaint: Optional[str] = None
    consultation_mode: Optional[str] = "MODERN"
    ayush_system: Optional[str] = "AYURVEDA"

class SessionMessageRequest(BaseModel):
    patient_message: str
    target_field: Optional[str] = None
    is_touch_input: bool = False
    touch_value: Optional[str] = None
    language: str = "en"
    conversation_history: Optional[list] = None
    consultation_mode: Optional[str] = None

@router.post("", response_model=schemas.ClinicalHistoryResponse)
def store_clinical_history(
    history_in: schemas.ClinicalHistoryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(history_in.patient_id, current_user)
    auth.check_visit_ownership(history_in.visit_id, current_user, db)
    ch = crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action="CLINICAL_HISTORY_STORED", target_id=history_in.visit_id)
    return ch

@router.get("/{visit_id}", response_model=schemas.ClinicalHistoryResponse)
def get_clinical_history(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    visit = auth.check_visit_ownership(visit_id, current_user, db)
    ch = crud.get_clinical_history(db, visit_id)
    if not ch:
        raise HTTPException(status_code=404, detail="Clinical history not found for this visit")

    return ch

@router.post("/session/start")
def start_history_session(
    req: SessionStartRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(req.patient_id, current_user)
    
    # 1. Resolve or auto-create an active visit for the patient
    visit = db.query(models.Visit).filter(models.Visit.visit_id == req.visit_id).first() if req.visit_id else None
    if not visit:
        if req.visit_id:
            dept = "Ayurvedic OPD" if req.consultation_mode == "AYUSH" else "General Medicine"
            visit = models.Visit(
                visit_id=req.visit_id,
                patient_id=req.patient_id,
                doctor_id="DOC-101",
                department=dept,
                priority="NORMAL",
                status="WAITING"
            )
            db.add(visit)
            db.commit()
            db.refresh(visit)
        else:
            # Check if patient already has a pending or in-progress visit
            visit = db.query(models.Visit).filter(
                models.Visit.patient_id == req.patient_id,
                models.Visit.status.in_(["WAITING", "IN_PROGRESS"])
            ).order_by(models.Visit.visit_date.desc()).first()
            if not visit:
                dept = "Ayurvedic OPD" if req.consultation_mode == "AYUSH" else "General Medicine"
                visit = crud.create_visit(
                    db,
                    schemas.VisitCreate(
                        patient_id=req.patient_id,
                        doctor_id="DOC-101",
                        department=dept,
                        priority="NORMAL"
                    )
                )
    
    actual_visit_id = visit.visit_id

    # If the visit is specifically an Ayurvedic OPD visit and consultation_mode was unspecified, default to AYUSH mode
    if getattr(visit, "department", None) in ["Ayurvedic OPD", "Ayurveda", "AYUSH"]:
        if not req.consultation_mode:
            req.consultation_mode = "AYUSH"
            req.ayush_system = "AYURVEDA"

    # 2. Start session with RealHistoryEngine (AYUSH vs Modern)
    if req.consultation_mode == "AYUSH":
        history, next_prompt = RealHistoryEngine.start_ayush_session(
            patient_id=req.patient_id,
            visit_id=actual_visit_id,
            language=req.language,
            ayush_system=req.ayush_system or "AYURVEDA",
            initial_complaint=req.initial_complaint
        )
        source_name = "AYUSH_Clinical_Engine"
    else:
        history, next_prompt = RealHistoryEngine.start_session(
            patient_id=req.patient_id,
            visit_id=actual_visit_id,
            language=req.language,
            initial_complaint=req.initial_complaint
        )
        source_name = "Part1_Real_Clinical_Engine"

    # 3. Immediately persist initial intake state to DB
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=actual_visit_id,
        patient_id=req.patient_id,
        history_json=history.model_dump(),
        source=source_name
    )
    crud.create_or_update_clinical_history(db, history_in)

    return {
        "status": "session_started",
        "visit_id": actual_visit_id,
        "mode": req.consultation_mode or "MODERN",
        "system": req.ayush_system or "AYURVEDA",
        "history": history.model_dump(),
        "next_question": next_prompt.model_dump() if next_prompt else None,
        "is_completed": history.metadata.completed
    }

@router.post("/session/{visit_id}/message")
def send_history_message(
    visit_id: str,
    req: SessionMessageRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # 1. Resolve visit
    visit = db.query(models.Visit).filter(models.Visit.visit_id == visit_id).first()
    if not visit:
        pat_id = current_user.patient_id or "PAT-000001"
        visit = db.query(models.Visit).filter(
            models.Visit.patient_id == pat_id,
            models.Visit.status.in_(["WAITING", "IN_PROGRESS"])
        ).order_by(models.Visit.visit_date.desc()).first()
        if not visit:
            dept = "AYUSH" if req.consultation_mode == "AYUSH" else "General Medicine"
            visit = crud.create_visit(
                db,
                schemas.VisitCreate(
                    patient_id=pat_id,
                    doctor_id="DOC-101",
                    department=dept,
                    priority="NORMAL"
                )
            )
        visit_id = visit.visit_id

    # Check existing session mode
    existing_session = RealHistoryEngine.get_session(visit_id)
    is_ayush = (req.consultation_mode == "AYUSH") or (existing_session and existing_session.consultation_mode == "AYUSH")

    if is_ayush:
        history, next_prompt, is_completed, is_review_ready, status_code = RealHistoryEngine.process_ayush_message(
            visit_id=visit_id,
            patient_message=req.patient_message,
            target_field=req.target_field,
            is_touch_input=req.is_touch_input,
            touch_value=req.touch_value,
            language=req.language
        )
        source_name = "AYUSH_Clinical_Engine"
    else:
        history, next_prompt, is_completed, status_code = RealHistoryEngine.process_message(
            visit_id=visit_id,
            patient_message=req.patient_message,
            target_field=req.target_field,
            is_touch_input=req.is_touch_input,
            touch_value=req.touch_value,
            language=req.language,
            conversation_history=req.conversation_history
        )
        is_review_ready = False
        source_name = "Part1_Real_Clinical_Engine"

    # 3. Persist in DB on EVERY answer so doctor immediately sees real-time intake
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=history.patient_id,
        history_json=history.model_dump(),
        source=source_name
    )
    crud.create_or_update_clinical_history(db, history_in)

    # 4. Ensure visit is WAITING in queue and update priority if red flag
    prio = "HIGH" if (history.triage.flag == "RED" or history.triage.priority) else (visit.priority or "NORMAL")
    crud.update_visit_status(db, visit_id, status="WAITING", priority=prio)

    if is_completed or history.triage.flag == "RED":
        action_name = "AYUSH_INTAKE_EMERGENCY_HALTED" if history.triage.flag == "RED" else "CLINICAL_INTAKE_COMPLETED"
        log_audit_event(db, user_id=current_user.username, action=action_name, target_id=visit_id)
        # Auto-route and assign recommended doctor upon completion
        try:
            from app.services.recommendation_service import DoctorRoutingService
            DoctorRoutingService.generate_recommendation_for_visit(db, visit_id)
        except Exception as e:
            pass

    return {
        "status": status_code,
        "visit_id": visit_id,
        "history": history.model_dump(),
        "next_question": next_prompt.model_dump() if next_prompt else None,
        "is_completed": is_completed,
        "is_review_ready": is_review_ready,
        "triage": history.triage.model_dump()
    }

# ── Explicit Dedicated AYUSH Endpoints ────────────────────────────────────────

@router.post("/ayush/session/start")
def start_ayush_session_endpoint(
    req: SessionStartRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    req.consultation_mode = "AYUSH"
    return start_history_session(req, db, current_user)

@router.post("/ayush/session/{visit_id}/message")
def send_ayush_message_endpoint(
    visit_id: str,
    req: SessionMessageRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    req.consultation_mode = "AYUSH"
    return send_history_message(visit_id, req, db, current_user)

@router.get("/session/{visit_id}/review")
def get_session_review_endpoint(
    visit_id: str,
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    session = RealHistoryEngine.get_session(visit_id)
    if session and session.consultation_mode == "AYUSH":
        return RealHistoryEngine.get_ayush_review_data(visit_id, language=language)
    return RealHistoryEngine.get_modern_review_data(visit_id, language=language)

@router.post("/session/{visit_id}/confirm")
def confirm_session_endpoint(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    session = RealHistoryEngine.get_session(visit_id)
    is_ayush = session and session.consultation_mode == "AYUSH"
    
    if is_ayush:
        history = RealHistoryEngine.confirm_ayush_session(visit_id)
        source_name = "AYUSH_Clinical_Engine"
        action_name = "AYUSH_INTAKE_PATIENT_CONFIRMED"
    else:
        history = RealHistoryEngine.confirm_modern_session(visit_id)
        source_name = "Part1_Real_Clinical_Engine"
        action_name = "CLINICAL_INTAKE_PATIENT_CONFIRMED"

    # Save confirmed state to DB
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=history.patient_id,
        history_json=history.model_dump(),
        source=source_name
    )
    crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action=action_name, target_id=visit_id)
    # Auto-route and assign recommended doctor upon confirmation
    rec_payload = None
    try:
        from app.services.recommendation_service import DoctorRoutingService
        rec_obj = DoctorRoutingService.generate_recommendation_for_visit(db, visit_id)
        if rec_obj:
            rec_payload = rec_obj.model_dump()
    except Exception as e:
        logger.error(f"Auto-routing error in confirm_session: {e}")

    return {
        "status": "confirmed",
        "visit_id": visit_id,
        "is_completed": True,
        "history": history.model_dump(),
        "recommendation": rec_payload
    }

@router.get("/ayush/session/{visit_id}/review")
def get_ayush_review_endpoint(
    visit_id: str,
    language: str = "en",
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    review_data = RealHistoryEngine.get_ayush_review_data(visit_id, language=language)
    return review_data

@router.post("/ayush/session/{visit_id}/confirm")
def confirm_ayush_session_endpoint(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    history = RealHistoryEngine.confirm_ayush_session(visit_id)
    
    # Save confirmed state to DB
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=history.patient_id,
        history_json=history.model_dump(),
        source="AYUSH_Clinical_Engine"
    )
    crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action="AYUSH_INTAKE_PATIENT_CONFIRMED", target_id=visit_id)
    # Auto-route and assign recommended doctor upon confirmation
    rec_payload = None
    try:
        from app.services.recommendation_service import DoctorRoutingService
        rec_obj = DoctorRoutingService.generate_recommendation_for_visit(db, visit_id)
        if rec_obj:
            rec_payload = rec_obj.model_dump()
    except Exception as e:
        logger.error(f"Auto-routing error in confirm_ayush_session: {e}")
    
    return {
        "status": "confirmed",
        "visit_id": visit_id,
        "is_completed": True,
        "history": history.model_dump(),
        "recommendation": rec_payload
    }

@router.post("/session/{visit_id}/end")
def end_history_session(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    try:
        history = RealHistoryEngine.end_session(visit_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Persist INCOMPLETE status and saved progress to DB
    source_name = "AYUSH_Clinical_Engine" if history.consultation_mode == "AYUSH" else "Part1_Real_Clinical_Engine"
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=history.patient_id,
        history_json=history.model_dump(),
        source=source_name
    )
    crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action="CLINICAL_INTAKE_ENDED_INCOMPLETE", target_id=visit_id)

    return {
        "status": "INCOMPLETE",
        "visit_id": visit_id,
        "interview_status": history.metadata.interview_status,
        "completed_questions": history.metadata.completed_questions,
        "total_questions": history.metadata.total_questions,
        "current_question": history.metadata.current_question,
        "history": history.model_dump(),
        "is_completed": False
    }

@router.post("/session/{visit_id}/resume")
def resume_history_session(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    try:
        history, next_prompt = RealHistoryEngine.resume_session(visit_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Persist resumed ACTIVE_INTAKE status to DB
    source_name = "AYUSH_Clinical_Engine" if history.consultation_mode == "AYUSH" else "Part1_Real_Clinical_Engine"
    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=history.patient_id,
        history_json=history.model_dump(),
        source=source_name
    )
    crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action="CLINICAL_INTAKE_RESUMED", target_id=visit_id)

    return {
        "status": "resumed",
        "visit_id": visit_id,
        "interview_status": history.metadata.interview_status,
        "history": history.model_dump(),
        "next_question": next_prompt.model_dump() if next_prompt else None,
        "is_completed": history.metadata.completed
    }

@router.post("/ayush/session/{visit_id}/end")
def end_ayush_session_endpoint(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return end_history_session(visit_id, db, current_user)

@router.post("/ayush/session/{visit_id}/resume")
def resume_ayush_session_endpoint(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return resume_history_session(visit_id, db, current_user)

@router.get("/session/{visit_id}/next-question")
def get_next_question(
    visit_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_visit_ownership(visit_id, current_user, db)
    history = RealHistoryEngine.get_session(visit_id)
    if not history:
        raise HTTPException(status_code=404, detail="Active history session not found")

    from app.services.clinical_history.engine import ClinicalQuestionEngine
    prompt, is_completed = ClinicalQuestionEngine.get_next_question(history)
    return {
        "next_question": prompt.model_dump() if prompt else None,
        "is_completed": is_completed,
        "triage": history.triage.model_dump()
    }

@router.post("/mock-generate/{visit_id}", response_model=schemas.ClinicalHistoryResponse)
def generate_mock_part1_history(
    visit_id: str,
    chief_complaint: str = "Chest pain",
    is_red_flag: bool = False,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["DOCTOR", "STAFF"]))
):
    visit = crud.get_visit(db, visit_id)
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    history, _, _, _ = RealHistoryEngine.process_message(
        visit_id=visit_id,
        patient_message=chief_complaint,
        target_field="chief_complaint"
    )
    if is_red_flag:
        history.triage.flag = "RED"
        history.triage.priority = True
        history.triage.reason_codes = ["SEVERE_CHEST_PAIN_RED_FLAG"]

    history_in = schemas.ClinicalHistoryCreate(
        visit_id=visit_id,
        patient_id=visit.patient_id,
        history_json=history.model_dump(),
        source="Part1_Real_Clinical_Engine"
    )
    ch = crud.create_or_update_clinical_history(db, history_in)
    log_audit_event(db, user_id=current_user.username, action="MOCK_HISTORY_GENERATED", target_id=visit_id)
    return ch
