"""Non-diagnostic prevention suggestions derived from declared user data."""

from safety.alert_service import normalise


SOURCES = {
    "medicines": "https://www.ameli.fr/medecin/sante-prevention/medicaments/risque-iatrogenique-prevention-chez-la-personne-agee-de-65-ans-et-plus/supports-d-information-destination-des-patients/bon-usage-des-medicaments",
    "diabetes": "https://www.ameli.fr/assure/sante/themes/diabete-adulte/diabete-suivi/surveillance-fondamentaux",
    "hypertension": "https://www.ameli.fr/assure/sante/themes/hypertension-arterielle-hta/suivi-medical-hygiene-vie",
    "kidney": "https://www.ameli.fr/assure/sante/themes/maladie-renale-chronique/prevention-depistage",
}


def advice(title: str, text: str, actions: list[str], source: str | None = None) -> dict:
    return {"title": title, "text": text, "actions": actions, "source_url": source}


def build_prevention_advice(profile: dict, treatments: list[dict]) -> list[dict]:
    """Return low-risk, actionable advice, never risk scores or disease predictions."""
    result = [advice(
        "Garder une liste de médicaments à jour",
        "Présentez votre liste de traitements, y compris l’automédication, à chaque consultation ou passage en pharmacie.",
        ["Vérifiez les dosages et horaires inscrits", "N’arrêtez pas ou ne doublez pas une dose sans avis médical", "Demandez conseil avant d’ajouter un médicament"],
        SOURCES["medicines"],
    )]
    conditions = " ".join(normalise(item) for item in profile.get("chronic_conditions", []))
    if "diabete" in conditions:
        result.append(advice("Suivi du diabète", "Préparez vos questions et respectez le rythme des consultations et examens demandé par votre équipe soignante.", ["Notez les difficultés liées au traitement", "Discutez de vos objectifs de suivi avec votre médecin", "Consultez en cas de symptôme inhabituel ou inquiétant"], SOURCES["diabetes"]))
    if "hypertension" in conditions or "hta" in conditions:
        result.append(advice("Suivi de l’hypertension", "Un suivi médical régulier permet de vérifier que le traitement reste adapté à votre situation.", ["Respectez les rendez-vous et examens prescrits", "Ne modifiez pas seul(e) un traitement", "Parlez à un professionnel de tout symptôme inhabituel"], SOURCES["hypertension"]))
    if profile.get("kidney_impairment") or profile.get("liver_impairment"):
        result.append(advice("Rein ou foie : le signaler avant un nouveau médicament", "Ces informations peuvent influencer le choix ou la dose d’un médicament. Elles doivent être connues du médecin et du pharmacien.", ["Gardez cette information à jour dans votre dossier", "Demandez conseil avant toute automédication", "Respectez les examens de suivi prescrits"], SOURCES["kidney"]))
    if profile.get("allergies"):
        result.append(advice("Allergies : prévenir les erreurs", "Gardez vos allergies à jour et signalez-les avant toute dispensation ou consultation.", ["Précisez la substance et, si vous la connaissez, la réaction", "Vérifiez les alertes avant un nouveau médicament"], None))
    if len(treatments) >= 5:
        result.append(advice("Plusieurs traitements à revoir ensemble", "Une revue de l’ensemble des médicaments avec un pharmacien ou un médecin peut aider à prévenir les confusions et interactions.", ["Apportez la liste complète à votre rendez-vous", "Incluez vitamines, plantes et automédication", "Posez vos questions sur les horaires et les effets indésirables"], SOURCES["medicines"]))
    return result
