# `gen` reads the schemas of both APIs (openapi-typescript), only the files.
web_member(
    checks=("format", "typecheck", "test"),
    dependencies=["services/data-api/openapi.json:project", "services/admin-api/openapi.json:project"],
)
