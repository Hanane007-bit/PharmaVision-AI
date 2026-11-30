Voici les technologies utilisées dans PharmaVision-AI :

- Frontend : React 19, JavaScript/JSX, Vite, HTML5 et CSS.
- Fonctionnalités navigateur : `fetch` pour appeler l’API, caméra via le navigateur pour scanner les boîtes de médicaments.
- Backend : Python 3, FastAPI et Uvicorn.
- API : API REST avec documentation interactive Swagger/OpenAPI sur `/docs`.
- Base de données : PostgreSQL 16.
- Accès base de données : SQLAlchemy (ORM) et Psycopg 3.
- Conteneurisation : Docker et Docker Compose.
- Validation des données API : Pydantic.
- Configuration : fichiers `.env` avec `python-dotenv`.
- OCR : OCR.space API pour extraire le texte depuis les images.
- IA / vision : API Groq, utilisée via le SDK Python OpenAI-compatible.
- Traitement du langage naturel : prétraitement de texte, extraction d’entités, analyse de dosage, détection d’avertissements, classification de sections et rapprochement flou (`difflib.SequenceMatcher`).
- Détection de langue : `langdetect`.
- Import de catalogue : CSV, JSON et Excel (`openpyxl`).
- Requêtes HTTP : `requests`.
- Tests : scripts de test Python pour l’API, l’OCR, la reconnaissance visuelle et le matching.

À noter : le projet n’utilise pas de modèle TensorFlow/PyTorch local ; l’OCR et l’analyse visuelle sont effectués via des services cloud.