# Ideas

Ideas not yet agreed as this repository's work. An entry takes no ID and no
state, and does not authorize starting anything. An idea that needs more than
its row has a page in this folder, named after the row and linked from its
**Idea** cell. Promoting one moves its page, or its row's summary, into a new
epic or feature and deletes both; a dropped idea's row and page are deleted too.

[Back to the specs](../index.md)

| Idea | Summary | Source |
| -- | -- | -- |
| [Per-repository native config](per-repository-native-config.md) | `.claude/settings.local.json`, `.codex/config.toml`, `.codex/hooks.json` per repo, as macsetup used; and whether a post-edit format hook belongs in task-driven repos at all | agentkit v0 review, 2026-11-14 |
| Third-party adapters | entry-point discovery for agents beyond Claude Code and Codex | agentkit v0 review, 2026-11-14 |
| Codex allow rules | managing `~/.codex/rules/default.rules` prefix rules alongside Claude allow lists | agentkit v0 review, 2026-11-14 |
| More packaged skills | `python-simplify` and `gh-fix` from the old pack, which the owner removed from the machine | agentkit v0 review, 2026-11-14 |
| `agentkit upgrade <agent>` | upgrading the agents agentkit configures (Codex, Claude Code), with an explicit target or `--all`, beside `agentkit self upgrade` | owner, 2026-12-03 |
| PyPI distribution | publish as `rn-tools-agentkit` under the `rohitnarayanan` PyPI account, for `uvx rn-tools-agentkit self install` and discovery. `self upgrade` reads GitHub Releases, so PyPI is either a second channel that must stay in step or needs a PyPI release source in rn-forge-tooling. Worth it once agentkit has users beyond the owner's machines | owner, 2026-12-09 |
| Stale skill folders | deleting a dropped skill's `SKILL.md` leaves its empty folder (`~/.claude/skills/dev-team-orchestration/` after the S8.3.1 rename); delete an emptied parent folder under an owned root | local install, 2026-12-13 |
| Quiet staging cleanup | every `apply` prints `Removing directory …/.staging` at WARNING, from `PathUtils.delete`'s own logging; clean up without the warning, or ask pykit for a quiet delete | local install, 2026-12-13 |
