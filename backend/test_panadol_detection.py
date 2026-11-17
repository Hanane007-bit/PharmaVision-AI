#!/usr/bin/env python3
"""
Test Panadol detection with problematic text.

Tests the specific case: "} Panadol: on >"
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from nlp.medical_matcher import MedicalMatcher

def test_panadol_detection():
    """Test Panadol detection with the problematic text."""
    matcher = MedicalMatcher()
    
    test_text = "} Panadol: on >\n\nÉtErEe Poracétanol\"\n\nM | ASE L"
    
    print("=" * 60)
    print("Testing Panadol Detection")
    print("=" * 60)
    print(f"\nInput text:\n{repr(test_text)}")
    print(f"\nFormatted:\n{test_text}")
    
    result = matcher.find_closest_match(test_text)
    
    if result:
        print(f"\n✅ SUCCESS - Panadol detected!")
        print(f"   Matched: {result.get('name', 'Unknown')}")
        print(f"   Confidence: {result.get('confidence', 0):.2%}")
        print(f"   Category: {result.get('category', 'Unknown')}")
    else:
        print(f"\n❌ FAILED - Panadol NOT detected")
        print("\nDebugging info:")
        print(f"   Text lower: {test_text.lower()}")
        print(f"   'panadol' in text.lower(): {'panadol' in test_text.lower()}")
        
        # Check normalization
        normalized = matcher._normalize_text(test_text)
        print(f"   Normalized text: {normalized}")
        print(f"   'panadol' in normalized: {'panadol' in normalized}")
        
        # Check fuzzy score
        brand_score = matcher._fuzzy_score('panadol', test_text)
        print(f"   Fuzzy score for 'panadol': {brand_score:.2%}")
    
    # Test other variations
    print("\n" + "=" * 60)
    print("Testing other variations:")
    print("=" * 60)
    
    variations = [
        "Panadol:",
        "} Panadol:",
        "Panadol: on",
        "Panadol Extra",
        "PANADOL",
        "panadol",
    ]
    
    for variant in variations:
        result = matcher.find_closest_match(variant)
        status = "✅" if result else "❌"
        match_name = result.get('name', 'None') if result else 'None'
        print(f"{status} '{variant}' → {match_name}")

if __name__ == "__main__":
    test_panadol_detection()


