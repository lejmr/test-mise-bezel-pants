# The root pyproject.toml configures ruff and ty of every member (fastapi has its own): its change selects them in
# `--changed-since` runs. A shell_source, not files: files would be put into every test sandbox and a new workspace
# member (the root pyproject.toml lists them) would rerun every test.
shell_source(name="config", source="pyproject.toml")
# The Bun workspace: its root files are read by every web member's checks (install, biome, tsc).
files(name="web", sources=["package.json", "bun.lock", "biome.json", "tsconfig.base.json"])
