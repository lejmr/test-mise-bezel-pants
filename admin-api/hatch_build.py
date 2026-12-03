"""Puts libwxqc into the package. The wxqc member builds it (`zig build -Doptimize=ReleaseFast` in ../wxqc); this hook
only copies it, so a Python build needs no Zig."""

import shutil
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface
from packaging.tags import platform_tags

WXQC_LIB = Path(__file__).resolve().parent.parent / "wxqc" / "zig-out" / "lib"
SUFFIX = {"darwin": ".dylib", "linux": ".so"}


class WxqcLibrary(BuildHookInterface):
    def initialize(self, version, build_data):
        name = f"libwxqc{SUFFIX[sys.platform]}"
        built = WXQC_LIB / name
        if not built.exists():
            raise RuntimeError(f"{built} is missing: build wxqc first (zig build -Doptimize=ReleaseFast in ../wxqc)")
        lib_dir = Path(self.root) / "src" / "admin_api" / "corrections" / "_lib"
        lib_dir.mkdir(exist_ok=True)
        shutil.copy2(built, lib_dir / name)
        build_data["artifacts"].append(f"src/admin_api/corrections/_lib/{name}")
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{next(iter(platform_tags()))}"
