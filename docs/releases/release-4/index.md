# Release 4 — Capture hand edits

|  |  |
| -- | -- |
| **Status** | planned |

`agentkit capture` reads the owned keys and blocks a person has edited by hand
in a native file and writes those edits to the user overlay, so the next
`agentkit global|repo apply` keeps them instead of refusing on drift or
overwriting them, and `agentkit global|repo doctor` reports them unchanged.

## Entry criteria

- Release 3 shipped and merged to `main`.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F6.1 — `agentkit capture`](../../specs/epics/E6-capture/F6.1-capture-command.md) | E6 | New |

<!-- END derived scope -->

## Exit criteria

- Every feature in Scope is `Closed`.
- `task validate` green.
- No Dependabot pull request is open against `main`, or each open one is listed
  here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
