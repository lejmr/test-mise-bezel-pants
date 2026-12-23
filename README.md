# demo monorepo

A Zig library, Python packages in a uv workspace, a FastAPI service and a Bun web app, built and tested with mise.

```sh
mise trust
mise install --monorepo
mise run ci
mise generate git-pre-commit --write   # optional: run the tests before each commit
```

`./situations.sh` replays common changes on a temporary copy and prints which tasks mise ran.
more docs
more docs 2
