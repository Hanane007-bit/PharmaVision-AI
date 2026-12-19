"""Conservative, explainable medication safety checks.

This is not a prescribing or diagnostic system. Interaction rules are a small
baseline only; production use requires a maintained, licensed drug-interaction
source and pharmacist validation.
"""

import re
import unicodedata
from difflib import SequenceMatcher


def normalise(value: str | None) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def tokens(value: str | None) -> set[str]:
    # Split combinations before normalisation, which deliberately removes punctuation.
    return {normalise(part) for part in re.split(r"[/,+;]", value or "") if normalise(part)}


# Small, deliberately conservative baseline. Keep it explicit and replace it
# with a maintained clinical source before any production medical use.
INTERACTION_RULES = [
    {
        "left": {"ibuprofene", "ketoprofene", "naproxene", "diclofenac"},
        "right": {"warfarine", "apixaban", "rivaroxaban", "dabigatran", "heparine"},
        "severity": "high",
        "title": "Association AINS et anticoagulant",
        "message": "Cette association peut augmenter le risque de saignement.",
        "action": "Ne modifiez rien seul(e) : demandez rapidement l’avis d’un médecin ou d’un pharmacien.",
    },
]


def make_alert(category: str, severity: str, title: str, message: str, action: str, medications: list[str]) -> dict:
    return {"category": category, "severity": severity, "title": title, "message": message, "action": action, "medications": medications}


def evaluate_alerts(profile: dict, treatments: list[dict], candidate: dict | None = None) -> list[dict]:
    """Evaluate declared data. All output needs human verification."""
    medications = list(treatments)
    if candidate and candidate.get("name"):
        medications.append({**candidate, "candidate": True})
    alerts: list[dict] = []
    allergies = [normalise(value) for value in profile.get("allergies", []) if normalise(value)]

    for medicine in medications:
        ingredients = tokens(medicine.get("active_ingredient")) | tokens(medicine.get("name"))
        matches = [allergy for allergy in allergies if any(allergy in ingredient or ingredient in allergy for ingredient in ingredients)]
        if matches:
            alerts.append(make_alert("allergy", "high", "Allergie déclarée", f"Une allergie déclarée ({', '.join(matches)}) peut correspondre à ce médicament.", "Ne le prenez pas avant validation par un professionnel de santé.", [medicine.get("name", "Médicament")]))

    for index, first in enumerate(medications):
        first_ingredients = tokens(first.get("active_ingredient"))
        for second in medications[index + 1:]:
            second_ingredients = tokens(second.get("active_ingredient"))
            shared = first_ingredients & second_ingredients
            if shared:
                alerts.append(make_alert("duplicate", "high", "Doublon de substance active", f"Ces médicaments contiennent tous les deux : {', '.join(sorted(shared))}.", "Vérifiez la dose totale avec un pharmacien avant toute prise.", [first.get("name", "Médicament"), second.get("name", "Médicament")]))
            else:
                first_name, second_name = normalise(first.get("name")), normalise(second.get("name"))
                similarity = SequenceMatcher(None, first_name, second_name).ratio()
                if first_name and second_name and first_name != second_name and similarity >= 0.78:
                    alerts.append(make_alert("confusion", "medium", "Noms de médicaments proches", "Les noms sont similaires ; vérifiez le nom complet, le dosage et la forme avant la prise.", "Comparez l’ordonnance et la boîte, ou demandez conseil au pharmacien.", [first.get("name"), second.get("name")]))

    for index, first in enumerate(medications):
        first_tokens = tokens(first.get("active_ingredient")) | tokens(first.get("name"))
        for second in medications[index + 1:]:
            second_tokens = tokens(second.get("active_ingredient")) | tokens(second.get("name"))
            for rule in INTERACTION_RULES:
                if (first_tokens & rule["left"] and second_tokens & rule["right"]) or (first_tokens & rule["right"] and second_tokens & rule["left"]):
                    alerts.append(make_alert("interaction", rule["severity"], rule["title"], rule["message"], rule["action"], [first.get("name", "Médicament"), second.get("name", "Médicament")]))
    return alerts
