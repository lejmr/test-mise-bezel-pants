# wx: meteorological observations with corrections

Stations send observations, quality control flags suspicious values, an operator approves corrections in the admin
UI and the user UI shows the corrected data.

This is the tool-neutral source of the app. Every member is built and tested with its own tool only: Zig, uv or Bun.
No build system ties them together.

## Members

| directory | member | language | what it is |
|---|---|---|---|
| `hocon` | hocon | Zig 0.16 | HOCON parser with a C ABI, taken over from `lejmr/zig-hocon` |
| `hocon-py` | zig_hocon | Python | its Python package (ctypes), taken over from the same repository |
| `wxcalc` | wxcalc | Zig 0.17.1 | meteorological calculations with a C ABI |
| `wxqc` | wxqc | Zig 0.17.1 | quality control checks with a C ABI, imports wxcalc as a Zig module |
| `fastapi` | fastapi | Python | the web framework, taken over from `fastapi/fastapi` with its tests |
| `wxmodel` | wxmodel | Python | stations, observations, physical plausibility |
| `wxconfig` | wxconfig | Python | layered HOCON configuration of every service |
| `wxtransform` | wxtransform | Python | derived values, units, resampling and statistics over wxcalc |
| `wxcorrect` | wxcorrect | Python | quality control and correction proposals over wxqc |
| `wxstore` | wxstore | Python | SQLite storage of observations, flags, corrections and their audit |
| `services/ingest-api` | ingest-api | Python | the API stations send to |
| `services/data-api` | data-api | Python | the read API of the user UI |
| `services/admin-api` | admin-api | Python | the API of the operators |
| `web-ui` | web-ui | TypeScript | formatting, chart, table, layout and styles shared by the UIs |
| `web-client` | web-client | TypeScript | API clients typed from the APIs' committed `openapi.json` |
| `web-user` | web-user | TypeScript | the user UI (Vite) |
| `web-admin` | web-admin | TypeScript | the operators' UI (Vite) |
| `simulator` | simulator | Python | synthetic stations with injected sensor faults |
| `cli` | cli | Python | the `wx` command of the operators |
| `e2e` | e2e | Python | tests of the whole flow over the three APIs |

`maxi.toml` lists the same members with their edges. It is data for the measuring harness in `../project`, not part of
the app.

## Edges that cross languages

- **Zig to Python.** A Python member's build hook copies the library a Zig member built, so the Zig member builds first:
  `hocon` to `zig_hocon`, `wxcalc` to `wxtransform`, `wxqc` to `wxcorrect`.
- **Python to TypeScript.** `web-client` generates its types from the `openapi.json` that `data-api` and `admin-api`
  commit. A test in each API fails when that file no longer matches the code.

## Building it natively

`../project/native.py` runs every check of every member, Zig members first, with pinned tools it downloads itself
(Zig 0.16.0 and 0.17.1, uv 0.13.10, Bun 1.4.5; Python 3.14 comes from uv).

```sh
python3 ../project/native.py validate            # everything
python3 ../project/native.py validate wxcorrect  # one member
python3 ../project/native.py exec -- uv lock     # any command with the pinned tools
```

By hand, a member is built the way its README says. For example:

```sh
(cd wxcalc && zig build -Doptimize=ReleaseFast)    # before the Python members that load it
uv sync --all-packages --all-groups --all-extras
(cd wxtransform && uv run pytest)
bun install && (cd web-user && bun run build)
```

## Running it

```sh
WX_HTTP_PORT=8000 uv run python -m ingest_api
WX_HTTP_PORT=8001 uv run python -m data_api
WX_HTTP_PORT=8002 WX_ADMIN_TOKEN=secret uv run python -m admin_api
uv run python -m simulator --url http://127.0.0.1:8000
(cd web-user && bun run dev)     # :5173
(cd web-admin && bun run dev)    # :5174
```

All three APIs read the same database (`WX_DB_PATH`, default `wx.db`).
