import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from zig_hocon import ConfigException, ConfigFactory, ConfigTree

DEFAULTS = Path(__file__).with_name("defaults.conf")


class ConfigError(Exception):
    """A configuration that cannot be read: the message names the file, line and key."""


@dataclass(frozen=True, slots=True)
class DatabaseSettings:
    path: Path
    busy_timeout: timedelta


@dataclass(frozen=True, slots=True)
class HttpSettings:
    host: str
    port: int
    request_timeout: timedelta


@dataclass(frozen=True, slots=True)
class Settings:
    database: DatabaseSettings
    http: HttpSettings


def _settings(tree: ConfigTree) -> Settings:
    return Settings(
        database=DatabaseSettings(
            path=Path(tree.get_string("database.path")),
            busy_timeout=tree.get_duration("database.busy-timeout"),
        ),
        http=HttpSettings(
            host=tree.get_string("http.host"),
            port=tree.get_int("http.port"),
            request_timeout=tree.get_duration("http.request-timeout"),
        ),
    )


def load(env: Mapping[str, str] = os.environ) -> Settings:
    """The settings from the packaged defaults, with the environment variables the defaults name."""
    try:
        return _settings(ConfigFactory.parse_file(DEFAULTS, env=dict(env)))
    except ConfigException as err:
        raise ConfigError(str(err)) from err
