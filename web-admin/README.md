# web-admin

The operators' UI: run quality control, review what it flags and approve or reject corrections. Vite app over
`@wx/client` and `@wx/ui`. `VITE_DATA_API` and `VITE_ADMIN_API` are the APIs (defaults `http://127.0.0.1:8001` and
`:8002`); the operator's token is kept for the browser session only. `bun run dev` serves on :5174.
