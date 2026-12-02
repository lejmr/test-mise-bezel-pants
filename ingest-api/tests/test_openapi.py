from ingest_api.openapi import PATH, render


def test_committed_openapi_matches_the_code():
    assert PATH.read_text() == render(), "openapi.json is stale: run `python -m ingest_api.openapi`"
