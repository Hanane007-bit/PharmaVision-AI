# PharmaVision-AI

PharmaVision-AI est une application web qui aide à lire et analyser les emballages de médicaments. Elle peut analyser du texte saisi, une image importée ou une image prise avec la caméra.

> Les résultats sont fournis à titre informatif. Ils ne remplacent jamais l’avis d’un médecin ou d’un pharmacien.

## Fonctionnalités

- Saisie et analyse de texte provenant d’un emballage ou d’une notice.
- Import d’une image d’emballage.
- Utilisation de la caméra avec détection automatique du texte visible.
- Extraction du texte des images avec **OCR.space**.
- Reconnaissance visuelle optionnelle avec l’IA **Groq**.
- Nettoyage des erreurs OCR courantes et prise en charge du français et de l’arabe.
- Recherche approximative d’un médicament, même si son nom contient des fautes ou est incomplet.
- Extraction d’informations : nom, substance active, dosage, forme, indications et conservation.
- Analyse de la posologie : quantité, fréquence et durée lorsque ces informations sont présentes.
- Détection et classement des avertissements par niveau de gravité.
- Affichage des entités détectées et des étapes de traitement.
- Catalogue de médicaments stocké dans PostgreSQL : consultation, recherche, ajout, modification et suppression.
- Import d’un catalogue de médicaments au format JSON, CSV ou XLSX.
- Textes d’exemple pour tester rapidement l’analyse.
- Documentation interactive de l’API avec Swagger.

## Technologies

| Partie | Technologies |
| --- | --- |
| Interface | React 19, Vite, JavaScript, CSS |
| API | Python, FastAPI, Uvicorn, Pydantic |
| Base de données | PostgreSQL 16, SQLAlchemy, Psycopg |
| IA et OCR | Groq, OCR.space, SDK OpenAI-compatible |
| Traitement de texte | Python, `langdetect`, règles NLP et rapprochement flou |
| MLOps | Pandas, scikit-learn, Pandera, MLflow, DVC, Prefect, Evidently |
| Qualité et supervision | pytest, GitHub Actions, Prometheus, Grafana |
| Outils | Docker Compose, npm, pip |

## Prérequis

- Node.js 18 ou plus récent
- Python 3.10 ou plus récent
- Docker Desktop
- Une clé OCR.space pour analyser les images
- Une clé Groq pour la reconnaissance visuelle et l’analyse sémantique

## Installation

### Démarrer l’application avec Docker

Après avoir démarré Docker Desktop, lancez depuis le dossier du projet :

```bash
docker compose up -d --build db safety-service api frontend
```

Ouvrez ensuite <http://localhost:8080>. L’API est aussi disponible sur
<http://localhost:18000/docs>. Le frontend, l’API, le service de sécurité et
PostgreSQL fonctionnent dans des conteneurs séparés ; la base conserve ses
données dans le volume Docker `medcover_postgres_data`.

Le fichier `backend/.env`, s’il existe, est lu au démarrage de l’API pour les
clés externes et le secret de session, sans être intégré aux images. Les
adresses PostgreSQL et du service de sécurité sont adaptées automatiquement au
réseau Docker. Sans clés externes, les fonctions de lecture d’image ou d’IA
qui en dépendent peuvent être indisponibles. Le modèle MLOps local, lorsqu’il
existe dans `backend/ml/artifacts`, est accessible en lecture seule ; son
entraînement utilise toujours l’environnement Python de développement.

Les ports Docker sont limités à la machine locale. Cette configuration utilise
des identifiants de base de données de développement et ne convient pas à un
déploiement public ou à de vraies données de santé sans sécurisation et
validation complémentaires. Un conteneur PostgreSQL créé avant cette
configuration peut encore utiliser son ancien port sur toutes les interfaces :
vérifiez `docker compose ps`. La nouvelle restriction de port ne s’applique à
un conteneur existant qu’après sa recréation ; celle-ci interrompt temporairement
les connexions à la base. Ne supprimez pas le volume de données.

Pour arrêter ces services sans supprimer les données (la base est aussi
partagée avec l’éventuelle application lancée hors Docker) :

```bash
docker compose stop frontend api safety-service db
```

### Installation sans conteneur pour le frontend et l’API

Depuis le dossier du projet :

```bash
npm install
python3 -m venv backend/venv
backend/venv/bin/pip install -r backend/requirements.txt
```

## Pipeline MLOps

Le projet contient un modèle de référence **pédagogique** qui classe un niveau
de risque (`low`, `medium`, `high`) à partir de variables synthétiques. Il ne
remplace pas les alertes existantes, un pharmacien ou un médecin ; il sert à
démontrer un cycle MLOps complet.

```bash
# Valider les données avec Pandera, entraîner scikit-learn et enregistrer l'expérience dans MLflow
cd backend
python -m ml.train

# Ou exécuter le flux Prefect (validation puis entraînement)
python -m ml.flow

# Lancer les tests automatisés
PYTHONPATH=. pytest tests/test_ml_schema.py
```

Après l'entraînement, l'API expose `POST /api/predict-risk` aux administrateurs.
Elle priorise de façon pédagogique des alertes à faire vérifier, avec les facteurs
pris en compte. Elle ne prédit pas de maladie et ne doit jamais guider une décision
thérapeutique.

Le dataset d'exemple est dans `backend/ml/data/medication_risk.csv`. DVC décrit
la reproductibilité de l'entraînement dans `dvc.yaml` : `dvc repro` relance la
production de l'artefact. Les artefacts générés ne sont pas versionnés par Git.
Par défaut MLflow utilise une base SQLite locale ; définissez
`MLFLOW_TRACKING_URI=http://localhost:5001` pour enregistrer les expériences
dans le serveur MLflow Docker.

Pour suivre les expériences, les métriques et l'API locale :

```bash
docker compose up -d mlflow prometheus grafana
```

- MLflow : http://localhost:5001
- Prometheus : http://localhost:9090
- Grafana : http://localhost:3000 (identifiants par défaut : `admin` / `admin`)
- Métriques FastAPI : http://localhost:8000/metrics

Prometheus collecte les métriques auprès de l’API Docker à l’adresse interne
`api:8000`. Démarrez donc aussi le service `api`. Si vous exécutez l’API hors
Docker, adaptez la cible dans `monitoring/prometheus.yml` à son adresse accessible
depuis le conteneur Prometheus.

Pour analyser une dérive de données avec Evidently :

```bash
cd backend
python -m ml.monitor chemin/vers/nouveau_lot.csv
```

GitHub Actions exécute le test du contrat Pandera et le build du frontend à
chaque `push` et `pull request`, dans `.github/workflows/ci.yml`.

Créez ensuite le fichier `backend/.env` :

```env
# Base de données
DATABASE_URL=postgresql+psycopg://medcover:medcover@localhost:5433/medcover

# Obligatoire en production : clé aléatoire longue qui signe les sessions utilisateur.
# Exemple : openssl rand -hex 32
AUTH_SECRET_KEY=choisissez-une-cle-aleatoire-longue

# Adresse du microservice de sécurité (valeur locale par défaut)
SAFETY_SERVICE_URL=http://localhost:8001

# Services externes
OCR_SPACE_API_KEY=votre_cle_ocr_space
GROQ_API_KEY=votre_cle_groq

# Facultatif : modèles Groq à utiliser
GROQ_VISION_MODEL=qwen/qwen3.8-27b
GROQ_TEXT_MODEL=openai/gpt-oss-20b
```

## Démarrer l’application

1. Lancez PostgreSQL :

   ```bash
   docker compose up -d db
   ```

   Si le conteneur existe déjà mais est arrêté :

   ```bash
   docker start medcover-postgres
   ```

2. Lancez le frontend et le backend :

   ```bash
   ./start.sh
   ```

3. Ouvrez l’application :

   - Interface : http://localhost:5173
   - API : http://localhost:8000
   - Documentation API : http://localhost:8000/docs

`Ctrl + C` arrête le frontend et le backend. Pour arrêter aussi PostgreSQL :

```bash
docker stop medcover-postgres
```

`./start.sh` lance aussi le microservice de sécurité sur le port `8001`. Pour
le lancer seul avec Docker (par exemple en test d’intégration), utilisez :

```bash
docker compose up -d safety-service
```

## Utilisation

### Analyser du texte

Choisissez le mode texte, collez le texte de l’emballage puis lancez l’analyse. L’application extrait les informations importantes et cherche le médicament dans le catalogue.

### Analyser une image ou utiliser la caméra

Choisissez le mode caméra, autorisez l’accès à la caméra puis prenez une photo, ou importez une image. L’OCR lit le texte ; la reconnaissance visuelle peut enrichir le résultat si Groq est configuré.

### Gérer le catalogue

Le catalogue est automatiquement initialisé depuis `backend/data/medications.json` lorsque la table PostgreSQL est vide. L’interface permet de rechercher les médicaments. Les opérations d’ajout, modification et suppression demandent un compte ayant le rôle `admin`.

Après avoir créé le premier compte, un opérateur de confiance peut le promouvoir avec :

```bash
backend/venv/bin/python backend/scripts/promote_admin.py admin@exemple.ma
```

## API principale

| Méthode | Route | Rôle |
| --- | --- | --- |
| POST | `/api/analyze` | Analyse du texte d’un emballage |
| POST | `/api/analyze/file` | Analyse d’un fichier image |
| POST | `/api/ocr` | Extraction OCR depuis une image |
| POST | `/api/recognize` | Reconnaissance d’un médicament depuis une image |
| POST | `/api/predict-risk` | Priorisation pédagogique d’alertes à vérifier — administrateur |
| POST | `/api/match-image` | Recherche par image de référence |
| GET | `/api/medications` | Liste et recherche dans le catalogue |
| POST / PUT / DELETE | `/api/medications` | Gestion sécurisée du catalogue |
| GET | `/api/samples` | Textes d’exemple |
| GET | `/api/health` | État de l’API |

### Comptes et dossier de santé

L’interface **Mon dossier** permet de créer un compte puis d’enregistrer les
informations de santé déclarées par l’utilisateur (allergies, antécédents,
maladies chroniques, traitements, poids, etc.). Les mots de passe sont stockés
sous forme de hachage PBKDF2 ; les routes du profil demandent une session
utilisateur. Ces données serviront uniquement aux futures alertes de sécurité
et ne constituent pas un diagnostic médical.

### Ordonnances

Dans **Ordonnances**, un utilisateur connecté peut coller le texte d’une
ordonnance ou importer une image JPG, PNG ou WEBP. Si OCR.space est configuré,
l’image est transcrite puis les médicaments et posologies candidates sont
extraits et sauvegardés dans son dossier. La lecture est volontairement marquée
« à vérifier » : elle ne remplace jamais l’ordonnance originale ni la
validation d’un pharmacien. L’import de PDF n’est pas encore pris en charge.

### Traitements actifs

L’onglet **Traitements** est la liste de médicaments actuellement pris par
l’utilisateur. Un traitement peut être saisi manuellement ou prérempli depuis
une ordonnance importée, puis doit être confirmé par l’utilisateur. Il peut
être arrêté ou supprimé à tout moment. Les ordonnances importées ne sont jamais
ajoutées automatiquement à cette liste.

### Alertes de sécurité

L’onglet **Alertes** vérifie les allergies déclarées, les doublons de substance
active, les noms de médicaments proches et une base initiale très limitée de
règles d’interaction. Le résultat est un signal à faire vérifier, jamais une
autorisation de prendre, d’arrêter ou de modifier un traitement. Avant une mise
en production, la base d’interactions doit être remplacée par une source
clinique maintenue et validée par un pharmacien.

Le moteur est exposé séparément par le microservice `safety-service` sur le
port `8001`. Il ne possède pas de données utilisateur : le backend principal
lui transmet uniquement le profil et les traitements nécessaires au contrôle.

### Conseils de prévention

L’onglet **Prévention** propose des rappels généraux à partir du dossier
déclaré : bon usage des médicaments, suivi du diabète ou de l’hypertension,
vigilance rénale/hépatique, allergies et revue des traitements multiples. Il
ne réalise aucune prédiction de maladie et n’est ni un diagnostic ni une
recommandation médicale personnalisée.

La liste complète, les paramètres et les exemples de requêtes sont disponibles sur http://localhost:8000/docs.

## Importer des médicaments

L’import accepte les fichiers JSON, CSV et XLSX. Commencez par un aperçu sans modification :

```bash
backend/venv/bin/python backend/scripts/import_medications.py /chemin/catalogue.json --dry-run
```

Puis importez les données :

```bash
backend/venv/bin/python backend/scripts/import_medications.py /chemin/catalogue.json
```

Utilisez seulement des sources médicales fiables et vérifiez les informations sensibles, notamment la posologie et les avertissements.

## Dépannage rapide

| Problème | Solution |
| --- | --- |
| La base ne démarre pas | Ouvrez Docker Desktop puis exécutez `docker compose up -d db`. |
| L’OCR est indisponible | Vérifiez `OCR_SPACE_API_KEY` dans `backend/.env`. |
| La vision IA est indisponible | Vérifiez `GROQ_API_KEY` dans `backend/.env`. |
| Un port est déjà utilisé | Arrêtez le serveur qui utilise le port 8000 ou 5173, puis relancez `./start.sh`. |
| `venv` ne fonctionne plus après avoir déplacé le projet | Recréez-le avec les commandes de la section Installation. |

## Licence

Projet à usage éducatif et informatif.
