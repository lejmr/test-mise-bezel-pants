const std = @import("std");

pub const ok: c_int = 0;
pub const invalid_argument: c_int = 1;

pub const Summary = extern struct {
    min: f64,
    max: f64,
    mean: f64,
};

pub export fn wx_moving_average(in: [*]const f64, n: usize, window: usize, out: [*]f64) c_int {
    if (n == 0 or window == 0) return invalid_argument;
    var sum: f64 = 0;
    for (0..n) |i| {
        sum += in[i];
        if (i >= window) sum -= in[i - window];
        out[i] = sum / @as(f64, @floatFromInt(@min(i + 1, window)));
    }
    return ok;
}

pub export fn wx_summary(in: [*]const f64, n: usize, out: *Summary) c_int {
    if (n == 0) return invalid_argument;
    var lo = in[0];
    var hi = in[0];
    var sum: f64 = 0;
    for (in[0..n]) |v| {
        lo = @min(lo, v);
        hi = @max(hi, v);
        sum += v;
    }
    out.* = .{ .min = lo, .max = hi, .mean = sum / @as(f64, @floatFromInt(n)) };
    return ok;
}

pub export fn wx_dew_point(temp_c: f64, rh_pct: f64, out: *f64) c_int {
    if (!(rh_pct > 0 and rh_pct <= 100)) return invalid_argument;
    const a = 17.62;
    const b = 243.12;
    const gamma = @log(rh_pct / 100.0) + a * temp_c / (b + temp_c);
    out.* = b * gamma / (a - gamma);
    return ok;
}

pub export fn wx_heat_index(temp_c: f64, rh_pct: f64, out: *f64) c_int {
    if (!(rh_pct >= 0 and rh_pct <= 100)) return invalid_argument;
    const t = temp_c * 9.0 / 5.0 + 32.0;
    const rh = rh_pct;

    // The regression is only valid from 80 F; Steadman's simple formula decides whether to use it.
    const simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094);
    if ((simple + t) / 2.0 < 80.0) {
        out.* = temp_c;
        return ok;
    }

    var hi = -42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh -
        0.00683783 * t * t - 0.05481717 * rh * rh + 0.00122874 * t * t * rh +
        0.00085282 * t * rh * rh - 0.00000199 * t * t * rh * rh;
    if (rh < 13 and t >= 80 and t <= 112) {
        hi -= (13 - rh) / 4 * @sqrt((17 - @abs(t - 95)) / 17);
    } else if (rh > 85 and t >= 80 and t <= 87) {
        hi += (rh - 85) / 10 * (87 - t) / 5;
    }
    out.* = (hi - 32.0) * 5.0 / 9.0;
    return ok;
}

pub export fn wx_sea_level_pressure(station_hpa: f64, elevation_m: f64, temp_c: f64, out: *f64) c_int {
    if (!(station_hpa > 0) or !(temp_c > -273.15) or !(elevation_m > -500)) return invalid_argument;
    // Hypsometric reduction with the standard lapse rate (WMO No. 8, the formula of the international barometer).
    const lapse = 0.0065 * elevation_m;
    out.* = station_hpa * std.math.pow(f64, 1.0 - lapse / (temp_c + lapse + 273.15), -5.257);
    return ok;
}

pub export fn wx_relative_humidity(temp_c: f64, dew_point_c: f64, out: *f64) c_int {
    // A dew point above the air temperature means supersaturation, which a station does not report.
    if (!(dew_point_c <= temp_c + 1e-9) or !(dew_point_c > -100)) return invalid_argument;
    const a = 17.62;
    const b = 243.12;
    out.* = 100.0 * @exp(a * dew_point_c / (b + dew_point_c) - a * temp_c / (b + temp_c));
    return ok;
}

pub export fn wx_wind_mean(speed_ms: [*]const f64, direction_deg: [*]const f64, n: usize, out_speed: *f64, out_direction: *f64) c_int {
    if (n == 0) return invalid_argument;
    // Directions are averaged as vectors: the plain mean of 350 and 10 degrees is 180, the vector mean is 0.
    var u: f64 = 0;
    var v: f64 = 0;
    for (0..n) |i| {
        if (!(speed_ms[i] >= 0) or !(direction_deg[i] >= 0 and direction_deg[i] <= 360)) return invalid_argument;
        const rad = direction_deg[i] * std.math.pi / 180.0;
        u += speed_ms[i] * @sin(rad);
        v += speed_ms[i] * @cos(rad);
    }
    const count: f64 = @floatFromInt(n);
    u /= count;
    v /= count;
    out_speed.* = @sqrt(u * u + v * v);
    const deg = std.math.atan2(u, v) * 180.0 / std.math.pi;
    out_direction.* = if (deg < 0) deg + 360.0 else deg;
    return ok;
}

/// Rain intensity class of an hourly amount (WMO): 0 none, 1 light (< 2.5 mm/h), 2 moderate (< 10), 3 heavy (< 50),
/// 4 violent.
pub export fn wx_precip_intensity(mm_per_hour: f64, out: *c_int) c_int {
    if (!(mm_per_hour >= 0)) return invalid_argument;
    out.* = if (mm_per_hour == 0) 0 else if (mm_per_hour < 2.5) 1 else if (mm_per_hour < 10) 2 else if (mm_per_hour < 50) 3 else 4;
    return ok;
}

/// Apparent temperature (Steadman, as the Australian Bureau of Meteorology uses it): the air temperature adjusted for
/// humidity and wind, without solar radiation.
pub export fn wx_apparent_temperature(temp_c: f64, rh_pct: f64, wind_ms: f64, out: *f64) c_int {
    if (!(rh_pct >= 0 and rh_pct <= 100) or !(wind_ms >= 0)) return invalid_argument;
    const vapour_hpa = rh_pct / 100.0 * 6.105 * @exp(17.27 * temp_c / (237.7 + temp_c));
    out.* = temp_c + 0.33 * vapour_hpa - 0.70 * wind_ms - 4.00;
    return ok;
}

const testing = std.testing;

test "moving average uses shorter prefix windows at the start" {
    const in = [_]f64{ 1, 2, 3, 4, 5 };
    var out: [5]f64 = undefined;
    try testing.expectEqual(ok, wx_moving_average(&in, in.len, 3, &out));
    try testing.expectEqualSlices(f64, &.{ 1, 1.5, 2, 3, 4 }, &out);
}

test "moving average with window 1 is identity and window above n is a running mean" {
    const in = [_]f64{ 2, 4, 6 };
    var out: [3]f64 = undefined;
    try testing.expectEqual(ok, wx_moving_average(&in, in.len, 1, &out));
    try testing.expectEqualSlices(f64, &in, &out);
    try testing.expectEqual(ok, wx_moving_average(&in, in.len, 10, &out));
    try testing.expectEqualSlices(f64, &.{ 2, 3, 4 }, &out);
}

test "moving average rejects empty input and zero window" {
    var out: [1]f64 = undefined;
    const in = [_]f64{1};
    try testing.expectEqual(invalid_argument, wx_moving_average(&in, 0, 3, &out));
    try testing.expectEqual(invalid_argument, wx_moving_average(&in, 1, 0, &out));
}

test "summary reports min, max and mean" {
    const in = [_]f64{ 3, -1, 4, 1, 5 };
    var s: Summary = undefined;
    try testing.expectEqual(ok, wx_summary(&in, in.len, &s));
    try testing.expectEqual(@as(f64, -1), s.min);
    try testing.expectEqual(@as(f64, 5), s.max);
    try testing.expectApproxEqAbs(@as(f64, 2.4), s.mean, 1e-12);
}

test "summary rejects empty input" {
    var s: Summary = undefined;
    const in = [_]f64{1};
    try testing.expectEqual(invalid_argument, wx_summary(&in, 0, &s));
}

test "dew point equals air temperature at 100 percent humidity" {
    var d: f64 = undefined;
    try testing.expectEqual(ok, wx_dew_point(20, 100, &d));
    try testing.expectApproxEqAbs(@as(f64, 20), d, 1e-9);
}

test "dew point matches reference value" {
    var d: f64 = undefined;
    try testing.expectEqual(ok, wx_dew_point(25, 60, &d));
    try testing.expectApproxEqAbs(@as(f64, 16.69), d, 0.05);
}

test "dew point rejects humidity outside (0, 100]" {
    var d: f64 = undefined;
    try testing.expectEqual(invalid_argument, wx_dew_point(20, 0, &d));
    try testing.expectEqual(invalid_argument, wx_dew_point(20, 101, &d));
}

test "heat index below 26.7 C is the air temperature" {
    var h: f64 = undefined;
    try testing.expectEqual(ok, wx_heat_index(15, 50, &h));
    try testing.expectEqual(@as(f64, 15), h);
}

test "heat index matches NWS table" {
    var h: f64 = undefined;
    // 90 F at 70 percent humidity is about 106 F in the NWS chart.
    try testing.expectEqual(ok, wx_heat_index(32.2222, 70, &h));
    try testing.expectApproxEqAbs((106.0 - 32.0) * 5.0 / 9.0, h, 0.6);
}

test "heat index rejects humidity outside [0, 100]" {
    var h: f64 = undefined;
    try testing.expectEqual(invalid_argument, wx_heat_index(30, -1, &h));
    try testing.expectEqual(invalid_argument, wx_heat_index(30, 100.5, &h));
}

test "sea level pressure equals station pressure at sea level" {
    var p: f64 = undefined;
    try testing.expectEqual(ok, wx_sea_level_pressure(1013.25, 0, 15, &p));
    try testing.expectApproxEqAbs(@as(f64, 1013.25), p, 1e-9);
}

test "sea level pressure of a station at 500 m is about 59 hPa higher" {
    var p: f64 = undefined;
    try testing.expectEqual(ok, wx_sea_level_pressure(955.0, 500, 10, &p));
    try testing.expectApproxEqAbs(@as(f64, 1014.1), p, 0.5);
}

test "sea level pressure rejects non-positive pressure and impossible temperature" {
    var p: f64 = undefined;
    try testing.expectEqual(invalid_argument, wx_sea_level_pressure(0, 100, 10, &p));
    try testing.expectEqual(invalid_argument, wx_sea_level_pressure(950, 100, -300, &p));
}

test "relative humidity is 100 percent when the dew point equals the temperature" {
    var rh: f64 = undefined;
    try testing.expectEqual(ok, wx_relative_humidity(12, 12, &rh));
    try testing.expectApproxEqAbs(@as(f64, 100), rh, 1e-9);
}

test "relative humidity inverts the dew point" {
    var d: f64 = undefined;
    var rh: f64 = undefined;
    try testing.expectEqual(ok, wx_dew_point(25, 60, &d));
    try testing.expectEqual(ok, wx_relative_humidity(25, d, &rh));
    try testing.expectApproxEqAbs(@as(f64, 60), rh, 1e-9);
}

test "relative humidity rejects a dew point above the temperature" {
    var rh: f64 = undefined;
    try testing.expectEqual(invalid_argument, wx_relative_humidity(10, 11, &rh));
}

test "wind mean of 350 and 10 degrees points north" {
    const speed = [_]f64{ 5, 5 };
    const dir = [_]f64{ 350, 10 };
    var s: f64 = undefined;
    var d: f64 = undefined;
    try testing.expectEqual(ok, wx_wind_mean(&speed, &dir, 2, &s, &d));
    try testing.expectApproxEqAbs(@as(f64, 0), @min(d, 360 - d), 1e-9);
    try testing.expectApproxEqAbs(5 * @cos(10 * std.math.pi / 180.0), s, 1e-9);
}

test "opposite winds of equal speed cancel" {
    const speed = [_]f64{ 4, 4 };
    const dir = [_]f64{ 90, 270 };
    var s: f64 = undefined;
    var d: f64 = undefined;
    try testing.expectEqual(ok, wx_wind_mean(&speed, &dir, 2, &s, &d));
    try testing.expectApproxEqAbs(@as(f64, 0), s, 1e-9);
}

test "wind mean rejects empty input, negative speed and direction above 360" {
    const speed = [_]f64{-1};
    const dir = [_]f64{400};
    const good = [_]f64{1};
    var s: f64 = undefined;
    var d: f64 = undefined;
    try testing.expectEqual(invalid_argument, wx_wind_mean(&good, &good, 0, &s, &d));
    try testing.expectEqual(invalid_argument, wx_wind_mean(&speed, &good, 1, &s, &d));
    try testing.expectEqual(invalid_argument, wx_wind_mean(&good, &dir, 1, &s, &d));
}

test "precipitation intensity classes" {
    var c: c_int = undefined;
    for ([_]f64{ 0, 0.2, 2.5, 9.9, 10, 49.9, 50, 120 }, [_]c_int{ 0, 1, 2, 2, 3, 3, 4, 4 }) |mm, class| {
        try testing.expectEqual(ok, wx_precip_intensity(mm, &c));
        try testing.expectEqual(class, c);
    }
    try testing.expectEqual(invalid_argument, wx_precip_intensity(-1, &c));
}

test "apparent temperature: humid and calm feels warmer, dry and windy colder" {
    var humid: f64 = undefined;
    var windy: f64 = undefined;
    try testing.expectEqual(ok, wx_apparent_temperature(30, 80, 0, &humid));
    try testing.expectEqual(ok, wx_apparent_temperature(10, 40, 10, &windy));
    try testing.expectApproxEqAbs(@as(f64, 37.2), humid, 0.1);
    try testing.expectApproxEqAbs(@as(f64, 0.6), windy, 0.1);
    try testing.expectEqual(invalid_argument, wx_apparent_temperature(10, 40, -1, &windy));
}
