import logging

import pytest

from wxconfig import ConfigError, configure_logging, load


def test_level_from_the_environment():
    assert load(env={}).logging.level == "INFO"
    assert load(env={"WX_LOG_LEVEL": "debug"}).logging.level == "DEBUG"


def test_configure_sets_the_root_level():
    configure_logging(load(env={"WX_LOG_LEVEL": "warning"}), "test")
    assert logging.getLogger().level == logging.WARNING


def test_unknown_level_is_an_error():
    with pytest.raises(ConfigError, match="unknown level"):
        configure_logging(load(env={"WX_LOG_LEVEL": "chatty"}), "test")
