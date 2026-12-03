from datetime import timedelta
from pathlib import Path

import pytest

from wxconfig import ConfigError, layers, load
from wxconfig.settings import DEFAULTS


@pytest.fixture
def conf(tmp_path: Path) -> Path:
    (tmp_path / "prod.conf").write_text(
        'database.path = "/var/lib/wx/wx.db"\nhttp { host = "0.0.0.0", request-timeout = 30s }\n'
    )
    (tmp_path / "broken.conf").write_text("http.port = [1, 2\n")
    return tmp_path


def test_without_a_profile_only_the_defaults_are_read():
    assert layers() == [DEFAULTS]


def test_a_profile_overrides_some_keys_and_keeps_the_rest(conf):
    settings = load("prod", conf, env={})
    assert settings.database.path == Path("/var/lib/wx/wx.db")
    assert settings.http.host == "0.0.0.0"
    assert settings.http.request_timeout == timedelta(seconds=30)
    assert settings.http.port == 8000
    assert settings.database.busy_timeout == timedelta(seconds=5)


def test_environment_still_wins_over_a_profile_for_the_keys_the_defaults_name(conf):
    # the profile sets database.path after the defaults, so the default ${?WX_DB_PATH} no longer applies
    settings = load("prod", conf, env={"WX_HTTP_PORT": "9000", "WX_DB_PATH": "/tmp/x.db"})
    assert settings.http.port == 9000
    assert settings.database.path == Path("/var/lib/wx/wx.db")


def test_profile_and_directory_from_the_environment(conf):
    assert load(env={"WX_PROFILE": "prod", "WX_CONF_DIR": str(conf)}).http.host == "0.0.0.0"


def test_unknown_profile_is_an_error(conf):
    with pytest.raises(ConfigError, match=r"no .*staging\.conf"):
        load("staging", conf, env={})


def test_profile_without_a_directory_is_an_error():
    with pytest.raises(ConfigError, match="needs a configuration directory"):
        load("prod", env={})


def test_syntax_error_in_a_layer_names_the_file(conf):
    with pytest.raises(ConfigError, match=r"broken\.conf"):
        load("broken", conf, env={})
