"""Dataset contract shared by training, DVC and monitoring."""

import pandera.pandas as pa

FEATURE_COLUMNS = [
    "age", "medication_count", "allergies_count", "chronic_conditions_count",
    "kidney_impairment", "liver_impairment", "high_risk_interaction_count",
]
TARGET_COLUMN = "risk_level"

RISK_DATA_SCHEMA = pa.DataFrameSchema({
    "age": pa.Column(int, pa.Check.in_range(0, 120)),
    "medication_count": pa.Column(int, pa.Check.in_range(0, 50)),
    "allergies_count": pa.Column(int, pa.Check.in_range(0, 50)),
    "chronic_conditions_count": pa.Column(int, pa.Check.in_range(0, 50)),
    "kidney_impairment": pa.Column(int, pa.Check.isin([0, 1])),
    "liver_impairment": pa.Column(int, pa.Check.isin([0, 1])),
    "high_risk_interaction_count": pa.Column(int, pa.Check.in_range(0, 20)),
    "risk_level": pa.Column(str, pa.Check.isin(["low", "medium", "high"])),
}, strict=True, coerce=True)
