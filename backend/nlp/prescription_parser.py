"""Conservative prescription reader: extracts candidates, never validates a prescription."""

import re

from nlp.dosage_parser import parse_dosage
from nlp.medical_matcher import get_closest_match


DOSE_PATTERN = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|g|µg|mcg|ml|mL|%|UI|IU)\b", re.IGNORECASE)
FREQUENCY_PATTERN = re.compile(
    r"(?:\b\d+\s*(?:x|fois)\s*(?:/|par)?\s*(?:jour|j|semaine)|\bmatin\b|\bmidi\b|\bsoir\b|\bcoucher\b|\btoutes?\s+les?\s+\d+\s*h)",
    re.IGNORECASE,
)


def extract_prescription_items(text: str) -> list[dict]:
    """Return medication candidates from lines. A catalogue match is preferred.

    Prescriptions are often handwritten/OCR-noisy, so entries without a reliable
    match remain explicitly unverified rather than being silently discarded.
    """
    items: list[dict] = []
    seen: set[str] = set()
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split()).strip("-•–— ")
        if len(line) < 3 or re.fullmatch(r"(?:ordonnance|docteur|dr\.?|patient|date)[:\s\d/.-]*", line, re.I):
            continue
        dose = DOSE_PATTERN.search(line)
        frequency = FREQUENCY_PATTERN.search(line)
        match = get_closest_match(line)
        confidence = float(match.get("confidence", 0)) if match else 0
        # Avoid treating headers/prose as medications without a dose, schedule,
        # or a reasonably strong catalogue correspondence.
        if not (dose or frequency or confidence >= 0.58):
            continue
        name = match.get("name") if confidence >= 0.58 else line.split(" ")[0]
        key = f"{name}|{dose.group(0) if dose else ''}".lower()
        if key in seen:
            continue
        seen.add(key)
        parsed_instructions = parse_dosage(line).get("instructions", [])
        parsed = parsed_instructions[0] if parsed_instructions else {}
        items.append({
            "name": name,
            "active_ingredient": match.get("active_ingredient") if confidence >= 0.58 else None,
            "dosage": dose.group(0) if dose else parsed.get("quantity"),
            "frequency": frequency.group(0) if frequency else parsed.get("frequency"),
            "duration": parsed.get("duration"),
            "source_line": line,
            "confidence": round(confidence, 2),
            "verification_required": True,
        })
    return items
