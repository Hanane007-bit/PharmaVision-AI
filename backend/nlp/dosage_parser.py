"""
Dosage Parser for Medical Packaging Text

Parses and structures dosage instructions:
- Frequency (3 fois par jour, every 6 hours)
- Quantity (1-2 comprimés, half tablet)
- Age-based dosing (enfants 6-12 ans)
- Maximum limits (ne pas dépasser 4g)
- Duration (pendant 5 jours)
"""

import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class DoseType(Enum):
    """Types of dosage information."""
    STANDARD = "standard"
    PEDIATRIC = "pediatric"
    ADULT = "adult"
    ELDERLY = "elderly"
    MAXIMUM = "maximum"
    LOADING = "loading"
    MAINTENANCE = "maintenance"


@dataclass
class DosageInstruction:
    """Represents a parsed dosage instruction."""
    raw_text: str
    dose_type: DoseType
    quantity: Optional[str] = None
    quantity_min: Optional[float] = None
    quantity_max: Optional[float] = None
    unit: Optional[str] = None
    frequency: Optional[str] = None
    frequency_value: Optional[int] = None
    frequency_unit: Optional[str] = None
    interval_hours: Optional[int] = None
    duration: Optional[str] = None
    duration_value: Optional[int] = None
    duration_unit: Optional[str] = None
    age_group: Optional[str] = None
    age_min: Optional[int] = None
    age_max: Optional[int] = None
    weight_min: Optional[float] = None
    weight_max: Optional[float] = None
    max_daily: Optional[str] = None
    max_daily_value: Optional[float] = None
    max_daily_unit: Optional[str] = None
    route: Optional[str] = None
    special_instructions: List[str] = field(default_factory=list)
    confidence: float = 0.0


class DosageParser:
    """Parses dosage instructions from medical text."""
    
    # Unit mappings
    UNIT_MAP = {
        'comprimé': 'tablet', 'comprimés': 'tablet',
        'tablet': 'tablet', 'tablets': 'tablet',
        'gélule': 'capsule', 'gélules': 'capsule',
        'capsule': 'capsule', 'capsules': 'capsule',
        'cuillère': 'spoon', 'cuillères': 'spoon',
        'mesure': 'measure', 'mesures': 'measure',
        'dose': 'dose', 'doses': 'dose',
        'sachet': 'sachet', 'sachets': 'sachet',
        'goutte': 'drop', 'gouttes': 'drop',
        'ml': 'ml', 'millilitres': 'ml',
        'mg': 'mg', 'milligrammes': 'mg',
        'g': 'g', 'grammes': 'g',
    }
    
    # Frequency unit mappings
    FREQ_UNIT_MAP = {
        'jour': 'day', 'daily': 'day', 'journée': 'day', 'day': 'day',
        'heure': 'hour', 'heures': 'hour', 'hour': 'hour', 'hours': 'hour', 'h': 'hour',
        'semaine': 'week', 'week': 'week',
        'matin': 'morning', 'morning': 'morning',
        'soir': 'evening', 'evening': 'evening',
        'midi': 'noon', 'noon': 'noon',
        'coucher': 'bedtime', 'bedtime': 'bedtime',
    }
    
    # Duration unit mappings
    DURATION_UNIT_MAP = {
        'jour': 'day', 'jours': 'day', 'day': 'day', 'days': 'day',
        'semaine': 'week', 'semaines': 'week', 'week': 'week', 'weeks': 'week',
        'mois': 'month', 'month': 'month', 'months': 'month',
    }
    
    def __init__(self):
        """Initialize the dosage parser."""
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for dosage parsing."""
        
        # Quantity patterns
        self.quantity_patterns = [
            # "1 comprimé", "2 tablets", "1-2 comprimés"
            re.compile(
                r'(\d+(?:\s*[-à]\s*\d+)?)\s*'
                r'(comprimés?|tablets?|gélules?|capsules?|cuillères?|mesures?|doses?|sachets?|gouttes?)',
                re.IGNORECASE
            ),
            # "½ comprimé", "1/2 tablet"
            re.compile(
                r'([½¼¾]|\d+\/\d+)\s*'
                r'(comprimés?|tablets?|gélules?|capsules?)',
                re.IGNORECASE
            ),
            # "demi-comprimé"
            re.compile(
                r'(demi|half)[-\s]?(comprimé|tablet|dose)',
                re.IGNORECASE
            ),
        ]
        
        # Frequency patterns
        self.frequency_patterns = [
            # "3 fois par jour"
            re.compile(
                r'(\d+)\s*(?:fois|times?|x)\s*(?:par|per|/)\s*'
                r'(jour|journée|day|daily|semaine|week)',
                re.IGNORECASE
            ),
            # "toutes les 6 heures", "every 6 hours"
            re.compile(
                r'(?:toutes?\s*les?|every|chaque|all)\s*'
                r'(\d+)\s*'
                r'(heures?|hours?|h)',
                re.IGNORECASE
            ),
            # "matin et soir", "morning and evening"
            re.compile(
                r'(matin|soir|midi|morning|evening|noon|coucher|bedtime)'
                r'(?:\s*(?:et|and|,)\s*'
                r'(matin|soir|midi|morning|evening|noon|coucher|bedtime))*',
                re.IGNORECASE
            ),
            # "au lever" / "au coucher"
            re.compile(
                r'(?:au|à|at)\s*(lever|coucher|réveil|bedtime|wake)',
                re.IGNORECASE
            ),
        ]
        
        # Duration patterns
        self.duration_patterns = [
            # "pendant 5 jours", "for 3 days"
            re.compile(
                r'(?:pendant|durant|for|during|sur)\s*'
                r'(\d+)\s*'
                r'(jours?|days?|semaines?|weeks?|mois|months?)',
                re.IGNORECASE
            ),
            # "5 jours de traitement"
            re.compile(
                r'(\d+)\s*'
                r'(jours?|days?|semaines?|weeks?)\s*'
                r'(?:de\s+)?(?:traitement|treatment)?',
                re.IGNORECASE
            ),
        ]
        
        # Maximum dosage patterns
        self.max_patterns = [
            # "ne pas dépasser 4 g par jour"
            re.compile(
                r'(?:ne\s*pas\s*dépasser|do\s*not\s*exceed|maximum|max\.?)\s*'
                r'(\d+(?:[.,]\d+)?)\s*'
                r'(mg|g|comprimés?|tablets?|doses?|ml)?\s*'
                r'(?:par|per|/)\s*'
                r'(jour|day|24\s*h|daily)?',
                re.IGNORECASE
            ),
            # "maximum 8 comprimés"
            re.compile(
                r'(?:maximum|max\.?)\s*:?\s*'
                r'(\d+)\s*'
                r'(comprimés?|tablets?|doses?|g|mg)?',
                re.IGNORECASE
            ),
        ]
        
        # Age group patterns
        self.age_patterns = [
            # "Adultes et enfants de plus de 12 ans"
            re.compile(
                r'(adultes?|adults?|enfants?|children?|nourrissons?|infants?|'
                r'personnes?\s*âgées?|elderly)'
                r'(?:\s*(?:et|and)\s*'
                r'(adultes?|adults?|enfants?|children?))?'
                r'(?:\s*(?:de\s+)?(?:plus|over|moins|under)?\s*(?:de\s+)?'
                r'(\d+)(?:\s*[-à]\s*(\d+))?\s*'
                r'(ans?|years?|mois|months?|kg|kilogrammes?))?',
                re.IGNORECASE
            ),
            # "6-12 ans: 1/2 comprimé"
            re.compile(
                r'(\d+)\s*[-à]\s*(\d+)\s*'
                r'(ans?|years?|mois|months?)\s*'
                r'[:\s]*'
                r'(.+?)(?=\d+\s*[-à]|\.|$)',
                re.IGNORECASE
            ),
            # "à partir de 6 ans"
            re.compile(
                r'(?:à\s*partir\s*de|from|dès)\s*'
                r'(\d+)\s*'
                r'(ans?|years?|mois|months?)',
                re.IGNORECASE
            ),
        ]
        
        # Route patterns
        self.route_patterns = [
            re.compile(r'\b(oral|voie\s*orale|par\s*voie\s*orale)\b', re.IGNORECASE),
            re.compile(r'\b(rectal|voie\s*rectale)\b', re.IGNORECASE),
            re.compile(r'\b(topique|cutané|application\s*cutanée)\b', re.IGNORECASE),
            re.compile(r'\b(avec\s*de\s*l\'eau|with\s*water)\b', re.IGNORECASE),
            re.compile(r'\b(pendant\s*le\s*repas|during\s*meal|au\s*cours\s*du\s*repas)\b', re.IGNORECASE),
            re.compile(r'\b(à\s*jeun|on\s*empty\s*stomach|avant\s*le\s*repas)\b', re.IGNORECASE),
        ]
        
        # Interval patterns
        self.interval_patterns = [
            # "respecter un intervalle de 6h minimum"
            re.compile(
                r'(?:intervalle|interval|espacement|space)\s*'
                r'(?:de\s*|of\s*)?'
                r'(\d+)\s*'
                r'(heures?|hours?|h)\s*'
                r'(?:minimum|min\.?|au\s*moins)?',
                re.IGNORECASE
            ),
            # "minimum 6 heures entre les prises"
            re.compile(
                r'(?:minimum|min\.?|au\s*moins)\s*'
                r'(\d+)\s*'
                r'(heures?|hours?|h)\s*'
                r'(?:entre|between)',
                re.IGNORECASE
            ),
        ]
    
    def parse(self, text: str) -> List[DosageInstruction]:
        """
        Parse dosage instructions from text.
        
        Args:
            text: Medical packaging text
            
        Returns:
            List of parsed dosage instructions
        """
        instructions = []
        
        # Split text into potential instruction chunks
        chunks = self._split_into_chunks(text)
        
        for chunk in chunks:
            instruction = self._parse_chunk(chunk)
            if instruction:
                instructions.append(instruction)
        
        return instructions
    
    def _split_into_chunks(self, text: str) -> List[str]:
        """Split text into chunks that might contain dosage instructions."""
        # Split by common separators
        chunks = re.split(r'[\n;]|(?<=\.)\s+', text)
        
        # Also look for age-group based sections
        age_chunks = re.split(r'(?=(?:adultes?|enfants?|children?|adults?)[\s:])', text, flags=re.IGNORECASE)
        
        all_chunks = []
        for chunk in chunks + age_chunks:
            chunk = chunk.strip()
            if chunk and len(chunk) > 5:
                all_chunks.append(chunk)
        
        return list(set(all_chunks))  # Remove duplicates
    
    def _parse_chunk(self, text: str) -> Optional[DosageInstruction]:
        """Parse a single text chunk for dosage information."""
        instruction = DosageInstruction(
            raw_text=text,
            dose_type=DoseType.STANDARD
        )
        
        has_info = False
        
        # Extract quantity
        quantity_info = self._extract_quantity(text)
        if quantity_info:
            instruction.quantity = quantity_info.get('text')
            instruction.quantity_min = quantity_info.get('min')
            instruction.quantity_max = quantity_info.get('max')
            instruction.unit = quantity_info.get('unit')
            has_info = True
        
        # Extract frequency
        frequency_info = self._extract_frequency(text)
        if frequency_info:
            instruction.frequency = frequency_info.get('text')
            instruction.frequency_value = frequency_info.get('value')
            instruction.frequency_unit = frequency_info.get('unit')
            instruction.interval_hours = frequency_info.get('interval_hours')
            has_info = True
        
        # Extract duration
        duration_info = self._extract_duration(text)
        if duration_info:
            instruction.duration = duration_info.get('text')
            instruction.duration_value = duration_info.get('value')
            instruction.duration_unit = duration_info.get('unit')
            has_info = True
        
        # Extract maximum dosage
        max_info = self._extract_maximum(text)
        if max_info:
            instruction.max_daily = max_info.get('text')
            instruction.max_daily_value = max_info.get('value')
            instruction.max_daily_unit = max_info.get('unit')
            has_info = True
        
        # Extract age group
        age_info = self._extract_age_group(text)
        if age_info:
            instruction.age_group = age_info.get('group')
            instruction.age_min = age_info.get('age_min')
            instruction.age_max = age_info.get('age_max')
            instruction.weight_min = age_info.get('weight_min')
            instruction.weight_max = age_info.get('weight_max')
            instruction.dose_type = age_info.get('type', DoseType.STANDARD)
            has_info = True
        
        # Extract route
        route_info = self._extract_route(text)
        if route_info:
            instruction.route = route_info
            instruction.special_instructions.append(route_info)
            has_info = True
        
        # Extract interval
        interval_info = self._extract_interval(text)
        if interval_info:
            instruction.interval_hours = interval_info
            has_info = True
        
        if has_info:
            instruction.confidence = self._calculate_confidence(instruction)
            return instruction
        
        return None
    
    def _extract_quantity(self, text: str) -> Optional[Dict]:
        """Extract quantity from text."""
        for pattern in self.quantity_patterns:
            match = pattern.search(text)
            if match:
                quantity_str = match.group(1)
                unit_str = match.group(2) if len(match.groups()) > 1 else None
                
                # Parse quantity value(s)
                min_val, max_val = self._parse_quantity_value(quantity_str)
                
                # Normalize unit
                unit = self.UNIT_MAP.get(unit_str.lower(), unit_str) if unit_str else None
                
                return {
                    'text': match.group(),
                    'min': min_val,
                    'max': max_val,
                    'unit': unit
                }
        
        return None
    
    def _parse_quantity_value(self, quantity_str: str) -> tuple:
        """Parse quantity string to min/max values."""
        # Handle fractions
        fraction_map = {'½': 0.5, '¼': 0.25, '¾': 0.75, 'demi': 0.5, 'half': 0.5}
        
        for frac, val in fraction_map.items():
            if frac in quantity_str.lower():
                return val, val
        
        # Handle ranges (1-2)
        range_match = re.search(r'(\d+)\s*[-à]\s*(\d+)', quantity_str)
        if range_match:
            return float(range_match.group(1)), float(range_match.group(2))
        
        # Handle simple numbers
        num_match = re.search(r'(\d+(?:[.,]\d+)?)', quantity_str)
        if num_match:
            val = float(num_match.group(1).replace(',', '.'))
            return val, val
        
        return None, None
    
    def _extract_frequency(self, text: str) -> Optional[Dict]:
        """Extract frequency from text."""
        for pattern in self.frequency_patterns:
            match = pattern.search(text)
            if match:
                result = {'text': match.group()}
                
                # Try to extract numeric value
                groups = match.groups()
                if groups[0] and groups[0].isdigit():
                    result['value'] = int(groups[0])
                    if len(groups) > 1 and groups[1]:
                        result['unit'] = self.FREQ_UNIT_MAP.get(groups[1].lower(), groups[1])
                        
                        # Calculate interval in hours
                        if result['unit'] == 'hour':
                            result['interval_hours'] = int(groups[0])
                        elif result['unit'] == 'day' and result['value']:
                            result['interval_hours'] = 24 // result['value']
                else:
                    # Handle "matin et soir" type
                    times = [g for g in groups if g and g.lower() in self.FREQ_UNIT_MAP]
                    if times:
                        result['value'] = len(times)
                        result['unit'] = 'day'
                
                return result
        
        return None
    
    def _extract_duration(self, text: str) -> Optional[Dict]:
        """Extract duration from text."""
        for pattern in self.duration_patterns:
            match = pattern.search(text)
            if match:
                value = int(match.group(1))
                unit_raw = match.group(2)
                unit = self.DURATION_UNIT_MAP.get(unit_raw.lower(), unit_raw)
                
                return {
                    'text': match.group(),
                    'value': value,
                    'unit': unit
                }
        
        return None
    
    def _extract_maximum(self, text: str) -> Optional[Dict]:
        """Extract maximum dosage from text."""
        for pattern in self.max_patterns:
            match = pattern.search(text)
            if match:
                value = float(match.group(1).replace(',', '.'))
                unit = match.group(2) if len(match.groups()) > 1 else None
                
                if unit:
                    unit = self.UNIT_MAP.get(unit.lower(), unit)
                
                return {
                    'text': match.group(),
                    'value': value,
                    'unit': unit
                }
        
        return None
    
    def _extract_age_group(self, text: str) -> Optional[Dict]:
        """Extract age group information from text."""
        for pattern in self.age_patterns:
            match = pattern.search(text)
            if match:
                result = {}
                groups = match.groups()
                
                # Determine group type
                group_text = groups[0].lower() if groups[0] else ''
                
                if 'adulte' in group_text or 'adult' in group_text:
                    result['group'] = 'adult'
                    result['type'] = DoseType.ADULT
                elif 'enfant' in group_text or 'child' in group_text:
                    result['group'] = 'pediatric'
                    result['type'] = DoseType.PEDIATRIC
                elif 'âgé' in group_text or 'elderly' in group_text:
                    result['group'] = 'elderly'
                    result['type'] = DoseType.ELDERLY
                elif 'nourrisson' in group_text or 'infant' in group_text:
                    result['group'] = 'infant'
                    result['type'] = DoseType.PEDIATRIC
                
                # Try to extract age range
                for g in groups[1:]:
                    if g and g.isdigit():
                        if 'age_min' not in result:
                            result['age_min'] = int(g)
                        else:
                            result['age_max'] = int(g)
                
                return result
        
        return None
    
    def _extract_route(self, text: str) -> Optional[str]:
        """Extract administration route from text."""
        for pattern in self.route_patterns:
            match = pattern.search(text)
            if match:
                return match.group()
        return None
    
    def _extract_interval(self, text: str) -> Optional[int]:
        """Extract minimum interval in hours."""
        for pattern in self.interval_patterns:
            match = pattern.search(text)
            if match:
                return int(match.group(1))
        return None
    
    def _calculate_confidence(self, instruction: DosageInstruction) -> float:
        """Calculate confidence score for the instruction."""
        score = 0.5  # Base score
        
        # Add points for each extracted component
        if instruction.quantity:
            score += 0.1
        if instruction.frequency:
            score += 0.1
        if instruction.duration:
            score += 0.05
        if instruction.max_daily:
            score += 0.1
        if instruction.age_group:
            score += 0.05
        if instruction.route:
            score += 0.05
        if instruction.interval_hours:
            score += 0.05
        
        return min(0.95, score)
    
    def to_dict(self, instructions: List[DosageInstruction]) -> List[Dict]:
        """Convert instructions to dictionary format."""
        return [
            {
                'raw_text': i.raw_text,
                'dose_type': i.dose_type.value,
                'quantity': i.quantity,
                'quantity_range': [i.quantity_min, i.quantity_max] if i.quantity_min else None,
                'unit': i.unit,
                'frequency': i.frequency,
                'frequency_per_day': i.frequency_value if i.frequency_unit == 'day' else None,
                'interval_hours': i.interval_hours,
                'duration': i.duration,
                'duration_days': i.duration_value if i.duration_unit == 'day' else None,
                'age_group': i.age_group,
                'age_range': [i.age_min, i.age_max] if i.age_min else None,
                'max_daily': i.max_daily,
                'route': i.route,
                'special_instructions': i.special_instructions,
                'confidence': i.confidence
            }
            for i in instructions
        ]


def parse_dosage(text: str) -> Dict:
    """
    Convenience function to parse dosage from text.
    
    Returns:
        Dictionary with parsed dosage instructions
    """
    parser = DosageParser()
    instructions = parser.parse(text)
    
    return {
        'instructions': parser.to_dict(instructions),
        'count': len(instructions),
        'has_pediatric': any(i.dose_type == DoseType.PEDIATRIC for i in instructions),
        'has_adult': any(i.dose_type == DoseType.ADULT for i in instructions),
        'has_maximum': any(i.max_daily for i in instructions),
    }
