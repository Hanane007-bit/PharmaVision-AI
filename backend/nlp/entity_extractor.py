"""
Named Entity Recognition for Medical Packaging Text

Extracts:
- Medical entities (drug name, active ingredient, dosage, form)
- Instruction entities (frequency, quantity, duration, route)
- Warning entities (contraindications, side effects, interactions)
- Metadata (manufacturer, expiration, lot numbers, barcodes)
"""

import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class EntityType(Enum):
    """Types of entities that can be extracted."""
    # Medical entities
    DRUG_NAME = "drug_name"
    ACTIVE_INGREDIENT = "active_ingredient"
    DOSAGE_STRENGTH = "dosage_strength"
    FORM = "form"
    
    # Instruction entities
    FREQUENCY = "frequency"
    QUANTITY = "quantity"
    DURATION = "duration"
    ROUTE = "administration_route"
    
    # Warning entities
    CONTRAINDICATION = "contraindication"
    SIDE_EFFECT = "side_effect"
    INTERACTION = "interaction"
    OVERDOSE_WARNING = "overdose_warning"
    
    # Metadata entities
    MANUFACTURER = "manufacturer"
    EXPIRATION_DATE = "expiration_date"
    LOT_NUMBER = "lot_number"
    BARCODE = "barcode"
    
    # Age entities
    AGE_GROUP = "age_group"
    AGE_LIMIT = "age_limit"


@dataclass
class Entity:
    """Represents an extracted entity."""
    type: EntityType
    value: str
    confidence: float
    start_pos: int
    end_pos: int
    normalized_value: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MedicalEntityExtractor:
    """Extracts medical entities from packaging text using pattern matching and rules."""
    
    # Known drug names (common in Tunisia/France)
    KNOWN_DRUGS = {
        'doliprane', 'efferalgan', 'dafalgan', 'paracétamol', 'paracetamol',
        'aspirin', 'aspirine', 'aspégic',
        'ibuprofène', 'ibuprofen', 'advil', 'nurofen',
        'amoxicilline', 'amoxicillin', 'augmentin', 'clamoxyl',
        'oméprazole', 'mopral', 'inexium',
        'metformine', 'glucophage',
        'atorvastatine', 'tahor',
        'amlodipine', 'amlor',
        'lévothyroxine', 'levothyrox',
        'pantoprazole', 'inipomp',
        'tramadol', 'topalgic',
        'codéine', 'codeine',
        'dextrométhorphane',
        'phloroglucinol', 'spasfon',
    }
    
    # Active ingredients (Latin/scientific names)
    ACTIVE_INGREDIENTS = {
        'paracetamolum': 'paracétamol',
        'acidum acetylsalicylicum': 'aspirine',
        'ibuprofenum': 'ibuprofène',
        'amoxicillinum': 'amoxicilline',
        'omeprazolum': 'oméprazole',
        'metforminum': 'metformine',
        'tramadolum': 'tramadol',
    }
    
    # Drug forms
    DRUG_FORMS = {
        'comprimé': 'tablet',
        'comprimés': 'tablet',
        'tablet': 'tablet',
        'tablets': 'tablet',
        'gélule': 'capsule',
        'gélules': 'capsule',
        'capsule': 'capsule',
        'capsules': 'capsule',
        'sirop': 'syrup',
        'syrup': 'syrup',
        'solution': 'solution',
        'solution buvable': 'oral_solution',
        'suppositoire': 'suppository',
        'suppositoires': 'suppository',
        'suppository': 'suppository',
        'crème': 'cream',
        'cream': 'cream',
        'pommade': 'ointment',
        'ointment': 'ointment',
        'gel': 'gel',
        'injectable': 'injection',
        'injection': 'injection',
        'gouttes': 'drops',
        'drops': 'drops',
        'spray': 'spray',
        'inhalateur': 'inhaler',
        'inhaler': 'inhaler',
        'patch': 'patch',
        'sachet': 'sachet',
        'sachets': 'sachet',
        'sachet-dose': 'sachet',
        'sachets-dose': 'sachet',
        'poudre': 'powder',
        'poudre pour solution buvable': 'oral_powder',
        'solution buvable': 'oral_solution',
        'effervescent': 'effervescent',
        'orodispersible': 'orally_disintegrating',
    }
    
    # Administration routes
    ADMIN_ROUTES = {
        'oral': 'oral',
        'voie orale': 'oral',
        'par voie orale': 'oral',
        'à avaler': 'oral',
        'rectal': 'rectal',
        'voie rectale': 'rectal',
        'topique': 'topical',
        'cutané': 'topical',
        'application cutanée': 'topical',
        'injectable': 'injection',
        'intraveineuse': 'intravenous',
        'iv': 'intravenous',
        'intramusculaire': 'intramuscular',
        'im': 'intramuscular',
        'sous-cutané': 'subcutaneous',
        'sc': 'subcutaneous',
        'inhalation': 'inhalation',
        'nasale': 'nasal',
        'oculaire': 'ophthalmic',
        'auriculaire': 'otic',
        'sublinguale': 'sublingual',
    }
    
    def __init__(self):
        """Initialize the entity extractor."""
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for entity extraction."""
        
        # Dosage strength pattern (e.g., "500 mg", "1g", "0.5 g")
        self.dosage_pattern = re.compile(
            r'(\d+(?:[.,]\d+)?)\s*(mg|g|mcg|µg|ml|grammes?|milligrammes?|microgrammes?|millilitres?)\b',
            re.IGNORECASE
        )
        
        # Frequency patterns
        self.frequency_patterns = [
            # "3 fois par jour", "2 times daily"
            re.compile(r'(\d+)\s*(?:fois|times?|x)\s*(?:par|per|\/)\s*(jour|day|journée|heure|hour|semaine|week)', re.IGNORECASE),
            # "toutes les 6 heures", "every 6 hours"
            re.compile(r'(?:toutes? les?|every|chaque)\s*(\d+)\s*(heures?|hours?|h)', re.IGNORECASE),
            # "matin et soir", "morning and evening"
            re.compile(r'(matin|soir|midi|morning|evening|noon|night|nuit|coucher|réveil)', re.IGNORECASE),
        ]
        
        # Quantity patterns
        self.quantity_patterns = [
            # "1 comprimé", "2 tablets", "1-2 comprimés"
            re.compile(r'(\d+(?:\s*[-à]\s*\d+)?)\s*(comprimés?|tablets?|gélules?|capsules?|mesures?|cuillères?|doses?|sachets?)', re.IGNORECASE),
            # "½ comprimé"
            re.compile(r'([½¼¾]|\d+\/\d+)\s*(comprimés?|tablets?|gélules?|capsules?)', re.IGNORECASE),
        ]
        
        # Duration patterns
        self.duration_patterns = [
            # "pendant 5 jours", "for 3 days"
            re.compile(r'(?:pendant|durant|for|during)\s*(\d+)\s*(jours?|days?|semaines?|weeks?|mois|months?)', re.IGNORECASE),
            # "5 jours de traitement"
            re.compile(r'(\d+)\s*(jours?|days?|semaines?|weeks?)\s*(?:de\s+)?(?:traitement|treatment)', re.IGNORECASE),
        ]
        
        # Expiration date patterns
        self.expiration_patterns = [
            # "EXP: 12/2025", "Exp. date: 12-2025"
            re.compile(r'(?:exp\.?|expir\w*|péremption|dluo?)[\s:]*(\d{1,2})[\/\-](\d{2,4})', re.IGNORECASE),
            # "Valid until 12/2025"
            re.compile(r'(?:valid\w*\s*(?:until|jusqu)?)[\s:]*(\d{1,2})[\/\-](\d{2,4})', re.IGNORECASE),
            # "Date de péremption: 12/2025"
            re.compile(r'date\s*(?:de\s+)?(?:péremption|expiration)[\s:]*(\d{1,2})[\/\-](\d{2,4})', re.IGNORECASE),
        ]
        
        # Lot number patterns
        self.lot_patterns = [
            # "Lot: ABC123", "Lot n° ABC123"
            re.compile(r'(?:lot|batch)[\s\.n°:#]*([A-Z0-9]{4,})', re.IGNORECASE),
        ]
        
        # Barcode/GTIN patterns
        self.barcode_patterns = [
            # GTIN-13, EAN-13
            re.compile(r'\b(\d{13})\b'),
            # GTIN-14
            re.compile(r'\b(\d{14})\b'),
        ]
        
        # Age patterns
        self.age_patterns = [
            # "enfants de plus de 12 ans", "children over 12 years"
            re.compile(r'(?:enfants?|children?|adultes?|adults?)\s*(?:de\s+)?(?:plus|over|moins|under)\s*(?:de\s+)?(\d+)\s*(ans?|years?|mois|months?)', re.IGNORECASE),
            # "à partir de 6 ans"
            re.compile(r'à partir de\s*(\d+)\s*(ans?|mois)', re.IGNORECASE),
            # "6-12 ans"
            re.compile(r'(\d+)\s*[-à]\s*(\d+)\s*(ans?|years?|mois)', re.IGNORECASE),
            # "plus de 27 kg" (weight-based)
            re.compile(r'(?:plus|moins)\s*(?:de\s+)?(\d+)\s*(kg|kilogrammes?)', re.IGNORECASE),
        ]
        
        # Contraindication indicators
        self.contraindication_keywords = [
            'contre-indiqué', 'contre-indication', 'contraindicated',
            'ne pas utiliser', 'ne pas prendre', 'do not use', 'do not take',
            'interdit', 'éviter', 'avoid',
            'allergie', 'allergique', 'allergic', 'allergy',
            'grossesse', 'pregnancy', 'enceinte', 'pregnant',
            'allaitement', 'breastfeeding', 'allaitante',
        ]
        
        # Side effect indicators  
        self.side_effect_keywords = [
            'effets indésirables', 'effets secondaires', 'side effects',
            'peut provoquer', 'may cause', 'peut entraîner',
            'nausées', 'nausea', 'vomissements', 'vomiting',
            'maux de tête', 'headache', 'vertiges', 'dizziness',
            'somnolence', 'drowsiness', 'fatigue',
            'réaction allergique', 'allergic reaction',
            'éruption cutanée', 'rash', 'démangeaisons', 'itching',
        ]
        
        # Overdose warning indicators
        self.overdose_keywords = [
            'ne pas dépasser', 'do not exceed', 'maximum',
            'surdosage', 'overdose', 'intoxication',
            'dose maximale', 'maximum dose',
            'dangereux', 'dangerous', 'mortel', 'fatal',
        ]
    
    def extract_all(self, text: str) -> List[Entity]:
        """
        Extract all entities from text.
        
        Args:
            text: Preprocessed medical packaging text
            
        Returns:
            List of extracted entities
        """
        entities = []
        
        # Extract each type of entity
        entities.extend(self._extract_drug_names(text))
        entities.extend(self._extract_active_ingredients(text))
        entities.extend(self._extract_dosage_strengths(text))
        entities.extend(self._extract_forms(text))
        entities.extend(self._extract_frequencies(text))
        entities.extend(self._extract_quantities(text))
        entities.extend(self._extract_durations(text))
        entities.extend(self._extract_routes(text))
        entities.extend(self._extract_expiration_dates(text))
        entities.extend(self._extract_lot_numbers(text))
        entities.extend(self._extract_barcodes(text))
        entities.extend(self._extract_age_info(text))
        entities.extend(self._extract_contraindications(text))
        entities.extend(self._extract_side_effects(text))
        entities.extend(self._extract_overdose_warnings(text))
        
        # Sort by position
        entities.sort(key=lambda e: e.start_pos)
        
        return entities
    
    def _extract_drug_names(self, text: str) -> List[Entity]:
        """Extract drug names from text."""
        entities = []
        text_lower = text.lower()
        
        for drug in self.KNOWN_DRUGS:
            pattern = re.compile(r'\b' + re.escape(drug) + r'\b', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.DRUG_NAME,
                    value=match.group(),
                    confidence=0.95,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=drug.capitalize()
                ))
        
        # Also look for capitalized words at the beginning (likely brand names)
        brand_pattern = re.compile(r'^([A-Z][A-Z0-9]+(?:\s+\d+\s*(?:mg|g))?)', re.MULTILINE)
        for match in brand_pattern.finditer(text):
            # Don't duplicate if already found
            value_lower = match.group().lower().split()[0]
            if value_lower not in self.KNOWN_DRUGS:
                entities.append(Entity(
                    type=EntityType.DRUG_NAME,
                    value=match.group(),
                    confidence=0.70,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    metadata={'possible_brand': True}
                ))
        
        return entities
    
    def _extract_active_ingredients(self, text: str) -> List[Entity]:
        """Extract active ingredients."""
        entities = []
        text_lower = text.lower()
        
        for latin_name, common_name in self.ACTIVE_INGREDIENTS.items():
            pattern = re.compile(r'\b' + re.escape(latin_name) + r'\b', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.ACTIVE_INGREDIENT,
                    value=match.group(),
                    confidence=0.95,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=common_name
                ))
        
        return entities
    
    def _extract_dosage_strengths(self, text: str) -> List[Entity]:
        """Extract dosage strengths (e.g., 500 mg, 1000, 500mg)."""
        entities = []
        
        # Common dosage values (in mg) that are likely to be dosages
        common_dosages = [80, 200, 250, 400, 500, 600, 750, 1000, 2000]
        
        # First, extract dosages with units (e.g., "500 mg", "1g")
        for match in self.dosage_pattern.finditer(text):
            value = match.group(1).replace(',', '.')
            unit = match.group(2).lower()
            
            # Normalize unit
            unit_normalized = unit
            if unit in ['grammes', 'gramme']:
                unit_normalized = 'g'
            elif unit in ['milligrammes', 'milligramme']:
                unit_normalized = 'mg'
            elif unit in ['microgrammes', 'microgramme']:
                unit_normalized = 'mcg'
            elif unit in ['millilitres', 'millilitre']:
                unit_normalized = 'ml'
            
            entities.append(Entity(
                type=EntityType.DOSAGE_STRENGTH,
                value=match.group(),
                confidence=0.92,
                start_pos=match.start(),
                end_pos=match.end(),
                normalized_value=f"{value} {unit_normalized}",
                metadata={'numeric_value': float(value), 'unit': unit_normalized}
            ))
        
        # Also extract standalone numbers that are likely dosages
        # Look for numbers that are common dosages and appear near drug names or mg/g
        text_lower = text.lower()
        
        # Pattern for standalone numbers (3-4 digits, common dosages)
        standalone_pattern = re.compile(r'\b(\d{3,4})\b')
        
        for match in standalone_pattern.finditer(text):
            value = int(match.group(1))
            
            # Check if it's a common dosage value
            if value in common_dosages:
                # Check context - is it near a drug name, mg, g, or other dosage indicators?
                start = max(0, match.start() - 20)
                end = min(len(text), match.end() + 20)
                context = text_lower[start:end]
                
                # Context indicators that suggest this is a dosage
                dosage_indicators = [
                    'mg', 'g', 'gramme', 'milligramme',
                    'doliprane', 'efferalgan', 'panadol', 'advil', 'spasfon',
                    'comprimé', 'tablet', 'gélule', 'capsule', 'sachet',
                    'dosage', 'dose', 'force', 'strength'
                ]
                
                has_context = any(indicator in context for indicator in dosage_indicators)
                
                if has_context:
                    # Assume mg if no unit specified (most common)
                    entities.append(Entity(
                        type=EntityType.DOSAGE_STRENGTH,
                        value=match.group(),
                        confidence=0.75,  # Lower confidence for standalone numbers
                        start_pos=match.start(),
                        end_pos=match.end(),
                        normalized_value=f"{value} mg",
                        metadata={'numeric_value': float(value), 'unit': 'mg', 'inferred_unit': True}
                    ))
        
        return entities
    
    def _extract_forms(self, text: str) -> List[Entity]:
        """Extract drug forms (tablet, syrup, etc.)."""
        entities = []
        text_lower = text.lower()
        
        # First, check for multi-word forms (longer patterns first to avoid partial matches)
        multi_word_forms = [
            ('poudre pour solution buvable', 'oral_powder'),
            ('solution buvable', 'oral_solution'),
            ('sachets-dose', 'sachet'),
            ('sachet-dose', 'sachet'),
        ]
        
        for form_fr, form_en in multi_word_forms:
            pattern = re.compile(re.escape(form_fr), re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.FORM,
                    value=match.group(),
                    confidence=0.95,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=form_en
                ))
        
        # Then check single-word forms (avoid duplicates)
        for form_fr, form_en in self.DRUG_FORMS.items():
            # Skip if already found as part of multi-word form
            if any(form_fr in mw[0] for mw in multi_word_forms):
                continue
                
            pattern = re.compile(r'\b' + re.escape(form_fr) + r'\b', re.IGNORECASE)
            for match in pattern.finditer(text):
                # Check if this match overlaps with any existing entity
                overlaps = any(
                    not (match.end() <= entity.start_pos or match.start() >= entity.end_pos)
                    for entity in entities
                )
                if not overlaps:
                    entities.append(Entity(
                        type=EntityType.FORM,
                        value=match.group(),
                        confidence=0.90,
                        start_pos=match.start(),
                        end_pos=match.end(),
                        normalized_value=form_en
                    ))
        
        return entities
    
    def _extract_frequencies(self, text: str) -> List[Entity]:
        """Extract frequency information."""
        entities = []
        
        for pattern in self.frequency_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.FREQUENCY,
                    value=match.group(),
                    confidence=0.85,
                    start_pos=match.start(),
                    end_pos=match.end(),
                ))
        
        return entities
    
    def _extract_quantities(self, text: str) -> List[Entity]:
        """Extract quantity information."""
        entities = []
        
        for pattern in self.quantity_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.QUANTITY,
                    value=match.group(),
                    confidence=0.88,
                    start_pos=match.start(),
                    end_pos=match.end(),
                ))
        
        return entities
    
    def _extract_durations(self, text: str) -> List[Entity]:
        """Extract duration information."""
        entities = []
        
        for pattern in self.duration_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.DURATION,
                    value=match.group(),
                    confidence=0.85,
                    start_pos=match.start(),
                    end_pos=match.end(),
                ))
        
        return entities
    
    def _extract_routes(self, text: str) -> List[Entity]:
        """Extract administration route."""
        entities = []
        
        for route_text, route_normalized in self.ADMIN_ROUTES.items():
            pattern = re.compile(r'\b' + re.escape(route_text) + r'\b', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.ROUTE,
                    value=match.group(),
                    confidence=0.90,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=route_normalized
                ))
        
        return entities
    
    def _extract_expiration_dates(self, text: str) -> List[Entity]:
        """Extract expiration dates."""
        entities = []
        
        for pattern in self.expiration_patterns:
            for match in pattern.finditer(text):
                month = match.group(1)
                year = match.group(2)
                if len(year) == 2:
                    year = '20' + year
                
                entities.append(Entity(
                    type=EntityType.EXPIRATION_DATE,
                    value=match.group(),
                    confidence=0.90,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=f"{month}/{year}",
                    metadata={'month': int(month), 'year': int(year)}
                ))
        
        return entities
    
    def _extract_lot_numbers(self, text: str) -> List[Entity]:
        """Extract lot numbers."""
        entities = []
        
        for pattern in self.lot_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.LOT_NUMBER,
                    value=match.group(),
                    confidence=0.85,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    normalized_value=match.group(1)
                ))
        
        return entities
    
    def _extract_barcodes(self, text: str) -> List[Entity]:
        """Extract barcodes/GTINs."""
        entities = []
        
        for pattern in self.barcode_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.BARCODE,
                    value=match.group(),
                    confidence=0.95,
                    start_pos=match.start(),
                    end_pos=match.end(),
                ))
        
        return entities
    
    def _extract_age_info(self, text: str) -> List[Entity]:
        """Extract age-related information."""
        entities = []
        
        for pattern in self.age_patterns:
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.AGE_GROUP,
                    value=match.group(),
                    confidence=0.85,
                    start_pos=match.start(),
                    end_pos=match.end(),
                ))
        
        return entities
    
    def _extract_contraindications(self, text: str) -> List[Entity]:
        """Extract contraindication mentions."""
        entities = []
        
        for keyword in self.contraindication_keywords:
            pattern = re.compile(r'[^.]*\b' + re.escape(keyword) + r'\b[^.]*\.?', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.CONTRAINDICATION,
                    value=match.group().strip(),
                    confidence=0.80,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    metadata={'keyword': keyword}
                ))
        
        return entities
    
    def _extract_side_effects(self, text: str) -> List[Entity]:
        """Extract side effect mentions."""
        entities = []
        
        for keyword in self.side_effect_keywords:
            pattern = re.compile(r'[^.]*\b' + re.escape(keyword) + r'\b[^.]*\.?', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.SIDE_EFFECT,
                    value=match.group().strip(),
                    confidence=0.75,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    metadata={'keyword': keyword}
                ))
        
        return entities
    
    def _extract_overdose_warnings(self, text: str) -> List[Entity]:
        """Extract overdose warning mentions."""
        entities = []
        
        for keyword in self.overdose_keywords:
            pattern = re.compile(r'[^.]*\b' + re.escape(keyword) + r'\b[^.]*\.?', re.IGNORECASE)
            for match in pattern.finditer(text):
                entities.append(Entity(
                    type=EntityType.OVERDOSE_WARNING,
                    value=match.group().strip(),
                    confidence=0.85,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    metadata={'keyword': keyword}
                ))
        
        return entities
    
    def entities_to_dict(self, entities: List[Entity]) -> List[Dict]:
        """Convert entities to dictionary format."""
        return [
            {
                'type': e.type.value,
                'value': e.value,
                'confidence': e.confidence,
                'start_pos': e.start_pos,
                'end_pos': e.end_pos,
                'normalized_value': e.normalized_value,
                'metadata': e.metadata
            }
            for e in entities
        ]


def extract_entities(text: str) -> Dict:
    """
    Convenience function to extract all entities.
    
    Returns:
        Dictionary with entities grouped by type
    """
    extractor = MedicalEntityExtractor()
    entities = extractor.extract_all(text)
    
    # Group by type
    grouped = {}
    for entity in entities:
        type_name = entity.type.value
        if type_name not in grouped:
            grouped[type_name] = []
        grouped[type_name].append({
            'value': entity.value,
            'confidence': entity.confidence,
            'normalized': entity.normalized_value,
            'position': (entity.start_pos, entity.end_pos),
            'metadata': entity.metadata
        })
    
    return {
        'entities': extractor.entities_to_dict(entities),
        'grouped': grouped,
        'total_count': len(entities)
    }
