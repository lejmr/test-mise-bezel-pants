# BUILD prelude (pants.toml build_file_prelude_globs). Pants has no Zig backend: Zig runs in sandboxed shell commands.

# Zig comes from the release archive Pants fetched and checked (//tools:zig-<version>), unpacked once into Pants' named
# caches: the unpacked toolchain as a Pants output costs ~3 s a process to materialize in the sandbox (and its unpack
# reruns in every run without the local cache). The global cache (the compiled build runner; ~30 s a fresh sandbox) is
# there too. test_shell_command has no named-cache field, so the path is spelled out; `ln -sn` publishes a finished
# unpack atomically.
ZIG_ENV = (
    'C="${{XDG_CACHE_HOME:-$HOME/.cache}}/pants/named_caches"; Z="$C/zig-{version}"; '
    '[ -x "$Z/zig" ] || {{ mkdir -p "$Z.$$" '
    '&& tar -xf {{chroot}}/tools/zig-{version}.tar.xz --strip-components=1 -C "$Z.$$" '
    '&& ln -sn "$Z.$$" "$Z" || rm -rf "$Z.$$"; }}; '
    'export PATH="$Z:$PATH" ZIG_GLOBAL_CACHE_DIR="$C/zig"; '
)


def toolchain(tool, version, extension, **downloads):
    """The release archive of a tool, per platform (url, size, sha256): //tools:<tool>-<version>."""
    filename = f"{tool}-{version}.{extension}"
    file(
        name=f"{tool}-{version}",
        source=per_platform(**{p: http_source(u, len=n, sha256=s, filename=filename) for p, (u, n, s) in downloads.items()}),
    )


def zig_member(version="0.17.1", dependencies=()):
    """A Zig package, its native checks run in its directory over all of its files: `fmt` (zig fmt --check; a test,
    as a linter it could not reach the named caches), `test` (zig build test) and `build` (zig build
    -Doptimize=ReleaseFast, `pants package`). `dependencies`: the sources of its build.zig.zon path dependencies."""
    files(name="sources", sources=["**/*", "!BUILD"])
    common = dict(
        execution_dependencies=[":sources", f"//tools:zig-{version}", *dependencies],
        tools=["mkdir", "tar", "ln", "rm", "sh"],  # sh: hocon's build.zig runs the CLI through it
        extra_env_vars=["HOME", "XDG_CACHE_HOME"],
        timeout=900,
    )
    env = ZIG_ENV.format(version=version)
    test_shell_command(name="fmt", command=env + "zig fmt --check .", **common)
    test_shell_command(name="test", command=env + "zig build test --summary all", **common)
    package_shell_command(
        name="build", command=env + "zig build -Doptimize=ReleaseFast", output_directories=["zig-out"], **common
    )


def zig_output(name, member, command, outputs, version="0.17.1", dependencies=()):
    """Files a Zig member builds for a Python member that loads them through ctypes (`outputs`, paths from the repo
    root, where the Python member's own build puts them natively). `command` runs in the Zig member's directory,
    `dependencies` as in zig_member."""
    shell_command(
        name=name,
        command=f"cd {member} && " + ZIG_ENV.format(version=version) + command,
        workdir="/",
        output_files=list(outputs),
        execution_dependencies=[f"//{member}:sources", f"//tools:zig-{version}", *dependencies],
        tools=["mkdir", "tar", "ln", "rm", "cp"],
        extra_env_vars=["HOME", "XDG_CACHE_HOME"],
        timeout=900,
    )


TESTS = ("tests/**/test_*.py", "tests/**/*_test.py")


def python_member(src_layout=True, sources=(), dist=None, typecheck=True, lint=True, root_config=True,
                  test_utils=False, package=True, ty_args=(), dependencies=(), test_dependencies=()):
    """A uv workspace member: its tests (tests/, pytest's default names), other .py files outside src/ (`sources`,
    with `dependencies`), and its wheel, built by its own build backend from pyproject.toml (`pants package`, like `uv
    build --wheel`). A src layout has its own BUILD in src/: Pants takes a target's source root from the directory of
    its BUILD file (`python_package`). `typecheck="sources"`: ty on the package only, not the tests; `lint=False`: no
    ruff; `root_config=False`: ruff and ty do not read the root pyproject.toml; `test_utils`: tests/ has conftest.py
    or helper modules (a glob that matches nothing is a warning); `package=False`: no wheel (`[tool.uv] package =
    false`); `ty_args`: of `ty check` (pants-plugins/ty_check)."""
    files(name="project", sources=["pyproject.toml", "README.md", "LICENSE*", "setup.py", "openapi.json"])
    lib = [f"{build_file_dir()}/src"] if src_layout else []
    no_ruff = dict(skip_ruff_check=not lint, skip_ruff_format=not lint)
    config = ["//:config"] if root_config else []
    if sources:
        python_sources(
            name="src",
            sources=[*sources, "!tests/**"],
            dependencies=[*config, *dependencies],
            skip_ty=not typecheck,
            ty_args=ty_args,
            **no_ruff,
        )
        lib.append(":src")
    test_checks = dict(skip_ty=typecheck is not True, ty_args=ty_args, **no_ruff)
    if test_utils:
        python_test_utils(
            name="test_utils", sources=["tests/**/*.py", *(f"!{t}" for t in TESTS)], dependencies=config, **test_checks
        )
    python_tests(
        name="tests",
        sources=list(TESTS),
        dependencies=[":project", "//tools:member_cwd", *config, *test_dependencies],
        # One pytest run for many files, as natively (a file whose tests all skip at import alone exits 5)
        batch_compatibility_tag=str(build_file_dir()),
        **test_checks,
    )
    if not package:
        return
    python_distribution(
        name="dist",
        dependencies=[":project", *lib],
        provides=python_artifact(name=dist or build_file_dir().name),
        generate_setup=False,
        sdist=False,
    )


def python_package(dependencies=()):
    """src/ of a src-layout member, in a BUILD of its own (the source root, see python_member)."""
    python_sources(sources=["**/*.py"], dependencies=["//:config", *dependencies])


# Pants' JavaScript backend knows Node with npm, pnpm and yarn, not Bun: Bun runs in sandboxed shell commands like Zig,
# unpacked once into the named caches. Every process installs the workspace into its sandbox (`bun install
# --frozen-lockfile` from Bun's cache in the named caches, ~50 ms): Bun accepts a pruned workspace, so a sandbox holds
# only the member and the members it depends on, and a change of one member's package.json selects no other member.
BUN_ENV = (
    'C="${{XDG_CACHE_HOME:-$HOME/.cache}}/pants/named_caches"; B="$C/bun-{version}"; '
    '[ -x "$B/bun" ] || {{ mkdir -p "$B.$$" && unzip -qjo {{chroot}}/tools/bun-{version}.zip -d "$B.$$" '
    '&& ln -sn "$B.$$" "$B" 2>/dev/null || rm -rf "$B.$$"; }}; '
    'export PATH="$B:$PATH" BUN_INSTALL_CACHE_DIR="$C/bun-install" HOME="{{chroot}}/.home" DO_NOT_TRACK=1; '
    '(cd {{chroot}} && bun install --frozen-lockfile --silent) && '
)
WEB_CHECKS = (("format", "bun x biome check ."), ("typecheck", "bun run typecheck"), ("test", "bun test"))


def web_member(checks=("format", "typecheck", "test", "build"), dependencies=(), version="1.4.5"):
    """A member of the Bun workspace, its native checks (native.py) run in its directory: tests `format`, `typecheck`,
    `test` and `build` (`bun run build`, `pants package`, dist/). `dependencies`: the members (`//<dir>:sources`) and
    files it reads."""
    files(name="sources", sources=["**/*", "!BUILD"], dependencies=list(dependencies))
    common = dict(
        execution_dependencies=[":sources", "//:web", f"//tools:bun-{version}"],
        tools=["mkdir", "unzip", "ln", "rm"],
        extra_env_vars=["HOME", "XDG_CACHE_HOME"],
        timeout=600,
    )
    env = BUN_ENV.format(version=version)
    for check in checks:
        if check == "build":
            package_shell_command(
                name="build", command=env + "bun run build", output_directories=["dist"], **common
            )
        else:
            test_shell_command(name=check, command=env + dict(WEB_CHECKS)[check], **common)
