"""Bun for Bazel. No ruleset runs Bun (rules_js takes pnpm/npm/yarn lockfiles), so this is a hand-written, opaque setup:

  @bun        the pinned Bun binary (sha256 per host platform)
  @web_deps   `bun install --frozen-lockfile` over the manifests of the Bun workspace, run once by a repository rule

Biome, tsc, openapi-typescript and Vite come from node_modules, pinned by bun.lock (integrity hashes), as natively.
"""

_BUN_VERSION = "1.4.5"  # keep equal to package.json "packageManager"

_BUN_SHA256 = {
    "darwin-aarch64": "b5d6bc2e13caf14e57c89661e89efd073ff16165b41bfe43882616410609cd10",
    "darwin-x64": "a4972e778cce4b6a194d7d289f326aa61576d71d80b7a53e9da2f3739566e5fd",
    "linux-aarch64": "18656a3bf0ea5641f5796ae4213b75255579a70a0fded2f337933785568cdf84",
    "linux-x64": "94559b3b528995a49452f9f2404cec74f2efd7d06e0a000a8cd214b02c3666eb",
}

def _bun_impl(rctx):
    os = "darwin" if rctx.os.name.startswith("mac") else "linux"
    arch = "aarch64" if rctx.os.arch in ("aarch64", "arm64") else "x64"
    key = "{}-{}".format(os, arch)
    rctx.download_and_extract(
        url = "https://github.com/oven-sh/bun/releases/download/bun-v{}/bun-{}.zip".format(_BUN_VERSION, key),
        sha256 = _BUN_SHA256[key],
        stripPrefix = "bun-" + key,
    )
    rctx.file("BUILD.bazel", 'exports_files(["bun"], visibility = ["//visibility:public"])\n')

_bun = repository_rule(implementation = _bun_impl)

def _web_deps_impl(rctx):
    # Only the manifests and the lock, so a change of a source file does not reinstall.
    for label in rctx.attr.manifests + [rctx.attr.lockfile]:
        rctx.file("/".join([p for p in [label.package, label.name] if p]), rctx.read(label))

    # Bun's caches and global config live in the user's home; keep them inside this repository and drop them after.
    tmp = rctx.path(".install")
    env = {"HOME": str(tmp), "XDG_CONFIG_HOME": str(tmp), "BUN_INSTALL_CACHE_DIR": str(tmp) + "/cache", "DO_NOT_TRACK": "1"}
    res = rctx.execute([rctx.path(rctx.attr.bun), "install", "--frozen-lockfile"], environment = env, timeout = 600)
    rctx.delete(tmp)
    if res.return_code != 0:
        fail("bun install failed:\n" + res.stdout + res.stderr)

    # Bazel does not see node_modules: a glob follows the symlinks of Bun's isolated linker (1 728 files become 5 238
    # at cp-046, every one of them a runfile of every check) and breaks the workspace links. The commands find it next
    # to bun.lock, which stands for its content (tools/bun/run.sh).
    rctx.file("BUILD.bazel", 'exports_files(["bun.lock"], visibility = ["//visibility:public"])\n')

_web_deps = repository_rule(
    implementation = _web_deps_impl,
    attrs = {
        "bun": attr.label(allow_single_file = True),
        "manifests": attr.label_list(allow_files = True),
        "lockfile": attr.label(allow_single_file = True),
    },
)

def _bun_ext_impl(mctx):
    _bun(name = "bun")

    # The workspace members are the ones the root package.json names (each one a Bazel package with package.json).
    root = Label("//:package.json")
    members = json.decode(mctx.read(root)).get("workspaces", [])
    _web_deps(
        name = "web_deps",
        bun = "@bun//:bun",
        manifests = [root] + [Label("//{}:package.json".format(m)) for m in members],
        lockfile = Label("//:bun.lock"),
    )

    # A function of package.json alone: kept out of MODULE.bazel.lock, which would otherwise change with every
    # edit of the root package.json.
    return mctx.extension_metadata(reproducible = True)

bun_ext = module_extension(implementation = _bun_ext_impl)
