"""A Bun workspace member: the checks of native.py, each one the native command run by tools/bun/run.sh in a scratch
copy of the files it reads. Bun is opaque to Bazel: the macro is the only place that says which files those are."""

load("@rules_shell//shell:sh_test.bzl", "sh_test")

_RUN = "//tools/bun:run.sh"
_TOOLS = ["@bun//:bun", "@web_deps//:bun.lock"]

# native.py `web`, run in the member's directory
_CHECKS = {
    "format": ["bun", "x", "biome", "check", "."],
    "typecheck": ["bun", "run", "typecheck"],
    "test": ["bun", "test"],
}

def web_member(deps = [], checks = ["format", "typecheck", "test", "build"]):
    """Filegroup `<dir>` (the member's sources and those of its dependencies), tests `format`, `typecheck`, `test`,
    `build` (`bun run build`, dist/ packed into dist.tar).

    Args:
        deps: workspace members (`//web-ui`) and files of other members (`//services/data-api:openapi.json`) the commands read.
        checks: the member's checks (native.py `checks`).
    """
    member = native.package_name()
    name = member.split("/")[-1]

    # What a dependent reads of this member, its own dependencies included (web-user's typecheck generates
    # web-client's types from the APIs' openapi.json). Generated code, dist/ and node_modules/ are not sources.
    native.filegroup(
        name = name,
        srcs = native.glob(["src/**", "*.json", "*.ts", "*.html"], exclude = ["src/generated/**"], allow_empty = True) + deps,
        visibility = ["//visibility:public"],
    )
    files = [":" + name, "//:bun_workspace"]
    paths = ["$(rootpaths {})".format(f) for f in files]
    for check, cmd in _CHECKS.items():
        if check in checks:
            sh_test(
                name = check,
                srcs = [_RUN],
                args = ["$(rootpath @bun//:bun)", "$(rootpath @web_deps//:bun.lock)", member, "-"] + paths + ["--"] + cmd,
                data = files + _TOOLS,
            )
    if "build" in checks:
        native.genrule(
            name = "build",
            srcs = files,
            outs = ["dist.tar"],
            cmd = " ".join(["$(execpath {})".format(_RUN), "$(execpath @bun//:bun)", "$(execpath @web_deps//:bun.lock)", member, "$@"] +
                           ["$(execpaths {})".format(f) for f in files] + ["--", "bun", "run", "build"]),
            tools = [_RUN] + _TOOLS,
        )
