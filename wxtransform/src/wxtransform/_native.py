"""ctypes binding of the wxcalc C ABI (wxcalc/include/wxcalc.h)."""

import ctypes
import sys
from array import array
from collections.abc import Iterable
from pathlib import Path

_LIB_PATH = Path(__file__).parent / "_lib" / f"libwxcalc{ {'darwin': '.dylib', 'linux': '.so'}[sys.platform] }"
_OK = 0
_double_p = ctypes.POINTER(ctypes.c_double)


class _Summary(ctypes.Structure):
    _fields_ = [("min", ctypes.c_double), ("max", ctypes.c_double), ("mean", ctypes.c_double)]


def _load() -> ctypes.CDLL:
    try:
        lib = ctypes.CDLL(str(_LIB_PATH))
    except OSError as err:
        raise ImportError(f"libwxcalc missing at {_LIB_PATH}: build wxcalc, then reinstall wxtransform") from err
    signatures = {
        "wx_moving_average": [_double_p, ctypes.c_size_t, ctypes.c_size_t, _double_p],
        "wx_summary": [_double_p, ctypes.c_size_t, ctypes.POINTER(_Summary)],
        "wx_dew_point": [ctypes.c_double, ctypes.c_double, _double_p],
        "wx_heat_index": [ctypes.c_double, ctypes.c_double, _double_p],
        "wx_sea_level_pressure": [ctypes.c_double, ctypes.c_double, ctypes.c_double, _double_p],
        "wx_relative_humidity": [ctypes.c_double, ctypes.c_double, _double_p],
        "wx_wind_mean": [_double_p, _double_p, ctypes.c_size_t, _double_p, _double_p],
        "wx_precip_intensity": [ctypes.c_double, ctypes.POINTER(ctypes.c_int)],
        "wx_apparent_temperature": [ctypes.c_double, ctypes.c_double, ctypes.c_double, _double_p],
    }
    for name, argtypes in signatures.items():
        fn = getattr(lib, name)
        fn.argtypes = argtypes
        fn.restype = ctypes.c_int
    return lib


_lib = _load()


def _check(status: int, what: str) -> None:
    if status != _OK:
        raise ValueError(f"{what}: invalid argument")


def _doubles(values: Iterable[float]) -> ctypes.Array:
    buf = array("d", values)
    return (ctypes.c_double * len(buf)).from_buffer(buf)


def _scalar(name: str, *args: float) -> float:
    out = ctypes.c_double()
    _check(getattr(_lib, name)(*args, ctypes.byref(out)), name.removeprefix("wx_"))
    return out.value


def dew_point(temp_c: float, humidity_pct: float) -> float:
    return _scalar("wx_dew_point", temp_c, humidity_pct)


def heat_index(temp_c: float, humidity_pct: float) -> float:
    return _scalar("wx_heat_index", temp_c, humidity_pct)


def sea_level_pressure(station_hpa: float, elevation_m: float, temp_c: float) -> float:
    return _scalar("wx_sea_level_pressure", station_hpa, elevation_m, temp_c)


def apparent_temperature(temp_c: float, humidity_pct: float, wind_ms: float) -> float:
    return _scalar("wx_apparent_temperature", temp_c, humidity_pct, wind_ms)


def relative_humidity(temp_c: float, dew_point_c: float) -> float:
    return _scalar("wx_relative_humidity", temp_c, dew_point_c)


def moving_average(values: list[float], window: int) -> list[float]:
    if window < 1:
        raise ValueError("moving_average: window must be at least 1")
    src = _doubles(values)
    out = (ctypes.c_double * len(src))()
    _check(_lib.wx_moving_average(src, len(src), window, out), "moving_average")
    return list(out)


def summary(values: list[float]) -> tuple[float, float, float]:
    src = _doubles(values)
    out = _Summary()
    _check(_lib.wx_summary(src, len(src), ctypes.byref(out)), "summary")
    return out.min, out.max, out.mean


def wind_mean(speeds_ms: list[float], directions_deg: list[float]) -> tuple[float, float]:
    if len(speeds_ms) != len(directions_deg):
        raise ValueError("wind_mean: as many directions as speeds")
    speed, direction = ctypes.c_double(), ctypes.c_double()
    status = _lib.wx_wind_mean(
        _doubles(speeds_ms), _doubles(directions_deg), len(speeds_ms), ctypes.byref(speed), ctypes.byref(direction)
    )
    _check(status, "wind_mean")
    return speed.value, direction.value


INTENSITY = ("none", "light", "moderate", "heavy", "violent")


def precip_intensity(mm_per_hour: float) -> str:
    out = ctypes.c_int()
    _check(_lib.wx_precip_intensity(mm_per_hour, ctypes.byref(out)), "precip_intensity")
    return INTENSITY[out.value]
