# agentkit

agentkit writes and keeps the Claude Code and Codex configuration — instruction
blocks, settings, hooks and skills — for the machine and for each repository,
from packaged defaults plus user and repository overlays. It reports drift when
a file is edited by hand.

## Working here

- Run everything through `task`. `task validate` is the gate.
- A file whose first line says it was generated is owned by kiln: edit
  `.rn-forge/kiln/config.toml` and run `task kiln:apply`, never the file. The
  standard is [.rn-forge/kiln/standard.md](.rn-forge/kiln/standard.md).

## Install

agentkit needs only [uv](https://docs.astral.sh/uv/). On a machine that has
never had it:

```bash
uvx --from git+https://github.com/rn-tools/agentkit agentkit self install
source "$HOME/.rn-forge/env.sh"
```

`self install` installs the latest GitHub release into `~/.rn-forge`, and
`agentkit self upgrade` keeps it current.

## Using agentkit

```bash
agentkit doctor              # self, global and this repository, one section each
agentkit self upgrade        # move to the latest release
agentkit self cleanup -y     # remove old installed versions
agentkit self doctor         # check the install only
agentkit global doctor       # home configuration: drift, out-of-date files, suggestions
agentkit global apply        # home configuration: write it
agentkit global capture      # home configuration: keep hand edits as overlay entries
agentkit repo doctor         # this repository: the same, the drift check
agentkit repo apply          # this repository: write it
```

The full guide is
[docs/guides/using-agentkit.md](docs/guides/using-agentkit.md).

## Uninstall

Run `agentkit global remove`, and `agentkit repo remove` in each repository that
used agentkit, before the lifecycle `agentkit self uninstall`. `uninstall` alone
leaves the configuration agentkit wrote.

## Conventions

- Python 3.14, `src/` layout, pyright strict, ruff for lint and format.
