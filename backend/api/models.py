"""
Pydantic Models for API Request/Response Validation
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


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
