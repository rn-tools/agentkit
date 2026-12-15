# E8 — Spec and delivery workflow

|  |  |
| -- | -- |
| **State** | Closed |
| **Start Date** | 2026-12-07 |
| **Closed Date** | 2026-12-14 |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F8.1 — Packaged subagents](F8.1-subagents.md) | Closed | release-4 | 2 Closed |
| [F8.2 — `spec` skill](F8.2-spec-skill.md) | Closed | release-4 | 1 Closed |
| [F8.3 — `deliver` skill](F8.3-deliver-skill.md) | Closed | release-4 | 2 Closed |

<!-- END derived features -->

agentkit ships the workflow that turns an idea into merged stories: a `spec`
skill that writes epics, features, stories and briefs to the repository's own
spec standard; a `deliver` skill, formerly `dev-team-orchestration`, that builds
briefed stories one at a time or runs a release unattended; and two Claude
subagents pinned to Sonnet — `developer`, which builds one story from its brief,
and `po`, which reads a story or brief cold and reports what a developer would
have to ask. The Opus session orchestrates, decides and reviews; Sonnet writes
the code.

The epic comes from the agentic-kit draft, written in another session on
2026-10-04 and reviewed against agentkit on 2026-12-07. It took the draft's
pinned implementer, its release-level run control and its review checklist, and
left the rest, as recorded below.

## Considered and rejected

- **A `reviewer` subagent pinned to Opus.** The orchestrating session is already
  Opus and already reviews the diff, so a reviewer subagent pays twice for one
  review. Its checklist moves into `deliver`'s review step instead (S8.3.2).
- **A commit-gate hook running `scripts/check.sh` on every `git commit`.**
  `task validate` is the gate: the developer runs it in the worktree, a
  fast-forward merge needs no re-run, and CI runs it. The hook would double
  the gate's cost on every commit, add a Python hook to keep in step across
  Claude and Codex, and be a repository hook, which
  [the per-repository config idea](../../../ideas/per-repository-native-config.md)
  argues against.
- **A `CLAUDE.md` template for each repository.** kiln generates `AGENTS.md`,
  and agentkit's instruction files are blocks only (E5). The few settings
  `deliver` reads — risky paths, whether tests are parallel-safe, the cap on
  parallel stories — are read from the repository's `AGENTS.md` when present.
- **A `/story` skill.** `deliver` with one story does the same.
- **The draft's commit format, `<ID>: <summary>` plus a body.** Commit messages
  here are the story ID only.
- **One integration branch per release and one worktree per track.** `deliver`
  keeps one worktree per story, fast-forwarded onto the base branch.
- **A `Touches:` field on stories.** A brief's `## Change` list already names
  every file a story touches, and `deliver` schedules by it.
- **Codex subagent files.** `deliver` already runs Codex as an implementer from
  a Claude session. Agents are a Claude artifact only.
