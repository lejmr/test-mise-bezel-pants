"""A uv workspace member `<dir>/src/<name>` (or `<dir>/<name>`) with tests in `<dir>/tests`: its library and the
checks of native.py. A member without a package (`[tool.uv] package = false`) has only its tests and their checks."""

load("@aspect_rules_py//py:defs.bzl", "py_library", "py_pytest_test", "py_test")
load("@rules_python//python:packaging.bzl", "py_wheel")

def py_member(name, version = None, deps = [], data = [], test_deps = [], test_data = [], src = "src", checks = ["format", "lint", "typecheck", "test", "build"], typecheck = ["."], platform = "any", package = True, entry_points = {}):
    """Library `name`, tests `test`, `format`, `lint`, `typecheck` (ruff and ty), wheel `build`.

    Args:
        name: the import package, also the library target (what uv.override_package in MODULE.bazel points to).
        version: of the wheel, py_wheel does not read pyproject.toml.
        deps: of the library, first-party labels and third-party `@pypi//<name>`.
        data: runtime files of the library (a native library it loads), also packed into the wheel.
        test_deps: what the tests import besides the library and pytest.
        test_data: files the tests read besides `tests/**` (the tests' working directory is the member's, as natively).
        src: the directory holding the package, "." when it is the member's directory itself.
        checks: the member's checks (native.py `checks`).
        typecheck: what `ty check` is given (native.py `commands`).
        platform: the wheel's platform tag, for a wheel with a native library inside.
        entry_points: of the wheel, `[project.scripts]` as {"console_scripts": ["wx = wxcli.main:main"]} (py_wheel does
            not read pyproject.toml).
        package: False for `[tool.uv] package = false`, a member with no library and no wheel: its tests and checks
            take `deps` directly (`name` is then only the member's name).
    """
    member = native.package_name()
    if package:
        py_library(
            name = name,
            srcs = native.glob(["{}/{}/**/*.py".format(src, name).removeprefix("./")]),
            data = data,
            imports = [src],
            visibility = ["//visibility:public"],
            deps = deps,
        )
        libs = [":" + name]
    else:
        libs = deps
    if "test" in checks:
        py_pytest_test(
            name = "test",
            srcs = native.glob(["tests/**/test_*.py"]),
            chdir = member,
            data = native.glob(["tests/**"], exclude = ["tests/**/test_*.py"], allow_empty = True) + ["pyproject.toml"] + test_data,
            # native.py runs `pytest -q`; rules_py's driver passes --verbose, which made fastapi's 5178 tests 50 % slower
            pytest_args = ["-q"],
            deps = libs + ["@pypi//pytest"] + test_deps,
        )

    # ruff and ty: the wheels from uv.lock run by tool_runner.py over the member's files
    files = native.glob(["**/*.py", "**/*.pyi"], allow_empty = True) + ["pyproject.toml", "//:pyproject.toml"]
    for check, tool, args, check_deps in [
        ("format", "ruff", ["format", "--check", "."], []),
        ("lint", "ruff", ["check", "."], libs),
        ("typecheck", "ty", ["check"] + typecheck, libs + ["@pypi//pytest"] + test_deps),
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
    if "build" in checks and package:
        # `uv build --wheel`; py_wheel takes the .py files of the library, its data only when listed again (as rules)
        if data:
            native.filegroup(name = "wheel_data", srcs = data)
        py_wheel(
            name = "build",
            distribution = name,
            entry_points = entry_points,
            platform = platform,
            python_tag = "py3",
            strip_path_prefixes = [(member + "/" + src).removesuffix("/.")],
            twine_binary = None,  # no `.publish` target, which would fetch twine for nothing
            version = version,
            deps = libs + ([":wheel_data"] if data else []),
        )
