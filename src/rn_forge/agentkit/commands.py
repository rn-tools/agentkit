"""The commands this repo's CLI exposes.

A command function is all a repository writes. The application around it —
the root callback, the standard `--log-level`/`--json` flags, the
error-to-exit-code mapping — is built from the `[cli]` table in
`.rn-forge/kiln/config.toml`.
"""

from __future__ import annotations

import shutil
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from rn_forge.cli import CliGroup, DryRunOption, YesOption
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.findings import Severity
from rn_forge.commons.generation import Change
from rn_forge.commons.runtime.console import OutputMode, console
from rn_forge.tooling.install import rnf_home

from rn_forge.agentkit import operations
from rn_forge.agentkit import review as reviewing
from rn_forge.agentkit.findings import scope_findings
from rn_forge.agentkit.sources import Scope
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


def _diff(target: Target, agent: list[Agent] | None) -> None:
    planned, diffs = operations.run_diff(target, _agents(agent))
    if console.mode is OutputMode.JSON:
        console.emit(_rows(planned.changes))
        return
    for text in diffs:
        console.print(text, markup=False)


def _plan(target: Target, agent: list[Agent] | None) -> None:
    agents = _agents(agent)
    findings = scope_findings(target, agents)
    rows: list[dict[str, str]] = []
    if not any(f.code == "agentkit.overlay-invalid" for f in findings):
        rows = _rows(operations.build_plan(target, agents)[0].changes)
    if console.mode is OutputMode.JSON:
        console.emit({"changes": rows, "findings": [f.as_dict() for f in findings]})
    else:
        for row in rows:
            console.print(
                "{} {} {}", row["action"], row["kind"], row["path"], markup=False
            )
        for finding in findings:
            console.print(
                "{} {} {}",
                finding.severity,
                finding.code,
                finding.message,
                markup=False,
            )
    errors = sum(f.severity is Severity.ERROR for f in findings)
    if errors:
        raise AppException("{} error finding(s)", errors)


def _review(target: Target) -> None:
    suggestions = reviewing.review(target)
    if console.mode is OutputMode.JSON:
        console.emit([asdict(suggestion) for suggestion in suggestions])
    elif not suggestions:
        console.print("no suggestions", markup=False)
    elif console.mode is not OutputMode.QUIET:
        for suggestion in suggestions:
            console.rich.print(
                f"{suggestion.path}:{suggestion.line}: {suggestion.code} {suggestion.message}",
                markup=False,
                emoji=False,
                soft_wrap=True,
            )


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


@global_app.command("plan")
def global_plan(agent: list[Agent] | None = None) -> None:
    """Show the per-artifact plan and the scope's findings."""
    _plan(_global_target(), agent)


@global_app.command("diff")
def global_diff(agent: list[Agent] | None = None) -> None:
    """Show what apply would change, writing nothing."""
    _diff(_global_target(), agent)


@global_app.command("review")
def global_review() -> None:
    """Suggest improvements to the scope's instruction files; never writes."""
    _review(_global_target())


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


@repo_app.command("plan")
def repo_plan(path: Path | None = None, agent: list[Agent] | None = None) -> None:
    """Show the per-artifact plan and the scope's findings."""
    _plan(_repo_target(path), agent)


@repo_app.command("diff")
def repo_diff(path: Path | None = None, agent: list[Agent] | None = None) -> None:
    """Show what apply would change, writing nothing."""
    _diff(_repo_target(path), agent)


@repo_app.command("review")
def repo_review(path: Path | None = None) -> None:
    """Suggest improvements to the scope's instruction files; never writes."""
    _review(_repo_target(path))
