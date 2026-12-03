"""Puts libwxcalc into the package. The wxcalc member builds it (`zig build -Doptimize=ReleaseFast` in ../wxcalc);
this hook only copies it, so a Python build needs no Zig."""

import shutil
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface
from packaging.tags import platform_tags

WXCALC_LIB = Path(__file__).resolve().parent.parent / "wxcalc" / "zig-out" / "lib"
SUFFIX = {"darwin": ".dylib", "linux": ".so"}


class WxcalcLibrary(BuildHookInterface):
    def initialize(self, version, build_data):
        name = f"libwxcalc{SUFFIX[sys.platform]}"
        built = WXCALC_LIB / name
        if not built.exists():
            raise RuntimeError(
                f"{built} is missing: build wxcalc first (zig build -Doptimize=ReleaseFast in ../wxcalc)"
            )
        lib_dir = Path(self.root) / "src" / "wxtransform" / "_lib"
        lib_dir.mkdir(exist_ok=True)
        shutil.copy2(built, lib_dir / name)
        build_data["artifacts"].append(f"src/wxtransform/_lib/{name}")  # gitignored, so listed to land in the wheel
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{next(iter(platform_tags()))}"  # plain C ABI through ctypes
