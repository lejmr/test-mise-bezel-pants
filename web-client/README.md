# web-client

Typed clients of the wx APIs for the browser apps (`@wx/client`). The types are generated from the committed
`openapi.json` of the APIs by `openapi-typescript` (`bun run gen`, into the gitignored `src/generated/`), so a change of
an API's contract shows up here as a type error.
