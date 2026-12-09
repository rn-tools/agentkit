---
name: spec
description: Write or elaborate epics, features, stories, briefs and specs to the repository's own spec standard, slicing work into testable stories and writing a story's build brief once its decisions are settled. Use when the user asks to write, spec, elaborate, slice or plan an epic, feature, story or brief, or to turn an idea into stories.
---

# Spec

Turn an idea into epics, features, stories and briefs written to the
repository's spec standard. The repository owns the format; this skill owns the
method.

## Format

- Read the spec standard before writing: `docs/specs/_structure.md`, or the
  page the agent instructions (AGENTS.md or equivalent) name.
- Follow its page shapes, field order, states and naming. This skill carries no
  template of its own.
- If the repository has no spec standard, say so and stop. Do not invent one.
- Park an idea where the standard says ideas go, and promote it to an epic only
  when the owner agrees.

## Method

1. Read before writing: the agent instructions, the existing epics and their
   features, the ADRs, and the code the work touches.
2. Ask the owner every question that changes the design in one batch, each with
   a recommended option. Record the rest as assumptions, labelled as such.
3. A choice still open becomes a decision story that asks for a reproduction
   and a comparison of options. Never guess it.
4. Slice stories into observable, testable increments of a few hundred lines at
   most, ordered by `Depends on`. Each acceptance line is something a command or
   a test can show.
5. After adding or moving pages, run the repository's generate step (for
   example `task docs:generate`). Never edit a derived region by hand.

## Briefs

A brief is the build file for one story. Its sections come from the standard.

- Write a brief only for the next story, and only once its decisions are
  settled. A decision still open is its own story, so a brief never asks its
  reader to decide.
- Current behaviour states how each new test fails today. Run the code or read
  it; do not predict. A wrong prediction makes a careful implementer stop and
  ask.
- `## Change` names every file the story touches, and what to leave alone. The
  `deliver` skill schedules stories by that list, so a missing file is a
  collision.
- Tests first lists each test by file and name, with the assertion and the
  reason it fails before the change.
- Validation runs the full gate once, after setup and format. Targeted tests go
  in the review re-run, not as a separate full run.
- Name the commit the brief's line references are at, and repeat any repository
  rule the change could break.

## Review

- Before a brief is committed, have the `po` agent read it cold, when the agent
  is available. Give it the feature page, the story ID and the brief.
- Fix each `gap` it reports. Put each `blocker` you cannot fix to the owner;
  do not commit past one.

## Commit

Commit only when the owner asks, and use the message the repository's rules
give. Commit by explicit path.
