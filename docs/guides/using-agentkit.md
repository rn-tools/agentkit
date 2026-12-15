# Using agentkit

agentkit writes and keeps the Claude Code and Codex configuration for the
machine and for each repository. First install is in the README's
[Install section](https://github.com/rn-tools/agentkit#install); this page
covers what you run afterwards.

## Keep agentkit current

```bash
agentkit self status     # the running version and what is installed
agentkit self upgrade    # the latest release, or the recorded ref's current commit
agentkit self cleanup -y # remove every installed version except the active one
agentkit self doctor     # check the install and the share dir
agentkit doctor          # self, global and, in a repository, repo
```

`self doctor` checks the install only: the version, the share dir and leftover
v0 state. Machine findings (a missing `jq`, `gitleaks` or agent) are in
`agentkit global doctor`. `agentkit doctor` runs `self`, `global` and, when you
are inside a git repository, `repo`, with a heading per section, and exits
non-zero if any section has an error. `--diff` and `--agent` pass through to the
global and repo sections.

## Home configuration

`agentkit global` acts on `~/.claude`, `~/.codex` and the share dir.

```bash
agentkit global doctor          # findings by severity; writes nothing
agentkit global doctor --diff   # plus the diff of every drifted or out-of-date file
agentkit global apply --dry-run       # what apply would do, without writing
agentkit global apply                 # write the changes; on a terminal, asks about each file changed by hand
agentkit global apply --force-all     # overwrite every file changed by hand, printing each one
agentkit global apply --force <path>  # overwrite one such file without asking; for scripts
```

`global doctor` exits non-zero only when it reports an error: drift, malformed
markers, a missing `jq`, an invalid overlay. Warnings (a file `apply` would
change) and info rows (suggestions) never change the exit code. On a terminal,
`apply` asks about each file that has drifted, is missing or already exists but
agentkit never wrote: `y`, `n`, `a` (this one and all the rest) or `d` (show the
diff first). A file you decline is left as it is and shown as `keep <path>`;
everything else is written. Without a terminal, or with `--json` or `--dry-run`,
`apply` refuses instead; pass `--force <path>` (repeatable) to overwrite one
file, or `--force-all` to overwrite every such file. After an `apply` that wrote
something, agentkit prints how many suggestions its review has for your
instruction files and points at `doctor`; it never edits outside its markers.

`agentkit global capture` keeps two kinds of hand edit instead of overwriting
them. A changed value of a settings key agentkit owns, such as `effortLevel` in
`~/.claude/settings.json`, becomes an entry in your overlay; a skill or subagent
you deleted is added to that agent's `skills.disabled` or `agents.disabled`.
Capture then records agentkit's state for what it took, so `global doctor`
reports nothing for it and a plain `global apply` leaves the file as it is.

```bash
agentkit global capture --dry-run   # the rows it would write, nothing written
agentkit global capture             # write the overlay and the state
```

Each row is `captured claude.effortLevel`, `disabled claude skill deliver` or
`not capturable <path> (<action>)`. Capture never writes under `~/.claude` or
`~/.codex`, and it rewrites your overlay without its comments. A list value such
as `permissions.deny` is captured whole, so later additions to the packaged list
no longer reach it. Claude's `hooks`, instruction blocks, managed files and
conflicts cannot be expressed in an overlay: capture lists them as not
capturable, captures nothing from that settings file, and exits 1; `doctor`
shows the way back, `apply --force <path>`.

## A repository

Run these in the repository, or pass `--path <path>`.

```bash
agentkit repo doctor                   # the drift check, and suggestions for its instruction files
agentkit repo doctor --diff            # plus the diffs
agentkit repo apply                     # write the changes
agentkit repo apply --path ~/code/app   # a repository you are not in
```

`agentkit repo doctor` is the drift check. It never writes.

## Drift

A hand edit or a blank line between agentkit's markers is drift: agentkit owns
every byte between them, and `doctor` reports it as an error. On a terminal
`apply` asks whether to overwrite it; without one, `apply --force <path>` is the
way back. Keep your own lines outside the markers. You may move a block anywhere
in the file; the next `apply` updates it where it stands.

## Options

- `--agent claude|codex`: limit to one agent (`apply`, `capture`, `doctor`);
  repeatable. Default all.
- `--json`: machine-readable output. It is global, so it goes before the
  subcommand: `agentkit --json repo doctor`.

To take back what agentkit recorded, run `agentkit global remove` or
`agentkit repo remove`.
