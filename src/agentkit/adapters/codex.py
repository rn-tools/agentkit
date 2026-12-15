"""The Codex adapter: its machine-scope specs, one module per feature."""

from __future__ import annotations

from agentkit.adapters import hooks, instructions, settings, skills
from agentkit.adapters.spec import Adapter
from agentkit.sources import Scope
from agentkit.targets import Agent

ADAPTER = Adapter(
    Agent.CODEX,
    {
        Scope.MACHINE: (
            *instructions.CODEX,
            *hooks.CODEX,
            *skills.CODEX,
            *settings.CODEX,
        )
    },
)
