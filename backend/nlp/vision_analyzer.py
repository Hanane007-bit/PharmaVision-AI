"""Cloud vision recognition for medication packages.

Images are sent to the Groq Responses API. No TensorFlow model or model
weights are downloaded or run on the user's computer.
"""

import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class VisionAnalyzer:
    """Recognize a medication package with a cloud vision model."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.model = os.environ.get("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
        self.client = None
        if self.api_key:
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url="https://api.groq.com/openai/v1",
                )
            except ImportError:
                logger.warning("The openai package is not installed")

    def is_available(self) -> bool:
        return self.client is not None

    def analyze_image(self, base64_image: str) -> Dict[str, Any]:
        """Return conservative, packaging-only identification data."""
        if not self.client:
            return {"success": False, "recognized": False,
                    "error": "Cloud vision is unavailable. Configure GROQ_API_KEY."}

        image_url = base64_image
        if not image_url.startswith("data:"):
            image_url = f"data:image/jpeg;base64,{base64_image}"
        prompt = """Inspect this image of a medicine package. Read only information visibly printed on the package. Do not diagnose, recommend treatment, or infer facts that are not visible. Return valid JSON only with exactly these keys:
{"recognized": true, "name": "brand/product name or empty string", "active_ingredient": "visible active ingredient or empty string", "dosage": "visible strength/dosage or empty string", "form": "visible pharmaceutical form or empty string", "confidence": 0.0, "visible_text": "short transcription of useful package text"}
If this is not clearly a medicine package, set recognized to false and leave the other strings empty."""
        try:
            response = self.client.responses.create(
                model=self.model,
                input=[{"role": "user", "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": image_url, "detail": "low"},
                ]}],
                max_output_tokens=400,
                store=False,
            )
            data = self._parse_json(response.output_text)
            try:
                confidence = max(0.0, min(1.0, float(data.get("confidence", 0.0))))
            except (TypeError, ValueError):
                confidence = 0.0
            return {
                "success": True,
                "recognized": bool(data.get("recognized")),
                "product": {
                    "name": str(data.get("name") or ""),
                    "active_ingredient": str(data.get("active_ingredient") or ""),
                    "dosage": str(data.get("dosage") or ""),
                    "form": str(data.get("form") or ""),
                },
                "confidence": confidence,
                "visible_text": str(data.get("visible_text") or ""),
                "source": "groq_vision",
                "model": self.model,
            }
        except Exception as exc:
            logger.exception("Cloud vision request failed")
            return {"success": False, "recognized": False, "error": str(exc)}

    @staticmethod
    def _parse_json(text: str) -> Dict[str, Any]:
        text = (text or "").strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        value = json.loads(text)
        if not isinstance(value, dict):
            raise ValueError("Cloud vision returned a non-object JSON response")
        return value


def analyze_medical_image(base64_image: str, api_key: Optional[str] = None) -> Dict[str, Any]:
    return VisionAnalyzer(api_key=api_key).analyze_image(base64_image)


def is_vision_available(api_key: Optional[str] = None) -> bool:
    return VisionAnalyzer(api_key=api_key).is_available()
