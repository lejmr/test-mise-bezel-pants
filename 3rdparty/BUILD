# Pants does not read uv.lock. requirements.txt is exported from it (generated, do not edit), then the Pants lockfile:
#   uv export --frozen --all-packages --all-groups --all-extras --no-emit-workspace --no-hashes --no-header \
#     --no-annotate -o 3rdparty/requirements.txt && pants generate-lockfiles
python_requirements(name="reqs", source="requirements.txt")
