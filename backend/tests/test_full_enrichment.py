import sys
import os
import json

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from nlp.medical_matcher import get_closest_match
from nlp.output_formatter import format_output

def test_enrichment(text):
    print(f"Testing text: '{text}'")
    
    # 1. Get Match
    match = get_closest_match(text)
    if not match:
        print("❌ No match found")
        return

    print(f"✅ Match Found: {match['name']}")
    
    # 2. Format Output (Simulate empty NLP results, relying on match)
    result = format_output(
        original_text=text,
        preprocessed={'cleaned': text},
        entities={},
        sections={},
        dosage={},
        warnings={},
        closest_match=match
    )
    
    # 3. Verify Fields
    print("\n--- Enriched Output ---")
    
    # Product
    prod = result['product']
    print(f"💊 Product: {prod['name']} ({prod['strength']} {prod['form']})")
    
    # Instructions
    inst = result['instructions']
    print(f"📋 Dosage: {inst['dosage']} | Freq: {inst['frequency']} | Max: {inst['max_daily']}")
    
    # Warnings
    warns = result['warnings']
    print(f"⚠️ Warnings: {len(warns)} detected")
    for w in warns:
        print(f"  - [{w['severity'].upper()}] {w['text']}")
        
    # Storage
    store = result['storage']
    print(f"🏠 Storage: {store['conditions']}")
    
    # Insights
    insights = result['nlp_insights']
    print(f"📊 Confidence: {insights['confidence_level']*100:.0f}%")

if __name__ == "__main__":
    test_enrichment("*Dolipraneï! | B PARACÉTA ES")
