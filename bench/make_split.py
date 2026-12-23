#!/usr/bin/env python3
"""mise-after -> the same history with the root's ruff and ty settings in ruff.toml and ty.toml.

    make_split.py SOURCE_REPO TARGET_DIR

They are then no longer part of pyproject.toml, so changing them does not make the tests of every Python member stale. Only
the tasks that read them name the new files in `sources`.
"""
import os, re, shutil, subprocess, sys
from pathlib import Path
from make_tuned import git, split

R = "{{ vars.root }}"


def move(tree):
    p = tree / "pyproject.toml"
    if not p.exists():
        return
    keep, moved = [], {"ruff": [], "ty": []}
    for name, block in split(p.read_text()):
        m = re.fullmatch(r"tool\.(ruff|ty)((?:\..*)?)", name or "")
        if not m:
            keep.append(block)
            continue
        head = f"[tool.{m[1]}{m[2]}]\n"
        assert head in block
        moved[m[1]].append(block.replace(head, f"[{m[2][1:]}]\n" if m[2] else "").strip("\n") + "\n")
    if not any(moved.values()):
        return
    p.write_text("".join(keep).rstrip("\n") + "\n")
    for tool, blocks in moved.items():
        assert blocks
        (tree / f"{tool}.toml").write_text("\n".join(blocks))
    c = tree / ".mise/conf.d/python.toml"
    if not c.exists():  # no Python member yet
        return
    out = []
    for name, block in split(c.read_text()):
        tool = {"python-format": "ruff", "python-lint": "ruff", "python-typecheck": "ty"}.get((name or "").removeprefix("task_templates."))
        if tool:
            old = f'"{R}/pyproject.toml", '
            assert block.count(old) == 1, name
            block = block.replace(old, f'{old}"{R}/{tool}.toml", ')
        out.append(block)
    c.write_text("".join(out))


def main():
    src, dst = map(Path, sys.argv[1:3])
    if dst.exists():
        sys.exit(f"{dst} exists")
    subprocess.run(["git", "clone", "-q", "--no-tags", str(src), str(dst)], check=True)
    git(dst, "checkout", "-q", "--orphan", "next")
    for k in ("name", "email"):
        git(dst, "config", f"user.{k}", git(src, "log", "-1", f"--format=%a{k[0]}", "cp-100").strip())
    for n in range(101):
        rev = f"cp-{n:03d}"
        for p in dst.iterdir():
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        tar = subprocess.run(["git", "-C", str(src), "archive", rev], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", str(dst)], input=tar, check=True)
        move(dst)
        git(dst, "add", "-A", "-f")
        subject, date = git(src, "log", "-1", "--format=%s%n%aI", rev).strip().split("\n")
        git(dst, "commit", "-q", "--allow-empty", "-m", subject, env={**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
        git(dst, "tag", rev)
    git(dst, "branch", "-D", "main")
    git(dst, "branch", "-m", "main")
    git(dst, "remote", "remove", "origin")
    shutil.copyfile(src / ".git/info/exclude", dst / ".git/info/exclude")


if __name__ == "__main__":
    main()
