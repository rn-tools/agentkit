"""The commands this repo's CLI exposes.

A command function is all a repository writes. The application around it —
the root callback, the standard `--log-level`/`--json` flags, the
error-to-exit-code mapping — is built from the `[cli]` table in
`.rn-forge/kiln/config.toml`.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from rn_forge.cli import CliGroup, DryRunOption, Option, YesOption
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.findings import Finding, Severity
from rn_forge.commons.fs.paths import PathUtils
from rn_forge.commons.generation import WRITE_ACTIONS, Change
from rn_forge.commons.runtime.console import OutputMode, console
from rn_forge.tooling.cli.approval import approve_blocking
from rn_forge.tooling.install import doctor as lifecycle_doctor
from rn_forge.tooling.install import rnf_home

from agentkit import capture, doctor, operations
from agentkit import review as reviewing
from agentkit.doctor import finding_row, finding_text
from agentkit.product import PRODUCT
from agentkit.sources import SCOPE_WORDS, Scope
from agentkit.targets import Agent, Target, resolve_target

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


ForceOption = Annotated[
    list[str] | None,
    Option(
        "--force",
        help="Approve one blocking change by path; for scripts and agents. Repeatable.",
    ),
]
ForceAllOption = Annotated[
    bool,
    Option("--force-all", help="Approve every blocking change, printing each one."),
]


def _apply(
    target: Target,
    agent: list[Agent] | None,
    force: list[str] | None,
    force_all: bool,
    dry_run: bool,
) -> None:
    ask = sys.stdin.isatty() and console.mode is not OutputMode.JSON and not dry_run
    result = operations.run_apply(
        target,
        _agents(agent),
        approve=lambda p, e: approve_blocking(
            target.root,
            p,
            force=force or (),
            force_all=force_all,
            ask=ask,
            entries=e,
        ),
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


def _say(line: str) -> None:
    console.rich.print(line, markup=False, emoji=False, soft_wrap=True)


def _print_findings(findings: Sequence[Finding], diffs: Sequence[str] = ()) -> None:
    for line in [finding_text(f) for f in findings] or ["no findings"]:
        _say(line)
    for text in diffs:
        _say(text)


def _error_count(findings: Sequence[Finding]) -> int:
    return sum(f.severity is Severity.ERROR for f in findings)


def _doctor(target: Target, agent: list[Agent] | None, show_diff: bool) -> None:
    report = doctor.run_doctor(target, _agents(agent), with_diffs=show_diff)
    if console.mode is OutputMode.JSON:
        console.emit({"findings": [finding_row(f) for f in report.findings]})
    elif console.mode is not OutputMode.QUIET:
        _print_findings(report.findings, report.diffs)
    errors = _error_count(report.findings)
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
        PathUtils.delete(target.work_dir)


def _capture(target: Target, agent: list[Agent] | None, dry_run: bool) -> None:
    rows = capture.run_capture(target, _agents(agent), dry_run=dry_run)
    if console.mode is OutputMode.JSON:
        console.emit([row.data for row in rows])
    else:
        for row in rows:
            console.print("{}", row.text, markup=False)
    missed = sum(not row.capturable for row in rows)
    if missed:
        raise AppException("{} item(s) not capturable", missed)


@global_app.command("apply")
def global_apply(
    agent: list[Agent] | None = None,
    force: ForceOption = None,
    force_all: ForceAllOption = False,
    dry_run: DryRunOption = False,
) -> None:
    """Write agent configuration for the scope. On a terminal, asks before overwriting a file changed by hand."""
    _apply(_global_target(), agent, force, force_all, dry_run)


@global_app.command("remove")
def global_remove(yes: YesOption = False) -> None:
    """Take back everything agentkit recorded in the scope."""
    _remove(_global_target(), yes)


@global_app.command("capture")
def global_capture(
    agent: list[Agent] | None = None, dry_run: DryRunOption = False
) -> None:
    """Keep hand edits to owned settings and deleted skills as overlay entries."""
    _capture(_global_target(), agent, dry_run)


@repo_app.command("apply")
def repo_apply(
    path: Path | None = None,
    agent: list[Agent] | None = None,
    force: ForceOption = None,
    force_all: ForceAllOption = False,
    dry_run: DryRunOption = False,
) -> None:
    """Write agent configuration for the scope. On a terminal, asks before overwriting a file changed by hand."""
    _apply(_repo_target(path), agent, force, force_all, dry_run)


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


def _in_git_repository(cwd: Path) -> bool:
    return any((p / ".git").exists() for p in (cwd, *cwd.parents))


def doctor_all(agent: list[Agent] | None = None, diff: bool = False) -> None:
    """Check the install, the home configuration and this repository; never writes."""
    agents = _agents(agent)
    sections: list[tuple[str, str | None, doctor.Report]] = [
        ("self", None, doctor.Report(tuple(lifecycle_doctor(PRODUCT)), ())),
        (
            "global",
            None,
            doctor.run_doctor(_global_target(), agents, with_diffs=diff),
        ),
    ]
    repo = _repo_target(None) if _in_git_repository(Path.cwd()) else None
    if repo is not None:
        report = doctor.run_doctor(repo, agents, with_diffs=diff)
        sections.append(("repo", str(repo.root), report))
    if console.mode is OutputMode.JSON:
        rows: list[dict[str, object]] = []
        for name, root, report in sections:
            row: dict[str, object] = {"name": name}
            if root is not None:
                row["root"] = root
            row["findings"] = [finding_row(f) for f in report.findings]
            rows.append(row)
        console.emit({"sections": rows})
    elif console.mode is not OutputMode.QUIET:
        for name, root, report in sections:
            _say(name if root is None else f"{name} {root}")
            _print_findings(report.findings, report.diffs)
    errors = sum(_error_count(report.findings) for _, _, report in sections)
    if errors:
        raise AppException("{} error finding(s)", errors)
