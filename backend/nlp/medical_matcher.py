import json
import os
import re
from typing import Dict, List, Optional
from difflib import SequenceMatcher

class MedicalMatcher:
    """Matches raw text to known medical products using fuzzy logic."""
    
    def __init__(self, data_path: str = None):
        if data_path is None:
            data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'medications.json')
        
        self.medications = []
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                self.medications = json.load(f)
        except Exception as e:
            print(f"Error loading medications: {e}")
    
    def find_closest_match(self, text: str) -> Optional[Dict]:
        """
        Find the closest medical product match for the given text.
        
        Args:
            text: Raw OCR text
            
        Returns:
            Dictionary with matched product info or None
        """
        if not text or not self.medications:
            return None
            
        # Normalize text - first clean up common OCR artifacts
        # Replace newlines and multiple spaces with single space
        text_cleaned = ' '.join(text.split())
        text_lower = text_cleaned.lower()
        text_normalized = self._normalize_text(text_cleaned)
        
        best_match = None
        highest_score = 0.0
        
        for med in self.medications:
            score = 0.0
            
            # 1. Check for brand name match (weighted heavily)
            brand = med['brand'].lower()
            brand_normalized = self._normalize_text(brand)
            
            # Check multiple ways: exact match, normalized match, and fuzzy match
            # Also check as standalone word (with word boundaries) - but be lenient with special chars
            import re
            
            # First, simple substring check (handles "Panadol:" case)
            if brand in text_lower:
                score += 0.6
            # Then check normalized
            elif brand_normalized in text_normalized:
                score += 0.6
            # Then check with word boundaries (more strict)
            else:
                brand_pattern = re.compile(r'\b' + re.escape(brand) + r'\b', re.IGNORECASE)
                if brand_pattern.search(text):
                    score += 0.6
                else:
                    # Fuzzy match brand
                    brand_score = self._fuzzy_score(brand, text)
                    if brand_score > 0.75:  # Lowered threshold from 0.8 to 0.75
                        score += 0.5
                    elif brand_score > 0.6:  # Even more lenient for partial matches
                        score += 0.3
            
            # 2. Check for keywords (with fuzzy matching)
            keywords_matched = 0
            for keyword in med.get('keywords', []):
                keyword_lower = keyword.lower()
                keyword_normalized = self._normalize_text(keyword_lower)
                
                # Check in both original and normalized text
                if keyword_lower in text_lower or keyword_normalized in text_normalized:
                    keywords_matched += 1
                else:
                    # Try fuzzy match for keywords
                    keyword_score = self._fuzzy_score(keyword_lower, text)
                    if keyword_score > 0.75:  # 75% similarity threshold for keywords
                        keywords_matched += 0.7  # Partial match
                    elif keyword_score > 0.6:  # More lenient threshold
                        keywords_matched += 0.5  # Partial match
            
            # Add keyword score (up to 0.4)
            if med.get('keywords'):
                score += min(0.4, (keywords_matched / len(med['keywords'])) * 0.5)
            
            # 3. Check for dosage specifically
            if med.get('dosage'):
                dosage_val = med['dosage'].lower().replace(' ', '')
                text_no_spaces = text.replace(' ', '')
                
                # Check if dosage string is in text
                if dosage_val in text_no_spaces:
                    score += 0.2
                else:
                    # Extract numeric value from dosage (e.g., "1000 mg" -> 1000)
                    import re
                    dosage_num_match = re.search(r'(\d+)', dosage_val)
                    if dosage_num_match:
                        dosage_num = dosage_num_match.group(1)
                        # Check if the number appears in text (e.g., "500" or "1000")
                        if dosage_num in text or dosage_num in text_no_spaces:
                            score += 0.15  # Slightly lower score for number-only match
            
            if score > highest_score:
                highest_score = score
                best_match = med
        
        # Threshold for accepting a match
        if highest_score >= 0.4:
            # Return all available information about the medication
            result = {
                "name": best_match['name'],
                "brand": best_match.get('brand', ''),
                "active_ingredient": best_match.get('active_ingredient', ''),
                "dosage": best_match.get('dosage', ''),
                "form": best_match.get('form', ''),
                "category": best_match['category'],
                "description": best_match['description'],
                "keywords": best_match.get('keywords', []),
                "confidence": min(1.0, highest_score)
            }
            # Include detailed_info if available
            if 'detailed_info' in best_match:
                result['detailed_info'] = best_match['detailed_info']
            return result
            
        return None

    def _normalize_text(self, text: str) -> str:
        """Normalize text by removing accents, special characters, and converting to lowercase."""
        import unicodedata
        # Normalize unicode (decompose accented characters)
        text = unicodedata.normalize('NFD', text.lower())
        # Remove diacritics (accents)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        # Remove non-alphanumeric characters (keep only letters and numbers)
        text = ''.join(c for c in text if c.isalnum() or c.isspace())
        return text
    
    def _fuzzy_score(self, pattern: str, text: str) -> float:
        """Calculate fuzzy match score of pattern in text with improved normalization."""
        # Normalize both pattern and text
        pattern_norm = self._normalize_text(pattern)
        text_norm = self._normalize_text(text)
        
        m = len(pattern_norm)
        n = len(text_norm)
        if m == 0 or n == 0:
            return 0.0
        
        # Safety check: if pattern is too long, limit computation
        if m > 100 or n > 1000:
            # For very long texts, just check if pattern is a substring
            if pattern_norm in text_norm:
                return 1.0
            return 0.0
            
        best_ratio = 0.0
        
        # Check if pattern is contained in text (after normalization)
        if pattern_norm in text_norm:
            return 1.0
        
        # Check if text contains most of pattern (for typos like "EFFERALGANMEE" -> "efferalgan")
        if len(pattern_norm) >= 5:  # Only for longer words
            # Check if text contains first 70% of pattern
            prefix_len = max(3, int(len(pattern_norm) * 0.7))
            if pattern_norm[:prefix_len] in text_norm:
                return 0.85
        
        # Check individual words in text (limit to prevent excessive computation)
        words = text_norm.split()
        words_to_check = words[:100]  # Limit to first 100 words
        
        for word in words_to_check:
            if len(word) < 3:  # Skip very short words
                continue
            
            # Skip if word is too different in length
            if abs(len(word) - len(pattern_norm)) > 20:
                continue
                
            # Use SequenceMatcher for fuzzy matching
            ratio = SequenceMatcher(None, pattern_norm, word).ratio()
            
            # Also check substring matches (for cases like "dolipranet" containing "doliprane")
            if pattern_norm in word or word in pattern_norm:
                ratio = max(ratio, 0.8)
            
            if ratio > best_ratio:
                best_ratio = ratio
        
        # Also check if pattern is a substring of any word (handles typos at the end)
        # Limit this check too
        for word in words_to_check[:50]:  # Only check first 50 words
            if len(word) >= len(pattern_norm) * 0.7:
                # Check if word starts with most of pattern
                if word.startswith(pattern_norm[:max(3, len(pattern_norm) - 2)]):
                    best_ratio = max(best_ratio, 0.75)
        
        return best_ratio

# Singleton instance
_matcher = None

def get_closest_match(text: str) -> Optional[Dict]:
    """Convenience function to get closest match."""
    global _matcher
    if _matcher is None:
        _matcher = MedicalMatcher()
    return _matcher.find_closest_match(text)
