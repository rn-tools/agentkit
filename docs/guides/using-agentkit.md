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

## Home configuration

`agentkit global` acts on `~/.claude`, `~/.codex` and the share dir.

```bash
agentkit global plan                 # per-artifact plan and findings; drift shows as findings
agentkit global diff                 # full diffs of what sync would change; writes nothing
agentkit global sync --dry-run       # what sync would do, without writing
agentkit global sync                 # write the changes, transactionally
agentkit global sync --force <path>  # take back a drifted file you want agentkit to own
```

`global plan` exits non-zero on any error finding. A file edited by hand shows
up as a finding, and `sync` refuses while it has drifted. Pass `--force <path>`
(repeatable) to have agentkit overwrite it.

## A repository

Run these in the repository, or pass `--path <path>`.

```bash
agentkit repo plan                     # the drift check for this repository
agentkit repo diff                     # what sync would change
agentkit repo sync                     # write the changes
agentkit repo sync --path ~/code/app   # a repository you are not in
agentkit repo review                   # suggest improvements to its instruction files
```

`agentkit repo plan` is the drift check. `review` never writes.

## Options

- `--agent claude|codex`: limit to one agent (`sync`, `plan`, `diff`);
  repeatable. Default all.
- `--json`: machine-readable output. It is global, so it goes before the
  subcommand: `agentkit --json repo plan`.

To take back what agentkit recorded, run `agentkit global remove` or
`agentkit repo remove`.
