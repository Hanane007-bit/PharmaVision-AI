"""
OCR Module for Medical Packaging Image Processing

Uses OCR.space API to extract text from images.
"""

import os
import base64
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

# Try to load OCR.space API key from environment
try:
    from dotenv import load_dotenv
    from pathlib import Path
    # Try backend/.env first, then parent/.env
    backend_env = Path(__file__).parent.parent / '.env'
    parent_env = Path(__file__).parent.parent.parent / '.env'
    env_path = backend_env if backend_env.exists() else (parent_env if parent_env.exists() else None)
    if env_path:
        load_dotenv(dotenv_path=env_path)
except ImportError:
    # python-dotenv not installed, manually load .env file
    from pathlib import Path
    # Try backend/.env first, then parent/.env
    backend_env = Path(__file__).parent.parent / '.env'
    parent_env = Path(__file__).parent.parent.parent / '.env'
    env_path = backend_env if backend_env.exists() else (parent_env if parent_env.exists() else None)
    if env_path:
        try:
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
        except Exception as e:
            logger.warning(f"Failed to load .env file: {e}")

OCR_SPACE_API_KEY = os.environ.get('OCR_SPACE_API_KEY', '')
OCR_SPACE_AVAILABLE = bool(OCR_SPACE_API_KEY)


class OCRProcessor:
    """Processes images to extract text using OCR.space API."""
    
    # OCR.space API endpoint
    OCR_SPACE_URL = 'https://api.ocr.space/parse/image'
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the OCR processor.
        
        Args:
            api_key: OCR.space API key. If not provided, uses OCR_SPACE_API_KEY env var.
        """
        self.ocr_space_api_key = api_key or OCR_SPACE_API_KEY
        
        if not self.ocr_space_api_key:
            raise ValueError("OCR_SPACE_API_KEY is required. Please configure it in your .env file.")
        
        logger.info("Using OCR.space API for OCR")
    
    def extract_text_from_base64(self, base64_image: str) -> Dict:
        """
        Extract text from a base64-encoded image.
        
        Args:
            base64_image: Base64 string of the image (with or without data URI prefix)
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            # Remove data URI prefix if present
            if ',' in base64_image:
                base64_image = base64_image.split(',')[1]
            
            return self._extract_with_ocr_space(base64_image)
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'text': '',
            }
    
    def _extract_with_ocr_space(self, base64_image: str) -> Dict:
        """
        Extract text using OCR.space API.
        
        Args:
            base64_image: Base64 string of the image (without data URI prefix)
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            import requests
            
            # Decode base64 to get image bytes
            image_bytes = base64.b64decode(base64_image)
            
            # Prepare request to OCR.space API
            payload = {
                'apikey': self.ocr_space_api_key,
                'language': 'fre',  # French language code for OCR.space
                'isOverlayRequired': False,
                'OCREngine': 2,  # Use OCR Engine 2 for better accuracy
            }
            
            # Send image as file
            files = {
                'file': ('image.jpg', image_bytes, 'image/jpeg')
            }
            
            # Make API request
            response = requests.post(
                self.OCR_SPACE_URL,
                files=files,
                data=payload,
                timeout=30
            )
            
            if response.status_code != 200:
                return {
                    'success': False,
                    'error': f"OCR.space API returned status {response.status_code}: {response.text}",
                    'text': '',
                }
            
            result = response.json()
            
            # Parse OCR.space response
            if result.get('OCRExitCode') == 1:  # Success
                parsed_results = result.get('ParsedResults', [])
                if parsed_results:
                    extracted_text = parsed_results[0].get('ParsedText', '').strip()
                    
                    # Calculate confidence (OCR.space doesn't provide per-word confidence)
                    # Use a heuristic based on text length and exit code
                    confidence = 0.85 if extracted_text else 0.0
                    
                    return {
                        'success': True,
                        'text': extracted_text,
                        'confidence': confidence,
                        'word_count': len(extracted_text.split()),
                        'source': 'ocr_space',
                    }
                else:
                    return {
                        'success': False,
                        'error': 'OCR.space returned no parsed results',
                        'text': '',
                    }
            else:
                error_message = result.get('ErrorMessage', ['Unknown error'])
                if isinstance(error_message, list):
                    error_message = error_message[0] if error_message else 'Unknown error'
                return {
                    'success': False,
                    'error': f"OCR.space API error: {error_message}",
                    'text': '',
                }
                
        except ImportError:
            return {
                'success': False,
                'error': 'requests library not installed. Install with: pip install requests',
                'text': '',
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"OCR.space API request failed: {str(e)}",
                'text': '',
            }
    
    def extract_text_from_bytes(self, image_bytes: bytes) -> Dict:
        """Extract text from raw image bytes."""
        try:
            base64_image = base64.b64encode(image_bytes).decode('utf-8')
            return self.extract_text_from_base64(base64_image)
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'text': '',
            }


def process_image_base64(base64_image: str, api_key: Optional[str] = None) -> Dict:
    """
    Convenience function to process a base64 image.
    
    Returns:
        Dictionary with extracted text and metadata
    """
    processor = OCRProcessor(api_key=api_key)
    return processor.extract_text_from_base64(base64_image)


def is_ocr_available() -> bool:
    """Check if OCR is available (OCR.space API key configured)."""
    return OCR_SPACE_AVAILABLE
