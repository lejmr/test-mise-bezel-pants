from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

import admin_api
import data_api
import ingest_api
from wxconfig import load
from wxstore import Store

TOKEN = "e2e"
T0 = datetime(2026, 11, 1, tzinfo=UTC)


@pytest.fixture
def apps():
    store = Store.memory()
    settings = load(env={"WX_ADMIN_TOKEN": TOKEN})
    admin = TestClient(admin_api.create_app(store, settings))
    admin.headers["authorization"] = f"Bearer {TOKEN}"
    yield TestClient(ingest_api.create_app(store, settings)), admin, TestClient(data_api.create_app(store, settings))
    store.close()


@pytest.fixture
def post(apps):
    ingest, _, _ = apps

    def call(method, url, body):
        path = url.removeprefix("http://ingest")
        response = ingest.request(method, path, json=body)
        assert response.status_code < 300, response.text
        return response.status_code

    return call
