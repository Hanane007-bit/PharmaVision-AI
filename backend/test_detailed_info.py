#!/usr/bin/env python3
"""Test that detailed information is included in API response."""

import sys
import base64
import json
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).parent))

def test_detailed_info():
    """Test that detailed_info is included in response."""
    BASE_URL = "http://localhost:8000/api"
    
    # Load test image
    project_root = Path(__file__).parent.parent
    image_path = project_root / "public" / "doliprane-500mg-12sachets.jpg"
    
    if not image_path.exists():
        print(f"❌ Image not found: {image_path}")
        return
    
    # Encode image
    with open(image_path, 'rb') as f:
        image_bytes = f.read()
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        base64_image = f"data:image/jpeg;base64,{base64_image}"
    
    # Test recognize endpoint
    print("🧪 Testing /recognize endpoint for detailed information...")
    print("=" * 60)
    
    try:
        response = requests.post(
            f"{BASE_URL}/recognize",
            json={"image": base64_image},
            timeout=60
        )
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            return
        
        data = response.json()
        
        print(f"✅ Recognition: {'Recognized' if data.get('recognized') else 'Not Recognized'}")
        print(f"📦 Product: {data.get('product', {}).get('name', 'N/A')}")
        
        # Check for detailed_info
        if data.get('detailed_info'):
            print("\n✅ Detailed Information Found!")
            det = data['detailed_info']
            
            if det.get('product'):
                print(f"\n📋 Product Details:")
                for key, value in det['product'].items():
                    print(f"   {key}: {value}")
            
            if det.get('instructions'):
                print(f"\n💊 Instructions:")
                for key, value in det['instructions'].items():
                    if isinstance(value, list):
                        print(f"   {key}:")
                        for item in value:
                            print(f"     - {item}")
                    else:
                        print(f"   {key}: {value}")
            
            if det.get('warnings'):
                print(f"\n⚠️  Warnings ({len(det['warnings'])}):")
                for w in det['warnings']:
                    severity = w.get('severity', 'unknown')
                    text = w.get('text', '')
                    print(f"   [{severity.upper()}] {text}")
            
            if det.get('storage'):
                print(f"\n📦 Storage:")
                for key, value in det['storage'].items():
                    print(f"   {key}: {value}")
        else:
            print("\n⚠️  No detailed_info in response")
            if data.get('closest_medical_match', {}).get('detailed_info'):
                print("   (But detailed_info exists in closest_medical_match)")
        
        # Check closest_medical_match
        match = data.get('closest_medical_match', {})
        if match:
            print(f"\n🎯 Closest Match: {match.get('name', 'N/A')}")
            print(f"   Has detailed_info: {bool(match.get('detailed_info'))}")
        
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_detailed_info()

