"""
Text Preprocessing Module for Medical Packaging Text

Handles:
- Text cleaning and normalization
- OCR error correction
- Multi-language text handling (French/Arabic)
- Medical abbreviation expansion
"""

import re
from typing import Dict, List, Tuple


class TextPreprocessor:
    """Preprocesses raw OCR text from medical packaging."""
    
    # Common OCR errors mapping
    OCR_CORRECTIONS: Dict[str, str] = {
        '0': 'O',  # Zero often confused with O in words
        '1': 'l',  # One often confused with lowercase L
        '|': 'l',  # Pipe often confused with L
        '5': 'S',  # 5 often confused with S
        '8': 'B',  # 8 often confused with B
        '@': 'a',  # @ often confused with a
    }
    
    # Context-aware OCR fixes (only in word context)
    OCR_WORD_FIXES: Dict[str, str] = {
        'comprirne': 'comprimé',
        'comprime': 'comprimé',
        'cornprimé': 'comprimé',
        'paracetamol': 'paracétamol',
        'paracetarnol': 'paracétamol',
        'posolog1e': 'posologie',
        'posolog|e': 'posologie',
        'rnilligrammes': 'milligrammes',
        'rnilligrams': 'milligrammes',
        'rng': 'mg',
    }
    
    # Medical abbreviations expansion
    ABBREVIATIONS: Dict[str, str] = {
        'cp.': 'comprimé',
        'cp': 'comprimé',
        'cpr': 'comprimé',
        'gél.': 'gélule',
        'gél': 'gélule',
        'sol.': 'solution',
        'sol': 'solution',
        'inj.': 'injectable',
        'amp.': 'ampoule',
        'supp.': 'suppositoire',
        'pom.': 'pommade',
        'sir.': 'sirop',
        'mg': 'milligrammes',
        'g': 'grammes',
        'ml': 'millilitres',
        'mcg': 'microgrammes',
        'µg': 'microgrammes',
        'j': 'jour',
        'j.': 'jour',
        'h': 'heures',
        'h.': 'heures',
        'min': 'minutes',
        'min.': 'minutes',
        'sem': 'semaines',
        'sem.': 'semaines',
        'qt': 'quantité',
        'qsp': 'quantité suffisante pour',
        'excip.': 'excipient',
    }
    
    # Noise characters to remove
    NOISE_PATTERN = re.compile(r'[^\w\s\-\.\,\:\;\!\?\(\)\[\]\/\%\°\'\"\àâäéèêëïîôùûüçœæ\u0600-\u06FF]+')
    
    # Multiple spaces/newlines pattern
    WHITESPACE_PATTERN = re.compile(r'\s+')
    
    def __init__(self):
        """Initialize the preprocessor."""
        pass
    
    def clean_text(self, text: str) -> str:
        """
        Main cleaning pipeline for raw OCR text.
        
        Args:
            text: Raw OCR text from medical packaging
            
        Returns:
            Cleaned and normalized text
        """
        if not text:
            return ""
        
        # Step 1: Basic normalization
        text = self._normalize_unicode(text)
        
        # Step 2: Fix common OCR errors
        text = self._fix_ocr_errors(text)
        
        # Step 3: Remove noise characters
        text = self._remove_noise(text)
        
        # Step 4: Normalize whitespace
        text = self._normalize_whitespace(text)
        
        # Step 5: Fix case inconsistencies for known terms
        text = self._normalize_medical_terms(text)
        
        return text.strip()
    
    def _normalize_unicode(self, text: str) -> str:
        """Normalize Unicode characters."""
        import unicodedata
        # Normalize to NFC form (composed characters)
        text = unicodedata.normalize('NFC', text)
        return text
    
    def _fix_ocr_errors(self, text: str) -> str:
        """Fix common OCR errors based on context."""
        # Fix word-level errors first
        text_lower = text.lower()
        for wrong, correct in self.OCR_WORD_FIXES.items():
            pattern = re.compile(re.escape(wrong), re.IGNORECASE)
            text = pattern.sub(correct, text)
        
        return text
    
    def _remove_noise(self, text: str) -> str:
        """Remove noise characters while preserving Arabic text."""
        # Remove obvious noise but keep Arabic characters
        text = self.NOISE_PATTERN.sub(' ', text)
        return text
    
    def _normalize_whitespace(self, text: str) -> str:
        """Normalize multiple spaces and newlines."""
        # Replace multiple whitespace with single space
        text = self.WHITESPACE_PATTERN.sub(' ', text)
        # But preserve paragraph breaks (double newline)
        text = re.sub(r'(\n\s*){3,}', '\n\n', text)
        return text
    
    def _normalize_medical_terms(self, text: str) -> str:
        """Normalize casing of known medical terms."""
        # List of terms that should be lowercased
        terms_to_lower = [
            'Paracétamol', 'Ibuprofène', 'Aspirine', 'Amoxicilline',
            'Comprimé', 'Gélule', 'Sirop', 'Solution',
        ]
        
        for term in terms_to_lower:
            # Case-insensitive replacement, preserve first occurrence case
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            text = pattern.sub(term.lower(), text)
        
        return text
    
    def expand_abbreviations(self, text: str, keep_original: bool = False) -> str:
        """
        Expand medical abbreviations.
        
        Args:
            text: Input text with abbreviations
            keep_original: If True, keeps "cp. (comprimé)" format
            
        Returns:
            Text with expanded abbreviations
        """
        for abbrev, full in self.ABBREVIATIONS.items():
            # Match abbreviation with word boundaries
            pattern = re.compile(r'\b' + re.escape(abbrev) + r'\b', re.IGNORECASE)
            if keep_original:
                replacement = f"{abbrev} ({full})"
            else:
                replacement = full
            text = pattern.sub(replacement, text)
        
        return text
    
    def detect_language_sections(self, text: str) -> List[Tuple[str, str]]:
        """
        Detect language for different sections of text.
        
        Returns:
            List of (text_section, language_code) tuples
        """
        try:
            from langdetect import detect
        except ImportError:
            # If langdetect not available, assume French
            return [(text, 'fr')]
        
        sections = []
        
        # Split by double newlines or clear section breaks
        raw_sections = re.split(r'\n\s*\n', text)
        
        for section in raw_sections:
            section = section.strip()
            if not section:
                continue
            
            try:
                # Detect language of this section
                lang = detect(section)
                sections.append((section, lang))
            except:
                # Default to French if detection fails
                sections.append((section, 'fr'))
        
        return sections if sections else [(text, 'fr')]
    
    def remove_duplicates(self, text: str) -> str:
        """Remove duplicate lines while preserving order."""
        lines = text.split('\n')
        seen = set()
        unique_lines = []
        
        for line in lines:
            normalized = line.strip().lower()
            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_lines.append(line)
        
        return '\n'.join(unique_lines)
    
    def normalize_dosage_format(self, text: str) -> str:
        """Normalize dosage format for consistency."""
        # Normalize "500 mg" vs "500mg"
        text = re.sub(r'(\d+)\s*(mg|g|ml|mcg|µg)', r'\1 \2', text, flags=re.IGNORECASE)
        
        # Normalize fraction formats
        text = re.sub(r'1/2', '½', text)
        text = re.sub(r'1/4', '¼', text)
        text = re.sub(r'3/4', '¾', text)
        
        return text
    
    def extract_numbers(self, text: str) -> List[Dict]:
        """Extract numbers with their context (dosage, age, etc.)."""
        numbers = []
        
        # Pattern for dosage numbers
        dosage_pattern = re.compile(r'(\d+(?:[.,]\d+)?)\s*(mg|g|ml|mcg|µg|grammes?|milligrammes?|millilitres?)', re.IGNORECASE)
        for match in dosage_pattern.finditer(text):
            numbers.append({
                'value': float(match.group(1).replace(',', '.')),
                'unit': match.group(2).lower(),
                'type': 'dosage',
                'position': match.start()
            })
        
        # Pattern for age
        age_pattern = re.compile(r'(\d+)\s*(ans?|years?|mois|months?)', re.IGNORECASE)
        for match in age_pattern.finditer(text):
            numbers.append({
                'value': int(match.group(1)),
                'unit': match.group(2).lower(),
                'type': 'age',
                'position': match.start()
            })
        
        # Pattern for frequency
        freq_pattern = re.compile(r'(\d+)\s*(fois|times?|x)\s*(par|per)?\s*(jour|day|heure|hour|semaine|week)?', re.IGNORECASE)
        for match in freq_pattern.finditer(text):
            numbers.append({
                'value': int(match.group(1)),
                'unit': match.group(4) if match.group(4) else 'day',
                'type': 'frequency',
                'position': match.start()
            })
        
        return numbers


def preprocess_text(text: str) -> Dict:
    """
    Convenience function to preprocess text with full pipeline.
    
    Returns:
        Dictionary with cleaned text and metadata
    """
    preprocessor = TextPreprocessor()
    
    cleaned = preprocessor.clean_text(text)
    cleaned = preprocessor.normalize_dosage_format(cleaned)
    cleaned = preprocessor.remove_duplicates(cleaned)
    
    language_sections = preprocessor.detect_language_sections(cleaned)
    numbers = preprocessor.extract_numbers(cleaned)
    
    return {
        'original': text,
        'cleaned': cleaned,
        'language_sections': language_sections,
        'numbers': numbers,
        'char_count_original': len(text),
        'char_count_cleaned': len(cleaned),
    }
