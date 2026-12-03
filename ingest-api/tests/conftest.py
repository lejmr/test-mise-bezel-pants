import pytest
from fastapi.testclient import TestClient

from ingest_api import create_app
from wxconfig import load
from wxdb import Store


@pytest.fixture
def store():
    s = Store.memory()
    yield s
    s.close()


@pytest.fixture
def client(store):
    return TestClient(create_app(store, load(env={})))
