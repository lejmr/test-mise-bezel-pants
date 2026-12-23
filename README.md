# mise, Pants and Bazel on the same monorepo

Everything you need to repeat the measurements from two articles: the blog post about making mise faster on a monorepo
(pubs.miloskozak.cz) and the tutorial about monorepos in mise on root.cz.

| | what it is | what you need |
|---|---|---|
| [`demo/`](demo) | the small repository from the root.cz tutorial: Zig, Python, FastAPI, Bun | mise |
| [`bench/`](bench) | 100 commits of a bigger repository, built with mise, Pants and Bazel | a Mac with Apple Silicon, a bit over 2 hours |
| [`planning/`](planning) | how the time before the first task grows with the number of tasks in mise | mise |

The bigger repository is synthetic. It grows from an empty root to 20 packages in Zig, Python (one uv workspace) and
TypeScript, and [fastapi](https://github.com/fastapi/fastapi) with its test suite is one of them.

## Look at the configurations

Every tool has the whole history in its own branch, one commit after another. The sources are the same in all of them,
only the configuration of the tool differs.

| branch | tool |
|---|---|
| [`history/mise-before`](../../tree/history/mise-before) | mise 2026.12.2, the configuration I started with |
| [`history/mise-after`](../../tree/history/mise-after) | mise 2026.12.15, the configuration after the changes |
| [`history/mise-split`](../../tree/history/mise-split) | the same, with the settings of ruff and ty in `ruff.toml` and `ty.toml` instead of `pyproject.toml` |
| [`history/pants`](../../tree/history/pants) | Pants 2.33.2 |
| [`history/bazel`](../../tree/history/bazel) | Bazel 9.3.3 |
| [`history/apps`](../../tree/history/apps) | the sources alone, with the dependency graph in `maxi.toml` |

`bench/setup.sh` tags the commits in your clone, for example `bazel/cp-086`. Then you can see what one commit costs in
each tool, here the new CLI package:

```sh
git diff mise-after/cp-085 mise-after/cp-086 --stat
git diff pants/cp-085 pants/cp-086 --stat
git diff bazel/cp-085 bazel/cp-086 --stat
```

Commit messages and checkpoint titles are in Czech.

## Repeat the measurement

```sh
git clone https://github.com/lejmr/test-mise-bezel-pants && cd test-mise-bezel-pants/bench
./setup.sh        # unpacks the repositories, downloads mise, Pants and Bazelisk with checksums
./run.sh trial    # the first 5 commits with every tool, about 10 minutes
./run.sh          # all 100 commits, a bit over 2 hours; ./run.sh 2 for two rounds
```

On each commit it runs what a developer would: the check of what the commit affects, then the check of everything. Each
tool starts with empty caches of its own in `/tmp/maxi`, your own caches stay untouched. One exception: before each Bazel
walk the script deletes `/var/tmp/zig-cache`, which rules_zig shares between repositories.

To replay only a part, with one tool:

```sh
ONLY="mise-after bazel" ./run.sh
PATH="$PWD/tools/mise-after:$PATH" python3 runner.py --work /tmp/maxi/try --source "$PWD/repos/mise-after" \
  --results /tmp/try.jsonl phase-a mise --mode cached --from 80 --to 90
```

Pants fails on commit 88, because that commit changes a Pants plugin and the running daemon keeps the old one. `run.sh`
restarts the daemon and carries on.

## The numbers I got

M4 Pro, 14 cores, two rounds on 22 December 2026. The raw data are in
[`bench/results/2026-12-22-m4pro`](bench/results/2026-12-22-m4pro), one JSON line per command with the commit, the
seconds and every task that ran or was skipped. `python3 bench/summary.py bench/results/2026-12-22-m4pro` prints this
table:

| | seconds | started test suites | fastapi tests |
|---|---:|---:|---:|
| `mise-before` | 2132 | 643 | 31 |
| `mise-after` | 1078 | 302 | 6 |
| `pants` | 1098 | 277 | 4 |
| `pants-zigcache` | 1104 | 277 | 4 |
| `bazel` | 734 | 263 | 2 |
| `bazel-noquery` | 672 | 263 | 2 |

`pants-zigcache` and `bazel-noquery` are the one-line changes to Pants and Bazel from `make_fair.py`: a Zig cache kept
between Pants sandboxes, and Bazel without the script that asks it first what is affected.

`mise-split` came a day later and I measured it on a small Linux machine (2 vCPU), next to `mise-after` on the same machine.
The data are in [`bench/results/2026-12-23-linux`](bench/results/2026-12-23-linux):

| | seconds | pytest suites | started test suites | fastapi tests |
|---|---:|---:|---:|---:|
| `mise-after` | 2363 | 204 | 302 | 6 |
| `mise-split` | 2133 | 190 | 288 | 4 |

The seconds will be different on your machine. The number of started suites should not.

## What you cannot repeat from here

- **The steps in between.** Some numbers in the blog post come from development builds of mise and from my prototype.
  Only the released versions are here, so you can repeat the start and the end of the story.
- **Other platforms.** The Pants and Bazel configurations are pinned to macOS on Apple Silicon. On Linux, `setup.sh`
  unpacks the repositories and you can read them, but `run.sh` stops.

## Found a wrong line?

If you know Pants or Bazel better than I do, tell me which line of the configuration to change, in an issue or a pull
request against `history/pants` or `history/bazel`. I will replay the hundred commits and add your number.
