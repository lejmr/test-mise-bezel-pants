# wxqc

Quality control checks over observation series, as a C ABI shared library in Zig. It imports wxcalc as a Zig module
(`build.zig.zon` dependency on `../wxcalc`). The header is `include/wxqc.h`.

| Check | Flag |
|---|---|
| `wxqc_step(values, times_s, n, max_per_hour, flags)` | `WXQC_FLAG_STEP`: change faster than the hourly limit |
| `wxqc_flatline(values, times_s, n, min_duration_s, flags)` | `WXQC_FLAG_FLATLINE`: the same value for too long |
| `wxqc_spike(values, n, half_window, sigma, flags)` | `WXQC_FLAG_SPIKE`: far from the mean of its neighbours (wxcalc `wx_summary`) |
| `wxqc_range(values, n, low, high, flags)` | `WXQC_FLAG_RANGE`: outside the station's climate |

```sh
zig build test
zig build -Doptimize=ReleaseFast   # zig-out/lib/libwxqc.{dylib,so}
```
