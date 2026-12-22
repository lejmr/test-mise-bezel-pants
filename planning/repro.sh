#!/bin/bash
# mise run: planning time grows with the square of the number of tasks in a monorepo. Usage: repro.sh [MISE]
set -eu
MISE=$(command -v "${1:-mise}"); D=$(mktemp -d); export HOME="$D/home"; mkdir "$HOME"
export MISE_TRUSTED_CONFIG_PATHS="$D" MISE_YES=1
"$MISE" --version | head -1
for n in 10 20 40; do
  mkdir "$D/$n"; cd "$D/$n"
  printf 'monorepo_root = true\n[monorepo]\nconfig_roots = ["m*"]\n' > mise.toml
  for i in $(seq "$n"); do mkdir "m$i"; for t in a b c d e; do printf '[tasks.%s]\nrun = "true"\n' $t; done > "m$i/mise.toml"; done
  loads=$(MISE_LOG_LEVEL=trace "$MISE" run -n '//...:*' 2>&1 | grep -c 'load_all_tasks ')
  echo "$n projects, $((n * 5)) tasks: the task list was loaded $loads times"
  echo "  mise tasks --all";   ( time -p "$MISE" tasks --all >/dev/null 2>&1 ) 2>&1 | sed -n 's/^real/   /p'
  echo "  mise run -n '//...:*'"; ( time -p "$MISE" run -n '//...:*' >/dev/null 2>&1 ) 2>&1 | sed -n 's/^real/   /p'
done
rm -rf "$D"
