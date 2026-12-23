# Cahier des charges fonctionnel et technique — PharmaVision-AI

**Version :** 2.0 — périmètre observé dans le dépôt

**Nature :** application web de lecture, d’organisation et de vigilance médicamenteuse

**Langue principale :** français (sélecteur FR/EN/ar ; traduction partielle)
**Principe de sécurité :** l’application est une aide informative. Elle ne réalise ni diagnostic, ni prescription, ni validation clinique. Toute décision de prise, arrêt ou modification de médicament doit être confirmée par un médecin ou un pharmacien.

## 1. Contexte et finalité

Les informations d’une boîte, notice ou ordonnance peuvent être difficiles à lire, notamment après une photo. PharmaVision-AI doit aider l’utilisateur à les relire, identifier les éléments importants et centraliser les traitements qu’il déclare prendre.

La solution couvre deux volets :

- analyse d’un emballage par texte, photo ou caméra ;
- espace personnel : profil de santé déclaratif, ordonnances importées, traitements actifs, signaux de vigilance et rappels généraux.

Le produit cible les patients et leurs proches ; il peut servir à des fins pédagogiques. Il ne remplace pas un logiciel métier de pharmacie, une base clinique certifiée ou un avis professionnel.

## 2. Objectifs

### Objectif général

Transformer une information médicamenteuse peu lisible en une restitution structurée : médicament probable, substance active, dosage, indications, consignes, avertissements et conservation.

### Objectifs opérationnels

- Accepter du texte, un fichier texte, une image importée ou une capture caméra.
- Extraire le texte des images, tolérer certaines erreurs d’OCR et retrouver une fiche catalogue approchante.
- Distinguer une correspondance probable d’une identification certaine en affichant confiance et source.
- Permettre au titulaire d’un compte de gérer profil, ordonnances et traitements confirmés.
- Ne jamais activer automatiquement un médicament extrait d’une ordonnance.
- Détecter des signaux simples : allergie déclarée, doublon de substance active, noms proches et interaction issue d’une base limitée.
- Fournir un catalogue persistant, administrable et consultable.
- Proposer un démonstrateur ML reproductible, sans usage clinique.

## 3. Acteurs et droits

| Acteur | Droits et besoins |
| --- | --- |
| Visiteur | Crée un compte ou se connecte. La porte d’authentification actuelle bloque l’accès à l’espace applicatif sans session. |
| Utilisateur connecté | Analyse, catalogue, dossier, ordonnances, traitements, alertes, prévention et risque ML. |
| Administrateur catalogue | Crée, modifie ou supprime des fiches via un compte authentifié dont le rôle est `admin`. |
| Professionnel de santé | Référence externe qui valide les résultats ambigus et les alertes ; aucun portail professionnel n’est implémenté. |

### Parcours nominal

1. L’utilisateur crée un compte (nom, e-mail, mot de passe ≥ 8 caractères) ou ouvre une session.
2. Il choisit **Analyse**, saisit un texte ou capture/importe une image.
3. L’interface montre l’avancement puis les informations extraites, entités, indicateurs NLP et alertes.
4. Il renseigne son profil, importe éventuellement une ordonnance, puis confirme explicitement les éléments à placer dans ses traitements actifs.
5. Il consulte les alertes et conseils de prévention, qui restent des signaux à valider.

## 4. Périmètre fonctionnel détaillé

### 4.1 Compte et dossier de santé

- Inscription, connexion, contrôle de session et déconnexion.
- Jeton stocké dans le navigateur sous `pharmavision_token`, valable 24 heures.
- Profil : date de naissance, sexe biologique, poids, taille, allergies, antécédents, maladies chroniques, traitements déclarés, grossesse/allaitement, atteinte rénale et hépatique.
- Les listes saisies par virgules sont persistées en listes structurées.
- Ces données sont déclaratives et servent aux fonctions de vigilance de cette version.

### 4.2 Analyse textuelle d’emballage

- Saisie libre (minimum 10 caractères), compteur et import local d’un fichier `.txt`.
- Textes d’exemple disponibles depuis l’API.
- Pipeline : nettoyage/normalisation, détection de langues, extraction d’entités, classification de sections, analyse de posologie, détection d’avertissements, rapprochement flou catalogue et analyse sémantique LLM facultative.
- Restitution conditionnelle : produit, substance active, dosage/forme, indications, instructions, avertissements hiérarchisés, conservation, résumé de sécurité, métadonnées et confiance.
- Surlignage des entités et panneau d’indicateurs NLP.

### 4.3 Photo, caméra, OCR et vision

- Autorisation explicite de la caméra, démarrage/arrêt, prise de vue, aperçu et nouvelle capture.
- Import d’image depuis l’appareil et optimisation locale avant transmission.
- Mode OCR : OCR.space lit l’image puis lance le pipeline texte.
- Mode vision : Groq Vision peut reconnaître un produit ; si ce chemin échoue, OCR + NLP sert de repli quand configuré.
- Auto-scan fondé sur quantité/qualité du texte et termes médicaux détectés localement, tout en laissant à l’utilisateur la décision finale.
- Erreur compréhensible en cas d’image insuffisante, clé absente ou service indisponible.

### 4.4 Résultats

- Présenter toute correspondance catalogue comme une probabilité.
- Mettre en évidence les avertissements selon leur gravité (`critical`, `high`, `medium`, `low`).
- Séparer les informations lues de l’image de celles enrichies par le catalogue.
- En vision : produit, dosage, substance active, forme, quantité, consignes, avertissements, conservation, correspondance, source et confiance.
- Action « Nouvelle analyse » qui réinitialise l’état local.

### 4.5 Catalogue médicaments

- Chargement PostgreSQL, recherche par nom, marque, substance active, catégorie et mots-clés ; filtres par substance, forme, dosage et catégorie.
- Fiche : généralités, indications, posologie, contre-indications, effets indésirables, conservation, présentation, prix, statut et source selon disponibilité.
- Comparaison de deux présentations d’une même substance active.
- Création, modification et suppression protégées par clé administrateur.
- Initialisation sur base vide depuis `backend/data/medications.json`. Import CLI JSON/CSV/XLSX avec `--dry-run`.

### 4.6 Ordonnances et traitements

- Import texte ou image JPG/PNG/WEBP ; PDF non pris en charge.
- Extraction de candidats : nom, substance, dosage, fréquence, durée, ligne source, confiance, marquage « à vérifier ».
- Historique personnel des ordonnances et suppression.
- Création manuelle de traitement : nom obligatoire, substance, dosage, fréquence, dates et notes facultatives.
- Préremplissage depuis une ordonnance possible, sans activation automatique.
- Arrêt logique (`stopped`) ou suppression définitive par le propriétaire.

### 4.7 Alertes et prévention

- Vérification des traitements actifs et d’un médicament candidat facultatif.
- Règles disponibles : allergie/substance, doublon, noms ressemblants et interaction AINS + anticoagulant.
- Chaque alerte présente catégorie, gravité, titre, explication, action conseillée et médicaments concernés.
- Une absence d’alerte ne garantit jamais l’absence de risque.
- Rappels généraux : bon usage, diabète, hypertension, rein/foie, allergies et polymédication (au moins 5 traitements), avec liens Assurance Maladie quand disponibles.
- Le moteur de sécurité est un microservice sans données utilisateur persistées ; il reçoit le profil et les traitements nécessaires à une requête.

### 4.8 Démonstrateur ML

- Saisie : âge, nombre de médicaments, allergies, maladies chroniques, interactions à haut risque, atteinte rénale/hépatique.
- Retour : niveau `low`/`medium`/`high`, confiance et version du modèle.
- Les données sont synthétiques et le résultat est explicitement non clinique.

## 5. Exigences fonctionnelles

| Réf. | Exigence | Priorité |
| --- | --- | --- |
| EF-01 | Un utilisateur connecté peut analyser un texte d’au moins 10 caractères. | Haute |
| EF-02 | Le résultat expose, si détectables, produit, consignes, alertes, conservation, entités et métadonnées. | Haute |
| EF-03 | Texte `.txt`, image et caméra sont pris en charge avec consentement navigateur. | Haute |
| EF-04 | Une image passe par OCR puis NLP ; une image illisible ne bloque pas l’interface. | Haute |
| EF-05 | Une correspondance approximative tolère des variations orthographiques. | Haute |
| EF-06 | Le catalogue est recherché, filtré, comparable et protégé en écriture. | Haute |
| EF-07 | Le compte peut enregistrer et restituer son dossier de santé. | Haute |
| EF-08 | Une ordonnance est « à vérifier » et ne crée jamais seule un traitement actif. | Haute |
| EF-09 | Seul le propriétaire gère ses ordonnances et traitements. | Haute |
| EF-10 | Les alertes affichent leurs limites et demandent un avis professionnel. | Haute |
| EF-11 | La prévention ne formule ni diagnostic ni recommandation personnalisée. | Haute |
| EF-12 | Le risque ML affiche son caractère non clinique et échoue proprement sans modèle. | Moyenne |
| EF-13 | L’API expose documentation et endpoints de santé. | Moyenne |

## 6. Données et persistance

| Entité | Données principales | Accès |
| --- | --- | --- |
| `users` | nom, e-mail unique, hachage mot de passe, dates | propriétaire/API auth |
| `health_profiles` | données de santé déclarées et listes | propriétaire uniquement |
| `prescriptions` | texte source, origine, éléments extraits, date | propriétaire uniquement |
| `active_treatments` | traitement, posologie, dates, notes, statut, ordonnance liée | propriétaire uniquement |
| `medications` | identité produit, détails descriptifs, prix/statut/source | lecture API ; écriture par clé admin |

Les images ne sont pas modélisées comme fichiers persistants : elles sont transmises à l’analyse. Le texte des ordonnances et leurs extractions sont en revanche conservés et doivent être traités comme des données de santé.

## 7. Architecture technique

```text
React / Vite (navigateur)
  └── HTTP JSON (/api)
           │
           ▼
FastAPI principal
  ├── authentification, profils, ordonnances, traitements, catalogue
  ├── NLP, OCR.space, Groq Vision/LLM, rapprochement flou
  ├── SQLAlchemy ───────────────────────────────► PostgreSQL 16
  ├── client HTTP ──────────────────────────────► FastAPI Safety (port 8001)
  └── /metrics ─► Prometheus ─► Grafana

MLOps : Pandera, scikit-learn, MLflow, DVC, Prefect, Evidently
```

`VITE_API_BASE_URL` configure l’API frontend. En local, `start.sh` lance frontend, API et service de sécurité ; Docker Compose fournit PostgreSQL et, en option, MLflow, Prometheus, Grafana.

## 8. API principale

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| POST | `/api/auth/register`, `/api/auth/login` | Public | Inscription/connexion |
| GET | `/api/auth/me` | Bearer | Session courante |
| GET/PUT | `/api/profile` | Bearer | Dossier |
| POST/GET/DELETE | `/api/prescriptions/analyze`, `/api/prescriptions`, `/api/prescriptions/{id}` | Bearer | Ordonnances |
| GET/POST/PATCH/DELETE | `/api/active-treatments` et `/{id}` | Bearer | Traitements |
| POST | `/api/safety/check` | Bearer | Alertes |
| GET | `/api/prevention/advice` | Bearer | Prévention |
| POST | `/api/analyze`, `/api/analyze/file`, `/api/ocr`, `/api/recognize`, `/api/match-image` | Public API actuelle | Analyse |
| GET/POST/PUT/DELETE | `/api/medications` et `/{id}` | Écriture : session `admin` | Catalogue |
| POST | `/api/predict-risk` | Public | Démo ML |
| GET | `/api/samples`, `/api/health` | Public | Aide/état |

Documentation : Swagger `/docs`, ReDoc `/redoc`, métriques `/metrics`.

## 9. Exigences non fonctionnelles

### Ergonomie et performance

- Interface responsive sur navigateurs modernes desktop/mobile.
- États de chargement, étapes de traitement et erreurs actionnables.
- Une panne du LLM facultatif ne bloque pas l’analyse structurée disponible.
- Les alertes médicales et avertissements d’usage doivent être visibles et compréhensibles par un non-spécialiste.

### Sécurité et confidentialité : prérequis production

- Les mots de passe sont hachés PBKDF2-HMAC-SHA256 avec sel ; aucun mot de passe en clair.
- `AUTH_SECRET_KEY` doit être aléatoire, durable et stockée dans un gestionnaire de secrets ; la clé de secours locale est interdite en production.
- Définir `CORS_ORIGINS`, déployer HTTPS, protéger contre XSS, prévoir renouvellement/révocation de sessions et limitation de débit des routes sensibles.
- Conserver `DATABASE_URL`, clés OCR/Groq et clé admin hors Git, puis les révoquer en cas d’exposition.
- Mettre en place rétention, effacement de compte, sauvegarde/restauration chiffrée et journalisation sans données médicales.
- Avant ouverture au public : analyse d’impact RGPD, base légale, consentement, droits d’accès/effacement/export, sous-traitants et hébergement compatible données de santé.

### Exploitation et qualité

- Le client du service de sécurité limite l’appel à 5 secondes et répond 503 si le service est indisponible.
- `/api/health`, healthcheck du microservice et `/metrics` doivent être supervisés ; contrôler disponibilité, latence, erreurs externes et DB.
- Prometheus/Grafana, MLflow et les services Docker doivent être sécurisés avant exposition réseau.
- Tests présents : pipeline, matching, OCR/vision, imports et schéma ML. La CI exécute actuellement le test de schéma ML et le build frontend à chaque push/pull request.

## 10. Limites connues

- La base d’interactions est volontairement réduite à la règle AINS + anticoagulant ; elle ne couvre ni toutes les interactions ni ajustements de dose.
- Catalogue et contenu médical nécessitent validation et maintenance par des sources pharmaceutiques de référence.
- OCR/vision peuvent se tromper ; emballage et ordonnance originaux font foi.
- Le modèle ML est synthétique, pédagogique et impropre à l’évaluation médicale individuelle.
- L’authentification et la clé admin partagée sont adaptées à une démo locale, pas à elles seules à une production.
- FR/EN/ar n’est pas une localisation complète de tous les écrans.
- L’écran charge jusqu’à 1 000 fiches ; une pagination et un filtrage serveur enrichi sont nécessaires pour un très grand catalogue.

## 11. Critères de recette

1. Un utilisateur crée un compte, se reconnecte et modifie son dossier ; un autre compte n’accède pas à ses données.
2. Un texte exemple produit métadonnées et données détectables, même sans Groq.
3. Un `.txt` importe son contenu et respecte le seuil minimal.
4. Une image lisible affiche OCR + analyse ; une image illisible produit un message clair.
5. La caméra nécessite le consentement et peut être arrêtée/reprise.
6. Une faute réaliste de nom retourne une correspondance approchante explicitement non certaine.
7. Une ordonnance est enregistrée et marquée à vérifier ; aucun traitement ne devient actif sans action explicite.
8. Un utilisateur ajoute, arrête et supprime ses traitements sans voir ceux d’autrui.
9. Allergie déclarée ou doublon produit un signal ; l’absence de signal n’est jamais garantie de sécurité.
10. Les écritures catalogue échouent sans clé valide et réussissent avec elle.
11. `/api/health`, service Safety et `/metrics` répondent une fois les services démarrés.
12. Le modèle ML indisponible produit une erreur explicite ; entraîné, il renvoie niveau, confiance, version et avertissement.

## 12. Livrables

- Frontend React/Vite, API FastAPI et microservice Safety.
- Schéma PostgreSQL, catalogue initial et scripts d’import.
- `docker-compose.yml`, `start.sh`, dépendances et guide de démarrage.
- Documentation OpenAPI, tests, CI et configuration Prometheus/Grafana.
- Fichier `backend/.env` non versionné : `DATABASE_URL`, `AUTH_SECRET_KEY`, `SAFETY_SERVICE_URL`, `OCR_SPACE_API_KEY`, `GROQ_API_KEY`, `CORS_ORIGINS`.

## 13. Évolutions recommandées avant production

1. Valider le contenu médical et intégrer des référentiels médicaments/interactions maintenus sous gouvernance pharmaceutique.
2. Compléter la conformité données de santé : RGPD, hébergement, consentements, audit, chiffrement et politique de conservation.
3. Remplacer la clé admin partagée par rôles, traçabilité et éventuellement MFA.
4. Ajouter migrations Alembic, tests d’intégration PostgreSQL, E2E caméra/UI, scans de sécurité et charge.
5. Protéger les routes d’analyse afin de maîtriser coûts OCR/LLM et abus.
6. Finaliser internationalisation, accessibilité et pagination serveur.
7. Ajouter vérification e-mail, réinitialisation de mot de passe, révocation de sessions et suppression complète de compte.
