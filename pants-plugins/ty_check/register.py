"""`pants check` with ty, which Pants has no backend for (modelled on its pyright rules).

One ty process per member, the nearest directory with a pyproject.toml, run there like the native `ty check .`: the
member's and the root's pyproject.toml are in the sandbox (ty reads its config from them), third-party packages come
from a venv of the resolve (it also has ty, a dev dependency in uv.lock), first-party code from the source roots of
the checked files' dependencies.
"""

import os
from collections import defaultdict
from dataclasses import dataclass

from pants.backend.python.subsystems.setup import PythonSetup
from pants.backend.python.target_types import (
    PythonSourceField,
    PythonSourcesGeneratorTarget,
    PythonSourceTarget,
    PythonTestsGeneratorTarget,
    PythonTestTarget,
    PythonTestUtilsGeneratorTarget,
)
from pants.backend.python.util_rules.interpreter_constraints import InterpreterConstraints
from pants.backend.python.util_rules.pex import PexRequest, VenvPexRequest, create_pex, create_venv_pex
from pants.backend.python.util_rules.pex_environment import PexEnvironment
from pants.backend.python.util_rules.pex_from_targets import RequirementsPexRequest
from pants.backend.python.util_rules.python_sources import PythonSourceFilesRequest, prepare_python_sources
from pants.core.goals.check import CheckRequest, CheckResult, CheckResults
from pants.engine.fs import MergeDigests, PathGlobs
from pants.engine.internals.graph import transitive_targets
from pants.engine.intrinsics import digest_to_snapshot, execute_process, merge_digests
from pants.engine.process import Process
from pants.engine.rules import collect_rules, concurrently, implicitly, rule
from pants.engine.target import BoolField, FieldSet, StringSequenceField, Target, TransitiveTargetsRequest
from pants.engine.unions import UnionRule


class SkipTyField(BoolField):
    alias = "skip_ty"
    default = False
    help = "If true, `pants check` does not run ty on this target."


class TyArgsField(StringSequenceField):
    alias = "ty_args"
    default = ()
    help = "Arguments of `ty check` for the member of this target (rule levels such as `--ignore deprecated`)."


@dataclass(frozen=True)
class TyFieldSet(FieldSet):
    required_fields = (PythonSourceField,)
    sources: PythonSourceField
    args: TyArgsField

    @classmethod
    def opt_out(cls, tgt: Target) -> bool:
        return tgt[SkipTyField].value


class TyRequest(CheckRequest):
    field_set_type = TyFieldSet
    tool_name = "ty"


@dataclass(frozen=True)
class TyMember:
    directory: str
    field_sets: tuple[TyFieldSet, ...]


def ancestors(path: str) -> list[str]:
    dirs = [path]
    while path:
        path = os.path.dirname(path)
        dirs.append(path)
    return dirs


@rule
async def ty_check_member(member: TyMember, python_setup: PythonSetup, pex_environment: PexEnvironment) -> CheckResult:
    addresses = [fs.address for fs in member.field_sets]
    closure = await transitive_targets(TransitiveTargetsRequest(addresses), **implicitly())
    sources, requirements, config = await concurrently(
        prepare_python_sources(PythonSourceFilesRequest(closure.closure), **implicitly()),
        create_pex(**implicitly(RequirementsPexRequest(addresses))),
        digest_to_snapshot(**implicitly(PathGlobs([os.path.join(d, "pyproject.toml") for d in ancestors(member.directory)]))),
    )
    pex_env = pex_environment.in_sandbox(working_directory=member.directory)
    venv = await create_venv_pex(
        VenvPexRequest(
            PexRequest(
                output_filename="ty_venv.pex",
                internal_only=True,
                pex_path=[requirements],
                interpreter_constraints=InterpreterConstraints(python_setup.interpreter_constraints),
            ),
            pex_env,
            bin_names=("ty",),
        ),
        **implicitly(),
    )
    up = os.path.relpath(".", member.directory)
    input_digest = await merge_digests(MergeDigests([sources.source_files.snapshot.digest, config.digest, venv.digest]))
    result = await execute_process(
        Process(
            argv=(
                os.path.join(up, venv.bin["ty"].path.as_posix()),
                "check",
                "--python",
                os.path.join(up, str(pex_env.pex_root), str(venv.venv_rel_dir)),
                *(f"--extra-search-path={os.path.join(up, root)}" for root in sources.source_roots),
                *(arg for args in dict.fromkeys(tuple(fs.args.value or ()) for fs in member.field_sets) for arg in args),
                ".",
            ),
            input_digest=input_digest,
            working_directory=member.directory,
            append_only_caches={**pex_env.append_only_caches, **(venv.append_only_caches or {})},
            description=f"ty check {member.directory}",
        ),
        **implicitly(),
    )
    return CheckResult.from_fallible_process_result(result, partition_description=member.directory)


@rule
async def ty_check(request: TyRequest) -> CheckResults:
    paths = {fs.address: fs.sources.file_path for fs in request.field_sets}
    candidates = {os.path.join(d, "pyproject.toml") for p in paths.values() for d in ancestors(os.path.dirname(p)) if d}
    found = await digest_to_snapshot(**implicitly(PathGlobs(sorted(candidates))))
    member_dirs = {os.path.dirname(f) for f in found.files}
    members = defaultdict(list)
    for fs in request.field_sets:
        members[next((d for d in ancestors(os.path.dirname(paths[fs.address])) if d in member_dirs), "")].append(fs)
    results = await concurrently(ty_check_member(TyMember(d, tuple(fss)), **implicitly()) for d, fss in sorted(members.items()))
    return CheckResults(results, checker_name="ty")


def rules():
    return [
        *collect_rules(),
        UnionRule(CheckRequest, TyRequest),
        *(
            target.register_plugin_field(field)
            for field in (SkipTyField, TyArgsField)
            for target in (
                PythonSourceTarget,
                PythonSourcesGeneratorTarget,
                PythonTestTarget,
                PythonTestsGeneratorTarget,
                PythonTestUtilsGeneratorTarget,
            )
        ),
    ]
