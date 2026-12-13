"""Report a scope's findings, ranked by severity; never writes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rn_forge.commons.findings import Finding, Severity
from rn_forge.commons.generation import WRITE_ACTIONS, Action, Change

from agentkit import operations
from agentkit import review as reviewing
from agentkit.findings import scope_findings
from agentkit.sources import SCOPE_WORDS
from agentkit.targets import Agent, Target

_BLOCKED_CODES = ("agentkit.overlay-invalid", "agentkit.block-malformed")
_RANK = {Severity.ERROR: 0, Severity.WARNING: 1, Severity.INFO: 2}


@dataclass(frozen=True, slots=True)
class Report:
    """The findings of one doctor run, and the diff blocks that go with them.

    Args:
        findings: Every finding, errors first.
        diffs: One text block per drifted or out-of-date file; empty unless
            diffs were asked for.
    """

    findings: tuple[Finding, ...]
    diffs: tuple[str, ...]


def _change_finding(target: Target, change: Change) -> Finding | None:
    word = SCOPE_WORDS[target.scope]
    tail = f"(--force {change.path} without a terminal)"
    match change.action:
        case Action.DRIFT:
            code, severity = "agentkit.drift", Severity.ERROR
            message = (
                "changed by hand since agentkit last wrote it; "
                f"run agentkit {word} apply to overwrite it {tail}"
            )
        case Action.CONFLICT:
            code, severity = "agentkit.conflict", Severity.ERROR
            message = (
                "exists but agentkit never wrote it; "
                f"run agentkit {word} apply to take it over {tail}"
            )
        case Action.MISSING:
            code, severity = "agentkit.missing", Severity.ERROR
            message = (
                "recorded as written but gone; "
                f"run agentkit {word} apply to write it again {tail}"
            )
        case action if action in WRITE_ACTIONS:
            code, severity = "agentkit.out-of-date", Severity.WARNING
            message = f"out of date; run agentkit {word} apply"
        case _:
            return None
    return Finding(code, severity, message, path=change.path)


def _diff_block(target: Target, change: Change, text: str) -> str:
    if change.action is not Action.DRIFT:
        return text
    word = SCOPE_WORDS[target.scope]
    return (
        f"# drift: agentkit {word} apply overwrites this edit "
        f"if you answer y (or --force {change.path})\n" + text
    )


def run_doctor(target: Target, agents: Sequence[Agent], *, with_diffs: bool) -> Report:
    """Collect the scope's findings, plan findings and suggestions.

    Args:
        target: The scope to inspect.
        agents: The agents whose artifacts are planned.
        with_diffs: Also build the diff block of every drifted or out-of-date
            file.

    Returns:
        The findings, errors then warnings then info, each group in the order
        produced.
    """
    findings = scope_findings(target, agents)
    diffs: list[str] = []
    if not any(f.code in _BLOCKED_CODES for f in findings):
        planned = operations.build_plan(target, agents)[0]
        findings.extend(
            f for c in planned.changes if (f := _change_finding(target, c)) is not None
        )
        if with_diffs:
            diffs = [
                _diff_block(target, change, text)
                for change, text in operations.run_diff(target, agents)[1]
            ]
    findings.extend(
        Finding(s.code, Severity.INFO, s.message, path=s.path, line=s.line)
        for s in reviewing.review(target)
    )
    findings.sort(key=lambda f: _RANK[f.severity])
    return Report(tuple(findings), tuple(diffs))


def finding_row(finding: Finding) -> dict[str, object]:
    """Return the JSON shape of *finding*: `line` only when it has one."""
    row: dict[str, object] = {
        "severity": str(finding.severity),
        "code": finding.code,
        "path": finding.path,
        "message": finding.message,
    }
    if finding.line is not None:
        row["line"] = finding.line
    return row


def finding_text(finding: Finding) -> str:
    """Return the text row of *finding*."""
    if finding.path is None:
        where = ""
    elif finding.line is None:
        where = f"{finding.path} "
    else:
        where = f"{finding.path}:{finding.line} "
    return f"{finding.severity} {where}{finding.code} {finding.message}"
