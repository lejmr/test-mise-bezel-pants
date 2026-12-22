const std = @import("std");

pub fn build(b: *std.Build) void {
    const mod = b.createModule(.{
        .root_source_file = b.path("src/dew.zig"),
        .target = b.standardTargetOptions(.{}),
        .optimize = b.standardOptimizeOption(.{}),
        .strip = true, // no debug info: a moved line or a new comment leaves the library byte-identical
    });
    b.installArtifact(b.addLibrary(.{ .name = "calc", .linkage = .dynamic, .root_module = mod }));

    const tests = b.addTest(.{ .root_module = mod });
    b.step("test", "Run the unit tests").dependOn(&b.addRunArtifact(tests).step);
}
