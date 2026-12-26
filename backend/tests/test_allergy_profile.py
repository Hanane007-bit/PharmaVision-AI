import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import HealthProfilePayload, HealthProfileResponse
from api.routes import save_profile
from database import Base, HealthProfile, User


def test_unreported_and_unknown_are_distinct_from_no_known_allergy():
    assert HealthProfilePayload().allergy_status == "unreported"
    assert HealthProfilePayload(allergy_status="unknown").allergy_status == "unknown"
    assert HealthProfilePayload(allergy_status="none_known").allergy_status == "none_known"


def test_allergy_status_cannot_contradict_entries():
    with pytest.raises(ValidationError):
        HealthProfilePayload(allergy_status="none_known", allergies=["pénicilline"])
    with pytest.raises(ValidationError):
        HealthProfilePayload(allergy_status="declared", allergies=[])
    with pytest.raises(ValidationError):
        HealthProfilePayload(allergy_status="declared", allergies=["pénicilline"], allergy_details=[{"substance": "arachide"}])


def test_legacy_allergies_and_details_survive_profile_updates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = User(full_name="Patient", email="patient@example.test", password_hash="test")
        db.add(user)
        db.flush()
        profile = HealthProfile(user_id=user.id, allergies=["pénicilline"])
        db.add(profile)
        db.commit()
        assert profile.as_dict()["allergy_details"] == [{"substance": "pénicilline", "reaction": "", "approximate_date": ""}]
        payload = HealthProfilePayload(allergy_status="declared", allergies=["pénicilline"], allergy_details=[{"substance": "pénicilline", "reaction": "éruption", "approximate_date": "enfance"}])
        saved = save_profile(payload, user, db)
        assert saved["allergy_details"][0]["reaction"] == "éruption"
        assert HealthProfileResponse.model_validate(saved).updated_at is not None
        legacy = save_profile(HealthProfilePayload(allergies=["pénicilline"]), user, db)
        assert legacy["allergy_details"][0]["approximate_date"] == "enfance"
