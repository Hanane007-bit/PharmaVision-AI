import os
import sys
import base64
import json
import urllib.request
import asyncio
import argparse

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Mock FastAPI app context if needed, or just import functions directly
from nlp.vision_analyzer import analyze_medical_image
from nlp.ocr_processor import process_image_base64
# We can't easily import analyze_text because it depends on FastAPI app state usually, 
# but let's try to import the logic components directly if possible, or mock the API call.

# Actually, let's just test the logic components directly.

def download_image(url):
    print(f"Downloading {url}...")
    req = urllib.request.Request(
        url, 
        data=None, 
        headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'
        }
    )
    with urllib.request.urlopen(req) as response:
        return base64.b64encode(response.read()).decode('utf-8')

def test_vision_mode(name, base64_image):
    print(f"\n--- Testing VISION Mode (Gemini) for {name} ---")
    try:
        result = analyze_medical_image(base64_image)
        if not result.get('success'):
            print(f"❌ Vision Failed: {result.get('error')}")
            return
        
        print("✅ Vision Success")
        print(f"Product: {result.get('product', {}).get('name')}")
        print(f"Closest Match: {result.get('closest_medical_match', {}).get('name')}")
        
    except Exception as e:
        print(f"❌ Vision Error: {e}")

def test_ocr_mode(name, base64_image):
    print(f"\n--- Testing OCR Mode (Tesseract) for {name} ---")
    try:
        # 1. Test OCR Extraction
        print("Calling process_image_base64...")
        ocr_result = process_image_base64(base64_image)
        print("process_image_base64 returned")
        
        if not ocr_result['success']:
            print(f"❌ OCR Failed: {ocr_result.get('error')}")
            return
            
        text = ocr_result['text']
        print(f"✅ OCR Extracted {len(text)} chars")
        print(f"Sample: {text[:100]}...")
        
        # 2. Test Fuzzy Matching
        from nlp.medical_matcher import get_closest_match
        match = get_closest_match(text)
        if match:
            print(f"✅ Fuzzy Match Found: {match['name']} ({match['confidence']*100:.0f}%)")
        else:
            print("⚠️ No fuzzy match found")

        # 3. Test NLP Analysis (Simulated)
        print("Checking for key terms in OCR text:")
        terms = ['Doliprane', 'Panadol', 'mg', 'comprimés', 'tablets', 'paracétamol', 'paracetamol']
        found = [t for t in terms if t.lower() in text.lower()]
        print(f"Found terms: {found}")
        
        if len(found) > 0:
            print("✅ OCR captured relevant medical text")
        else:
            print("⚠️ OCR might have missed key medical info")
            
    except Exception as e:
        print(f"❌ OCR Error: {e}")

if __name__ == "__main__":
    images = [
        ("Doliprane", "https://upload.wikimedia.org/wikipedia/commons/1/13/Doliprane.jpg"),
        ("Panadol", "https://upload.wikimedia.org/wikipedia/commons/0/07/Panadol_500_mg.jpg")
    ]
    
    for name, url in images:
        try:
            img_data = download_image(url)
            # test_vision_mode(name, img_data) # Skip vision for now
            test_ocr_mode(name, img_data)
        except Exception as e:
            print(f"Failed to download/process {name}: {e}")
