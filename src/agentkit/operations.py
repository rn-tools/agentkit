"""Plan, apply and diff agentkit artifacts for a target."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from rn_forge.commons.fs.paths import PathUtils
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import (
    BLOCKING_ACTIONS,
    WRITE_ACTIONS,
    Action,
    ApplyResult,
    Change,
    Plan,
    StateEntry,
    apply,
    diff,
    plan,
)

from agentkit import adapters, repository
from agentkit.sources import load_sources
from agentkit.targets import Agent, Target


def _store(target: Target) -> StateStore[StateEntry]:
    return StateStore(target.state_path, entry_type=StateEntry)


class _KeepingStore(StateStore[StateEntry]):
    """A store that writes *keep* back alongside the entries it is given."""

    def __init__(self, path: Path, keep: Mapping[str, StateEntry]) -> None:
        super().__init__(path, entry_type=StateEntry)
        self._keep = dict(keep)

    def replace_all(self, entries: Mapping[str, StateEntry]) -> None:
        """Replace the entry set with *entries* plus the kept entries."""
        super().replace_all({**self._keep, **entries})


def make_executable(path: Path) -> None:
    """Set *path* to mode 0755."""
    path.chmod(0o755)


def build_plan(
    target: Target, agents: Sequence[Agent]
) -> tuple[Plan, dict[str, StateEntry], dict[str, StateEntry]]:
    """Render for *agents* and classify against the target's state.

    Returns the plan, the entries it planned, and the entries of agents not in
    *agents*, which the plan leaves alone.
    """
    sources = load_sources(
        target.scope,
        user_overlay=target.user_overlay,
        repo_overlay=target.repo_overlay,
    )
    artifacts = [
        *adapters.render(target, agents, sources),
        *repository.render(target, sources),
    ]
    entries = _store(target).load()
    others = adapters.owned_paths(target, [a for a in Agent if a not in agents])
    kept = {key: entry for key, entry in entries.items() if entry.path in others}
    rest = {key: entry for key, entry in entries.items() if key not in kept}
    return plan(target.root, artifacts, rest), rest, kept


def run_apply(
    target: Target,
    agents: Sequence[Agent],
    *,
    approve: Callable[[Plan, Mapping[str, StateEntry]], Plan] | None = None,
    dry_run: bool = False,
) -> ApplyResult:
    """Plan, approve the blocking changes, then apply transactionally; unapproved blocking changes raise."""
    planned, entries, kept = build_plan(target, agents)
    if approve is not None:
        planned = approve(planned, entries)
    written = {
        c.path
        for c in planned.changes
        if c.artifact is not None and c.action is not Action.KEEP
    }
    executable = sorted(adapters.executable_paths(target, agents) & written)

    def verify() -> None:
        for path in executable:
            make_executable(target.root / path)

    result = apply(
        target.root,
        planned,
        _KeepingStore(target.state_path, kept),
        staging_dir=target.staging_dir,
        backup_dir=target.backup_dir,
        entries=entries,
        verify=verify,
        dry_run=dry_run,
    )
    if not dry_run:
        PathUtils.delete(target.staging_dir)
    return result


def run_remove(target: Target) -> tuple[ApplyResult, list[Change]]:
    """Take back everything recorded; hand-edited paths are left and returned."""
    entries = _store(target).load()
    planned = plan(target.root, [], entries)
    left = [change for change in planned.changes if change.is_blocking]
    rest = Plan(tuple(change for change in planned.changes if not change.is_blocking))
    result = apply(
        target.root,
        rest,
        _store(target),
        staging_dir=target.staging_dir,
        backup_dir=target.backup_dir,
        entries=entries,
    )
    PathUtils.delete(target.staging_dir)
    return result, left


def run_diff(
    target: Target, agents: Sequence[Agent]
) -> tuple[Plan, list[tuple[Change, str]]]:
    """Return the plan and the non-empty diffs of its write and blocking changes."""
    planned, entries, _ = build_plan(target, agents)
    diffs = [
        (change, text)
        for change in planned.changes
        if change.action in WRITE_ACTIONS | BLOCKING_ACTIONS
        and (text := diff(target.root, change, entries=entries))
    ]
    return planned, diffs
