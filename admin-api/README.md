# admin-api

The API of the operators: run quality control over a station's series and see what it flags. The checks are the
wxqc Zig library, loaded through ctypes (`admin_api.corrections`); the wheel carries `libwxqc`, copied from
`../wxqc/zig-out/lib` by `hatch_build.py`. `openapi.json` is committed, `python -m admin_api.openapi` rewrites it.
