"""`zig fmt --check` as a test: rules_zig has no format rule."""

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
