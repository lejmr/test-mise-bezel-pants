#!/usr/bin/env bash
# tools/affected.sh BASE [--list]     (from the repository root, `bazel` on the PATH)
#
# Bazel has no affected selection of its own. The files changed against BASE (commits, uncommitted and untracked
# files) become labels, and every non-manual rule of //... that depends on one of them (`rdeps`) is selected: built,
# and its tests run. --list prints the selection instead.
set -euo pipefail
# Not a `bazel run` target: a nested `bazel` started from one finds Bazelisk's real binary first on the PATH, without the
# startup options of the outer call, and would talk to another server.
cd "$(dirname "$0")/.."
base=${1:?usage: affected BASE [--list]}
list=0
[ "${2:-}" = --list ] && list=1
git rev-parse --verify -q "$base^{commit}" >/dev/null || { echo "affected: unknown revision $base" >&2; exit 2; }

q() { bazel query --noshow_progress --ui_event_filters=-info --output=label "$@"; }

changed=$( { git diff --no-renames --name-only "$base" --; git ls-files --others --exclude-standard; } | sort -u)
[ -n "$changed" ] || { echo "affected: nothing changed against $base"; exit 0; }

# Inputs of the module resolution and of every rule: a change selects everything.
if grep -Eq '^(MODULE\.bazel(\.lock)?|\.bazel(rc|version|ignore)|uv\.lock|tools/uv/.*|.*\.bzl)$' <<< "$changed"; then
  start="//..."
else
  files=() # labels of changed files
  pkgs=()  # packages holding them
  whole=() # packages changed as a whole: BUILD file edited, file deleted (a deleted file is in no glob any more)
  while IFS= read -r f; do
    d=$(dirname "$f")
    while [ "$d" != . ] && [ ! -f "$d/BUILD.bazel" ]; do d=$(dirname "$d"); done
    if [ "$d" = . ]; then
      [ -f BUILD.bazel ] || continue
      pkg=//; rel=$f
    else
      pkg=//$d; rel=${f#"$d"/}
    fi
    if [ "$rel" = BUILD.bazel ] || [ ! -e "$f" ]; then
      whole+=("$pkg:*")
    else
      files+=("$pkg:$rel")
      pkgs+=("$pkg:*")
    fi
  done <<< "$changed"
  # A changed file no rule reads (a README) is no label of the graph and selects nothing.
  known=""
  if [ ${#pkgs[@]} -gt 0 ]; then
    known=$(q "kind('source file', set(${pkgs[*]}))" | grep -Fx -f <(printf '%s\n' "${files[@]}") || true)
  fi
  start=$(echo $known "${whole[@]:-}")
  [ -n "$start" ] || { echo "affected: no target reads the changed files"; exit 0; }
  start="set($start)"
fi

selected=$(q "kind(rule, rdeps(//..., $start)) except attr(tags, 'manual', //...)")
[ -n "$selected" ] || { echo "affected: nothing depends on the change"; exit 0; }
if [ "$list" = 1 ]; then
  echo "$selected"
  exit 0
fi
# shellcheck disable=SC2086
if [ -n "$(q "tests(set($(echo $selected)))")" ]; then
  exec bazel test --skip_incompatible_explicit_targets $selected
fi
exec bazel build --skip_incompatible_explicit_targets $selected
