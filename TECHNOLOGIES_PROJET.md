# Technologies utilisées — PharmaVision-AI

Ce document indique les technologies effectivement présentes dans le projet, l'endroit où elles sont utilisées et leur rôle.

## Vue d'ensemble

```text
React + Vite (navigateur)
        │ /api
        ▼
FastAPI (backend principal : port 8000) ─── PostgreSQL (port 5433)
        │
        ├── OCR.space / Groq (services externes optionnels)
        ├── Safety service FastAPI (port 8001)
        └── Modèle Scikit-learn

MLflow · Prefect · DVC · Evidently : pipeline et suivi MLOps
Prometheus · Grafana : métriques et tableaux de bord
```

## Interface web

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| React 19 | `src/`, notamment `src/App.jsx` et `src/components/` | Construit l'interface : analyse de médicaments, catalogue, profil, ordonnances, traitements, alertes, prévention et démonstration ML. |
| JavaScript (ES modules / JSX) | Tous les fichiers `src/**/*.jsx` | Définit les composants, états, formulaires et appels HTTP vers l'API. |
| CSS | `src/App.css`, `src/index.css` | Définit l'apparence responsive de l'application. |
| Vite | `vite.config.js`, `package.json` | Serveur de développement et génération du build frontend. Le proxy Vite redirige `/api` vers le backend local sur le port 8000. |
| ESLint | `eslint.config.js`, `package.json` | Vérifie la qualité du JavaScript/JSX. |

Commandes associées : `npm run dev`, `npm run build`, `npm run lint`.

## Backend principal

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| Python | `backend/` | Langage du backend et des traitements NLP/ML. |
| FastAPI | `backend/main.py`, `backend/api/routes.py` | Expose l'API REST : analyse, OCR, catalogue, profils, ordonnances, alertes et prédiction ML. Documentation interactive : `/docs`. |
| Uvicorn | `start.sh`, `backend/requirements.txt` | Serveur ASGI qui lance FastAPI sur le port 8000. |
| Pydantic | `backend/api/models.py` | Valide les corps des requêtes et structure les réponses de l'API. |
| python-dotenv | `backend/main.py`, fichiers `backend/.env` | Charge les variables d'environnement (base de données, clés OCR.space et Groq, secrets). |
| python-multipart | `backend/requirements.txt` | Prise en charge des requêtes multipart, notamment les fichiers image. |
| Requests | `backend/safety_client.py`, `backend/nlp/ocr_processor.py` | Appels HTTP vers le microservice de sécurité et OCR.space. |
| OpenAI SDK compatible | `backend/nlp/llm_analyzer.py`, `backend/nlp/vision_analyzer.py` | Client utilisé avec l'API compatible OpenAI de Groq. |
| openpyxl | `backend/scripts/import_medications.py`, routes d'import | Lit les catalogues de médicaments au format XLSX. |
| Pytest | `backend/tests/`, `backend/test_*.py` | Tests automatisés du backend, NLP et pipeline ML.|

## Base de données, comptes et sécurité applicative

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| PostgreSQL 16 | `docker-compose.yml` (service `db`) | Stocke le catalogue, les comptes, profils de santé, ordonnances et traitements actifs. Accessible localement via le port 5433. |
| SQLAlchemy | `backend/database.py`, `backend/api/routes.py` | ORM : décrit les tables Python et effectue les requêtes PostgreSQL. |
| Psycopg | `backend/requirements.txt`, `DATABASE_URL` | Pilote PostgreSQL utilisé par SQLAlchemy. |
| Hachage PBKDF2 et sessions signées | `backend/auth.py` | Protège les mots de passe et crée les jetons de session pour les espaces utilisateurs. |

## OCR, IA et traitement de texte

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| OCR.space | `backend/nlp/ocr_processor.py` | Extrait le texte depuis une photo d'emballage ou d'ordonnance. Requiert `OCR_SPACE_API_KEY`. |
| Groq | `backend/nlp/llm_analyzer.py`, `backend/nlp/vision_analyzer.py` | Analyse sémantique de texte et reconnaissance visuelle optionnelle. Requiert `GROQ_API_KEY`. |
| langdetect | `backend/nlp/preprocessing.py` | Détecte la langue du texte avant son traitement. |
| NLP à base de règles | `backend/nlp/` : `entity_extractor.py`, `dosage_parser.py`, `warning_detector.py`, `section_classifier.py` | Extrait médicaments, dosages, avertissements et sections d'un texte. |
| Rapprochement de médicaments | `backend/nlp/medical_matcher.py` | Cherche un médicament correspondant dans le catalogue, même en cas d'erreur OCR ou de faute. |

## Microservice de sécurité

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| FastAPI séparé | `services/safety-service/app/main.py` | Microservice exposé sur le port 8001 avec `/health` et une API de contrôle. |
| Moteur de règles | `services/safety-service/app/engine.py` | Détecte allergies, doublons de substance active, confusions de nom et interactions de la base de règles disponible. |
| Client HTTP backend | `backend/safety_client.py` | Le backend principal appelle le microservice via `SAFETY_SERVICE_URL`. |
| Dockerfile | `services/safety-service/Dockerfile` | Permet de construire et lancer ce microservice dans Docker. |

## Machine learning et MLOps

> Le modèle actuel est une démonstration pédagogique entraînée sur des données synthétiques. Il ne fournit pas une évaluation médicale réelle.

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| Pandas | `backend/ml/train.py`, `backend/ml/flow.py`, `backend/ml/monitor.py` | Charge et prépare le fichier CSV du modèle. |
| Pandera | `backend/ml/schema.py` | Vérifie le contrat des données : colonnes, types, valeurs autorisées et bornes. |
| Scikit-learn | `backend/ml/train.py` | Entraîne une régression logistique qui classe les exemples synthétiques en `low`, `medium` ou `high`. Utilise `Pipeline`, `StandardScaler`, `train_test_split`, accuracy et F1. |
| Joblib | `backend/ml/train.py`, `backend/ml/predictor.py` | Enregistre puis recharge le modèle dans `backend/ml/artifacts/risk_model.joblib`. |
| FastAPI — endpoint ML | `backend/api/routes.py` (`POST /predict-risk`) | Rend le modèle accessible à l'interface web. |
| Interface ML React | `src/components/RiskPrediction.jsx` | Formulaire de démonstration qui appelle `/api/predict-risk` et affiche la classe prédite. |
| Prefect | `backend/ml/flow.py` | Orchestre les tâches : validation du dataset puis entraînement du modèle. Commande : `cd backend && venv/bin/python -m ml.flow`. |
| MLflow | `backend/ml/train.py`, service `mlflow` dans `docker-compose.yml` | Conserve les expériences : paramètres, métriques, modèle et versions. Interface : `http://localhost:5000`. |
| DVC | `dvc.yaml` | Déclare un pipeline reproductible pour l'entraînement et ses dépendances/sorties. Commande : `dvc repro`. |
| Evidently | `backend/ml/monitor.py` | Génère un rapport HTML de dérive entre le dataset d'entraînement et un nouveau lot de données. |

Fichiers ML importants :

- Données de démonstration : `backend/ml/data/medication_risk.csv`
- Entraînement : `backend/ml/train.py`
- Prédiction : `backend/ml/predictor.py`
- Artefacts générés : `backend/ml/artifacts/`
- Suivi de dérive : `backend/ml/monitor.py`

## Supervision et conteneurs

| Technologie | Emplacement | Fonctionnalité dans le projet |
| --- | --- | --- |
| Docker Compose | `docker-compose.yml` | Démarre PostgreSQL, MLflow, Prometheus, Grafana et, si souhaité, le microservice de sécurité. |
| Docker | `services/safety-service/Dockerfile` | Conteneurise le microservice de sécurité. |
| Prometheus | `monitoring/prometheus.yml`, `docker-compose.yml` | Collecte les métriques du backend sur `/metrics`. |
| prometheus-fastapi-instrumentator | `backend/main.py` | Expose les métriques FastAPI au format Prometheus sur le port 8000. |
| Grafana | `monitoring/grafana/`, `docker-compose.yml` | Visualise les métriques Prometheus avec un tableau de bord provisionné. Interface : `http://localhost:3000`. |

## Fichiers de démarrage et configuration

| Fichier | Rôle |
| --- | --- |
| `start.sh` | Lance le frontend Vite, le backend FastAPI et le microservice de sécurité en local. |
| `docker-compose.yml` | Définit les services Docker et leurs ports. |
| `backend/.env` | Variables locales du backend : base PostgreSQL, clés externes et secrets. À ne pas versionner avec de vraies clés. |
| `package.json` | Dépendances et scripts frontend Node.js. |
| `backend/requirements.txt` | Dépendances Python du backend et MLOps. |

## Ports utiles

| Service | Port / adresse |
| --- | --- |
| Interface React | `http://localhost:5173` |
| Backend FastAPI et Swagger | `http://localhost:8000` et `http://localhost:8000/docs` |
| Microservice de sécurité | `http://localhost:8001` et `http://localhost:8001/docs` |
| PostgreSQL | `localhost:5433` |
| MLflow | `http://localhost:5000` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3000` |
