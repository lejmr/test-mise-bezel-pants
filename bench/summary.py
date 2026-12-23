#!/usr/bin/env python3
"""Seconds and started test suites of a measurement.

    summary.py DIR      DIR holds one NAME.jsonl (or NAME.jsonl.xz) per walk, NAME-roundN when there were more rounds

Seconds are the sum of the affected and the full check over all checkpoints. With more rounds, "faster of the rounds"
takes the faster run of every single step. A suite is the tests of one member started by one command; Pants splits a big
suite into batches, which count as one.
"""
import json, lzma, re, sys
from pathlib import Path

PYTHON = {"fastapi", "zig_hocon", "wxmodel", "wxunits", "wxconfig", "wxtransform", "wxdb", "wxstore", "ingest-api", "data-api",
          "admin-api", "simulator", "e2e", "wxcorrect", "cli"}


def load(path):
    rows = {}
    with (lzma.open if path.suffix == ".xz" else open)(path, "rt") as f:
        for r in map(json.loads, f):
            if r["op"] in ("affected", "validate") and not r["exit"]:
                rows[r["rev"], r["op"]] = r
    return rows


def member(path):
    name = path.replace("services/", "").split("/")[0]
    return {"hocon-py": "zig_hocon"}.get(name, name)


def suites(rows):
    """(started pytest suites, started Zig and TypeScript suites)"""
    pytest, other = set(), set()
    for step, r in rows.items():
        t = r["telemetry"]
        for name, items in [*t["members"].items(), (None, t["other"])]:
            for i in items:
                what = i["what"]
                if r["cmd"][0] == "pants":
                    if i["status"] == "ran" and ".py:" in what:
                        pytest.add((step, member(what)))
                    elif i["status"] == "ran" and what.endswith(":test") and " " not in what:
                        other.add((step, what))
                elif i["status"] in ("passed", "ran") and what.startswith("//") and what.endswith(":test"):
                    (pytest if name in PYTHON else other).add((step, name))
    return pytest, other


def main():
    walks = {}
    for path in sorted(Path(sys.argv[1]).glob("*.jsonl*"), key=lambda p: p.name):
        name, _, n = path.name.removesuffix(".xz").removesuffix(".jsonl").partition("-round")
        walks.setdefault(name, []).append(load(path))
    print(f"{'':24}{'rounds':>16}{'faster of the rounds':>22}{'pytest':>9}{'fastapi':>9}{'Zig + TS':>10}{'all suites':>12}")
    for name, rounds in walks.items():
        steps = set.intersection(*map(set, rounds))
        best = sum(min(r[s]["seconds"] for r in rounds) for s in steps)
        py, other = suites(rounds[-1])
        secs = " / ".join(f"{sum(x['seconds'] for x in r.values()):.0f}" for r in rounds)
        note = "" if len(steps) == 200 else f"   {len(steps)} of 200 steps"
        print(f"{name:24}{secs + ' s':>16}{best:>20.0f} s{len(py):>9}{sum(m == 'fastapi' for _, m in py):>9}{len(other):>10}{len(py) + len(other):>12}{note}")


if __name__ == "__main__":
    main()
