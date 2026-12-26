"""
API Routes for PharmaVision-AI

Endpoints:
- POST /analyze - Analyze medical packaging text
- POST /ocr - Extract text from image using OCR
- GET /samples - Get sample texts for testing
- GET /samples/{sample_id} - Get specific sample
- GET /health - Health check
"""

import csv
import io
import json
import time
from datetime import date, datetime, timezone
import logging
import os
from typing import Optional
import re
from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, File, Query, status
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from .models import (
    AnalyzeRequest,
    AnalyzeResponse,
    SamplesResponse,
    SampleTextResponse,
    SampleInfo,
    HealthResponse,
    ProcessingMetadata,
    ProductInfo,
    PurposeInfo,
    InstructionInfo,
    WarningInfo,
    StorageInfo,
    EntitySummary,
    SectionSummary,
    NLPInsights,
    MedicalMatch,
    MedicationCreate,
    MedicationResponse,
    MedicationUpdate,
    RegisterRequest, LoginRequest, UserResponse, AuthResponse, HealthProfilePayload, HealthProfileResponse,
    AdminUserResponse, AdminUserUpdate, AdminPasswordReset, PasswordChangeRequest, ReminderPayload, ReminderResponse,
    PrescriptionAnalyzeRequest, PrescriptionResponse, PrescriptionItemCorrection, ActiveTreatmentPayload,
    ActiveTreatmentResponse, TreatmentStatusPayload,
    SafetyCheckRequest, SafetyCheckResponse, SafetyAlert, PreventionResponse,
    RiskPredictionRequest, RiskPredictionResponse,
    DoctorPatientCreate,
)
from database import AnalysisEvent, AuditLog, DoctorPatient, Medication, MedicationReminder, User, HealthProfile, Prescription, ActiveTreatment, get_db, make_product_key
from auth import create_token, hash_password, read_token, verify_password
from safety_client import call_safety_service

from nlp.preprocessing import preprocess_text
from nlp.entity_extractor import extract_entities
from nlp.section_classifier import classify_sections
from nlp.dosage_parser import parse_dosage
from nlp.warning_detector import detect_warnings
from nlp.llm_analyzer import analyze_with_llm
from nlp.output_formatter import format_output
from nlp.medical_matcher import get_closest_match
from data.samples import get_samples_list, get_sample, get_all_samples
from ml.predictor import ModelUnavailableError, load_model, predict_risk
from ml.schema import FEATURE_COLUMNS


router = APIRouter()


def get_current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    session = read_token(authorization.removeprefix("Bearer ").strip())
    user = db.get(User, session[0]) if session else None
    if not user or not user.is_active or user.session_version != session[1]:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return user


def get_optional_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User | None:
    """Associate public analyses with a signed-in account when a valid token is present."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    session = read_token(authorization.removeprefix("Bearer ").strip())
    user = db.get(User, session[0]) if session else None
    return user if user and user.is_active and user.session_version == session[1] else None


def public_user(user: User) -> dict:
    return {"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role}


def admin_user(user: User) -> dict:
    return {
        **public_user(user), "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def require_catalogue_admin(user: User = Depends(get_current_user)) -> User:
    """Allow administration actions only to authenticated administrator accounts."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role required")
    return user


def require_doctor(user: User = Depends(get_current_user)) -> User:
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="Accès réservé aux médecins")
    return user


def doctor_patient_data(patient: DoctorPatient) -> dict:
    return {"id": patient.id, "full_name": patient.full_name, "birth_date": patient.birth_date,
            "cin": patient.cin, "phone": patient.phone, **{field: getattr(patient, field) for field in (
                "last_name", "first_name", "sex", "email", "city", "address", "coverage", "insurance_number",
                "blood_group", "emergency_name", "emergency_relationship", "emergency_phone")}}


@router.get("/doctor/patients")
def list_doctor_patients(doctor: User = Depends(require_doctor), db: Session = Depends(get_db)):
    patients = db.scalars(select(DoctorPatient).where(DoctorPatient.doctor_id == doctor.id).order_by(DoctorPatient.full_name, DoctorPatient.id)).all()
    return [doctor_patient_data(patient) for patient in patients]


@router.post("/doctor/patients", status_code=status.HTTP_201_CREATED)
def create_doctor_patient(payload: DoctorPatientCreate, doctor: User = Depends(require_doctor), db: Session = Depends(get_db)):
    if not all(value.strip() for value in (payload.last_name, payload.first_name, payload.cin, payload.phone)):
        raise HTTPException(status_code=422, detail="Le nom, le prénom, la CIN et le téléphone sont obligatoires.")
    if payload.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", payload.email.strip()):
        raise HTTPException(status_code=422, detail="Adresse e-mail invalide.")
    if payload.birth_date:
        try:
            birth_date = date.fromisoformat(payload.birth_date)
        except ValueError:
            raise HTTPException(status_code=422, detail="Date de naissance invalide.")
        if birth_date > date.today():
            raise HTTPException(status_code=422, detail="La date de naissance ne peut pas être dans le futur.")
    values = payload.model_dump()
    values = {key: (value.strip() or None) if isinstance(value, str) else value for key, value in values.items()}
    patient = DoctorPatient(doctor_id=doctor.id, full_name=f"{values['last_name']} {values['first_name']}", **values)
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return doctor_patient_data(patient)


def log_admin_action(db: Session, admin: User, action: str, target: str | None = None, details: str | None = None) -> None:
    db.add(AuditLog(admin_id=admin.id, action=action, target=target, details=details))


@router.get("/admin/ml-model")
def admin_ml_model(_: User = Depends(require_catalogue_admin)):
    """Expose model status and limits to administrators, never clinical claims."""
    try:
        bundle = load_model()
        return {"available": True, "version": bundle.get("model_version"), "features": FEATURE_COLUMNS, "status": "pédagogique"}
    except ModelUnavailableError:
        return {"available": False, "version": None, "features": [], "status": "non entraîné"}


@router.post("/predict-risk", response_model=RiskPredictionResponse)
def prioritize_medication_alerts(payload: RiskPredictionRequest, _: User = Depends(require_catalogue_admin)):
    """Educational triage of alert-review priority, not medical risk prediction."""
    values = payload.model_dump()
    try:
        result = predict_risk(values)
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    priority = {"low": "routine", "medium": "review", "high": "priority"}.get(result["risk_level"], "review")
    factors = []
    if values["high_risk_interaction_count"]: factors.append("Interactions médicamenteuses signalées")
    if values["allergies_count"]: factors.append("Allergies déclarées")
    if values["medication_count"] >= 5: factors.append("Polymédication (5 médicaments ou plus)")
    if values["chronic_conditions_count"] >= 2: factors.append("Plusieurs maladies chroniques déclarées")
    if values["kidney_impairment"]: factors.append("Atteinte rénale déclarée")
    if values["liver_impairment"]: factors.append("Atteinte hépatique déclarée")
    return RiskPredictionResponse(
        priority_level=priority, confidence=result["confidence"], model_version=result["model_version"],
        factors=factors or ["Aucun facteur de vigilance déclaré dans cette démonstration"],
        disclaimer=("Démonstration MLOps sur données synthétiques : cette priorisation ne prédit pas une maladie "
                    "et ne remplace ni un pharmacien ni un médecin. Toute alerte doit être revue par un professionnel."),
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=422, detail="Invalid email address")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account already exists for this email")
    user = User(full_name=payload.full_name.strip(), email=email, password_hash=hash_password(payload.password), role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id, user.session_version), "user": public_user(user)}


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"token": create_token(user.id, user.session_version), "user": public_user(user)}


@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return public_user(user)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.session_version += 1
    db.commit()


@router.get("/admin/dashboard")
def admin_dashboard(_: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)):
    """Aggregated, non-sensitive operational data for the administration screen."""
    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "active_users": db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))) or 0,
        "medications": db.scalar(select(func.count()).select_from(Medication)) or 0,
        "prescriptions": db.scalar(select(func.count()).select_from(Prescription)) or 0,
        "analyses": db.scalar(select(func.count()).select_from(AnalysisEvent)) or 0,
    }


@router.get("/admin/users")
def admin_list_users(
    search: Optional[str] = Query(default=None, max_length=120), offset: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100), _: User = Depends(require_catalogue_admin), db: Session = Depends(get_db),
):
    query = select(User)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.where(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    users = db.scalars(query.order_by(User.created_at.desc(), User.id.desc()).limit(limit).offset(offset)).all()
    return {"items": [admin_user(user) for user in users], "total": total}


@router.patch("/admin/users/{user_id}", response_model=AdminUserResponse)
def admin_update_user(
    user_id: int, payload: AdminUserUpdate, admin: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    values = payload.model_dump(exclude_none=True)
    if not values:
        raise HTTPException(status_code=422, detail="No change requested")
    if user.id == admin.id and (values.get("role") != "admin" or values.get("is_active") is False):
        raise HTTPException(status_code=400, detail="You cannot remove your own administrator access")
    if any(getattr(user, field) != value for field, value in values.items()):
        user.session_version += 1
    for field, value in values.items():
        setattr(user, field, value)
    log_admin_action(db, admin, "mise à jour utilisateur", user.email, ", ".join(values))
    db.commit()
    db.refresh(user)
    return admin_user(user)


@router.post("/admin/users/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def admin_reset_password(
    user_id: int, payload: AdminPasswordReset, admin: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.password)
    user.session_version += 1
    log_admin_action(db, admin, "réinitialisation du mot de passe", user.email)
    db.commit()


@router.delete("/admin/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_user(user_id: int, admin: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    email = user.email
    log_admin_action(db, admin, "suppression utilisateur", email)
    db.delete(user)
    db.commit()


@router.get("/admin/activity")
def admin_activity(_: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)):
    events = db.scalars(select(AnalysisEvent).order_by(AnalysisEvent.created_at.desc()).limit(30)).all()
    analyses = [{
        "id": event.id, "type": "Analyse", "source": event.source_type,
        "recognized": event.recognized,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    } for event in events]
    audits = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(30)).all()
    actions = [{
        "id": f"audit-{event.id}", "type": event.action, "source": event.target or "Administration",
        "recognized": None, "details": event.details,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    } for event in audits]
    return sorted(analyses + actions, key=lambda item: item["created_at"] or "", reverse=True)[:30]


@router.get("/admin/system-status")
def admin_system_status(_: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)):
    database_ok = True
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database_ok = False
    return {
        "database": database_ok,
        "ocr_configured": bool(os.getenv("OCR_SPACE_API_KEY")),
        "ai_configured": bool(os.getenv("GROQ_API_KEY")),
        "environment": os.getenv("APP_ENV", "development"),
    }


@router.get("/my-analyses")
def my_analyses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    events = db.scalars(select(AnalysisEvent).where(AnalysisEvent.user_id == user.id).order_by(AnalysisEvent.created_at.desc()).limit(50)).all()
    return [{
        "id": event.id, "source": event.source_type, "recognized": event.recognized,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    } for event in events]


@router.post("/account/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(payload: PasswordChangeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect")
    user.password_hash = hash_password(payload.new_password)
    user.session_version += 1
    db.commit()


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_own_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(user)
    db.commit()


@router.get("/reminders", response_model=list[ReminderResponse])
def list_reminders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reminders = db.scalars(select(MedicationReminder).where(MedicationReminder.user_id == user.id).order_by(MedicationReminder.time_of_day)).all()
    return [{"id": item.id, "medication_name": item.medication_name, "treatment_id": item.treatment_id, "time_of_day": item.time_of_day, "days": item.days or [], "enabled": item.enabled} for item in reminders]


@router.post("/reminders", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def create_reminder(payload: ReminderPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.treatment_id:
        treatment = db.get(ActiveTreatment, payload.treatment_id)
        if not treatment or treatment.user_id != user.id:
            raise HTTPException(status_code=404, detail="Traitement introuvable")
    reminder = MedicationReminder(user_id=user.id, **payload.model_dump())
    db.add(reminder); db.commit(); db.refresh(reminder)
    return {"id": reminder.id, "medication_name": reminder.medication_name, "treatment_id": reminder.treatment_id, "time_of_day": reminder.time_of_day, "days": reminder.days or [], "enabled": reminder.enabled}


@router.patch("/reminders/{reminder_id}", response_model=ReminderResponse)
def update_reminder(reminder_id: int, payload: ReminderPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reminder = db.get(MedicationReminder, reminder_id)
    if not reminder or reminder.user_id != user.id:
        raise HTTPException(status_code=404, detail="Rappel introuvable")
    for field, value in payload.model_dump().items(): setattr(reminder, field, value)
    db.commit(); db.refresh(reminder)
    return {"id": reminder.id, "medication_name": reminder.medication_name, "treatment_id": reminder.treatment_id, "time_of_day": reminder.time_of_day, "days": reminder.days or [], "enabled": reminder.enabled}


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(reminder_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reminder = db.get(MedicationReminder, reminder_id)
    if not reminder or reminder.user_id != user.id:
        raise HTTPException(status_code=404, detail="Rappel introuvable")
    db.delete(reminder); db.commit()


@router.get("/profile", response_model=HealthProfileResponse)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    return profile.as_dict() if profile else HealthProfilePayload().model_dump()


@router.put("/profile", response_model=HealthProfileResponse)
def save_profile(payload: HealthProfilePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    values = payload.model_dump()
    # Older clients send only the original allergy list; preserve richer details
    # when that list is unchanged, and never silently relabel it as no allergy.
    if profile and "allergy_status" not in payload.model_fields_set and "allergy_details" not in payload.model_fields_set and values["allergies"] == (profile.allergies or []):
        previous = profile.as_dict()
        values["allergy_status"] = previous["allergy_status"]
        values["allergy_details"] = previous["allergy_details"]
    if profile is None:
        profile = HealthProfile(user_id=user.id, **values)
        db.add(profile)
    else:
        for field, value in values.items():
            setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile.as_dict()


@router.post("/prescriptions/analyze", response_model=PrescriptionResponse, status_code=status.HTTP_201_CREATED)
async def import_prescription(payload: PrescriptionAnalyzeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Read a typed or photographed prescription, retaining the original text for review."""
    source_type = "text"
    text = (payload.text or "").strip()
    if payload.image:
        from nlp.ocr_processor import process_image_base64, is_ocr_available
        if not is_ocr_available():
            raise HTTPException(status_code=503, detail="OCR indisponible. Configurez OCR_SPACE_API_KEY pour importer une image.")
        ocr = process_image_base64(payload.image)
        if not ocr.get("success"):
            raise HTTPException(status_code=400, detail=f"Lecture de l’ordonnance impossible : {ocr.get('error', 'erreur OCR')}")
        text = ocr.get("text", "").strip()
        source_type = "image"
    if len(text) < 3:
        raise HTTPException(status_code=422, detail="Ajoutez le texte de l’ordonnance ou une image lisible.")
    from nlp.prescription_parser import extract_prescription_items
    items = extract_prescription_items(text)
    prescription_date = payload.prescription_date or None
    if prescription_date:
        try:
            date.fromisoformat(prescription_date)
        except ValueError:
            raise HTTPException(status_code=422, detail="Date d’ordonnance invalide.")
    prescription = Prescription(user_id=user.id, source_type=source_type, source_text=text, extracted_items=items,
                                prescription_date=prescription_date, prescriber=(payload.prescriber or '').strip() or None)
    db.add(prescription)
    db.commit()
    db.refresh(prescription)
    return prescription.as_dict()


@router.get("/prescriptions", response_model=list[PrescriptionResponse])
def list_prescriptions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prescriptions = db.scalars(select(Prescription).where(Prescription.user_id == user.id).order_by(Prescription.created_at.desc())).all()
    return [prescription.as_dict() for prescription in prescriptions]


@router.put("/prescriptions/{prescription_id}/items/{item_index}", response_model=PrescriptionResponse)
def correct_prescription_item(prescription_id: int, item_index: int, payload: PrescriptionItemCorrection,
                              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prescription = db.get(Prescription, prescription_id)
    if not prescription or prescription.user_id != user.id:
        raise HTTPException(status_code=404, detail="Ordonnance introuvable")
    items = list(prescription.extracted_items or [])
    if item_index < 0 or item_index >= len(items):
        raise HTTPException(status_code=404, detail="Élément introuvable")
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Le nom du médicament est obligatoire.")
    items[item_index] = {**items[item_index], **payload.model_dump(), "verification_required": True}
    prescription.extracted_items = items
    db.commit()
    db.refresh(prescription)
    return prescription.as_dict()


@router.delete("/prescriptions/{prescription_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_prescription(prescription_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prescription = db.get(Prescription, prescription_id)
    if not prescription or prescription.user_id != user.id:
        raise HTTPException(status_code=404, detail="Ordonnance introuvable")
    db.delete(prescription)
    db.commit()


@router.get("/active-treatments", response_model=list[ActiveTreatmentResponse])
def list_active_treatments(include_stopped: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(ActiveTreatment).where(ActiveTreatment.user_id == user.id)
    if not include_stopped:
        query = query.where(ActiveTreatment.status == "active")
    treatments = db.scalars(query.order_by(ActiveTreatment.created_at.desc())).all()
    return [treatment.as_dict() for treatment in treatments]


@router.get("/active-treatments/review")
def get_treatments_review(user: User = Depends(get_current_user)):
    return {"reviewed_at": user.treatments_reviewed_at.isoformat() if user.treatments_reviewed_at else None}


@router.post("/active-treatments/review")
def confirm_treatments_review(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.treatments_reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return {"reviewed_at": user.treatments_reviewed_at.isoformat()}


@router.post("/active-treatments", response_model=ActiveTreatmentResponse, status_code=status.HTTP_201_CREATED)
def add_active_treatment(payload: ActiveTreatmentPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.prescription_id:
        prescription = db.get(Prescription, payload.prescription_id)
        if not prescription or prescription.user_id != user.id:
            raise HTTPException(status_code=404, detail="Ordonnance introuvable")
    treatment = ActiveTreatment(user_id=user.id, status="active", **payload.model_dump())
    db.add(treatment)
    user.treatments_reviewed_at = None
    db.commit()
    db.refresh(treatment)
    return treatment.as_dict()


@router.patch("/active-treatments/{treatment_id}", response_model=ActiveTreatmentResponse)
def update_treatment_status(treatment_id: int, payload: TreatmentStatusPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    treatment = db.get(ActiveTreatment, treatment_id)
    if not treatment or treatment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Traitement introuvable")
    treatment.status = payload.status
    user.treatments_reviewed_at = None
    db.commit()
    db.refresh(treatment)
    return treatment.as_dict()


@router.put("/active-treatments/{treatment_id}", response_model=ActiveTreatmentResponse)
def update_active_treatment(treatment_id: int, payload: ActiveTreatmentPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    treatment = db.get(ActiveTreatment, treatment_id)
    if not treatment or treatment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Traitement introuvable")
    if payload.prescription_id:
        prescription = db.get(Prescription, payload.prescription_id)
        if not prescription or prescription.user_id != user.id:
            raise HTTPException(status_code=404, detail="Ordonnance introuvable")
    for field, value in payload.model_dump().items():
        setattr(treatment, field, value)
    user.treatments_reviewed_at = None
    db.commit()
    db.refresh(treatment)
    return treatment.as_dict()


@router.delete("/active-treatments/{treatment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_active_treatment(treatment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    treatment = db.get(ActiveTreatment, treatment_id)
    if not treatment or treatment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Traitement introuvable")
    db.delete(treatment)
    user.treatments_reviewed_at = None
    db.commit()


@router.post("/safety/check", response_model=SafetyCheckResponse)
def check_medication_safety(payload: SafetyCheckRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return explainable safety signals for declared treatments; never a diagnosis."""
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    treatments = db.scalars(select(ActiveTreatment).where(
        ActiveTreatment.user_id == user.id, ActiveTreatment.status == "active"
    )).all()
    treatment_data = [treatment.as_dict() for treatment in treatments]
    if payload.active_ingredient and payload.active_ingredient.strip() and not (payload.name and payload.name.strip()):
        raise HTTPException(status_code=422, detail="Indiquez aussi le nom du médicament à examiner.")
    candidate = payload.model_dump() if payload.name and payload.name.strip() else None
    if candidate:
        # A commercial name may have several catalogue entries or formulations.
        ingredients = db.scalars(select(Medication.active_ingredient).where(
            func.lower(Medication.name) == payload.name.strip().lower()
        )).all()
        candidate["active_ingredient"] = ", ".join(filter(None, [
            candidate.get("active_ingredient"), *ingredients
        ]))
    missing = ["Les règles disponibles ne couvrent pas toutes les allergies ni les interactions : cette recherche reste toujours incomplète."]
    profile_data = profile.as_dict() if profile else {}
    if profile_data.get("allergy_status") not in {"declared", "none_known"}:
        missing.append("Les allergies ne sont pas renseignées ou leur statut est inconnu.")
    if profile_data.get("current_treatments"):
        missing.append("D’anciennes saisies du dossier ne sont pas incluses dans la liste active ; vérifiez-les dans Traitements.")
    missing_ingredients = [item.get("name") or "Produit sans nom" for item in treatment_data + ([candidate] if candidate else []) if not (item.get("active_ingredient") or "").strip()]
    if missing_ingredients:
        missing.append("Substance active non renseignée pour : " + ", ".join(missing_ingredients) + ". Les règles qui en dépendent peuvent manquer des alertes.")
    checked = len(treatment_data) + (1 if candidate else 0)
    alerts = []
    if checked:
        safety_result = call_safety_service("/check", {"profile": profile_data, "treatments": treatment_data, "candidate": candidate})
        if not isinstance(safety_result, dict) or not isinstance(safety_result.get("alerts"), list):
            raise HTTPException(status_code=503, detail="Vérification impossible : réponse du service de sécurité invalide.")
        try:
            alerts = [SafetyAlert.model_validate(item) for item in safety_result["alerts"]]
        except (ValueError, TypeError):
            raise HTTPException(status_code=503, detail="Vérification impossible : alertes du service de sécurité invalides.")
    else:
        missing.append("Aucun traitement actif ni médicament à examiner n’a été renseigné.")
    return {
        "alerts": alerts,
        "checked_treatments": checked,
        "check_status": "incomplete" if checked else "impossible",
        "missing_information": missing,
        "disclaimer": "Vérification limitée : les interactions et allergies ne sont pas toutes couvertes. Une absence d’alerte ne garantit pas l’absence de risque. Demandez conseil à un médecin ou un pharmacien. Ne commencez, n’arrêtez ou ne modifiez jamais un traitement sur cette seule base.",
    }


@router.get("/prevention/advice", response_model=PreventionResponse)
def get_prevention_advice(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Provide prevention reminders, never disease prediction or treatment changes."""
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    treatments = db.scalars(select(ActiveTreatment).where(
        ActiveTreatment.user_id == user.id, ActiveTreatment.status == "active"
    )).all()
    safety_result = call_safety_service("/prevention-advice", {
        "profile": profile.as_dict() if profile else {},
        "treatments": [item.as_dict() for item in treatments],
    })
    return {
        "advice": safety_result.get("advice", []),
        "disclaimer": "Ces conseils de prévention sont généraux et basés sur vos informations déclarées. Ils ne constituent ni un diagnostic, ni une recommandation médicale personnalisée.",
    }


@router.get("/prevention/personalized")
def personalized_prevention(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return non-diagnostic prevention discussion points from declared profile data."""
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    if not profile:
        return {"age": None, "points": [], "profile_complete": False, "disclaimer": "Complétez votre dossier pour obtenir des repères de prévention généraux."}
    age = None
    try:
        born = date.fromisoformat(profile.birth_date) if profile.birth_date else None
        if born:
            today = date.today()
            age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    except ValueError:
        pass
    family = profile.family_history or []
    chronic = profile.chronic_conditions or []
    points = []
    categories = [
        (("diab",), "Antécédent de diabète déclaré", "Parlez à un professionnel d’un suivi préventif adapté et des habitudes favorables à la santé."),
        (("hypertension", "cardiaque", "cardio", "infarctus", "avc"), "Antécédent cardiovasculaire déclaré", "Discutez d’un bilan préventif adapté avec un professionnel de santé."),
        (("cancer", "tumeur"), "Cancer ou tumeur mentionné dans le dossier", "Discutez de vos antécédents et du suivi adapté à votre situation avec un professionnel de santé."),
        (("asthme", "respiratoire", "poumon"), "Antécédent respiratoire déclaré", "Discutez des mesures de prévention et des symptômes qui doivent motiver une consultation."),
    ]
    for keywords, title, action in categories:
        matched_family = [value for value in family if any(keyword in value.lower() for keyword in keywords)]
        matched_chronic = [value for value in chronic if any(keyword in value.lower() for keyword in keywords)]
        basis = (["Antécédent familial déclaré : " + ", ".join(matched_family)] if matched_family else []) + (["Maladie chronique déclarée : " + ", ".join(matched_chronic)] if matched_chronic else [])
        if basis:
            points.append({"title": title, "action": action, "based_on": " ; ".join(basis)})
    if age is not None and age >= 40:
        points.append({"title": "Suivi préventif à revoir régulièrement", "action": "Votre âge est une occasion de faire le point avec un professionnel sur les examens préventifs adaptés à votre situation.", "based_on": f"Âge calculé à partir de la date de naissance déclarée : {age} ans."})
    if profile.biological_sex:
        points.append({"title": "Prévention adaptée à votre situation", "action": "Le sexe biologique, l’âge et les antécédents peuvent influencer les sujets de prévention à discuter avec un professionnel.", "based_on": "Sexe biologique renseigné dans le dossier."})
    return {
        "age": age, "points": points, "profile_complete": bool(profile.birth_date or profile.family_history or profile.chronic_conditions),
        "disclaimer": "Ces repères sont informatifs : ils ne prédisent ni ne diagnostiquent une maladie. Seul un professionnel de santé peut évaluer votre situation et recommander un dépistage.",
    }


@router.get("/safety/personalized-summary")
def personalized_safety_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Patient-facing safety message without exposing ML scores or clinical predictions."""
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    treatments = db.scalars(select(ActiveTreatment).where(
        ActiveTreatment.user_id == user.id, ActiveTreatment.status == "active"
    )).all()
    factors = []
    if len(treatments) >= 5:
        factors.append("plusieurs traitements actifs")
    if profile and profile.allergies:
        factors.append("allergies déclarées")
    if profile and profile.kidney_impairment:
        factors.append("problème rénal déclaré")
    if profile and profile.liver_impairment:
        factors.append("problème hépatique déclaré")
    if profile and len(profile.chronic_conditions or []) >= 2:
        factors.append("plusieurs maladies chroniques déclarées")
    return {
        "review_recommended": bool(factors),
        "factors": factors,
        "message": (
            "Certains éléments de votre dossier méritent une vérification avec un pharmacien avant tout changement de traitement."
            if factors else "Les informations déclarées ne permettent pas d’exclure un risque. Discutez de vos traitements avec un médecin ou un pharmacien."
        ),
        "disclaimer": "Ce repère ne constitue pas un diagnostic et ne remplace pas l’analyse d’un professionnel de santé.",
    }


@router.get("/medications", response_model=list[MedicationResponse])
def list_medications(
    search: Optional[str] = Query(default=None, min_length=1),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_catalogue_admin),
):
    """List catalogue entries, optionally filtered by name, brand or active ingredient."""
    query = select(Medication).order_by(Medication.name).limit(limit).offset(offset)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(
            Medication.name.ilike(pattern),
            Medication.brand.ilike(pattern),
            Medication.active_ingredient.ilike(pattern),
        ))
    return [medication.as_dict(include_id=True) for medication in db.scalars(query).all()]


@router.get("/medications/{medication_id}", response_model=MedicationResponse)
def get_medication(medication_id: int, db: Session = Depends(get_db), _: User = Depends(require_catalogue_admin)):
    medication = db.get(Medication, medication_id)
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    return medication.as_dict(include_id=True)


@router.post("/medications", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED)
def create_medication(
    payload: MedicationCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_catalogue_admin),
):
    values = payload.model_dump()
    if not values.get("product_key"):
        values["product_key"] = make_product_key(
            values["name"], values.get("dosage"), values.get("form"),
            values.get("presentation"), values.get("active_ingredient"),
        )
    medication = Medication(**values)
    db.add(medication)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A medication with this product key already exists")
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Unable to write medication catalogue")
        raise HTTPException(
            status_code=503,
            detail="La base de données est indisponible ou en lecture seule. Redémarrez Docker Desktop puis réessayez.",
        )
    db.refresh(medication)
    log_admin_action(db, admin, "ajout médicament", medication.name)
    db.commit()
    return medication.as_dict(include_id=True)


@router.put("/medications/{medication_id}", response_model=MedicationResponse)
def update_medication(
    medication_id: int,
    payload: MedicationUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_catalogue_admin),
):
    medication = db.get(Medication, medication_id)
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(medication, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A medication with this product key already exists")
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Unable to update medication catalogue")
        raise HTTPException(
            status_code=503,
            detail="La base de données est indisponible ou en lecture seule. Redémarrez Docker Desktop puis réessayez.",
        )
    db.refresh(medication)
    log_admin_action(db, admin, "modification médicament", medication.name)
    db.commit()
    return medication.as_dict(include_id=True)


@router.delete("/medications/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medication(
    medication_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_catalogue_admin),
):
    medication = db.get(Medication, medication_id)
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    name = medication.name
    db.delete(medication)
    log_admin_action(db, admin, "suppression médicament", name)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Unable to delete medication catalogue entry")
        raise HTTPException(
            status_code=503,
            detail="La base de données est indisponible ou en lecture seule. Redémarrez Docker Desktop puis réessayez.",
        )


@router.post("/admin/medications/import")
async def import_medications(
    file: UploadFile = File(...), admin: User = Depends(require_catalogue_admin), db: Session = Depends(get_db)
):
    """Import a JSON, CSV or XLSX catalogue. Invalid rows are reported, not written."""
    filename = (file.filename or "").lower()
    content = await file.read()
    try:
        if filename.endswith(".json"):
            rows = json.loads(content.decode("utf-8"))
            if isinstance(rows, dict):
                rows = rows.get("medications", rows.get("items", []))
        elif filename.endswith(".csv"):
            rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
        elif filename.endswith(".xlsx"):
            import pandas as pd
            rows = pd.read_excel(io.BytesIO(content)).fillna("").to_dict(orient="records")
        else:
            raise HTTPException(status_code=422, detail="Formats acceptés : JSON, CSV ou XLSX")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Fichier illisible : {exc}") from exc
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=422, detail="Le fichier ne contient aucun médicament")

    medications = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise HTTPException(status_code=422, detail=f"Ligne {index} invalide")
        raw = {key: value for key, value in row.items() if key in MedicationCreate.model_fields and value not in (None, "")}
        if isinstance(raw.get("keywords"), str):
            raw["keywords"] = [value.strip() for value in raw["keywords"].split(",") if value.strip()]
        try:
            values = MedicationCreate(**raw).model_dump()
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Ligne {index} invalide : {exc}") from exc
        values["product_key"] = values.get("product_key") or make_product_key(
            values["name"], values.get("dosage"), values.get("form"), values.get("presentation"), values.get("active_ingredient")
        )
        medications.append(Medication(**values))
    try:
        db.add_all(medications)
        log_admin_action(db, admin, "import catalogue", file.filename, f"{len(medications)} médicament(s)")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Une fiche existe déjà (clé produit dupliquée)") from exc
    return {"imported": len(medications)}


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    """
    Analyze medical packaging text through the NLP pipeline.
    
    Performs:
    1. Text preprocessing and cleaning
    2. Entity extraction (drug names, dosages, warnings, etc.)
    3. Section classification
    4. Dosage parsing
    5. Warning detection
    6. Medical Product Matching (Fuzzy Logic)
    7. LLM semantic analysis (optional)
    8. Structured output generation
    """
    try:
        start_time = time.time()
        
        # Step 1: Preprocess text
        preprocessed = preprocess_text(request.text)
        cleaned_text = preprocessed['cleaned']
        
        # Step 2: Extract entities
        entities = extract_entities(cleaned_text)
        
        # Step 2.5: Find closest medical match
        closest_match = get_closest_match(cleaned_text)
        
        # Step 3: Classify sections
        sections = classify_sections(cleaned_text)
        
        # Step 4: Parse dosage instructions
        dosage = parse_dosage(cleaned_text)
        
        # Step 5: Detect warnings
        warnings = detect_warnings(cleaned_text)
        
        # Step 6: LLM analysis (if requested)
        llm_analysis = None
        if request.use_llm:
            try:
                llm_analysis = analyze_with_llm(
                    cleaned_text,
                    entities,
                    sections.get('sections'),
                    dosage,
                    warnings
                )
            except Exception as e:
                # LLM is optional, continue without it
                llm_analysis = {'error': str(e), 'source': 'none'}
        
        # Step 7: Format output
        result = format_output(
            request.text,
            preprocessed,
            entities,
            sections,
            dosage,
            warnings,
            llm_analysis,
            closest_match  # Pass match to formatter
        )
        
        # Add processing time
        processing_time = int((time.time() - start_time) * 1000)
        
        # Convert to response model
        response = AnalyzeResponse(
            metadata=ProcessingMetadata(
                processed_at=result['metadata']['processed_at'],
                original_length=result['metadata']['original_length'],
                cleaned_length=result['metadata']['cleaned_length'],
                languages_detected=result['metadata'].get('languages_detected', ['fr']),
                numbers_found=result['metadata'].get('numbers_found', 0),
            ),
            product=ProductInfo(**result['product']),
            closest_medical_match=MedicalMatch(**result['closest_medical_match']) if result.get('closest_medical_match') else None,
            purpose=PurposeInfo(**result['purpose']),
            instructions=InstructionInfo(**result['instructions']),
            warnings=[WarningInfo(**w) for w in result['warnings']],
            storage=StorageInfo(**result['storage']),
            entities=EntitySummary(**result['entities']),
            sections=SectionSummary(**result['sections']),
            nlp_insights=NLPInsights(**result['nlp_insights']),
            safety_summary=result['safety_summary'],
            overall_confidence=result['overall_confidence'],
        )
        # The dashboard only keeps operational metadata, never the analyzed text.
        if isinstance(db, Session):
            try:
                db.add(AnalysisEvent(source_type="text", user_id=user.id if isinstance(user, User) else None, recognized=bool(response.product.name)))
                db.commit()
            except SQLAlchemyError:
                db.rollback()
                logger.warning("Unable to record analysis telemetry", exc_info=True)
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/analyze/file")
async def analyze_file(
    file: UploadFile = File(...),
    use_llm: bool = True
):
    """
    Analyze text from an uploaded file.
    
    Accepts .txt files with medical packaging text.
    """
    # Validate file type
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="Only .txt files are supported")
    
    # Read file content
    try:
        content = await file.read()
        text = content.decode('utf-8')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")
    
    if len(text) < 10:
        raise HTTPException(status_code=400, detail="File content too short")
    
    # Analyze using the main endpoint logic
    request = AnalyzeRequest(text=text, use_llm=use_llm)
    return await analyze_text(request)


@router.post("/ocr")
async def analyze_image_ocr(
    image_data: dict,
):
    """
    Extract text from an image using OCR and analyze it.
    
    Expects JSON body with:
    - image: Base64 encoded image string
    - use_llm: Whether to use LLM analysis (optional, default True)
    
    Returns extracted text and full NLP analysis.
    """
    try:
        from nlp.ocr_processor import process_image_base64, is_ocr_available
        
        if not is_ocr_available():
            raise HTTPException(
                status_code=503,
                detail="OCR not available. Please configure OCR_SPACE_API_KEY in your .env file."
            )
        
        base64_image = image_data.get('image', '')
        use_llm = image_data.get('use_llm', True)
        
        if not base64_image:
            raise HTTPException(status_code=400, detail="No image provided")
        
        # Extract text using OCR
        ocr_result = process_image_base64(base64_image)
        
        if not ocr_result['success']:
            raise HTTPException(
                status_code=400,
                detail=f"OCR failed: {ocr_result.get('error', 'Unknown error')}"
            )
        
        extracted_text = ocr_result['text']
        
        if len(extracted_text.strip()) < 10:
            return {
                'ocr_result': ocr_result,
                'message': 'Not enough text detected. Try a clearer image.',
                'analysis': None,
            }
        
        # Run NLP analysis on extracted text
        request = AnalyzeRequest(text=extracted_text, use_llm=use_llm)
        analysis = await analyze_text(request)
        
        return {
            'ocr_result': {
                'text': extracted_text,
                'confidence': ocr_result['confidence'],
                'word_count': ocr_result['word_count'],
            },
            'analysis': analysis,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR analysis failed: {str(e)}")


@router.post("/recognize")
async def recognize_medical_product(
    image_data: dict,
):
    """
    Recognize medical product from image using OCR + NLP analysis.
    
    Uses OCR.space API to extract text from the image, then processes it through
    the NLP pipeline to extract product information.
    
    Expects JSON body with:
    - image: Base64 encoded image string
    
    Returns recognized product information.
    """
    base64_image = image_data.get('image', '')
    
    if not base64_image:
        raise HTTPException(status_code=400, detail="No image provided")

    # Primary path: cloud vision. This replaces the former local TensorFlow
    # image-matching model and keeps package recognition off the user's PC.
    from nlp.vision_analyzer import VisionAnalyzer
    vision = VisionAnalyzer()
    if vision.is_available():
        vision_result = vision.analyze_image(base64_image)
        if vision_result.get('success'):
            product = vision_result.get('product', {})
            match_text = ' '.join([
                product.get('name', ''),
                product.get('active_ingredient', ''),
                product.get('dosage', ''),
                vision_result.get('visible_text', ''),
            ])
            closest_match = get_closest_match(match_text) if match_text.strip() else None
            response = {
                'success': True,
                'recognized': vision_result.get('recognized', False),
                'source': vision_result.get('source', 'groq_vision'),
                'product': product,
                'closest_medical_match': closest_match,
                'confidence': {'overall': None},
                'vision_text': vision_result.get('visible_text', ''),
            }
            if closest_match and closest_match.get('detailed_info'):
                details = closest_match['detailed_info']
                response['detailed_info'] = details
                for key in ('instructions', 'warnings', 'storage'):
                    if details.get(key):
                        response[key] = details[key]
            return response

        # An invalid cloud response should not make the camera unusable; OCR is
        # retained below as a cloud fallback.
        logger.warning("Cloud vision unavailable, falling back to OCR: %s", vision_result.get('error'))
    
    # Use OCR + NLP analysis directly
    try:
        from nlp.ocr_processor import process_image_base64, is_ocr_available
        
        if not is_ocr_available():
            raise HTTPException(
                status_code=503,
                detail="OCR is not available. Please configure OCR_SPACE_API_KEY in your .env file."
            )
        
        # Extract text using OCR
        ocr_result = process_image_base64(base64_image)
        
        if not ocr_result['success']:
            raise HTTPException(
                status_code=400,
                detail=f"OCR failed: {ocr_result.get('error', 'Unknown error')}. Please check your OCR.space API key and try with a clearer image."
            )
        
        extracted_text = ocr_result['text']
        
        if len(extracted_text.strip()) < 10:
            return {
                'success': False,
                'recognized': False,
                'error': 'Not enough text detected from image. Please try with a clearer image.',
                'source': 'ocr_fallback',
                'ocr_result': {
                    'text': extracted_text,
                    'confidence': ocr_result.get('confidence'),
                }
            }
        
        # Run NLP analysis on extracted text
        request = AnalyzeRequest(text=extracted_text, use_llm=False)  # Disable LLM to avoid additional API costs
        analysis_response = await analyze_text(request)
        
        # Convert Pydantic model to dict
        if hasattr(analysis_response, 'dict'):
            analysis = analysis_response.dict()
        elif hasattr(analysis_response, 'model_dump'):
            analysis = analysis_response.model_dump()
        else:
            # Fallback: convert to dict manually
            analysis = {
                'recognized': getattr(analysis_response, 'recognized', False),
                'product': getattr(analysis_response, 'product', {}),
                'closest_medical_match': getattr(analysis_response, 'closest_medical_match', {}),
            }
        
        # Format OCR result response
        product_info = analysis.get('product', {}) if isinstance(analysis.get('product'), dict) else {}
        closest_match = analysis.get('closest_medical_match', {}) if isinstance(analysis.get('closest_medical_match'), dict) else {}
        
        # Determine if product was recognized (has name and closest match)
        is_recognized = bool(
            (product_info.get('name') or closest_match.get('name')) and
            (closest_match.get('name') or product_info.get('name'))
        )
        
        # Get dosage from strength if dosage not available
        dosage_value = product_info.get('dosage') or product_info.get('strength', '')
        
        # Build comprehensive response with all medical information
        response = {
            'success': True,
            'recognized': is_recognized,
            'source': 'ocr_nlp',
            'product': {
                'name': product_info.get('name', '') or closest_match.get('name', ''),
                'dosage': dosage_value or closest_match.get('dosage', ''),
                'form': product_info.get('form', '') or closest_match.get('form', ''),
                'active_ingredient': product_info.get('active_ingredient', '') or closest_match.get('active_ingredient', ''),
                'brand': closest_match.get('brand', ''),
            },
            'closest_medical_match': closest_match,
            'ocr_result': {
                'text': extracted_text,
                'confidence': ocr_result.get('confidence'),
                'word_count': ocr_result.get('word_count', 0),
            },
            'confidence': {
                'overall': None
            }
        }
        
        # Include all detailed information if available
        if closest_match.get('detailed_info'):
            detailed_info = closest_match['detailed_info']
            response['detailed_info'] = detailed_info
            
            # Add comprehensive product information
            if detailed_info.get('product'):
                response['product'].update({
                    'name': detailed_info['product'].get('name', response['product'].get('name', '')),
                    'strength': detailed_info['product'].get('strength', ''),
                    'form': detailed_info['product'].get('form', response['product'].get('form', '')),
                    'active_ingredient': detailed_info['product'].get('active_ingredient', response['product'].get('active_ingredient', '')),
                })
            
            # Add instructions
            if detailed_info.get('instructions'):
                response['instructions'] = detailed_info['instructions']
            
            # Add warnings
            if detailed_info.get('warnings'):
                response['warnings'] = detailed_info['warnings']
            
            # Add storage information
            if detailed_info.get('storage'):
                response['storage'] = detailed_info['storage']
        
        # Also include full analysis for reference
        response['analysis'] = analysis
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"OCR analysis failed: {str(e)}. Please check your OCR.space API key and try with a clearer image."
        )


@router.post("/match-image")
async def match_medical_image(
    image_data: dict,
):
    """Compatibility alias for cloud package recognition."""
    return await recognize_medical_product(image_data)


@router.get("/samples", response_model=SamplesResponse)
async def list_samples():
    """
    Get list of available sample medical texts for testing.
    
    Returns sample names, descriptions, and text previews.
    """
    samples = get_samples_list()
    return SamplesResponse(
        samples=[SampleInfo(**s) for s in samples],
        count=len(samples)
    )


@router.get("/samples/{sample_id}", response_model=SampleTextResponse)
async def get_sample_text(sample_id: str):
    """
    Get a specific sample text by ID.
    
    Use the sample text to test the /analyze endpoint.
    """
    sample = get_sample(sample_id)
    
    if not sample:
        available = list(get_all_samples().keys())
        raise HTTPException(
            status_code=404,
            detail=f"Sample '{sample_id}' not found. Available samples: {available}"
        )
    
    return SampleTextResponse(
        id=sample_id,
        name=sample['name'],
        description=sample['description'],
        text=sample['text']
    )


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns status of NLP components and LLM availability.
    """
    import os
    
    # Check if LLM is configured
    llm_available = bool(os.environ.get('GROQ_API_KEY'))
    
    # Check NLP readiness (basic check)
    nlp_ready = True
    try:
        # Quick test of preprocessing
        preprocess_text("Test text")
    except Exception:
        nlp_ready = False
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        nlp_ready=nlp_ready,
        llm_available=llm_available
    )


@router.get("/entities/types")
async def list_entity_types():
    """
    List all entity types that can be extracted.
    """
    from nlp.entity_extractor import EntityType
    
    return {
        "entity_types": [e.value for e in EntityType],
        "categories": {
            "medical": ["drug_name", "active_ingredient", "dosage_strength", "form"],
            "instructions": ["frequency", "quantity", "duration", "administration_route"],
            "warnings": ["contraindication", "side_effect", "interaction", "overdose_warning"],
            "metadata": ["manufacturer", "expiration_date", "lot_number", "barcode"],
            "demographics": ["age_group", "age_limit"],
        }
    }


@router.get("/sections/types")
async def list_section_types():
    """
    List all section types that can be classified.
    """
    from nlp.section_classifier import SectionType
    
    return {
        "section_types": [s.value for s in SectionType],
        "descriptions": {
            "product_identification": "Product name, strength, form",
            "composition": "Active ingredients and excipients",
            "indications": "What the medication treats",
            "posologie": "Dosage instructions",
            "mode_emploi": "How to use/administer",
            "contre_indications": "When NOT to use",
            "effets_indesirables": "Side effects",
            "precautions": "Warnings and precautions",
            "conservation": "Storage conditions",
            "manufacturer": "Manufacturer information",
        }
    }


@router.get("/warnings/severities")
async def list_warning_severities():
    """
    List warning severity levels and their meanings.
    """
    return {
        "severities": {
            "critical": {
                "level": 0,
                "description": "Life-threatening or must-follow warnings",
                "examples": ["Ne jamais", "Danger", "Mortel", "Fatal"]
            },
            "high": {
                "level": 1,
                "description": "Strong recommendations, contraindications",
                "examples": ["Contre-indiqué", "Ne pas utiliser", "Surdosage"]
            },
            "medium": {
                "level": 2,
                "description": "Precautions and general warnings",
                "examples": ["Attention", "Précaution", "Consulter"]
            },
            "low": {
                "level": 3,
                "description": "Informational, recommendations",
                "examples": ["Recommandé", "Conseillé", "Préférable"]
            }
        }
    }
