"""What runner.py needs to know about each tool: its launcher, an environment with caches of its own, how to read its
output, and the dependency graph of the members.

Every cache a tool fills lives under the work directory of the run, so the first run is a cold start and nothing of the
machine's own caches is read or written. The launchers (mise, Bazelisk, the Pants launcher) come from setup.sh;
everything they fetch is pinned in the variant's repository.
"""

import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / "repos"
WORK = Path("/tmp/maxi/variants")
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
LAUNCHERS = {
    "mise": shutil.which("mise") or str(HERE / "tools/mise-2026.12.15/mise"),  # run.sh puts the measured version first on PATH
    "bazel": str(HERE / "tools/bazelisk"),
    "pants": str(HERE / "tools/pants"),  # scie-pants
}
KINDS = {"mise": "mise", "bazel": "bazel", "pants": "pants"}


def kind(variant: str) -> str:
    return KINDS[variant]


def repo(variant: str) -> Path:
    return ROOT / variant


def environment(variant: str) -> dict:
    cache = WORK / variant
    bin_dir = cache / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    env = {"HOME": str(Path.home()), "TERM": "dumb", "NO_COLOR": "1", "LANG": "C.UTF-8", "DO_NOT_TRACK": "1",
           "PATH": f"{bin_dir}:{SYSTEM_PATH}"}
    if kind(variant) == "mise":
        link = bin_dir / "mise"
        env.update(MISE_DATA_DIR=str(cache / "mise-data"), MISE_CACHE_DIR=str(cache / "mise-cache"),
                   MISE_STATE_DIR=str(cache / "mise-state"), MISE_CONFIG_DIR=str(cache / "mise-config"),
                   MISE_YES="1", MISE_TRUSTED_CONFIG_PATHS=str(repo(variant)),
                   UV_CACHE_DIR=str(cache / "uv-cache"), UV_PYTHON_INSTALL_DIR=str(cache / "uv-python"),
                   BUN_INSTALL_CACHE_DIR=str(cache / "bun-cache"), ZIG_GLOBAL_CACHE_DIR=str(cache / "zig-cache"))
    elif kind(variant) == "bazel":
        # `bazel` is Bazelisk with an output root of its own (a wrapper, because the flag goes before the command)
        link = bin_dir / "bazel"
        script = f'#!/bin/sh\nexec "{LAUNCHERS["bazel"]}" --output_user_root="{cache / "bazel-root"}" "$@"\n'
        if not link.exists() or link.read_text() != script:
            link.write_text(script)
            link.chmod(0o755)
        env.update(BAZELISK_HOME=str(cache / "bazelisk"))
        return env
    else:
        link = bin_dir / "pants"
        env.update(XDG_CACHE_HOME=str(cache / "xdg"), SCIE_BASE=str(cache / "scie"))
    if not link.exists():
        link.symlink_to(LAUNCHERS[kind(variant)])
    return env


def work(variant: str, out: str) -> str:
    """How much the tool really ran, from its own output."""
    out = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", out)
    if kind(variant) == "bazel":
        m = re.search(r"Executed (\d+) out of (\d+) tests", out)
        return f"{m.group(1)}/{m.group(2)} tests ran" if m else ""
    if kind(variant) == "pants":
        done = re.findall(r"succeeded in [\d.]+s( \(cached[^)]*\)| \(memoized\))?\.", out)
        return f"{sum(1 for d in done if not d)}/{len(done)} targets ran" if done else ""
    ran = len(re.findall(r"^\[[^\]]+\] \$ ", out, re.M))
    return f"{ran} tasks ran" if ran else ""


def dependents(graph: dict, names: set[str], files: set[str] | None = None) -> set[str]:
    """The members and everything that depends on them. With `files` (the change), an edge `via` one file of a member
    counts only when that file changed; without, every edge counts (the most a selection may reach)."""
    def uses(spec: dict, found: set[str]) -> bool:
        for d in spec.get("deps", []):
            on = d if isinstance(d, str) else d["on"]
            if on in found and (files is None or isinstance(d, str)
                                or f"{graph[on].get('dir', on)}/{d['via']}" in files):
                return True
        return False

    found = set(names)
    while True:
        more = {n for n, spec in graph.items() if n not in found and uses(spec, found)}
        if not more:
            return found
        found |= more


def address_dir(address: str) -> str:
    """dir/file.py:target, dir/file.py, dir:target, dir -> dir"""
    path = address.split(":")[0].lstrip("/")
    return path.rsplit("/", 1)[0] if "." in path.rsplit("/", 1)[-1] else path
