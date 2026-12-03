# `gen` reads the schemas of both APIs (openapi-typescript), only the files.
web_member(
    checks=("format", "typecheck", "test"),
    dependencies=["data-api/openapi.json:project", "admin-api/openapi.json:project"],
)
