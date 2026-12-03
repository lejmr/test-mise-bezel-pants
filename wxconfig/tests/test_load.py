from datetime import timedelta
from pathlib import Path

import pytest

from wxconfig import ConfigError, load


def test_defaults_without_environment():
    settings = load(env={})
    assert settings.database.path == Path("wx.db")
    assert settings.database.busy_timeout == timedelta(seconds=5)
    assert settings.http.host == "127.0.0.1"
    assert settings.http.port == 8000
    assert settings.http.request_timeout == timedelta(seconds=10)


def test_environment_variables_override_the_defaults():
    settings = load(env={"WX_DB_PATH": "/var/lib/wx/wx.db", "WX_HTTP_PORT": "8443"})
    assert settings.database.path == Path("/var/lib/wx/wx.db")
    assert settings.http.port == 8443


def test_unrelated_environment_is_ignored():
    assert load(env={"PATH": "/bin"}) == load(env={})


def test_a_port_that_is_not_a_number_names_the_key():
    with pytest.raises(ConfigError, match=r"http\.port"):
        load(env={"WX_HTTP_PORT": "eighty"})


def test_cors_origins_default_to_the_dev_servers():
    assert load(env={}).http.cors_origins == ("http://localhost:5173", "http://localhost:5174")


def test_admin_token_from_the_environment():
    assert load(env={}).admin.token == ""
    assert load(env={"WX_ADMIN_TOKEN": "s3cret"}).admin.token == "s3cret"
