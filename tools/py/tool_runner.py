"""Runs ruff or ty from uv.lock on one member, like `uv run ruff check .` in the member directory.

Usage: tool_runner.py <wheel of ruff or ty> <member dir> <tool args...>

rules_py installs no wheel scripts, so the binary is unpacked from the wheel. The runfiles tree is symlinks with the
venv of this test inside the member, so the tool runs in a scratch root of the repository's layout with real files:
the root pyproject.toml, the member, and the src directories of the first-party libraries on sys.path (ruff tells
first-party imports by them, `src = ["*/src"]`). ty gets the venv of this test, which holds the dependencies, and the
copied import roots of the member.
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
            shutil.copytree(entry, root / entry.relative_to(here), dirs_exist_ok=True, copy_function=shutil.copyfile)
    # copyfile, not copy2: a read-only output (a native library) copied twice, as a src dir and in the member, would
    # not be writable the second time
    shutil.copytree(here / member, root / member, dirs_exist_ok=True, ignore=shutil.ignore_patterns("._*.venv"),
                    copy_function=shutil.copyfile)
    cmd = [str(binary), *args]
    if tool == "ty":
        # The venv's import paths of the member point into the runfiles, natively they are the checked files (editable
        # install): the copies come first, or a relative import in a package outside a src layout does not resolve.
        venv = Path(os.path.abspath(sys.prefix))  # inside the member in the runfiles too
        own = [e for e in map(Path, map(os.path.abspath, sys.path))
               if e.is_relative_to(here / member) and not e.is_relative_to(venv)]
        cmd += ["--python", sys.prefix] + [f"--extra-search-path={root / e.relative_to(here)}" for e in own]
    print("+", " ".join(cmd), f"(in {member})", flush=True)
    return subprocess.run(cmd, cwd=root / member).returncode


if __name__ == "__main__":
    sys.exit(main())
