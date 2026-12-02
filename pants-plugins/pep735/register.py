"""Pants 2.33 reads the [build-system] of a python_distribution's pyproject.toml with the `toml` package, which fails
on PEP 735 `{ include-group = ... }` in an array of strings (fastapi's [dependency-groups]): IndexError. tomllib reads it."""

import tomllib
from types import SimpleNamespace

from pants.backend.python.util_rules import dists

dists.toml = SimpleNamespace(loads=tomllib.loads)


def rules():
    return []
