"""
Pydantic Models for API Request/Response Validation
"""

from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field, model_validator


# Request Models
class AnalyzeRequest(BaseModel):
    """Request body for /analyze endpoint."""
    text: str = Field(..., description="Raw OCR text from medical packaging", min_length=10)
    use_llm: bool = Field(default=True, description="Whether to use LLM for semantic analysis")
    expand_abbreviations: bool = Field(default=False, description="Expand medical abbreviations")
    

class AnalyzeFileRequest(BaseModel):
    """Request for file upload analysis."""
    use_llm: bool = Field(default=True)


class MedicationBase(BaseModel):
    product_key: Optional[str] = Field(default=None, max_length=255)
    name: str = Field(..., min_length=2, max_length=255)
    brand: Optional[str] = Field(default=None, max_length=120)
    active_ingredient: Optional[str] = Field(default=None, max_length=255)
    dosage: Optional[str] = Field(default=None, max_length=100)
    form: Optional[str] = Field(default=None, max_length=120)
    presentation: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    detailed_info: Optional[Dict[str, Any]] = None
    ppv: Optional[float] = Field(default=None, ge=0)
    ph: Optional[float] = Field(default=None, ge=0)
    price_currency: Optional[str] = Field(default=None, max_length=8)
    commercialization_status: Optional[str] = Field(default=None, max_length=80)
    source: Optional[Dict[str, Any]] = None


class MedicationCreate(MedicationBase):
    pass


class MedicationUpdate(BaseModel):
    product_key: Optional[str] = Field(default=None, max_length=255)
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    brand: Optional[str] = Field(default=None, max_length=120)
    active_ingredient: Optional[str] = Field(default=None, max_length=255)
    dosage: Optional[str] = Field(default=None, max_length=100)
    form: Optional[str] = Field(default=None, max_length=120)
    presentation: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
    detailed_info: Optional[Dict[str, Any]] = None
    ppv: Optional[float] = Field(default=None, ge=0)
    ph: Optional[float] = Field(default=None, ge=0)
    price_currency: Optional[str] = Field(default=None, max_length=8)
    commercialization_status: Optional[str] = Field(default=None, max_length=80)
    source: Optional[Dict[str, Any]] = None


class MedicationResponse(MedicationBase):
    id: int


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: Literal["user", "admin", "doctor"]


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


class AdminUserResponse(UserResponse):
    is_active: bool
    created_at: Optional[str] = None


class AdminUserUpdate(BaseModel):
    role: Optional[Literal["user", "admin", "doctor"]] = None
    is_active: Optional[bool] = None


class DoctorPatientCreate(BaseModel):
    last_name: str = Field(min_length=1, max_length=59)
    first_name: str = Field(min_length=1, max_length=60)
    birth_date: str = Field(min_length=10, max_length=10)
    cin: str = Field(min_length=1, max_length=40)
    phone: str = Field(min_length=1, max_length=40)
    sex: Literal["female", "male", "other"]
    email: Optional[str] = Field(default=None, max_length=254)
    city: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = Field(default=None, max_length=255)
    coverage: Optional[str] = Field(default=None, max_length=100)
    insurance_number: Optional[str] = Field(default=None, max_length=100)
    blood_group: Optional[Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]] = None
    emergency_name: Optional[str] = Field(default=None, max_length=120)
    emergency_relationship: Optional[str] = Field(default=None, max_length=80)
    emergency_phone: Optional[str] = Field(default=None, max_length=40)


class AdminPasswordReset(BaseModel):
    password: str = Field(..., min_length=8, max_length=128)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ReminderPayload(BaseModel):
    medication_name: str = Field(..., min_length=2, max_length=255)
    treatment_id: Optional[int] = None
    time_of_day: str = Field(..., pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days: List[int] = Field(default_factory=lambda: list(range(7)), max_length=7)
    enabled: bool = True


class ReminderResponse(ReminderPayload):
    id: int


class AllergyDetail(BaseModel):
    substance: str = Field(min_length=1, max_length=255)
    reaction: str = Field(default="", max_length=500)
    approximate_date: str = Field(default="", max_length=100)


class HealthProfilePayload(BaseModel):
    birth_date: Optional[str] = Field(default=None, max_length=10)
    biological_sex: Optional[Literal["female", "male"]] = None
    weight_kg: Optional[float] = Field(default=None, ge=1, le=500)
    height_cm: Optional[float] = Field(default=None, ge=30, le=300)
    allergies: List[str] = Field(default_factory=list, max_length=50)
    allergy_status: Optional[Literal["declared", "none_known", "unknown", "unreported"]] = None
    allergy_details: List[AllergyDetail] = Field(default_factory=list, max_length=50)
    medical_history: List[str] = Field(default_factory=list, max_length=50)
    family_history: List[str] = Field(default_factory=list, max_length=50)
    chronic_conditions: List[str] = Field(default_factory=list, max_length=50)
    current_treatments: List[str] = Field(default_factory=list, max_length=100)
    pregnancy_or_breastfeeding: Optional[str] = Field(default=None, max_length=30)
    kidney_impairment: bool = False
    liver_impairment: bool = False

    @model_validator(mode="after")
    def validate_allergies(self):
        self.allergies = [value.strip() for value in self.allergies if value.strip()]
        if self.allergy_status is None:
            object.__setattr__(self, "allergy_status", "declared" if self.allergies else "unreported")
        if self.allergy_status != "declared" and (self.allergies or self.allergy_details):
            raise ValueError("Les allergies renseignées nécessitent le statut allergies déclarées.")
        if self.allergy_status == "declared" and not self.allergies:
            raise ValueError("Ajoutez au moins une substance suspectée.")
        if self.allergy_details and [entry.substance.strip() for entry in self.allergy_details] != self.allergies:
            raise ValueError("Les substances et les détails des allergies doivent correspondre.")
        return self


class HealthProfileResponse(HealthProfilePayload):
    updated_at: Optional[str] = None


class PrescriptionAnalyzeRequest(BaseModel):
    text: Optional[str] = Field(default=None, max_length=20_000)
    image: Optional[str] = None
    prescription_date: Optional[str] = Field(default=None, max_length=10)
    prescriber: Optional[str] = Field(default=None, max_length=255)


class PrescriptionItem(BaseModel):
    name: str
    active_ingredient: Optional[str] = None
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None
    source_line: str
    confidence: float = 0
    verification_required: bool = True


class PrescriptionResponse(BaseModel):
    id: int
    source_type: str
    source_text: str
    items: List[PrescriptionItem]
    prescription_date: Optional[str] = None
    prescriber: Optional[str] = None
    created_at: Optional[str] = None


class PrescriptionItemCorrection(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    active_ingredient: Optional[str] = Field(default=None, max_length=255)
    dosage: Optional[str] = Field(default=None, max_length=120)
    frequency: Optional[str] = Field(default=None, max_length=180)
    duration: Optional[str] = Field(default=None, max_length=180)


class ActiveTreatmentPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    active_ingredient: Optional[str] = Field(default=None, max_length=255)
    dosage: Optional[str] = Field(default=None, max_length=120)
    frequency: Optional[str] = Field(default=None, max_length=180)
    quantity: Optional[str] = Field(default=None, max_length=120)
    administration_route: Optional[str] = Field(default=None, max_length=120)
    reason: Optional[str] = Field(default=None, max_length=500)
    treatment_type: Optional[Literal["prescription", "non_prescription", "herbal", "supplement", "other"]] = None
    as_needed: Optional[bool] = None
    start_date: Optional[str] = Field(default=None, max_length=10)
    end_date: Optional[str] = Field(default=None, max_length=10)
    notes: Optional[str] = Field(default=None, max_length=2_000)
    prescription_id: Optional[int] = None


class ActiveTreatmentResponse(ActiveTreatmentPayload):
    id: int
    status: str
    updated_at: Optional[str] = None


class TreatmentStatusPayload(BaseModel):
    status: str = Field(..., pattern="^(active|stopped)$")


class SafetyCheckRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    active_ingredient: Optional[str] = Field(default=None, max_length=255)


class SafetyAlert(BaseModel):
    category: str
    severity: str
    title: str
    message: str
    action: str
    medications: List[str]
    trigger: str = "Détail du déclenchement indisponible pour cette règle."
    source: str = "Source de la règle indisponible ; validation clinique non établie."
    limitations: str = "Couverture limitée ; une vérification professionnelle reste nécessaire."


class SafetyCheckResponse(BaseModel):
    alerts: List[SafetyAlert]
    checked_treatments: int
    disclaimer: str
    check_status: Literal["incomplete", "impossible"]
    missing_information: List[str]


class PreventionAdvice(BaseModel):
    title: str
    text: str
    actions: List[str]
    source_url: Optional[str] = None
    based_on: Optional[str] = None


class PreventionResponse(BaseModel):
    advice: List[PreventionAdvice]
    disclaimer: str


class RiskPredictionRequest(BaseModel):
    """Non-clinical features used by the educational MLOps risk demo."""
    age: int = Field(..., ge=0, le=120)
    medication_count: int = Field(..., ge=0, le=50)
    allergies_count: int = Field(default=0, ge=0, le=50)
    chronic_conditions_count: int = Field(default=0, ge=0, le=50)
    kidney_impairment: bool = False
    liver_impairment: bool = False
    high_risk_interaction_count: int = Field(default=0, ge=0, le=20)


class RiskPredictionResponse(BaseModel):
    priority_level: Literal["routine", "review", "priority"]
    confidence: float
    model_version: str
    factors: List[str]
    disclaimer: str


# Response Models - Nested structures
class ProductInfo(BaseModel):
    """Product information."""
    name: Optional[str] = None
    active_ingredient: Optional[str] = None
    strength: Optional[str] = None
    form: Optional[str] = None
    manufacturer: Optional[str] = None
    confidence: float = 0.0


class PurposeInfo(BaseModel):
    """Purpose/indication information."""
    category: Optional[str] = None
    description: Optional[str] = None
    indications: List[str] = []
    confidence: float = 0.0


class InstructionInfo(BaseModel):
    """Usage instructions."""
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    max_daily: Optional[str] = None
    duration: Optional[str] = None
    administration: Optional[str] = None
    age_specific: List[Dict[str, Any]] = []
    special_instructions: List[str] = []
    confidence: float = 0.0


class WarningInfo(BaseModel):
    """Warning information."""
    type: str
    text: str
    severity: str
    confidence: float = 0.0


class StorageInfo(BaseModel):
    """Storage information."""
    conditions: Optional[str] = None
    temperature: Optional[str] = None
    special_requirements: List[str] = []
    expiration: Optional[str] = None
    confidence: float = 0.0


class EntitySummary(BaseModel):
    """Entity extraction summary."""
    total_count: int = 0
    by_type: Dict[str, Any] = {}


class SectionSummary(BaseModel):
    """Section classification summary."""
    total_sections: int = 0
    section_types: List[str] = []
    average_confidence: float = 0.0
    sections: List[Dict[str, Any]] = []


class NLPInsights(BaseModel):
    """NLP processing insights."""
    entity_count: int = 0
    section_count: int = 0
    warning_count: int = 0
    critical_warning_count: int = 0
    high_warning_count: int = 0
    dosage_instruction_count: int = 0
    has_pediatric_dosing: bool = False
    has_maximum_limit: bool = False
    languages: List[str] = []
    confidence_level: float = 0.0


class ProcessingMetadata(BaseModel):
    """Processing metadata."""
    processed_at: str
    original_length: int
    cleaned_length: int
    languages_detected: List[str] = []
    numbers_found: int = 0


class MedicalMatch(BaseModel):
    """Closest medical product match."""
    name: str
    brand: Optional[str] = None
    active_ingredient: Optional[str] = None
    dosage: Optional[str] = None
    form: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
    detailed_info: Optional[Dict[str, Any]] = None
    confidence: float = 0.0


class AnalyzeResponse(BaseModel):
    """Full analysis response."""
    metadata: ProcessingMetadata
    product: ProductInfo
    closest_medical_match: Optional[MedicalMatch] = None
    purpose: PurposeInfo
    instructions: InstructionInfo
    warnings: List[WarningInfo]
    storage: StorageInfo
    entities: EntitySummary
    sections: SectionSummary
    nlp_insights: NLPInsights
    safety_summary: str
    overall_confidence: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "product": {
                    "name": "Doliprane",
                    "active_ingredient": "Paracétamol",
                    "strength": "500 mg",
                    "form": "tablet",
                    "confidence": 0.95
                },
                "warnings": [
                    {
                        "type": "contraindication",
                        "text": "Contre-indiqué en cas d'allergie au paracétamol",
                        "severity": "high",
                        "confidence": 0.90
                    }
                ],
                "overall_confidence": 0.87
            }
        }


class SampleInfo(BaseModel):
    """Sample text information."""
    id: str
    name: str
    description: str
    text_preview: str


class SamplesResponse(BaseModel):
    """Response for /samples endpoint."""
    samples: List[SampleInfo]
    count: int


class SampleTextResponse(BaseModel):
    """Response for /samples/{sample_id} endpoint."""
    id: str
    name: str
    description: str
    text: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    nlp_ready: bool
    llm_available: bool


class ProcessingStep(BaseModel):
    """Single processing step status."""
    name: str
    status: str  # 'pending', 'running', 'completed', 'error'
    message: Optional[str] = None
    duration_ms: Optional[int] = None


class ProcessingProgress(BaseModel):
    """Processing progress for streaming updates."""
    steps: List[ProcessingStep]
    current_step: int
    total_steps: int
    overall_progress: float  # 0.0 to 1.0
