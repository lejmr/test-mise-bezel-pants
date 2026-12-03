# data-api

Read-only API over the stored observations, for the user UI. `python -m data_api` serves it (wxconfig settings, port
from `WX_HTTP_PORT`). `openapi.json` is committed; `python -m data_api.openapi` rewrites it and the web client is
generated from it.
