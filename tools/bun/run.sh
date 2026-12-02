#!/bin/bash
# Runs a command of a Bun workspace member in a writable scratch copy of the workspace, as natively in its directory.
# Usage: run.sh <bun> <@web_deps bun.lock> <member dir> <out.tar or -> <files...> -- <command...>
#   files     the repository files the command reads (the member's, its dependencies', the root manifests), copied
#             to the same paths in the scratch workspace
#   out.tar   for a build: the member's dist/ is packed into it
# node_modules comes from @web_deps (bun install of the same manifests and lock): the root one is linked in, a member's
# one is copied as symlinks, so its workspace links (../../web-ui) land in the scratch copy.
set -euo pipefail
abs() { echo "$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")"; }
bun=$(abs "$1")
deps=$(dirname "$(abs "$(readlink -f "$2")")")
member=$3
out=$4
shift 4
here=$PWD
tmp=${TEST_TMPDIR:-$here/_scratch_$$}
ws=$tmp/ws
mkdir -p "$tmp/bin" "$tmp/home" "$ws"

while [ "$1" != -- ]; do
  mkdir -p "$ws/$(dirname "$1")"
  cp -L "$1" "$ws/$1"
  shift
done
shift

ln -s "$deps/node_modules" "$ws/node_modules"
for d in "$deps"/*/node_modules; do
  m=$(basename "$(dirname "$d")")
  [ -d "$ws/$m" ] && cp -RP "$d" "$ws/$m/node_modules"
done

# No host tools: Bun, and Bun again as `node` for the `#!/usr/bin/env node` scripts in node_modules/.bin.
ln -s "$bun" "$tmp/bin/bun"
ln -s "$bun" "$tmp/bin/node"
export PATH="$tmp/bin:/usr/bin:/bin" HOME=$tmp/home XDG_CONFIG_HOME=$tmp/home BUN_INSTALL_CACHE_DIR=$tmp/home/cache
export DO_NOT_TRACK=1 NO_COLOR=1

cd "$ws/$member"
"$@"
if [ "$out" != - ]; then
  tar -C dist -cf "$here/$out" .
fi
