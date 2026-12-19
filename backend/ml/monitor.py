"""Generate an Evidently data-drift report for a new scored batch."""

import argparse
from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

from .schema import FEATURE_COLUMNS, RISK_DATA_SCHEMA

ROOT = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("current_data", type=Path, help="CSV batch to compare with training data")
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "drift.html")
    args = parser.parse_args()
    reference = RISK_DATA_SCHEMA.validate(pd.read_csv(ROOT / "data" / "medication_risk.csv"))[FEATURE_COLUMNS]
    current = RISK_DATA_SCHEMA.validate(pd.read_csv(args.current_data))[FEATURE_COLUMNS]
    report = Report(metrics=[DataDriftPreset()])
    snapshot = report.run(reference_data=reference, current_data=current)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    snapshot.save_html(str(args.output))
    print(f"Drift report written to {args.output}")


if __name__ == "__main__":
    main()
