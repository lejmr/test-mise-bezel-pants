const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});
    const wxcalc = b.dependency("wxcalc", .{ .target = target, .optimize = optimize });

    const mod = b.addModule("wxqc", .{
        .root_source_file = b.path("src/root.zig"),
        .target = target,
        .optimize = optimize,
        .strip = optimize != .debug,
        .imports = &.{.{ .name = "wxcalc", .module = wxcalc.module("wxcalc") }},
    });

    const lib = b.addLibrary(.{
        .name = "wxqc",
        .linkage = .dynamic,
        .root_module = mod,
    });
    lib.installHeader(b.path("include/wxqc.h"), "wxqc.h");
    b.installArtifact(lib);

    const tests = b.addTest(.{ .root_module = mod });
    const test_step = b.step("test", "Run unit tests");
    test_step.dependOn(&b.addRunArtifact(tests).step);
}
