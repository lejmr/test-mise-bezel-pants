//! Quality control of observation series: each check marks the readings it finds suspicious. A missing reading is
//! NaN and is never flagged. Flags are bits, so one reading can carry several.
const std = @import("std");
const wxcalc = @import("wxcalc");

pub const flag_step: u8 = 1;
pub const flag_flatline: u8 = 2;
pub const flag_spike: u8 = 4;
pub const flag_range: u8 = 8;

const ok = wxcalc.ok;
const invalid_argument = wxcalc.invalid_argument;

fn missing(v: f64) bool {
    return std.math.isNan(v);
}

/// Flags a reading that differs from the previous present reading by more than `max_per_hour` scaled to the time
/// between them. `times_s` are seconds, strictly increasing.
pub export fn wxqc_step(values: [*]const f64, times_s: [*]const i64, n: usize, max_per_hour: f64, flags: [*]u8) c_int {
    if (!(max_per_hour > 0)) return invalid_argument;
    var prev: ?usize = null;
    for (0..n) |i| {
        if (i > 0 and times_s[i] <= times_s[i - 1]) return invalid_argument;
        if (missing(values[i])) continue;
        if (prev) |p| {
            const hours = @as(f64, @floatFromInt(times_s[i] - times_s[p])) / 3600.0;
            if (@abs(values[i] - values[p]) > max_per_hour * @max(hours, 1.0 / 60.0)) flags[i] |= flag_step;
        }
        prev = i;
    }
    return ok;
}

/// Flags every reading of a run of equal present values that lasts at least `min_duration_s`: a stuck sensor.
/// Missing readings inside a run do not break it. Precipitation, which is legitimately zero for days, should not be
/// checked this way.
pub export fn wxqc_flatline(values: [*]const f64, times_s: [*]const i64, n: usize, min_duration_s: i64, flags: [*]u8) c_int {
    if (min_duration_s <= 0) return invalid_argument;
    var start: ?usize = null; // first reading of the current run
    var last: usize = 0; // last present reading of the current run
    var i: usize = 0;
    while (i <= n) : (i += 1) {
        if (i > 0 and i < n and times_s[i] <= times_s[i - 1]) return invalid_argument;
        const ends = i == n or (!missing(values[i]) and start != null and values[i] != values[start.?]);
        if (ends) {
            if (start) |s| {
                if (times_s[last] - times_s[s] >= min_duration_s) {
                    for (s..last + 1) |j| {
                        if (!missing(values[j])) flags[j] |= flag_flatline;
                    }
                }
            }
            start = null;
        }
        if (i < n and !missing(values[i])) {
            if (start == null) start = i;
            last = i;
        }
    }
    return ok;
}

/// Flags a reading further than `sigma` standard deviations from the mean of up to `half_window` present neighbours
/// on each side (itself excluded). Needs at least four neighbours; a flat neighbourhood flags any difference.
pub export fn wxqc_spike(values: [*]const f64, n: usize, half_window: usize, sigma: f64, flags: [*]u8) c_int {
    if (half_window == 0 or half_window > 64 or !(sigma > 0)) return invalid_argument;
    var buf: [128]f64 = undefined;
    for (0..n) |i| {
        if (missing(values[i])) continue;
        var k: usize = 0;
        const lo = i -| half_window;
        const hi = @min(n, i + half_window + 1);
        for (lo..hi) |j| {
            if (j != i and !missing(values[j])) {
                buf[k] = values[j];
                k += 1;
            }
        }
        if (k < 4) continue;
        var s: wxcalc.Summary = undefined;
        if (wxcalc.wx_summary(&buf, k, &s) != ok) return invalid_argument;
        var sq: f64 = 0;
        for (buf[0..k]) |x| sq += (x - s.mean) * (x - s.mean);
        const sd = @sqrt(sq / @as(f64, @floatFromInt(k - 1)));
        const dev = @abs(values[i] - s.mean);
        if ((sd == 0 and dev > 0) or (sd > 0 and dev > sigma * sd)) flags[i] |= flag_spike;
    }
    return ok;
}

/// Flags a present reading outside [low, high]: plausible physically, but not for this station's climate.
pub export fn wxqc_range(values: [*]const f64, n: usize, low: f64, high: f64, flags: [*]u8) c_int {
    if (!(low <= high)) return invalid_argument;
    for (0..n) |i| {
        if (!missing(values[i]) and (values[i] < low or values[i] > high)) flags[i] |= flag_range;
    }
    return ok;
}

const testing = std.testing;
const nan = std.math.nan(f64);

fn hourly(comptime n: usize) [n]i64 {
    var t: [n]i64 = undefined;
    for (&t, 0..) |*x, i| x.* = @intCast(i * 3600);
    return t;
}

test "a jump larger than the hourly limit is flagged, the return is too" {
    const v = [_]f64{ 5, 6, 20, 7 };
    const t = hourly(4);
    var f: [4]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_step(&v, &t, 4, 8, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 0, flag_step, flag_step }, &f);
}

test "the limit scales with the time between readings" {
    const v = [_]f64{ 0, 15 };
    const t = [_]i64{ 0, 2 * 3600 };
    var f: [2]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_step(&v, &t, 2, 8, &f));
    try testing.expectEqual(@as(u8, 0), f[1]);
}

test "a missing reading is skipped and never flagged" {
    const v = [_]f64{ 5, nan, 6 };
    const t = hourly(3);
    var f: [3]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_step(&v, &t, 3, 8, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 0, 0 }, &f);
}

test "times that do not increase and a non-positive limit are invalid" {
    const v = [_]f64{ 1, 2 };
    const t = [_]i64{ 10, 10 };
    var f: [2]u8 = @splat(0);
    try testing.expectEqual(invalid_argument, wxqc_step(&v, &t, 2, 8, &f));
    try testing.expectEqual(invalid_argument, wxqc_step(&v, &hourly(2), 2, 0, &f));
}

test "a value repeated for six hours is a flatline" {
    const v = [_]f64{ 3, 4, 4, 4, 4, 4, 4, 4, 5 };
    const t = hourly(9);
    var f: [9]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_flatline(&v, &t, 9, 6 * 3600, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 2, 2, 2, 2, 2, 2, 2, 0 }, &f);
}

test "a shorter run is not a flatline" {
    const v = [_]f64{ 4, 4, 4, 5 };
    const t = hourly(4);
    var f: [4]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_flatline(&v, &t, 4, 6 * 3600, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 0, 0, 0 }, &f);
}

test "missing readings inside a run neither break it nor get flagged" {
    const v = [_]f64{ 7, nan, 7, nan, 7 };
    const t = [_]i64{ 0, 3600, 7200, 10800, 21600 };
    var f: [5]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_flatline(&v, &t, 5, 6 * 3600, &f));
    try testing.expectEqualSlices(u8, &.{ 2, 0, 2, 0, 2 }, &f);
}

test "flatline rejects a non-positive duration" {
    const v = [_]f64{1};
    const t = [_]i64{0};
    var f: [1]u8 = @splat(0);
    try testing.expectEqual(invalid_argument, wxqc_flatline(&v, &t, 1, 0, &f));
}

test "a single outlier among steady readings is a spike, its neighbours are not" {
    const v = [_]f64{ 10.1, 10.3, 9.9, 10.2, 25.0, 10.0, 10.4, 9.8, 10.1 };
    var f: [9]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_spike(&v, 9, 4, 4, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 0, 0, 0, flag_spike, 0, 0, 0, 0 }, &f);
}

test "a steady trend has no spikes" {
    var v: [24]f64 = undefined;
    for (&v, 0..) |*x, i| x.* = @as(f64, @floatFromInt(i)) * 0.5;
    var f: [24]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_spike(&v, 24, 3, 4, &f));
    for (f) |x| try testing.expectEqual(@as(u8, 0), x);
}

test "too few neighbours means no verdict, missing readings are skipped" {
    const v = [_]f64{ 1, nan, 50, nan, 1 };
    var f: [5]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_spike(&v, 5, 2, 3, &f));
    try testing.expectEqualSlices(u8, &.{ 0, 0, 0, 0, 0 }, &f);
}

test "spike rejects a zero window, a window above 64 and a non-positive sigma" {
    const v = [_]f64{1};
    var f: [1]u8 = @splat(0);
    try testing.expectEqual(invalid_argument, wxqc_spike(&v, 1, 0, 3, &f));
    try testing.expectEqual(invalid_argument, wxqc_spike(&v, 1, 65, 3, &f));
    try testing.expectEqual(invalid_argument, wxqc_spike(&v, 1, 2, 0, &f));
}

test "readings outside the range are flagged, the limits are inside" {
    const v = [_]f64{ -41, -40, 20, 45, 45.5, nan };
    var f: [6]u8 = @splat(0);
    try testing.expectEqual(ok, wxqc_range(&v, 6, -40, 45, &f));
    try testing.expectEqualSlices(u8, &.{ flag_range, 0, 0, 0, flag_range, 0 }, &f);
    try testing.expectEqual(invalid_argument, wxqc_range(&v, 6, 1, 0, &f));
}
