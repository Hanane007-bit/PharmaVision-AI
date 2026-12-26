from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import DoctorPatientCreate
from api.routes import create_doctor_patient, list_doctor_patients, require_doctor
from database import DoctorPatient


def test_patient_creation_is_scoped_to_doctor():
    engine = create_engine("sqlite://")
    # The parent user table is required to resolve the foreign key in SQLite.
    DoctorPatient.metadata.tables["users"].create(engine)
    DoctorPatient.__table__.create(engine)
    with Session(engine) as db:
        first = SimpleNamespace(id=1, role="doctor")
        second = SimpleNamespace(id=2, role="doctor")
        created = create_doctor_patient(DoctorPatientCreate(last_name="  Patient  ", first_name="Test", cin="AB123", phone="0600000000", sex="female", birth_date="1985-01-01", blood_group="A+", emergency_name="Contact"), first, db)
        assert created["full_name"] == "Patient Test"
        assert created["blood_group"] == "A+"
        assert created["emergency_name"] == "Contact"
        assert list_doctor_patients(first, db) == [created]
        assert list_doctor_patients(second, db) == []


def test_only_doctors_can_access_and_names_must_not_be_blank():
    with pytest.raises(HTTPException) as denied:
        require_doctor(SimpleNamespace(role="user"))
    assert denied.value.status_code == 403
    with pytest.raises(HTTPException) as invalid:
        create_doctor_patient(DoctorPatientCreate(last_name="  ", first_name="Test", cin="A", phone="1", sex="male", birth_date="1985-01-01"), SimpleNamespace(id=1), None)
    assert invalid.value.status_code == 422
