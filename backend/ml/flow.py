"""Prefect orchestration for validation and training."""

import subprocess
import sys
from pathlib import Path

from prefect import flow, task

ROOT = Path(__file__).parent


@task
def validate_dataset() -> None:
    import pandas as pd
    from ml.schema import RISK_DATA_SCHEMA
    RISK_DATA_SCHEMA.validate(pd.read_csv(ROOT / "data" / "medication_risk.csv"))


@task
def train_model() -> None:
    subprocess.run([sys.executable, "-m", "ml.train"], cwd=ROOT.parent, check=True)


@flow(name="pharmavision-risk-training")
def risk_training_flow() -> None:
    validate_dataset()
    train_model()


if __name__ == "__main__":
    risk_training_flow()
