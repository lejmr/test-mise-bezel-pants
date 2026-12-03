python_member(sources=["hatch_build.py"])
# libwxcalc where hatch_build.py takes it from (wheel) and where it copies it to (tests: the package loads it from _lib/).
zig_output(
    name="libwxcalc",
    member="wxcalc",
    command="zig build -Doptimize=ReleaseFast && mkdir -p ../wxtransform/src/wxtransform/_lib "
    "&& cp zig-out/lib/libwxcalc.dylib ../wxtransform/src/wxtransform/_lib/",
    outputs=["wxcalc/zig-out/lib/libwxcalc.dylib", "wxtransform/src/wxtransform/_lib/libwxcalc.dylib"],
)
