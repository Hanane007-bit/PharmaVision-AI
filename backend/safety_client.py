"""HTTP boundary between the main API and the safety microservice."""

import os

import requests
from fastapi import HTTPException


SAFETY_SERVICE_URL = os.getenv("SAFETY_SERVICE_URL", "http://localhost:8001").rstrip("/")


def call_safety_service(path: str, payload: dict) -> dict:
    try:
        response = requests.post(f"{SAFETY_SERVICE_URL}{path}", json=payload, timeout=5)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        raise HTTPException(status_code=503, detail="Vérification impossible : le service de sécurité est indisponible ou sa réponse est invalide.")
