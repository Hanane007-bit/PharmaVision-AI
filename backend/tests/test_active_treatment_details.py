import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import ActiveTreatmentPayload
from api.routes import add_active_treatment, update_active_treatment, confirm_treatments_review, get_treatments_review
from database import Base, User


def test_treatment_details_can_be_updated_only_by_owner():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        patient = User(full_name="Patient", email="patient@example.test", password_hash="test")
        other = User(full_name="Autre", email="autre@example.test", password_hash="test")
        db.add_all([patient, other])
        db.commit()
        payload = ActiveTreatmentPayload(name="Produit", treatment_type="supplement", dosage="500 mg", quantity="1 comprimé", frequency="matin", administration_route="orale", reason="Déclarée par le patient", as_needed=True)
        created = add_active_treatment(payload, patient, db)
        assert created["quantity"] == "1 comprimé"
        assert created["treatment_type"] == "supplement"
        assert created["as_needed"] is True
        assert created["updated_at"] is not None
        assert confirm_treatments_review(patient, db)["reviewed_at"] is not None
        edited = update_active_treatment(created["id"], payload.model_copy(update={"quantity": "2 comprimés"}), patient, db)
        assert edited["quantity"] == "2 comprimés"
        assert edited["administration_route"] == "orale"
        assert get_treatments_review(patient)["reviewed_at"] is None
        with pytest.raises(HTTPException) as error:
            update_active_treatment(created["id"], payload, other, db)
        assert error.value.status_code == 404
