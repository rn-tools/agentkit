# Release 4 — Capture, spec and delivery

|  |  |
| -- | -- |
| **Status** | shipped |
| **Start Date** | 2026-12-07 |
| **Finish Date** | 2026-12-14 |

`agentkit capture` reads the owned keys and blocks a person has edited by hand
in a native file and writes those edits to the user overlay, so the next
`agentkit global|repo apply` keeps them instead of refusing on drift or
overwriting them, and `agentkit global|repo doctor` reports them unchanged.

On a terminal, `apply` asks before overwriting a file changed by hand, and
`--force-all` approves every such change.

It also ships the spec and delivery workflow: the `spec` and `deliver` skills,
and the `developer` and `po` subagents.

agentkit imports as `agentkit` instead of `rn_forge.agentkit`, and the README
shows the one-command install for a fresh machine.

## Entry criteria

- Release 3 shipped and merged to `main`.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F4.6 — Import module and fresh install](../../specs/epics/E1-E10/E4-lifecycle-and-cutover/F4.6-import-module-and-install.md) | E4 | Closed |
| [F6.1 — `agentkit capture`](../../specs/epics/E1-E10/E6-capture/F6.1-capture-command.md) | E6 | Closed |
| [F7.5 — `apply` asks what to overwrite](../../specs/epics/E1-E10/E7-command-surface/F7.5-apply-asks-what-to-overwrite.md) | E7 | Closed |
| [F8.1 — Packaged subagents](../../specs/epics/E1-E10/E8-spec-and-delivery/F8.1-subagents.md) | E8 | Closed |
| [F8.2 — `spec` skill](../../specs/epics/E1-E10/E8-spec-and-delivery/F8.2-spec-skill.md) | E8 | Closed |
| [F8.3 — `deliver` skill](../../specs/epics/E1-E10/E8-spec-and-delivery/F8.3-deliver-skill.md) | E8 | Closed |

<!-- END derived scope -->

## Exit criteria

- Every feature in Scope is `Closed`.
- `task validate` green.
- No Dependabot pull request is open against `main`, or each open one is listed
  here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
| agentkit | 0.3.0 | v0.3.0 (tagged by CI on merge to main) | `d32e1d7` | `task validate` green (358 passed), `agentkit doctor` and `agentkit repo doctor` no findings, 2026-12-14; no open Dependabot PRs |
