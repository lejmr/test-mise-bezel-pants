"""`zig fmt --check` and `zig build <step>` as tests: rules_zig has neither."""

def _zig_fmt_test_impl(ctx):
    # The Zig of the toolchain, so a member on another Zig version wraps this in zig_configure_test(zig_version = ...).
    toolchain = ctx.toolchains["@rules_zig//zig:toolchain_type"]
    script = ctx.actions.declare_file(ctx.label.name + ".sh")
    ctx.actions.write(script, "#!/bin/sh\nexec {} fmt --check {}\n".format(
        toolchain.zigtoolchaininfo.zig_exe.file.short_path,
        " ".join([f.short_path for f in ctx.files.srcs]),
    ), is_executable = True)
    return DefaultInfo(executable = script, runfiles = ctx.runfiles(ctx.files.srcs, transitive_files = toolchain.default.files))

zig_fmt_test = rule(
    implementation = _zig_fmt_test_impl,
    attrs = {"srcs": attr.label_list(allow_files = [".zig", ".zon"])},
    test = True,
    toolchains = ["@rules_zig//zig:toolchain_type"],
)

def _zig_build_test_impl(ctx):
    toolchain = ctx.toolchains["@rules_zig//zig:toolchain_type"]
    info = toolchain.zigtoolchaininfo
    package = ctx.label.package
    script = ctx.actions.declare_file(ctx.label.name + ".sh")

    # A real copy of the package: through the runfiles symlinks build.zig would resolve to the source tree. Zig's
    # caches are rules_zig's (content-addressed, outside the sandbox), so an unchanged step is reused as natively.
    ctx.actions.write(script, """#!/bin/sh
set -eu
zig="$PWD/{zig}"
mkdir "$TEST_TMPDIR/src"
cp -RL {package}/. "$TEST_TMPDIR/src"
cd "$TEST_TMPDIR/src"
exec "$zig" build {step} --summary all --cache-dir {cache} --global-cache-dir {cache}
""".format(zig = info.zig_exe.file.short_path, package = package, step = ctx.attr.step, cache = info.zig_cache), is_executable = True)
    return DefaultInfo(executable = script, runfiles = ctx.runfiles(ctx.files.srcs, transitive_files = toolchain.default.files))

# rules_zig builds modules, libraries and binaries, but the steps build.zig adds to `test` (a binary run on files and
# checked against expected output, a C program linked against the library) have no Bazel equivalent short of
# translating them by hand. This runs build.zig itself: `zig build test --summary all` as natively.
zig_build_test = rule(
    implementation = _zig_build_test_impl,
    attrs = {
        "srcs": attr.label_list(allow_files = True, doc = "Every file of the package that build.zig reads."),
        "step": attr.string(default = "test"),
    },
    test = True,
    toolchains = ["@rules_zig//zig:toolchain_type"],
)
