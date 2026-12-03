import calendar
import json
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from zig_hocon import ConfigException, ConfigFactory, ConfigTree

DEFAULTS = Path(__file__).with_name("defaults.conf")


class ConfigError(Exception):
    """A configuration that cannot be read: the message names the file, line and key."""


@dataclass(frozen=True, slots=True)
class Period:
    """years, months, days; built from the `Period` zig_hocon reads (a NamedTuple in that order)."""

    years: int = 0
    months: int = 0
    days: int = 0

    def before(self, when: datetime) -> datetime:
        """The same moment this period earlier; a day missing in the target month is the month's last day."""
        month = when.month - 1 - self.months - 12 * self.years
        year, month = when.year + month // 12, month % 12 + 1
        day = min(when.day, calendar.monthrange(year, month)[1])
        return when.replace(year=year, month=month, day=day) - timedelta(days=self.days)


@dataclass(frozen=True, slots=True)
class DatabaseSettings:
    path: Path
    busy_timeout: timedelta
    retention: Period


@dataclass(frozen=True, slots=True)
class HttpSettings:
    host: str
    port: int
    request_timeout: timedelta
    cors_origins: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class QcSettings:
    max_step_per_hour: dict[str, float]
    flatline_after: timedelta
    spike_sigma: float
    range: dict[str, tuple[float, float]]


@dataclass(frozen=True, slots=True)
class IngestSettings:
    max_batch: int


@dataclass(frozen=True, slots=True)
class AdminSettings:
    token: str


@dataclass(frozen=True, slots=True)
class LoggingSettings:
    level: str


@dataclass(frozen=True, slots=True)
class Settings:
    database: DatabaseSettings
    http: HttpSettings
    qc: QcSettings
    ingest: IngestSettings
    admin: AdminSettings
    logging: LoggingSettings


def _settings(tree: ConfigTree) -> Settings:
    return Settings(
        database=DatabaseSettings(
            path=Path(tree.get_string("database.path")),
            busy_timeout=tree.get_duration("database.busy-timeout"),
            retention=Period(*tree.get_period("database.retention")),
        ),
        http=HttpSettings(
            host=tree.get_string("http.host"),
            port=tree.get_int("http.port"),
            request_timeout=tree.get_duration("http.request-timeout"),
            cors_origins=tuple(tree.as_dict()["http"]["cors-origins"]),
        ),
        qc=QcSettings(
            max_step_per_hour={k: float(v) for k, v in tree.get_config("qc.max-step-per-hour").as_dict().items()},
            flatline_after=tree.get_duration("qc.flatline-after"),
            spike_sigma=tree.get_float("qc.spike-sigma"),
            range={k: (float(lo), float(hi)) for k, (lo, hi) in tree.get_config("qc.range").as_dict().items()},
        ),
        ingest=IngestSettings(max_batch=tree.get_int("ingest.max-batch")),
        admin=AdminSettings(token=tree.get_string("admin.token")),
        logging=LoggingSettings(level=tree.get_string("logging.level").upper()),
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


def _tree(profile: str | None, conf_dir: Path | None, env: Mapping[str, str]) -> ConfigTree:
    profile = profile or env.get("WX_PROFILE") or None
    if conf_dir is None and env.get("WX_CONF_DIR"):
        conf_dir = Path(env["WX_CONF_DIR"])
    # Includes merge in order, so one document of includes is the stack of layers.
    text = "".join(f"include {json.dumps(str(f.resolve()))}\n" for f in layers(profile, conf_dir))
    try:
        return ConfigFactory.parse_string(text, basedir=DEFAULTS.parent, env=dict(env))
    except ConfigException as err:
        raise ConfigError(str(err)) from err


def effective(profile: str | None = None, conf_dir: Path | None = None, env: Mapping[str, str] = os.environ) -> str:
    """The merged configuration as HOCON, every layer and variable applied: what a service runs with."""
    return _tree(profile, conf_dir, env).to_hocon()


def load(
    profile: str | None = None,
    conf_dir: Path | None = None,
    env: Mapping[str, str] = os.environ,
) -> Settings:
    """The settings of a profile: every layer in order, a later one overriding an earlier one, then `${?VAR}`.

    Without a profile only the packaged defaults are read. `WX_PROFILE` and `WX_CONF_DIR` choose them when the
    arguments are not given.
    """
    tree = _tree(profile, conf_dir, env)
    try:
        return _settings(tree)
    except ConfigException as err:
        raise ConfigError(str(err)) from err


def configure_logging(settings: Settings, service: str) -> None:
    """One format for every service: time, service, level, logger and message, at the configured level."""
    if settings.logging.level not in logging.getLevelNamesMapping():
        raise ConfigError(f"logging.level: unknown level {settings.logging.level}")
    logging.basicConfig(
        level=settings.logging.level,
        format=f"%(asctime)s {service} %(levelname)s %(name)s: %(message)s",
        force=True,
    )
