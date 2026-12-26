from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from api.routes import router
from auth import create_token
from database import Base, Medication, User, get_db


def test_catalogue_requires_admin_bearer_token():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        admin = User(full_name='Admin', email='admin@example.test', password_hash='test', role='admin')
        patient = User(full_name='Patient', email='patient@example.test', password_hash='test', role='user')
        db.add_all([admin, patient, Medication(name='Produit de test')])
        db.commit()
        admin_token = create_token(admin.id, admin.session_version)
        patient_token = create_token(patient.id, patient.session_version)

    app = FastAPI()
    app.include_router(router, prefix='/api')
    def override_db():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        assert client.get('/api/medications').status_code == 401
        assert client.get('/api/medications', headers={'Authorization': f'Bearer {patient_token}'}).status_code == 403
        response = client.get('/api/medications', headers={'Authorization': f'Bearer {admin_token}'})
        assert response.status_code == 200
        assert response.json()[0]['name'] == 'Produit de test'
