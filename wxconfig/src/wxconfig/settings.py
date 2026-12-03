import json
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


def layers(profile: str | None = None, conf_dir: Path | None = None) -> list[Path]:
    """The files a profile reads, first to last: the packaged defaults, then `<conf_dir>/<profile>.conf`."""
    files = [DEFAULTS]
    if profile:
        if conf_dir is None:
            raise ConfigError(f"profile {profile!r} needs a configuration directory")
        layer = conf_dir / f"{profile}.conf"
        if not layer.is_file():
            raise ConfigError(f"profile {profile!r}: no {layer}")
        files.append(layer)
    return files


def load(
    profile: str | None = None,
    conf_dir: Path | None = None,
    env: Mapping[str, str] = os.environ,
) -> Settings:
    """The settings of a profile: every layer in order, a later one overriding an earlier one, then `${?VAR}`.

    Without a profile only the packaged defaults are read. `WX_PROFILE` and `WX_CONF_DIR` choose them when the
    arguments are not given.
    """
    profile = profile or env.get("WX_PROFILE") or None
    if conf_dir is None and env.get("WX_CONF_DIR"):
        conf_dir = Path(env["WX_CONF_DIR"])
    # Includes merge in order, so one document of includes is the stack of layers.
    text = "".join(f"include {json.dumps(str(f.resolve()))}\n" for f in layers(profile, conf_dir))
    try:
        return _settings(ConfigFactory.parse_string(text, basedir=DEFAULTS.parent, env=dict(env)))
    except ConfigException as err:
        raise ConfigError(str(err)) from err
