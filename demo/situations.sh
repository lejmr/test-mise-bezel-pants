#!/bin/sh
# Replays common changes on a fresh copy of this repo. After each change it runs what CI runs (`mise run ci`)
# and prints the tasks mise ran.
# Needs the tools from mise.toml (`mise install`).
set -eu
SRC=$(cd "$(dirname "$0")" && pwd)
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
tar -C "$SRC" -cf - --exclude situations.sh --exclude node_modules --exclude .venv --exclude zig-out \
  --exclude .zig-cache --exclude dist --exclude __pycache__ --exclude _lib . | tar -C "$W" -xf -
cd "$W"
mise trust -q -a >/dev/null 2>&1 || true

ran() {  # print the tasks that ran
  sed -n 's/^\[\(\/\/[^]]*\)\] passed.*/\1/p' | grep -v '^//:bun-install$' | sort | tr '\n' ' '
  echo
}
situation() {  # title, then the change as a shell command
  printf '\n%s\n  ' "$1"
  sh -c "$2"
  mise run -o summary '//...:build' ::: '//...:test' 2>&1 | ran
}

printf 'first run (everything)\n  '
mise run -o summary '//...:build' ::: '//...:test' 2>&1 | ran

situation "nothing changed" true
situation "store: new test" "printf '\n\ndef test_no_readings():\n    assert Store().stations() == []\n' >> py/store/tests/test_store.py"
situation "store: code change" "printf '\n\ndef latest(store: Store, station: str) -> float:\n    return store.dew_points(station)[-1]\n' >> py/store/src/store/__init__.py"
situation "model: [tool.ruff] in its pyproject.toml" "sed -i.bak 's/line-length = 100/line-length = 120/' py/model/pyproject.toml && rm py/model/pyproject.toml.bak"
situation "model: code change" "printf '\n\ndef label(r: Reading) -> str:\n    return f\"{r.station}: {r.temperature} °C\"\n' >> py/model/src/model/__init__.py"
situation "data-api: implementation change, same API" "sed -i.bak 's/    return store.stations()/    return sorted(store.stations())/' py/data-api/src/data_api/app.py && rm py/data-api/src/data_api/app.py.bak"
situation "data-api: new endpoint" "printf '\n\n@app.get(\"/stations/{station}/count\")\ndef count(station: str) -> int:\n    return len(store.dew_points(station))\n' >> py/data-api/src/data_api/app.py"
situation "libcalc (Zig): comment only" "{ printf '// faster path for negative temperatures\n'; cat libs/libcalc/src/dew.zig; } > dew.tmp && mv dew.tmp libs/libcalc/src/dew.zig"
situation "libcalc (Zig): new test" "printf '\ntest \"dew point below zero\" {\n    try @import(\"std\").testing.expect(dew_point(-5.0, 80.0) < -5.0);\n}\n' >> libs/libcalc/src/dew.zig"
situation "libcalc (Zig): code change" "printf '\npub export fn frost_point(t: f64) f64 {\n    return t - 2.0;\n}\n' >> libs/libcalc/src/dew.zig"
situation "web-user: code change" "printf 'console.log(list.length);\n' >> web/web-user/src/main.ts"
situation "README at the root" "printf 'more docs\n' >> README.md"
