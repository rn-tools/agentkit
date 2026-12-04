"""The commands this repo's CLI exposes.

A command function is all a repository writes. The application around it —
the root callback, the standard `--log-level`/`--json` flags, the
error-to-exit-code mapping — is built from the `[cli]` table in
`.rn-forge/kiln/config.toml`.
"""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from pathlib import Path

from rn_forge.cli import CliGroup, DryRunOption, YesOption
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.findings import Severity
from rn_forge.commons.generation import WRITE_ACTIONS, Change
from rn_forge.commons.runtime.console import OutputMode, console
from rn_forge.tooling.install import rnf_home

from rn_forge.agentkit import doctor, operations
from rn_forge.agentkit import review as reviewing
from rn_forge.agentkit.doctor import finding_row, finding_text
from rn_forge.agentkit.sources import SCOPE_WORDS, Scope
from rn_forge.agentkit.targets import Agent, Target, resolve_target

global_app = CliGroup(
    help="Act on the home configuration: ~/.claude, ~/.codex and the share dir.",
    no_args_is_help=True,
)
repo_app = CliGroup(
    help="Act on a git repository: the working directory's, or --path.",
    no_args_is_help=True,
)


def _global_target() -> Target:
    return resolve_target(
        Scope.MACHINE, repo=None, cwd=Path.cwd(), home=Path.home(), rnf_home=rnf_home()
    )


def _repo_target(path: Path | None) -> Target:
    return resolve_target(
        Scope.REPO,
        repo=None,
        cwd=path if path is not None else Path.cwd(),
        home=Path.home(),
        rnf_home=rnf_home(),
    )


def _agents(agent: Sequence[Agent] | None) -> list[Agent]:
    return list(agent) if agent else list(Agent)


def _rows(changes: Sequence[Change]) -> list[dict[str, str]]:
    return [
        {"path": c.path, "kind": str(c.kind), "action": str(c.action)} for c in changes
    ]


def _suggestion_hint(target: Target) -> None:
    count = len(reviewing.review(target))
    if count:
        console.print(
            "{} suggestion(s) for the instruction files; run agentkit {} doctor",
            count,
            SCOPE_WORDS[target.scope],
            markup=False,
        )


def _sync(
    target: Target, agent: list[Agent] | None, force: list[str] | None, dry_run: bool
) -> None:
    result = operations.run_apply(
        target,
        _agents(agent),
        force=force or (),
        dry_run=dry_run,
    )
    if console.mode is OutputMode.JSON:
        console.emit(_rows(result.changes))
        return
    for change in result.changes:
        console.print("{} {}", change.action, change.path, markup=False)
    if (
        not dry_run
        and console.mode is not OutputMode.QUIET
        and any(c.action in WRITE_ACTIONS for c in result.changes)
    ):
        _suggestion_hint(target)


def _doctor(target: Target, agent: list[Agent] | None, show_diff: bool) -> None:
    report = doctor.run_doctor(target, _agents(agent), with_diffs=show_diff)
    if console.mode is OutputMode.JSON:
        console.emit({"findings": [finding_row(f) for f in report.findings]})
    elif console.mode is not OutputMode.QUIET:
        for line in [finding_text(f) for f in report.findings] or ["no findings"]:
            console.rich.print(line, markup=False, emoji=False, soft_wrap=True)
        for text in report.diffs:
            console.print("{}", text, markup=False)
    errors = sum(f.severity is Severity.ERROR for f in report.findings)
    if errors:
        raise AppException("{} error finding(s)", errors)


def _remove(target: Target, yes: bool) -> None:
    result, left = operations.run_remove(target)
    if console.mode is OutputMode.JSON:
        console.emit({"changes": _rows(result.changes), "left": [c.path for c in left]})
    else:
        for change in result.changes:
            console.print("{} {}", change.action, change.path, markup=False)
        for change in left:
            console.print("left in place (drift): {}", change.path, markup=False)
    if target.scope is Scope.MACHINE and (
        yes
        or console.confirm(
            f"Delete {target.work_dir}, including its backups and your overlay?",
            default=False,
        )
    ):
        shutil.rmtree(target.work_dir)


@global_app.command("sync")
def global_sync(
    agent: list[Agent] | None = None,
    force: list[str] | None = None,
    dry_run: DryRunOption = False,
) -> None:
    """Write agent configuration for the scope, transactionally."""
    _sync(_global_target(), agent, force, dry_run)


@global_app.command("remove")
def global_remove(yes: YesOption = False) -> None:
    """Take back everything agentkit recorded in the scope."""
    _remove(_global_target(), yes)


@repo_app.command("sync")
def repo_sync(
    path: Path | None = None,
    agent: list[Agent] | None = None,
    force: list[str] | None = None,
    dry_run: DryRunOption = False,
) -> None:
    """Write agent configuration for the scope, transactionally."""
    _sync(_repo_target(path), agent, force, dry_run)


@repo_app.command("remove")
def repo_remove(path: Path | None = None) -> None:
    """Take back everything agentkit recorded in the scope."""
    _remove(_repo_target(path), False)


@global_app.command("doctor")
def global_doctor(agent: list[Agent] | None = None, diff: bool = False) -> None:
    """Report drift, out-of-date files and suggestions; never writes."""
    _doctor(_global_target(), agent, diff)


@repo_app.command("doctor")
def repo_doctor(
    path: Path | None = None,
    agent: list[Agent] | None = None,
    diff: bool = False,
) -> None:
    """Report drift, out-of-date files and suggestions; never writes."""
    _doctor(_repo_target(path), agent, diff)
