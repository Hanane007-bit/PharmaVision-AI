# Cahier des charges — PharmaVision-AI

**Version :** 1.0  
**Type de projet :** application web d’analyse d’emballages de médicaments  
**Public visé :** patients, pharmaciens, étudiants et professionnels de santé, à titre d’aide à la lecture et à l’exploration d’informations.

## 1. Contexte et problématique

Les informations présentes sur les boîtes et notices de médicaments sont parfois difficiles à lire, incomplètes après une photographie ou rédigées dans plusieurs langues. PharmaVision-AI a pour objectif de faciliter leur lecture par une application capable de recevoir du texte ou une image d’emballage, d’en extraire les informations utiles et de les présenter de manière structurée.

L’application ne constitue pas un dispositif de diagnostic ni un outil de prescription. Les résultats doivent être considérés comme une aide informative et ne remplacent jamais l’avis d’un médecin ou d’un pharmacien.

## 2. Objectifs

### Objectif général

Concevoir une plateforme web qui reconnaît et analyse les informations figurant sur un emballage pharmaceutique afin de restituer une synthèse claire : produit identifié, substance active, dosage, indications, consignes, avertissements et conditions de conservation.

### Objectifs spécifiques

- Permettre l’analyse d’un texte saisi ou collé par l’utilisateur.
- Permettre la prise ou l’importation d’une image via la caméra.
- Extraire le texte de l’image grâce à l’OCR.
- Reconnaître un médicament même en présence de fautes d’OCR ou de frappe grâce au rapprochement flou (*fuzzy matching*).
- Détecter les entités médicales et les sections significatives du texte.
- Extraire et hiérarchiser les informations de posologie et de sécurité.
- Administrer un catalogue de médicaments persistant dans une base PostgreSQL.
- Fournir une expérience utilisateur responsive, compréhensible et en français.

## 3. Périmètre fonctionnel

### 3.1 Analyse textuelle

L’utilisateur saisit ou colle le texte d’un emballage ou d’une notice. Le système :

1. nettoie et normalise le texte ;
2. détecte les langues et les éléments pertinents ;
3. extrait les entités médicales ;
4. identifie les sections (posologie, indications, contre-indications, conservation, etc.) ;
5. analyse les instructions de dosage et les avertissements ;
6. recherche le médicament le plus proche dans le catalogue ;
7. renvoie un résultat structuré et lisible.

### 3.2 Analyse d’image et OCR

L’utilisateur peut capturer une image d’un emballage depuis la caméra. L’application transmet l’image à un service OCR, récupère le texte reconnu puis lance le même pipeline d’analyse que pour le mode texte.

La caméra prévoit une logique d’auto-capture lorsqu’un produit est détecté. En cas d’échec OCR, l’interface doit afficher un message explicite et inviter l’utilisateur à améliorer la photo ou saisir le texte manuellement.

### 3.3 Reconnaissance visuelle

Le système propose une reconnaissance visuelle d’un produit à partir de son image. Cette fonction s’appuie sur un modèle vision hébergé, lorsque sa clé de service est configurée. La réponse affiche le produit reconnu, son niveau de confiance et les informations disponibles.

### 3.4 Restitution des résultats

L’interface présente notamment :

- le médicament ou la correspondance la plus probable ;
- le nom commercial, la substance active, le dosage et la forme ;
- les indications ou finalités détectées ;
- les instructions de prise ;
- les avertissements avec leur niveau de gravité ;
- les informations de stockage ;
- les entités mises en évidence dans le texte ;
- les étapes de traitement et l’état de l’analyse.

Les niveaux de risque doivent être visibles et compréhensibles : critique, élevé, moyen et faible.

### 3.5 Catalogue de médicaments

Une page « Catalogue » permet de consulter et rechercher les médicaments par nom, marque ou substance active. Les données initiales sont importées une seule fois depuis un fichier JSON au démarrage de la base vide.

Les opérations de création, modification et suppression sont réservées à un administrateur et nécessitent une clé envoyée dans l’en-tête HTTP `X-Admin-Key`.

## 4. Exigences fonctionnelles

| Référence | Exigence | Priorité |
|---|---|---|
| EF-01 | L’utilisateur peut analyser un texte libre relatif à un médicament. | Haute |
| EF-02 | L’utilisateur peut utiliser la caméra pour fournir une image. | Haute |
| EF-03 | Le système extrait le texte d’une image et lance l’analyse NLP. | Haute |
| EF-04 | Le système reconnaît les noms de médicaments malgré des variations orthographiques courantes. | Haute |
| EF-05 | Le système restitue les entités, sections, dosages, alertes et stockage sous forme structurée. | Haute |
| EF-06 | Le système propose des textes d’exemple pour les démonstrations. | Moyenne |
| EF-07 | Le système permet la consultation et la recherche du catalogue. | Haute |
| EF-08 | Les écritures dans le catalogue sont protégées par une clé d’administration. | Haute |
| EF-09 | L’utilisateur peut consulter la documentation interactive de l’API. | Moyenne |
| EF-10 | L’interface informe clairement l’utilisateur en cas d’erreur réseau, OCR ou reconnaissance. | Haute |

## 5. Exigences non fonctionnelles

### Performance et disponibilité

- L’interface doit rester réactive pendant les appels API et afficher une progression.
- Les traitements dépendant de services externes (OCR et vision) doivent retourner une erreur gérée en cas d’indisponibilité.
- L’API fournit un point de contrôle `GET /api/health`.

### Compatibilité et ergonomie

- Application utilisable depuis un navigateur moderne sur ordinateur et mobile.
- Interface en français ; prise en charge attendue de textes français et arabes.
- Utilisation de la caméra soumise à l’autorisation explicite du navigateur.

### Sécurité et confidentialité

- Les clés d’API et identifiants de base de données sont stockés dans un fichier `.env` non versionné.
- Les origines autorisées par CORS sont configurables avec `CORS_ORIGINS`.
- Les endpoints de modification du catalogue exigent `ADMIN_API_KEY`.
- Les données d’image et de texte ne doivent pas être conservées inutilement.
- L’application doit afficher une mention indiquant que les résultats ne remplacent pas un professionnel de santé.

> **Point de vigilance :** les secrets éventuellement présents dans un fichier d’exemple ou déjà exposés doivent être immédiatement révoqués puis remplacés par de nouvelles clés. Aucun secret réel ne doit être déposé dans Git.

## 6. Architecture technique

```text
Navigateur (React/Vite)
        │ HTTP / JSON
        ▼
API FastAPI (Python)
        ├── Pipeline NLP : nettoyage, entités, sections, dosage, alertes
        ├── OCR : OCR.space
        ├── Vision / analyse sémantique optionnelle : API compatible OpenAI/Groq
        └── SQLAlchemy
                │
                ▼
         PostgreSQL (catalogue médicaments)
```

En développement, Vite redirige les requêtes `/api` vers `http://localhost:8000`. PostgreSQL est fourni dans un conteneur Docker sur le port `5432`.

## 7. Outils, technologies et rôles

| Domaine | Outil / technologie | Rôle dans le projet |
|---|---|---|
| Frontend | React 19 | Construction de l’interface interactive par composants. |
| Build frontend | Vite 7 | Serveur de développement, compilation et proxy API. |
| Qualité frontend | ESLint | Vérification statique du code JavaScript/JSX. |
| Backend | Python 3.10+ | Langage des services d’analyse. |
| API REST | FastAPI | Routes HTTP, validation, documentation Swagger/ReDoc. |
| Serveur ASGI | Uvicorn | Exécution du backend FastAPI. |
| Validation | Pydantic | Validation et sérialisation des requêtes/réponses. |
| NLP | langdetect et modules Python internes | Détection de langue, nettoyage, extraction d’entités, classification et analyse de texte. |
| OCR | OCR.space via `ocrspace` / `requests` | Extraction de texte depuis une image d’emballage. |
| IA optionnelle | API compatible OpenAI, configurée pour Groq | Analyse sémantique et reconnaissance visuelle cloud. |
| Base de données | PostgreSQL 16 | Stockage persistant du catalogue des médicaments. |
| ORM | SQLAlchemy | Modèles, sessions, requêtes et initialisation du schéma. |
| Pilote PostgreSQL | psycopg | Connexion Python à PostgreSQL. |
| Conteneurisation | Docker Compose | Démarrage reproductible du service PostgreSQL. |
| Configuration | python-dotenv | Chargement des variables d’environnement depuis `backend/.env`. |
| Import/export | openpyxl | Support des données tabulaires Excel si utilisé par les scripts d’import. |
| Gestion des dépendances | pip et npm | Installation des paquets Python et JavaScript. |

## 8. API à fournir

| Méthode | Route | Fonction |
|---|---|---|
| POST | `/api/analyze` | Analyse un texte médical. |
| POST | `/api/analyze/file` | Analyse un fichier transmis. |
| POST | `/api/ocr` | Extrait le texte d’une image puis l’analyse. |
| POST | `/api/recognize` | Lance la reconnaissance visuelle d’un produit. |
| POST | `/api/match-image` | Compare une image aux références disponibles. |
| GET | `/api/medications` | Liste ou recherche les médicaments. |
| GET | `/api/medications/{id}` | Récupère une fiche médicament. |
| POST | `/api/medications` | Ajoute une fiche (administrateur). |
| PUT | `/api/medications/{id}` | Met à jour une fiche (administrateur). |
| DELETE | `/api/medications/{id}` | Supprime une fiche (administrateur). |
| GET | `/api/samples` | Liste les exemples disponibles. |
| GET | `/api/samples/{id}` | Récupère un exemple. |
| GET | `/api/health` | Vérifie l’état du service. |

La documentation interactive est disponible sur `/docs` et la documentation ReDoc sur `/redoc` lorsque le backend est démarré.

## 9. Données et modèle de persistance

La table principale `medications` comprend au minimum : identifiant, nom, marque, principe actif, dosage, forme, catégorie, description, mots-clés, informations détaillées et dates de création/mise à jour.

Le chargement initial provient de `backend/data/medications.json`. L’import n’est réalisé que si le catalogue PostgreSQL est vide, afin de préserver les modifications ultérieures effectuées par un administrateur.

## 10. Installation et exploitation

### Prérequis

- Python 3.10 ou supérieur ;
- Node.js 18 ou supérieur et npm ;
- Docker Desktop ;
- une clé OCR.space pour les fonctions OCR ;
- une clé Groq/API compatible OpenAI pour les fonctions IA optionnelles ;
- le modèle spaCy français si les modules NLP concernés l’exigent.

### Variables d’environnement

Créer `backend/.env` à partir du modèle et définir au minimum :

```env
DATABASE_URL=postgresql+psycopg://medcover:medcover@localhost:5432/medcover
ADMIN_API_KEY=une-cle-longue-et-aleatoire
CORS_ORIGINS=http://localhost:5173
GROQ_API_KEY=votre-cle
OCR_SPACE_API_KEY=votre-cle
```

### Démarrage local

```bash
docker compose up -d db
./start.sh
```

Le frontend est ensuite accessible sur `http://localhost:5173`, le backend sur `http://localhost:8000` et Swagger sur `http://localhost:8000/docs`.

## 11. Critères de recette

Le projet est considéré conforme lorsque les scénarios suivants réussissent :

1. PostgreSQL démarre et devient joignable avant le lancement du backend.
2. L’API répond positivement à `/api/health`.
3. Une analyse de texte d’exemple retourne au moins les métadonnées, les entités et le résultat de rapprochement éventuel.
4. Une photographie lisible déclenche un traitement OCR et affiche le texte extrait ou une erreur compréhensible.
5. Une variation orthographique d’un médicament connu retourne la meilleure correspondance avec un score de confiance.
6. La recherche catalogue filtre les résultats par nom, marque ou principe actif.
7. Sans clé administrateur valide, les opérations d’écriture renvoient un refus ; avec une clé valide, elles sont exécutées.
8. L’interface affiche un état de chargement et une erreur claire lorsque le backend ou un service externe est indisponible.

## 12. Livrables attendus

- Code source frontend et backend ;
- fichier `docker-compose.yml` pour PostgreSQL ;
- scripts de démarrage et d’import ;
- fichier d’exemple des variables d’environnement, sans secrets réels ;
- jeu de données initial de médicaments ;
- documentation API FastAPI ;
- présent cahier des charges ;
- rapport de tests et captures d’écran pour la soutenance.

## 13. Limites et évolutions possibles

- Ajouter une authentification utilisateur et des rôles administrateur.
- Mettre en place des migrations de base de données (par exemple Alembic).
- Ajouter des tests unitaires, d’intégration et end-to-end automatisés.
- Journaliser les erreurs et mettre en place une supervision de production.
- Améliorer la précision sur les médicaments multilingues et ajouter une validation par un pharmacien.
- Déployer l’application avec HTTPS, gestion centralisée des secrets et stockage objet sécurisé des images si leur conservation devient nécessaire.
- Intégrer une base médicamenteuse officielle et maintenir les données selon une procédure de validation médicale.
