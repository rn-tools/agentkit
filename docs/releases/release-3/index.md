# Release 3 — Capture hand edits

|  |  |
| -- | -- |
| **Status** | planned |

`agentkit capture` reads the owned keys and blocks a person has edited by hand
in a native file and writes those edits to the user overlay, so the next `apply`
keeps them instead of refusing on drift or overwriting them.

## Entry criteria

- Release 2 shipped and merged to `main`.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F4.4 — Lifecycle verbs under `self`](../../specs/epics/E4-lifecycle-and-cutover/F4.4-lifecycle-under-self.md) | E4 | Closed |
| [F4.5 — Usage guide](../../specs/epics/E4-lifecycle-and-cutover/F4.5-usage-guide.md) | E4 | Closed |
| [F6.1 — `agentkit capture`](../../specs/epics/E6-capture/F6.1-capture-command.md) | E6 | New |
| [F7.1 — Scope groups](../../specs/epics/E7-command-surface/F7.1-scope-groups.md) | E7 | Closed |
| [F7.2 — Doctor](../../specs/epics/E7-command-surface/F7.2-doctor.md) | E7 | Closed |
| [F7.3 — Sync hygiene](../../specs/epics/E7-command-surface/F7.3-sync-hygiene.md) | E7 | Closed |

<!-- END derived scope -->

## Exit criteria

- Every feature in Scope is `Closed`.
- `task validate` green.
- No Dependabot pull request is open against `main`, or each open one is listed
  here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
