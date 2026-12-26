"""Explainable, non-diagnostic safety rules owned by the safety service."""

import re
import unicodedata
from difflib import SequenceMatcher


def normalise(value: str | None) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def tokens(value: str | None) -> set[str]:
    return {normalise(part) for part in re.split(r"[/,+;]", value or "") if normalise(part)}


# Deliberately small baseline: replace with a maintained clinical source before production use.
INTERACTION_RULES = [{
    "left": {"ibuprofene", "ketoprofene", "naproxene", "diclofenac"},
    "right": {"warfarine", "apixaban", "rivaroxaban", "dabigatran", "heparine"},
    "severity": "high", "title": "Association AINS et anticoagulant",
    "message": "Cette association peut augmenter le risque de saignement.",
    "action": "Ne modifiez rien seul(e) : demandez rapidement l’avis d’un médecin ou d’un pharmacien.",
}]


def alert(category, severity, title, message, action, medications, trigger, limitations):
    return {"category": category, "severity": severity, "title": title, "message": message, "action": action, "medications": medications,
            "trigger": trigger, "source": "Règle locale de démonstration de PharmaVision ; aucune source clinique validée n’est associée à cette règle.",
            "limitations": limitations}


def allergy_alerts(profile: dict, medications: list[dict]) -> list[dict]:
    allergies = [value for value in profile.get("allergies", []) if normalise(value)]
    results = []
    for medicine in medications:
        ingredients = tokens(medicine.get("active_ingredient")) | tokens(medicine.get("name"))
        matches = [item for item in allergies if any(normalise(item) in ingredient or ingredient in normalise(item) for ingredient in ingredients)]
        if matches:
            results.append(alert("allergy", "high", "Allergie déclarée", f"Une allergie déclarée ({', '.join(matches)}) peut correspondre à ce médicament.", "Ne le prenez pas avant validation par un professionnel de santé.", [medicine.get("name", "Médicament")], f"Substance ou allergie déclarée : {', '.join(matches)} ; nom et substance active renseignés pour {medicine.get('name', 'ce médicament')} : {medicine.get('name') or 'non renseigné'} / {medicine.get('active_ingredient') or 'non renseignée'}.", "Comparaison textuelle limitée : ne détecte pas toutes les allergies ni les réactions croisées et peut produire des correspondances erronées."))
    return results


def duplicate_and_confusion_alerts(medications: list[dict]) -> list[dict]:
    results = []
    for index, first in enumerate(medications):
        first_ingredients = tokens(first.get("active_ingredient"))
        for second in medications[index + 1:]:
            second_ingredients = tokens(second.get("active_ingredient"))
            shared = first_ingredients & second_ingredients
            names = [first.get("name", "Médicament"), second.get("name", "Médicament")]
            if shared:
                results.append(alert("duplicate", "high", "Doublon de substance active", f"Ces médicaments ont une substance active renseignée en commun : {', '.join(sorted(shared))}.", "Vérifiez la dose totale avec un pharmacien avant toute prise.", names, f"Substance active renseignée en commun : {', '.join(sorted(shared))}.", "La comparaison dépend des substances renseignées et ne vérifie ni les doses ni toutes les formulations."))
            else:
                first_name, second_name = normalise(first.get("name")), normalise(second.get("name"))
                if first_name and second_name and first_name != second_name and SequenceMatcher(None, first_name, second_name).ratio() >= 0.78:
                    results.append(alert("confusion", "medium", "Noms de médicaments proches", "Les noms sont similaires ; vérifiez le nom complet, le dosage et la forme avant la prise.", "Comparez l’ordonnance et la boîte, ou demandez conseil au pharmacien.", names, f"Noms renseignés comparés : {names[0]} et {names[1]}.", "La ressemblance textuelle ne prouve pas une confusion réelle et ne détecte pas tous les noms proches."))
    return results


def interaction_alerts(medications: list[dict]) -> list[dict]:
    results = []
    for index, first in enumerate(medications):
        first_tokens = tokens(first.get("active_ingredient")) | tokens(first.get("name"))
        for second in medications[index + 1:]:
            second_tokens = tokens(second.get("active_ingredient")) | tokens(second.get("name"))
            for rule in INTERACTION_RULES:
                if (first_tokens & rule["left"] and second_tokens & rule["right"]) or (first_tokens & rule["right"] and second_tokens & rule["left"]):
                    matched_first = sorted(first_tokens & (rule["left"] | rule["right"]))
                    matched_second = sorted(second_tokens & (rule["left"] | rule["right"]))
                    results.append(alert("interaction", rule["severity"], rule["title"], rule["message"], rule["action"], [first.get("name", "Médicament"), second.get("name", "Médicament")], f"Termes reconnus dans les noms ou substances renseignés : {', '.join(matched_first)} et {', '.join(matched_second)}.", "Une seule famille d’interaction est actuellement couverte ; la comparaison textuelle peut manquer des synonymes et ne tient pas compte des doses ni du contexte clinique."))
    return results


SOURCES = {
    "medicines": "https://www.ameli.fr/medecin/sante-prevention/medicaments/risque-iatrogenique-prevention-chez-la-personne-agee-de-65-ans-et-plus/supports-d-information-destination-des-patients/bon-usage-des-medicaments",
    "diabetes": "https://www.ameli.fr/assure/sante/themes/diabete-adulte/diabete-suivi/surveillance-fondamentaux",
    "hypertension": "https://www.ameli.fr/assure/sante/themes/hypertension-arterielle-hta/suivi-medical-hygiene-vie",
    "kidney": "https://www.ameli.fr/assure/sante/themes/maladie-renale-chronique/prevention-depistage",
}


def prevention_advice(profile: dict, treatments: list[dict]) -> list[dict]:
    result = [{"title": "Garder une liste de médicaments à jour", "text": "Présentez votre liste de traitements, y compris l’automédication, à chaque consultation ou passage en pharmacie.", "actions": ["Vérifiez les dosages et horaires inscrits", "N’arrêtez pas ou ne doublez pas une dose sans avis médical", "Demandez conseil avant d’ajouter un médicament"], "source_url": SOURCES["medicines"]}]
    conditions = " ".join(normalise(item) for item in profile.get("chronic_conditions", []))
    if "diabete" in conditions:
        result.append({"title": "Suivi du diabète", "text": "Préparez vos questions et respectez le rythme des consultations et examens demandé par votre équipe soignante.", "actions": ["Notez les difficultés liées au traitement", "Discutez de vos objectifs de suivi avec votre médecin", "Consultez en cas de symptôme inhabituel ou inquiétant"], "source_url": SOURCES["diabetes"]})
    if "hypertension" in conditions or "hta" in conditions:
        result.append({"title": "Suivi de l’hypertension", "text": "Un suivi médical régulier permet de vérifier que le traitement reste adapté à votre situation.", "actions": ["Respectez les rendez-vous et examens prescrits", "Ne modifiez pas seul(e) un traitement", "Parlez à un professionnel de tout symptôme inhabituel"], "source_url": SOURCES["hypertension"]})
    if profile.get("kidney_impairment") or profile.get("liver_impairment"):
        result.append({"title": "Rein ou foie : le signaler avant un nouveau médicament", "text": "Ces informations peuvent influencer le choix ou la dose d’un médicament. Elles doivent être connues du médecin et du pharmacien.", "actions": ["Gardez cette information à jour dans votre dossier", "Demandez conseil avant toute automédication", "Respectez les examens de suivi prescrits"], "source_url": SOURCES["kidney"]})
    if profile.get("allergies"):
        result.append({"title": "Allergies : prévenir les erreurs", "text": "Gardez vos allergies à jour et signalez-les avant toute dispensation ou consultation.", "actions": ["Précisez la substance et, si vous la connaissez, la réaction", "Vérifiez les alertes avant un nouveau médicament"], "source_url": None})
    if len(treatments) >= 5:
        result.append({"title": "Plusieurs traitements à revoir ensemble", "text": "Une revue de l’ensemble des médicaments avec un pharmacien ou un médecin peut aider à prévenir les confusions et interactions.", "actions": ["Apportez la liste complète à votre rendez-vous", "Incluez vitamines, plantes et automédication", "Posez vos questions sur les horaires et les effets indésirables"], "source_url": SOURCES["medicines"]})
    for item in result:
        title = item["title"]
        if title == "Suivi du diabète":
            item["based_on"] = "Maladie chronique déclarée : " + ", ".join(value for value in profile.get("chronic_conditions", []) if "diabete" in normalise(value))
        elif title == "Suivi de l’hypertension":
            item["based_on"] = "Maladie chronique déclarée : " + ", ".join(value for value in profile.get("chronic_conditions", []) if "hypertension" in normalise(value) or "hta" in normalise(value))
        elif title == "Rein ou foie : le signaler avant un nouveau médicament":
            item["based_on"] = "Atteinte déclarée : " + " et ".join(label for key, label in (("kidney_impairment", "rénale"), ("liver_impairment", "hépatique")) if profile.get(key))
            if not profile.get("kidney_impairment"):
                item["source_url"] = None
        elif title == "Allergies : prévenir les erreurs":
            item["based_on"] = "Allergies déclarées : " + ", ".join(profile.get("allergies", []))
        elif title == "Plusieurs traitements à revoir ensemble":
            item["based_on"] = f"Nombre de traitements actifs déclarés : {len(treatments)}."
        else:
            item["based_on"] = "Conseil général proposé à tous, indépendamment du dossier."
    return result
