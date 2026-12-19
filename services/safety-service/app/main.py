from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .engine import allergy_alerts, duplicate_and_confusion_alerts, interaction_alerts, prevention_advice

app = FastAPI(title="PharmaVision Safety Service", version="1.0.0")


class SafetyRequest(BaseModel):
    profile: dict[str, Any] = Field(default_factory=dict)
    treatments: list[dict[str, Any]] = Field(default_factory=list)
    candidate: dict[str, Any] | None = None


def medications(payload: SafetyRequest) -> list[dict]:
    result = list(payload.treatments)
    if payload.candidate and payload.candidate.get("name"):
        result.append(payload.candidate)
    return result


@app.get("/health")
def health():
    return {"status": "healthy", "service": "safety-service", "version": "1.0.0"}


@app.post("/check-allergies")
def check_allergies(payload: SafetyRequest):
    return {"alerts": allergy_alerts(payload.profile, medications(payload))}


@app.post("/check-duplicates")
def check_duplicates(payload: SafetyRequest):
    return {"alerts": [item for item in duplicate_and_confusion_alerts(medications(payload)) if item["category"] == "duplicate"]}


@app.post("/check-confusion")
def check_confusion(payload: SafetyRequest):
    return {"alerts": [item for item in duplicate_and_confusion_alerts(medications(payload)) if item["category"] == "confusion"]}


@app.post("/check-interactions")
def check_interactions(payload: SafetyRequest):
    return {"alerts": interaction_alerts(medications(payload))}


@app.post("/prevention-advice")
def get_prevention_advice(payload: SafetyRequest):
    return {"advice": prevention_advice(payload.profile, payload.treatments)}


@app.post("/check")
def check(payload: SafetyRequest):
    meds = medications(payload)
    return {"alerts": allergy_alerts(payload.profile, meds) + duplicate_and_confusion_alerts(meds) + interaction_alerts(meds)}
