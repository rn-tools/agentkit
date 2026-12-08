"""Keep hand edits to owned settings and deleted skills as overlay entries."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from rn_forge.commons.fs.documents import DocumentUtils
from rn_forge.commons.fs.state import StateStore
from rn_forge.commons.generation import Action, ArtifactKind, Change, StateEntry
from rn_forge.commons.generation.artifacts import disk_key_values
from rn_forge.commons.lang.collections import DictUtils, MergeResult

from rn_forge.agentkit import adapters, operations
from rn_forge.agentkit.adapters.spec import ArtifactSpec
from rn_forge.agentkit.sources import Scope, load_overlay, load_sources
from rn_forge.agentkit.targets import Agent, Target

__all__ = ["Row", "run_capture"]


@dataclass(frozen=True, slots=True)
class Row:
    """One line of the capture report."""

    text: str
    data: dict[str, object]
    capturable: bool = True


def _not_capturable(change: Change, keys: Sequence[str] = ()) -> Row:
    text = f"not capturable {change.path} ({change.action})"
    if keys:
        text += ": " + ", ".join(keys)
    return Row(
        text,
        {
            "status": "not capturable",
            "path": change.path,
            "action": str(change.action),
            "keys": list(keys),
        },
        capturable=False,
    )


def _source_keys(
    target: Target, agent: Agent, sources: MergeResult, path: str
) -> set[str]:
    """The keys of *path* that the rendered source document supplies."""
    bare = MergeResult(
        config={**sources.config, agent.value: {}}, provenance=sources.provenance
    )
    for artifact in adapters.render(target, [agent], bare):
        if artifact.path == path and artifact.keys:
            return set(artifact.keys)
    return set()


def run_capture(target: Target, agents: Sequence[Agent], *, dry_run: bool) -> list[Row]:
    """Turn hand edits into overlay entries and re-record state for them.

    Raises:
        AppException: The overlay is invalid (raised before anything is written).
    """
    planned, _, _ = operations.build_plan(target, agents)
    sources = load_sources(
        target.scope,
        user_overlay=target.user_overlay,
        repo_overlay=target.repo_overlay,
    )
    owners: dict[str, tuple[Agent, ArtifactSpec]] = {
        spec.path: (agent, spec)
        for agent in Agent
        for spec in adapters.ADAPTERS[agent].specs.get(Scope.MACHINE, ())
    }
    rows: list[Row] = []
    values: list[tuple[str, str, Any]] = []
    names: list[tuple[Agent, str, str]] = []
    state_set: list[str] = []
    state_drop: list[str] = []

    for change in (c for c in planned.changes if c.is_blocking):
        owner = owners.get(change.path)
        artifact = change.artifact
        if (
            change.action is Action.DRIFT
            and artifact is not None
            and artifact.kind is ArtifactKind.KEYS
            and owner is not None
        ):
            agent = owner[0]
            expected = dict(artifact.keys or {})
            disk = disk_key_values(target.root, change.path, tuple(expected))
            differing = [
                k for k, v in expected.items() if k not in disk or disk[k] != v
            ]
            source = _source_keys(target, agent, sources, change.path)
            blocked = [k for k in differing if k in source or k not in disk]
            if not differing or blocked:
                rows.append(_not_capturable(change, blocked))
                continue
            for key in differing:
                rows.append(
                    Row(
                        f"captured {agent.value}.{key}",
                        {"status": "captured", "agent": agent.value, "key": key},
                    )
                )
                values.append((agent.value, key, disk[key]))
            state_set.append(change.path)
        elif (
            change.action is Action.MISSING
            and owner is not None
            and (owner[1].skill or owner[1].subagent)
        ):
            agent, spec = owner
            is_skill = spec.skill is not None
            name = spec.skill or spec.subagent or ""
            noun = "skill" if is_skill else "agent"
            if (agent, noun, name) not in names:
                names.append((agent, noun, name))
                rows.append(
                    Row(
                        f"disabled {agent.value} {noun} {name}",
                        {
                            "status": "disabled",
                            "agent": agent.value,
                            "type": noun,
                            "name": name,
                        },
                    )
                )
            state_drop.extend(
                path
                for path, (a, s) in owners.items()
                if a is agent and (s.skill if is_skill else s.subagent) == name
            )
        else:
            rows.append(_not_capturable(change))

    if dry_run or not (values or names):
        return rows

    overlay = load_overlay(target.user_overlay)
    for agent_name, key, value in values:
        DictUtils.set(overlay, f"{agent_name}.{key}", value)
    for agent, noun, name in names:
        table = "skills" if noun == "skill" else "agents"
        disabled: list[str] = (
            overlay.setdefault(agent.value, {})
            .setdefault(table, {})
            .setdefault("disabled", [])
        )
        if name not in disabled:
            disabled.append(name)
    target.user_overlay.parent.mkdir(parents=True, exist_ok=True)
    DocumentUtils.write(target.user_overlay, overlay)

    fresh = {
        a.path: a
        for a in adapters.render(
            target,
            agents,
            load_sources(
                target.scope,
                user_overlay=target.user_overlay,
                repo_overlay=target.repo_overlay,
            ),
        )
    }
    store = StateStore(target.state_path, entry_type=StateEntry)
    entries = store.load()
    for path in state_set:
        entries[path] = fresh[path].to_entry()
    for path in state_drop:
        entries.pop(path, None)
    store.replace_all(entries)
    return rows
