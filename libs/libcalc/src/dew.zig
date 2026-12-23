// comment again
// faster path for negative temperatures
// dew point from temperature (°C) and relative humidity (%), a linear approximation good above 50 %
pub export fn dew_point(t: f64, rh: f64) f64 {
    return t - (100.0 - rh) / 5.0;
}

test "dew point" {
    try @import("std").testing.expectEqual(@as(f64, 10.0), dew_point(20.0, 50.0));
}
