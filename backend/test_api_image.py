"""
Test script for testing the /recognize endpoint with an image.
Usage: python test_api_image.py <image_path>
"""

import sys
import base64
import json
import requests
from pathlib import Path

def image_to_base64(image_path: str) -> str:
    """Convert image file to base64 string."""
    with open(image_path, 'rb') as image_file:
        image_data = image_file.read()
        base64_encoded = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/jpeg;base64,{base64_encoded}"

def test_recognize_endpoint(image_path: str, api_base: str = "http://localhost:8000"):
    """Test the /recognize endpoint with an image."""
    print(f"Testing /recognize endpoint with image: {image_path}")
    print(f"API base URL: {api_base}")
    print("-" * 60)
    
    # Convert image to base64
    try:
        base64_image = image_to_base64(image_path)
        print(f"✓ Image converted to base64 ({len(base64_image)} characters)")
    except Exception as e:
        print(f"✗ Failed to read image: {e}")
        return
    
    # Prepare request
    url = f"{api_base}/api/recognize"
    payload = {
        "image": base64_image
    }
    
    print(f"\nSending request to: {url}")
    print("Processing...")
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        
        print(f"\nResponse Status: {response.status_code}")
        print("-" * 60)
        
        if response.status_code == 200:
            result = response.json()
            print("✓ Success!")
            print("\nResponse:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
            # Extract key information
            if result.get('success'):
                print("\n" + "=" * 60)
                print("EXTRACTED INFORMATION:")
                print("=" * 60)
                
                if result.get('product'):
                    product = result['product']
                    print(f"Product Name: {product.get('name', 'N/A')}")
                    print(f"Dosage: {product.get('dosage', 'N/A')}")
                    print(f"Form: {product.get('form', 'N/A')}")
                    print(f"Active Ingredient: {product.get('active_ingredient', 'N/A')}")
                
                if result.get('closest_medical_match'):
                    match = result['closest_medical_match']
                    print(f"\nClosest Match: {match.get('name', 'N/A')}")
                    print(f"Category: {match.get('category', 'N/A')}")
                    print(f"Description: {match.get('description', 'N/A')}")
                
                print(f"\nSource: {result.get('source', 'N/A')}")
                if result.get('fallback_reason'):
                    print(f"Fallback Reason: {result.get('fallback_reason')}")
                
                if result.get('ocr_result'):
                    ocr = result['ocr_result']
                    print(f"\nOCR Confidence: {ocr.get('confidence', 0)}")
                    print(f"Word Count: {ocr.get('word_count', 0)}")
                    if ocr.get('text'):
                        print(f"\nExtracted Text (first 200 chars):")
                        print(ocr['text'][:200] + "..." if len(ocr['text']) > 200 else ocr['text'])
        else:
            print(f"✗ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(json.dumps(error_data, indent=2))
            except:
                print(response.text)
                
    except requests.exceptions.ConnectionError:
        print("✗ Connection Error: Could not connect to the API.")
        print("  Make sure the FastAPI server is running on http://localhost:8000")
    except requests.exceptions.Timeout:
        print("✗ Timeout: The request took too long to complete.")
    except Exception as e:
        print(f"✗ Error: {e}")

def test_ocr_endpoint(image_path: str, api_base: str = "http://localhost:8000"):
    """Test the /ocr endpoint with an image."""
    print(f"\n\nTesting /ocr endpoint with image: {image_path}")
    print(f"API base URL: {api_base}")
    print("-" * 60)
    
    # Convert image to base64
    try:
        base64_image = image_to_base64(image_path)
        print(f"✓ Image converted to base64 ({len(base64_image)} characters)")
    except Exception as e:
        print(f"✗ Failed to read image: {e}")
        return
    
    # Prepare request
    url = f"{api_base}/api/ocr"
    payload = {
        "image": base64_image,
        "use_llm": False  # Disable LLM to avoid API costs
    }
    
    print(f"\nSending request to: {url}")
    print("Processing...")
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        
        print(f"\nResponse Status: {response.status_code}")
        print("-" * 60)
        
        if response.status_code == 200:
            result = response.json()
            print("✓ Success!")
            
            if result.get('ocr_result'):
                ocr = result['ocr_result']
                print(f"\nOCR Results:")
                print(f"  Confidence: {ocr.get('confidence', 0)}")
                print(f"  Word Count: {ocr.get('word_count', 0)}")
                print(f"\nExtracted Text:")
                print(ocr.get('text', 'N/A'))
            
            if result.get('analysis'):
                print(f"\nAnalysis Results:")
                analysis = result['analysis']
                if analysis.get('product'):
                    print(f"  Product: {analysis['product'].get('name', 'N/A')}")
                if analysis.get('recognized'):
                    print(f"  Recognized: {analysis['recognized']}")
        else:
            print(f"✗ Error: {response.status_code}")
            try:
                error_data = response.json()
                print(json.dumps(error_data, indent=2))
            except:
                print(response.text)
                
    except requests.exceptions.ConnectionError:
        print("✗ Connection Error: Could not connect to the API.")
        print("  Make sure the FastAPI server is running on http://localhost:8000")
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_api_image.py <image_path> [api_base_url]")
        print("Example: python test_api_image.py doliprane.jpg")
        print("Example: python test_api_image.py doliprane.jpg http://localhost:8000")
        sys.exit(1)
    
    image_path = sys.argv[1]
    api_base = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
    
    if not Path(image_path).exists():
        print(f"✗ Error: Image file not found: {image_path}")
        sys.exit(1)
    
    # Test both endpoints
    test_recognize_endpoint(image_path, api_base)
    test_ocr_endpoint(image_path, api_base)

