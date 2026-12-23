#!/bin/bash
# Unpacks the measured repositories into repos/ and downloads the launchers into tools/. Safe to run again.
# The tools download everything else (Zig, uv, Bun, Python, Bazel, rulesets) themselves, pinned in each repository.
set -euo pipefail
cd "$(dirname "$0")"

# The commits of every tool are in the branches history/*, one after another. Tag them in this clone: bazel-9.3.3/cp-086
# is commit 86 in Bazel. cp-000 is the empty root, which history/apps does not have.
git rev-parse -q --verify refs/remotes/origin/history/mise-2026.12.15 >/dev/null \
  || git fetch -q origin 'refs/heads/history/*:refs/remotes/origin/history/*'
for v in apps mise-2026.12.2 mise-2026.12.15 pants-2.33.2 bazel-9.3.3; do
  git rev-parse -q --verify "refs/tags/$v/cp-100" >/dev/null && continue
  n=0; [ "$v" = apps ] && n=1
  for c in $(git rev-list --reverse "origin/history/$v"); do
    [ "$n" -le 100 ] && git update-ref "refs/tags/$v/cp-$(printf %03d "$n")" "$c"
    n=$((n + 1))
  done
done

for v in apps mise-2026.12.2 mise-2026.12.15 pants-2.33.2 bazel-9.3.3; do
  [ -d "repos/$v" ] && continue
  git init -q -b main "repos/$v.tmp"
  git -C "repos/$v.tmp" fetch -q --no-tags "$(git rev-parse --absolute-git-dir)" "refs/tags/$v/*:refs/tags/*"
  git -C "repos/$v.tmp" update-ref refs/heads/main cp-100
  # fastapi's tests write coverage/, which the repository ignores only from cp-014; it would make the next test stale
  case $v in mise-*) echo "fastapi/coverage/" >> "repos/$v.tmp/.git/info/exclude" ;; esac
  mv "repos/$v.tmp" "repos/$v"
  echo "repos/$v: $(git -C "repos/$v" tag | wc -l | tr -d ' ') checkpoints"
done

[ "$(uname -sm)" = "Darwin arm64" ] || { echo "No launchers: the Pants and Bazel configurations are pinned to macOS on Apple Silicon."; exit 0; }
get() { # target, sha256, URL
  if [ ! -f "$1" ]; then
    mkdir -p "$(dirname "$1")"
    curl -fsSL -o "$1.part" "$3"
    echo "$2  $1.part" | shasum -a 256 -c - >/dev/null || { echo "checksum of $1 does not match" >&2; exit 1; }
    chmod +x "$1.part"; mv "$1.part" "$1"
  fi
  echo "$1"
}
gh=https://github.com
get tools/mise-2026.12.2/mise 9acf9d2f2ffcaef48f49be45367e0651a40e87ace707694e2e0f3ac1ad3199e1 $gh/jdx/mise/releases/download/v2026.12.2/mise-v2026.12.2-macos-arm64
get tools/mise-2026.12.15/mise b49fa1881188ddc1b3e79f4667b8f1584be0749a981c4947d1b677fe20fc1ac9 $gh/jdx/mise/releases/download/v2026.12.15/mise-v2026.12.15-macos-arm64
get tools/pants 687229e71caa059a7ce009f57c02dbb7795a05d050e1dbfa2d933d8ec3600d78 $gh/pantsbuild/scie-pants/releases/download/v0.13.4/scie-pants-macos-aarch64
get tools/bazelisk c3e737c6728970d967a9b0a06d1314fe1b829224f13ffc2360b9b97dae8db0d8 $gh/bazelbuild/bazelisk/releases/download/v1.31.0/bazelisk-darwin-arm64
