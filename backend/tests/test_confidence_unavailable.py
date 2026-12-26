from types import SimpleNamespace

from nlp.ocr_processor import OCRProcessor
from nlp.vision_analyzer import VisionAnalyzer


def test_ocr_does_not_invent_confidence(monkeypatch):
    response = SimpleNamespace(status_code=200, json=lambda: {
        "OCRExitCode": 1, "ParsedResults": [{"ParsedText": "Paracétamol 500 mg"}],
    })
    monkeypatch.setattr("requests.post", lambda *args, **kwargs: response)
    result = OCRProcessor(api_key="test").extract_text_from_base64("aW1hZ2U=")
    assert result["success"] is True
    assert result["confidence"] is None


def test_vision_does_not_expose_model_confidence():
    analyzer = VisionAnalyzer(api_key="")
    analyzer.client = SimpleNamespace(responses=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(
        output_text='{"recognized": true, "name": "Test", "confidence": 0.99}'
    )))
    result = analyzer.analyze_image("aW1hZ2U=")
    assert result["success"] is True
    assert result["confidence"] is None
