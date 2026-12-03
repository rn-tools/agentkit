# Using agentkit

agentkit writes and keeps the Claude Code and Codex configuration for the
machine and for each repository. First install is in the
[cutover runbook](../runbooks/cutover-from-v0.md#3-install); this page covers
what you run afterwards.

## Keep agentkit current

```bash
agentkit self status     # the running version and what is installed
agentkit self upgrade    # the latest release, or the recorded ref's current commit
agentkit self cleanup -y # remove every installed version except the active one
agentkit self doctor     # check the install, the share dir and the machine scope
```

`self doctor` covers the machine scope only. It also reports leftover v0 state.

## Machine scope

Machine scope is the default, so `--scope machine` can be left out.

```bash
agentkit plan                 # per-artifact plan and findings; drift shows as findings
agentkit diff                 # full diffs of what apply would change; writes nothing
agentkit apply --dry-run      # what apply would do, without writing
agentkit apply                # write the changes, transactionally
agentkit apply --force <path> # take back a drifted file you want agentkit to own
```

`plan` exits non-zero on any error finding. A file edited by hand shows up as a
finding, and `apply` refuses while it has drifted. Pass `--force <path>`
(repeatable) to have agentkit overwrite it.

## Repository scope

Run these in the repository, or pass `--repo <path>`.

```bash
agentkit plan --scope repo             # the drift check for this repository
agentkit diff --scope repo             # what apply would change
agentkit apply --scope repo            # write the changes
agentkit apply --scope repo --repo ~/code/app  # a repository you are not in
agentkit review --scope repo           # suggest improvements to its instruction files
```

There is no repository-level doctor. `agentkit plan --scope repo` is the drift
check. `review` never writes.

## Options

- `--scope machine|repo`: where the command acts. Default `machine`.
- `--agent claude|codex`: limit to one agent; repeatable. Default all.
- `--json`: machine-readable output. It is global, so it goes before the
  subcommand: `agentkit --json plan --scope repo`.

To take back what agentkit recorded, run `agentkit remove --scope machine` or
`agentkit remove --scope repo`.
