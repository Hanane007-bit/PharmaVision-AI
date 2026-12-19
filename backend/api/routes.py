"""
API Routes for PharmaVision-AI

Endpoints:
- POST /analyze - Analyze medical packaging text
- POST /ocr - Extract text from image using OCR
- GET /samples - Get sample texts for testing
- GET /samples/{sample_id} - Get specific sample
- GET /health - Health check
"""

import time
import logging
import os
from typing import Optional
import re
from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, File, Query, status
from sqlalchemy import or_, select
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
    RegisterRequest, LoginRequest, UserResponse, AuthResponse, HealthProfilePayload,
    PrescriptionAnalyzeRequest, PrescriptionResponse, ActiveTreatmentPayload,
    ActiveTreatmentResponse, TreatmentStatusPayload,
    SafetyCheckRequest, SafetyCheckResponse, PreventionResponse,
    RiskPredictionRequest, RiskPredictionResponse,
)
from database import Medication, User, HealthProfile, Prescription, ActiveTreatment, get_db, make_product_key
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
from ml.predictor import ModelUnavailableError, predict_risk


router = APIRouter()


@router.post("/predict-risk", response_model=RiskPredictionResponse)
def predict_medication_risk(payload: RiskPredictionRequest):
    """Educational baseline only; it is never medical advice or a prescription decision."""
    try:
        result = predict_risk(payload.model_dump())
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return RiskPredictionResponse(
        **result,
        disclaimer=("Prototype pédagogique : ce score ne constitue pas un avis médical. "
                    "Toute alerte doit être vérifiée par un pharmacien ou un médecin."),
    )


def get_current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    user_id = read_token(authorization.removeprefix("Bearer ").strip())
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return user


def public_user(user: User) -> dict:
    return {"id": user.id, "full_name": user.full_name, "email": user.email}


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=422, detail="Invalid email address")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account already exists for this email")
    user = User(full_name=payload.full_name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id), "user": public_user(user)}


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"token": create_token(user.id), "user": public_user(user)}


@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return public_user(user)


@router.get("/profile", response_model=HealthProfilePayload)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    return profile.as_dict() if profile else HealthProfilePayload().model_dump()


@router.put("/profile", response_model=HealthProfilePayload)
def save_profile(payload: HealthProfilePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    values = payload.model_dump()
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
    prescription = Prescription(user_id=user.id, source_type=source_type, source_text=text, extracted_items=items)
    db.add(prescription)
    db.commit()
    db.refresh(prescription)
    return prescription.as_dict()


@router.get("/prescriptions", response_model=list[PrescriptionResponse])
def list_prescriptions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prescriptions = db.scalars(select(Prescription).where(Prescription.user_id == user.id).order_by(Prescription.created_at.desc())).all()
    return [prescription.as_dict() for prescription in prescriptions]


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


@router.post("/active-treatments", response_model=ActiveTreatmentResponse, status_code=status.HTTP_201_CREATED)
def add_active_treatment(payload: ActiveTreatmentPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.prescription_id:
        prescription = db.get(Prescription, payload.prescription_id)
        if not prescription or prescription.user_id != user.id:
            raise HTTPException(status_code=404, detail="Ordonnance introuvable")
    treatment = ActiveTreatment(user_id=user.id, status="active", **payload.model_dump())
    db.add(treatment)
    db.commit()
    db.refresh(treatment)
    return treatment.as_dict()


@router.patch("/active-treatments/{treatment_id}", response_model=ActiveTreatmentResponse)
def update_treatment_status(treatment_id: int, payload: TreatmentStatusPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    treatment = db.get(ActiveTreatment, treatment_id)
    if not treatment or treatment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Traitement introuvable")
    treatment.status = payload.status
    db.commit()
    db.refresh(treatment)
    return treatment.as_dict()


@router.delete("/active-treatments/{treatment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_active_treatment(treatment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    treatment = db.get(ActiveTreatment, treatment_id)
    if not treatment or treatment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Traitement introuvable")
    db.delete(treatment)
    db.commit()


@router.post("/safety/check", response_model=SafetyCheckResponse)
def check_medication_safety(payload: SafetyCheckRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return explainable safety signals for declared treatments; never a diagnosis."""
    profile = db.scalar(select(HealthProfile).where(HealthProfile.user_id == user.id))
    treatments = db.scalars(select(ActiveTreatment).where(
        ActiveTreatment.user_id == user.id, ActiveTreatment.status == "active"
    )).all()
    treatment_data = [treatment.as_dict() for treatment in treatments]
    candidate = payload.model_dump() if payload.name else None
    safety_result = call_safety_service("/check", {
        "profile": profile.as_dict() if profile else {},
        "treatments": treatment_data,
        "candidate": candidate,
    })
    return {
        "alerts": safety_result.get("alerts", []),
        "checked_treatments": len(treatment_data) + (1 if candidate else 0),
        "disclaimer": "Alertes potentielles à vérifier avec un pharmacien ou un médecin. Ne commencez, n’arrêtez ou ne modifiez jamais un traitement sur cette seule base.",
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


def require_catalogue_admin(x_admin_key: Optional[str] = Header(default=None)):
    """Protect catalogue writes; never expose an unauthenticated delete endpoint."""
    configured_key = os.getenv("ADMIN_API_KEY")
    if not configured_key:
        raise HTTPException(status_code=503, detail="Catalogue write access is not configured")
    if x_admin_key != configured_key:
        raise HTTPException(status_code=401, detail="Invalid administrator key")


@router.get("/medications", response_model=list[MedicationResponse])
def list_medications(
    search: Optional[str] = Query(default=None, min_length=1),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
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
def get_medication(medication_id: int, db: Session = Depends(get_db)):
    medication = db.get(Medication, medication_id)
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    return medication.as_dict(include_id=True)


@router.post("/medications", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED)
def create_medication(
    payload: MedicationCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_catalogue_admin),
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
    return medication.as_dict(include_id=True)


@router.put("/medications/{medication_id}", response_model=MedicationResponse)
def update_medication(
    medication_id: int,
    payload: MedicationUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(require_catalogue_admin),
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
    return medication.as_dict(include_id=True)


@router.delete("/medications/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medication(
    medication_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_catalogue_admin),
):
    medication = db.get(Medication, medication_id)
    if not medication:
        raise HTTPException(status_code=404, detail="Medication not found")
    db.delete(medication)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Unable to delete medication catalogue entry")
        raise HTTPException(
            status_code=503,
            detail="La base de données est indisponible ou en lecture seule. Redémarrez Docker Desktop puis réessayez.",
        )


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest):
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
                'confidence': {'overall': vision_result.get('confidence', 0.0)},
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
                    'confidence': ocr_result.get('confidence', 0),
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
                'confidence': ocr_result.get('confidence', 0),
                'word_count': ocr_result.get('word_count', 0),
            },
            'confidence': {
                'overall': ocr_result.get('confidence', 0) / 100.0 if ocr_result.get('confidence') else 0.7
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
