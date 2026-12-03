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

## Using agentkit

```bash
agentkit self upgrade       # move to the latest release
agentkit self cleanup -y    # remove old installed versions
agentkit self doctor        # check the install and the machine scope
agentkit plan               # machine scope: what would change, and drift
agentkit apply              # machine scope: write it
agentkit plan --scope repo  # repository scope: the drift check
agentkit apply --scope repo # repository scope: write it
```

The full guide is
[docs/guides/using-agentkit.md](docs/guides/using-agentkit.md).

## Uninstall

Run `agentkit remove --scope machine`, and `agentkit remove --scope repo` in
each repository that used agentkit, before the lifecycle
`agentkit self uninstall`. `uninstall` alone leaves the configuration agentkit
wrote.

## Conventions

- Python 3.14, `src/` layout, pyright strict, ruff for lint and format.
