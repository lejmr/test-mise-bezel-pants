#!/usr/bin/env python3
"""Rewrites the tagged history of mise-2026.12.2 into the tuned mise configuration, one commit per checkpoint.
make_now.py then turns it into mise-2026.12.15, which setup.sh unpacks ready made; this is how it came to be.

    make_tuned.py SOURCE_REPO TARGET_DIR [--reference DIR]

Only the configuration changes, the sources of every checkpoint stay as they are:
- `sources` name the member's own tree plus, with `^`, what it reads of the members it uses (mise >= 2026.12.8),
  instead of hand-written input groups that copy the dependency graph;
- root files are listed per ecosystem, not as `*`; README, variant.toml and .gitignore do not select anything;
- the workspace install tasks live in the root mise.toml, not in the files the templates come from;
- wxcalc and wxqc are stripped, so an unchanged library comes out byte-identical.
--reference compares cp-100 with a directory.
"""
import argparse, filecmp, os, re, shutil, subprocess, sys
from pathlib import Path

R = "{{ vars.root }}"
PY = f'"{R}/pyproject.toml", "{R}/uv.lock", "{R}/.python-version"'
JS = f'"{R}/package.json", "{R}/bun.lock", "{R}/biome.json", "{R}/tsconfig.base.json"'
UP_PY = '"^src/**", "^fastapi/**", "^zig_hocon/**", "!^**/*.zig"'
UP_JS = '"^src/**/*.{ts,css}", "!^**/*.test.ts", "^package.json", "^openapi.json"'
UP_ZIG = '"^build.zig", "^build.zig.zon", "^src/**", "^include/**"'
SOURCES = {
    "python-format": f'"**/*", "!@gitignore", {PY}', "python-lint": f'"**/*", "!@gitignore", {PY}',
    "python-typecheck": f'"**/*", {UP_PY}, "!@gitignore", {PY}',
    "python-test": f'"**/*", {UP_PY}, "!@gitignore", "^zig-out/lib/**", {PY}',
    "python-build": f'"**/*", "!@gitignore", "^zig-out/lib/**", {PY}',
    "web-format": f'"**/*", "!@gitignore", {JS}',
    **{f"web-{t}": f'"**/*", {UP_JS}, "!@gitignore", {JS}' for t in ("typecheck", "test", "build")},
    "zig-format": '"**/*", "!@gitignore"',
    "zig-build": f'"**/*", {UP_ZIG}, "!@gitignore"', "zig-test": f'"**/*", {UP_ZIG}, "!@gitignore"',
}
HEAD = {
    "python": """# Python members (uv workspace): tasks.<name>.extends = "python-<name>" in the member's mise.toml
# sources: the member's tree without what git ignores, the root's Python files and, with `^`, the members it uses:
# their package directories for typecheck and test, the Zig libraries copied in for test and build.
# The checks wait for the test, which deletes and rewrites files in the tree (fastapi's log.txt): a snapshot of the
# sources taken meanwhile goes stale
""",
    "web": """# Web members (Bun workspace): tasks.<name>.extends = "web-<name>" in the member's mise.toml
# sources: the member's tree without what git ignores, the root's web files and, with `^`, what it reads of the members
# it uses: TypeScript, CSS, package.json, and the APIs' openapi.json web-client generates its types from
""",
    "zig": """# Zig members: tasks.<name>.extends = "zig-<name>" in the member's mise.toml
# sources: the member's tree without what git ignores; build and test also, with `^`, the package (build.zig.zon
# .paths) of every member it imports
""",
}
VARS = """[vars]
# the repository root: the templates name its files in `sources`, for members one (wxmodel) or two (services/data-api)
# levels deep
root = "{{ config_root }}"

"""
INSTALL = """
# Install each workspace once per run, before any member's task. No sources: they run every time and so do not make the
# tasks after them run. Here rather than in .mise/conf.d/, whose files are sources of every task their templates define
"""


def split(text):
    """TOML text -> [(header or None, block text)], a block keeps the comment lines right above its header."""
    lines, blocks, start = text.splitlines(keepends=True), [], 0
    heads = [i for i, l in enumerate(lines) if re.match(r"^\[", l)]
    bounds = []
    for i in heads:
        j = i
        while j > 0 and lines[j - 1].startswith("#"):
            j -= 1
        bounds.append((j, lines[i].strip().strip("[]")))
    if not bounds:
        return [(None, text)]
    blocks.append((None, "".join(lines[:bounds[0][0]])))
    for n, (j, name) in enumerate(bounds):
        end = bounds[n + 1][0] if n + 1 < len(bounds) else len(lines)
        blocks.append((name, "".join(lines[j:end])))
    return blocks


def conf(path):
    kind, moved, out = path.stem, [], []
    for name, block in split(path.read_text()):
        if name is None:
            out.append(HEAD[kind] + "\n")
        elif name.startswith("tasks."):
            moved.append(block.rstrip("\n") + "\n")
        else:
            t = name.removeprefix("task_templates.")
            if t in SOURCES:
                block, n = re.subn(r"^sources = .*$", lambda m: f"sources = [{SOURCES[t]}]", block, flags=re.M)
                assert n == 1, (path, name)
            out.append(block)
    path.write_text("".join(out))
    return moved


def root_config(path, moved):
    out = []
    for name, block in split(path.read_text()):
        if name == "monorepo":
            block = block.replace("[monorepo]\n", '[monorepo]\naffected_ignore = ["/README.md", "/variant.toml", "/.gitignore"]\n')
        elif name == "settings":
            block = "\n".join(l for l in block.splitlines() if "experimental" not in l and "task_config.cascade" not in l) + "\n"
            if re.fullmatch(r"\s*\[settings\]\s*", block):
                continue
        elif name and name.startswith("task_config"):
            continue
        elif name == "tools":
            block = VARS + block
        out.append(block)
    text = "".join(out)
    if moved:
        text = text.rstrip("\n") + "\n" + INSTALL + "\n".join(moved)
    path.write_text(text)


def transform(tree):
    moved = []
    for name in ("python", "web"):
        p = tree / ".mise/conf.d" / f"{name}.toml"
        if p.exists():
            moved += conf(p)
    if (p := tree / ".mise/conf.d/zig.toml").exists():
        assert conf(p) == []
    root_config(tree / "mise.toml", moved)
    for m in ("wxcalc", "wxqc"):
        p = tree / m / "build.zig"
        if p.exists() and ".strip" not in p.read_text():
            s = p.read_text()
            s, n = re.subn(r"^(\s*)\.optimize = optimize,\n", r"\1.optimize = optimize,\n\1.strip = optimize != .debug,\n", s, count=1, flags=re.M)
            assert n == 1, p
            p.write_text(s)


def git(repo, *a, **k):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True, **k).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path); ap.add_argument("target", type=Path); ap.add_argument("--reference", type=Path)
    a = ap.parse_args()
    if a.target.exists():
        sys.exit(f"{a.target} exists")
    subprocess.run(["git", "init", "-q", "-b", "main", str(a.target)], check=True)
    git(a.target, "config", "user.name", git(a.source, "log", "-1", "--format=%an", "cp-100").strip())
    git(a.target, "config", "user.email", git(a.source, "log", "-1", "--format=%ae", "cp-100").strip())
    for n in range(101):
        rev = f"cp-{n:03d}"
        for p in a.target.iterdir():
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        tar = subprocess.run(["git", "-C", str(a.source), "archive", rev], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", str(a.target)], input=tar, check=True)
        if n:
            transform(a.target)
        git(a.target, "add", "-A", "-f")
        subject, date = git(a.source, "log", "-1", "--format=%s%n%aI", rev).strip().split("\n")
        git(a.target, "commit", "-q", "--allow-empty", "-m", subject, env={**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
        git(a.target, "tag", rev)
    # the runner copies it into its clone; without it fastapi's coverage/ (ignored only from cp-014) makes tests stale
    shutil.copyfile(a.source / ".git/info/exclude", a.target / ".git/info/exclude")
    if a.reference:
        diff = subprocess.run(["diff", "-r", "-x", ".git", str(a.target), str(a.reference)], capture_output=True, text=True).stdout
        print(diff or f"cp-100 is identical to {a.reference}")


if __name__ == "__main__":
    main()
