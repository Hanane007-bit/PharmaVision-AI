#!/usr/bin/env python3
"""
Test that Efferalgan recognition returns all information.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from nlp.medical_matcher import MedicalMatcher

def test_efferalgan_info():
    """Test that Efferalgan returns all information."""
    matcher = MedicalMatcher()
    
    test_cases = [
        "EFFERALGAN",
        "efferalgan",
        "EFFERALGANMEE",
        "Efferalgan 1000mg",
        "efferalgan comprimés effervescents"
    ]
    
    print("=" * 60)
    print("Testing Efferalgan Information Retrieval")
    print("=" * 60)
    
    for test_text in test_cases:
        print(f"\n📝 Testing: '{test_text}'")
        print("-" * 60)
        
        result = matcher.find_closest_match(test_text)
        
        if result:
            print("✅ Match found!")
            print(f"   Name: {result.get('name')}")
            print(f"   Brand: {result.get('brand')}")
            print(f"   Active Ingredient: {result.get('active_ingredient')}")
            print(f"   Dosage: {result.get('dosage')}")
            print(f"   Form: {result.get('form')}")
            print(f"   Category: {result.get('category')}")
            print(f"   Description: {result.get('description')}")
            print(f"   Keywords: {result.get('keywords', [])}")
            print(f"   Confidence: {result.get('confidence', 0):.2%}")
            
            if result.get('detailed_info'):
                print(f"   ✅ Detailed info available")
            else:
                print(f"   ⚠️  No detailed_info (may not be in medications.json)")
            
            # Verify all expected fields are present
            required_fields = ['name', 'brand', 'active_ingredient', 'dosage', 'form', 'category', 'description']
            missing_fields = [field for field in required_fields if not result.get(field)]
            
            if missing_fields:
                print(f"   ⚠️  Missing fields: {missing_fields}")
            else:
                print(f"   ✅ All required fields present")
        else:
            print("❌ No match found")
    
    print("\n" + "=" * 60)
    print("Test completed!")

if __name__ == "__main__":
    test_efferalgan_info()


