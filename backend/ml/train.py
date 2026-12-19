"""Train and register the reproducible, non-clinical risk baseline."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .schema import FEATURE_COLUMNS, RISK_DATA_SCHEMA, TARGET_COLUMN

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data" / "medication_risk.csv"
ARTIFACTS_PATH = ROOT / "artifacts"


def main() -> None:
    frame = RISK_DATA_SCHEMA.validate(pd.read_csv(DATA_PATH))
    x_train, x_test, y_train, y_test = train_test_split(frame[FEATURE_COLUMNS], frame[TARGET_COLUMN], test_size=0.25, random_state=42, stratify=frame[TARGET_COLUMN])
    pipeline = Pipeline([("scale", ColumnTransformer([("numeric", StandardScaler(), FEATURE_COLUMNS)])), ("classifier", LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced"))])
    # MLflow 3 no longer enables the file store by default. SQLite keeps local
    # development reproducible; set MLFLOW_TRACKING_URI=http://localhost:5000
    # to send runs to the Docker MLflow service.
    local_tracking_uri = f"sqlite:///{(ROOT / 'mlflow.db').resolve()}"
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", local_tracking_uri))
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "pharmavision-risk-baseline"))
    with mlflow.start_run():
        pipeline.fit(x_train, y_train)
        predictions = pipeline.predict(x_test)
        metrics = {"accuracy": accuracy_score(y_test, predictions), "f1_macro": f1_score(y_test, predictions, average="macro")}
        mlflow.log_params({"algorithm": "logistic_regression", "random_state": 42, "features": len(FEATURE_COLUMNS)})
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(pipeline, name="risk-model")
        model_version = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ARTIFACTS_PATH.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": pipeline, "model_version": model_version}, ARTIFACTS_PATH / "risk_model.joblib")
        (ARTIFACTS_PATH / "metrics.json").write_text(json.dumps({**metrics, "model_version": model_version}, indent=2), encoding="utf-8")
    print(f"Model trained: {model_version}; accuracy={metrics['accuracy']:.3f}")


if __name__ == "__main__":
    main()
