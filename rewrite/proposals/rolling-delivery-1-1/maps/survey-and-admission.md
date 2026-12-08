# Map: survey and admission

How a story becomes admissible and is admitted in 1.0, read for the rolling delivery design of 1.1.
Nothing here proposes a change to 1.0 before it ships: every change named below is a change of 1.1.

## 0. What was read, and how to read this file

Read at the working tree of the repository on 2026-12-07, head `d66579128a91` (the folder `next/` had no
uncommitted change). The row that started this work cites the landed trunk `5ea4ac367c9a`; I did not
compare the two heads.

Paths are relative to the repository root. `P/` stands for `next/plugins/vsdd-factory/py/vsdd/`,
`W/` for `next/plugins/vsdd-factory/workflows/`, `S/` for `rewrite/spec/`. A line number is the line in
the file as read; where I give "about", I counted from a printed excerpt.

Read whole: `P/state/surveys/wave.py`, `P/state/preconditions.py`, `P/state/admission.py`,
`P/state/story_unit.py`, `P/state/surveys/units.py`, `P/state/surveys/story.py`,
`P/state/surveys/__init__.py`, `P/state/runs.py`, `P/state/remeasure.py`, `P/gates/schedule.py`,
`P/gates/fixstories.py` (to line 140), `P/delivery/newfix.py`, `P/state/surveys/row_team_claims.py`,
`next/plugins/vsdd-factory/schemas/story-unit.schema.json`, `schemas/closure-record.schema.json`,
`schemas/run-record.schema.json`, the wave script's own part of `W/wave.js` (after the stamped prelude,
from line 4603), `S/topics/story-admission.md`, `S/topics/waves.md`, `S/topics/story-life.md`,
`S/tables/preconditions.toml`, `S/tables/limits.toml`, `S/records/closure.md`, `S/commands/survey.md`,
and both files of the owner's words.

Read in part (the functions named where they are cited): `P/state/decisions.py`, `P/state/locks.py`,
`P/state/claims.py`, `P/state/claims_sync.py`, `P/state/cycles.py`, `P/state/hub.py`,
`P/state/route.py`, `P/state/catalogue.py`, `P/state/status_report.py`, `P/state/worktrees.py`,
`P/state/checkpoint.py`, `P/state/surveys/steps.py`, `P/state/surveys/feature.py`,
`P/state/surveys/maintain.py`, `P/state/surveys/row_units.py`, `P/state/surveys/row_hub.py`,
`P/gates/gate_plan.py`, `P/gates/gate_wave.py`, `P/gates/planlib.py`, `P/delivery/deliver.py`,
`P/flags/plan_checks.py`, `P/flags/lifecycle.py`, `P/policy/artifacts.toml`,
`next/workflow-lib/prelude.js` (`RUN.limits`, `applyLimits`, `runStories`), `W/story.js` and
`W/feature.js` (the parts named), `rewrite/history/design-v1/pipeline.md` (section 2.9.2 and the
precondition table) and `rewrite/history/design-v1/hooks.md` (the paragraph on wave order).

Section 4 lists what I did not read.

---

## 1. What 1.0 does

### 1.1 The words, as the code defines them

| Word | The fact in 1.0 | Where |
|---|---|---|
| delivered | The story's closure record `cycles/<cycle>/units/story.<id>.json` holds a truthy `delivery.merged_sha`. | Written by `P/delivery/deliver.py::_remember_merged` (line 539; the field at line 558) and, for a story an import found done, by `P/state/imports/apply.py` (lines 1310 to 1315, `admitted_by: "import"`, in the `_standing` cycle). Read by `P/state/story_unit.py::ladder` (line 176) and `P/state/decisions.py::story_done`. |
| done (for a dependency) | `story_done(project, story)`: a `story` closure of ANY cycle folder that has a `cycle.json`, or of `_standing`, holds `delivery.merged_sha`. A dependency delivered in an earlier, closed cycle counts. | `P/state/decisions.py::story_done` (line 1304), `_cycle_names` (line 193). |
| closed (a story) | The closure's `state: "closed"`, `position: "delivered"` and `closed: <stamp>`, written by the checkpoint AFTER the delivery wrote `merged_sha`. `story_done` does not wait for it: a dependency reads done from the moment of the merge record, before any checkpoint. | `P/state/checkpoint.py::apply_assessment` (lines 141 to 144). |
| descoped | The closure's `state: "closed"`, `closed`, `descoped: <the qualified decision id>`; no `merged_sha`. Not delivered: `story_done` answers False for it. | `P/state/surveys/units.py::descope` (line 225; the write at lines 277 to 282). |
| dropped | The story file's frontmatter `status: dropped` (the only other value is `draft`). A dropped story is out of the cycle's story list and cannot be admitted; I infer it is never delivered through the tool. | `P/policy/artifacts.toml` line 98; `P/gates/planlib.py::stories_of` (line 358) leaves it out; `P/state/admission.py::_check_story_file` refuses `not_draft` (line 180). |
| admitted | The story's closure carries `admitted_by`: `plan`, a run id, or `import`. Written once, at the first admission, and never rewritten. | `P/state/admission.py::admit`, the inner `fresh` (lines 146 to 152). |
| admissible ("the story is admitted", row `story_admitted`) | The closure carries `admitted_by`, OR the story is listed in the open wave. | `P/state/admission.py::admissible` (line 36). |
| the open wave | The first key, in sorted order, of the plan closure's `waves` whose wave is not closed. At a hub a wave is closed when every member that has a story in it has closed its part `W-NN.<repo>`. | `P/state/admission.py::open_wave` (line 72), `_wave_closed` (line 61); `P/state/hub.py::wave_closed` (line 335), `owes_part` (line 312). |
| a wave is closed | Its closure `wave.<W-NN>.json` has `state: "closed"`. The close rule: no open unit of the wave is left (each listed story delivered or descoped), the last recorded gate round passed, at the integration worktree's head, and the tool's verdict for the wave is `converged` at that same head. | `P/state/surveys/wave.py::close_rule` (line 184). |
| position | Computed, never stored for reading: `ready`, `red`, `green`, `reviewed`, `evidenced`, `delivered`; `delivered` from `merged_sha` alone, the others from gate evidence and the verdict. | `P/state/story_unit.py::STAGES` (line 33), `ladder` (line 159), `position` (line 238). |

### 1.2 Where a dependency is declared and who reads it

Declared in one place: the story file's frontmatter key `depends_on`, type `list[ref:story]?`, "stories
whose delivery this story waits for" (`P/policy/artifacts.toml` line 103; template
`next/plugins/vsdd-factory/templates/story.md` line 9). The story-writer writes `depends_on` and
`priority` and never a wave (`next/plugins/vsdd-factory/agents/story-writer.md` line 19). No record
stores a dependency: every reader reads the story file.

Every reader of a story's `depends_on` in the shipped Python (found with a search of
`next/plugins/vsdd-factory` for `depends_on`, `story_done`, `_dependencies`):

| Reader | What it does with it | When it runs |
|---|---|---|
| `P/gates/planlib.py::depend_ids` (line 300) | The one normaliser for the plan side: a list, or a comma-separated string, to a list of ids. | Called by the three rows below. |
| `P/gates/schedule.py::layer` (line 31), `_dependencies_met` (line 108), `layer_now` (line 148), `done_ids` (line 82) | THE LAYERING. A wave takes the stories whose every dependency is done (`story_done`) or placed in an earlier wave. Because the set of placed stories grows only after a wave is cut, two stories of one freshly layered wave never depend on each other. | `vsdd plan schedule`, and again inside the plan gate's `P-WAVES` check. |
| `P/gates/gate_plan.py::_p_graph` (findings `P-GRAPH:dangling` at line 621, `P-GRAPH:ring` at line 633) | A dependency that is neither a story of the cycle nor done; a ring. Scope `plan` only: it does not run for `gate plan --story`. | The whole-plan gate. |
| `P/gates/gate_plan.py::_layer_rows` (line 1244) | Builds the layering rows for the estimate. | The plan gate. |
| `P/state/preconditions.py::_dependencies` (line 469), row `dependencies_delivered` | Every `depends_on` story must be `story_done`; else unmet, "waiting on <ids>". Reads the list with its own loop, not through `depend_ids`. A story file that does not load answers met (the missing file is `story_admitted`'s to name). | ONLY in the `story` frame's preconditions (`P/state/surveys/story.py` FRAME, line 465; `preconditions.check`, lines 405 to 413) and in the route's advisory "could run" test (`P/state/route.py::_could_run`, line 538). |
| `P/gates/gate_wave.py::_dependency_map` (line 605), used by `_settle` (line 637) | The dependencies between members of ONE wave, transitively, to decide which undelivered dependents move with a story that waits on a person. A third reader of the list (its own loop). | `vsdd gate wave --settle`. |
| `P/flags/plan_checks.py::_chain_ids` (line 1375 on) | Whether a flag's owning story is reached over the `depends_on` chain (finding `F-REQUIRE owner_not_reached`). | The plan gate's flag rows. |
| `P/gates/release.py::hub_members` (line 793) | The order in which a hub release releases its members. | `vsdd release` at a hub. |

(`depends_on` in `gate_contracts.py`, `repos.py` and `cmd_repos_scan.py` is the SUBSYSTEM's or the
repository's key, not the story's.)

### 1.3 The exact answer: what holds a story back because of its WAVE, what because of its DEPENDENCIES

**Because of its wave** (each of these names the wave, none reads `depends_on`):

- W1. `P/state/admission.py::open_wave` (line 72). A wave run started with no `--subject` takes the
  first wave that is not closed (`P/state/surveys/wave.py::survey_request`, lines 31 to 36; "no wave of
  the plan closure is open" stops it).
- W2. `P/state/preconditions.py::_row_earlier_waves_closed` (line 234), named in the wave frame's
  preconditions (`P/state/surveys/wave.py` FRAME, lines 299 and 300). With `--subject W-NN` it refuses
  while any key of `waves` sorting before the subject is not closed: "wave W-MM is open". It strips a
  hub part's `.<repo>` first. (Its docstring says the subject itself must be "not closed"; the function
  does not test that. The wave gate's `_check_wave` refuses a closed wave.)
- W3. `P/state/surveys/units.py::cycle_units` with `workflow="wave"` (line 21). The units of a wave run
  are the plan members listed under the subject wave that are neither delivered nor descoped, plus
  every open story closure of the cycle whose `admitted_by` is not `plan`. A plan member of a later
  wave is not a unit, so the wave run never admits it. This is the line that turns "the wave" into
  "the set admitted".
- W4. `P/state/admission.py::admissible` (line 36), asked as row `story_admitted` by the standalone
  story survey, by the route's `_could_run`, and by the catalogue's computed status `in-progress`
  (`P/state/catalogue.py::_admitted`, line 383). A plan story with no closure that is listed in a later
  wave answers "story S is not in the open wave W-NN".
- W5. `P/gates/gate_wave.py::_check_wave` (line 564): the wave gate measures the open wave only ("the
  wave W is not open (the open wave is ...)"), and answers `pending` without measuring while a member
  is not delivered and not descoped (`_pending`, line 705; `_measure`, lines 195 to 218).
- W6. What keeps a wave open, and so holds every story behind it: an undelivered member (the slowest
  story); the wave gate not yet converged at the integration head (its review rounds, its fix
  stories); an open decision on the wave itself, `finding.<W-NN>` (`P/state/surveys/steps.py::survey_waits`
  and `waiting_decision`, lines 127 to 176). A story that waits on its OWN decision does not hold the
  wave: `gate wave --settle` moves it, with its undelivered dependents, to the next wave
  (`P/gates/gate_wave.py::_settle`; `P/gates/schedule.py::move_stories`, line 375).
- W7. The layering's own cuts, which are not dependencies: at most `limits.stories_per_wave_run`
  stories a wave, default 24 (`P/gates/schedule.py::layer`, line 72; `P/gates/planlib.py`
  `DEFAULT_STORIES_PER_WAVE`, line 34), so the 25th independent story waits a whole wave; and each
  `repo-setup` chore, then each `toolchain` chore, alone in a wave of its own before every other story
  (`_STAGE_CHORES`, line 24; lines 56 to 62).
- W8. `P/state/preconditions.py::_row_verify_ready` (line 287): on the standard route `verify` needs
  the plan closed and no open wave.

**Because of its dependencies:**

- D1. The layering (1.2): a story is placed after the waves of its dependencies. The wave checks W1 to
  W5 then enforce the order. This is the only dependency check on the wave path.
- D2. `P/state/preconditions.py::_dependencies`, row `dependencies_delivered`: the standalone
  `/vsdd-factory:story <id>` survey refuses, before any lock, while a dependency is not delivered.
- D3. `P-GRAPH` at the plan gate (dangling, ring): the graph is sound before any wave is stored.

**Are dependencies checked at all outside the layering? Yes, in exactly one enforcing place (D2), and
nowhere on the path a wave run takes.** None of these reads `depends_on` or `story_done` for the
story's dependencies:

- `P/state/admission.py::admit` (line 88): no dependency check.
- `P/state/surveys/units.py::admit_units` (line 109): no dependency check.
- The child story run: `W/story.js` (lines 4621 to 4634) runs no survey when it is given a unit
  (`a.position` set); it takes the parent's run id (`next/workflow-lib/prelude.js::runStories`, line
  4417). So the story frame's rows `story_admitted` and `dependencies_delivered` are never asked for a
  story that runs under a wave, a fast-route feature run, a verify run or a maintain run.
- `gate plan --story` (`P/gates/gate_plan.py::_measure_story`, `_admit` at line 1504): the checks of
  scope `both` and, on a fast route, `P-ROUTE` and `P-ORDER`. `P-ORDER` (`_p_order`, line 282) holds a story until
  every readiness chore of the cycle is delivered; it is an order rule, but it does not read
  `depends_on`. `P-GRAPH` does not run in this scope.
- `P/gates/fixstories.py::fix_units`, `P/delivery/newfix.py::new_fix`, `P/flags/lifecycle.py::cleanup`,
  `P/state/surveys/feature.py::units`: none reads a dependency.
- `P/state/admission.py::require_story` (line 227), the check every gate and the delivery repeat: run
  membership, branch, base. No dependency.

Three consequences I INFER from the reading (I ran nothing):

1. After `gate wave --settle` moved a waiting story and its dependents together into the next wave,
   that wave holds a dependency and its dependent side by side. The next wave survey admits both and
   the script starts every unit that is not delivered and not `blocked.open` in one parallel batch, so
   the dependent can start beside, or before, its dependency.
2. A story whose dependency was DESCOPED in an earlier wave is admitted by the next wave run (the
   earlier wave closed: descoped counts for the close), while the standalone story survey would refuse
   the same story for ever with "waiting on <the descoped story>". The two paths disagree in 1.0.
3. On a fast route the change's own stories, "one per repository, joined by `depends_on`"
   (`S/topics/story-admission.md` line 28), are delivered in one `runStories` batch
   (`W/feature.js::deliverBatch`, about line 4977, called at about line 5081); nothing I read orders
   them by `depends_on`.

A rolling design that makes "every dependency delivered" the admission rule therefore ADDS a check to
the wave path that 1.0 does not have there; it does not merely move one.

### 1.4 The wave survey, step by step

The frame machine (`P/state/surveys/__init__.py::run_survey`, line 238) runs ten steps in order:
usage, marker, request, preconditions, waits, flush, begin, settle, done, answer. For each step it runs
the frame's own step function if it has one, else the built-in, then the frame module's hook
`survey_<step>`, then every registered row placed after that step (`_survey_step`, line 286;
`_run_rows`, line 220). For `wave` (`P/state/surveys/wave.py`):

1. marker: the caller marker must exist (`P/state/surveys/steps.py::survey_marker`, line 92).
2. request: `survey_request` (line 22) picks the cycle (`pick_cycle`: `--cycle`, else the open cycle
   that is no hotfix, else the open hotfix) and the subject (the given wave, which must be a key of
   `waves`, else the open wave). At a hub member the row `hub_wave_subject` rewrites the subject to
   the part `W-NN.<repo>` (`P/state/surveys/row_hub.py`, line 322).
3. preconditions: `preconditions_step` (`P/state/surveys/__init__.py`, line 508) asks
   `preconditions.check` for `project_ready`, `hooks_alive`, `shipped_script`, then `spec_approved`,
   `plan_ready`, `baseline_check`, `earlier_waves_closed`, `commands_configured`. Any unmet row stops
   the survey with every row listed; nothing is written and no lock is taken.
4. waits: an open decision on the unit (`finding.<W>`, `blocked.<W>`, `spec-gap.<W>`) stops it.
5. flush: the opening flush of state.
6. begin: `P/state/locks.py::run_begin` (line 210) under the file lock `lock.flock`: a NEW run and a
   lock entry when the scope is free; the SAME run again when the holder has this session, workflow
   and subject and no step record yet; a takeover when the holder is stale (20 minutes without `seen`)
   or is this session's run with step records; a refusal ("the lock is held by a live run") otherwise.
   The scope is `<project name>:<integration branch>`, a hotfix cycle's `<project>:hotfix/<version>`,
   a member's at a hub (`lock_scope`, line 48; `P/state/surveys/steps.py::survey_begin`, line 197).
   Rows after begin: the team claim row (1.9), the hub's `hub_join`.
7. done: the frame's stages.
8. answer: `P/state/surveys/steps.py::survey_answer` (line 389) calls the frame's `units(ctx)`
   (`wave.py`, line 156), which is where the wave's stories are ADMITTED:
   `admit_units(root, cycle, cycle_units(root, cycle, "wave", subject, repo), run, wait, retry)`.
   A story whose re-measure is pending makes the whole survey answer
   `{"ok": true, "state": "pending", "retry": ...}`, keeping the run and the lock; the clerk runs the
   same command again, `run_begin` re-enters the run, and the admissions repeat without effect.
   The answer also carries `config.frame = {wave, repo, fix_stories}` (`frame_config`, line 45) and
   `limits` (`config.prelude_limits()`).

`admit_units` (`P/state/surveys/units.py`, line 109), for each story in order:

- reads the work claim's state (`claims.state_of`): `elsewhere` (another clone holds it): skipped, not
  a unit; `free` (team use on, no claim): the unit is BUILT and listed but NOT admitted, "so the script
  starts nothing unclaimed"; `none` (team use off) or `here`: goes on;
- a blocking decision stored `rejected`: the story is descoped (`descope`, line 225) and is no unit;
- the adoption call (a remote story branch): a conflict writes the closure key `adoption` and the
  story stays out of the run;
- `admit(root, cycle, story, run, admitted_by=<the closure's admitted_by, else "plan">)`;
- the hand-commit note (`handcommits.note_at_begin`);
- the re-measure (`remeasure.settle`): gates whose evidence is gone and whose stage is recorded done
  at the head are measured again; `pending` puts the story in the pending list;
- `story_unit.build`: the unit.

Any admission fault becomes a note in `config.notes`; the other stories go on.

The script then (`W/wave.js`, about lines 4798 to 4806) starts every unit that is not delivered and
whose `blocked.open` is not true, in ONE `runStories` call: at most
`min(stories_per_run, floor((agents - spent - reserve) / story_agents))` children in parallel
(`next/workflow-lib/prelude.js::runStories`, lines 4417 to 4435; defaults 24, 900, 30 and 40). Units
that do not fit are `skipped`, the run ends `partial` and "the same command continues". Then the gate
(with `--settle` on the first call), the review rounds, and fix stories through `gate wave`'s own
`fix_units` or `vsdd story new-fix --wave <W> --round <k> --run <id>`, each run again through
`runStories`.

### 1.5 The standalone story survey, step by step

`P/state/surveys/story.py` (FRAME, line 461): usage (a subject is required; a hotfix cycle is refused
with "a hotfix cycle is not built yet; its stories are cut from hotfix/<version>", line 40); marker;
preconditions `spec_approved`, `story_admitted`, `dependencies_delivered`, `commands_configured`
(`_preconditions`, line 375), then the row `settlement` (a story an active spike or amendment request
holds waits, `settle_hold`, line 322); waits (`_story_waits`, line 392: a blocking decision stored
`rejected` answers "story S was descoped by decision D"; an open one waits on the person); flush; begin
(`run_begin`, then the hook `survey_begin`, line 75: `admit(..., admitted_by="plan")`, a failed
admission is a checked end that releases the lock); settle (the re-measure); done; answer (the one
unit, `units`, line 144).

So the standalone path checks admissibility and dependencies with NO lock held, then takes the run
lock, then admits. Inside one clone the run lock makes that safe: no second locking run of the scope
can admit between the check and the write.

### 1.6 `admission.admit`: what one admission does

`P/state/admission.py::admit(root, *, cycle, story, run, admitted_by)` (line 88), in order:

1. `_check_story_file` (line 165): the file exists and is a story, its `id` matches, `status: draft`,
   a known `kind`, a valid `criticality`. Reasons `missing_story`, `bad_id`, `not_draft`,
   `unknown_kind`, `bad_criticality`.
2. `run_require(root, run)`: the run exists and is live (`run_unknown`, `run_ended`).
3. The run must hold a lock entry: `any(entry.run == run for entry in lock_entries(root))`, else
   `not_holder` ("run R holds no lock; run the survey again") (lines 113 to 116).
4. `claims.admit_claim` (`P/state/claims.py`, line 1221): nothing with team use off or the claim here;
   else one `take` of `story.<id>`; `claim_held` when another clone holds it.
5. The site (the member at a hub).
6. If the closure already holds `delivery.merged_sha`: `run_admit(run, story)` and the unit; nothing
   else is created.
7. If there is no closure, or no recorded base, or the story branch is missing, or no
   `delivery.branch`: read the target branch and its head NOW (`worktrees.target_of`, line 607 of
   `P/state/worktrees.py`: the hotfix branch for a hotfix cycle, else `target_head`, which in `pr`
   mode fetches the remote head first, line 262). If the closure has no `admitted_by`:
   `closure_update` writes `position: "ready"`, `admitted_by`, `delivery.run`, `delivery.at`. Then
   `record_base` writes `delivery.branch` (the TARGET branch) and `delivery.base`.
8. `worktrees.create_story`: the branch `story/<id>` at exactly `base` and the worktree
   `.worktrees/<id>/`, each made only when absent.
9. `run_admit(run, story)`: the story joins the run record's `stories` list, under `flush.lock`.
10. Returns `story_unit.build(...)`.

Properties worth keeping in mind:

- **Idempotent and completing.** "Run again it changes nothing, except that it adds the story to a new
  run"; whatever a killed call left, the next call completes (branch and worktree are separate git
  commands, each skipped when there).
- **The base is the target's head at the moment of the first admission**, and it is not refreshed by
  a later admission while the branch stands. In 1.0 every plan member of a wave is admitted in one
  survey, so all are cut from one integration head, the one the closed earlier waves left.
- **Not a test-and-set of its own.** The test "the closure has no `admitted_by`" is read outside the
  closure's write lock, and the mutation `fresh` assigns without testing again. Two admissions of one
  story are kept apart by other things: inside a clone by the run lock (one live locking run a scope,
  and `admit` demands a lock holder); across clones by the work claim's leased push. `admit` relies on
  both; it is neither.
- **Re-admission.** A story whose closure carries `admitted_by` is admissible for ever
  (`admissible`, lines 44 to 46, whatever the run that admitted it has become). A later run admits it
  again: `admitted_by`, `delivery.run`, `delivery.at`, the base and the branch stay; only the run's
  `stories` list gains it. That is how a story admitted by an ended run is taken up: the gates refuse
  the ended run (`run_ended`) and a run that does not list the story (`story_not_in_run`,
  `P/state/runs.py::run_require`, line 120), until a new survey has put the story into a new live run.

### 1.7 Every admitter

| Admitter | Code | `admitted_by` it passes | The run | What it checks first |
|---|---|---|---|---|
| The wave survey | `P/state/surveys/wave.py::units` to `units.py::admit_units` | The closure's stored value, else `plan` | The wave run | 1.4 |
| The standalone story survey | `P/state/surveys/story.py::survey_begin` | `plan` (written only where the closure has none: a fix story keeps its run) | The story run | 1.5 |
| `vsdd gate plan --story` | `P/gates/gate_plan.py::_measure_story`, `_admit` (line 1504) | The run id | A `feature` run on a fast route only (`_FAST_ROUTES`: trivial, bugfix, hotfix); in any other run the command measures the story and admits nothing | The story-scope plan checks; `P-ORDER` |
| A failed wave gate round | `P/gates/gate_wave.py::_finish` (line 392) to `P/gates/fixstories.py::fix_units` (admit at line 85) | The run id | The wave run that asked the gate | The story text is clean; the finding key is carried; an undelivered story with the same `source` is admitted again, not written twice |
| `vsdd story new-fix` | `P/delivery/newfix.py::new_fix` (line 35), `_serve` (line 223) | The run id | A `wave`, `verify` or `maintain` run (the mode must equal the run's workflow; for `wave` the subject must equal `--wave`) | One finding, one story; for `maintain` the cap `maintain.fixes_per_run` |
| The flag cleanup | `P/flags/lifecycle.py::cleanup` (admit at line 726), reached from `newfix._other_writer` | The run id | The maintain run | `cleanup_ready` |
| The hub's contracts gate | `P/gates/gate_contracts.py` (line 234, `origin="contracts"`) | The run id | Not read | Not read |
| A fast-route feature survey | `P/state/surveys/feature.py::units` (admit at line 745) | The run id (kept where one stands) | The feature run | Re-admits every story closure of the cycle |
| The import | `P/state/imports/apply.py` (lines 1310 to 1315) | `import`, written with the merge record; `admit` is not called | none | none |

`admitted_by` is read by: `admissible`; `cycle_units` (a non-plan admission joins whichever wave runs
next); the wave survey's `_own_fix_stories` and `_ghost_of_this_wave` (`P/state/surveys/wave.py`, lines
58 to 153: "the mark of a wave's own fix story is who admitted it": the admitting run's record says
workflow `wave` and this subject, or, where that record does not stand in this clone, a recorded round
`stages.gate-r<n>.run` of the wave's closure names the run); the layering (`schedule.layer_now` line
173 and `gate_plan._layer_rows` line 1250: "a story admitted by another run is in no wave"); the
status report (`status_report._wave_stories`, line 379); `newfix._admitted_sources`; the hub's
cross-repository hold (`row_hub._has_admitted_story`); `claims_sync._admitted_stories`;
`preconditions._admitted_units_of` for `verify_ready` on a cycle with no plan.

### 1.8 The story closure and the story unit

The closure record (`schemas/closure-record.schema.json`, cap 16,000 bytes, tracked, one write path
`P/state/cycles.py::closure_update`, line 134, under `flush.lock`). The schema is open ("read records
that carry an unknown field, never refuse them"). Fields of a story's closure and who writes them:

| Field | Writer | In the schema's `properties`? |
|---|---|---|
| `schema`, `workflow`, `subject`, `cycle`, `state`, `stages` | `closure_update` builds them (state `open`) | yes (required) |
| `admitted_by` | `admit` (first admission), the import | yes |
| `position` (`ready` at admission, the assessed one at a checkpoint, `delivered` at the close) | `admit`, `checkpoint.apply_assessment` | no (code only). Read by `P/gates/release.py` line 858 and `release_files.py` line 295; `story_unit.position` does not read it. |
| `delivery.run`, `delivery.at` | `admit` (the admitting run), then the delivery | yes |
| `delivery.branch` (the target branch), `delivery.base` | `admission.record_base` (line 211), "the one writer"; the delivery calls it after a rebase | yes |
| `delivery.merged_sha` | `deliver._remember_merged` | NOT listed (it is named only in the description of `landed`) |
| `delivery.state`, `detail`, `needs_person`, `head`, `patch_id`, `pushed`, `merged_by`, `landed`, `hand_commits` | the delivery, team rows | yes |
| `delivery.pr` | the delivery | not listed |
| `decision` (the pointer to the blocking decision) | the checkpoint | not listed |
| `descoped`, `closed` | `units.descope`; the checkpoint (`closed`) | not listed |
| `adoption` (`{kind: "conflict", detail, at}` or `{}`) | `admit_units._adopt`, `row_team_blocks` | not listed |
| `verdict`, `flaky`, `stuck` | the checkpoint | yes |

The plan closure holds `waves` (the map) and, in code only, `moved` (`{story: wave}`, the footprint of
`--settle`, `P/gates/schedule.py::move_stories`) and `digest`.

The story unit (`schemas/story-unit.schema.json`, built by `P/state/story_unit.py::build`, line 337,
validated against the schema): 36 required fields, among them `id`, `position`, `worktree`, `branch`,
`base`, `head`, `kind`, `criticality`, `repo`, `open_pr`, `rounds_used`,
`blocked {kind, decision, open}`, `fixes`, `review_items`. It carries NO wave, NO `depends_on`, NO
`admitted_by` and no claim state. `blocked` is the blocking decision of the unit
(`unit_decisions`, line 275: `spec-gap.<s>`, `blocked.<s>`, `finding.<s>`, `merge.<s>`), or
`{kind: "conflict", open: true}` for an adoption conflict. The schema's description lists who returns
a unit: `vsdd survey story` and `wave`, `vsdd gate plan --story`, `vsdd story new-fix`, the
`fix_units` of `vsdd gate wave`. "A parent may pass only a unit the tool returned to this run"
(`S/topics/story-admission.md`).

### 1.9 Descoped, dropped, hotfix, maintain, ended run: each case

- **Descoped.** Done only by a parent frame, under its lock (`S/commands/survey.md`: "Descoping belongs
  to the parent frames ... `survey story` only refuses"). `units.descope`: refuses to touch a story
  another clone holds; proves the worktree is the story's own; closes the pull request; writes the
  closure; removes the worktree, never forced. A descoped story counts as settled for the wave's close
  (`_wave_unit`, line 88), for the gate's pending list (`gate_wave._pending`), for `verify_ready`
  (`_done_or_descoped`), and is NOT `story_done`. No code I read looks at the stories that depend on a
  descoped story.
- **Dropped.** A frontmatter edit by the story-writer. Out of `stories_of`, so out of the layering and
  out of `P-GRAPH`'s id set: a story that still names it in `depends_on` draws `P-GRAPH:dangling`
  unless it is done. Admission refuses it (`not_draft`).
- **Hotfix cycle.** The cycle has no plan closure and no waves. Its stories are admitted by the feature
  run on route `hotfix` (`gate plan --story`, then `feature.units`), `admitted_by` the run; the branch
  is cut from `hotfix/<version>` (`worktrees.target_of`); the lock scope names the hotfix branch, so a
  hotfix run and a product run of the same clone hold different scopes. The standalone story survey
  refuses a hotfix cycle. `admissible` for a story of such a cycle with no closure answers "no plan
  closure places the story in a wave".
- **Maintain cycle.** `story new-fix --maintain` joins the open maintenance cycle or opens one
  (`newfix._maintain_cycle`, line 434; refused while another kind of cycle is open: maintain is
  report-only then), sets the run's cycle (`run_set(cycle=...)`), and admits each fix story with
  `admitted_by` the run. The units of a maintain run are every admitted, undelivered, undescoped story
  closure of the cycle (`cycle_units` for a non-wave workflow, `_open_unit`, line 99). No waves, no
  dependency check.
- **A fast route (trivial, bugfix).** As the hotfix, on the integration branch. `verify_ready` for
  these cycles: at least one story admitted and each admitted one delivered or descoped.
- **A story admitted by a run that has ended.** 1.6, re-admission. Its closure keeps the dead run's id
  in `admitted_by` and `delivery.run`. In a wave: `cycle_units` lists every open non-plan admission
  for whichever wave is surveyed next, and `_own_fix_stories` decides from the admitting run's record
  (no liveness test) or from the wave closure's recorded rounds whether it is THIS wave's fix story.
  In team use the claim of such a story is rewritten with the new run when the same clone enters it
  again (`claims._judge`, lines 1005 to 1009), and a full sync removes a claim whose run is not live
  and whose story is not begun (`claims_sync.releasable`, line 130).

### 1.10 Team use and the hub, where they meet admission

- The run lock is LOCAL to a clone (`.factory/local/lock.json`, not tracked). One entry a scope. Both
  `wave` and `story` are locking frames. So inside one clone exactly one of them is live for a scope
  at a time, and a wave's children are not runs: they share the wave's run id.
- `locks.run_begin` has a child form (`parent=`, `_begin_child`, line 329: a run record with no lock
  entry, live while its parent's entry stands, same session only) and `locks._belongs` (line 504)
  honours it. A search of `P/state/surveys`, `P/cli`, `P/gates` and `P/delivery` found no caller that
  passes `parent`. A child run could not admit today: `admit` demands a lock entry naming the run.
- The work claim (`P/state/claims.py`): a tracked file `cycles/<cycle>/claims/story.<id>.json`, taken
  only by `take` (line 824): sync, read, one commit of the claim files alone, a push LEASED to the
  synced head, take in; a lost race is retried, five rounds, one 30-second budget a process. "A claim
  the remote has not accepted is held by nobody." It is the atomic claim ACROSS clones. It is per
  CLONE, not per run or session: `state_of` (line 478) answers `here` for any run of the holding
  clone, and a second run of the same clone that wants the scope rewrites the claim with its own run.
  With team use off it answers `none` and takes nothing. At a hub team use refuses (`_hub_refusal`).
- A wave run on a team (`P/state/surveys/row_team_claims.py`): after `begin` it takes the `cycle`
  claim (required, held by the run) and, as optional scopes, the first N FREE stories of the batch
  (`the_batch`, line 62; N from `batch`, line 39); the answer row then sets
  `limits.stories_per_run` to the length of the batch's `here` prefix, "the script starts nothing
  unclaimed, and never more than N". Because `wave` needs the `cycle` claim, I INFER that two clones
  cannot both hold a live wave run of one cycle; a second clone works single stories
  (`story.<id>` alone is what the story frame wants).
- At a hub a wave run is a member's: subject `W-NN.<repo>`, the member's lock scope, the member's
  stories only (`cycle_units(..., repo=)`), the member's integration worktree; the wave is closed when
  every owing member's part is.

### 1.11 Other readers of "the open wave" and of "admitted"

A rolling design changes what these print or decide; each is outside the survey but reads this area's
predicates:

- `P/state/route.py::_wave_state` (line 494) and `_wave_walk_state` (line 248): the route's rows 15
  and 16 walk the open wave's units and judge each with `_could_run`, the story frame's rows.
  `S/tables/routes.toml` line 147: "a wave is open, or a later wave has runnable stories", next `wave`.
- `P/state/status_report.py`: `_waves` (line 328), `_wave_counts` (line 356), `_wave_stories`
  (line 379), `_stories_part` (line 547): `vsdd status` reports the open wave's stories and counts.
- `P/state/catalogue.py` status rows (lines 559 to 563): a story is `done` (`story_done`),
  `in-progress` (`admissible`), `ready` (listed in any wave of the plan).
- `P/state/preconditions.py::_row_verify_ready`, `_row_baseline_check` ("the plan closure has waves"),
  `_row_plan_ready`.
- `P/state/hub.py::_answer_wave_repo` (line 463), `P/state/surveys/multi.py::_part` (line 121),
  `P/gates/hubdue.py` (line 108, not read).
- `P/gates/schedule.py::scenario_assignment` and `wave_scenarios` (the hidden scenarios of a wave are
  those whose contracts the waves up to it build) and `P/gates/gate_wave.py::_wave_base` (the wave's
  base is the story base that is an ancestor of all the others). Both belong to the gate's map; they
  are named here because both assume a wave is a set of stories cut from one head.

### 1.12 Orders that the wave carries in 1.0 and `depends_on` does not

These matter most for a frontier computed from dependencies alone. Each is an order 1.0 enforces
through the wave and that no `depends_on` edge states:

1. **Readiness chores first.** `schedule.layer` puts each `repo-setup` and each `toolchain` chore alone
   in a wave before everything else. The methods forbid declaring it: "no story owes a declared
   dependency on a readiness chore, which stands alone in a wave before every other story"
   (`next/plugins/vsdd-factory/methods/story.md` step 1; `methods/review-stories.md` step 3: "no story
   is admitted before it is delivered").
2. **Stories that write the same module.** "Stories that write the same module declare an order
   between them by `depends_on` UNLESS their dependencies already place them in different waves"
   (`methods/decompose.md` step 3, `methods/story.md` step 1). The plan review counts clashes "wave by
   wave" (`methods/review-stories.md` step 3). Two such stories in different waves with no dependency
   path between them are serial in 1.0 only because the earlier wave closes first.
3. **Nothing is built on an integration head that has not passed its wave gate.** The first design
   says it in words: "A wave whose own gate waits on a decision ... is not closed, and no later wave
   starts, because nothing more should be built on an integration head that has failed its gate"
   (`rewrite/history/design-v1/pipeline.md`, section 2.9.2, "Waves and open decisions"). In code: a
   later story's base is read at its admission, which is after `close_rule` held for every earlier
   wave.
4. **A criterion may not need what a later wave delivers.** `methods/review-stories.md` step 3 makes "a
   criterion that needs what a story depending on it, or a story of a later wave, is to deliver" a
   blocking finding. The plan review judges order by wave.
5. **Priority.** Inside the set that is ready, `layer` takes by priority class (P0, P1, P2) then
   natural id, up to the limit.
6. **One base a wave.** All plan members of a wave are cut from one head; the wave gate's diff range
   `base...sha` and `_wave_base` rest on it.

---

## 2. Hard constraints a rolling design must keep

Each is something that would be weaker than 1.0 if it were lost. "Lives in" names the code that holds
it today.

**H1. No story's branch or worktree exists before the story is admissible.** A builder can write
project code only inside a story worktree (the wall `story_only`, `P/policy/walls.toml` lines 118 to
163, `P/rules/write_scopes.py`), and the tool makes a worktree only at admission. The first design
states that this is what enforces order: "Wave order needs no hook of its own ... An agent started out
of order has nowhere to write" (`rewrite/history/design-v1/hooks.md`, about line 1142). Lives in
`admission.admit` being the only caller of `worktrees.create_story` (line 154 of `admission.py`; a
search of the shipped Python found no other call), and in every admitter of 1.7 going through `admit`. Rolling: the frontier check must sit in front of `admit` on EVERY path,
in the tool, not in the script.

**H2. A story is cut from a target head that contains every story it depends on.** In 1.0 this holds
by construction (the dependency's wave closed first; `target_of` reads the head at admission, fetched
in `pr` mode). Lives in `admit` step 7. Rolling: admission must happen at or after the dependency's
`merged_sha` is on the target branch as this clone reads it, and a base recorded earlier must not be
reused across that moment (today a recorded base is kept while the branch stands).

**H3. "Delivered" for a dependency is one fact, read in one place.** `decisions.story_done`: a closure
of any cycle with `delivery.merged_sha` ("the one fact S3's five delivery readers read ... never
retyped"). The frontier must read it there; a second spelling (the closure's `position`, the closure's
`state`, a pull request's state, a host label) would be weaker.

**H4. The checks run before the lock, and an unmet one writes nothing.** `S/commands/survey.md`: "If a
precondition is unmet no lock is taken and the script returns at once with the reason and `next`";
"an unmet precondition stops the survey with every row listed and only the caller marker consumed"
(`P/state/preconditions.py`, module docstring). The route's "could run" test is "the same `check`"
(`route._could_run`), so the route never names a survey that would refuse. A frontier predicate must
stay one function read by the survey, the route and the status report.

**H5. Admission needs a live run that holds the lock, and every gate and the delivery re-check the
story against that run.** `admit` steps 2 and 3; `admission.require_story` (line 227), called by
`P/gates/gatelib.py` (line 261) and `P/delivery/checks.py` (line 148): the story is in the live run
given, the worktree is on the story's branch, the head descends from the recorded base. "A parent may
pass only a unit the tool returned to this run ... so a garbled unit stops at the first gate and
delivers nothing" (`S/topics/story-admission.md`). Several batches side by side must not loosen "this
run": a unit handed to batch B must be refused by a gate called with batch A's run unless the design
says, in the tool, why both are the same run.

**H6. One story, one holder, at every moment.** Across clones: the work claim, accepted only by a
leased push (`claims.take`), with `admit_units` skipping a story held `elsewhere`, listing but not
admitting a `free` one, and `descope` refusing to touch a story another clone holds. Inside a clone:
the run lock. The owner's "starting a story is an atomic claim" must be at least as strong as both.
Note the gap that exists only because the lock covers it today: the claim does not tell two runs of
one clone apart (1.10).

**H7. `admit` stays idempotent and completing.** Whatever a killed admission left, the next one
completes; run again it changes nothing but the run's membership. Lives in `admit` and
`worktrees.create_story` (line 404). A claim-then-admit sequence in 1.1 needs the same property at
each kill point: a claim with no worktree, a worktree with no run membership.

**H8. The closure is written through one path and `admitted_by` is written once.** `closure_update`
(under `flush.lock`, validated, capped); `admit`'s `fresh` only where no `admitted_by` stands. Judges
and other readers lean on `admitted_by`'s meaning: `plan` or the admitting run. The wave survey's
`fix_stories` list ("the wave script stops before the gate while a listed story's unit waits, and it
trusts the list", `wave.py::frame_config`) is derived from it; so are the status report's wave rows.
If rolling changes who admits a plan member (a batch run instead of "the plan"), the value `plan` must
keep meaning "a plan member", or every reader in 1.7's last paragraph changes with it.

**H9. Descoping stays the parent's act, under its lock, with its proofs.** `units.descope`: the claim
read first, the worktree proved to be the story's own, the pull request closed, then the closure, then
the worktree, never forced; a failed proof keeps the story and the next survey repeats.
`survey story` only refuses. A rolling loop that admits single stories still needs a place where a
`rejected` decision is turned into a descope.

**H10. A story that waits on a person is never started, and never holds the others.** The unit's
`blocked.open` (`story_unit._blocked`), the script's `starts` filter, the survey's `_story_waits`, the
settlement hold (`settle_hold`); and `--settle`, which moves the waiting story and its undelivered
dependents out of the way, never a delivered one, never one another clone holds. Rolling needs the
same two halves: the frontier leaves out a story with an open or rejected decision of its own, and
the stories that depend on it wait for it and are named as waiting, not lost.

**H11. The re-measure at admission.** After admitting, the survey measures again every needed gate
whose evidence is gone and whose stage is recorded done at the head, and stops `unrestorable` when red
cannot be measured where the closure says it was (`remeasure.settle`). It is what makes a story
resumed by a new run start at its true position. Every rolling admission that can resume a story
(a batch that died, a second session) needs it.

**H12. The orders of 1.12 that are gates' measures or walls, not conveniences:** readiness chores
before every other story (item 1; `P-ORDER` is the same rule on a fast route); same-module writers
never in flight together without a declared order (item 2); nothing built on a head whose integration
measure failed (item 3). Items 1 and 2 are in this area because the frontier decides them; item 3 is
shared with the gate's map and is the owner's open question on the integration measure.

**H13. The limits stay limits the tool hands out.** `limits` rides the survey's answer under the
prelude's names; "an unknown key fails the run" (`applyLimits`, `next/workflow-lib/prelude.js` line
4214); with team use on, the survey itself lowers `stories_per_run` to what the run holds. A batch
size of sixteen is a new limit or a new value of an old one, handed out by the survey, not typed in
the script.

**H14. The record caps.** A run record is at most 2,000 bytes (`P/state/runs.py::RUN_CAP`, line 28)
and holds the `stories` list and the `rounds_given` map; a write over the cap is refused whole
(`store.write_record`, `over_cap`). A closure is at most 16,000 bytes. One long-lived run that admits
story after story would, I INFER from the sizes, reach the run cap after some tens of stories.

**H15. The plan's stored schedule is judged and stored atomically.** `schedule._store_waves` (line
513) layers again inside the closure's write and refuses `plan_moved` when the layout is no longer the
judged one; `P-WAVES:stale` fails the plan gate when the stored map is not the fresh layering. Whatever
1.1 stores in place of, or beside, `waves` needs the same "the thing stored is the thing judged".

---

## 3. The seams

The smallest places where rolling delivery has to change this area, each with what could stand there.
All are changes of 1.1.

**S1. The admissibility predicate: `P/state/admission.py::admissible` (line 36) and `open_wave`
(line 72).** Today: `admitted_by` set, or listed in the open wave. Replacement: `admitted_by` set, or
the story is a plan member whose FRONTIER conditions hold. A frontier predicate in one home, for
example `admission.ready(root, cycle, story) -> (bool, why)`, composed of: (a) it is a story of the
plan (listed in the stored schedule) or carries `admitted_by`; (b) every `depends_on` story is
`story_done` (the body of `preconditions._dependencies`, moved here so that one function serves the
row and the frontier); (c) every implicit predecessor is delivered (S6); (d) no blocking decision of
its own is open or rejected and no settlement request holds it (today's `unit_decisions`, `settle.hold`);
(e) whatever the owner rules for the integration measure (a red measure holds the stories that depend
on what is red). `open_wave` then has no admission role; whether it survives as a view is the owner's
open question on waves.

**S2. The wave frame's precondition list: `P/state/surveys/wave.py` FRAME (lines 299 and 300) and
`P/state/preconditions.py::_row_earlier_waves_closed` (line 234).** `earlier_waves_closed` is the row
that makes one slow story hold everything behind its wave. Replacement: the row leaves the delivering
frame's list; `spec_approved`, `plan_ready`, `baseline_check` and `commands_configured` stay. If the
integration measure is to stop dependent admissions while red, that is a per-story condition inside
the frontier (S1 (e)), not a frame precondition, because a frame precondition stops every story.

**S3. The unit list: `P/state/surveys/units.py::cycle_units` (line 21).** Today "the plan's stories
under `subject`", plus open non-plan admissions. Replacement: a frontier reader, "every story of the
cycle for which S1 holds, in a stated order (priority class, then natural id, as `layer` orders
today), that is not delivered, not descoped, and not held by another holder", plus the open non-plan
admissions as today. It needs a `limit` argument or the caller cuts it (S8). The same reader must
serve the route (`route._wave_state`), the status report (`_wave_stories`) and the team batch
(`row_team_claims._wants`), which all call `cycle_units` today "so the two cannot drift".

**S4. Where admission happens and what it locks: `admit_units` and `admit` step 3.** Today one locking
run admits a whole wave inside its survey's answer step. For several batches side by side in one
clone, three shapes are open:

- (a) One locking run a session (the lead's loop), each batch a CHILD run of it. `locks._begin_child`
  and `locks._belongs` exist for this and are unused. `admit`'s holder test (line 113) would have to
  accept a live child of a holder, and `require_story` already checks membership by run. The loop
  would call an admit command once a batch.
- (b) A lock entry a story (the scope gains the story id), so every batch's stories are held
  one by one and no run holds the branch. The integration measure and the checkpoint then need a
  holder of their own.
- (c) Keep one run and one lock for the whole rolling session and admit stories into it as they
  become ready. Simplest, but it meets H14 (the run record's cap) and gives the batches no run of
  their own to end, charge or resume.

Which of these is right depends on the lock map and the workflow map; this map only says that `admit`
demands a lock holder today and that the run record is where a story's membership lives.

**S5. The atomic claim inside one clone.** Missing today, because the run lock makes it unnecessary.
Candidates: (a) make the first admission a test-and-set inside `closure_update` (the mutation tests
`admitted_by` again under `flush.lock` and records the claiming run in a field such as
`delivery.run`; a second run finds the field and is refused unless that run is ended or stale);
(b) extend the work claim so that it is taken with team use off as a LOCAL claim file and tells runs
apart, not only clones (`state_of` would answer `here, this run` and `here, another run`), which gives
one mechanism for clone and for session; (c) a lock entry a story (S4 (b)). Whatever is chosen has to
say what frees a claim whose run died: today's two answers are the lock's staleness window
(`lock_stale_minutes`, default 20, refreshed by the session's hooks) and the claim's release table
(`claims_sync.releasable`).

**S6. The orders the wave carried (1.12).** The frontier needs them as edges it can read:

- readiness chores: either the frontier treats every undelivered `repo-setup` and `toolchain` chore of
  the cycle as a predecessor of every other story (the rule `P-ORDER` already applies on a fast route,
  `gate_plan._p_order`), or the methods change to make the story-writer declare it;
- same-module writers: the clause "unless their dependencies already place them in different waves"
  (`methods/decompose.md`, `methods/story.md`, `methods/review-stories.md`) no longer gives an order.
  Either every pair that writes the same module declares `depends_on` (the plan review then counts
  clashes over pairs with no dependency path, not wave by wave), or the schedule job computes and
  stores extra order edges that the frontier reads;
- "a criterion that needs what a story of a later wave is to deliver": the review's test becomes "a
  story that does not depend on it, directly or through others".

A single home for the effective predecessors of a story (declared `depends_on`, plus the readiness
chores, plus any stored order edge) would let the layering, the frontier, `--settle`'s successor and
the release order read one function instead of today's three readers of `depends_on`
(`planlib.depend_ids`, `preconditions._dependencies`, `gate_wave._dependency_map`).

**S7. What a dependent does when its dependency will never be delivered.** Today nothing decides it
(1.3, consequence 2). Under a dependency frontier a story whose dependency is descoped waits for ever
unless the design says otherwise. Candidates: the descope of a story opens a decision on each story
that depends on it; or the plan gate draws a finding (`P-GRAPH`, a new sub-key) for a `depends_on`
that names a descoped story, owner the story-writer; or a descoped dependency is read as settled (the
weakest: the dependent then builds without what it said it needs). The same question stands for a
dependency that waits on a person for a long time: `--settle` has no wave to move it to; the frontier
simply leaves it and its dependents out, and status must name them.

**S8. The limit and the batch: `S/tables/limits.toml` rows `stories_per_run` and `agents`,
`P/config.py::prelude_limits` (line 895), `row_team_claims.batch` (line 39),
`prelude.js::runStories`.** `stories_per_run` (key `limits.stories_per_wave_run`, default 24) is at
once the wave's size in the layering and the batch's size in a run. Rolling separates them: a batch
size (the owner's sixteen agents a workflow run, children included: how many stories that is depends
on how many agents a story runs at once, which is the workflow map's), a number of batches side by
side (capacity), and no wave size at all unless waves stay as a view. The survey hands the batch
size out as it hands `stories_per_run` out today (H13).

**S9. The survey's subject and the answer.** A wave survey's subject is a wave id; its closure, lock
scope at a hub, verdict, review rounds and `config.frame.wave` are keyed by it. A rolling admission has
no wave. Candidates: a new frame (for example `deliver`) whose subject is empty or a batch id, with
`units` = the batch admitted and `config.frame` carrying what the loop needs (the stories waiting and
why; the stories held elsewhere, as `elsewhere` today); or the `wave` frame kept with a computed
subject. A new frame costs a row in `S/tables/preconditions.toml`, a roster entry, a route row and a
command page, and leaves the wave frame's tests alone; I did not weigh the two further.

**S10. The story frame's row text and the standalone story.** `story_admitted` ("it is in the open
wave, or its closure carries `admitted_by`") changes with S1; `dependencies_delivered` stays as it is
and becomes part of the frontier. The standalone `/vsdd-factory:story <id>` then is itself a rolling
admission of one story: with S5 in place it can run beside a batch.

**S11. `admitted_by` for a plan member admitted by a batch.** Keep `plan` (H8). If the design needs to
know which run first admitted a plan member, `delivery.run` already records the admitting run at the
first admission (`admit`, line 149) and can serve; it is overwritten by the delivery, so a field of
its own (the schema is open) is the safer place.

**S12. Readers that print or decide by the open wave (1.11).** Each needs its frontier form: the
route's rows 15 and 16 ("a story is ready", in place of "a wave is open"); `vsdd status` (the stories
in flight with their holders, the stories ready, the stories waiting and on what); the catalogue's
`ready` and `in-progress`; `verify_ready` ("every plan story delivered or descoped and the last
integration measure passed", in place of "no open wave").

**S13. The pages of 1.1 this area touches.** `S/tables/preconditions.toml` (the `wave` and `story`
rows and the comment on `earlier_waves_closed` and `story_admitted`), `S/topics/story-admission.md`,
`S/topics/waves.md`, `S/topics/story-life.md` (its last paragraph), `S/commands/survey.md`,
`S/records/closure.md` and `schemas/closure-record.schema.json` (any new field; `merged_sha`,
`descoped`, `position`, `decision`, `adoption`, `pr` and `moved` are written by code and not named in
the schema's properties today, which 1.1 could set right in passing), `S/tables/limits.toml`,
`S/tables/routes.toml` (line 147 and the comments at lines 20 and 139), `P/policy/artifacts.toml`
line 89 (the story's lifecycle sentence: "Ready is computed: the plan's closure places the story in a
wave, or ..."), the methods named in S6, `agents/story-writer.md` line 19, and the survey and
story-unit schemas if a unit is to carry why it waits. The tests that name this area's predicates
today, found by search and not read: `next/tests/unit/test_admission.py`, `test_preconditions.py`,
`test_survey_build_units.py`, `test_fix_admission_first.py`, `test_fix_wave_frame_fix_stories.py`,
`test_team_claims_survey.py`, `_team_claims.py`, `test_claims_adoption_states.py`,
`test_survey_upkeep_adopt.py`, `test_fix_hub_wave_close.py`, `test_hub_run_gates.py`,
`hub_run_project.py`, `test_fix_descoped_contract_readers.py`, `test_fix_frame_descope_pr.py`,
`test_hand_commits_items.py`, `test_co_final_product_15_round.py`, `test_co_final_product_54_round.py`.

---

## 4. What I could not find or did not read

- I ran nothing: no test, no command of the product. Every statement about behaviour is from reading
  the code; the three consequences in 1.3 and the inferences marked INFER are not measured.
- Not read: the bodies of the red, green and demo gates and of the delivery beyond
  `deliver._remember_merged` (I searched them for `depends_on`, `story_done` and `_dependencies` and
  found no reader); `P/state/adoption.py`; `P/state/handcommits.py`; `P/state/surveys/done.py`,
  `row_stages.py`, `settle.py`, `outcome.py`, `routes.py`; `P/state/sync.py` and `claims_sync.py`
  beyond `releasable`; `P/state/locks.py` after line 380 except `_belongs` (so the lock's liveness
  refresh and `lock_release` are not described here); `P/gates/gate_wave.py` beyond `measure`,
  `_check_wave`, `_settle`, `_pending`, `_wave_base` and `_finish`; `P/gates/gate_contracts.py`;
  `P/gates/hubdue.py`; the verify survey's units and fix path (`P/state/surveys/verify.py` has no
  `units` function that my search found; I did not find how a verify run lists its children beyond
  `row_units._SERVES`); `W/feature.js`, `W/verify.js`, `W/maintain.js` and `W/multi.js` beyond the
  lines cited; the hooks; `next/docs`.
- Not verified: how the frontmatter reader types a `depends_on` written as one bare id instead of a
  list. `planlib.depend_ids` accepts a string; `preconditions._dependencies` and
  `gate_wave._dependency_map` iterate the value. If a bare string reaches them they would read it
  character by character; the plan gate's `P-VALID` may make that unreachable. I did not check.
- Not found: any code that reacts to the descope of a story on behalf of the stories that depend on
  it; any place where a fast route orders the change's own stories by `depends_on`; any caller of the
  lock's child-run form.
- Not established: whether a dependency adopted as merged "unreviewed" (`delivery.merged_by.how`,
  `delivery.landed: []`, named in the closure schema) should count as delivered for a dependent. It
  does today, since `merged_sha` is set; I read the schema's description only.
- Not compared: this working tree against the landed trunk the row names; 1.0's proofs and their
  judges (which records a judge reads about admission is the proofs' map).
- The relayed text speaks of "Ready on the project" and "pull request"; this map reads 1.0's own
  terms (the story's computed position, the closure, the claim). Whether 1.1 mirrors readiness to a
  host's project board is outside what I read.

---

## 5. Questions for the designer

1. **What is the frontier's full condition?** Proposal from this map: plan member or `admitted_by`;
   every `depends_on` story `story_done`; every readiness chore of the cycle delivered; no open or
   rejected decision of its own; no settlement hold; and the owner's ruling on a red integration
   measure. Is anything else in 1.12 meant to hold a story (priority, for one: does a P2 story start
   while P0 stories are ready and capacity is short, or does priority only order the ready set)?
2. **Same-module writers.** Does 1.1 make the story-writer declare an order between every pair of
   stories that write the same module, or does the schedule job compute order edges and store them?
   The second keeps the methods' burden as it is and needs a stored record the frontier reads.
3. **A dependency that is descoped, or dropped after planning.** Does the dependent wait and open a
   question for a person, does the plan gate fail until the story-writer re-plans, or is a descoped
   dependency read as settled? (1.0's wave path silently does the last; its story path does the
   first without ever asking anyone.)
4. **Who holds the lock while batches run side by side in one clone**, and so what `admit` demands:
   a child run of one session-wide holder, a lock a story, or one run for the whole session (S4)?
   And is the atomic claim inside a clone the closure's test-and-set, a local form of the work claim,
   or the per-story lock (S5)? One mechanism for "two batches", "two sessions" and "two clones" would
   be the claim extended to tell runs apart; is that wanted, or is the claim to stay a team-only thing?
5. **What frees a story whose batch died?** The lock's staleness window, the claim's release table, or
   a new rule; and does the next admission of that story re-measure as today (H11)?
6. **Does a plan member keep `admitted_by: plan` under rolling**, with the claiming run recorded in a
   field of its own? (H8 says the readers want yes.)
7. **Does the stored `waves` map survive**, as the view the relayed recommendation describes ("computed
   from the dependencies, never a rule that holds a story back")? If it does: `baseline_check` reads
   "the plan closure has waves", `P-WAVES:stale` compares it with the fresh layering, the hidden
   scenarios are assigned by it, and `--settle` writes `moved` into it; each of those needs a ruling.
   If it does not: what does the schedule job store as proof that the plan layers at all (today a ring
   or a dangling edge is caught by `P-GRAPH` and by `layer`'s `ValueError`)?
8. **The base of a story under rolling.** Is it always the target's head at the claim, read after the
   last dependency's merge (H2)? And when a story was claimed and cut, then waits long while other
   stories land: is the delivery's own rebase (the delivery map's) enough, or does the frontier refresh
   the base of a story that has no commit yet?
9. **A new frame or the wave frame?** Is rolling admission a new survey frame with its own subject
   (S9), leaving `wave` as 1.0 has it for projects that keep waves, or does `wave` change in place? The
   first means two delivery modes in 1.1 and a configuration key to choose; the owner's words read as
   one mode.
10. **The hub.** A wave run at a hub is one member's, and team use refuses at a hub. Is rolling at a
    hub in 1.1's scope, and if so is the frontier computed across members (a story of member B that
    depends on a story of member A) with a batch still one member's?
11. **Fast routes, verify and maintain.** They admit without waves today and start their stories in
    one batch with no dependency check. Does the frontier rule reach them (the cross-repository fast
    route "joined by `depends_on`" is the case that would gain from it), or does 1.1 leave them as
    they are?
12. **The run record's cap (H14).** If one run admits stories over hours, is the cap raised, is
    `rounds_given` moved out of the run record, or is membership kept a batch run at a time?
