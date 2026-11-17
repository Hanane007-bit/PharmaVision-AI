"""
Section Classifier for Medical Packaging Text

Identifies and classifies different sections:
- Product Identification
- Composition
- Indications
- Posologie (Dosage)
- Mode d'emploi (Usage Instructions)
- Contre-indications (Contraindications)
- Effets indésirables (Side Effects)
- Précautions (Precautions)
- Conservation (Storage)
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class SectionType(Enum):
    """Types of sections found on medical packaging."""
    PRODUCT_IDENTIFICATION = "product_identification"
    COMPOSITION = "composition"
    INDICATIONS = "indications"
    POSOLOGIE = "posologie"
    MODE_EMPLOI = "mode_emploi"
    CONTRE_INDICATIONS = "contre_indications"
    EFFETS_INDESIRABLES = "effets_indesirables"
    PRECAUTIONS = "precautions"
    CONSERVATION = "conservation"
    MANUFACTURER = "manufacturer"
    UNKNOWN = "unknown"


@dataclass
class Section:
    """Represents an identified section."""
    type: SectionType
    title: Optional[str]
    content: str
    confidence: float
    start_pos: int
    end_pos: int


class SectionClassifier:
    """Classifies text into medical packaging sections using keyword matching and patterns."""
    
    # Section header keywords (French and English)
    SECTION_KEYWORDS: Dict[SectionType, List[str]] = {
        SectionType.PRODUCT_IDENTIFICATION: [
            'dénomination', 'nom du médicament', 'product name',
            'médicament', 'medication', 'drug'
        ],
        SectionType.COMPOSITION: [
            'composition', 'principe actif', 'principes actifs',
            'active ingredient', 'excipient', 'excipients',
            'substance active', 'for each', 'pour un',
        ],
        SectionType.INDICATIONS: [
            'indication', 'indications', 'indiqué pour', 'indiqué dans',
            'traitement de', 'treatment of', 'soulage', 'relieves',
            'utilisé pour', 'used for', 'used to', 'utilisé en cas',
            'dans quel cas', 'when to use', 'quand utiliser',
        ],
        SectionType.POSOLOGIE: [
            'posologie', 'dosage', 'dose', 'doses', 'dosing',
            'mode d\'administration', 'adultes', 'enfants',
            'prendre', 'take', 'administrer', 'administer',
            'quantité', 'quantity', 'combien',
        ],
        SectionType.MODE_EMPLOI: [
            'mode d\'emploi', 'mode d\'utilisation', 'instructions',
            'how to use', 'comment utiliser', 'utilisation',
            'administration', 'how to take', 'comment prendre',
            'voie d\'administration', 'route of administration',
        ],
        SectionType.CONTRE_INDICATIONS: [
            'contre-indication', 'contre-indications', 'contraindication',
            'ne pas utiliser', 'do not use', 'ne pas prendre',
            'do not take', 'quand ne pas', 'when not to',
            'déconseillé', 'not recommended', 'interdit',
            'ne jamais', 'never', 'à éviter', 'avoid',
        ],
        SectionType.EFFETS_INDESIRABLES: [
            'effet indésirable', 'effets indésirables', 'side effect',
            'effet secondaire', 'effets secondaires', 'side effects',
            'réaction', 'reactions', 'adverse', 'unwanted effects',
            'peut provoquer', 'may cause', 'risque de',
        ],
        SectionType.PRECAUTIONS: [
            'précaution', 'précautions', 'precaution', 'precautions',
            'avertissement', 'avertissements', 'warning', 'warnings',
            'mise en garde', 'attention', 'caution',
            'important', 'à savoir', 'be aware',
            'en cas de', 'if you', 'si vous',
        ],
        SectionType.CONSERVATION: [
            'conservation', 'storage', 'conserver', 'store',
            'température', 'temperature', 'garder', 'keep',
            'durée de conservation', 'shelf life',
            'conditions de conservation', 'storage conditions',
            'à l\'abri', 'protect from', 'hors de portée',
            'keep out of reach', 'péremption', 'expiry',
        ],
        SectionType.MANUFACTURER: [
            'fabriqué par', 'manufactured by', 'fabricant',
            'manufacturer', 'laboratoire', 'laboratory',
            'distribué par', 'distributed by', 'exploitant',
            'titulaire', 'holder', 'commercialisé',
        ],
    }
    
    # Section header patterns (explicit headers)
    HEADER_PATTERNS = [
        # "POSOLOGIE:" or "Posologie :"
        re.compile(r'^([A-ZÀÂÉÈÊËÏÎÔÙÛÜÇ][A-ZÀÂÉÈÊËÏÎÔÙÛÜÇ\s\'\-]+)\s*[:\.]?\s*$', re.MULTILINE),
        # "1. Indications" or "• Posologie"
        re.compile(r'^[\d•\-\*]\s*\.?\s*([A-ZÀÂÉÈÊËÏÎÔÙÛÜÇ][a-zàâäéèêëïîôùûüçœæ\s\'\-]+)\s*[:\.]?\s*$', re.MULTILINE),
        # "[Indications]" or "(Posologie)"
        re.compile(r'^[\[\(]([A-Za-zàâäéèêëïîôùûüçœæ\s\'\-]+)[\]\)]\s*$', re.MULTILINE),
    ]
    
    def __init__(self):
        """Initialize the section classifier."""
        self._build_keyword_index()
    
    def _build_keyword_index(self):
        """Build a reverse index from keywords to section types."""
        self.keyword_to_section = {}
        for section_type, keywords in self.SECTION_KEYWORDS.items():
            for keyword in keywords:
                self.keyword_to_section[keyword.lower()] = section_type
    
    def classify(self, text: str) -> List[Section]:
        """
        Classify text into sections.
        
        Args:
            text: Preprocessed medical packaging text
            
        Returns:
            List of identified sections
        """
        sections = []
        
        # First, try to find explicit section headers
        header_sections = self._find_header_sections(text)
        
        if header_sections:
            sections = header_sections
        else:
            # Fall back to keyword-based classification
            sections = self._classify_by_keywords(text)
        
        # Fill gaps and clean up overlaps
        sections = self._post_process_sections(sections, text)
        
        return sections
    
    def _find_header_sections(self, text: str) -> List[Section]:
        """Find sections based on explicit headers."""
        sections = []
        header_positions = []
        
        # Find all potential headers
        for pattern in self.HEADER_PATTERNS:
            for match in pattern.finditer(text):
                header_text = match.group(1).strip()
                section_type = self._classify_header(header_text)
                if section_type != SectionType.UNKNOWN:
                    header_positions.append({
                        'type': section_type,
                        'title': header_text,
                        'start': match.start(),
                        'header_end': match.end(),
                        'confidence': 0.90
                    })
        
        # Sort by position
        header_positions.sort(key=lambda x: x['start'])
        
        # Create sections from headers
        for i, header in enumerate(header_positions):
            # Section content goes until next header or end of text
            start = header['header_end']
            end = header_positions[i + 1]['start'] if i + 1 < len(header_positions) else len(text)
            content = text[start:end].strip()
            
            if content:
                sections.append(Section(
                    type=header['type'],
                    title=header['title'],
                    content=content,
                    confidence=header['confidence'],
                    start_pos=header['start'],
                    end_pos=end
                ))
        
        return sections
    
    def _classify_header(self, header_text: str) -> SectionType:
        """Classify a header text to a section type."""
        header_lower = header_text.lower()
        
        # Check exact matches first
        if header_lower in self.keyword_to_section:
            return self.keyword_to_section[header_lower]
        
        # Check partial matches
        best_match = None
        best_score = 0
        
        for keyword, section_type in self.keyword_to_section.items():
            if keyword in header_lower or header_lower in keyword:
                score = len(keyword) / max(len(header_lower), len(keyword))
                if score > best_score:
                    best_score = score
                    best_match = section_type
        
        return best_match if best_match and best_score > 0.5 else SectionType.UNKNOWN
    
    def _classify_by_keywords(self, text: str) -> List[Section]:
        """Classify based on keyword presence in sentences."""
        sections = []
        
        # Split into sentences/paragraphs
        paragraphs = re.split(r'\n\s*\n|\.\s+', text)
        
        current_section = None
        current_content = []
        current_start = 0
        
        position = 0
        for para in paragraphs:
            para = para.strip()
            if not para:
                position += 1
                continue
            
            # Find position in original text
            try:
                para_start = text.index(para, position)
            except ValueError:
                para_start = position
            
            # Classify this paragraph
            section_type, confidence = self._classify_paragraph(para)
            
            if section_type != SectionType.UNKNOWN:
                # Save previous section if exists
                if current_section and current_content:
                    content = ' '.join(current_content)
                    sections.append(Section(
                        type=current_section['type'],
                        title=None,
                        content=content,
                        confidence=current_section['confidence'],
                        start_pos=current_start,
                        end_pos=para_start
                    ))
                
                # Start new section
                current_section = {'type': section_type, 'confidence': confidence}
                current_content = [para]
                current_start = para_start
            elif current_section:
                current_content.append(para)
            
            position = para_start + len(para)
        
        # Save last section
        if current_section and current_content:
            content = ' '.join(current_content)
            sections.append(Section(
                type=current_section['type'],
                title=None,
                content=content,
                confidence=current_section['confidence'],
                start_pos=current_start,
                end_pos=len(text)
            ))
        
        return sections
    
    def _classify_paragraph(self, para: str) -> Tuple[SectionType, float]:
        """Classify a single paragraph."""
        para_lower = para.lower()
        
        # Count keyword matches for each section type
        scores = {}
        for section_type, keywords in self.SECTION_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                if keyword in para_lower:
                    # Weight by keyword length (longer = more specific)
                    score += len(keyword) / 10
            scores[section_type] = score
        
        # Get best match
        best_type = max(scores, key=scores.get)
        best_score = scores[best_type]
        
        if best_score > 0.5:
            confidence = min(0.85, 0.5 + best_score * 0.1)
            return best_type, confidence
        
        return SectionType.UNKNOWN, 0.0
    
    def _post_process_sections(self, sections: List[Section], text: str) -> List[Section]:
        """Post-process sections to fill gaps and merge similar."""
        if not sections:
            return sections
        
        # Sort by position
        sections.sort(key=lambda s: s.start_pos)
        
        # Remove overlaps (keep higher confidence)
        cleaned = []
        for section in sections:
            if not cleaned:
                cleaned.append(section)
            else:
                last = cleaned[-1]
                if section.start_pos < last.end_pos:
                    # Overlap - keep higher confidence
                    if section.confidence > last.confidence:
                        cleaned[-1] = section
                else:
                    cleaned.append(section)
        
        return cleaned
    
    def get_section_summary(self, sections: List[Section]) -> Dict:
        """Get a summary of classified sections."""
        summary = {
            'total_sections': len(sections),
            'section_types': [],
            'average_confidence': 0.0,
            'sections': []
        }
        
        if sections:
            summary['average_confidence'] = sum(s.confidence for s in sections) / len(sections)
            summary['section_types'] = list(set(s.type.value for s in sections))
        
        for section in sections:
            summary['sections'].append({
                'type': section.type.value,
                'title': section.title,
                'content_preview': section.content[:100] + '...' if len(section.content) > 100 else section.content,
                'confidence': section.confidence,
                'char_count': len(section.content)
            })
        
        return summary


def classify_sections(text: str) -> Dict:
    """
    Convenience function to classify text into sections.
    
    Returns:
        Dictionary with sections and summary
    """
    classifier = SectionClassifier()
    sections = classifier.classify(text)
    summary = classifier.get_section_summary(sections)
    
    return {
        'sections': [
            {
                'type': s.type.value,
                'title': s.title,
                'content': s.content,
                'confidence': s.confidence,
                'position': (s.start_pos, s.end_pos)
            }
            for s in sections
        ],
        'summary': summary
    }
