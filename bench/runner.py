#!/usr/bin/env python3
"""Measures the developer operations of one variant over its tagged history, deterministically, without an agent.

    runner.py phase-a VARIANT [--from N] [--to M] [--mode cached|forced|both]
        checkpoint by checkpoint: affected validate against cp-(N-1), full validate, build at stage ends
    runner.py cold VARIANT REV
        new colleague: a fresh clone and empty caches (/tmp/maxi/cold), full validate
    runner.py op VARIANT OP [--rev REV] [--base REV] [--mode ...]
        one operation in the clone, for checking the runner itself

The runner works in its own clone (/tmp/maxi/variants/VARIANT/clone) with the variant's isolated caches from
measure.py, never in repos/. Checkouts are plain `git checkout`, so whatever the tools
keep in the tree (.venv, zig caches, node_modules) stays as a developer's would. Modes: *cached* runs the commands of
variant.toml as they are, *forced* turns off the result caches keyed by changed files (mise --force, Bazel
--nocache_test_results, Pants without the local cache, in a pantsd of its own that memoizes nothing, see
PANTS_FORCED), so every
selected check and test runs again; the language's own incremental compilation stays. One JSON object per operation
goes to results/measure/VARIANT.jsonl: raw data, evaluated elsewhere. A failed operation stops the walk after it is
recorded; --from resumes.
"""

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import measure

HERE = measure.HERE
APPS = measure.ROOT / "apps"
RESULTS = HERE / "results" / "measure"
VARIANTS = list(measure.KINDS)
# Pants (tried on the small app, 2.33.2): --no-local-cache alone reruns everything once, but the next run with the same
# flags comes back `(memoized)` from pantsd; --test-force leaves lint, check and adhoc test_shell_command memoized.
# Both options reinitialize pantsd's scheduler, which would also throw away the memo of the cached mode's next run, and
# --no-pantsd took 35 to 60 % longer than the same work in a daemon. So forced runs get a pantsd of their own (another
# subprocess dir) and a new process cache namespace per run: every process is new to it, the cached pantsd stays as is.
PANTS_FORCED = ["--pants-subprocessdir={pids}", "--no-local-cache", "--process-execution-cache-namespace=forced-{run}"]
TEST_MEMBER = {  # when variant.toml has no `test_member` command
    "mise": ["mise", "run", "//{dir}:test"],
    "pants": ["pants", "test", "{dir}::"],
    "bazel": ["bazel", "test", "//{dir}/..."],
}
# Every bazel build, test and run (also those a script starts) writes a build event file of its own; forced mode adds
# its test flags. Options before the first plain word are startup options, the flags go right after the command.
BAZEL_WRAPPER = """#!/bin/sh
cmd=""; k=0
for a do k=$((k+1)); case $a in -*) ;; *) cmd=$a; break;; esac; done
case $cmd in build|test|run|coverage) ;; *) exec "{real}" "$@";; esac
extra="--build_event_json_file=$(mktemp "$MAXI_BEP_DIR/bep.XXXXXX") --build_event_publish_all_actions"
case $cmd in test|coverage) extra="$extra $MAXI_BAZEL_TEST_FLAGS";; esac
i=0
for a do
  shift; set -- "$@" "$a"; i=$((i+1))
  [ $i -eq $k ] && set -- "$@" $extra
done
exec "{real}" "$@"
"""


# ---------------------------------------------------------------- environment and git

def cache(variant: str) -> Path:
    return measure.WORK / variant


def clone_dir(variant: str) -> Path:
    return cache(variant) / "clone"


def environment(variant: str, scratch: Path, mode: str) -> dict:
    """measure's isolated environment, pointed at the clone, plus where the tools write their telemetry."""
    env = measure.environment(variant)
    # result caches of the measured walk alone
    if measure.kind(variant) == "pants":
        env.update(PANTS_LOCAL_STORE_DIR=str(cache(variant) / "runner-store"))
    if measure.kind(variant) == "mise":
        env.update(MISE_STATE_DIR=str(cache(variant) / "runner-state"))
        env.update(MISE_TRUSTED_CONFIG_PATHS=str(clone_dir(variant)), MISE_TASK_REPORT_FILE=str(scratch / "report.json"))
    elif measure.kind(variant) == "bazel":
        bin_dir = cache(variant) / "runner-bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        wrapper, script = bin_dir / "bazel", BAZEL_WRAPPER.replace("{real}", str(cache(variant) / "bin" / "bazel"))
        if not wrapper.exists() or wrapper.read_text() != script:
            wrapper.write_text(script)
            wrapper.chmod(0o755)
        env.update(PATH=f"{bin_dir}:{env['PATH']}", MAXI_BEP_DIR=str(scratch),
                   MAXI_BAZEL_TEST_FLAGS="--nocache_test_results" if mode == "forced" else "")
    return env


def git(path: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(path), *args], check=check, capture_output=True, text=True).stdout


def prepare_clone(variant: str, source: Path) -> Path:
    clone = clone_dir(variant)
    if not (clone / ".git").exists():
        clone.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(source), str(clone)], check=True)
    git(clone, "fetch", "-q", "--force", "--tags", str(source))
    exclude = source / ".git" / "info" / "exclude"
    if exclude.exists():
        shutil.copyfile(exclude, clone / ".git" / "info" / "exclude")
    return clone


def checkout(clone: Path, rev: str) -> None:
    # -f: tools rewrite tracked files (MODULE.bazel.lock, lockfiles); untracked state (.venv, caches) stays
    git(clone, "checkout", "-q", "-f", "--detach", rev)


def head_is(clone: Path, rev: str) -> bool:
    return git(clone, "rev-parse", "-q", "--verify", "HEAD", check=False).strip() == \
        git(clone, "rev-parse", "-q", "--verify", f"{rev}^{{commit}}", check=False).strip() != ""


# ---------------------------------------------------------------- graph of apps

def graph(rev: str) -> dict:
    """members of apps at REV."""
    p = subprocess.run(["git", "-C", str(APPS), "show", f"{rev}:maxi.toml"], capture_output=True, text=True)
    return tomllib.loads(p.stdout).get("members", {}) if p.returncode == 0 else {}


def member_dirs(members: dict) -> list[tuple[str, str]]:
    """(directory, member), the longest directory first, of the revision measured: members are renamed and moved
    over the checkpoints (wxdb -> wxstore at cp-083, the APIs into services/ at cp-085)."""
    return sorted(((spec.get("dir", name), name) for name, spec in members.items()), key=lambda p: -len(p[0]))


def to_member(path: str, dirs: list[tuple[str, str]]) -> str | None:
    path = path.strip("/")
    return next((m for d, m in dirs if path == d or path.startswith(d + "/")), None)


def expected(members: dict, touched: list[str]) -> list[str]:
    if "(root)" in touched:
        return sorted(members)
    return sorted(measure.dependents(members, {m for m in touched if m in members}))


def manifest(rev: str) -> dict:
    path = HERE / "checkpoints" / f"{rev}.toml"
    return tomllib.loads(path.read_text()) if path.exists() else {}


def stage_ends() -> set[int]:
    stages = {int(p.stem[3:]): tomllib.loads(p.read_text()).get("stage") for p in (HERE / "checkpoints").glob("cp-*.toml")}
    return {n for n, s in stages.items() if s and stages.get(n + 1) != s}


# ---------------------------------------------------------------- commands

def variant_commands(clone: Path) -> dict[str, list[str]]:
    return tomllib.loads((clone / "variant.toml").read_text())["commands"]


def argv(variant: str, clone: Path, op: str, mode: str, base: str = "", member_dir: str = "",
         member: str = "") -> tuple[list[str], bool]:
    """The command and whether it is the variant's own (False: the runner's guess for test_member)."""
    cmds = variant_commands(clone)
    name = {"pull": "validate", "warmup": "validate", "cold": "validate"}.get(op, op)
    own = name in cmds
    cmd = cmds[name] if own else TEST_MEMBER[measure.kind(variant)]
    cmd = [a.replace("{base}", base).replace("{dir}", member_dir).replace("{member}", member) for a in cmd]
    if mode == "forced":
        if measure.kind(variant) == "mise" and "run" in cmd:
            i = cmd.index("run") + 1
            cmd = cmd[:i] + ["--force"] + cmd[i:]
        elif measure.kind(variant) == "pants":
            flags = [f.replace("{run}", str(time.time_ns())).replace("{pids}", str(cache(variant) / "forced-pids"))
                     for f in PANTS_FORCED]
            cmd = cmd[:1] + flags + cmd[1:]
    if measure.kind(variant) == "pants":
        cmd = cmd[:1] + ["--stats-log"] + cmd[1:]
    return cmd, own


def execute(variant: str, clone: Path, cmd: list[str], scratch: Path, mode: str,
            timeout: int = 4 * 3600) -> tuple[float, int, str, str]:
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    if mode == "forced" and measure.kind(variant) == "mise":
        # Zig 0.17 keeps a passed test run in the member's .zig-cache and only a fresh cache re-runs it ; 0.16 re-runs its tests anyway, so its slow release build is kept
        for zon in list(clone.glob("*/build.zig.zon")) + list(clone.glob("*/*/build.zig.zon")):
            if '"0.16.' not in zon.read_text():
                shutil.rmtree(zon.parent / ".zig-cache", ignore_errors=True)
    (scratch / "t0").write_text(repr(time.time()))
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=clone, env=environment(variant, scratch, mode), capture_output=True, text=True,
                           timeout=timeout)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        text = lambda b: b.decode(errors="replace") if isinstance(b, bytes) else (b or "")
        rc, out, err = 124, text(e.stdout), f"timeout after {timeout} s\n{text(e.stderr)}"
    return time.perf_counter() - t0, rc, out, err


# ---------------------------------------------------------------- telemetry

def telemetry(variant: str, out: str, scratch: Path, dirs: list[tuple[str, str]]) -> dict:
    """{"members": {member: [item]}, "other": [item], "totals": {...}}, an item is what ran or came from a cache:
    {"what", "status" (ran, cached, memoized, skipped, failed, ...), "s" seconds or null, "n" count when aggregated}."""
    out = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", out)
    items, totals = {"mise": mise_items, "pants": pants_items, "bazel": bazel_items}[measure.kind(variant)](out, scratch)
    found: dict = {"members": {}, "other": [], "totals": totals}
    t0 = command_start(scratch)
    for where, item in items:
        # "at": absolute start (epoch s) from the tool -> "start": seconds after the command was launched
        at = item.pop("at", None)
        if at is not None and t0 is not None:
            item["start"] = round(at - t0, 3)
        member = to_member(where, dirs) if where is not None else None
        (found["members"].setdefault(member, []) if member else found["other"]).append(item)
    return found


def command_start(scratch: Path) -> float | None:
    try:
        return float((scratch / "t0").read_text())
    except (OSError, ValueError):
        return None


def epoch(stamp) -> float | None:
    """RFC 3339 text (any fraction digits, Z or offset) or epoch milliseconds -> epoch seconds."""
    from datetime import datetime
    try:
        if isinstance(stamp, (int, float)) or (isinstance(stamp, str) and stamp.isdigit()):
            return int(stamp) / 1000
        return datetime.fromisoformat(re.sub(r"(\.\d{6})\d*", r"\1", stamp).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def mise_items(out: str, scratch: Path) -> tuple[list, dict]:
    """The task report (--report-file); a task `//dir:name` belongs to the member in dir."""
    report = scratch / "report.json"
    data = json.loads(report.read_text()) if report.exists() else {}
    items = []
    for task in data.get("tasks", []):
        name = task.get("name", "")
        m = re.match(r"^//([^:]*):", name)
        secs = task["duration_ms"] / 1000 if isinstance(task.get("duration_ms"), (int, float)) else None
        items.append((m.group(1) if m and m.group(1) else None,
                      {"what": name, "status": task.get("status"), "s": secs, "at": epoch(task.get("started_at"))}))
    totals = {"tasks": len(items), "report": report.exists(), "status": data.get("status"),
              "report_s": data["duration_ms"] / 1000 if isinstance(data.get("duration_ms"), (int, float)) else None}
    for item in items:
        totals[str(item[1]["status"])] = totals.get(str(item[1]["status"]), 0) + 1
    return items, totals


PANTS_LINE = re.compile(r"^([✓✕]) (.+?) (succeeded|failed)(?: in ([\d.]+)s)?(?: \(([^)]*)\))?\.$", re.M)
PANTS_DONE = re.compile(r"^([\d:.]+) \[INFO\] Completed: (.+?) \(([\d.]+)s\)(?: - .*)?$", re.M)


def pants_end(clock: str, t0: float | None) -> float | None:
    """`HH:MM:SS.ss` of a Pants log line (local time, when the work unit finished) -> epoch s, on the day the
    command started (the next day if that lands more than an hour before the start)."""
    from datetime import datetime, timedelta
    if t0 is None:
        return None
    try:
        h, m, s = clock.split(":")
        start = datetime.fromtimestamp(t0)
        at = start.replace(hour=int(h), minute=int(m), second=0, microsecond=0) + timedelta(seconds=float(s))
    except ValueError:
        return None
    if at < start - timedelta(hours=1):
        at += timedelta(days=1)
    return at.timestamp()


def pants_items(out: str, scratch: Path) -> tuple[list, dict]:
    """The goals' summary lines (`✓ dir/test_x.py succeeded in 1.20s (cached locally).`, the time is the original run's;
    `✓ ruff check succeeded.` per linter, no target), the INFO lines of finished work units with this run's time
    (`Completed: Run Pytest - dir/test_x.py (0.4s)`), and the counters of --stats-log."""
    items = []
    for sign, what, result, secs, note in PANTS_LINE.findall(out):
        # without a time Pants does not say whether it ran (linters): "unknown"
        status = "failed" if result == "failed" else "memoized" if note == "memoized" else \
            "cached" if note.startswith("cached") else "ran" if secs else "unknown"
        items.append((address_dir(what), {"what": what, "status": status, "s": float(secs) if secs else None}))
    t0 = command_start(scratch)
    for clock, what, secs in PANTS_DONE.findall(out):
        m = re.search(r"(?: - |at `)([\w./@-]*:?[\w.-]+)`?$", what)
        end = pants_end(clock, t0)
        items.append((address_dir(m.group(1)) if m else None,
                      {"what": what, "status": "unit", "s": float(secs),
                       "at": end - float(secs) if end is not None else None}))
    block = re.search(r"^.*Counters:\n((?:\s+\S+: \d+\n?)+)", out, re.M)
    totals = {k: int(v) for k, v in re.findall(r"^\s+(\S+): (\d+)$", block.group(1), re.M)} if block else {}
    return items, totals


def address_dir(address: str) -> str | None:
    """dir/test_x.py:tests, dir/test_x.py, dir:target -> dir; anything with a space (a linter's name) has none."""
    if " " in address or not ("/" in address or ":" in address):
        return None
    path = address.split(":")[0].lstrip("/")
    return path.rsplit("/", 1)[0] if "." in path.rsplit("/", 1)[-1] else path


def bazel_items(out: str, scratch: Path) -> tuple[list, dict]:
    """The build event files of every invocation: test results per label (cachedLocally, duration), executed actions
    per label and mnemonic (--build_event_publish_all_actions), failed targets, and the build metrics summed."""
    items, actions = [], {}
    totals: dict = {"invocations": []}
    for path in sorted(scratch.glob("bep.*")):
        for line in path.read_text(errors="replace").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            ident = next(iter(event.get("id", {})), "")
            if ident == "started":
                totals["invocations"].append(event["started"].get("command"))
            elif ident == "testResult":
                r, label = event.get("testResult", {}), event["id"]["testResult"]["label"]
                status = "cached" if r.get("cachedLocally") or r.get("executionInfo", {}).get("cachedRemotely") \
                    else ("ran" if r.get("status") == "PASSED" else str(r.get("status", "?")).lower())
                at = epoch(r.get("testAttemptStart") or r.get("testAttemptStartMillisEpoch"))
                items.append((label_dir(label), {"what": label, "status": status, "s": duration(r),
                                                 "at": at if status != "cached" else None}))
            elif ident == "actionCompleted" or ident == "actionExecuted":
                a = event.get("action", {})
                label = a.get("label") or event["id"][ident].get("label", "")
                key = (label_dir(label), a.get("type", "?"), "ran" if a.get("success") else "failed")
                n, s, first, last = actions.get(key, (0, 0.0, None, None))
                begin, finish = epoch(a.get("startTime")), epoch(a.get("endTime"))
                actions[key] = (n + 1, s + span(a.get("startTime"), a.get("endTime")),
                                min((x for x in (first, begin) if x is not None), default=None),
                                max((x for x in (last, finish) if x is not None), default=None))
            elif ident == "targetCompleted":
                label = event["id"]["targetCompleted"]["label"]
                if "aborted" in event:  # SKIPPED (a test-only build of a non-test target), incompatible, ...
                    status = str(event["aborted"].get("reason", "aborted")).lower()
                    items.append((label_dir(label), {"what": label, "status": status, "s": None}))
                elif not event.get("completed", {}).get("success", False):
                    items.append((label_dir(label), {"what": label, "status": "failed", "s": None}))
                totals["targets"] = totals.get("targets", 0) + 1
            elif ident == "buildMetrics":
                m = event["buildMetrics"]
                summary = m.get("actionSummary", {})
                for key, value in (("actions_executed", summary.get("actionsExecuted")),
                                   ("actions_created", summary.get("actionsCreated")),
                                   ("action_cache_hits", summary.get("actionCacheStatistics", {}).get("hits")),
                                   ("action_cache_misses", summary.get("actionCacheStatistics", {}).get("misses")),
                                   ("wall_ms", m.get("timingMetrics", {}).get("wallTimeInMs"))):
                    if value is not None:
                        totals[key] = totals.get(key, 0) + int(value)
    for (where, mnemonic, status), (n, s, first, last) in sorted(actions.items(), key=lambda kv: str(kv[0])):
        # n actions of one kind in a member: the first start and the last end span them ("span_s" may exceed "s"
        # summed over gaps, or fall short of it when they ran in parallel)
        items.append((where, {"what": f"action {mnemonic}", "status": status, "s": round(s, 3), "n": n, "at": first,
                              **({"span_s": round(last - first, 3)} if first is not None and last is not None else {})}))
    totals["analysis_discarded"] = "discarding analysis cache" in out
    return items, totals


def label_dir(label: str) -> str | None:
    """//dir/sub:name -> dir/sub; labels of external repositories belong to no member."""
    m = re.match(r"^@?@?(?:[^/]*)//([^:]*)", label)
    return m.group(1) if m and not label.startswith("@") else None


def duration(result: dict) -> float | None:
    if "testAttemptDurationMillis" in result:
        return int(result["testAttemptDurationMillis"]) / 1000
    d = result.get("testAttemptDuration")
    return float(d.rstrip("s")) if isinstance(d, str) else None


def span(start: str | None, end: str | None) -> float:
    from datetime import datetime
    if not start or not end:
        return 0.0
    parse = lambda t: datetime.fromisoformat(re.sub(r"(\.\d{6})\d*", r"\1", t).replace("Z", "+00:00"))
    return (parse(end) - parse(start)).total_seconds()


def selection(variant: str, out: str, dirs: list[tuple[str, str]]) -> list[str]:
    """Members in the stdout of affected_list: mise JSON with project roots, Pants addresses, Bazel labels."""
    if measure.kind(variant) == "mise":
        paths = [p["root"] for p in json.loads(out[out.index("{"):])["projects"]]
    elif measure.kind(variant) == "pants":
        paths = [measure.address_dir(line.strip()) for line in out.splitlines() if line.strip()]
    else:
        paths = [re.sub(r"^//", "", line.strip()).split(":")[0] for line in out.splitlines() if ":" in line]
    return sorted({m for p in paths if (m := to_member(p, dirs))})


# ---------------------------------------------------------------- operations and walks

class Runner:
    def __init__(self, variant: str, source: Path, results: Path, phase: str):
        self.variant, self.phase, self.results = variant, phase, results
        self.clone = prepare_clone(variant, source)
        self.logs = cache(variant) / "logs"
        self.logs.mkdir(parents=True, exist_ok=True)

    def op(self, op: str, rev: str, mode: str, base: str = "", touched: list[str] | None = None,
           member: str = "", step: dict | None = None) -> dict:
        members = graph(rev)
        dirs = member_dirs(members)
        member_dir = dict((m, d) for d, m in dirs).get(member, member)
        cmd, own = argv(self.variant, self.clone, op, mode, base, member_dir, member)
        scratch = cache(self.variant) / "scratch"
        restored = self.restore()
        secs, rc, out, err = execute(self.variant, self.clone, cmd, scratch, mode)
        both = out + err
        log = self.logs / f"{rev}-{op}-{mode}.log"
        log.write_text(both)
        entry = {"variant": self.variant, "phase": self.phase, "rev": rev, "commit": git(self.clone, "rev-parse", "HEAD").strip(),
                 "base": base or None, "op": op, "mode": mode, **(step or {}), "cmd": cmd, "seconds": round(secs, 3),
                 "exit": rc, "work": measure.work(self.variant, both),
                 "telemetry": telemetry(self.variant, both, scratch, dirs),
                 "expected": [member] if op == "test_member" else
                 expected(members, touched or []) if op == "affected" else sorted(members),
                 "restored": restored[:30], "dirty": git(self.clone, "status", "--porcelain").splitlines()[:30],
                 "load": round(os.getloadavg()[0], 2), "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
                 "log": str(log), "tail": both[-3000:] if rc else ""}
        if measure.kind(self.variant) == "bazel":
            entry["escaped"] = escaped_output_bases(self.clone)
        if op == "test_member" and not own:
            entry["guessed_cmd"] = True  # the runner's own guess: a failure is recorded, the walk goes on
        if op == "affected":
            entry["config_changed"] = self.config_changed(base, rev)
        print(f"  {self.variant} {rev:<8} {op:<12} {mode:<7} {secs:8.1f} s  exit {rc}  {entry['work']}", flush=True)
        return entry

    def restore(self) -> list[str]:
        """Tracked files a tool rewrote in the previous operation (a formatter, a lockfile) put back, and untracked
        files a run left (fastapi's tests write coverage/ before apps ignores it at cp-014) removed, so neither
        counts as a change for the next one; ignored build state (.venv, zig-out, node_modules) stays."""
        changed = git(self.clone, "status", "--porcelain").splitlines()
        if changed:
            git(self.clone, "reset", "-q", "--hard")
            git(self.clone, "clean", "-fdq")
        return changed

    def config_changed(self, base: str, rev: str) -> list[str]:
        own = tomllib.loads((self.clone / "variant.toml").read_text()).get("own", [])
        files = git(self.clone, "diff", "--name-only", base, rev, check=False).split()
        return [f for f in files if any(fnmatch.fnmatch(f, pattern) for pattern in own)]

    def selected(self, rev: str, base: str) -> dict:
        """The affected listing, run after the step's timed operations so it warms none of them."""
        dirs = member_dirs(graph(rev))
        self.restore()
        cmd, _ = argv(self.variant, self.clone, "affected_list", "cached", base)
        secs, rc, out, err = execute(self.variant, self.clone, cmd, cache(self.variant) / "scratch", "cached")
        if rc:
            return {"selected": None, "list_exit": rc, "list_tail": (out + err)[-1500:]}
        try:
            return {"selected": selection(self.variant, out, dirs), "list_seconds": round(secs, 3)}
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            return {"selected": None, "list_exit": rc, "list_tail": f"{e}\n{(out + err)[-1500:]}"}

    def write(self, entries: list[dict]) -> None:
        self.results.parent.mkdir(parents=True, exist_ok=True)
        with self.results.open("a") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def step(self, rev: str, base: str, ops: list[str], modes: list[str], info: dict) -> bool:
        """Checkout REV, run OPS in every mode (cached first: it finds the state the previous step left), record."""
        checkout(self.clone, rev)
        touched = info.get("touched", [])
        entries, ok = [], True
        for mode in modes:
            for op in ops:
                entry = self.op(op, rev, mode, base, touched, info.get("member", ""), info)
                entries.append(entry)
                if entry["exit"] and not entry.get("guessed_cmd"):
                    ok = False
                    break
            if not ok:
                break
        if "affected" in ops:
            listing = self.selected(rev, base)
            for entry in entries:
                if entry["op"] == "affected":
                    entry.update(listing)
        self.write(entries)
        return ok

    def warm(self, rev: str) -> bool:
        """Bring the clone to REV with warm caches, unless it is already there (a resumed walk)."""
        if head_is(self.clone, rev):
            return True
        checkout(self.clone, rev)
        if rev == "cp-000":
            return True
        entry = self.op("warmup", rev, "cached")
        self.write([entry])
        return entry["exit"] == 0


def escaped_output_bases(clone: Path) -> list[str]:
    """Output bases of the clone outside the variant's output root: a script started by `bazel run` finds Bazelisk's
    real Bazel first on PATH, so its nested calls miss the wrappers (no build events, the user's default root)."""
    workspace = f"WORKSPACE: {clone.resolve()}"
    readmes = [*Path.home().glob("Library/Caches/bazel/_bazel_*/*/README"), *Path("/private/var/tmp").glob("_bazel_*/*/README")]
    return [str(r.parent) for r in readmes if r.read_text(errors="replace").startswith(workspace)]


def phase_a(r: Runner, first: int, last: int, modes: list[str]) -> int:
    ends = stage_ends()
    if not r.warm(f"cp-{first - 1:03d}"):
        return 1
    for n in range(first, last + 1):
        rev, base = f"cp-{n:03d}", f"cp-{n - 1:03d}"
        if not git(r.clone, "tag", "-l", rev).strip():
            print(f"{r.variant}: no tag {rev} yet, stopping")
            return 0
        m = manifest(rev)
        ops = ["affected", "validate"] + (["build"] if n in ends else [])
        if not r.step(rev, base, ops, modes, {"touched": m.get("touched", []), "stage": m.get("stage")}):
            print(f"{r.variant} {rev}: an operation failed, resume with --from {n}")
            return 1
    return 0


def cold(variant: str, source: Path, rev: str, results: Path) -> int:
    if measure.WORK == Path("/tmp/maxi/variants"):
        raise SystemExit("cold empties its cache root, give it another one than the walks' /tmp/maxi/variants")
    shutil.rmtree(cache(variant), ignore_errors=True)
    # rules_zig keeps Zig's cache outside the output root, shared by every rules_zig workspace on the machine
    cleared = [p for p in ["/var/tmp/zig-cache"] if measure.kind(variant) == "bazel" and Path(p).exists()]
    for p in cleared:
        shutil.rmtree(p)
    r = Runner(variant, source, results, "cold")
    checkout(r.clone, rev)
    entry = r.op("cold", rev, "cached")
    entry["cleared"] = cleared
    r.write([entry])
    stop_daemons(variant, r.clone)
    return 1 if entry["exit"] else 0


def stop_daemons(variant: str, clone: Path) -> None:
    scratch = cache(variant) / "scratch"
    if measure.kind(variant) == "bazel":
        execute(variant, clone, ["bazel", "shutdown"], scratch, "cached")
    elif measure.kind(variant) == "pants":
        for pid in [*clone.glob(".pants.d/pids/*/pantsd/pid"), *(cache(variant) / "forced-pids").glob("*/pantsd/pid")]:
            subprocess.run(["kill", pid.read_text().strip()], capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", type=Path, help="cache root instead of /tmp/maxi/variants (cold: /tmp/maxi/cold)")
    ap.add_argument("--source", type=Path, help="repository to clone instead of repos/VARIANT")
    ap.add_argument("--results", type=Path, help="JSON lines file instead of results/measure/VARIANT.jsonl")
    ap.add_argument("--apps", type=Path, help="repository with the graph (maxi.toml at each tag) instead of apps/")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("phase-a", "cold", "op"):
        p = sub.add_parser(name)
        p.add_argument("variant", choices=VARIANTS)
        if name == "cold":
            p.add_argument("rev")
        if name == "phase-a":
            p.add_argument("--from", dest="first", type=int, default=1)
            p.add_argument("--to", dest="last", type=int, default=100)
        if name == "op":
            p.add_argument("op")
            p.add_argument("--rev", default="HEAD")
            p.add_argument("--base", default="")
            p.add_argument("--member", default="")
        if name != "cold":
            p.add_argument("--mode", choices=["cached", "forced", "both"], default="both")
    a = ap.parse_args()
    global APPS
    APPS = a.apps or APPS
    if a.work or a.cmd == "cold":
        measure.WORK = a.work or Path("/tmp/maxi/cold")
    source = a.source or measure.repo(a.variant)
    results = a.results or RESULTS / f"{a.variant}.jsonl"
    modes = ["cached", "forced"] if getattr(a, "mode", "") == "both" else [getattr(a, "mode", "cached")]
    if a.cmd == "cold":
        return cold(a.variant, source, a.rev, results)
    r = Runner(a.variant, source, results, a.cmd)
    if a.cmd == "phase-a":
        return phase_a(r, a.first, a.last, modes)
    checkout(r.clone, a.rev)
    entries = [r.op(a.op, a.rev, mode, a.base, member=a.member) for mode in modes]
    for entry in entries:
        print(json.dumps(entry, ensure_ascii=False, indent=1)[:6000])
    r.write(entries)
    return max(e["exit"] for e in entries)


if __name__ == "__main__":
    sys.exit(main())
