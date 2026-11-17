"""
Warning Detector for Medical Packaging Text

Detects and classifies warnings by severity:
- Critical: "Ne jamais", "Danger", "Contre-indiqué"
- Important: "Attention", "Précaution"
- Informational: "Recommandé", "Conseillé"
"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum


class WarningSeverity(Enum):
    """Severity levels for warnings."""
    CRITICAL = "critical"      # Must follow, serious consequences
    HIGH = "high"              # Strong recommendation
    MEDIUM = "medium"          # Should be followed
    LOW = "low"                # Advice, informational


class WarningCategory(Enum):
    """Categories of warnings."""
    CONTRAINDICATION = "contraindication"
    OVERDOSE = "overdose"
    INTERACTION = "interaction"
    ALLERGY = "allergy"
    PREGNANCY = "pregnancy"
    PEDIATRIC = "pediatric"
    ELDERLY = "elderly"
    DRIVING = "driving"
    ALCOHOL = "alcohol"
    STORAGE = "storage"
    EXPIRATION = "expiration"
    SIDE_EFFECT = "side_effect"
    PRECAUTION = "precaution"
    GENERAL = "general"


@dataclass
class Warning:
    """Represents a detected warning."""
    text: str
    category: WarningCategory
    severity: WarningSeverity
    keywords_matched: List[str]
    confidence: float
    start_pos: int
    end_pos: int
    normalized_text: Optional[str] = None


class WarningDetector:
    """Detects and classifies warnings from medical packaging text."""
    
    # Critical severity keywords
    CRITICAL_KEYWORDS = {
        # French
        'ne jamais', 'danger', 'mortel', 'fatal', 'toxique',
        'risque de décès', 'risque vital', 'urgence',
        'strictement contre-indiqué', 'formellement contre-indiqué',
        'peut être mortel', 'dangereux pour',
        # English
        'never', 'fatal', 'deadly', 'life-threatening', 'emergency',
        'strictly contraindicated', 'must not',
    }
    
    # High severity keywords
    HIGH_KEYWORDS = {
        # French
        'contre-indiqué', 'contre-indication', 'interdit',
        'ne pas utiliser', 'ne pas prendre', 'ne pas dépasser',
        'à éviter absolument', 'proscrire',
        'surdosage', 'intoxication',
        # English
        'contraindicated', 'do not use', 'do not take', 'prohibited',
        'do not exceed', 'overdose', 'avoid',
    }
    
    # Medium severity keywords
    MEDIUM_KEYWORDS = {
        # French
        'attention', 'précaution', 'avertissement', 'prudence',
        'déconseillé', 'éviter', 'mise en garde',
        'surveiller', 'consulter un médecin', 'demander conseil',
        # English
        'caution', 'warning', 'precaution', 'not recommended',
        'consult a doctor', 'seek advice', 'monitor',
    }
    
    # Low severity keywords (informational)
    LOW_KEYWORDS = {
        # French
        'recommandé', 'conseillé', 'préférable', 'suggéré',
        'privilégier', 'favoriser', 'information',
        # English
        'recommended', 'advised', 'preferred', 'suggested',
        'informational', 'note',
    }
    
    # Category-specific patterns
    CATEGORY_PATTERNS: Dict[WarningCategory, List[str]] = {
        WarningCategory.CONTRAINDICATION: [
            'contre-indiqué', 'contraindicated', 'ne pas utiliser si',
            'interdit en cas de', 'forbidden',
        ],
        WarningCategory.OVERDOSE: [
            'surdosage', 'overdose', 'ne pas dépasser', 'do not exceed',
            'dose maximale', 'maximum dose', 'intoxication',
            'dose excessive', 'excess dose',
        ],
        WarningCategory.INTERACTION: [
            'interaction', 'associé à', 'combined with', 'avec d\'autres',
            'ne pas prendre avec', 'do not take with',
            'médicaments', 'medication', 'incompatible',
        ],
        WarningCategory.ALLERGY: [
            'allergie', 'allergique', 'allergy', 'allergic',
            'hypersensibilité', 'hypersensitivity', 'anaphylactique',
            'réaction allergique', 'allergic reaction',
        ],
        WarningCategory.PREGNANCY: [
            'grossesse', 'pregnancy', 'enceinte', 'pregnant',
            'allaitement', 'breastfeeding', 'allaitante',
            'femme enceinte', 'nursing', 'lactation',
        ],
        WarningCategory.PEDIATRIC: [
            'enfant', 'child', 'children', 'pédiatrique', 'pediatric',
            'nourrisson', 'infant', 'bébé', 'baby',
            'moins de.*ans', 'under.*years', 'below.*years',
        ],
        WarningCategory.ELDERLY: [
            'personne âgée', 'elderly', 'sujet âgé', 'older adult',
            'plus de 65 ans', 'over 65', 'âg[ée]e',
        ],
        WarningCategory.DRIVING: [
            'conduite', 'driving', 'véhicule', 'vehicle',
            'machine', 'machinery', 'vigilance',
            'somnolence', 'drowsiness', 'attention diminuée',
        ],
        WarningCategory.ALCOHOL: [
            'alcool', 'alcohol', 'boisson alcoolisée',
            'éthylique', 'éthanol', 'ethanol',
        ],
        WarningCategory.STORAGE: [
            'conserver', 'store', 'stockage', 'storage',
            'température', 'temperature', 'lumière', 'light',
            'humidité', 'humidity', 'hors de portée', 'keep out of reach',
        ],
        WarningCategory.EXPIRATION: [
            'péremption', 'expiration', 'périmé', 'expired',
            'date de péremption', 'expiry date', 'après ouverture',
            'validité', 'validity',
        ],
        WarningCategory.SIDE_EFFECT: [
            'effet indésirable', 'effet secondaire', 'side effect',
            'réaction indésirable', 'adverse reaction',
            'peut provoquer', 'may cause', 'risque de',
        ],
        WarningCategory.PRECAUTION: [
            'en cas de', 'if you', 'si vous',
            'informez votre médecin', 'tell your doctor',
            'consulter', 'consult',
        ],
    }
    
    def __init__(self):
        """Initialize the warning detector."""
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for warning detection."""
        # Build combined severity pattern
        all_keywords = set()
        all_keywords.update(self.CRITICAL_KEYWORDS)
        all_keywords.update(self.HIGH_KEYWORDS)
        all_keywords.update(self.MEDIUM_KEYWORDS)
        all_keywords.update(self.LOW_KEYWORDS)
        
        # Create pattern to find sentences containing warning keywords
        self.sentence_pattern = re.compile(
            r'[^.!?\n]*\b(' + '|'.join(re.escape(k) for k in all_keywords) + r')\b[^.!?\n]*[.!?]?',
            re.IGNORECASE
        )
        
        # Compile category patterns
        self.compiled_category_patterns = {}
        for category, patterns in self.CATEGORY_PATTERNS.items():
            self.compiled_category_patterns[category] = [
                re.compile(r'\b' + p + r'\b', re.IGNORECASE) 
                for p in patterns
            ]
    
    def detect(self, text: str) -> List[Warning]:
        """
        Detect warnings in text.
        
        Args:
            text: Medical packaging text
            
        Returns:
            List of detected warnings sorted by severity
        """
        warnings = []
        seen_texts = set()  # Avoid duplicates
        
        # Find all potential warning sentences
        for match in self.sentence_pattern.finditer(text):
            warning_text = match.group().strip()
            
            # Skip if we've seen similar text
            normalized = warning_text.lower()
            if normalized in seen_texts:
                continue
            seen_texts.add(normalized)
            
            # Classify the warning
            warning = self._classify_warning(
                warning_text,
                match.start(),
                match.end()
            )
            
            if warning:
                warnings.append(warning)
        
        # Sort by severity (critical first)
        severity_order = {
            WarningSeverity.CRITICAL: 0,
            WarningSeverity.HIGH: 1,
            WarningSeverity.MEDIUM: 2,
            WarningSeverity.LOW: 3,
        }
        warnings.sort(key=lambda w: severity_order[w.severity])
        
        return warnings
    
    def _classify_warning(self, text: str, start: int, end: int) -> Optional[Warning]:
        """Classify a warning text for severity and category."""
        text_lower = text.lower()
        
        # Determine severity
        severity = WarningSeverity.LOW
        matched_keywords = []
        
        for keyword in self.CRITICAL_KEYWORDS:
            if keyword in text_lower:
                severity = WarningSeverity.CRITICAL
                matched_keywords.append(keyword)
        
        if severity == WarningSeverity.LOW:
            for keyword in self.HIGH_KEYWORDS:
                if keyword in text_lower:
                    severity = WarningSeverity.HIGH
                    matched_keywords.append(keyword)
        
        if severity == WarningSeverity.LOW:
            for keyword in self.MEDIUM_KEYWORDS:
                if keyword in text_lower:
                    severity = WarningSeverity.MEDIUM
                    matched_keywords.append(keyword)
        
        if severity == WarningSeverity.LOW:
            for keyword in self.LOW_KEYWORDS:
                if keyword in text_lower:
                    matched_keywords.append(keyword)
        
        # Determine category
        category = WarningCategory.GENERAL
        best_match_count = 0
        
        for cat, patterns in self.compiled_category_patterns.items():
            match_count = sum(1 for p in patterns if p.search(text))
            if match_count > best_match_count:
                best_match_count = match_count
                category = cat
        
        # Calculate confidence
        confidence = 0.5
        if len(matched_keywords) >= 2:
            confidence += 0.2
        if best_match_count >= 1:
            confidence += 0.1
        if severity in [WarningSeverity.CRITICAL, WarningSeverity.HIGH]:
            confidence += 0.1
        
        confidence = min(0.95, confidence)
        
        # Skip if too generic
        if not matched_keywords and category == WarningCategory.GENERAL:
            return None
        
        # Create normalized version
        normalized = self._normalize_warning(text, category)
        
        return Warning(
            text=text,
            category=category,
            severity=severity,
            keywords_matched=matched_keywords,
            confidence=confidence,
            start_pos=start,
            end_pos=end,
            normalized_text=normalized
        )
    
    def _normalize_warning(self, text: str, category: WarningCategory) -> str:
        """Create a normalized, user-friendly version of the warning."""
        # Remove excessive punctuation
        text = re.sub(r'[!\s]+', ' ', text)
        text = text.strip()
        
        # Ensure text ends with period
        if text and not text.endswith(('.', '!', '?')):
            text += '.'
        
        return text
    
    def get_summary(self, warnings: List[Warning]) -> Dict:
        """Get a summary of detected warnings."""
        summary = {
            'total_count': len(warnings),
            'by_severity': {
                'critical': 0,
                'high': 0,
                'medium': 0,
                'low': 0,
            },
            'by_category': {},
            'critical_warnings': [],
            'high_warnings': [],
        }
        
        for warning in warnings:
            # Count by severity
            summary['by_severity'][warning.severity.value] += 1
            
            # Count by category
            cat = warning.category.value
            summary['by_category'][cat] = summary['by_category'].get(cat, 0) + 1
            
            # Collect critical and high warnings
            if warning.severity == WarningSeverity.CRITICAL:
                summary['critical_warnings'].append({
                    'text': warning.text,
                    'category': warning.category.value,
                })
            elif warning.severity == WarningSeverity.HIGH:
                summary['high_warnings'].append({
                    'text': warning.text,
                    'category': warning.category.value,
                })
        
        return summary
    
    def to_dict(self, warnings: List[Warning]) -> List[Dict]:
        """Convert warnings to dictionary format."""
        return [
            {
                'text': w.text,
                'category': w.category.value,
                'severity': w.severity.value,
                'keywords_matched': w.keywords_matched,
                'confidence': w.confidence,
                'position': (w.start_pos, w.end_pos),
                'normalized_text': w.normalized_text,
            }
            for w in warnings
        ]


def detect_warnings(text: str) -> Dict:
    """
    Convenience function to detect warnings in text.
    
    Returns:
        Dictionary with warnings and summary
    """
    detector = WarningDetector()
    warnings = detector.detect(text)
    summary = detector.get_summary(warnings)
    
    return {
        'warnings': detector.to_dict(warnings),
        'summary': summary
    }
