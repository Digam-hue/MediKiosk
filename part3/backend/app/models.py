import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.database import Base

# pgvector is optional — if the extension is not yet installed the import
# will still succeed; the Embedding table degrades to a Text column.
try:
    from pgvector.sqlalchemy import Vector
    _VECTOR_TYPE = Vector(384)
except Exception:
    Vector = None
    _VECTOR_TYPE = Text

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # PATIENT, DOCTOR, PHARMACIST, STAFF
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), nullable=True)
    doctor_id = Column(String(50), ForeignKey("doctors.doctor_id"), nullable=True)
    pharmacist_id = Column(String(50), ForeignKey("pharmacists.pharmacist_id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="user", uselist=False)
    doctor = relationship("Doctor", back_populates="user", uselist=False)
    pharmacist = relationship("Pharmacist", back_populates="user", uselist=False)


class Hospital(Base):
    __tablename__ = "hospitals"

    id = Column(Integer, primary_key=True, index=True)
    hospital_id = Column(String(50), unique=True, index=True, nullable=False)
    hospital_name = Column(String(200), nullable=False)
    address = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    doctors = relationship("Doctor", back_populates="hospital")
    recommendations = relationship("VisitDoctorRecommendation", back_populates="hospital")


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    specialization = Column(String(100), nullable=True)
    department = Column(String(100), nullable=False, default="General Medicine")
    hospital_id = Column(String(50), ForeignKey("hospitals.hospital_id"), nullable=True)
    room_number = Column(String(50), nullable=True)
    floor_number = Column(String(50), nullable=True)
    availability_status = Column(String(50), default="AVAILABLE")
    consultation_days = Column(String(100), default="Mon-Sat")
    consultation_time = Column(String(100), default="09:00 AM - 05:00 PM")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    hospital = relationship("Hospital", back_populates="doctors")
    user = relationship("User", back_populates="doctor", uselist=False)
    visits = relationship("Visit", back_populates="doctor")
    recommendations = relationship("VisitDoctorRecommendation", back_populates="doctor")


class Pharmacist(Base):
    __tablename__ = "pharmacists"

    id = Column(Integer, primary_key=True, index=True)
    pharmacist_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)

    user = relationship("User", back_populates="pharmacist", uselist=False)


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(50), unique=True, index=True, nullable=False)  # e.g., PAT-000001
    name = Column(String(100), nullable=False)
    date_of_birth = Column(String(20), nullable=True)
    gender = Column(String(20), nullable=True)
    phone = Column(String(20), nullable=True)
    preferred_language = Column(String(50), default="English")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="patient", uselist=False)
    visits = relationship("Visit", back_populates="patient", order_by="desc(Visit.visit_date)")
    documents = relationship("Document", back_populates="patient")
    prescriptions = relationship("Prescription", back_populates="patient")
    embeddings = relationship("Embedding", back_populates="patient")


class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(String(50), unique=True, index=True, nullable=False)  # e.g., VIS-000001
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), index=True, nullable=False)
    doctor_id = Column(String(50), ForeignKey("doctors.doctor_id"), index=True, nullable=True)
    department = Column(String(100), default="General Medicine")
    visit_date = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    status = Column(String(20), default="WAITING", index=True)  # WAITING, IN_PROGRESS, COMPLETED
    priority = Column(String(20), default="NORMAL", index=True)  # NORMAL, HIGH, EMERGENCY
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="visits")
    doctor = relationship("Doctor", back_populates="visits")
    clinical_history = relationship("ClinicalHistory", back_populates="visit", uselist=False)
    documents = relationship("Document", back_populates="visit")
    prescriptions = relationship("Prescription", back_populates="visit")
    doctor_recommendations = relationship("VisitDoctorRecommendation", back_populates="visit", cascade="all, delete-orphan")


class ClinicalHistory(Base):
    __tablename__ = "clinical_histories"

    id = Column(Integer, primary_key=True, index=True)
    visit_id = Column(String(50), ForeignKey("visits.visit_id"), unique=True, index=True, nullable=False)
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), index=True, nullable=False)
    history_json = Column(JSONB, nullable=False, default={})
    source = Column(String(50), default="Part1_Engine")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    visit = relationship("Visit", back_populates="clinical_history")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String(50), unique=True, index=True, nullable=False)  # e.g., DOC-000001
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), index=True, nullable=False)
    visit_id = Column(String(50), ForeignKey("visits.visit_id"), index=True, nullable=True)
    document_type = Column(String(50), index=True, nullable=False)  # LAB_REPORT, XRAY, PRESCRIPTION, DISCHARGE_SUMMARY
    document_date = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    raw_text = Column(Text, nullable=True)
    structured_data = Column(JSONB, nullable=True, default={})
    ocr_confidence = Column(Float, default=1.0)
    extraction_confidence = Column(Float, default=1.0)
    verification_required = Column(Boolean, default=False)
    verified = Column(Boolean, default=True)
    file_reference = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="documents")
    visit = relationship("Visit", back_populates="documents")


class Prescription(Base):
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(String(50), unique=True, index=True, nullable=False)  # e.g., RX-000001
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), index=True, nullable=False)
    visit_id = Column(String(50), ForeignKey("visits.visit_id"), index=True, nullable=False)
    doctor_id = Column(String(50), ForeignKey("doctors.doctor_id"), nullable=False)
    status = Column(String(20), default="DRAFT", index=True)  # DRAFT, FINAL, CANCELLED
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="prescriptions")
    visit = relationship("Visit", back_populates="prescriptions")
    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")


class PrescriptionItem(Base):
    __tablename__ = "prescription_items"

    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(String(50), ForeignKey("prescriptions.prescription_id"), index=True, nullable=False)
    medicine_name = Column(String(100), nullable=False)
    dose = Column(String(50), nullable=False)
    route = Column(String(50), default="Oral")
    frequency = Column(String(50), nullable=False)  # e.g., BD, TDS, Twice daily
    duration = Column(String(50), nullable=False)   # e.g., 3 days
    instructions = Column(String(255), nullable=True, default="After food")

    prescription = relationship("Prescription", back_populates="items")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False, index=True)
    target_id = Column(String(50), nullable=True, index=True)
    details = Column(JSONB, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class Embedding(Base):
    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), index=True, nullable=False)
    visit_id = Column(String(50), ForeignKey("visits.visit_id"), index=True, nullable=True)
    document_id = Column(String(50), ForeignKey("documents.document_id"), index=True, nullable=True)
    source_type = Column(String(50), nullable=False)  # CLINICAL_HISTORY, DOCUMENT, DOCTOR_NOTE
    content = Column(Text, nullable=False)
    embedding = Column(_VECTOR_TYPE, nullable=True)  # pgvector when available

    patient = relationship("Patient", back_populates="embeddings")


class SymptomSpecializationRule(Base):
    __tablename__ = "symptom_specialization_rules"

    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(String(50), unique=True, index=True, nullable=False)
    symptom_category = Column(String(100), index=True, nullable=False)
    keywords_or_conditions = Column(JSONB, nullable=False)  # list of keywords/conditions
    recommended_specialization = Column(String(100), nullable=False)
    recommended_department = Column(String(100), nullable=False)
    priority = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class VisitDoctorRecommendation(Base):
    __tablename__ = "visit_doctor_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(String(50), unique=True, index=True, nullable=False)
    visit_id = Column(String(50), ForeignKey("visits.visit_id"), index=True, nullable=False)
    hospital_id = Column(String(50), ForeignKey("hospitals.hospital_id"), nullable=True)
    specialization = Column(String(100), nullable=False)
    department = Column(String(100), nullable=False)
    doctor_id = Column(String(50), ForeignKey("doctors.doctor_id"), nullable=True)
    room_number = Column(String(50), nullable=True)
    floor_number = Column(String(50), nullable=True)
    reason = Column(Text, nullable=False)
    triage_alert = Column(String(50), nullable=True)
    recommendation_status = Column(String(50), default="SUGGESTED")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    visit = relationship("Visit", back_populates="doctor_recommendations")
    hospital = relationship("Hospital", back_populates="recommendations")
    doctor = relationship("Doctor", back_populates="recommendations")


# Explicit composite / performance indices
Index("idx_visits_patient_date", Visit.patient_id, Visit.visit_date.desc())
Index("idx_docs_patient_type", Document.patient_id, Document.document_type)
Index("idx_prescriptions_patient", Prescription.patient_id, Prescription.status)
Index("idx_rec_visit", VisitDoctorRecommendation.visit_id)
Index("idx_rules_category", SymptomSpecializationRule.symptom_category, SymptomSpecializationRule.is_active)
