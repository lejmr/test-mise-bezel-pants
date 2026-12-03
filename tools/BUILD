# The two Zig versions of the repo (build.zig.zon minimum_zig_version): hocon is on 0.16.0, the rest on 0.17.1.
toolchain(
    "zig",
    "0.16.0",
    "tar.xz",
    macos_arm64=("https://ziglang.org/download/0.16.0/zig-aarch64-macos-0.16.0.tar.xz", 52238004, "b23d70deaa879b5c2d486ed3316f7eaa53e84acf6fc9cc747de152450d401489"),
)
toolchain(
    "zig",
    "0.17.1",
    "tar.xz",
    macos_arm64=("https://ziglang.org/download/0.17.1/zig-aarch64-macos-0.17.1.tar.xz", 54001240, "75f1bc7a1e9852f17ec9a0c1895f767c4ec56d46bc8a834920eece1d0359dd8d"),
)
toolchain(
    "bun",
    "1.4.5",
    "zip",
    macos_arm64=("https://github.com/oven-sh/bun/releases/download/bun-v1.4.5/bun-darwin-aarch64.zip", 39827261, "b5d6bc2e13caf14e57c89661e89efd073ff16165b41bfe43882616410609cd10"),
)

python_source(name="member_cwd", source="member_cwd.py", skip_ty=True)
