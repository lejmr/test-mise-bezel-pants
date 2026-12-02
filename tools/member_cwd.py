"""pytest plugin (`-p member_cwd`, pants.toml). Pants runs pytest in the sandbox root, natively it runs in the member's
directory and tests read files relative to it: change there (pytest's rootdir, the member's pyproject.toml) before
the tests are collected."""

import os


def pytest_sessionstart(session):
    os.chdir(session.config.rootpath)
