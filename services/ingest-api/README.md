# ingest-api

The API stations send observations to. `python -m ingest_api` serves it with the settings of wxconfig
(`WX_PROFILE`, `WX_CONF_DIR`, `WX_HTTP_PORT`). `openapi.json` is committed: `python -m ingest_api.openapi` rewrites it
and a test fails when it differs from the code.
