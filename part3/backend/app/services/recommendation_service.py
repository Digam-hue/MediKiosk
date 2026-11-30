import logging
import uuid
import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models, schemas

logger = logging.getLogger(__name__)

# Predefined Symptom Category to Specialization Seed Rules
DEFAULT_ROUTING_RULES = [
    {
        "rule_id": "RULE-DERM-001",
        "symptom_category": "Dermatology",
        "recommended_specialization": "Dermatology",
        "recommended_department": "Dermatology",
        "priority": 10,
        "keywords": [
            "skin rash", "rash", "itching", "itchy", "acne", "pimples", "skin allergy",
            "boils", "eczema", "psoriasis", "hives", "fungal", "blisters", "dermatitis",
            "skin lesion", "dry skin", "red patches", "చర్మం", "దురద", "దద్దుర్లు"
        ]
    },
    {
        "rule_id": "RULE-ORTHO-001",
        "symptom_category": "Orthopedics",
        "recommended_specialization": "Orthopedics",
        "recommended_department": "Orthopedics",
        "priority": 10,
        "keywords": [
            "joint pain", "bone pain", "knee pain", "back pain", "fracture", "sprain",
            "joint swelling", "arthritis", "muscle pain", "shoulder pain", "leg pain",
            "neck pain", "stiffness", "ligament", "కీళ్ళు", "మోకాళ్ళు", "నొప్పులు", "కీళ్ళ నొప్పి"
        ]
    },
    {
        "rule_id": "RULE-PULM-001",
        "symptom_category": "Pulmonology",
        "recommended_specialization": "Pulmonology",
        "recommended_department": "Pulmonology",
        "priority": 12,
        "keywords": [
            "cough", "dry cough", "wet cough", "breathing difficulty", "breathlessness",
            "wheezing", "asthma", "bronchitis", "chest congestion", "shortness of breath",
            "sputum", "phlegm", "respiratory", "దగ్గు", "జలుబు", "శ్వాస", "ఆయాసం"
        ]
    },
    {
        "rule_id": "RULE-DENT-001",
        "symptom_category": "Dentistry",
        "recommended_specialization": "Dentistry",
        "recommended_department": "Dentistry",
        "priority": 10,
        "keywords": [
            "toothache", "tooth pain", "gum pain", "bleeding gums", "cavity", "dental",
            "tooth sensitivity", "jaw pain", "mouth ulcer", "broken tooth", "দাঁতের ব্যথা", "పంటి నొప్పి"
        ]
    },
    {
        "rule_id": "RULE-ENT-001",
        "symptom_category": "ENT",
        "recommended_specialization": "ENT",
        "recommended_department": "ENT",
        "priority": 10,
        "keywords": [
            "earache", "ear pain", "sore throat", "hearing problem", "throat irritation",
            "nasal blockage", "sinusitis", "tonsils", "ear discharge", "tinnitus",
            "nosebleed", "గొంతు నొప్పి", "చెవి నొప్పి"
        ]
    },
    {
        "rule_id": "RULE-CARDIO-001",
        "symptom_category": "Cardiology",
        "recommended_specialization": "Cardiology",
        "recommended_department": "Cardiology",
        "priority": 15,  # High priority for cardiac concerns
        "keywords": [
            "chest pain", "chest discomfort", "palpitations", "irregular heartbeat",
            "angina", "pressure in chest", "radiating left arm pain", "cardiac",
            "heart racing", "గుండె నొప్పి", "ఛాతీ నొప్పి"
        ]
    },
    {
        "rule_id": "RULE-AYUSH-001",
        "symptom_category": "Ayurvedic Medicine",
        "recommended_specialization": "Ayurvedic Medicine",
        "recommended_department": "Ayurvedic OPD",
        "priority": 10,
        "keywords": [
            "ayurveda", "ayush", "dosha", "prakriti", "vikriti", "vata", "pitta", "kapha",
            "dashavidha", "ahara", "vihara", "panchakarma", "ఆయుర్వేదం"
        ]
    },
    {
        "rule_id": "RULE-GENMED-001",
        "symptom_category": "General Medicine",
        "recommended_specialization": "General Medicine",
        "recommended_department": "General Medicine",
        "priority": 1,  # Base fallback rule
        "keywords": [
            "fever", "weakness", "fatigue", "body ache", "headache", "malaise",
            "abdominal pain", "stomach pain", "nausea", "vomiting", "dizziness",
            "chills", "loss of appetite", "general checkup", "జ్వరం", "తలనొప్పి", "కడుపు నొప్పి", "నీరసం"
        ]
    }
]

# Sample Seed Doctors
DEFAULT_HOSPITAL_DATA = {
    "hospital_id": "HOSP-001",
    "hospital_name": "MediKiosk Demo Hospital",
    "address": "Building A, Main OPD Wing, Health City",
    "is_active": True
}

DEFAULT_DOCTORS_DATA = [
    {
        "doctor_id": "DOC101",
        "name": "Dr. Anil Kumar",
        "specialization": "Dermatology",
        "department": "Dermatology",
        "hospital_id": "HOSP-001",
        "room_number": "204",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC102",
        "name": "Dr. Priya Sharma",
        "specialization": "Orthopedics",
        "department": "Orthopedics",
        "hospital_id": "HOSP-001",
        "room_number": "205",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC103",
        "name": "Dr. Ravi Teja",
        "specialization": "Pulmonology",
        "department": "Pulmonology",
        "hospital_id": "HOSP-001",
        "room_number": "206",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC104",
        "name": "Dr. Meena Reddy",
        "specialization": "Dentistry",
        "department": "Dentistry",
        "hospital_id": "HOSP-001",
        "room_number": "207",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC105",
        "name": "Dr. Arjun Rao",
        "specialization": "Cardiology",
        "department": "Cardiology",
        "hospital_id": "HOSP-001",
        "room_number": "208",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC106",
        "name": "Dr. Kavya Singh",
        "specialization": "ENT",
        "department": "ENT",
        "hospital_id": "HOSP-001",
        "room_number": "209",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC107",
        "name": "Dr. Suresh Babu",
        "specialization": "General Medicine",
        "department": "General Medicine",
        "hospital_id": "HOSP-001",
        "room_number": "201",
        "floor_number": "2nd Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    },
    {
        "doctor_id": "DOC108",
        "name": "Dr. Rajesh Vaidya",
        "specialization": "Ayurvedic Medicine",
        "department": "Ayurvedic OPD",
        "hospital_id": "HOSP-001",
        "room_number": "108",
        "floor_number": "1st Floor",
        "availability_status": "AVAILABLE",
        "consultation_days": "Mon-Sat",
        "consultation_time": "09:00 AM - 05:00 PM"
    }
]


def seed_hospital_and_routing_data(db: Session):
    """Seed Hospital, Doctors, and Symptom Routing Rules if not already populated."""
    # 1. Seed Hospital
    hosp = db.query(models.Hospital).filter(models.Hospital.hospital_id == DEFAULT_HOSPITAL_DATA["hospital_id"]).first()
    if not hosp:
        hosp = models.Hospital(**DEFAULT_HOSPITAL_DATA)
        db.add(hosp)
        db.commit()
        logger.info(f"Seeded hospital: {hosp.hospital_name}")

    # 2. Seed Doctors
    for doc_dict in DEFAULT_DOCTORS_DATA:
        existing = db.query(models.Doctor).filter(models.Doctor.doctor_id == doc_dict["doctor_id"]).first()
        if not existing:
            doc = models.Doctor(**doc_dict)
            db.add(doc)
        else:
            # Update attributes
            existing.specialization = doc_dict["specialization"]
            existing.department = doc_dict["department"]
            existing.hospital_id = doc_dict["hospital_id"]
            existing.room_number = doc_dict["room_number"]
            existing.floor_number = doc_dict["floor_number"]
            existing.availability_status = doc_dict["availability_status"]
            existing.consultation_days = doc_dict["consultation_days"]
            existing.consultation_time = doc_dict["consultation_time"]
            existing.is_active = True
    db.commit()

    # 3. Seed Routing Rules
    for r_dict in DEFAULT_ROUTING_RULES:
        existing_rule = db.query(models.SymptomSpecializationRule).filter(
            models.SymptomSpecializationRule.rule_id == r_dict["rule_id"]
        ).first()
        if not existing_rule:
            rule = models.SymptomSpecializationRule(
                rule_id=r_dict["rule_id"],
                symptom_category=r_dict["symptom_category"],
                keywords_or_conditions=r_dict["keywords"],
                recommended_specialization=r_dict["recommended_specialization"],
                recommended_department=r_dict["recommended_department"],
                priority=r_dict["priority"],
                is_active=True
            )
            db.add(rule)
        else:
            existing_rule.keywords_or_conditions = r_dict["keywords"]
            existing_rule.recommended_specialization = r_dict["recommended_specialization"]
            existing_rule.recommended_department = r_dict["recommended_department"]
            existing_rule.priority = r_dict["priority"]
            existing_rule.is_active = True
    db.commit()
    logger.info("Doctor routing rules and master doctors verified/seeded.")


class DoctorRoutingService:
    """
    AI-Assisted & Rule-Controlled Doctor and Department Recommendation Engine.
    Evaluates structured intake symptoms against medical specialization rules.
    """

    @classmethod
    def match_specialization_rule(
        cls,
        db: Session,
        text_corpus: str,
        consultation_mode: str = "MODERN"
    ) -> tuple[models.SymptomSpecializationRule, str]:
        """
        Match aggregated symptom text against active symptom specialization rules.
        Returns the highest-priority matching rule and a user-friendly match reason.
        """
        # Ensure rules exist in DB
        rules = db.query(models.SymptomSpecializationRule).filter(
            models.SymptomSpecializationRule.is_active == True
        ).order_by(models.SymptomSpecializationRule.priority.desc()).all()

        if not rules:
            seed_hospital_and_routing_data(db)
            rules = db.query(models.SymptomSpecializationRule).filter(
                models.SymptomSpecializationRule.is_active == True
            ).order_by(models.SymptomSpecializationRule.priority.desc()).all()

        # If visit was specifically conducted in Ayurvedic / AYUSH mode
        if consultation_mode == "AYUSH":
            ayush_rule = next((r for r in rules if r.recommended_department == "Ayurvedic OPD"), None)
            if ayush_rule:
                return ayush_rule, "Your intake was conducted for Ayurvedic consultation and holistic health assessment."

        text_lower = (text_corpus or "").lower()

        # Check rules in order of descending priority
        best_match = None
        best_matched_keyword = None
        max_score = -1

        for rule in rules:
            keywords = rule.keywords_or_conditions or []
            matched_count = 0
            first_kw = None
            for kw in keywords:
                if kw.lower() in text_lower:
                    matched_count += 1
                    if not first_kw:
                        first_kw = kw

            if matched_count > 0:
                score = (rule.priority * 10) + matched_count
                if score > max_score:
                    max_score = score
                    best_match = rule
                    best_matched_keyword = first_kw

        if best_match and best_match.recommended_department != "General Medicine":
            reason = f"Your reported responses indicate a {best_match.symptom_category.lower()}-related concern ({best_matched_keyword})."
            return best_match, reason

        # Fallback to General Medicine
        gen_med_rule = next((r for r in rules if r.recommended_department == "General Medicine"), None)
        if gen_med_rule:
            return gen_med_rule, "Based on your reported symptoms, general clinical evaluation is recommended."

        # Ultimate fallback
        dummy_rule = models.SymptomSpecializationRule(
            rule_id="RULE-DEFAULT",
            symptom_category="General Medicine",
            recommended_specialization="General Medicine",
            recommended_department="General Medicine",
            keywords_or_conditions=[],
            priority=1
        )
        return dummy_rule, "Please consult General Medicine for comprehensive initial assessment."

    @classmethod
    def get_active_doctor_for_department(
        cls,
        db: Session,
        department: str,
        hospital_id: str = "HOSP-001"
    ) -> Optional[models.Doctor]:
        """Find an active, available doctor assigned to the target department."""
        dept_clean = department.strip().lower()

        # 1. Exact department match at this hospital
        doctor = db.query(models.Doctor).filter(
            func.lower(models.Doctor.department) == dept_clean,
            models.Doctor.hospital_id == hospital_id,
            models.Doctor.is_active == True
        ).first()

        if not doctor:
            # 2. Exact department match across any hospital
            doctor = db.query(models.Doctor).filter(
                func.lower(models.Doctor.department) == dept_clean,
                models.Doctor.is_active == True
            ).first()

        if not doctor:
            # 3. Partial match (e.g. "Ayurvedic" matching "Ayurvedic OPD")
            doctor = db.query(models.Doctor).filter(
                models.Doctor.department.ilike(f"%{dept_clean}%"),
                models.Doctor.is_active == True
            ).first()

        if not doctor:
            # Fallback to General Medicine doctor (DOC107)
            doctor = db.query(models.Doctor).filter(
                models.Doctor.doctor_id == "DOC107"
            ).first()

        return doctor

    @classmethod
    def generate_recommendation_for_visit(
        cls,
        db: Session,
        visit_id: str,
        hospital_id: str = "HOSP-001"
    ) -> schemas.DoctorRecommendationResponse:
        """
        Generate or fetch an existing doctor recommendation for a completed visit.
        Analyzes clinical history, triage status, and matches with master doctor schedule.
        """
        # 1. Check if an active recommendation already exists
        existing_rec = db.query(models.VisitDoctorRecommendation).filter(
            models.VisitDoctorRecommendation.visit_id == visit_id
        ).order_by(models.VisitDoctorRecommendation.id.desc()).first()

        visit = db.query(models.Visit).filter(models.Visit.visit_id == visit_id).first()
        hospital = db.query(models.Hospital).filter(models.Hospital.hospital_id == hospital_id).first()
        hospital_name = hospital.hospital_name if hospital else "MediKiosk Demo Hospital"

        # If visit not found, return a default safe recommendation
        if not visit:
            doc = cls.get_active_doctor_for_department(db, "General Medicine", hospital_id)
            return schemas.DoctorRecommendationResponse(
                recommendation_id=f"REC-{uuid.uuid4().hex[:8].upper()}",
                visit_id=visit_id or "VIS-000001",
                hospital_id=hospital_id,
                hospital_name=hospital_name,
                recommended_department="General Medicine",
                recommended_specialization="General Medicine",
                doctor_id=doc.doctor_id if doc else "DOC107",
                doctor_name=doc.name if doc else "Dr. Suresh Babu",
                room_number=doc.room_number if doc else "201",
                floor_number=doc.floor_number if doc else "2nd Floor",
                availability_status=doc.availability_status if doc else "AVAILABLE",
                consultation_days=doc.consultation_days if doc else "Mon-Sat",
                consultation_time=doc.consultation_time if doc else "09:00 AM - 05:00 PM",
                reason="Please proceed to General Medicine for comprehensive physician evaluation.",
                triage_alert=None,
                disclaimer="This recommendation is for hospital routing only and does not replace a doctor's diagnosis."
            )

        # 2. Extract clinical history facts
        ch = db.query(models.ClinicalHistory).filter(models.ClinicalHistory.visit_id == visit_id).first()
        h_json = ch.history_json if ch and ch.history_json else {}

        # Extract textual corpus from chief complaint, HPI, associated symptoms
        corpus_parts = []
        
        # Chief complaint
        cc = h_json.get("chief_complaint") or {}
        if isinstance(cc, dict):
            corpus_parts.append(cc.get("text", "") or cc.get("primary_complaint", ""))
        elif isinstance(cc, str):
            corpus_parts.append(cc)

        # HPI & symptoms
        hpi = h_json.get("hpi") or {}
        if isinstance(hpi, dict):
            for k, v in hpi.items():
                if isinstance(v, str):
                    corpus_parts.append(v)
                elif isinstance(v, list):
                    corpus_parts.extend([str(item) for item in v])

        # Additional symptom array
        symps = h_json.get("associated_symptoms") or []
        if isinstance(symps, list):
            corpus_parts.extend([str(s) for s in symps])

        # AYUSH details if present
        ayush_hist = h_json.get("ayush_history") or {}
        if isinstance(ayush_hist, dict):
            corpus_parts.append(str(ayush_hist.get("current_complaint", {})))

        consultation_mode = "AYUSH" if (visit.department and "AYURVED" in visit.department.upper()) or ayush_hist else "MODERN"
        text_corpus = " ".join([p for p in corpus_parts if p])

        # 3. Match rule
        rule, reason = cls.match_specialization_rule(db, text_corpus, consultation_mode=consultation_mode)

        # 4. Check Red-Flag Emergency Status
        triage_flag = visit.priority or "NORMAL"
        triage_alert = None
        if triage_flag in ("HIGH", "EMERGENCY", "RED") or h_json.get("triage_flag") == "RED" or (h_json.get("triage", {}) or {}).get("flag") == "RED":
            triage_alert = "EMERGENCY ALERT: Acute high-priority symptoms detected. Please notify hospital staff immediately for urgent triage assistance."

        # 5. Query Active Doctor
        doctor = cls.get_active_doctor_for_department(db, rule.recommended_department, hospital_id)

        rec_id = existing_rec.recommendation_id if existing_rec else f"REC-{uuid.uuid4().hex[:8].upper()}"

        # 6. Save or update recommendation in DB
        if existing_rec:
            existing_rec.specialization = rule.recommended_specialization
            existing_rec.department = rule.recommended_department
            existing_rec.doctor_id = doctor.doctor_id if doctor else None
            existing_rec.room_number = doctor.room_number if doctor else "201"
            existing_rec.floor_number = doctor.floor_number if doctor else "2nd Floor"
            existing_rec.reason = reason
            existing_rec.triage_alert = triage_alert
            rec_obj = existing_rec
        else:
            rec_obj = models.VisitDoctorRecommendation(
                recommendation_id=rec_id,
                visit_id=visit_id,
                hospital_id=hospital_id,
                specialization=rule.recommended_specialization,
                department=rule.recommended_department,
                doctor_id=doctor.doctor_id if doctor else None,
                room_number=doctor.room_number if doctor else "201",
                floor_number=doctor.floor_number if doctor else "2nd Floor",
                reason=reason,
                triage_alert=triage_alert,
                recommendation_status="SUGGESTED",
                created_at=datetime.datetime.utcnow()
            )
            db.add(rec_obj)
            
        # Ensure visit is assigned to the routed doctor & department
        if doctor:
            visit.doctor_id = doctor.doctor_id
            visit.department = rule.recommended_department
            
        db.commit()

        return schemas.DoctorRecommendationResponse(
            recommendation_id=rec_obj.recommendation_id,
            visit_id=visit.visit_id,
            hospital_id=hospital_id,
            hospital_name=hospital_name,
            recommended_department=rec_obj.department,
            recommended_specialization=rec_obj.specialization,
            doctor_id=doctor.doctor_id if doctor else "DOC107",
            doctor_name=doctor.name if doctor else "Dr. Suresh Babu",
            room_number=rec_obj.room_number or "201",
            floor_number=rec_obj.floor_number or "2nd Floor",
            availability_status=doctor.availability_status if doctor else "AVAILABLE",
            consultation_days=doctor.consultation_days if doctor else "Mon-Sat",
            consultation_time=doctor.consultation_time if doctor else "09:00 AM - 05:00 PM",
            reason=rec_obj.reason,
            triage_alert=rec_obj.triage_alert,
            disclaimer="This recommendation is for hospital routing only and does not replace a doctor's diagnosis.",
            created_at=rec_obj.created_at
        )

    @classmethod
    def evaluate_raw_symptoms(
        cls,
        db: Session,
        payload: schemas.DoctorRecommendationEvaluateRequest
    ) -> schemas.DoctorRecommendationResponse:
        """Evaluate raw symptoms payload for instant routing preview."""
        hospital_id = payload.hospital_id or "HOSP-001"
        hospital = db.query(models.Hospital).filter(models.Hospital.hospital_id == hospital_id).first()
        hospital_name = hospital.hospital_name if hospital else "MediKiosk Demo Hospital"

        corpus_list = []
        if payload.chief_complaint:
            corpus_list.append(payload.chief_complaint)
        if payload.hpi:
            corpus_list.append(payload.hpi)
        if payload.symptoms:
            corpus_list.extend(payload.symptoms)

        text_corpus = " ".join(corpus_list)
        rule, reason = cls.match_specialization_rule(db, text_corpus, consultation_mode=payload.consultation_mode or "MODERN")
        doctor = cls.get_active_doctor_for_department(db, rule.recommended_department, hospital_id)

        triage_alert = None
        if payload.triage_flag in ("RED", "HIGH", "EMERGENCY"):
            triage_alert = "EMERGENCY ALERT: Urgent symptoms detected. Please report to the emergency triage counter immediately."

        return schemas.DoctorRecommendationResponse(
            recommendation_id=f"REC-{uuid.uuid4().hex[:8].upper()}",
            visit_id=payload.visit_id or "VIS-PREVIEW",
            hospital_id=hospital_id,
            hospital_name=hospital_name,
            recommended_department=rule.recommended_department,
            recommended_specialization=rule.recommended_specialization,
            doctor_id=doctor.doctor_id if doctor else "DOC107",
            doctor_name=doctor.name if doctor else "Dr. Suresh Babu",
            room_number=doctor.room_number if doctor else "201",
            floor_number=doctor.floor_number if doctor else "2nd Floor",
            availability_status=doctor.availability_status if doctor else "AVAILABLE",
            consultation_days=doctor.consultation_days if doctor else "Mon-Sat",
            consultation_time=doctor.consultation_time if doctor else "09:00 AM - 05:00 PM",
            reason=reason,
            triage_alert=triage_alert,
            disclaimer="This recommendation is for hospital routing only and does not replace a doctor's diagnosis."
        )
