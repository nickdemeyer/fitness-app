import os
os.environ["DB_NAME"] = "fitness_test"   # moet vóór de imports hieronder staan
os.environ["ALLOW_REGISTRATION"] = "true"

import pytest
from app import app
from database import engine
from models import Base

@pytest.fixture
def client():
    assert engine.url.database == "fitness_test"
    Base.metadata.create_all(engine)
    yield app.test_client()
    Base.metadata.drop_all(engine)

@pytest.fixture
def auth_header(client):
    client.post("/api/register", json={"username": "nick", "password": "geheim123"})
    response = client.post("/api/login", json={"username": "nick", "password": "geheim123"})
    token = response.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}