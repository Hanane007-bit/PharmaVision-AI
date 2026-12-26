import asyncio

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import PrescriptionAnalyzeRequest, PrescriptionItemCorrection
from api.routes import correct_prescription_item, import_prescription
from database import Base, Prescription, User
from nlp.prescription_parser import extract_prescription_items


def test_correction_preserves_source_and_checks_ownership():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        patient = User(full_name='Patient', email='patient@example.test', password_hash='test')
        other = User(full_name='Autre', email='other@example.test', password_hash='test')
        db.add_all([patient, other]); db.flush()
        prescription = Prescription(user_id=patient.id, source_type='text', source_text='Texte original', prescription_date='2025-01-10', prescriber='Dr Test', extracted_items=[{'name': 'Produit', 'source_line': 'Produit 500 mg', 'verification_required': True}])
        db.add(prescription); db.commit()
        correction = PrescriptionItemCorrection(name='Produit corrigé', dosage='250 mg')
        result = correct_prescription_item(prescription.id, 0, correction, patient, db)
        assert result['items'][0]['source_line'] == 'Produit 500 mg'
        assert result['items'][0]['dosage'] == '250 mg'
        assert result['items'][0]['verification_required'] is True
        assert result['prescription_date'] == '2025-01-10'
        assert result['prescriber'] == 'Dr Test'
        with pytest.raises(HTTPException) as error:
            correct_prescription_item(prescription.id, 0, correction, other, db)
        assert error.value.status_code == 404
        with pytest.raises(HTTPException) as error:
            correct_prescription_item(prescription.id, 3, correction, patient, db)
        assert error.value.status_code == 404


def test_import_rejects_invalid_prescription_date(monkeypatch):
    monkeypatch.setattr('nlp.prescription_parser.extract_prescription_items', lambda text: [])
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        patient = User(full_name='Patient', email='patient@example.test', password_hash='test')
        db.add(patient); db.commit()
        with pytest.raises(HTTPException) as error:
            asyncio.run(import_prescription(PrescriptionAnalyzeRequest(text='Exemple', prescription_date='2025-02-31'), patient, db))
        assert error.value.status_code == 422
        assert db.query(Prescription).count() == 0


def test_repeated_prescription_lines_are_not_silently_discarded(monkeypatch):
    monkeypatch.setattr('nlp.prescription_parser.get_closest_match', lambda text: {'name': 'Produit', 'confidence': 0.9, 'active_ingredient': None})
    items = extract_prescription_items('Produit 500 mg matin\nProduit 500 mg soir')
    assert len(items) == 2
    assert [item['source_line'] for item in items] == ['Produit 500 mg matin', 'Produit 500 mg soir']
