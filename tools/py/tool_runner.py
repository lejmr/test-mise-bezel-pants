"""Runs ruff or ty from uv.lock on one member, like `uv run ruff check .` in the member directory.

Usage: tool_runner.py <wheel of ruff or ty> <member dir> <tool args...>

rules_py installs no wheel scripts, so the binary is unpacked from the wheel. The runfiles tree is symlinks with the
venv of this test inside the member, so the tool runs in a scratch root of the repository's layout with real files:
the root pyproject.toml, the member, and the src directories of the first-party libraries on sys.path (ruff tells
first-party imports by them, `src = ["*/src"]`). ty gets the venv of this test, which holds the dependencies.
"""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


def main() -> int:
    wheel, member, *args = sys.argv[1:]
    tmp, here = Path(os.environ["TEST_TMPDIR"]), Path.cwd()
    tool = Path(wheel).name.split("-")[0]
    with zipfile.ZipFile(wheel) as z:
        (script,) = [n for n in z.namelist() if n.endswith(f".data/scripts/{tool}")]
        binary = tmp / tool
        binary.write_bytes(z.read(script))
    binary.chmod(0o755)
    root = tmp / "root"
    root.mkdir()
    shutil.copy(here / "pyproject.toml", root)
    for entry in map(Path, map(os.path.abspath, sys.path)):
        if entry.name == "src" and entry.is_relative_to(here):
            shutil.copytree(entry, root / entry.relative_to(here), dirs_exist_ok=True)
    shutil.copytree(here / member, root / member, dirs_exist_ok=True, ignore=shutil.ignore_patterns("._*.venv"))
    cmd = [str(binary), *args] + (["--python", sys.prefix] if tool == "ty" else [])
    print("+", " ".join(cmd), f"(in {member})", flush=True)
    return subprocess.run(cmd, cwd=root / member).returncode


if __name__ == "__main__":
    sys.exit(main())
