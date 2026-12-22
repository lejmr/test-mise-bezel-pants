#!/usr/bin/env python3
"""One change each for the two variants that never got tuned, applied to every checkpoint of their history.

    make_fair.py pants SOURCE TARGET    Zig keeps its local cache between Pants sandboxes (mise and Bazel keep it too)
    make_fair.py bazel SOURCE TARGET    affected = the full check: `bazel test //...` and its cache decide what runs,
                                        instead of tools/affected.sh asking `bazel query` first
"""
import re, shutil, subprocess, sys
from pathlib import Path


def pants(t):
    p, a = t / "tools/macros.py", 'ZIG_GLOBAL_CACHE_DIR="$C/zig"; '
    if p.exists():
        s = p.read_text()
        assert a in s or "ZIG_GLOBAL" not in s, p
        p.write_text(s.replace(a, a.replace("; ", ' ZIG_LOCAL_CACHE_DIR="$C/zig-local"; ')))


def bazel(t):
    p = t / "variant.toml"
    s = p.read_text()
    full = re.search(r"^validate = (.*)$", s, re.M)[1]
    p.write_text(re.sub(r"^affected = .*$", lambda _: "affected = " + full, s, flags=re.M))


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout


def main():
    change, src, dst = {"pants": pants, "bazel": bazel}[sys.argv[1]], Path(sys.argv[2]), Path(sys.argv[3])
    if dst.exists():
        sys.exit(f"{dst} exists")
    subprocess.run(["git", "init", "-q", "-b", "main", str(dst)], check=True)
    git(dst, "config", "user.name", "bench"), git(dst, "config", "user.email", "bench@localhost")
    for n in range(101):
        rev = f"cp-{n:03d}"
        for p in dst.iterdir():
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
        tar = subprocess.run(["git", "-C", str(src), "archive", rev], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", str(dst)], input=tar, check=True)
        if n:
            change(dst)
        git(dst, "add", "-A", "-f"), git(dst, "commit", "-q", "--allow-empty", "-m", rev), git(dst, "tag", rev)


if __name__ == "__main__":
    main()
