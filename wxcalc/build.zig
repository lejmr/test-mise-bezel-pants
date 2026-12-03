const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    // a module other Zig members import (`b.dependency("wxcalc", ...).module("wxcalc")`)
    const mod = b.addModule("wxcalc", .{
        .root_source_file = b.path("src/root.zig"),
        .target = target,
        .optimize = optimize,
        .strip = optimize != .debug,
    });

    const lib = b.addLibrary(.{
        .name = "wxcalc",
        .linkage = .dynamic,
        .root_module = mod,
    });
    lib.installHeader(b.path("include/wxcalc.h"), "wxcalc.h");
    b.installArtifact(lib);

    const tests = b.addTest(.{ .root_module = mod });
    const test_step = b.step("test", "Run unit tests");
    test_step.dependOn(&b.addRunArtifact(tests).step);
}
