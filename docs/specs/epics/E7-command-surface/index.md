# E7 — Command surface

|  |  |
| -- | -- |
| **State** | Closed |
| **Start Date** | 2026-12-03 |
| **Closed Date** | 2026-12-03 |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F7.1 — Scope groups](F7.1-scope-groups.md) | Closed | release-3 | 1 Closed |
| [F7.2 — Doctor](F7.2-doctor.md) | Closed | release-3 | 2 Closed |
| [F7.3 — Sync hygiene](F7.3-sync-hygiene.md) | Closed | release-3 | 3 Closed |

<!-- END derived features -->

The read-only verbs overlap (`plan`, `diff`, `review`, `self doctor`), every
repository command needs `--scope repo`, and a first `apply` in a repository
leaves problems it never mentions. This epic gives the commands one shape: a
`global` and a `repo` group, each with `sync`, `doctor` and `remove`, one
`doctor` that answers "is anything wrong", and a `sync` that says what it left
for the owner.

```text
agentkit doctor                                  # self + global + repo (when inside a git repo)
agentkit global sync|doctor|remove               # ~/.claude, ~/.codex, the share dir
agentkit repo   sync|doctor|remove [--path P]    # git root of the cwd, or P
agentkit self   install|upgrade|uninstall|cleanup|status|doctor
```

Removed, with no aliases: the root `apply`, `plan`, `diff`, `review`, `remove`
and `migrate-v0`, and the `--scope` and `--repo` options.
