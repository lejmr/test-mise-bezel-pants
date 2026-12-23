#!/bin/bash
# Walks every variant through its 100 checkpoints, each from empty caches, one after another.
#
#   ./run.sh trial      the first 5 checkpoints of every variant, about 10 minutes: does everything run?
#   ./run.sh            the measurement, about 2 hours
#   ./run.sh 2          two rounds, about 4 hours: shows the noise
#   ONLY="mise-2026.12.15 bazel-9.3.3" ./run.sh      only some variants
#
# Leave the Mac plugged in, open and idle. Results: results/DATE-TIME/.
# Before every Bazel walk it deletes /var/tmp/zig-cache, the cache rules_zig shares between workspaces.
set -u
cd "$(dirname "$0")" || exit 1
HERE=$PWD TO=100 ROUNDS=1 KIND=run
case ${1:-1} in trial) TO=5 KIND=trial ;; [1-9]) ROUNDS=${1:-1} ;; *) sed -n '2,11p' "$0"; exit 2 ;; esac
die() { echo "STOP: $*" >&2; exit 1; }
[ "$(uname -sm)" = "Darwin arm64" ] || die "the configurations are pinned to macOS on Apple Silicon"
[ -x tools/bazelisk ] && [ -d repos/bazel-9.3.3 ] || die "run ./setup.sh first"
PY=""
for p in python3 python3.14 python3.13 python3.12 python3.11 /opt/homebrew/bin/python3; do
  command -v "$p" >/dev/null && "$p" -c 'import tomllib' 2>/dev/null && { PY=$(command -v "$p"); break; }
done
[ -n "$PY" ] || die "Python 3.11 or newer is needed"
if [ "$KIND" = run ]; then
  pmset -g batt | grep -q 'AC Power' || die "the Mac is not plugged in"
  busy() { ! "$PY" -c 'import os,sys; sys.exit(os.getloadavg()[0] > 3)'; }
  for _ in $(seq 40); do busy || break; echo "waiting for the Mac to calm down ($(sysctl -n vm.loadavg))"; sleep 15; done
  busy && echo "WARNING: still busy after 10 minutes, measuring anyway; the load is in machine-speed.txt"
fi

STAMP=$(date +%Y-%m-%d-%H%M); WORK=/tmp/maxi/$KIND-$STAMP; OUT=$HERE/results/$KIND-$STAMP
[ -e "$WORK" ] && die "$WORK exists"
mkdir -p "$WORK/src" "$OUT" || exit 1

speed() { # the same work every time, without the tools: when its time changes, the machine has changed
  "$PY" - "$1" <<'P' | tee -a "$OUT/machine-speed.txt"
import hashlib, os, sys, time
def once():
    t = time.perf_counter(); s = 0
    for i in range(12_000_000): s += i * i % 7
    b = b"x" * 1_000_000
    for _ in range(600): hashlib.sha256(b).digest()
    return time.perf_counter() - t
print(f"{time.strftime('%H:%M')} {sys.argv[1]:30} control work {min(once() for _ in range(3)):.2f} s, load {os.getloadavg()[0]:.1f}")
P
}
stop() { # only the daemons of this walk
  local f; for f in "$WORK/$1"/pants/clone/.pants.d/pids/*/pantsd/pid "$WORK/$1"/bazel/bazel-root/*/server/server.pid.txt; do
    [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null; done; sleep 2; }
walk() { # label, tool, repository, mise version, more arguments
  local l=$1 t=$2 s=$3 m=$4; shift 4
  PATH="$HERE/tools/$m:$PATH" caffeinate -ims "$PY" runner.py --work "$WORK/$l" --source "$s" --results "$OUT/$l.jsonl" \
    phase-a "$t" --mode cached --to "$TO" "$@"
}
run() { # label, tool, repository, mise version
  case " ${ONLY:-$1} " in *" $1 "*) ;; *) return ;; esac
  local label=$1$ROUND; shift; set -- "$label" "$@"
  case $label in
    pants-*-zigcache*) [ -d "$3" ] || "$PY" make_fair.py pants repos/pants-2.33.2 "$3" || die "make_fair pants" ;;
    bazel-*-noquery*) [ -d "$3" ] || "$PY" make_fair.py bazel repos/bazel-9.3.3 "$3" || die "make_fair bazel" ;;
  esac
  echo; echo "=== $1"; speed "$1"
  [ "$2" = bazel ] && rm -rf /var/tmp/zig-cache
  if ! walk "$@"; then
    # cp-088 changes a Pants plugin and the running pantsd keeps the old one: restart the daemon and go on
    if [ "$2" = pants ] && [ "$(git -C "$WORK/$1/pants/clone" describe --tags --exact-match 2>/dev/null)" = cp-088 ]; then
      stop "$1"; git -C "$WORK/$1/pants/clone" checkout -qf --detach cp-087; walk "$@" --from 88 || echo "NOT FINISHED: $1"
    else echo "NOT FINISHED: $1"; fi
  fi
  stop "$1"; rm -rf "${WORK:?}/$1"
}
for r in $(seq "$ROUNDS"); do
  ROUND=""; [ "$ROUNDS" -gt 1 ] && ROUND="-round$r"
  run mise-2026.12.2 mise "$HERE/repos/mise-2026.12.2" mise-2026.12.2
  run mise-2026.12.15 mise "$HERE/repos/mise-2026.12.15" mise-2026.12.15
  run pants-2.33.2 pants "$HERE/repos/pants-2.33.2" mise-2026.12.15
  run pants-2.33.2-zigcache pants "$WORK/src/pants-2.33.2-zigcache" mise-2026.12.15
  run bazel-9.3.3 bazel "$HERE/repos/bazel-9.3.3" mise-2026.12.15
  run bazel-9.3.3-noquery bazel "$WORK/src/bazel-9.3.3-noquery" mise-2026.12.15
done
speed end
echo; "$PY" summary.py "$OUT" | tee "$OUT/summary.txt"
echo; echo "Done. Results: $OUT"
