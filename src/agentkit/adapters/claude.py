"""The Claude adapter: its machine-scope specs, one module per feature."""

from __future__ import annotations

from agentkit.adapters import agents, hooks, instructions, settings, skills
from agentkit.adapters.spec import Adapter
from agentkit.sources import Scope
from agentkit.targets import Agent

ADAPTER = Adapter(
    Agent.CLAUDE,
    {
        Scope.MACHINE: (
            *instructions.CLAUDE,
            *hooks.CLAUDE,
            *skills.CLAUDE,
            *agents.CLAUDE,
            *settings.CLAUDE,
        )
    },
)
