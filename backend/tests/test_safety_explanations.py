import importlib.util
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api.models import SafetyCheckRequest
from api.routes import check_medication_safety, personalized_prevention
from database import ActiveTreatment, Base, HealthProfile, User


spec = importlib.util.spec_from_file_location('safety_engine', Path(__file__).resolve().parents[2] / 'services/safety-service/app/engine.py')
engine_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine_module)


def test_alert_explanations_describe_real_rule_inputs():
    meds = [{'name': 'Ibuprofène', 'active_ingredient': 'ibuprofène'}, {'name': 'Warfarine', 'active_ingredient': 'warfarine'}]
    allergy = engine_module.allergy_alerts({'allergies': ['Ibuprofène']}, meds)[0]
    interaction = engine_module.interaction_alerts(meds)[0]
    duplicate = engine_module.duplicate_and_confusion_alerts([meds[0], {'name': 'Autre', 'active_ingredient': 'ibuprofène'}])[0]
    confusion = engine_module.duplicate_and_confusion_alerts([{'name': 'Mediabc'}, {'name': 'Mediabd'}])[0]
    for alert in (allergy, interaction, duplicate, confusion):
        assert alert['trigger'] and alert['source'] and alert['limitations']
        assert 'aucune source clinique validée' in alert['source']
    assert 'Ibuprofène' in allergy['trigger']
    assert 'ibuprofene' in interaction['trigger'] and 'warfarine' in interaction['trigger']


def test_check_reports_missing_data_and_never_claims_complete(monkeypatch):
    db_engine = create_engine('sqlite://')
    Base.metadata.create_all(db_engine)
    with Session(db_engine) as db:
        user = User(full_name='Patient', email='patient@example.test', password_hash='test')
        db.add(user); db.commit()
        result = check_medication_safety(SafetyCheckRequest(), user, db)
        assert result['check_status'] == 'impossible'
        assert result['checked_treatments'] == 0
        db.add(HealthProfile(user_id=user.id, allergy_status='unknown', current_treatments=['ancien traitement']))
        db.add(ActiveTreatment(user_id=user.id, name='Produit', status='active'))
        db.commit()
        monkeypatch.setattr('api.routes.call_safety_service', lambda *args: {'alerts': []})
        result = check_medication_safety(SafetyCheckRequest(), user, db)
        assert result['check_status'] == 'incomplete'
        assert any('allergies' in item for item in result['missing_information'])
        assert any('Substance active' in item for item in result['missing_information'])
        assert any('anciennes' in item.lower() for item in result['missing_information'])
        monkeypatch.setattr('api.routes.call_safety_service', lambda *args: {})
        with pytest.raises(HTTPException) as error:
            check_medication_safety(SafetyCheckRequest(), user, db)
        assert error.value.status_code == 503


def test_ingredient_without_medicine_name_is_not_silently_ignored():
    db_engine = create_engine('sqlite://')
    Base.metadata.create_all(db_engine)
    with Session(db_engine) as db:
        user = User(full_name='Patient', email='patient@example.test', password_hash='test')
        db.add(user); db.commit()
        with pytest.raises(HTTPException) as error:
            check_medication_safety(SafetyCheckRequest(active_ingredient='ibuprofène'), user, db)
        assert error.value.status_code == 422


def test_consultation_topics_identify_personal_and_family_inputs():
    db_engine = create_engine('sqlite://')
    Base.metadata.create_all(db_engine)
    with Session(db_engine) as db:
        user = User(full_name='Patient', email='patient@example.test', password_hash='test')
        db.add(user); db.flush()
        db.add(HealthProfile(user_id=user.id, family_history=['Mère : diabète'], chronic_conditions=['diabète de type 2']))
        db.commit()
        result = personalized_prevention(user, db)
        point = next(item for item in result['points'] if 'diabète' in item['title'])
        assert 'Antécédent familial déclaré : Mère : diabète' in point['based_on']
        assert 'Maladie chronique déclarée : diabète de type 2' in point['based_on']


def test_prevention_advice_identifies_basis_without_wrong_kidney_source():
    advice = engine_module.prevention_advice({'chronic_conditions': ['diabète'], 'liver_impairment': True}, [])
    diabetes = next(item for item in advice if item['title'] == 'Suivi du diabète')
    liver = next(item for item in advice if item['title'].startswith('Rein ou foie'))
    assert diabetes['based_on'] == 'Maladie chronique déclarée : diabète'
    assert liver['based_on'] == 'Atteinte déclarée : hépatique'
    assert liver['source_url'] is None
