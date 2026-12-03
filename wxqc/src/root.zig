//! Quality control of observation series: each check marks the readings it finds suspicious. A missing reading is
//! NaN and is never flagged. Flags are bits, so one reading can carry several.
const std = @import("std");
const wxcalc = @import("wxcalc");

pub const flag_step: u8 = 1;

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
