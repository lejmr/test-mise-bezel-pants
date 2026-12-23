import ctypes
from functools import cache
from pathlib import Path


@cache
def _lib() -> ctypes.CDLL:
    # loaded on first use, so importing calc works without the library (data-api's openapi task)
    lib = ctypes.CDLL(str(next((Path(__file__).parent / "_lib").glob("libcalc.*"))))
    lib.dew_point.argtypes = [ctypes.c_double, ctypes.c_double]
    lib.dew_point.restype = ctypes.c_double
    return lib


def dew_point(temperature: float, humidity: float) -> float:
    return _lib().dew_point(temperature, humidity)
