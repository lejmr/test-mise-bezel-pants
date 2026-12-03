python_member(sources=["hatch_build.py"], test_utils=True)
# libwxqc where hatch_build.py takes it from (wheel) and where it copies it to (tests), as for wxtransform.
zig_output(
    name="libwxqc",
    member="wxqc",
    dependencies=["//wxcalc:sources"],
    command="zig build -Doptimize=ReleaseFast && mkdir -p ../admin-api/src/admin_api/corrections/_lib "
    "&& cp zig-out/lib/libwxqc.dylib ../admin-api/src/admin_api/corrections/_lib/",
    outputs=["wxqc/zig-out/lib/libwxqc.dylib", "admin-api/src/admin_api/corrections/_lib/libwxqc.dylib"],
)
