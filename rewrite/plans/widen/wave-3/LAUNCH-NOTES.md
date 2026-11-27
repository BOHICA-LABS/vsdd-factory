# Wave 3: what each unit's launch notes carry

Kept by the orchestrating session, as `../wave-2/LAUNCH-NOTES.md` is for wave 2. A unit's plan was closed
before these were known; the plan in a unit's worktree is the one its base commit holds, so a later
correction reaches the unit through its launch file (`rewrite/plans/widen/launch/widen-<key>.json`, field
`notes`, committed before the worktree is cut). Where a note and the plan differ, the note holds.

A bullet reaches a unit when its head (the text before the first colon) names the unit's key, as in wave 2.

## Every unit

- The user answered the eighteen questions of the wave's planning (decision D41,
  `rewrite/spec/decisions-later-2.md`, 2026-11-27): answers 3 and 9 are yes, 6 and 17 stay no (6 is item 5 of
  `rewrite/BACKLOG.md`), and the other fourteen defaults stand. The plans already hold it: the round
  `wave3-d41` corrected `delivery-governed`, `survey-upkeep` and `rules-bash`, and section 9.7 of
  `rewrite/plans/widen/wave-3/ORDER.md` is the text that holds over any older sentence of the wave's
  directory.
- A plan's base line reads the commit the unit is cut from.
- A wave 3 plan was written against the promises of wave 2's plans (`../wave-2/ORDER.md` sections 6, 8 and
  9). What a wave 2 unit built in place of its promise is in the lines below that name your unit; the
  orchestrating session adds them as those units land.
- Run your own test files while you work and the whole suite once before you report, inside your turn; a
  file you changed outside your lines of `paths.txt` is named in your return as a hunk; the check command is
  `tools/check.py static`.
- Never clean or empty a directory you did not make. No builder, fixer or reviewer starts a real `claude`
  session, and none copies, changes or writes under a person's Claude Code configuration.
- The real story run that rule 3 of `ORDER.md` section 1 asks before a unit lands is made by the
  orchestrating session from the unit's worktree, not by the unit.

## From decision D41 and the round that wrote it into the plans

- `survey-build` (S3): one row of your plan's 1.3 is overridden. "`hotfix/<v>` on the remote: a person
  (`RS` P3 e); G-T's refusal" now reads "`delivery-governed` D7; until it lands, the refusal of the base"
  (`ORDER.md` 9.7). Nothing that you build changes.
- `rules-bash` (H2): finding RB-6 (a caller that holds `git-read` can read a holdout file with
  `git show <state branch>:<path>`, which `read-walls` does not read) is with the user. Build the cell
  `commands = ["git-read"]` of the wall row `other` and the limit as your plan states them; if the user
  decides that the form is refused, the refusal is built in `read-walls` (H3), not in your rules.

## Spec texts the spec pass did not apply (`RESOLUTIONS.md` section 4)

The round `widen-wave3-spec-pass` applied items 2, 4, 5, 6, 7, 9, 11, 12, 13 and 14. Held:

- `origin-verdict` (P4): item 1 (OV-1: the two event types and `launches_pruned`, the `PostToolUse` row, the
  rule row before `step-results`, the counts of rules and events, the rule's two writes, the property of
  `caller-marker`) changes spec files that `hook-core` (wave 2) changed in its worktree. The orchestrating
  session applies it on the trunk once `hook-core` has landed and before your unit is cut; if a part of it
  makes a test of the trunk fail before your code exists, that part is yours, named here at your cut.
- `rules-bash` (H2): item 3 (in `rewrite/spec/rules/auto-allow.md`, after "the `git-read` family": "of git;
  the host tool's read commands meet the prompt") waits for `auto-allow` (wave 1) to land; the orchestrating
  session applies it then.
- `flags-plan` (F5): item 8: you give the line of `rewrite/spec/topics/state-layout.md` that lists
  `local/flags.json`, F-FILL's memory.
- `survey-build` (S3): item 10: you record the sentence for `rewrite/spec/records/run.md` (`P3REQ-07`
  part 4, SB-F9) when that record exists; otherwise it is `close-out`'s.

## For the orchestrating session at a cut (`RESOLUTIONS.md` section 3, items 5 to 7 and 9)

Not bullets for a unit until checked against the trunk; each becomes a line above when its unit is cut.

1. `gate-release`, `flags-story`: does the reader of `PartRow.story_gate` lie in `G/gatelib.py`? If not,
   `gate-release` has no hunk there and `flags-story` need not wait for it.
2. `flags-story`: where `check` of `R/secrets.py` takes its call after `rules-bash`'s rewrite.
3. `wf-plan`: whether `vsdd gate plan` answers `metrics.lacks` in a cycle with no story (question 2 of its
   plan).
4. `survey-upkeep`: the step names of `discover.js` and `ingest.js` as built, for its 3.8.
5. `survey-build`, `team-sync`: cut from a base that holds seam 3.
6. Before `rules-bash` is cut (`ORDER.md` 9.2): a fix round on the trunk makes the driver pass empty
   attribution keys (`next/tests/e2e/probe.py::_command`: the `--settings` value becomes
   `{"sandbox": {"enabled": false}, "attribution": {"commit": "", "pr": ""}}`) and sees that the story-ready
   project writes no `.claude/settings.local.json` with an `attribution` key; and RB-5 is on the trunk
   (`agents-builders` and `agents-support` of wave 2, whose launch notes carry it).
7. The root `.github/workflows/next.yml` is generated (`python3 -B rewrite/tools/gen_next_yml.py`): it is
   run again after `team-sync` and `team-harness` land, so that the root file gains the jobs `git-floor`
   and `team`. Its first push with them is probe P10-11, and the push waits for the user's word.
8. `spike-bounds` (wave 2) is cut after probe P10-13; its note is in `../wave-2/LAUNCH-NOTES.md`.

## Probe round 10 (`RESOLUTIONS.md` section 5)

Which unit waits for which probe; the answers are added here as the round reports.

| Probe | Unit | Kind | Answer |
|---|---|---|---|
| P10-1 | `skills-control`, `skills-authoring`, `skills-tools` (the first of them) | Scratch | not run yet |
| P10-2 | `skills-tools` | Built | after the unit is built |
| P10-3 | `skills-control` | Built, with two `wf-*` units | after the units are built |
| P10-4 | `prelude` | Scratch, at any time | not run yet |
| P10-5 | `wf-ingest`, `wf-plan` | Scratch | not run yet |
| P10-6 | `wf-spec` | Scratch | not run yet |
| P10-7 | `flags-plan` | Scratch (`ZDOTDIR` set to a scratch folder) | not run yet |
| P10-8 | `spike-walled` | Scratch | not run yet |
| P10-9 | `origin-verdict` | Scratch; it holds no cut | not run yet |
| P10-10 | `wf-spike-discover` | Scratch | not run yet |
| P10-11 | `team-sync`, `team-harness` | Built; the push waits for the user's word | after the units are built |
| P10-12 | `delivery-governed` | Scratch, in a scratch repository the user names | waits for the user to name the repository |
| P10-13 | `spike-bounds` (wave 2), then `spike-walled` | Scratch, before `spike-bounds` is cut | not run yet |
