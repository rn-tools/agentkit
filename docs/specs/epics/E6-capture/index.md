# E6 — Capture hand edits

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F6.1 — `agentkit capture`](F6.1-capture-command.md) | New | release-4 | 2 New |

<!-- END derived features -->

A hand edit to a file agentkit owns shows as drift, and `apply` refuses until
the edit is overwritten, by answering `y` when `apply` asks or with `--force`
([ADR-0004](../../../adr/ADR-0004.md)). This epic adds the other way out:
`agentkit capture` writes the edit to the user overlay,
`$RNF_HOME/share/agentkit/config.toml`, so the rendered result matches the file
again. It never writes into the installed package.
