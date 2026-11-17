"""
Sample Medical Packaging Texts for Testing

Contains sample texts from Tunisian/French medications.
"""

SAMPLES = {
    "doliprane_500mg": {
        "name": "Doliprane 500mg",
        "description": "Classic French paracetamol tablet",
        "text": """DOLIPRANE 500 mg comprimé
Paracétamolum

Adultes et enfants de plus de 27 kg (environ 8 ans et plus)

POSOLOGIE:
1 comprimé toutes les 6 heures
Soit 4 prises maximum par jour
Ne pas dépasser 4 g de paracétamol par jour

MODE D'EMPLOI:
Avaler le comprimé avec un verre d'eau
Voie orale

CONTRE-INDIQUÉ:
En cas d'allergie au paracétamol
Insuffisance hépatique sévère

EFFETS INDÉSIRABLES:
Réactions allergiques rares
Éruption cutanée possible

PRÉCAUTIONS:
Ne pas associer avec d'autres médicaments contenant du paracétamol
Consultez un médecin si les symptômes persistent au-delà de 3 jours

CONSERVATION:
Conserver à température ambiante (inférieure à 25°C)
Tenir hors de la portée des enfants

Lot: ABC12345
EXP: 12/2025

Fabriqué par SANOFI
3400932654789"""
    },
    
    "doliprane_mixed": {
        "name": "Doliprane (Mixed French-Arabic)",
        "description": "Bilingual packaging example",
        "text": """دولبران DOLIPRANE 500 mg
باراسيتامول Paracétamol

للبالغين والأطفال أكثر من 27 كغ
Pour adultes et enfants de plus de 27 kg

الجرعة - Posologie:
قرص واحد كل 6 ساعات
1 comprimé toutes les 6 heures

لا تتجاوز 4 غ في اليوم
Ne pas dépasser 4 g par jour

موانع الاستعمال - Contre-indications:
حساسية للباراسيتامول
Allergie au paracétamol"""
    },
    
    "pediatric_dosing": {
        "name": "Complex Pediatric Dosing",
        "description": "Age-based dosing instructions",
        "text": """PARACÉTAMOL SIROP ENFANTS 120mg/5ml

POSOLOGIE selon l'âge et le poids:

Nourrissons 3-6 mois (5-7 kg): 2,5 ml par prise
Enfants 6-12 mois (7-10 kg): 3 ml par prise
Enfants 1-3 ans (10-15 kg): 5 ml par prise
Enfants 3-6 ans (15-20 kg): 7,5 ml par prise
Enfants 6-12 ans (20-40 kg): 10-15 ml par prise

Maximum 4 prises par jour
Respecter un intervalle de 6 heures minimum entre les prises

NE JAMAIS DÉPASSER la dose recommandée
DANGER en cas de surdosage

Mode d'emploi:
Utiliser la seringue doseuse fournie
Administrer de préférence avant les repas

Contre-indiqué:
- Enfants de moins de 3 mois
- Allergie au paracétamol
- Insuffisance hépatique

Attention:
Ce médicament contient du sucre
Éviter l'association avec d'autres antipyrétiques

Conserver entre 15°C et 25°C
Après ouverture, utiliser dans les 6 mois"""
    },
    
    "aspirine_complex": {
        "name": "Aspirin Complex",
        "description": "Multiple warnings and interactions",
        "text": """ASPIRINE 500 mg comprimé
Acide acétylsalicylique

INDICATIONS:
Traitement symptomatique des douleurs légères à modérées
Traitement de la fièvre

POSOLOGIE - Adultes et enfants de plus de 15 ans:
1 à 2 comprimés, à renouveler si nécessaire après 4 heures minimum
Maximum 6 comprimés par jour (3 g)

CONTRE-INDICATIONS - NE PAS UTILISER:
• Allergie à l'aspirine ou aux AINS
• Antécédents d'asthme déclenché par les salicylés
• Ulcère gastro-duodénal évolutif
• Maladie hémorragique
• Insuffisance hépatique sévère
• Insuffisance rénale sévère
• Insuffisance cardiaque non contrôlée
• Grossesse (à partir du 6ème mois)

INTERACTIONS MÉDICAMENTEUSES:
Déconseillé avec: méthotrexate, anticoagulants oraux
Précautions avec: AINS, corticoïdes

EFFETS INDÉSIRABLES:
Fréquents: Troubles digestifs, nausées
Rares: Réactions allergiques, saignements

ATTENTION:
La consommation d'alcool est déconseillée
Peut affecter la conduite de véhicules

Conservation: À l'abri de l'humidité
Lot: XYZ98765 | Exp: 06/2026"""
    },
    
    "antibiotique_amoxicilline": {
        "name": "Amoxicilline 500mg",
        "description": "Antibiotic with storage requirements",
        "text": """AMOXICILLINE 500 mg gélule
Amoxicillinum trihydricum

INDICATIONS THÉRAPEUTIQUES:
Traitement des infections bactériennes sensibles
- Infections ORL
- Infections broncho-pulmonaires
- Infections urinaires

POSOLOGIE:
Adultes: 1 gélule 3 fois par jour
Durée de traitement: 5 à 7 jours selon prescription médicale

IMPORTANT: Respecter le traitement prescrit
Ne pas interrompre avant la fin

CONTRE-INDICATIONS:
Allergie aux pénicillines
Allergie aux céphalosporines (réaction croisée possible)
Mononucléose infectieuse

PRÉCAUTIONS D'EMPLOI:
En cas de réaction allergique: arrêter immédiatement et consulter
Informer votre médecin en cas d'insuffisance rénale

EFFETS INDÉSIRABLES:
Très fréquents: Diarrhées, nausées
Fréquents: Éruptions cutanées, vomissements
Rares: Réactions allergiques graves (choc anaphylactique)

GROSSESSE ET ALLAITEMENT:
Utilisation possible après avis médical

CONSERVATION:
Conserver à température ambiante (inférieure à 25°C)
Conserver dans l'emballage d'origine à l'abri de l'humidité

Laboratoires XPharm
Lot: AMX2024001
Date de péremption: 03/2025"""
    },
    
    "creme_topique": {
        "name": "Topical Cream",
        "description": "Topical medication with application instructions",
        "text": """IBUPROFÈNE 5% Gel
Anti-inflammatoire local

COMPOSITION:
Ibuprofène 5 g pour 100 g de gel
Excipients: Alcool isopropylique, Carbomère, Eau purifiée

INDICATIONS:
Douleurs musculaires légères à modérées
Entorses et contusions superficielles

MODE D'EMPLOI:
Application cutanée uniquement
Appliquer une noisette de gel sur la zone douloureuse
Masser doucement jusqu'à pénétration complète
2 à 4 applications par jour
Ne pas dépasser 7 jours de traitement sans avis médical

CONTRE-INDICATIONS:
• Ne pas appliquer sur peau lésée ou irritée
• Ne pas utiliser chez les enfants de moins de 15 ans
• Allergie aux AINS ou à l'aspirine
• 3ème trimestre de grossesse

PRÉCAUTIONS:
Ne pas utiliser sous pansement occlusif
Se laver les mains après application
Éviter le contact avec les yeux et les muqueuses

EFFETS INDÉSIRABLES:
Rares: Irritation cutanée locale, réactions allergiques

CONSERVATION:
Ne pas congeler
Conserver à une température ne dépassant pas 30°C

Tube de 50 g
Lot: IBU2024 | Exp: 09/2025"""
    }
}


def get_sample_names() -> list:
    """Get list of available sample names."""
    return list(SAMPLES.keys())


def get_sample(name: str) -> dict:
    """Get a specific sample by name."""
    return SAMPLES.get(name)


def get_all_samples() -> dict:
    """Get all samples."""
    return SAMPLES


def get_samples_list() -> list:
    """Get samples as a list for API response."""
    return [
        {
            "id": key,
            "name": value["name"],
            "description": value["description"],
            "text_preview": value["text"][:100] + "..."
        }
        for key, value in SAMPLES.items()
    ]
