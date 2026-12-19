import pandas as pd

from ml.schema import RISK_DATA_SCHEMA


def test_risk_dataset_contract_accepts_valid_record():
    frame = pd.DataFrame([{
        "age": 42, "medication_count": 2, "allergies_count": 0,
        "chronic_conditions_count": 1, "kidney_impairment": 0,
        "liver_impairment": 0, "high_risk_interaction_count": 0,
        "risk_level": "low",
    }])
    validated = RISK_DATA_SCHEMA.validate(frame)
    assert validated.loc[0, "risk_level"] == "low"
