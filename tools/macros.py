# BUILD prelude (pants.toml build_file_prelude_globs). Pants has no Zig backend: Zig runs in sandboxed shell commands.

# Zig comes from the release archive Pants fetched and checked (//tools:zig-<version>), unpacked once into Pants' named
# caches: the unpacked toolchain as a Pants output costs ~3 s a process to materialize in the sandbox (and its unpack
# reruns in every run without the local cache). The global cache (the compiled build runner; ~30 s a fresh sandbox) is
# there too. test_shell_command has no named-cache field, so the path is spelled out; `ln -sn` publishes a finished
# unpack atomically.
ZIG_ENV = (
    'C="${{XDG_CACHE_HOME:-$HOME/.cache}}/pants/named_caches"; Z="$C/zig-{version}"; '
    '[ -x "$Z/zig" ] || {{ mkdir -p "$Z.$$" && tar -xf {{chroot}}/tools/zig-{version}.tar.xz --strip-components=1 -C "$Z.$$" '
    '&& ln -sn "$Z.$$" "$Z" || rm -rf "$Z.$$"; }}; '
    'export PATH="$Z:$PATH" ZIG_GLOBAL_CACHE_DIR="$C/zig"; '
)


def zig_toolchain(version, **downloads):
    """The Zig <version> release archive, per platform (url, size, sha256)."""
    file(
        name=f"zig-{version}",
        source=per_platform(**{p: http_source(u, len=n, sha256=s, filename=f"zig-{version}.tar.xz") for p, (u, n, s) in downloads.items()}),
    )


def zig_member(version="0.17.1"):
    """A Zig package, its native checks run in its directory over all of its files: `fmt` (zig fmt --check; a test,
    as a linter it could not reach the named caches), `test` (zig build test) and `build` (zig build
    -Doptimize=ReleaseFast, `pants package`)."""
    files(name="sources", sources=["**/*", "!BUILD"])
    common = dict(
        execution_dependencies=[":sources", f"//tools:zig-{version}"],
        tools=["mkdir", "tar", "ln", "rm"],
        extra_env_vars=["HOME", "XDG_CACHE_HOME"],
        timeout=900,
    )
    env = ZIG_ENV.format(version=version)
    test_shell_command(name="fmt", command=env + "zig fmt --check .", **common)
    test_shell_command(name="test", command=env + "zig build test --summary all", **common)
    package_shell_command(name="build", command=env + "zig build -Doptimize=ReleaseFast", output_directories=["zig-out"], **common)

