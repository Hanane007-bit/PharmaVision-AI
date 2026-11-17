#!/usr/bin/env python3
"""
Test that all medications (Doliprane, Panadol, Efferalgan) return complete information.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from nlp.medical_matcher import MedicalMatcher

def test_medication_info(medication_name, test_variations):
    """Test that a medication returns all information for various input variations."""
    matcher = MedicalMatcher()
    
    print(f"\n{'='*60}")
    print(f"Testing {medication_name} Information Retrieval")
    print(f"{'='*60}")
    
    all_passed = True
    
    for test_text in test_variations:
        print(f"\n📝 Testing: '{test_text}'")
        print("-" * 60)
        
        result = matcher.find_closest_match(test_text)
        
        if result:
            # Check if it's the right medication
            name = result.get('name', '').lower()
            brand = result.get('brand', '').lower()
            expected_brand = medication_name.lower()
            
            if expected_brand not in name and expected_brand not in brand:
                print(f"❌ Wrong medication matched!")
                print(f"   Expected: {medication_name}")
                print(f"   Got: {result.get('name')}")
                all_passed = False
                continue
            
            print("✅ Correct medication matched!")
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
                detailed = result['detailed_info']
                if 'instructions' in detailed:
                    print(f"      - Instructions: {len(detailed.get('instructions', {}))} fields")
                if 'warnings' in detailed:
                    print(f"      - Warnings: {len(detailed.get('warnings', []))} items")
                if 'storage' in detailed:
                    print(f"      - Storage info: Available")
            else:
                print(f"   ⚠️  No detailed_info (may not be in medications.json)")
            
            # Verify all expected fields are present
            required_fields = ['name', 'brand', 'active_ingredient', 'dosage', 'form', 'category', 'description']
            missing_fields = [field for field in required_fields if not result.get(field)]
            
            if missing_fields:
                print(f"   ⚠️  Missing fields: {missing_fields}")
                all_passed = False
            else:
                print(f"   ✅ All required fields present")
        else:
            print("❌ No match found")
            all_passed = False
    
    return all_passed

def main():
    """Test all medications."""
    print("=" * 60)
    print("COMPREHENSIVE MEDICATION INFORMATION TEST")
    print("=" * 60)
    
    # Test Doliprane variations
    doliprane_tests = [
        "DOLIPRANE",
        "doliprane",
        "dolipran",  # Without 'e'
        "DOLIPRAN",
        "Doliprane 1000mg",
        "doliprane 500mg",
        "DOLIPRANE COMPRIMES"
    ]
    
    doliprane_passed = test_medication_info("Doliprane", doliprane_tests)
    
    # Test Panadol variations
    panadol_tests = [
        "PANADOL",
        "panadol",
        "Panadol Extra",
        "PANADOL EXTRA",
        "panadol 500"
    ]
    
    panadol_passed = test_medication_info("Panadol", panadol_tests)
    
    # Test Efferalgan variations
    efferalgan_tests = [
        "EFFERALGAN",
        "efferalgan",
        "EFFERALGANMEE",
        "Efferalgan 1000mg",
        "efferalgan comprimés"
    ]
    
    efferalgan_passed = test_medication_info("Efferalgan", efferalgan_tests)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Doliprane: {'✅ PASSED' if doliprane_passed else '❌ FAILED'}")
    print(f"Panadol:   {'✅ PASSED' if panadol_passed else '❌ FAILED'}")
    print(f"Efferalgan: {'✅ PASSED' if efferalgan_passed else '❌ FAILED'}")
    
    if doliprane_passed and panadol_passed and efferalgan_passed:
        print("\n🎉 All tests passed! All medications return complete information.")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
    
    return 0 if (doliprane_passed and panadol_passed and efferalgan_passed) else 1

if __name__ == "__main__":
    exit(main())


