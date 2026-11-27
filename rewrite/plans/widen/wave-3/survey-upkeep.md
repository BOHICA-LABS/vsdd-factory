# Unit plan: `survey-upkeep` (wave 3)

Package S3 (`SP/packages/S3.md`), its second part: the planning close cut `survey-build` in two
(`ORDER.md` 2; `RESOLUTIONS.md`, WC3-9 and WC3-10), and this unit is cut After it. Base: trunk
`8e1bbf81`. Everything it builds on is a promise, read as code at the cut: `SB` = `survey-build.md`
here; `SV`, `BLP`, `DP`, `ST` = `survey-plan.md`, `baseline.md`, `delivery-pr.md`, `status.md` of
`../wave-2`. Paths as `../ORDER.md`; `FR` = `S/surveys`; `WT` = `S/worktrees.py`; `SP` =
`rewrite/spec`; `BL` = `vsdd.gates.baseline`; `RS`, `RW` = `RESOLUTIONS-{state,workflows}.md`
here; `ORDER.md` is this wave's; a test `x::n` is `test_<n>` of the file `x` stands for (section
2). Section and decision numbers are the uncut plan's, so that what other plans cite still
points here: 3.3 and 3.6, D1, D2, D4, D5 and D8 are `SB`'s.

## 1. Scope

**1.1 Built by this unit.** The hotfix opening; adoption and the `conflict` unit; `create_spike`,
spike retention; the baseline's late measurements; status `proven`; the repair of a dead
lock-free run and of a descoped story's worktree; the stage of a `discover` scan and of a `spike`
run, judged with no step record (`RW` S1f); the ingest packet's rows (WI-1).

**1.2 Already there** (`SB`, at the cut). The frames, units, verdicts and routes; `WT.target_of`
and `hotfix_branch`; `story_unit.build` reads the closure key `adoption`. At the trunk:
`spikes._named_worktree` calls `getattr(worktrees, "create_spike", None)(root, name, branch,
commit)`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| Claims; adoption's rows `here`, `elsewhere` | `team-claims` (4), `team-delivery` (6) | `AdoptionError("claim_not_built")` (`ad::claims`) |
| `hotfix/<v>` on the remote, in `pr` mode | `delivery-governed` D7 (D41, answer 3; `ORDER.md` 9.7) | The opening pushes nothing and notes nothing about the remote (`hf::open`) |
| A closed spike's branch; a quick spike's platform worktree | Question 1; nobody | Kept (`sp::branch_kept`) |
| Old spike admission files | The admission store's owner (`RS` 4; `close-out`) | Nothing is deleted |

**1.4 Ordinary use.** No shell text is read: no corpus. Every row through `bin/vsdd`. Rows 9 to
14 keep the uncut plan's numbers.

| # | Row | Must | Test |
|---|---|---|---|
| 9 | `survey feature --severity critical --request-uri <t>` beside an open cycle | cycle `hotfix-<v>`; `hotfix/<v>` at the tag | `hf::open` |
| 10 | `vsdd spike open --name x --run <id>` | `.worktrees/spike-x` on `spike/x` | `sp::create` |
| 11 | `pr` mode, a second clone: a remote story branch with the tool's open pull request; without | adopted; blocked `conflict` | `ad::adopt`, `::conflict` |
| 13 | `survey plan` once `[commands]` is filled; `survey story`, red lost at an earlier commit | the parts taken; red measured | `bl::take`, `::red_at` |
| 14 | `vsdd status --fix` | a dead run ended; a descoped story's worktree gone | `sr::repairs` |
| 17 | `checkpoint discover --run <id>` after a scan whose `register` step was a clerk's relay | decision `ideas`, the run closed | `up::scan` |
| 18 | `checkpoint spike --run <id>` after a recorded finding | `ok` true, the run ended | `up::spike` |
| 19 | `checkpoint ingest --run <id>` at a close | the `spec` packet holds 3.8's lines | `up::ingest_packet` |
| 20 | Refused: a scan one of whose candidates never reached the registry; a spike run with no entry | `partial`, the candidate named; `SV`'s answer | `up::scan_open`, `::spike_none` |

## 2. Files

**New.** `S/adoption.py`; `S/status_survey_build.py`;
`FR/row_{baseline,spikes,conflict,scan,ingest_packet}.py`; `U/survey_upkeep_project.py`;
`U/test_survey_upkeep_{hotfix,adopt,spikes,baseline,status,stages}.py`, cited as `hf`, `ad`, `sp`,
`bl`, `sr`, `up`; `X/test_delivery_governed__survey_upkeep.py` (3.1). The two cross tests of 3.8
are their consumers' files.

**Extended, off the story path** (each a hunk of `paths.txt`). `FR/feature.py` (`SV`'s): the
hotfix opening in place of M5; `hotfix_version(version) -> str`. `WT`: `create_spike`, added.
`S/status_report.py`: one `Section` (additive). `S/catalogue.py::_status_rows`: one row (3.7).
`ST`'s `spike_worktrees` repair, in the file as `ST` built it: 3.7's clause. `S/registers.py`:
the public name `idea_key = _idea_key`.

**Story-path statements that change** (`ORDER.md` 1).

| File: statement | Change | Held by, unchanged |
|---|---|---|
| `S/remeasure.py::_unrestorable_red` | Returns the red gate's answer measured `at` the entry's commit | `U/test_story_ready.py`; `U/test_remeasure.py` but its one edited case |
| `FR/units.py::admit_units` (`SB`'s) | Added, before `admit`: the adoption call of 3.4; no statement of `SB`'s changes | `SB`'s `un::readmit` |

Edited, one case: `U/test_remeasure.py::test_red_at_earlier_commit_is_unrestorable`.

**Generated.** None; no schema edit: `adoption` is a key of the open closure schema.

**Spec files,** each after `SB`'s edit of it. `SP/commands/survey.md`: the hotfix opening, D3, D6.
`commands/checkpoint.md`: D7, `spike_prune`, 3.8's two rules. `topics/cycles.md`: D3.
`topics/worktrees.md`: `create_spike`, and P3REQ-12's sentence (`RS` P13).

**Not touched.** `S/{survey,checkpoint,route,story_unit,unit_outcome,admission}.py` and every
other file of `SB`; `G/`, `D/`, `WF/`, `TW/`, `E/`; the builders of `U/`.

**Test support.** `U/survey_upkeep_project.py`, on `survey_build_project`, `story_ready` and the
`gh` double; one path with a space and `é`.

## 3. Interfaces this unit provides

**3.1 The hotfix opening.** Where `SV`'s `feature` survey answers M5 (a `critical` request beside
an open cycle of another kind), it now opens the cycle `hotfix-<v>` by `cycles.cycle_open(root,
..., id=, baseline=<the last release's tag>)`, with the run and the lock in the hotfix's scope
(`SB` 3.1), and `WT.target_of` makes `hotfix/<v>`. `hotfix_version(version) -> str` is D3.

In `pr` mode the opening makes no push and adds no line about the remote to `config.notes` (D41,
answer 3; `ORDER.md` 9.7, and promise 17 of its 6.1). It relies on `delivery-governed` D7: that
unit puts `hotfix/<v>` on the remote at the hotfix's first delivery, by one plain push, never
forced, that only creates the branch at the release tag's commit and is not made when the branch
is already there; where the repository refuses the push, its G-T gives the person's command. What
D7 reads is what this opening leaves: a cycle record of kind `hotfix` whose `baseline` is the
tag's name, and `refs/heads/hotfix/<v>` at that tag's commit (`hf::open`). The cross test,
`X/test_delivery_governed__survey_upkeep.py`, written here and not run: the real opening in `pr`
mode, the hotfix's story made deliverable on `DP`'s `deliverable_pr`, the real `story deliver`;
the remote's `update` hook (`ORDER.md` 9.7) logged one change, `refs/heads/hotfix/<v>` from forty
zeros to the tag's commit, and the delivery is `merged`.

**3.2 Rows,** each one new module of `FR/`, a no-op in a frame it does not serve: `baseline_take`
(survey, after `settle`: D6); `baseline_contracts` (checkpoint, after `closure`: D7);
`spike_prune` (checkpoint, after `release`: it calls `ST`'s repair, 3.7); the packet row
`conflict`, the line `Adoption: <detail>` in a `blocked` packet of the story (`RS` P4); `scan`
and the three ingest packet rows (3.8). While `baseline take` or red `at` runs, the survey
answers path D.

**3.4 `S/adoption.py`.** `look(root, config, cycle, story) -> Facts` (heads, pull,
`unreadable`; no remote head in `local` mode); `RULES: dict[str, tuple[Rule, ...]]` with the one key
`"none"`; `decide(claim, facts) -> Verdict(action, reason)`, one loop, first match; a claim that is
no key: `AdoptionError("claim_not_built")`. `apply(root, facts)` runs `adopt`. `admit_units` calls
`look`, `decide("none", facts)` and `apply` for each story before `admit`, under the parent's
lock; `conflict` writes the closure key `adoption = {kind: "conflict", detail: <M7's text>, at}`
by `closure_update`, and any other answer empties it (`{}`): `RS` P4.

| # | `none`: when | Action |
|---|---|---|
| 1 to 3 | no remote head; the story delivered; the remote head is the local head or its ancestor | `none` |
| 4 | an open pull request of the branch with the trailer line; the recorded base an ancestor of the remote head | `adopt` |
| 5 | a local run record names the story | `none` |
| 6 | else, `unreadable` included | `conflict` |

**3.5 `WT.create_spike(root, name, branch, base) -> Path`**: idempotent as `create_story`, its
`WorktreeError` codes but `not_descendant`. With it `spike open --name` makes the worktree, and
the base's worktree remedy is no longer answered (`wf-spike-discover` A8).

**3.7 Other names.** `status_survey_build`: problem `dead_run`; `REPAIRS` `dead_runs`,
`descoped_worktrees` (ids with underscores, `RS` P13). A spike worktree has one remover, `ST`'s
`spike_worktrees` repair; its retention clause "`recorded` plus `spikes.retain_days` is past"
gains "or the entry's asker is a step of a story (`spikes.unit_of(asker)` is `story/<id>`) and
`decisions.story_done(<id>)`". `catalogue`: the row `(frozenset({"verification-property"}),
"proven", _proven)`, by `decisions.proven_properties`. `registers.idea_key(title) -> str`.

**3.8 Stages judged with no step record, and the ingest packet** (`ORDER.md` 6.1: promised to
`wf-spike-discover` and `wf-ingest`, in the form of `RS` P9 a).
- **A `discover` scan** (the run's subject is `""` and it has no request). `FR/row_scan.py`:
  `FR.Row("survey", "done", "scan", fn)` and its twin after the checkpoint's `stages`. `register`
  is in `done`, and so counts for `SV` D8's close with decision `ideas`, when the run holds a
  final `done` record named `score-product-owner`, `score-architect` and `score-adversary`
  (`-retry<n>` cut) and, for every `title` of `data.candidates` in its final `done` `synthesize`
  record, `registers.idea_key(title)` is the key of an entry of `registers.ideas(root)`. No
  candidate: done. Else not done, and `ctx.hold` gains `the scan's candidate "<title>" is not in
  the idea registry: run /vsdd-factory:discover again`.
- **A `spike` run.** The same module: `done` holds `finding` when `spikes.spikes_list(root)` has
  an entry of this run (its asker's run, or a session line's; read at the cut) with a verdict, or
  for a named spike a session line of the run. That meets `SV` D8's "a done record": the
  checkpoint answers `ok` true and ends the run. With no such entry: `SV`'s answer, unchanged.
- **The ingest packet** (WI-1). `FR/row_ingest_packet.py`: three `FR.Row("packet", "review",
  <name>, fn)`, each `fn(root, cycle, detail) -> list[str]`, `[]` unless the closing frame is
  `ingest`. `low_confidence`: each line of the final `done` `synthesis` record's `summary` that
  begins `Low confidence:`. `security_critical`: `<key>: <title>` for each finding of severity
  `critical` in the final `done` `security` record. `baseline_parts`: `<part>: <mode>` for each
  part of `BL.read(root, <the ingest's baseline>)`. Lines are scrubbed and clipped as `packets`
  does; an absent record or key gives `SV` 5.1's line "the <step> step returned no <field>". The
  step names are `wf-ingest` 3.3's, read at the cut.
- Cross tests, written by the consumers, the stage-done part only:
  `X/test_survey_upkeep__wf_spike_discover.py` (a scan's dumped records and a real `idea
  register`, then the real checkpoint: decision `ideas`; a real spike run: `ok` true);
  `X/test_survey_upkeep__wf_ingest.py` (the packet's three kinds of line).

**Messages** (`hf::remedies`, `ad::remedies` run each remedy). M7 "story <s>: <remote>/<branch> at
<sha12> is not this clone's and has no pull request of the tool: git ls-remote --heads <remote>
refs/heads/<branch>". M9 "no released version to cut a hotfix from; <CR> is queued:
/vsdd-factory:feature <CR>".

## 4. Interfaces this unit needs

**In the code at the base** (each opened): `spikes.{spikes_list, unit_of, _named_worktree}`;
`registers.{ideas, _idea_key, register_ideas}`; `decisions.{story_done, proven_properties}`;
`runs.{runs_list, run_end}`; `WT.create_story`; `remeasure._unrestorable_red`.

**Seams,** all After, real code at the cut: `SB` 3.1 to 3.3 and 3.5 (`admit_units`' place before
`admit`, `descope`, `target_of`, `hotfix_branch`, `FR.Row`, `Ctx.hold`, `Frame.steps`); `SV` 3.4
to 3.6, D8 (the M5 branch of `FR/feature.py`; the packet table; the close rules of `discover` and
`spike`); `BLP` 3.2, 3.6 (`BL.{read, PARTS, create, take_job}`, the red gate's `at=`); `DP` 3.4,
5.4 (`host.{serves, find, plain_run}`, `remote.address`, the trailer test); `team-core` P8; `ST`
3.3, 5.3 (its `spike_worktrees` repair as one callable; `SR.SECTIONS`); `cycles` 3.1
(`cycle_open(..., id=, baseline=)`).

**Same wave, no After.** `wf-spike-discover` and `wf-ingest` code against 3.5 and 3.8 and write
the cross tests; until this unit lands their runs end `partial`, and `spike open --name` answers
the worktree remedy. `delivery-governed` 3.7: no delivery state carries a conflict (`RS` P4);
G-T's text is its own. Its D7 makes the one push of `hotfix/<v>` (3.1): no code of it is called
here, and until it lands a `pr` delivery of a hotfix story answers the refusal its base gives.

**One home for each fact.** Read, never retyped: `BL.PARTS`, `delivery.local.TRAILER`, the
registry's key. New shared names: those of section 3.

**Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). `git ls-remote
--heads origin refs/heads/story/S-1.01`: `<sha><TAB>refs/heads/story/S-1.01`; an absent branch:
nothing, exit 0. The sandbox: item 41.

## 5. Design decisions

- **D3.** A hotfix's version is the `version` of the newest closed cycle, its last dot-separated
  part, all digits, raised by one (the cycle's id and branch: `SB` D3). The `feature` survey opens
  the cycle for a `critical` request beside an open cycle of another kind.
- **D6.** `baseline_take` (a locked frame whose cycle names a baseline): a part of `BL.read` that
  is `none` with its command now set: `BL.take_job(root, name, <its head>, ...)`.
- **D7.** `baseline_contracts`: at an `ingest` close whose contract ids differ from the record's,
  `BL.create(..., contracts=ids, replace=True)`; D6 measures again (SB-F6, G7; BL-2).
- **D9.** The scan's rule reads the registry and never the script's word. `register_ideas` leaves
  every title it was given under its key (registered, or met as a duplicate or in cool-down), so
  a relay that never ran leaves a candidate out, and one that ran leaves none. A candidate the
  script withheld holds the close, loudly: the scan is run again.
- **D10.** A spike's stage is the ledger's entry, which the runner's own commands wrote under the
  rule `spike-bounds`: the script's summary is not read.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `ls-remote` fails, passes 20 s, prints another shape; the host tool missing, logged out, timed out | path H; rows 1 to 3 as measured, else row 6 | `ad::unreadable` |
| No released version, or one not ending in digits | M9, nothing opened | `hf::no_release` |
| `BL.read` raises; `take_job` not `ok`; red does not pass at the commit | a line in `config.notes`; `unrestorable` naming the commit | `bl::faults` |
| A spike named `a/b`; `spike_prune` meets `WorktreeError`, `StoreError`, `OSError` (the one broad catch) | `unsafe_id`; nothing returned or logged: `status` measures the leftover | `sp::names`, `::prune_fault` |
| `data.candidates` no list, a title no string; the registry or the ledger corrupt | not done, a line in `ctx.hold`; the checkpoint `ok` false with the store's message | `up::faults` |
| A `synthesis` or `security` record absent; `BL.read` raises in the packet row | `SV`'s "returned no" line; the line `baseline: <error>` | `up::ingest_packet` |

**5.2 Kill points and shared state.** Closures only through `closure_update`. Adoption fetches,
then makes the branch: after that, row 3.

| Operation | Writes, in order | A kill after n | The next run |
|---|---|---|---|
| Hotfix opening | 1 request, 2 `cycle_open`, 3 run, lock, 4 `hotfix/<v>` | 2: a cycle, no run | the request re-enters |
| `baseline_contracts` | 1 `BL.create`, 2 the parts taken again (D6) | 1: parts `none` | D6 takes them |

**5.3 Destructive actions.** `sr::proofs` and `ad::proofs` fail each proof in turn and see
nothing touched. Removing a spike worktree is `ST`'s repair's.
- Ending a run: `ended` empty, no lock entry names it or its parent, `started` older than
  `state.retain_runs_days`.
- A descoped story's worktree (`descoped_worktrees`): `SB` 5.3's three proofs; no `--force`.
- `adopt_story`: a clean worktree and `merge --ff-only`.

**5.4 Text the unit reads but does not control.** All closed.
1. A pull request's body grants adoption: a line equal to the trailer, by `D/pr.py`'s own test,
   whose second checker and differential test are `delivery-pr`'s; `ad::trailer` ties them.
2. Nothing granted: `ls-remote` lines (40 or 64 hex digits, a tab, the ref; else unreadable); a
   version (D3); a candidate's title (compared by the registry's key, never run or written); a
   record's `summary` and a finding's `title` (copied into a packet, scrubbed).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3REQ-12` | 1 from `recorded`: `status`'s repair, run at the checkpoint (`sp::prune`); 2 the asking unit: its clause (`sp::asker_delivered`); 3 never while open (`sp::open_kept`); 4 `worktrees.md`; SB-F2 | `left-for-builder`, remainder S1: SB-F2 |
| `P3REQ-04` | 2 D6 (`bl::take`), `survey.md`; 1, 4: `baseline`; 3: `close-out` | `left-for-builder`, remainder G5: 3 |
| `S4B-survey-2-1` | 2 the survey passes `at` (`bl::red_at`); 1, 3: `baseline` | `fixed` once 1 is on the base |
| `D33-26` | 1 one function given the claim (`ad::table`); 2 called with `none` (`ad::claims`); 3 M4's rows | `left-for-builder`, remainder M4: 3 |

Handed inside the wave and built: WSD-4 of `wf-spike-discover` (`RW` S1f; 3.8), WI-1 of
`wf-ingest` (3.8). Written here: SB-F2 (S1: P3REQ-12's sentence in `config/spikes.md` and
`topics/named-spikes.md`); SB-F6, as cited; SB-F10 (S6, `close-out`): `registers` has no public
reader of "this title is registered" but the key.

## 7. Tests

A refusal test first shows the input accepted.

| Test | Proves | Break |
|---|---|---|
| `hf::open`, `::versions`, `::no_release`, `::remedies` | Row 9, both scopes live; the record's `kind` is `hotfix`, its `baseline` the tag's name, the branch at the tag's commit; in `pr` mode, on a bare remote, no push: the remote has no `hotfix/<v>` after the opening, and `config.notes` no line that names the remote. D3 by hand: `1.2.0` to `1.2.1`; `1.2.9` to `1.2.10`; `1.2` to `1.3`; `1.2.0-rc1`, `""` refused; M9's remedy | Cut from the integration head; push at the opening; write the version as `baseline` |
| `X/test_delivery_governed__survey_upkeep.py` | 3.1's reliance (`ORDER.md` 6.1, promise 17), through both units' entry points | Not run |
| `ad::table`, `::adopt`, `::conflict`, `::claims`, `::unreadable`, `::trailer`, `::proofs`, `::remedies` | A test a row of 3.4; row 11, a second clone and the double; the key `adoption` written and emptied; 5.1; 5.3; M7 | Adopt without the base test; write a delivery state |
| `sp::create`, `::prune`, `::asker_delivered`, `::open_kept`, `::branch_kept`, `::names`, `::prune_fault` | Row 10, twice; 13, 14, 15 days from `recorded`; 5.1 | Count from `opened` |
| `bl::take`, `::red_at`, `::faults`, `::contracts` | Row 13; a part in `ids` is not taken; D7; 5.1 | Take at the integration head |
| `sr::repairs`, `::proofs`, `::proven` | Row 14; 5.3; a property a verify closure lists reads `proven` | End a run a lock entry names |
| `up::scan`, `::scan_open`, `::scan_examples` | Rows 17, 20 through the real `register_ideas` and checkpoint. By hand: no candidate; three candidates registered; one a duplicate, one in cool-down; one never registered; a score record missing; a retry's record; an assessment run: the rule is not asked | Count a `register` step record; test the titles as typed |
| `up::spike`, `::spike_none`, `::faults` | Rows 18, 20; a named spike's session line; another run's entry is not counted; 5.1 | Read the script's summary |
| `up::ingest_packet` | Row 19: the three kinds of line by hand; a non-`ingest` close gains none; 5.1's last row | Print an empty section |

The environment is the template's and `ORDER.md` 6.4's. `ad::*` and `bl::take` wait 30 s at most.

## 8. Order of work, and what the builder returns

Before the start: on the trunk and passing, the After cell (`survey-build`, `baseline`,
`delivery-pr`, `team-core`, `status`); this plan corrected for what they built, 3.8's step names
for `wf-spike-discover` and `wf-ingest` as they stand. Order, each step with its tests: (1) `hf`,
`ad`; (2) `sp`, `bl`, `sr`; (3) `up`; (4) the spec files, `python3 -B rewrite/tools/spec_lint.py`.
While working: `tests/unit/test_survey_upkeep_*.py`, `tests/unit/test_survey_build_*.py` and
the test files section 2 names; once, the whole suite (`--ignore-glob='tests/cross/*'`), waited
for, and `tools/check.py static`. Story-path code changes: the real story run is made from the
worktree before the unit lands. Return: the template's seven items; the edited test; section
2's hunks; 3.1's cross test, written and not run.

**Open questions,** for the user.
1. Is a closed named spike's branch kept for good (built), or deleted with `git branch -D` at
   retention, which can lose a person's commits?
2. Is a hotfix's version the last release's, its last number raised by one (D3), or asked for?
