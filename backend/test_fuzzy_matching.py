#!/usr/bin/env python3
"""
Test fuzzy matching for medical names.

Tests that variations like "EFFERALGANMEE" and "ÆDolipranet" are correctly matched.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from nlp.medical_matcher import MedicalMatcher

def test_fuzzy_matching():
    """Test fuzzy matching with various typos and variations."""
    matcher = MedicalMatcher()
    
    test_cases = [
        ("EFFERALGANMEE", "Efferalgan 1000mg"),
        ("ÆDolipranet", "Doliprane"),
        ("doliprane1000", "Doliprane 1000mg Comprimés"),
        ("paracetamol500", "Doliprane 500mg Comprimés"),
        ("PANADOL EXTRA", "Panadol Extra"),
        ("efferalgan 1000", "Efferalgan 1000mg"),
        ("doliprane500mg", "Doliprane 500mg Comprimés"),
        ("DOLIPRANE 1000", "Doliprane 1000mg Comprimés"),
    ]
    
    print("=" * 60)
    print("Testing Fuzzy Medical Name Matching")
    print("=" * 60)
    
    for input_text, expected_med in test_cases:
        result = matcher.find_closest_match(input_text)
        
        if result:
            matched_name = result.get('name', 'Unknown')
            confidence = result.get('confidence', 0)
            print(f"\n✅ Input: '{input_text}'")
            print(f"   Matched: {matched_name}")
            print(f"   Confidence: {confidence:.2%}")
            print(f"   Expected: {expected_med}")
            
            # Check if it's a reasonable match
            if expected_med.lower() in matched_name.lower() or matched_name.lower() in expected_med.lower():
                print(f"   ✓ Match is correct!")
            else:
                print(f"   ⚠ Match might be incorrect")
        else:
            print(f"\n❌ Input: '{input_text}'")
            print(f"   No match found")
            print(f"   Expected: {expected_med}")
    
    print("\n" + "=" * 60)
    print("Testing specific examples from user:")
    print("=" * 60)
    
    # Test the specific examples
    specific_tests = [
        "EFFERALGANMEE",
        "ÆDolipranet",
        "doliprane",
        "efferalgan",
    ]
    
    for test_text in specific_tests:
        result = matcher.find_closest_match(test_text)
        if result:
            print(f"\n'{test_text}' → {result['name']} (confidence: {result['confidence']:.2%})")
        else:
            print(f"\n'{test_text}' → No match found")

if __name__ == "__main__":
    test_fuzzy_matching()


