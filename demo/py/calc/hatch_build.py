# Ships src/calc/_lib in the wheel (git ignores it, so hatchling would leave it out) and tags the wheel for this platform.
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class LibcalcHook(BuildHookInterface):
    def initialize(self, version, build_data):
        for lib in Path(self.root, "src/calc/_lib").glob("libcalc.*"):
            build_data["force_include"][str(lib)] = f"calc/_lib/{lib.name}"
        build_data["infer_tag"] = True
