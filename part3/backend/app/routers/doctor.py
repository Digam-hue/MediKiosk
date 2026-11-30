from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.database import get_db
from app import crud, schemas, models, auth
from app.services.llm_service import grok_service
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/doctor", tags=["Doctor Panel"])

@router.get("/queue", response_model=List[schemas.VisitResponse])
def get_doctor_queue(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["DOCTOR", "STAFF"]))
):
    return crud.get_doctor_queue(db, current_user=current_user)

@router.get("/patients/{patient_id}/summary", response_model=schemas.DoctorSummaryResponse)
def get_patient_summary(
    patient_id: str,
    visit_id: str = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["DOCTOR", "STAFF"]))
):
    patient = crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Fetch current visit and history
    if visit_id:
        current_visit = crud.get_visit(db, visit_id)
    else:
        visits = crud.get_patient_visits(db, patient_id)
        current_visit = visits[0] if visits else None

    # Safe accessor — handles both ORM objects and plain dicts
    def _vid(v):
        if not v:
            return None
        return v.get("visit_id") if isinstance(v, dict) else getattr(v, "visit_id", None)

    def _priority(v):
        if not v:
            return "NORMAL"
        return v.get("priority", "NORMAL") if isinstance(v, dict) else getattr(v, "priority", "NORMAL")

    def _vdate(v):
        if not v:
            return ""
        val = v.get("visit_date") if isinstance(v, dict) else getattr(v, "visit_date", "")
        return str(val) if val else ""

    def _vdept(v):
        if not v:
            return "General Medicine"
        return v.get("department") if isinstance(v, dict) else getattr(v, "department", "General Medicine")

    current_vid = _vid(current_visit)
    current_history_dict = {}
    triage_flag = "NORMAL"
    if current_vid:
        from app.services.clinical_history.engine import RealHistoryEngine
        sess = RealHistoryEngine.get_session(current_vid)
        if sess:
            current_history_dict = sess.model_dump()
        else:
            ch = crud.get_clinical_history(db, current_vid)
            if ch and ch.history_json:
                current_history_dict = ch.history_json
        triage_flag = _priority(current_visit)

    # Previous visits (limit to last 5 for fast AI summarization)
    all_visits = crud.get_patient_visits(db, patient_id)
    prev_visits_data = []
    for v in all_visits:
        v_id = _vid(v)
        if current_vid and v_id == current_vid:
            continue
        v_ch = v.get("clinical_history") if isinstance(v, dict) else None
        v_rx = v.get("prescriptions", []) if isinstance(v, dict) else []
        rx_items = v_rx[0].get("items", []) if v_rx else []
        prev_visits_data.append({
            "visit_id": v_id,
            "visit_date": _vdate(v),
            "department": _vdept(v),
            "chief_complaint": v.get("chief_complaint") if isinstance(v, dict) else "Routine",
            "prescription": {"items": rx_items}
        })
        if len(prev_visits_data) >= 5:
            break

    # Documents (limit to latest 5 and truncate raw text to fit within LLM token limit)
    documents = crud.get_patient_documents(db, patient_id)
    docs_data = [
        {
            "document_id": d.document_id,
            "document_type": d.document_type,
            "document_date": str(d.document_date)[:10] if d.document_date else "",
            "raw_text": (d.raw_text[:250] + "...") if (d.raw_text and len(d.raw_text) > 250) else (d.raw_text or ""),
            "structured_data": d.structured_data
        }
        for d in documents[:5]
    ]

    # Generate Doctor Summary via Grok (with fallback)
    summary_dict = grok_service.generate_doctor_summary(
        current_history=current_history_dict,
        previous_visits=prev_visits_data,
        documents=docs_data,
        triage_flag=triage_flag
    )

    sources = [
        {"source_id": f"VISIT-{current_vid or 'CUR'}", "type": "Current History"}
    ]
    for d in documents:
        sources.append({"source_id": d.document_id, "type": f"Document ({d.document_type})"})

    log_audit_event(db, user_id=current_user.username, action="SUMMARY_GENERATED", target_id=patient_id)

    clin_notes = None
    ay_hist = current_history_dict.get("ayush") if isinstance(current_history_dict.get("ayush"), dict) else None
    if ay_hist and ay_hist.get("clinician_notes"):
        clin_notes = ay_hist["clinician_notes"]
    elif summary_dict.get("ayush_history") and isinstance(summary_dict["ayush_history"], dict):
        clin_notes = summary_dict["ayush_history"].get("clinician_notes")

    ayush_hist = summary_dict.get("ayush_history")
    if ayush_hist and isinstance(ayush_hist, dict):
        previous_assessments = {}
        for v in all_visits:
            v_id = _vid(v)
            if current_vid and v_id == current_vid:
                continue
            # Clinical history is already embedded in the visit dict (N+1 elimination)
            prior_ch_json = v.get("clinical_history") if isinstance(v, dict) else None
            if not prior_ch_json and isinstance(v, dict):
                # Fallback to DB only if dict lacks clinical_history (should not normally occur)
                prior_ch_obj = crud.get_clinical_history(db, v_id)
                prior_ch_json = prior_ch_obj.history_json if prior_ch_obj else None
            if prior_ch_json and isinstance(prior_ch_json, dict):
                prior_ay = prior_ch_json.get("ayush")
                if prior_ay and isinstance(prior_ay, dict):
                    prior_dp = prior_ay.get("dashavidha_pariksha", {})
                    prior_vdate = _vdate(v)[:10] if _vdate(v) else "Previous visit"
                    for p_key, p_val in prior_dp.items():
                        if p_key not in previous_assessments and isinstance(p_val, dict):
                            ca_val = p_val.get("clinician_assessed")
                            if ca_val and ca_val != "Not assessed" and ca_val != "Pending clinician examination":
                                previous_assessments[p_key] = {
                                    "value": ca_val,
                                    "date": prior_vdate,
                                    "visit_id": v_id,
                                    "assessed_by": prior_ay.get("clinician_notes", {}).get("assessed_by", "Doctor")
                                }
        ayush_hist["previous_assessments"] = previous_assessments

    return {
        "patient_id": patient_id,
        "visit_id": current_vid,
        "chief_complaint": summary_dict.get("chief_complaint", "Reported symptoms"),
        "hpi": summary_dict.get("hpi", ""),
        "relevant_past_history": summary_dict.get("relevant_past_history", ""),
        "medications": summary_dict.get("medications", []),
        "allergies": summary_dict.get("allergies", []),
        "family_personal_history": summary_dict.get("family_personal_history", ""),
        "relevant_previous_investigations": summary_dict.get("relevant_previous_investigations", ""),
        "previous_treatments": summary_dict.get("previous_treatments", ""),
        "current_triage_flag": summary_dict.get("current_triage_flag", triage_flag),
        "sources": sources,
        "ayush_history": summary_dict.get("ayush_history"),
        "interview_status": summary_dict.get("interview_status", current_history_dict.get("metadata", {}).get("interview_status", "COMPLETE")),
        "completed_questions": summary_dict.get("completed_questions", current_history_dict.get("metadata", {}).get("completed_questions", 0)),
        "total_questions": summary_dict.get("total_questions", current_history_dict.get("metadata", {}).get("total_questions", 0)),
        "clinician_notes": clin_notes,
    }

@router.post("/visits/{visit_id}/ayush-assessment")
def update_clinician_ayush_assessment_endpoint(
    visit_id: str,
    req: schemas.ClinicianAyushAssessmentRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["DOCTOR", "STAFF"]))
):
    visit = auth.check_visit_ownership(visit_id, current_user, db)
    # Check doctor assignment if specified on visit
    if current_user.role == "DOCTOR" and visit.doctor_id and current_user.doctor_id:
        if current_user.doctor_id != visit.doctor_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are not the assigned doctor for this visit."
            )

    from app.services.clinical_history.engine import RealHistoryEngine
    try:
        updated_history = RealHistoryEngine.update_clinician_ayush_assessment(
            visit_id=visit_id,
            dashavidha_assessments=req.dashavidha_assessments,
            clinician_notes=req.clinician_notes,
            doctor_username=current_user.username
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    log_audit_event(
        db,
        user_id=current_user.username,
        action="CLINICIAN_AYURVEDIC_ASSESSMENT_UPDATED",
        target_id=visit_id
    )

    return {
        "status": "updated",
        "visit_id": visit_id,
        "history": updated_history.model_dump(),
        "ayush_history": updated_history.ayush.model_dump() if updated_history.ayush else None
    }
