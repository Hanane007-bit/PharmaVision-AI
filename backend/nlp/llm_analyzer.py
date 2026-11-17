"""
LLM Analyzer for Semantic Understanding

Uses Groq API for:
- Entity relationship extraction
- Intent/purpose classification
- Safety-focused summarization
"""

import os
import json
from typing import Dict, List, Optional, Any


class LLMAnalyzer:
    """Analyzes medical text using Groq for semantic understanding."""
    
    # Prompt template for medical packaging analysis
    ANALYSIS_PROMPT = """You are a medical information assistant. Analyze the following extracted text from medication packaging and provide a structured, safe summary.

**EXTRACTED TEXT:**
{text}

**EXTRACTED ENTITIES:**
{entities}

**YOUR TASK:**
Analyze and structure the information as follows. Use ONLY information explicitly stated in the text.

Respond with a JSON object containing:

{{
    "product_summary": {{
        "name": "Product name if found",
        "category": "medication category (e.g., analgesic, antibiotic, NSAID)",
        "general_purpose": "Brief description of what it's used for based ONLY on text",
        "form": "tablet/syrup/cream/etc if mentioned",
        "active_ingredient": "Active ingredient if mentioned"
    }},
    "usage_instructions": {{
        "standard_dose": "Typical dosage from text",
        "frequency": "How often to take",
        "administration": "How to take (with food, water, etc)",
        "special_instructions": ["Any special instructions from text"]
    }},
    "safety_information": {{
        "warnings": ["List of all warnings from text"],
        "contraindications": ["List of who should not use"],
        "side_effects": ["List of mentioned side effects"],
        "max_dose": "Maximum dosage if mentioned"
    }},
    "storage": {{
        "conditions": "Storage conditions if mentioned",
        "expiry_info": "Expiry information if mentioned"
    }},
    "confidence": {{
        "overall": 0.0-1.0,
        "reasoning": "Brief explanation of confidence level"
    }},
    "safety_summary": "A 2-3 sentence plain-language summary emphasizing the most important safety information"
}}

**CRITICAL RULES:**
1. Use ONLY information explicitly stated in the text
2. Do NOT add medical advice or recommendations
3. Do NOT interpret symptoms or suggest diagnosis
4. If information is unclear, state "Not specified on packaging"
5. Use simple, 6th-grade reading level language
6. Emphasize safety warnings prominently
7. Respond with valid JSON only"""

    # Simple prompt for when no LLM is available
    FALLBACK_SUMMARY_TEMPLATE = """
Based on extracted information:

**Product:** {product_name}
**Active Ingredient:** {active_ingredient}  
**Strength:** {strength}
**Form:** {form}

**Usage:** {usage_summary}

**Important Warnings:**
{warnings}

**Storage:** {storage}

*This summary is auto-generated from extracted text. Always read the full packaging.*
"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Groq LLM analyzer.
        
        Args:
            api_key: Groq API key. If not provided, will try GROQ_API_KEY env var.
        """
        self.api_key = api_key or os.environ.get('GROQ_API_KEY')
        self.model = os.environ.get('GROQ_TEXT_MODEL', 'openai/gpt-oss-20b')
        self.client = None
        
        if self.api_key:
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url='https://api.groq.com/openai/v1',
                )
            except ImportError:
                pass
    
    def analyze(
        self,
        text: str,
        entities: Dict[str, Any],
        sections: Optional[List[Dict]] = None,
        dosage: Optional[Dict] = None,
        warnings: Optional[Dict] = None
    ) -> Dict:
        """
        Perform semantic analysis on medical text.
        
        Args:
            text: Original preprocessed text
            entities: Extracted entities from entity extractor
            sections: Classified sections (optional)
            dosage: Parsed dosage info (optional)
            warnings: Detected warnings (optional)
            
        Returns:
            Dictionary with analysis results
        """
        # If LLM available, use it for rich analysis
        if self.client:
            return self._llm_analyze(text, entities, sections, dosage, warnings)
        
        # Fallback to rule-based summary
        return self._fallback_analyze(text, entities, sections, dosage, warnings)
    
    def _llm_analyze(
        self,
        text: str,
        entities: Dict,
        sections: Optional[List[Dict]],
        dosage: Optional[Dict],
        warnings: Optional[Dict]
    ) -> Dict:
        """Use Groq for semantic analysis."""
        try:
            # Prepare entities summary for prompt
            entities_summary = self._format_entities_for_prompt(entities)
            
            # Create prompt
            prompt = self.ANALYSIS_PROMPT.format(
                text=text[:3000],  # Limit text length
                entities=entities_summary
            )
            
            completion = self.client.chat.completions.create(
                model=self.model,
                max_completion_tokens=1500,
                response_format={"type": "json_object"},
                messages=[{"role": "user", "content": prompt}],
            )
            
            # Parse response
            response_text = completion.choices[0].message.content or ''
            
            # Try to extract JSON from response
            try:
                # Find JSON in response
                json_match = response_text
                if "```json" in response_text:
                    json_match = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    json_match = response_text.split("```")[1].split("```")[0]
                
                analysis = json.loads(json_match)
                analysis['source'] = 'groq'
                analysis['model'] = self.model
                return analysis
            except json.JSONDecodeError:
                # Return raw text if JSON parsing fails
                return {
                    'raw_analysis': response_text,
                    'source': 'groq',
                    'model': self.model,
                    'parse_error': True
                }
                
        except Exception as e:
            # Fall back to rule-based if LLM fails
            result = self._fallback_analyze(text, entities, sections, dosage, warnings)
            result['llm_error'] = str(e)
            return result
    
    def _fallback_analyze(
        self,
        text: str,
        entities: Dict,
        sections: Optional[List[Dict]],
        dosage: Optional[Dict],
        warnings: Optional[Dict]
    ) -> Dict:
        """Rule-based analysis without LLM."""
        result = {
            'source': 'rule_based',
            'product_summary': {},
            'usage_instructions': {},
            'safety_information': {},
            'storage': {},
            'confidence': {
                'overall': 0.0,
                'reasoning': 'Generated using rule-based extraction'
            },
            'safety_summary': ''
        }
        
        # Extract product info from entities
        grouped = entities.get('grouped', {})
        
        # Product summary
        if 'drug_name' in grouped:
            result['product_summary']['name'] = grouped['drug_name'][0]['value']
        
        if 'active_ingredient' in grouped:
            result['product_summary']['active_ingredient'] = grouped['active_ingredient'][0]['value']
        
        if 'dosage_strength' in grouped:
            result['product_summary']['strength'] = grouped['dosage_strength'][0]['value']
        
        if 'form' in grouped:
            result['product_summary']['form'] = grouped['form'][0]['normalized']
        
        # Determine category based on active ingredient
        if result['product_summary'].get('active_ingredient'):
            ingredient = result['product_summary']['active_ingredient'].lower()
            if 'paracétamol' in ingredient or 'paracetamol' in ingredient:
                result['product_summary']['category'] = 'analgesic_antipyretic'
                result['product_summary']['general_purpose'] = 'Pain relief and fever reduction'
            elif 'ibuprofène' in ingredient or 'ibuprofen' in ingredient:
                result['product_summary']['category'] = 'nsaid'
                result['product_summary']['general_purpose'] = 'Anti-inflammatory, pain relief, fever reduction'
            elif 'amoxicilline' in ingredient or 'amoxicillin' in ingredient:
                result['product_summary']['category'] = 'antibiotic'
                result['product_summary']['general_purpose'] = 'Bacterial infection treatment'
        
        # Usage instructions from dosage
        if dosage and dosage.get('instructions'):
            inst = dosage['instructions'][0]
            result['usage_instructions']['standard_dose'] = inst.get('quantity')
            result['usage_instructions']['frequency'] = inst.get('frequency')
            if inst.get('max_daily'):
                result['safety_information']['max_dose'] = inst['max_daily']
        
        # Warnings
        if warnings and warnings.get('warnings'):
            result['safety_information']['warnings'] = [
                w['text'] for w in warnings['warnings']
                if w['severity'] in ['critical', 'high']
            ]
        
        # Extract contraindications
        if 'contraindication' in grouped:
            result['safety_information']['contraindications'] = [
                c['value'] for c in grouped['contraindication']
            ]
        
        # Calculate confidence
        filled_fields = 0
        total_fields = 8
        
        for section in result.values():
            if isinstance(section, dict):
                filled_fields += len([v for v in section.values() if v])
        
        result['confidence']['overall'] = min(0.85, filled_fields / total_fields)
        
        # Generate safety summary
        result['safety_summary'] = self._generate_safety_summary(result)
        
        return result
    
    def _format_entities_for_prompt(self, entities: Dict) -> str:
        """Format entities for LLM prompt."""
        lines = []
        
        grouped = entities.get('grouped', {})
        
        for entity_type, items in grouped.items():
            lines.append(f"\n{entity_type.upper()}:")
            for item in items[:5]:  # Limit items
                lines.append(f"  - {item['value']}")
        
        return '\n'.join(lines) if lines else 'No entities extracted'
    
    def _generate_safety_summary(self, analysis: Dict) -> str:
        """Generate a plain-language safety summary."""
        parts = []
        
        # Product name
        name = analysis['product_summary'].get('name', 'This medication')
        
        # Purpose
        purpose = analysis['product_summary'].get('general_purpose', '')
        if purpose:
            parts.append(f"{name} is used for {purpose.lower()}.")
        
        # Key warnings
        warnings = analysis['safety_information'].get('warnings', [])
        if warnings:
            parts.append(f"Important: {warnings[0]}")
        
        # Max dose
        max_dose = analysis['safety_information'].get('max_dose')
        if max_dose:
            parts.append(f"Do not exceed {max_dose} daily.")
        
        return ' '.join(parts) if parts else 'Please read all packaging information carefully.'
    
    def classify_purpose(self, entities: Dict) -> Dict:
        """Classify the medication purpose based on entities."""
        categories = {
            'pain_relief': ['douleur', 'pain', 'mal', 'ache', 'analgésique'],
            'fever_reduction': ['fièvre', 'fever', 'température', 'antipyrétique'],
            'anti_inflammatory': ['inflammation', 'anti-inflammatoire', 'nsaid'],
            'antibiotic': ['infection', 'antibiotique', 'antibiotic', 'bactérie'],
            'antihistamine': ['allergie', 'allergy', 'antihistaminique', 'histamine'],
            'antacid': ['brûlures', 'estomac', 'acidité', 'gastrique'],
            'cough_cold': ['toux', 'cough', 'rhume', 'cold', 'congestion'],
        }
        
        # Get text from entities
        text_parts = []
        for entity_list in entities.get('grouped', {}).values():
            for entity in entity_list:
                text_parts.append(entity.get('value', '').lower())
        
        full_text = ' '.join(text_parts)
        
        # Score each category
        scores = {}
        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in full_text)
            if score > 0:
                scores[category] = score
        
        if not scores:
            return {'category': 'unknown', 'confidence': 0.3}
        
        # Get best match
        best_category = max(scores, key=scores.get)
        confidence = min(0.9, 0.5 + scores[best_category] * 0.1)
        
        return {
            'category': best_category,
            'confidence': confidence,
            'all_matches': scores
        }


def analyze_with_llm(
    text: str,
    entities: Dict,
    sections: Optional[List[Dict]] = None,
    dosage: Optional[Dict] = None,
    warnings: Optional[Dict] = None,
    api_key: Optional[str] = None
) -> Dict:
    """
    Convenience function for LLM analysis.
    
    Returns:
        Dictionary with semantic analysis results
    """
    analyzer = LLMAnalyzer(api_key=api_key)
    return analyzer.analyze(text, entities, sections, dosage, warnings)
