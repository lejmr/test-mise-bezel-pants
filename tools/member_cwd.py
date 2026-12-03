"""pytest plugin (`-p member_cwd`, pants.toml). Pants runs pytest in the sandbox root, natively it runs in the member's
directory and tests read files relative to it: change there (pytest's rootdir, the member's pyproject.toml) before
the tests are collected. Pants puts the source roots on sys.path relative to the sandbox root: absolute first, a test
passes sys.path to a subprocess in another directory (zig_hocon's test_main)."""

import os
import sys


def pytest_sessionstart(session):
    sys.path[:] = [os.path.abspath(p) for p in sys.path]
    os.chdir(session.config.rootpath)
