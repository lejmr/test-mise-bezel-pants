#!/usr/bin/env python3
"""The last correction of the mise configuration. The input is what make_tuned.py makes of mise-2026.12.2, the output
is mise-2026.12.15: the same history where test and build do not list the root pyproject.toml in `sources`; format, lint and
typecheck, which read [tool.ruff] and [tool.ty] from it, still do.   make_now.py SOURCE_REPO TARGET_DIR"""
import os, shutil, subprocess, sys
from pathlib import Path
from make_tuned import git, split
OLD = '"{{ vars.root }}/pyproject.toml", '
def change(tree):
    c = tree / ".mise/conf.d/python.toml"
    if not c.exists(): return
    out = []
    for name, block in split(c.read_text()):
        if (name or "").removeprefix("task_templates.") in ("python-test", "python-build"):
            assert block.count(OLD) == 1, name
            block = block.replace(OLD, "")
        out.append(block)
    c.write_text("".join(out))
src, dst = map(Path, sys.argv[1:3])
subprocess.run(["git", "init", "-q", "-b", "main", str(dst)], check=True)
for k in ("name", "email"): git(dst, "config", f"user.{k}", git(src, "log", "-1", f"--format=%a{k[0]}", "cp-100").strip())
for n in range(101):
    rev = f"cp-{n:03d}"
    for p in dst.iterdir():
        if p.name != ".git": shutil.rmtree(p) if p.is_dir() else p.unlink()
    tar = subprocess.run(["git", "-C", str(src), "archive", rev], check=True, capture_output=True).stdout
    subprocess.run(["tar", "x", "-C", str(dst)], input=tar, check=True)
    change(dst); git(dst, "add", "-A", "-f")
    subject, date = git(src, "log", "-1", "--format=%s%n%aI", rev).strip().split("\n")
    git(dst, "commit", "-q", "--allow-empty", "-m", subject, env={**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}); git(dst, "tag", rev)
shutil.copyfile(src / ".git/info/exclude", dst / ".git/info/exclude")
