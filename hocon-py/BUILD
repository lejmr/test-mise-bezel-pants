# zig_hocon: libhocon from hocon (`zig build python` copies it here natively), no ruff and ty on the package only
# (maxi.toml checks). test_capi reads hocon's C header.
python_member(
    src_layout=False,
    sources=["zig_hocon/**/*.py"],
    dist="zig-hocon",
    typecheck="sources",
    ty_args=["--ignore", "deprecated"],  # Python 3.14 deprecates ctypes.POINTER with a string (maxi.toml)
    lint=False,
    dependencies=[":libhocon", ":typed"],
    test_dependencies=[":src", "//hocon/c/hocon.h:../sources"],  # :src for test_main's `python -m zig_hocon`
)
zig_output(
    name="libhocon",
    member="hocon",
    version="0.16.0",
    command="zig build -Doptimize=ReleaseFast python",
    outputs=["hocon-py/zig_hocon/libhocon.dylib", "hocon-py/LICENSE"],
)
resources(name="typed", sources=["zig_hocon/py.typed"])
