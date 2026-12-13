# Release 3 — Command surface

|  |  |
| -- | -- |
| **Status** | shipped |
| **Start Date** | 2026-11-25 |
| **Finish Date** | 2026-12-05 |

The lifecycle verbs move under `agentkit self` (F4.4), a usage guide covers
routine operations (F4.5), and E7 reshapes the command surface:
`agentkit doctor` checks self, global and repo in one run,
`agentkit global|repo apply`, `doctor` and `remove` replace the root verbs and
`--scope`, `repo --path` targets another repository, and `apply` points at
suggestions, clears its staging directory and stops logging internals.

## Entry criteria

- Release 2 shipped and merged to `main`.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F4.4 — Lifecycle verbs under `self`](../../specs/epics/E1-E10/E4-lifecycle-and-cutover/F4.4-lifecycle-under-self.md) | E4 | Closed |
| [F4.5 — Usage guide](../../specs/epics/E1-E10/E4-lifecycle-and-cutover/F4.5-usage-guide.md) | E4 | Closed |
| [F5.3 — `CLAUDE.md` block survives the repository's Markdown formatter](../../specs/epics/E1-E10/E5-blocks-only-instruction-files/F5.3-claude-block-formatter-stable.md) | E5 | Closed |
| [F7.1 — Scope groups](../../specs/epics/E1-E10/E7-command-surface/F7.1-scope-groups.md) | E7 | Closed |
| [F7.2 — Doctor](../../specs/epics/E1-E10/E7-command-surface/F7.2-doctor.md) | E7 | Closed |
| [F7.3 — Sync hygiene](../../specs/epics/E1-E10/E7-command-surface/F7.3-sync-hygiene.md) | E7 | Closed |
| [F7.4 — `apply` replaces `sync`](../../specs/epics/E1-E10/E7-command-surface/F7.4-apply-verb.md) | E7 | Closed |

<!-- END derived scope -->

## Decisions

- [ADR-0004](../../adr/ADR-0004.md): updated; its pointer to capturing a native
  hand edit now links [E6](../../specs/epics/E1-E10/E6-capture/index.md)
  instead of the ideas page.

## Breaking changes

- The root verbs `apply`, `diff`, `plan`, `review` and `remove`, and the
  `--scope` and `--repo` options, are replaced by the `agentkit global` and
  `agentkit repo` groups: `apply`, `doctor` and `remove`. There are no
  aliases. The verb that writes a scope is `apply`; `sync` existed only on the
  unreleased branch, so the change from 0.1.0 is `agentkit apply --scope repo`
  to `agentkit repo apply`.
- `plan`, `diff` and `review` are folded into `doctor` (`--diff` shows the
  diffs, `--json` the findings).
- The lifecycle verbs (`install`, `upgrade`, `uninstall`, `cleanup`, `status`,
  `doctor`) move under `agentkit self`; `self doctor` checks the install only,
  and the machine findings appear in `global doctor`.
- `migrate-v0` is removed.

## Progress

Shipped. F5.3 made the repository `CLAUDE.md` block formatter-stable, and F7.4
named the write verb `apply`. Capture (E6, F6.1) moved to
[Release 4](../release-4/index.md).

## Commits

`git log --oneline --grep=S4.4 --grep=S4.5 --grep=S7 --grep=E7 --grep=F7.4 --grep=F5.3 --grep=S5.3`

```text
2c0b851 S7.4.1, F7.4, E7 close
1a8a1fc F7.4 spec, S7.4.1 brief
b0026d0 S5.3.1 sync
094245c S5.3.1, F5.3 close
fc91447 S5.3.1 brief
9005e19 F5.3 spec
060c587 S7.2.2, E7 close
4c72692 S7.3.1
ccf8a31 S7.3.1, S7.2.2 briefs
ce0bdc8 S7.2.1
44fd56a S7.2.1 brief
99bfa9d S7.1.1
d9544ad S7.3.3
7468e1d S7.3.3 brief
ccad410 S7.3.2
4bf9c21 S7.1.1, S7.3.2 briefs
529ba59 E7 specs
9c8624e S4.5.1
872b7ab S4.4.1
```

## Exit criteria

- Every feature in Scope is `Closed`.
- `task validate` green.
- No Dependabot pull request is open against `main`, or each open one is listed
  here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
| agentkit | 0.2.0 | v0.2.0 (tagged by CI on merge to main) | `2c0b851` | `task validate` green (304 passed), `agentkit repo doctor` no findings, 2026-12-05; no open Dependabot PRs |
