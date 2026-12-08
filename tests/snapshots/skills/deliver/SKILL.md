---
name: deliver
description: Orchestrate implementation of briefed stories, or a whole release, by a chosen implementer (Codex, a Sonnet subagent, or another model's CLI), each in its own git worktree, with Claude as reviewer who code-reviews, closes and merges one story at a time. Use when the user asks to implement a set of stories or a wave of an epic through other agents, hand stories to Codex/Sonnet, "orchestrate the implementation", or to run, deliver or ship a release.
---

# Deliver

Claude schedules stories, starts implementers, reviews their diffs, closes each
story and merges it. Implementers write the code and run the full gate. Claude
never re-implements a story, and spends its tokens on review.

## Invocation

- `deliver <story> [<story> ...]`: story mode; each story has a brief.
- `deliver <release-id> [<epic> ...]`: release mode. The scope is the open
  stories of the features in the release page's Scope table, restricted to the
  named epics.
- `deliver <release-id> resume`: continue an interrupted release run.

## Inputs

Settle these from the request, the repo and memory; ask only for the rest.

| Input | Default |
| -- | -- |
| Implementer | `codex`, `sonnet` or `other` (the user supplies a command); ask if not said |
| Base branch | the current release/feature branch, never `main` unless it is the working branch |
| Gate | the repo's full validation verb (e.g. `task validate`) |
| Parallel runs | the cap in the repo's `AGENTS.md`, else 3 |
| Git | local only: no push, PR or tag unless asked |

## Briefs

The `spec` skill says how a brief is written and what must be settled before
it is; use it for every brief, and for a story without one in story mode.
Commit the briefs on the base branch, because a worktree only sees committed
files, and keep the main checkout clean. Running `deliver` is the owner's ask
to commit the briefs it writes, with the message the repo's rules give.

## Scheduling

- Order by the epic's order and each story's `Depends on`; a dependency closed
  before the run is met.
- Two stories collide when their briefs' `## Change` lists share a file or
  module area; never run them together. Others run in parallel, up to the cap.

## Release mode

### Phase 1: plan (interactive)

1. **Waves:** read the release page's Scope table and each feature's stories
   for the named epics. Group them by `Depends on` and by the overlap of their
   `## Change` lists, at most the cap per wave. A story with no brief yet
   overlaps its own feature's stories.
2. **First-wave briefs:** write them now with `spec`, from settled decisions.
3. **Readiness:** run the `po` agent on each story (Agent tool, subagent_type
   `po`, given the feature page, the story ID and the brief if there is one).
   Fix each `gap`; a `blocker` goes into the questions below.
4. **Preflight:** when any check fails, stop and tell the owner what to fix.
    - The main checkout is clean and on the base branch.
    - The gate passes on the base branch.
    - The permission mode lets Bash, Edit, git and the Agent tool run without a
      prompt; a prompt in phase 2 stalls the run.
    - The implementer is available: `codex --version`, the `developer` agent
      listed, or the user's command found.
5. **Plan:** write `../<repo>-wt/<release-id>.plan.md` with five sections:
   `## Settings` (base branch and SHA, implementer, gate, cap, date),
   `## Scope` (a table of story, feature, `Depends on`, brief state, `po`
   verdict), `## Waves` (a numbered list naming each wave's stories),
   `## Preflight` (each check and its result) and `## Decisions` (the owner's
   answers, one per line).
6. **Questions:** one batch of at most four, each with a recommended option,
   limited to what the repo cannot answer (a blocker, the implementer, a scope
   trim). The last is always "Start phase 2 now?". Record the answers under
   `## Decisions`; phase 1 ends when the owner says start.

### Phase 2: run (unattended)

Ask no question; what the owner must decide goes into the final report.

- **Run log:** append one line to `../<repo>-wt/<release-id>.run-log.md` after
  every state change:

        <UTC time> <story or -> <state> <detail>

    `<state>` is one of `started`, `brief`, `blocked`, `session` (the Codex
    session id), `sent-back`, `approved`, `merged`, `wip`, `skipped`, `paused`,
    `resumed`. Example: `2026-12-07T10:15Z S8.3.2 merged 1a2b3c4`.
- **Each wave:** write the briefs it lacks with `spec`, from the plan's
  `## Decisions` and the code as merged so far, then run `po` on each. A
  `blocker` blocks the story (log `blocked`, mark its dependants skipped); a
  `gap` is fixed. Run the stories through "Per story", merging one at a time;
  the next wave starts from the new base SHA.
- **Failure:** a story still not approved after two fix rounds, or reported
  blocked, is not asked about. In its worktree switch to the branch
  `wip/<story>`, commit its work with the story ID as the message, remove the
  worktree, delete the story branch, mark its dependants skipped
  (transitively), log `wip`, and continue.
- **Decision stories:** the choice waits for the final report; dependants are
  skipped.
- **Limits:** never push, tag or force. Merge only with `git merge --ff-only`;
  when it refuses, rebase once and retry, then treat the story as blocked.
- **Codex quota stop:** log `paused`, leave the worktrees, write the final
  report and end. The owner runs `resume` when quota is back.

### Resume

Ask no question. Rebuild the state from the plan, the run log (each story's
last state, Codex session ids), `git worktree list`, the story and `wip/`
branches, and the base branch log (a story whose ID is a commit subject is
merged). Re-run the preflight, log `resumed`, and continue phase 2: resume each
interrupted Codex session by id, re-launch an interrupted `developer` run on
its worktree, and start the waves not yet started. With no plan, stop.

## Per story

### 1. Worktree

~~~bash
git worktree add -b <prefix>/<story> ../<repo>-wt/<story> <base branch HEAD sha>
~~~

Always pass the base SHA explicitly; tool-managed worktrees (the Agent tool's
`isolation: "worktree"`, a Codex app worktree) may start from `main`.

### 2. Start the implementer

Run it in the background, and do not poll; the harness reports when it exits.

**sonnet** (Claude quota; about 50-150k tokens per story):

- Launch the `developer` agent: Agent tool, `subagent_type: "developer"`,
  `run_in_background: true`, no `isolation`. The prompt holds the absolute
  worktree path and the absolute brief path, and nothing else; the agent's own
  instructions carry the rest.
- Follow-up: send it a message with the fixes, which keeps its context.

**codex** and **other** take the full implementer prompt. Write it to
`../<repo>-wt/<story>.prompt.md`:

~~~text
Implement story <story> in this worktree.

Your instructions are the brief at <brief path>. Read it fully, plus the repo's
agent instructions (AGENTS.md or equivalent), before changing anything.

- Follow the brief exactly. Write the tests under "Tests first" before the
  change, and confirm each fails as the brief says.
- Use only the repo's sanctioned entrypoint (e.g. task verbs), never the
  underlying tools. <repo-specific environment notes, e.g. "unset VIRTUAL_ENV">
- Do not commit, push or create branches. Edit no spec page except the brief's
  ## Result, no generated file, no dependency.
- Run the brief's Validation steps in order. Fix failures your change caused;
  report one that existed before it or lies outside the brief, do not work
  around it.
- If the brief is wrong or ambiguous, write the question in ## Result and end.
- When done, fill in ## Result: each validation command with its exit code,
  the files changed, and any deviation from the brief with its reason.

End with a three-line summary: status (done or blocked), validation exit
codes, and files changed.
~~~

**codex** (OpenAI quota; costs Claude no tokens):

~~~bash
codex exec -C ../<repo>-wt/<story> -s workspace-write \
  -c 'approval_policy="never"' -c sandbox_workspace_write.network_access=true \
  --add-dir <each toolchain cache the gate writes to> \
  -o ../<repo>-wt/<story>.last.txt - < ../<repo>-wt/<story>.prompt.md
~~~

- Toolchain caches: for `uv`, `~/Library/Caches/uv` and `~/.local/share/uv`.
  For node, the npm, pnpm or Nx cache directories. Find them with the tool's
  own command, e.g. `uv cache dir`.
- Network access is needed whenever setup or lint downloads anything. Prefix
  `env -u <VAR>` for variables that leak from Claude's shell, such as
  `VIRTUAL_ENV`.
- Send stdout and stderr to `../<repo>-wt/<story>.codex.log`, appending
  (`>>`). The log header holds `session id: <uuid>`. Read only that line, and
  record the id per story; never read the rest of the log.
- **Resume, never restart.** A follow-up, a ruling on a blocked story, or a
  run cut off by quota resumes the story's own session, so Codex keeps the
  brief, the code it read and its partial work; a fresh `exec` cost a whole
  second run each time. `resume` accepts neither `-C` nor `-s` nor
  `--add-dir`, so run it from the worktree and repeat the sandbox settings with
  `-c`:

  ~~~bash
  cd ../<repo>-wt/<story> && env -u VIRTUAL_ENV codex exec resume <session-id> \
    -c 'sandbox_mode="workspace-write"' -c 'approval_policy="never"' \
    -c sandbox_workspace_write.network_access=true \
    -c 'sandbox_workspace_write.writable_roots=["<cache>", ...]' \
    -o ../<story>.last.txt "<fixes or ruling>" >> ../<story>.codex.log 2>&1
  ~~~

  Resume by id, not with `--last`: with parallel runs, the newest session may
  belong to another story. Start a fresh `exec` only when the session cannot
  be found, and tell Codex its earlier work is in the worktree.
- **Quota:** a usage-limit stop is a non-zero exit, an empty `-o` file and a
  `usage limit` line in the log (`grep -c "usage limit"`, no transcript). Do
  not restart. In story mode, wait until the user confirms the quota is back,
  then resume each session with "continue where you stopped"; in release mode,
  see phase 2.

**other** (the user supplies the command):

- Run the user's command template, with the worktree, prompt file and output
  file substituted in; e.g. for another Claude model
  `claude -p --model <model> --add-dir <worktree> < <prompt file> > <out file>`,
  run from the worktree. Confirm it with the user once, before the first run
  (in release mode, in phase 1).

### 3. Review

Read only the implementer's final message (the `-o` or out file, or the
subagent's report), the brief's `## Result`, and the diff. Never read a
transcript.

1. **Result:** every validation step shows exit 0; a missing step or a
   non-zero exit sends the story back.
2. **Diff:** `git -C <worktree> diff --stat`, then file by file, against the
   brief and the story's acceptance: correctness, scope, the repo's rules on
   docstrings, comments and boundaries, and no edits to generated files.
3. **Tests:** the tests in the diff are the brief's Tests first, unchanged
   since the failing run the developer reports: none weakened, skipped or
   edited to pass.
4. **Assumptions:** one that needs the owner's decision is not settled by the
   implementer or by you; carry it to the final report.
5. **Findings:** write each as `[severity] path:line — problem — fix`, with
   severity `blocker` or `gap`, and send them to the same implementer session.
   Edit yourself only when the fix is a line or two. Each send-back is one fix
   round.
6. **Blocked:** a reported pre-existing failure or ambiguous brief stops the
   story: in story mode ask the user, in release mode see phase 2.

### 4. Close and merge (build story)

In the worktree:

1. Flip the story to `Closed (<date>)`, copy any contract settled in the brief
   into its acceptance, and add at most one outcome line.
2. Delete the brief, run the repo's derive or generate step, then its format
   verb. Unformatted spec edits fail the next implementer's gate.
3. Commit, with the subject being the story ID and the attribution trailer.
4. If the base branch moved, rebase. If the rebase brought in other changes,
   run the brief's review re-run, or the repo's test verb if it cannot target.
5. From the main checkout, `git merge --ff-only <prefix>/<story>`.
6. `git worktree remove ../<repo>-wt/<story>`, then delete the branch.

The implementer already ran the full gate on that exact tree, so a
fast-forward merge needs no re-run.

### 5. Decision stories

Review the reproduction and comparison in `## Result`, put the choice to the
user with your recommendation, then write the ADR or settled acceptance, close
the story the same way, and write briefs for the stories it unblocks.

### 6. Feature close

When a feature's last story merges, run the full gate once on the base branch
and close the feature per the repo's spec rules.

## Reporting

- **Story mode:** after each story, one line: story, verdict (merged, sent
  back or blocked) and commit. At the end, what merged, what is blocked and
  why, and the validation evidence; report a failure with its output.
- **Release mode, at the end of the run:** write the final report at the top
  of the run log, under its title, and give the same text in chat. It lists
  each story's result (merged, wip, skipped or blocked) and commit; what needs
  the owner's review (carried assumptions, open decisions, unresolved
  findings); the leftover `wip/` branches; and the gate evidence.
- Send a one-line notification when a notification tool is available.

## Token discipline

- Keep implementer output in files, and read only final messages; review diffs
  per file; write briefs only when the story is next.
- For a long run, start a fresh Claude session per wave: the plan, the run log
  and git hold all the state, and `resume` rebuilds it.
