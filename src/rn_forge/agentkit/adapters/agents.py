"""Artifact specs for the packaged subagents (F8.1)."""

from __future__ import annotations

from rn_forge.commons.generation import ArtifactKind

from rn_forge.agentkit.adapters.spec import ArtifactSpec

AGENTS = ("developer", "po")

CLAUDE: tuple[ArtifactSpec, ...] = tuple(
    ArtifactSpec(
        f".claude/agents/{name}.md",
        ArtifactKind.MANAGED,
        f"agents/{name}.md",
        subagent=name,
    )
    for name in AGENTS
)
