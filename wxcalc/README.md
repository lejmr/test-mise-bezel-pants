# wxcalc

Weather calculations as a C ABI shared library, written in Zig. No dependencies beyond the Zig standard library.

| Function | Meaning |
|---|---|
| `wx_moving_average(in, n, window, out)` | Trailing mean over up to `window` points. `out` has `n` elements, the first `window-1` average the shorter prefix |
| `wx_summary(in, n, out)` | min, max, mean (`WxSummary`) |
| `wx_dew_point(temp_c, rh_pct, out)` | Magnus formula, humidity in (0, 100] |
| `wx_heat_index(temp_c, rh_pct, out)` | NWS Rothfusz regression, equals the air temperature below 26.7 C |
| `wx_sea_level_pressure(station_hpa, elevation_m, temp_c, out)` | station pressure reduced to sea level, standard lapse rate |
| `wx_relative_humidity(temp_c, dew_point_c, out)` | inverse of `wx_dew_point` |
| `wx_wind_mean(speed_ms, direction_deg, n, out_speed, out_direction)` | vector mean of wind readings |
| `wx_precip_intensity(mm_per_hour, out)` | WMO rain intensity class 0 to 4 |
| `wx_apparent_temperature(temp_c, rh_pct, wind_ms, out)` | Steadman's apparent temperature without radiation |

Every function returns `WX_OK` (0) or `WX_INVALID_ARGUMENT` (1). The header is `include/wxcalc.h`.

Tools: Zig 0.17.1 (`minimum_zig_version` in `build.zig.zon`).

```sh
zig build test                        # unit tests
zig build -Doptimize=ReleaseFast      # zig-out/lib/libwxcalc.{dylib,so}, zig-out/include/wxcalc.h
```

The Python side lives in `../python/wxkit`, whose build hook runs `zig build` in this directory.
