"""`python -m ingest_api.openapi` writes openapi.json next to pyproject.toml."""

import json
from pathlib import Path

from wxstore import Store

from .app import create_app

PATH = Path(__file__).resolve().parents[2] / "openapi.json"


def render() -> str:
    return json.dumps(create_app(Store.memory()).openapi(), indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    PATH.write_text(render())
