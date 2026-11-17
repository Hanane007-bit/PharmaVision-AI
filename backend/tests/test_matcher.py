import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from nlp.medical_matcher import get_closest_match

def test_match(text, expected):
    print(f"Testing text: '{text}'")
    match = get_closest_match(text)
    if match:
        print(f"✅ Match: {match['name']} (Confidence: {match['confidence']:.2f})")
        if expected in match['name']:
            print("✅ Correct Match!")
        else:
            print(f"❌ Incorrect Match (Expected {expected})")
    else:
        print("❌ No match found")
    print("-" * 30)

if __name__ == "__main__":
    # Test cases
    cases = [
        ("*Dolipraneï! | B PARACÉTA ES", "Doliprane"),
        ("Douiprane 500", "Doliprane"),
        ("Pnadol Extra", "Panadol"),
        ("Efferalgan 1000", "Efferalgan"),
        ("Random text", None)
    ]
    
    for text, expected in cases:
        test_match(text, expected if expected else "None")
