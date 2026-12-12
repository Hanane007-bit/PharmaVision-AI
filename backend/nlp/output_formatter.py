"""
Output Formatter for Structured JSON Output

Generates final structured output with confidence scores.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class ProductInfo:
    """Product information structure."""
    name: Optional[str] = None
    active_ingredient: Optional[str] = None
    strength: Optional[str] = None
    form: Optional[str] = None
    manufacturer: Optional[str] = None
    confidence: float = 0.0


@dataclass
class PurposeInfo:
    """Purpose/indication information."""
    category: Optional[str] = None
    description: Optional[str] = None
    indications: List[str] = None
    confidence: float = 0.0
    
    def __post_init__(self):
        if self.indications is None:
            self.indications = []


@dataclass
class InstructionInfo:
    """Usage instructions structure."""
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    max_daily: Optional[str] = None
    duration: Optional[str] = None
    administration: Optional[str] = None
    age_specific: List[Dict] = None
    special_instructions: List[str] = None
    confidence: float = 0.0
    
    def __post_init__(self):
        if self.age_specific is None:
            self.age_specific = []
        if self.special_instructions is None:
            self.special_instructions = []


@dataclass
class WarningInfo:
    """Warning information structure."""
    type: str  # contraindication, precaution, side_effect, overdose
    text: str
    severity: str  # critical, high, medium, low
    confidence: float = 0.0


@dataclass
class StorageInfo:
    """Storage information structure."""
    conditions: Optional[str] = None
    temperature: Optional[str] = None
    special_requirements: List[str] = None
    expiration: Optional[str] = None
    confidence: float = 0.0
    
    def __post_init__(self):
        if self.special_requirements is None:
            self.special_requirements = []


class OutputFormatter:
    """Formats NLP pipeline output into structured JSON."""
    
    def __init__(self):
        """Initialize the output formatter."""
        pass
    
    def format(
        self,
        original_text: str,
        preprocessed: Dict,
        entities: Dict,
        sections: Dict,
        dosage: Dict,
        warnings: Dict,
        llm_analysis: Optional[Dict] = None,
        closest_match: Optional[Dict] = None
    ) -> Dict:
        """
        Format all NLP results into final output structure.
        
        Returns:
            Structured dictionary with all extracted information
        """
        output = {
            'metadata': self._format_metadata(original_text, preprocessed),
            'product': self._format_product(entities, llm_analysis, closest_match),
            'closest_medical_match': closest_match,
            'purpose': self._format_purpose(entities, sections, llm_analysis, closest_match),
            'instructions': self._format_instructions(dosage, entities, llm_analysis, closest_match),
            'warnings': self._format_warnings(warnings, entities, llm_analysis, closest_match),
            'storage': self._format_storage(entities, sections, llm_analysis, closest_match),
            'entities': self._format_entities_summary(entities),
            'sections': self._format_sections_summary(sections),
            'nlp_insights': self._generate_insights(entities, sections, warnings, dosage, closest_match),
            'safety_summary': self._generate_safety_summary(warnings, llm_analysis, closest_match),
        }
        
        # Calculate overall confidence
        confidences = []
        for key in ['product', 'purpose', 'instructions', 'storage']:
            if key in output and output[key] and 'confidence' in output[key]:
                confidences.append(output[key]['confidence'])
        
        output['overall_confidence'] = sum(confidences) / len(confidences) if confidences else 0.5
        
        return output


    
    def _format_metadata(self, original_text: str, preprocessed: Dict) -> Dict:
        """Format processing metadata."""
        return {
            'processed_at': datetime.utcnow().isoformat() + 'Z',
            'original_length': len(original_text),
            'cleaned_length': preprocessed.get('char_count_cleaned', len(original_text)),
            'languages_detected': [
                lang for _, lang in preprocessed.get('language_sections', [('', 'fr')])
            ],
            'numbers_found': len(preprocessed.get('numbers', [])),
        }
    
    def _format_product(self, entities: Dict, llm_analysis: Optional[Dict], closest_match: Optional[Dict] = None) -> Dict:
        """Format product information."""
        grouped = entities.get('grouped', {})
        
        product = {
            'name': None,
            'active_ingredient': None,
            'strength': None,
            'form': None,
            'manufacturer': None,
            'confidence': 0.5,
        }
        
        # From closest match (Highest Priority) - but prefer extracted form if available
        if closest_match and closest_match.get('detailed_info', {}).get('product'):
            match_prod = closest_match['detailed_info']['product']
            product['name'] = match_prod.get('name')
            product['active_ingredient'] = match_prod.get('active_ingredient')
            product['strength'] = match_prod.get('strength')
            # Only use match form if no form was extracted from text
            if 'form' not in grouped or not grouped['form']:
                product['form'] = match_prod.get('form')
            product['confidence'] = max(product['confidence'], closest_match.get('confidence', 0.9))
            # Don't return early - continue to check extracted entities for form

        # From entities
        if 'drug_name' in grouped and grouped['drug_name']:
            entity = grouped['drug_name'][0]
            # A catalogue match identifies the full commercial presentation;
            # OCR entities often retain only the first word of that name.
            if not product['name']:
                product['name'] = entity['value']
            product['confidence'] = max(product['confidence'], entity.get('confidence', 0.8))
        
        if 'active_ingredient' in grouped and grouped['active_ingredient']:
            entity = grouped['active_ingredient'][0]
            product['active_ingredient'] = entity.get('normalized') or entity['value']
        
        if 'dosage_strength' in grouped and grouped['dosage_strength']:
            entity = grouped['dosage_strength'][0]
            # Use normalized value if available, otherwise use original value
            strength_value = entity.get('normalized_value') or entity.get('normalized') or entity['value']
            product['strength'] = strength_value
            # Also set dosage field for compatibility
            if not product.get('dosage'):
                product['dosage'] = strength_value
        
        if 'form' in grouped and grouped['form']:
            entity = grouped['form'][0]
            product['form'] = entity.get('normalized') or entity['value']
        
        # Enhance from LLM if available
        if llm_analysis and 'product_summary' in llm_analysis:
            llm_product = llm_analysis['product_summary']
            if not product['name'] and llm_product.get('name'):
                product['name'] = llm_product['name']
            if not product['active_ingredient'] and llm_product.get('active_ingredient'):
                product['active_ingredient'] = llm_product['active_ingredient']
        
        return product
    
    def _format_purpose(
        self,
        entities: Dict,
        sections: Dict,
        llm_analysis: Optional[Dict],
        closest_match: Optional[Dict] = None
    ) -> Dict:
        """Format purpose/indication information."""
        purpose = {
            'category': None,
            'description': None,
            'indications': [],
            'confidence': 0.5,
        }
        
        # From closest match
        if closest_match:
            purpose['category'] = closest_match.get('category')
            purpose['description'] = closest_match.get('description')
            purpose['confidence'] = closest_match.get('confidence', 0.8)
            catalogue_indications = closest_match.get('detailed_info', {}).get('indications') or []
            purpose['indications'].extend(
                indication for indication in catalogue_indications
                if isinstance(indication, str) and indication.strip()
            )
        
        # From LLM analysis
        if llm_analysis and 'product_summary' in llm_analysis:
            if not purpose['category']:
                purpose['category'] = llm_analysis['product_summary'].get('category')
            if not purpose['description']:
                purpose['description'] = llm_analysis['product_summary'].get('general_purpose')
            
            if llm_analysis.get('confidence', {}).get('overall'):
                purpose['confidence'] = max(purpose['confidence'], llm_analysis['confidence']['overall'])
        
        # From sections
        section_list = sections.get('sections', [])
        for section in section_list:
            if section['type'] == 'indications':
                purpose['indications'].append(section['content'][:200])
        
        return purpose
    
    def _format_instructions(
        self,
        dosage: Dict,
        entities: Dict,
        llm_analysis: Optional[Dict],
        closest_match: Optional[Dict] = None
    ) -> Dict:
        """Format usage instructions."""
        instructions = {
            'dosage': None,
            'frequency': None,
            'max_daily': None,
            'duration': None,
            'administration': None,
            'age_specific': [],
            'special_instructions': [],
            'confidence': 0.5,
        }
        
        # From closest match (Highest Priority)
        if closest_match and closest_match.get('detailed_info', {}).get('instructions'):
            match_inst = closest_match['detailed_info']['instructions']
            instructions['dosage'] = match_inst.get('dosage')
            instructions['frequency'] = match_inst.get('frequency')
            instructions['max_daily'] = match_inst.get('max_daily')
            instructions['duration'] = match_inst.get('duration')
            instructions['administration'] = match_inst.get('administration')
            if match_inst.get('special_instructions'):
                instructions['special_instructions'] = match_inst['special_instructions']
            instructions['confidence'] = max(instructions['confidence'], closest_match.get('confidence', 0.9))
            return instructions

        # From dosage parser
        if dosage and dosage.get('instructions'):
            for inst in dosage['instructions']:
                # Take first good instruction for main fields
                if not instructions['dosage'] and inst.get('quantity'):
                    instructions['dosage'] = inst['quantity']
                    instructions['confidence'] = max(instructions['confidence'], inst.get('confidence', 0.7))
                
                if not instructions['frequency'] and inst.get('frequency'):
                    instructions['frequency'] = inst['frequency']
                
                if not instructions['max_daily'] and inst.get('max_daily'):
                    instructions['max_daily'] = inst['max_daily']
                
                if not instructions['duration'] and inst.get('duration'):
                    instructions['duration'] = inst['duration']
                
                if inst.get('route'):
                    instructions['administration'] = inst['route']
                
                # Age-specific dosing
                if inst.get('age_group'):
                    instructions['age_specific'].append({
                        'group': inst['age_group'],
                        'age_range': inst.get('age_range'),
                        'dosage': inst.get('quantity'),
                    })
        
        # From entities - administration route
        grouped = entities.get('grouped', {})
        if 'administration_route' in grouped and not instructions['administration']:
            instructions['administration'] = grouped['administration_route'][0]['value']
        
        # From LLM
        if llm_analysis and 'usage_instructions' in llm_analysis:
            llm_inst = llm_analysis['usage_instructions']
            if not instructions['dosage'] and llm_inst.get('standard_dose'):
                instructions['dosage'] = llm_inst['standard_dose']
            if llm_inst.get('special_instructions'):
                instructions['special_instructions'] = llm_inst['special_instructions']
        
        return instructions
    
    def _format_warnings(
        self,
        warnings: Dict,
        entities: Dict,
        llm_analysis: Optional[Dict],
        closest_match: Optional[Dict] = None
    ) -> List[Dict]:
        """Format warnings as list."""
        formatted_warnings = []
        
        # From closest match (Highest Priority)
        if closest_match and closest_match.get('detailed_info', {}).get('warnings'):
            for w in closest_match['detailed_info']['warnings']:
                formatted_warnings.append({
                    'type': w['type'],
                    'text': w['text'],
                    'severity': w['severity'],
                    'confidence': closest_match.get('confidence', 0.9),
                })
            return formatted_warnings

        # From warning detector
        if warnings and warnings.get('warnings'):
            for w in warnings['warnings']:
                formatted_warnings.append({
                    'type': w['category'],
                    'text': w['text'],
                    'severity': w['severity'],
                    'confidence': w['confidence'],
                })
        
        # From entities - contraindications
        grouped = entities.get('grouped', {})
        if 'contraindication' in grouped:
            for c in grouped['contraindication']:
                # Avoid duplicates
                if not any(c['value'] in w['text'] for w in formatted_warnings):
                    formatted_warnings.append({
                        'type': 'contraindication',
                        'text': c['value'],
                        'severity': 'high',
                        'confidence': c.get('confidence', 0.8),
                    })
        
        if 'overdose_warning' in grouped:
            for o in grouped['overdose_warning']:
                if not any(o['value'] in w['text'] for w in formatted_warnings):
                    formatted_warnings.append({
                        'type': 'overdose',
                        'text': o['value'],
                        'severity': 'high',
                        'confidence': o.get('confidence', 0.85),
                    })
        
        # Sort by severity
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        formatted_warnings.sort(key=lambda w: severity_order.get(w['severity'], 4))
        
        return formatted_warnings
    
    def _format_storage(
        self,
        entities: Dict,
        sections: Dict,
        llm_analysis: Optional[Dict],
        closest_match: Optional[Dict] = None
    ) -> Dict:
        """Format storage information."""
        storage = {
            'conditions': None,
            'temperature': None,
            'special_requirements': [],
            'expiration': None,
            'confidence': 0.5,
        }
        
        # From closest match (Highest Priority)
        if closest_match and closest_match.get('detailed_info', {}).get('storage'):
            match_storage = closest_match['detailed_info']['storage']
            storage['conditions'] = match_storage.get('conditions')
            storage['expiration'] = match_storage.get('expiration')
            storage['confidence'] = max(storage['confidence'], closest_match.get('confidence', 0.9))
            return storage

        # From entities
        grouped = entities.get('grouped', {})
        if 'expiration_date' in grouped:
            storage['expiration'] = grouped['expiration_date'][0].get('normalized')
        
        # From sections
        section_list = sections.get('sections', [])
        for section in section_list:
            if section['type'] == 'conservation':
                storage['conditions'] = section['content'][:150]
                storage['confidence'] = section.get('confidence', 0.7)
        
        # From LLM
        if llm_analysis and 'storage' in llm_analysis:
            llm_storage = llm_analysis['storage']
            if not storage['conditions'] and llm_storage.get('conditions'):
                storage['conditions'] = llm_storage['conditions']
            if llm_storage.get('expiry_info'):
                storage['expiration'] = llm_storage['expiry_info']
        
        return storage
    
    def _format_entities_summary(self, entities: Dict) -> Dict:
        """Format entities summary for output."""
        grouped = entities.get('grouped', {})
        
        summary = {
            'total_count': entities.get('total_count', 0),
            'by_type': {},
        }
        
        for entity_type, items in grouped.items():
            summary['by_type'][entity_type] = {
                'count': len(items),
                'values': [item['value'] for item in items[:3]],  # Top 3
            }
        
        return summary
    
    def _format_sections_summary(self, sections: Dict) -> Dict:
        """Format sections summary for output."""
        return sections.get('summary', {})
    
    def _generate_insights(
        self,
        entities: Dict,
        sections: Dict,
        warnings: Dict,
        dosage: Dict,
        closest_match: Optional[Dict] = None
    ) -> Dict:
        """Generate NLP insights panel data."""
        insights = {
            'entity_count': entities.get('total_count', 0),
            'section_count': sections.get('summary', {}).get('total_sections', 0),
            'warning_count': warnings.get('summary', {}).get('total_count', 0),
            'critical_warning_count': warnings.get('summary', {}).get('by_severity', {}).get('critical', 0),
            'high_warning_count': warnings.get('summary', {}).get('by_severity', {}).get('high', 0),
            'dosage_instruction_count': dosage.get('count', 0),
            'has_pediatric_dosing': dosage.get('has_pediatric', False),
            'has_maximum_limit': dosage.get('has_maximum', False),
            'languages': [],
            'confidence_level': 0.0,
        }
        
        # Override counts if we have a perfect match
        if closest_match and closest_match.get('detailed_info'):
            info = closest_match['detailed_info']
            if info.get('warnings'):
                insights['warning_count'] = len(info['warnings'])
                insights['critical_warning_count'] = len([w for w in info['warnings'] if w['severity'] == 'critical'])
                insights['high_warning_count'] = len([w for w in info['warnings'] if w['severity'] == 'high'])
            
            if info.get('instructions'):
                insights['dosage_instruction_count'] = 1
                insights['has_maximum_limit'] = bool(info['instructions'].get('max_daily'))
            
            insights['confidence_level'] = closest_match.get('confidence', 0.9)
            return insights

        # Calculate overall confidence
        confidences = []
        for entity in entities.get('entities', []):
            confidences.append(entity.get('confidence', 0.7))
        
        if confidences:
            insights['confidence_level'] = sum(confidences) / len(confidences)
        
        return insights
    
    def _generate_safety_summary(
        self,
        warnings: Dict,
        llm_analysis: Optional[Dict],
        closest_match: Optional[Dict] = None
    ) -> str:
        """Generate human-readable safety summary."""
        # From closest match
        if closest_match and closest_match.get('detailed_info', {}).get('warnings'):
            critical = [w for w in closest_match['detailed_info']['warnings'] if w['severity'] == 'critical']
            high = [w for w in closest_match['detailed_info']['warnings'] if w['severity'] == 'high']
            
            parts = []
            if critical:
                parts.append(f"⚠️ CRITICAL: {critical[0]['text']}")
            if high:
                parts.append(f"Important: {high[0]['text']}")
            
            if parts:
                return ' '.join(parts)

        # Use LLM summary if available
        if llm_analysis and llm_analysis.get('safety_summary'):
            return llm_analysis['safety_summary']
        
        # Generate from warnings
        parts = []
        
        summary = warnings.get('summary', {})
        critical = summary.get('critical_warnings', [])
        high = summary.get('high_warnings', [])
        
        if critical:
            parts.append(f"⚠️ CRITICAL: {critical[0]['text']}")
        
        if high:
            parts.append(f"Important: {high[0]['text']}")
        
        if not parts:
            parts.append("Please read all packaging information carefully before use.")
        
        return ' '.join(parts)


def format_output(
    original_text: str,
    preprocessed: Dict,
    entities: Dict,
    sections: Dict,
    dosage: Dict,
    warnings: Dict,
    llm_analysis: Optional[Dict] = None,
    closest_match: Optional[Dict] = None
) -> Dict:
    """
    Convenience function to format all NLP output.
    
    Returns:
        Structured JSON-ready dictionary
    """
    formatter = OutputFormatter()
    return formatter.format(
        original_text,
        preprocessed,
        entities,
        sections,
        dosage,
        warnings,
        llm_analysis,
        closest_match
    )
