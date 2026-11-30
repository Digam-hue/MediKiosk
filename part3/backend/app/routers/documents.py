from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import Optional, List
import os
import uuid
import datetime
import asyncio
from functools import partial

from app.config import settings
from app.database import get_db
from app import crud, schemas, models, auth
from app.services.document_processing.pipeline import DocumentProcessingPipeline
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/documents", tags=["Medical Documents"])

@router.post("", response_model=schemas.DocumentResponse)
def create_document(
    doc_in: schemas.DocumentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(doc_in.patient_id, current_user)
    if doc_in.visit_id:
        auth.check_visit_ownership(doc_in.visit_id, current_user, db)
    doc = crud.create_document(db, doc_in)
    log_audit_event(db, user_id=current_user.username, action="DOCUMENT_UPLOADED", target_id=doc.document_id)
    return doc

@router.post("/upload", response_model=schemas.DocumentResponse)
async def upload_document_file(
    patient_id: str = Form(...),
    document_type: str = Form(...),
    visit_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    auth.check_patient_ownership(patient_id, current_user)
    if visit_id:
        auth.check_visit_ownership(visit_id, current_user, db)
    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    file_ext = os.path.splitext(file.filename)[1]
    saved_filename = f"{patient_id}_{uuid.uuid4().hex[:8]}{file_ext}"
    saved_path = os.path.join(settings.STORAGE_DIR, saved_filename)

    content = await file.read()
    with open(saved_path, "wb") as f:
        f.write(content)

    # Run Real Document Processing Pipeline in thread pool
    # (EasyOCR is CPU-bound and would block the async event loop)
    v_id = visit_id  # Keep None if not provided — avoids FK violations
    loop = asyncio.get_event_loop()
    doc_result = await loop.run_in_executor(
        None,  # uses default ThreadPoolExecutor
        partial(
            DocumentProcessingPipeline.process_upload,
            file_bytes=content,
            filename=file.filename,
            patient_id=patient_id,
            visit_id=v_id,
            document_type=document_type
        )
    )

    doc_in = schemas.DocumentCreate(
        patient_id=patient_id,
        visit_id=v_id,
        document_type=doc_result["document_type"],
        document_date=datetime.datetime.utcnow(),
        raw_text=doc_result.get("raw_text", ""),
        structured_data=doc_result.get("structured_data", {}),
        ocr_confidence=doc_result.get("ocr_confidence", 0.0),
        extraction_confidence=doc_result.get("ocr_confidence", 0.0),
        verification_required=not doc_result.get("verified", False),
        verified=doc_result.get("verified", False),
        file_reference=saved_path
    )
    doc = crud.create_document(db, doc_in)
    log_audit_event(db, user_id=current_user.username, action="DOCUMENT_UPLOADED", target_id=doc.document_id)

    # Trigger async re-indexing so the new document appears in RAG queries immediately.
    # Done in a daemon thread to avoid blocking the upload response.
    try:
        from app.services.rag_service import index_patient_data
        from app.database import SessionLocal
        import threading

        def _reindex():
            try:
                with SessionLocal() as bg_db:
                    index_patient_data(bg_db, patient_id, force=True)
            except Exception:
                pass  # Non-critical — RAG will re-index on next query anyway

        threading.Thread(target=_reindex, daemon=True).start()
    except Exception:
        pass

    return doc

@router.post("/{document_id}/verify", response_model=schemas.DocumentResponse)
def verify_document(
    document_id: str,
    verify_in: schemas.DocumentVerifyRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["PHARMACIST", "DOCTOR", "STAFF"]))
):
    doc = crud.verify_document(db, document_id, verify_in.verified, verify_in.structured_data)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    log_audit_event(db, user_id=current_user.username, action="DOCUMENT_VERIFIED", target_id=document_id)
    return doc

@router.get("/unverified", response_model=List[schemas.DocumentResponse])
def get_unverified_documents(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.RoleChecker(["PHARMACIST", "DOCTOR", "STAFF"]))
):
    return db.query(models.Document).filter(
        models.Document.verification_required == True,
        models.Document.verified == False
    ).all()

@router.get("/{document_id}/download")
def download_document_file(
    document_id: str,
    token: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(auth.get_optional_current_user)
):
    from fastapi.responses import FileResponse
    from jose import JWTError, jwt
    doc = db.query(models.Document).filter(models.Document.document_id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # If user was not resolved via header, check token query parameter
    if not current_user and token:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            username: str = payload.get("sub")
            if username:
                current_user = db.query(models.User).filter(models.User.username == username).first()
        except JWTError:
            pass

    if current_user and current_user.role == "PATIENT" and current_user.patient_id != doc.patient_id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Robust file resolution
    file_path = doc.file_reference
    found_path = None
    if file_path and os.path.exists(file_path):
        found_path = file_path
    else:
        filename = os.path.basename(file_path) if file_path else f"{document_id}.pdf"
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        candidate_paths = [
            os.path.join(settings.STORAGE_DIR, filename),
            os.path.join(os.getcwd(), "uploads", filename),
            os.path.join(root_dir, "uploads", filename),
            os.path.join(root_dir, "part3", "backend", "uploads", filename),
            os.path.join(os.getcwd(), filename),
        ]
        for candidate in candidate_paths:
            if os.path.exists(candidate):
                found_path = candidate
                break

    if not found_path or not os.path.exists(found_path):
        raise HTTPException(status_code=404, detail=f"Original document file not found on disk: {file_path}")

    if current_user:
        log_audit_event(db, user_id=current_user.username, action="DOCUMENT_DOWNLOADED", target_id=document_id)
    
    filename = os.path.basename(found_path)
    return FileResponse(path=found_path, filename=filename)

