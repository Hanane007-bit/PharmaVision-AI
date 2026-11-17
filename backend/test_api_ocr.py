#!/usr/bin/env python3
"""
Test script for OCR and Recognize API endpoints.

Tests the OCR.space API integration with a sample image.
"""

import sys
import base64
import json
from pathlib import Path
import requests

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

def encode_image_to_base64(image_path: Path) -> str:
    """Encode image file to base64 string."""
    with open(image_path, 'rb') as image_file:
        image_bytes = image_file.read()
        base64_encoded = base64.b64encode(image_bytes).decode('utf-8')
        return f"data:image/jpeg;base64,{base64_encoded}"

def test_ocr_endpoint(base_url: str, base64_image: str):
    """Test the /ocr endpoint."""
    print("\n" + "=" * 60)
    print("Testing /ocr endpoint")
    print("=" * 60)
    
    url = f"{base_url}/ocr"
    payload = {
        "image": base64_image,
        "use_llm": False  # Disable LLM to avoid API costs
    }
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ OCR Success!")
            print(f"\n📝 Extracted Text ({len(data.get('ocr_result', {}).get('text', ''))} chars):")
            print("-" * 60)
            ocr_text = data.get('ocr_result', {}).get('text', '')
            if ocr_text:
                # Print first 500 chars
                print(ocr_text[:500] + ("..." if len(ocr_text) > 500 else ""))
            print("-" * 60)
            
            if 'analysis' in data and data['analysis']:
                print("\n🔍 NLP Analysis Results:")
                analysis = data['analysis']
                if 'product' in analysis:
                    product = analysis['product']
                    print(f"   Product Name: {product.get('name', 'N/A')}")
                    print(f"   Dosage: {product.get('dosage', 'N/A')}")
                    print(f"   Form: {product.get('form', 'N/A')}")
                
                if 'closest_medical_match' in analysis:
                    match = analysis['closest_medical_match']
                    if match:
                        print(f"\n   🎯 Closest Match: {match.get('name', 'N/A')}")
                        print(f"   Category: {match.get('category', 'N/A')}")
            
            return data
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        return None

def test_recognize_endpoint(base_url: str, base64_image: str):
    """Test the /recognize endpoint."""
    print("\n" + "=" * 60)
    print("Testing /recognize endpoint")
    print("=" * 60)
    
    url = f"{base_url}/recognize"
    payload = {
        "image": base64_image
    }
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Recognition Success!")
            print(f"Source: {data.get('source', 'unknown')}")
            
            if data.get('fallback_reason'):
                print(f"⚠️  Fallback Reason: {data.get('fallback_reason')}")
            
            if 'product' in data:
                product = data['product']
                print(f"\n📦 Product Information:")
                print(f"   Name: {product.get('name', 'N/A')}")
                print(f"   Dosage: {product.get('dosage', 'N/A')}")
                print(f"   Form: {product.get('form', 'N/A')}")
                print(f"   Active Ingredient: {product.get('active_ingredient', 'N/A')}")
            
            if 'closest_medical_match' in data:
                match = data['closest_medical_match']
                if match:
                    print(f"\n🎯 Closest Medical Match:")
                    print(f"   Name: {match.get('name', 'N/A')}")
                    print(f"   Category: {match.get('category', 'N/A')}")
                    print(f"   Description: {match.get('description', 'N/A')[:100]}...")
            
            if 'ocr_result' in data:
                ocr = data['ocr_result']
                print(f"\n📝 OCR Result:")
                print(f"   Confidence: {ocr.get('confidence', 0):.2%}")
                print(f"   Word Count: {ocr.get('word_count', 0)}")
                if 'text' in ocr:
                    text = ocr['text']
                    print(f"   Text Preview: {text[:200]}...")
            
            return data
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        return None

def main():
    """Main test function."""
    # Configuration
    BASE_URL = "http://localhost:8000/api"
    
    # Find test image
    project_root = Path(__file__).parent.parent
    image_path = project_root / "public" / "doliprane-500mg-12sachets.jpg"
    
    if not image_path.exists():
        print(f"❌ Image not found: {image_path}")
        print("\nAvailable images in public folder:")
        public_dir = project_root / "public"
        if public_dir.exists():
            for img in public_dir.glob("*"):
                print(f"   - {img.name}")
        return
    
    print("🧪 Testing API with Doliprane Image")
    print("=" * 60)
    print(f"📸 Image: {image_path.name}")
    print(f"🌐 API Base URL: {BASE_URL}")
    
    # Encode image
    print("\n📤 Encoding image to base64...")
    base64_image = encode_image_to_base64(image_path)
    print(f"✅ Image encoded ({len(base64_image)} chars)")
    
    # Test OCR endpoint
    ocr_result = test_ocr_endpoint(BASE_URL, base64_image)
    
    # Test Recognize endpoint
    recognize_result = test_recognize_endpoint(BASE_URL, base64_image)
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    print(f"OCR Endpoint: {'✅ Success' if ocr_result else '❌ Failed'}")
    print(f"Recognize Endpoint: {'✅ Success' if recognize_result else '❌ Failed'}")
    
    if recognize_result:
        print(f"\n🎯 Recognition Status: {'✅ Recognized' if recognize_result.get('recognized') else '❌ Not Recognized'}")
        if recognize_result.get('product', {}).get('name'):
            print(f"📦 Product: {recognize_result['product']['name']}")

if __name__ == "__main__":
    main()

