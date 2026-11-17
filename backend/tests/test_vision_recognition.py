import os
import sys
import base64
import json
import urllib.request

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from nlp.vision_analyzer import analyze_medical_image

def test_image(name, url):
    print(f"\n{'='*50}")
    print(f"Testing {name}...")
    print(f"URL: {url}")
    
    try:
        # Download image with User-Agent to avoid 403
        req = urllib.request.Request(
            url, 
            data=None, 
            headers={
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'
            }
        )
        with urllib.request.urlopen(req) as response:
            image_data = response.read()
            
        # Convert to base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Analyze
        print("Analyzing with Vision API...")
        result = analyze_medical_image(base64_image)
        
        # Print results
        print("\n--- RESULT ---")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        # Verification checks
        print("\n--- VERIFICATION ---")
        
        if not result.get('success'):
            print("❌ Analysis failed")
            return
            
        if not result.get('is_medical_package'):
            print("⚠️ Not detected as medical package")
        else:
            print("✅ Detected as medical package")
            
        product = result.get('product', {})
        match = result.get('closest_medical_match', {})
        
        print(f"Product Name: {product.get('name')} {'✅' if product.get('name') else '❌'}")
        print(f"Dosage: {product.get('dosage')} {'✅' if product.get('dosage') else '❌'}")
        print(f"Closest Match: {match.get('name')} {'✅' if match.get('name') else '❌'}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    # Test images
    images = [
        ("Doliprane", "https://upload.wikimedia.org/wikipedia/commons/1/13/Doliprane.jpg"),
        ("Panadol", "https://upload.wikimedia.org/wikipedia/commons/0/07/Panadol_500_mg.jpg")
    ]
    
    for name, url in images:
        test_image(name, url)
