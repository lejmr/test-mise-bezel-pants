"""A uv workspace member `<dir>/src/<name>` with tests in `<dir>/tests`: its library and the checks of native.py."""

load("@aspect_rules_py//py:defs.bzl", "py_library", "py_pytest_test", "py_test")
load("@rules_python//python:packaging.bzl", "py_wheel")

def py_member(name, version, deps = [], test_deps = [], checks = ["format", "lint", "typecheck", "test", "build"]):
    """Library `name`, tests `test`, `format`, `lint`, `typecheck` (ruff and ty), wheel `build`.

    Args:
        name: the import package, also the library target (what uv.override_package in MODULE.bazel points to).
        version: of the wheel, py_wheel does not read pyproject.toml.
        deps: of the library, first-party labels and third-party `@pypi//<name>`.
        test_deps: what the tests import besides the library and pytest.
        checks: the member's checks (native.py `checks`).
    """
    member = native.package_name()
    lib = ":" + name
    py_library(
        name = name,
        srcs = native.glob(["src/**/*.py"]),
        imports = ["src"],
        visibility = ["//visibility:public"],
        deps = deps,
    )
    if "test" in checks:
        py_pytest_test(
            name = "test",
            srcs = native.glob(["tests/**/test_*.py"]),
            chdir = member,
            data = native.glob(["tests/**"], exclude = ["tests/**/test_*.py"], allow_empty = True) + ["pyproject.toml"],
            deps = [lib, "@pypi//pytest"] + test_deps,
        )

    # ruff and ty: the wheels from uv.lock run by tool_runner.py over the member's files
    files = native.glob(["**/*.py", "**/*.pyi"], allow_empty = True) + ["pyproject.toml", "//:pyproject.toml"]
    for check, tool, args, check_deps in [
        ("format", "ruff", ["format", "--check", "."], []),
        ("lint", "ruff", ["check", "."], [lib]),
        ("typecheck", "ty", ["check", "."], [lib, "@pypi//pytest"] + test_deps),
    ]:
        if check in checks:
            py_test(
                name = check,
                srcs = ["//tools/py:tool_runner.py"],
                args = ["$(rootpath @pypi//{}:whl)".format(tool), member] + args,
                data = files + ["@pypi//{}:whl".format(tool)],
                main = "//tools/py:tool_runner.py",
                deps = check_deps,
            )
    if "build" in checks:
        # `uv build --wheel`
        py_wheel(
            name = "build",
            distribution = name,
            python_tag = "py3",
            strip_path_prefixes = [member + "/src"],
            version = version,
            deps = [lib],
        )
