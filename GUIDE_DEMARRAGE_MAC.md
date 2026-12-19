# Démarrage de PharmaVision-AI sur macOS

Ce guide est prévu pour lancer le projet cloné sur un Mac. Les clés OCR.space
et Groq sont optionnelles : sans elles, l'application, le catalogue, la base de
données, le microservice de sécurité et le pipeline ML fonctionnent, mais pas
l'OCR cloud ni l'analyse IA cloud.

## Prérequis

Installez et ouvrez **Docker Desktop**. Vérifiez aussi Node.js et Python :

```bash
node --version
python3 --version
docker --version
```

Si Node.js ou Python 3.11+ manque et que Homebrew est installé :

```bash
brew install node python@3.11
```

## Installation et démarrage

Remplacez l'URL par celle du dépôt GitHub :

```bash
git clone URL_DU_DEPOT
cd PharmaVision-AI
cp backend/.env.example backend/.env
cp .env.example .env
npm install
python3 -m venv backend/venv
backend/venv/bin/pip install -r backend/requirements.txt
docker compose up -d db prometheus grafana mlflow
./start.sh
```

Laissez ce dernier terminal ouvert : il exécute le frontend React, l'API
FastAPI et le microservice de sécurité.

## Adresses à ouvrir

| Service | Adresse |
| --- | --- |
| Application | http://localhost:5173 |
| Documentation FastAPI | http://localhost:8000/docs |
| Microservice sécurité | http://localhost:8001/health |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (`admin` / `admin`) |
| MLflow | http://localhost:5000 |

## Démonstration MLflow

Dans un **second terminal**, à la racine du projet :

```bash
cd backend
MLFLOW_TRACKING_URI=http://localhost:5000 venv/bin/python -m ml.train
```

Actualisez ensuite MLflow et ouvrez l'expérience `pharmavision-risk-baseline`,
puis **Training runs**.

## Commandes utiles

Vérifier l'état des conteneurs :

```bash
docker compose ps
```

Relancer les conteneurs de données et supervision :

```bash
docker compose up -d db prometheus grafana mlflow
```

Arrêter l'application locale : `Ctrl+C` dans le terminal de `./start.sh`.

Arrêter les conteneurs Docker sans supprimer les données :

```bash
docker compose down
```

## Si le port 5000 est déjà occupé

Lancez MLflow sur le port 5001 :

```bash
docker compose run -d --name pharmavision-mlflow-alt -p 5001:5000 mlflow
```

Utilisez alors `http://localhost:5001` et adaptez la commande d'entraînement :

```bash
cd backend
MLFLOW_TRACKING_URI=http://localhost:5001 venv/bin/python -m ml.train
```
