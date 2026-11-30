"""
Doctor Recommendation & Hospital Routing Router
Provides department routing, doctor assignments, and symptom-specialization matching.
"""

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import models, schemas, auth
from app.database import get_db
from app.services.recommendation_service import DoctorRoutingService, seed_hospital_and_routing_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recommendations", tags=["Doctor Recommendations & Hospital Routing"])


@router.get("/hospitals", response_model=List[schemas.HospitalResponse], summary="List all hospitals")
def get_hospitals(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve list of active hospitals supported by the MediKiosk system."""
    hospitals = db.query(models.Hospital).filter(models.Hospital.is_active == True).all()
    if not hospitals:
        seed_hospital_and_routing_data(db)
        hospitals = db.query(models.Hospital).filter(models.Hospital.is_active == True).all()
    return hospitals


@router.get("/doctors", response_model=List[schemas.DoctorDetailResponse], summary="List all active doctors")
def get_doctors(
    hospital_id: Optional[str] = Query(None, description="Filter by hospital ID"),
    department: Optional[str] = Query(None, description="Filter by department"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve directory of doctors with room numbers, specialization, and availability."""
    query = db.query(models.Doctor).filter(models.Doctor.is_active == True)
    if hospital_id:
        query = query.filter(models.Doctor.hospital_id == hospital_id)
    if department:
        query = query.filter(models.Doctor.department.ilike(f"%{department}%"))
    
    docs = query.all()
    if not docs:
        seed_hospital_and_routing_data(db)
        docs = query.all()

    # Map hospital name
    res = []
    for d in docs:
        h_name = d.hospital.hospital_name if d.hospital else "MediKiosk Demo Hospital"
        res.append(schemas.DoctorDetailResponse(
            doctor_id=d.doctor_id,
            name=d.name,
            specialization=d.specialization or d.department,
            department=d.department,
            hospital_id=d.hospital_id or "HOSP-001",
            hospital_name=h_name,
            room_number=d.room_number or "201",
            floor_number=d.floor_number or "2nd Floor",
            availability_status=d.availability_status or "AVAILABLE",
            consultation_days=d.consultation_days or "Mon-Sat",
            consultation_time=d.consultation_time or "09:00 AM - 05:00 PM",
            is_active=d.is_active
        ))
    return res


@router.get("/rules", response_model=List[schemas.SymptomSpecializationRuleResponse], summary="List symptom routing rules")
def get_symptom_rules(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Retrieve active symptom-to-department specialization rules."""
    rules = db.query(models.SymptomSpecializationRule).filter(
        models.SymptomSpecializationRule.is_active == True
    ).order_by(models.SymptomSpecializationRule.priority.desc()).all()
    if not rules:
        seed_hospital_and_routing_data(db)
        rules = db.query(models.SymptomSpecializationRule).filter(
            models.SymptomSpecializationRule.is_active == True
        ).order_by(models.SymptomSpecializationRule.priority.desc()).all()
    return rules


@router.get("/visit/{visit_id}", response_model=schemas.DoctorRecommendationResponse, summary="Get doctor recommendation for a visit")
def get_visit_recommendation(
    visit_id: str,
    hospital_id: str = Query("HOSP-001", description="Hospital ID"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Evaluate symptoms collected during case-taking and return the recommended department,
    doctor, room number, and routing explanation.
    """
    visit = db.query(models.Visit).filter(models.Visit.visit_id == visit_id).first()
    if not visit and current_user.patient_id:
        # Fallback to patient's latest visit
        visit = db.query(models.Visit).filter(
            models.Visit.patient_id == current_user.patient_id
        ).order_by(models.Visit.visit_date.desc()).first()

    # Patient isolation check with graceful self-fallback
    if visit and current_user.role == "PATIENT" and visit.patient_id != current_user.patient_id:
        visit = db.query(models.Visit).filter(
            models.Visit.patient_id == current_user.patient_id
        ).order_by(models.Visit.visit_date.desc()).first()

    target_visit_id = visit.visit_id if visit else visit_id

    recommendation = DoctorRoutingService.generate_recommendation_for_visit(
        db=db,
        visit_id=target_visit_id,
        hospital_id=hospital_id
    )
    return recommendation


@router.post("/evaluate", response_model=schemas.DoctorRecommendationResponse, summary="Evaluate symptoms for routing preview")
def evaluate_symptoms_for_routing(
    payload: schemas.DoctorRecommendationEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """On-demand evaluation of chief complaints / symptoms for instant doctor routing preview."""
    return DoctorRoutingService.evaluate_raw_symptoms(db, payload)
