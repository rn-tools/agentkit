# E6 — Capture hand edits

|  |  |
| -- | -- |
| **State** | Closed |
| **Start Date** | 2026-12-08 |
| **Closed Date** | 2026-12-08 |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F6.1 — `agentkit capture`](F6.1-capture-command.md) | Closed | release-4 | 2 Closed |

<!-- END derived features -->

A hand edit to a file agentkit owns shows as drift, and `apply` refuses until
the edit is overwritten, by answering `y` when `apply` asks or with `--force`
([ADR-0004](../../../../adr/ADR-0004.md)). This epic adds the other way out:
`agentkit capture` writes the edit to the user overlay,
`$RNF_HOME/share/agentkit/config.toml`, so the rendered result matches the file
again. It never writes into the installed package.

## Acceptance

Run 2026-12-08 on `feature/release-4`: `task validate` exit 0, and

```bash
env -u VIRTUAL_ENV PYTEST_ADDOPTS='tests/test_capture.py tests/test_capture_repro.py tests/test_scope_groups.py' task test   # 39 passed
```
