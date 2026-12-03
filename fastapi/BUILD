# Vendored upstream: no ty (native.py `checks`). The tests import docs_src dynamically, read its templates and an image,
# take pytest's config from pyproject.toml ([tool.pytest], which Pants does not discover) and ask importlib.metadata
# for fastapi's version (the wheel, Pants installs it in place of the sources).
python_member(
    src_layout=False,
    sources=["**/*.py"],
    typecheck=False,
    root_config=False,  # its own [tool.ruff]
    test_utils=True,
    test_dependencies=[":src", ":data", ":dist"],
)
files(name="data", sources=["docs_src/**/*", "!**/*.py", "docs/en/docs/img/favicon.png"])
