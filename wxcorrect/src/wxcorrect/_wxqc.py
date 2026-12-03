"""ctypes binding of the wxqc C ABI (wxqc/include/wxqc.h)."""

import ctypes
import sys
from array import array
from pathlib import Path

_LIB_PATH = Path(__file__).parent / "_lib" / f"libwxqc{ {'darwin': '.dylib', 'linux': '.so'}[sys.platform] }"

STEP, FLATLINE, SPIKE, RANGE = 1, 2, 4, 8

_d = ctypes.POINTER(ctypes.c_double)
_i64 = ctypes.POINTER(ctypes.c_int64)
_u8 = ctypes.POINTER(ctypes.c_uint8)


def _load() -> ctypes.CDLL:
    try:
        lib = ctypes.CDLL(str(_LIB_PATH))
    except OSError as err:
        raise ImportError(f"libwxqc missing at {_LIB_PATH}: build wxqc, then reinstall wxcorrect") from err
    lib.wxqc_step.argtypes = [_d, _i64, ctypes.c_size_t, ctypes.c_double, _u8]
    lib.wxqc_flatline.argtypes = [_d, _i64, ctypes.c_size_t, ctypes.c_int64, _u8]
    lib.wxqc_spike.argtypes = [_d, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_double, _u8]
    lib.wxqc_range.argtypes = [_d, ctypes.c_size_t, ctypes.c_double, ctypes.c_double, _u8]
    for fn in (lib.wxqc_step, lib.wxqc_flatline, lib.wxqc_spike, lib.wxqc_range):
        fn.restype = ctypes.c_int
    return lib


_lib = _load()


class Series:
    """One variable of one station as C arrays: values (NaN for missing), times in seconds and the flags."""

    def __init__(self, values: list[float | None], times_s: list[int]):
        n = len(values)
        self.n = n
        self._values = array("d", (float("nan") if v is None else v for v in values))
        self._times = array("q", times_s)
        self.flags = (ctypes.c_uint8 * n)()

    def _v(self):
        return (ctypes.c_double * self.n).from_buffer(self._values)

    def _t(self):
        return (ctypes.c_int64 * self.n).from_buffer(self._times)

    def _check(self, status: int, what: str) -> None:
        if status != 0:
            raise ValueError(f"wxqc {what}: invalid argument")

    def step(self, max_per_hour: float) -> None:
        self._check(_lib.wxqc_step(self._v(), self._t(), self.n, max_per_hour, self.flags), "step")

    def flatline(self, min_duration_s: int) -> None:
        self._check(_lib.wxqc_flatline(self._v(), self._t(), self.n, min_duration_s, self.flags), "flatline")

    def spike(self, half_window: int, sigma: float) -> None:
        self._check(_lib.wxqc_spike(self._v(), self.n, half_window, sigma, self.flags), "spike")

    def range(self, low: float, high: float) -> None:
        self._check(_lib.wxqc_range(self._v(), self.n, low, high, self.flags), "range")
