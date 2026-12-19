"""Load the locally promoted model and make a risk-level prediction."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from .schema import FEATURE_COLUMNS

MODEL_PATH = Path(__file__).parent / "artifacts" / "risk_model.joblib"


class ModelUnavailableError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def load_model() -> dict[str, Any]:
    if not MODEL_PATH.exists():
        raise ModelUnavailableError("Le modèle de risque n'est pas entraîné. Exécutez `cd backend && python -m ml.train`.")
    return joblib.load(MODEL_PATH)


def predict_risk(features: dict[str, Any]) -> dict[str, Any]:
    bundle = load_model()
    frame = pd.DataFrame([{column: features[column] for column in FEATURE_COLUMNS}])
    model = bundle["model"]
    probabilities = model.predict_proba(frame)[0]
    index = int(probabilities.argmax())
    return {"risk_level": str(model.classes_[index]), "confidence": round(float(probabilities[index]), 4), "model_version": bundle["model_version"]}
