import os
os.environ["DB_NAME"] = "fitness_test"   # moet vóór de imports hieronder staan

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