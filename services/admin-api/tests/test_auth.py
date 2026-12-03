from fastapi.testclient import TestClient

from admin_api import create_app
from wxconfig import load


def test_changes_need_the_token(store):
    client = TestClient(create_app(store, load(env={"WX_ADMIN_TOKEN": "right"})))
    assert client.post("/qc/praha").status_code == 401
    assert client.post("/qc/praha", headers={"authorization": "Bearer wrong"}).status_code == 401
    assert client.post("/qc/praha", headers={"authorization": "Bearer right"}).status_code == 200


def test_reading_needs_no_token(store):
    assert TestClient(create_app(store, load(env={"WX_ADMIN_TOKEN": "right"}))).get("/flags").status_code == 200


def test_without_a_configured_token_nothing_changes(store):
    client = TestClient(create_app(store, load(env={})))
    assert client.post("/qc/praha", headers={"authorization": "Bearer anything"}).status_code == 503
