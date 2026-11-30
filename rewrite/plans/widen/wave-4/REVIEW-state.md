# Seam review of wave 4, group State

Units: `hub-state`, `team-claims`, `origin-refusals`, `origin-report`. I read the four plans in
`wave-4/` in full. Beside them I read `../SHARED-FILES.md`, `../ORDER.md` sections 1, 4, 6 and 8, and
`wave-4/ORDER.md` (its planning-groups row for State and its section 1). `wave-4/paths.txt` is not
written yet, so "inside another unit's lines" is judged against the Owns column of `../ORDER.md`
section 4 and the fence of `wave-4/ORDER.md` section 1.

For the seams across groups I read `wave-4/{flags-jobs,release,e2e-smoke}.md` and, of wave 3,
`team-sync.md` 3.3 to 3.7, `survey-build.md` 3.1 to 3.5, `REVIEW-state.md` and `RESOLUTIONS-state.md`.

I read the code at the stack's top (`plan-base`, `5e0cf9a3`). These are the files I opened, in the
abbreviations of `../ORDER.md`:
- `S/surveys/__init__.py` (the frame machine; `_load`, `rows_after`) and `S/surveys/steps.py`;
- `S/{survey,preconditions,admission,locks,runs,route,status_report,status_checks,status_rule_errors,cmd_status,callers,cmd_survey}.py`;
- `G/feature_route.py`, `V/doctor/{table,checks_delivery,checks_origin}.py`, `V/events.py`;
- `C/dispatch.py` (`main`, `_needs_check`) and `S/steps.py::store_step`;
- `R/step_results.py::_store` and `WF/story.js` 4320 to 4385;
- the shipped schemas `status`, `survey`, `checkpoint-result` and `gate-result`;
- `SP/tables/{script-origin-codes,work-claim-scopes,work-claim-checks}.toml` and `SP/commands/doctor.md`.

I read the ledger entries the four plans cite in `rewrite/findings/ledger.json`, and their rows in
`rewrite/findings/triage/widen-wave4.json`.

## Verdict

The four plans fit together once the close settles the seams below. None is a blocker: each mismatch
has a one-place fix, or an order the close can write down. The group has eleven majors.

**Inside the group:**
1. `hub-state` and `team-claims` change the same story-path function, `admission.admit`, and two more
   files. Neither plan orders them; each says no code crosses (WG4-state-1).
2. `origin-report` reads `not_shipped` refusals as malformed. That is the most common code, since a
   model ran a script of its own in 3 of 4 sessions (item 107). The cause is `origin-refusals`'
   `CODES`, which leaves that code out. The status line, the doctor line and the briefing then say
   nothing of it, and the plan's own tests pass anyway (WG4-state-2).
3. `origin-report`'s remedy function has another name and another text than the one
   `origin-refusals` builds. Its substring test cannot pass (WG4-state-3).
4. At a hub, `hub-state`'s refusals M2 and M4 are judged before `shipped_script`. An improvised run
   would be told to edit a story file or clone a repository before it is told it is not shipped
   (WG4-state-4).
5. The order `origin-refusals` before `hub-state` holds in two story-path files, but each plan
   records it differently. `hub-state`'s tests do not take shipped markers (WG4-state-5).
6. `status.schema.json` has two editors this wave, `team-claims` and `origin-report` (WG4-state-6).
7. The status object's 8,192-byte bound cannot hold. This wave adds three more 1,500-byte keys that
   `_fit` never shortens (WG4-state-7).
8. A refused survey's detail is longer than `WF/story.js`'s 600-character summary. For
   `platform_unrecognised`, the start line itself is cut (WG4-state-8).
9. `origin-report`'s u14 and u15 hold every shipped script. Its plan lets a failing script stand
   "not edited", which a sealed unit cannot do (WG4-state-9).
10. `origin-refusals` edits the test project builders, which `wave-4/ORDER.md` closes to all. Its Q1
    to Q3 must be answered before the cut (WG4-state-11).

**On the seam with the Gates group:** `hub-state` and `flags-jobs` plan opposite behaviour for the
`flags` check at a hub (WG4-state-10).

**Minors:** WG4-state-12 to WG4-state-21.

## Findings

### Majors

**WG4-state-1 (major; `hub-state`, `team-claims`). Two units change one story-path function and two
more shared files, and each plan says no code crosses.**

Each plan touches these places:

- **`S/admission.py::admit`.** `team-claims` section 2, item 3, adds `claims.admit_claim(root, cycle,
  story, run)` after the `not_holder` check (stack top: the `if not any(entry.get("run", "") == run
  ...)` block). `hub-state` section 2 changes the statements a few lines below it:
  - `config = _config(root)` becomes `site.config`;
  - `worktrees.branch_exists(root, ...)` takes `site.git`;
  - `worktrees.create_story(..., repo=site.name)`;
  - a new `site = SH.unit_site(root, "story", story)`.
  
  `hub-state` also changes `require_story` and `_wave_closed` in the same file.
- **`FR/units.py`** (`survey-build`'s promised file). `hub-state` changes `cycle_units` (a member's
  run lists its own repository's stories). `team-claims` item 6 changes `admit_units`, the literal
  `"none"` that `survey-upkeep` adds.
- **`G/feature_route.py::_measure`.** `hub-state` takes out the two `hub` refusals (stack top, lines
  277 to 282 and 302 to 308). `team-claims` inserts the `spec` claim before the comment "5.2's order"
  (line 330).
- **Spec files.** Both plans edit `SP/commands/survey.md` and `SP/commands/checkpoint.md`.

`hub-state`'s needs-in-the-wave row for `team-claims` reads "none in code". `team-claims` 4 reads
"`hub-state`: no code crosses". The story-path rule of `wave-4/ORDER.md` section 1 says: no statement
is changed by two units, and the second unit in a file is cut After the first. `admit` is story-path
code. Built at the same time, the two units do not stack without one of them being rebuilt.

*Resolution.* The close writes one order into `../ORDER.md` section 6 and `wave-4/ORDER.md`, and
names both units' hunks in `paths.txt` for these three files and the two spec files. I propose
`team-claims` first and `hub-state` cut After it, for three reasons:
- `team-claims`' hunks are single added statements.
- `hub-state` already waits on more units of wave 3 than `team-claims` does: `rules-bash` and
  `spike-walled`, beside the `team-sync` and `survey-upkeep` both wait on. So the order costs the Hub
  chain nothing it is not already waiting for.
- At a hub, team use is refused, so no behaviour changes with the order.

`hub-state`'s plan is then corrected to place `site = ...` above or below `team-claims`' line, as
built. Its needs row for `team-claims` becomes "After: `S/admission.py`, `FR/units.py`,
`G/feature_route.py`".

**WG4-state-2 (major; `origin-report`, `origin-refusals`). The report's set of codes leaves out
`not_shipped`, so the commonest refusal is counted as malformed and never shown.**

`origin-report` D5 reads an event only when "`code` is in `OX.CODES`". It plans `OX.CODES` as
"`tuple[str, ...]`, each `[code.*]` name, `unjudged` too" (its N2). `origin-refusals` 3.1 builds
`CODES: dict[str, tuple[str, str]]  # code -> (told, do); not_shipped excepted`. The words of
`not_shipped` live in `WORDINGS` instead, because the codes table gives that code four wordings.

So every refusal whose code is `not_shipped` fails D5 and lands in `malformed`. Two kinds of run get
that code: a run started from a file (`no_saved_copy` with `scriptPath`), and an inline or edited
script (state `not_shipped`). It then shows only as "Refusal lines not read: n". It is never in
`codes` or `newest`, never raises the briefing's `origin_refused` problem, and never sets the doctor
line `origin.report.refused`.

`origin-report`'s own tests would not catch it:
- `C::from_file` refuses a copy and an edited copy (both `not_shipped`) and asserts "equal lines".
  Both cases give the same malformed line, so the test passes.
- `F::bound` loops "every code of `OX.CODES`".
- `F::no_state` would treat `not_shipped` as a state name absent from `OX.CODES`, and assert that the
  word appears in no line. That holds only while the event is dropped.

`D36-11` ("refusals are given by the code of the `origin.refused` event") would be recorded `fixed`
without being fixed.

*Resolution.* `origin-refusals` exports one public set of every code an event may carry: the keys of
`CODES`, plus `not_shipped`, plus `unjudged` (and `session_cleared` once OV-6 is in). For example,
`ALL_CODES: tuple[str, ...]`, tied by `ms::table_tie` to the `[code.*]` names of the table.
`origin-report` D5, `F::bound` and `F::no_state` read it. `C::from_file` asserts that `refused` is 1
and that `codes[0].code` is `not_shipped` in both projects, not only that the two are equal.

**WG4-state-3 (major; `origin-report`, `origin-refusals`). The remedy function: another name, an
undefined case, and a test assertion the real text cannot meet.**

- **The name.** `origin-report` N4 asks for `OX.remedy(code, *, workflow="", subject="")`.
  `origin-refusals` builds `do_of(code, *, workflow="", subject="", wording="")`, "what
  `origin-report` prints".
- **The undefined case.** `origin-report` D10 asks with the code alone. `do_of("not_shipped")` with
  `wording=""` has no stated answer: the table's `do` for that code is four texts, one for each
  wording.
- **The assertion.** `F::remedy_is_ox` asserts that "for each code, `OX.start_line("story")` is in
  `OX.remedy(code, workflow="story")`". `origin-refusals` 3.2 replaces each "the start line" with
  `start_line(...)` "less its full stop, in the case of the phrase's first letter". So the string
  `start_line("story")` returns (capital S, final stop) is not a substring of the remedy. It is not
  where the table writes "Then the start line" or "the start line" in lower case, and it is never
  where a stop has been dropped. The test fails on the real function.

*Resolution.* `origin-report` takes `do_of` by that name. `origin-refusals` states
`do_of("not_shipped")` with no wording: the `file`/`inline` text, which is the start line alone,
since D10 has no keys to choose by. `F::remedy_is_ox` asserts that `do_of(code, workflow="story")`
equals what `parts(...)[1]` begins with for a verdict of that code. It drops the substring test.

**WG4-state-4 (major; `hub-state`, `origin-refusals`). At a hub, M2 and M4 are judged before
`shipped_script`, and their remedies send an unjudged run to act.**

The frame machine runs the rows after one step "in module order": `_load` sorts the package's files
by name. `FR/row_hub.py` sorts before `FR/row_origin.py`, and both rows are after `usage`.

`hub-state` 3.6 makes M1, M3, M5, M6 and M9 usage refusals (`Refuse`, exit 2), and M2 ("story names
no member: set repo = ... in its frontmatter") and M4 ("member <n> is not cloned at <path>: run vsdd
status --fix") `Stop`s. It does not say at which step M2 and M4 stop. But the site they come from is
needed for `ctx.scopes` before `begin`, and the one earlier row is the one after `usage`.

So an improvised script that runs `survey story` at a hub can be told to edit the story's
frontmatter, or to run `vsdd status --fix` (which clones a repository), before it meets
`shipped_script`. In that case:
- it does not meet `[origin/<code>]`;
- no `origin.refused` event is written;
- `origin-report` counts nothing.

That breaks `D36-8` ("a refusal must come before anything is written or fetched"; the row is "judged
first together with `hooks_alive`, before any other precondition"). It also breaks
`origin-refusals` D1 and D2, which hold that the listing at this refusal is `project_ready`,
`hooks_alive` and `shipped_script` alone. And `origin-refusals` D1 says "no reliance on module
order", but here the order of the two `usage` rows rests on their file names. No test of either plan
holds it.

*Resolution.*
- `hub-state` keeps the pure argument refusals (M1, M3, M5, M6, M9) after `usage`. Coming first is
  sound there: exit 2, nothing read but `factory.toml`.
- The site is computed there without stopping: the fault is kept on `ctx`.
- M2 and M4 come later, either as precondition rows of `preconditions.ROWS` (say `story_repo` and
  `member_present`, which `hub-state` adds to the frames' rows) or as a row after `preconditions`. So
  they are judged after `shipped_script` and listed with the other rows.
- `wave-4/ORDER.md` states the order of the two `usage` rows (`row_hub` before `row_origin`, by
  name).
- `hub-state`'s `f::refused` gains two cases with a marker whose verdict is not shipped: M3 gives
  exit 2, and a member that is not cloned gives `shipped_script` unmet, no M4 and no clone.

**WG4-state-5 (major; `hub-state`, `origin-refusals`). The order of the two units holds in two
story-path files, each plan records it differently, and `hub-state`'s tests do not take shipped
markers.**

- **`S/preconditions.py`.** `hub-state` 4 says it is second here, after `origin-refusals`.
  `origin-refusals` 2 says only "If `hub-state` changes the same `check(...)` call it is second".
  Both change statements of `check`: `origin-refusals` its signature and a branch after
  `hooks_alive`, and `hub-state` the call `_commands(root)` (stack top, line 161).
- **`FR/steps.py`.** `origin-refusals` changes `survey_preconditions` (the `check(...)` call, its
  (c)). `hub-state` changes `survey_usage` (the hub `Refuse` at lines 75 and 76) and `survey_begin`
  (`scope=`, `repository=`). Both are story-path changes in one file, and neither plan names this
  file as needing an order.
- **The tests.** Once `hub-state` is above `origin-refusals`, every run command a `hub-state` test
  sends through `bin/vsdd` needs a marker with a shipped verdict. That covers `gate red`, `gate wave`,
  `gate ingest`, `checkpoint wave`, `checkpoint multi` and `env start`. `hub-state` section 2 builds
  `U/hub_project.py` on `story_ready.py`, `wave_project.py` and `baseline_project.py`. It never names
  `U/caller_markers.py` or the rule that markers come from it (`origin-refusals` 3.5: "a unit whose
  tests run a run command ... takes `CM` and `OS` once stacked on this unit").
- **`U/test_jobs_rest_cli.py`.** Both units edit it: `hub-state` its `test_repo_refused`, and
  `origin-refusals` its marker writer (form F1, "likely").

*Resolution.*
- `../ORDER.md` section 6 and `wave-4/ORDER.md` record `hub-state` After `origin-refusals`, naming
  both files. This adds `origin-verdict` to the Hub chain's waits.
- `hub-state`'s test support takes every marker from `CM.write`, or through
  `story_ready.write_caller` once that is one call of `CM.write` (Q1).
- `paths.txt` names both hunks in `U/test_jobs_rest_cli.py`, `origin-refusals`' first.

**WG4-state-6 (major; `team-claims`, `origin-report`). `status.schema.json` has two editors in one
wave, and so does its spec twin.**

`../SHARED-FILES.md`, schema files: "A shipped schema is edited by one unit per wave". In this wave:
- `team-claims` adds `work_claims`, `work_claims_more` and `sync`;
- `origin-report` adds the closed property `origin`;
- both edit `SP/schemas/status.schema.json`.

Each plan names the conflict ("a schema the close gives another unit gets these from it"; "which unit
edits `status.schema.json`"), and neither resolves it.

The `sync` property also describes a key that `team-sync` collects (`Section("team",
"vsdd.state.status_team")`: `null`, or the object of `team-sync` 3.7 with its cuts). Wave 3's
resolution (`RESOLUTIONS-state.md`, WG3-state-9) says `team-sync` and `flags-plan` do not edit the
status schema. `D33-5` asks for `sync` there. So `team-claims` declares a shape it does not build.

*Resolution.* One order. I propose `origin-report` as the wave's first editor: its After set clears
first (`origin-refusals` alone, against `team-claims`' `team-sync`, `survey-build` and
`survey-upkeep`, the last not cut). `team-claims` is then cut After it for that file and its twin,
with its three properties as a named hunk. Alternatively, one unit adds all four properties.

`team-claims`' `s:schemas` validates the real `status_team.collect` output, both `null` and full,
against its `sync` property.

**WG4-state-7 (major; `hub-state`, `team-claims`, `origin-report`, with `status`). The status object's
byte bound no longer holds.**

`S/status_report.py`: `OBJECT_BYTES = 8_192`, and `_fit` shortens `stories`, then `problems`, then
`decisions`, and nothing else. Once it has nothing left to shorten, it stops with the object over the
bound. Wave 3 already adds two keys that `_fit` cannot touch: `sync` and the flags key, 1,500 bytes
each (WG3-state-9). This wave adds three more:

| Unit | Key | Bound |
|---|---|---|
| `hub-state` | `hub` | 1,500 |
| `team-claims` | `work_claims`, with `work_claims_more` | `CLAIMS_BYTES` 1,500 |
| `origin-report` | `origin` | `ORIGIN_BYTES` 1,500 |

A team project with flags on carries `sync`, flags, `work_claims` and `origin`: 6,000 bytes. A hub
with flags on carries 4,500. Beside them stand the twenty required keys (`locks`, `running`,
`others`, `driver`, `next`, `wave` and the rest). Each plan bounds its own key and none budgets the
sum. No test fills every section at its cap.

The briefing has the same shape. It keeps 12 lines and 1,200 characters and drops from the bottom,
and `Problem:` lines come last. `origin-report`'s `origin_refused` line (D6 cuts its `fix` for this
reason) sits after the problems of `hub`, `claims` and `team` in row order, and goes first. Its
`B::line` test has no other section's problem present.

*Resolution.* The close gives each section key a share of `OBJECT_BYTES` in `wave-4/ORDER.md`.
Either the five shares and the core fit together, or `status` (whose file it is) gives `_fit` a
section verb that shortens a key and counts its `_more`. A cross test fills every section of the
stack at its cap and asserts the bound and the briefing's protected lines. `origin-report`'s `B::line`
runs once with a claim problem and a hub problem present.

**WG4-state-8 (major; `origin-refusals`, `origin-report`). A refused survey's detail is cut at 600
characters by `WF/story.js`, and for some codes the cut falls inside the start line.**

`WF/story.js` 4368 to 4375, on a survey with `ok` false and no `run_id`: `summary: why.slice(0, 600)`,
where `why` is the survey's `error`. `origin-refusals` builds that error as "naming each unmet row":
`hooks_alive: <detail>; shipped_script: <message>`. The message has four parts in this order:
1. `[origin/<code>]` and `told`;
2. `do`, with the start line written into it;
3. the warning paragraph;
4. `More: ...`.

From `SP/tables/script-origin-codes.toml`, with the subject `S-1.01`, the start line ends at about:

| Code | Marker present | No marker |
|---|---|---|
| `platform_unrecognised` | 663 | 737 |
| `unjudged` | 467 | 541 |
| `no_reference` | 410 | 484 |

A 64-character subject adds about 60 to each. So for `platform_unrecognised`, the summary a person
reads in the blocked workflow loses the remedy. That is the very code a newer Claude Code gives every
run, which `D36-11` exists for.

`origin-report` names the limit as OR-5, for P2 (`origin-refusals`), but `origin-refusals` plans no
length test. `origin-report`'s u15 holds a 300-character stub detail (`REFUSED_DETAIL`), so it cannot
see the real length. `WF/story.js` is closed to all this wave.

*Resolution.* `origin-refusals`' `ms::rules` gains a case:
- *Which cases:* for every code, and for both start-line forms with a 64-character subject.
- *The text measured:* `"hooks_alive: <its detail>; shipped_script: "` + part 1 + the start
  line.
- *What must hold:* that text ends within 584 characters.

Where it cannot, the close gives `story-rest` a finding to raise the cap. `origin-report`'s
`REFUSED_DETAIL` is then the longest real message, not 300 characters.

**WG4-state-9 (major; `origin-report`, with the Workflows group). u14 and u15 hold every shipped
script, but the plan lets a failing script stand.**

u14 and u15 run over `workflowFiles().filter(isShipped)` inside `TW/universal.test.mjs`, which is in
`origin-report`'s own run (section 7). Its return lists "each script of the tree that fails u14 or
u15, named with its owner, not edited". But a unit whose own run fails cannot seal. The scripts the
tests hold are:
- this wave's `wave.js`, `verify.js`, `maintain.js` and `feature.js`;
- wave 3's `spec.js`, `plan.js`, `ingest.js` and the spike and discover scripts.

Their planners never saw the rule of 3.5's last paragraph ("At a survey with `ok` false and no
`run_id` the script returns at once `status: 'blocked'` ..."). `wave-4/ORDER.md` section 2 lists the
seam across groups but fixes no text.

*Resolution.*
- The close writes 3.5's last paragraph into `wave-4/ORDER.md` as a promise to every `wf-*` unit of
  waves 3 and 4. It checks the wave-3 scripts on the stack against it now.
- The close orders the landing:
  - A script that is on the stack and fails is its owner's fix round before `origin-report` seals.
  - A script that lands above `origin-report` meets u14 and u15 in its own run.
- `origin-report`'s return keeps the list as information, not as a way to land with a failure.

**WG4-state-10 (major; `hub-state`, with `flags-jobs` of the Gates group). The `flags` check at a hub
is planned two opposite ways.**

`hub-state`, needs in the wave: "`flags-jobs`: its `flags` rows in `gate_wave`, `gate_release` and
`gate_sweep` must read `scope.config` and `scope.tree` alone, so that at a hub they are per member
with no further hunk".

`flags-jobs` 1.3 and 5.1 say otherwise. With `project.layout` `hub`, the check fails "cannot measure
in a hub" (`r::hub`). Its N1 asks a hub unit for `scope.repo`, `repo=` on every scanner call, and
F-USED filtered to that repository's records (FJ-7, to G7).

So once both land, every `gate wave`, `gate release` and `gate sweep` at a hub with `[flags]` on
fails. `hub-state`'s `g::wave` and the `gate_release` cross test plan passes. It is not silent, but
one of the two plans is rebuilt. Two cases depend on where `flags-jobs` reads the layout:
- **From `scope.config`.** That is `hub-state`'s member view, whose `layout` is `single` (`VH.view`).
  The check then measures each member, but F-USED counts every member's flag records against one
  member's tree.

- **From `factory.toml` at the root.** The check always refuses at a hub.

*Resolution.* The close settles it in `wave-4/ORDER.md`, between the State and Gates rows:
- **Either** `flags-jobs` reads `scope.config`'s layout, and `hub-state` adds `scope.repo` to the
  gates' scope as a named hunk, which F-USED filters by.
- **Or** `hub-state`'s gate tests run with flags off and assert that a hub gate with flags on fails
  "in a hub", never passes, until `hub-run` takes FJ-7.

**WG4-state-11 (major; `origin-refusals`). The unit writes inside the fence, and its Q1 to Q3 are
preconditions of its cut.**

`wave-4/ORDER.md` section 1 closes "the test project builders" to all. `origin-refusals` section 2
changes four of them:
- `U/story_ready.py::write_caller`, also in the master fence of `../ORDER.md` section 5;
- `U/gate_project.py::_write_caller`;
- `U/state_fixtures.py::caller_marker`;
- `TH/rule_projects.py`, with two case projects.

It also asks for a class of hunks in test files its first full run will list (Q2), and for a
suite-wide default verdict through `T/conftest.py` (Q3). Its plan says that without Q1 "the unit
cannot land".

Q1 is also what lets the other three units' subprocess tests carry a verdict. `team-claims`' caller
goes through `survey_plan_project.caller_key`, which calls `story_ready.write_caller`.
`hub-state`'s builders build on `story_ready.py`.

*Resolution.* The close answers Q1 to Q3 before the cut. I propose granting Q1 (the four hunks are
the only route to a verdict for tests that run `bin/vsdd` as a child) and granting Q2 as forms F1, F3
and F4, with the builder's list returned. Q3's fixture is acceptable, since `st::door` and `st::fresh`
hold the product's default against it. `paths.txt` names each builder hunk, and its last row is the
class of forms.

### Minors

**WG4-state-12 (minor; `origin-report`, `origin-refusals`). The event field for a step's name.**

`origin-refusals` 3.3 writes `command` (the words) or `step` (the name), and its OR-1 row text says
"command or step". `origin-report` D5 and N1 read `name`, so `newest.what` is empty for every refusal
of `step-results` (check `store`). The ledger (`D36-7`) says only "the step's name".

*Resolution.* `origin-report` reads `step`.

**WG4-state-13 (minor; `hub-state`, `team-claims`). Team use at a hub: an expected refusal no plan
builds, and two tests of "a hub".**

- `team-claims`, needs in the wave: "`init --hub` on a clone with `team.enabled` should refuse". Its
  4 says "`init --hub` on a team clone is its refusal". `hub-state` 3.3 has no such refusal.
- `team-claims`' `take` answers `refused` for "`[[repo]]` with team use on", and `switch_refusal`
  refuses "a `[[repo]]` entry". But `hub-state` D1 allows a hub with no entry (layout `hub`, no
  `[[repo]]`). Such a hub with team use on passes both.

Both cases stay loud, since every survey is then refused with M-SWITCH or `team-sync`'s M-CLAIMS. Two
things are still wrong: the expectation of `team-claims` is wrong, and the layout is read in two ways
where `VH.is_hub` is to be the one home.

*Resolution.*
- `hub-state`'s `init --hub` refuses (exit 2) on a clone whose `team.enabled` is true, with
  M-SWITCH's remedy, and `i::refused` gains the case.
- `team-claims` tests `project.layout == "hub"` or any `[[repo]]`, until `VH.is_hub` is below it.

**WG4-state-14 (minor; `origin-refusals`, `hub-state`). A refused survey at a hub loses `--repo` in
`next`.**

`origin-refusals` 3.3 answers `next = {kind: "workflow", command: <workflow>, args: {subject} or
{}}`. `hub-state` 3.7 gives the route's `wave` answer `args.repo`, and
`topics/workflow-arguments.md` gives every workflow `repo`. A refused `survey wave --repo api` hands
back a `next` that, followed, meets M3.

*Resolution.* The row adds `repo` to `next.args` when `--repo` was given. `hub-state`'s usage row has
already refused a bad one.

**WG4-state-15 (minor; `origin-refusals`, `origin-report`). One set of finding ids for two lists.**

`origin-refusals` writes OR-1 to OR-6 into `extra-widen-origin-refusals.json`. `origin-report` writes
OR-1 to OR-7 with other texts. The ledger holds no `OR-` id yet, so both would land as the same ids.

*Resolution.* `origin-report`'s become `ORP-1` to `ORP-7`. Its OR-5 is WG4-state-8.

**WG4-state-16 (minor; all four). Spec files written by two units, and handoffs to a unit of this
same wave.**

- `origin-refusals` hands OR-2 (`tables/preconditions.toml`, and D2 in `commands/survey.md`) to S3,
  and OR-3 (`topics/state-api.md`) to S1. Both are packages of `hub-state`, which edits
  `tables/preconditions.toml` and `commands/survey.md` in this wave without knowing of OR-2.
- `team-claims` and `hub-state` both edit `commands/{survey,checkpoint}.md`.
- `team-claims` and `origin-report` both edit `SP/schemas/status.schema.json`. `team-claims` also
  edits `topics/status-report.md`, where `origin-report`'s OR-1 lands.

*Resolution.* `hub-state`, cut After `origin-refusals`, writes OR-2's two sentences with its own edit
of those files. That makes `D36-8` `fixed` at its landing. `paths.txt` names each unit's sections of
the shared spec files. `team-claims` writes origin-report's OR-1 sentence with its edit of
`topics/status-report.md`, or the spec round takes it.

**WG4-state-17 (minor; `hub-state`). The doctor line ids at a hub.**

`wave-4/ORDER.md`'s State row says "`doctor` built the hub's line as `delivery.branches.hub`:
`hub-state`'s lines go under it". `hub-state` 3.9 instead adds a row `delivery.hub`, with lines
`delivery.hub.<name>[.<role>]`, and turns `delivery.branches.hub` into `skipped`. Both fit
`V/doctor/table.py::_aligned` (a line's id is the row's id or `<row id>.<tail>`; `NAME_RE` fits
`ID_TAIL_RE`).

*Resolution.* The close picks one. If the new row stands, the `skipped` line's summary names
`delivery.hub`, and `SP/commands/doctor.md` names the ids.

**WG4-state-18 (minor; all four). `paths.txt` must carry hunks in files that are not row tables.**

Beyond the story-path hunks of WG4-state-1 and WG4-state-5:
- `hub-state` changes `_waves` in `S/status_report.py`. That is a statement, not a row, of a file on
  the additive list, so it needs a named hunk, as does `G/schedule.py::_wave_fixed`.
- `hub-state` adds a `Repair` in `S/status_fix.py`, and takes `_check_hub` and its id out of
  `S/status_checks.py`.
- `team-claims` edits `U/test_team_sync_survey.py` (`team-sync`'s) and `U/test_survey_upkeep_adopt.py`
  (`survey-upkeep`'s).
- `team-claims` is the one writer of `sync.ROWS` this wave, so whether `S/sync.py` joins
  `additive-files.txt` (`../SHARED-FILES.md`) is the close's to decide. Rows of the kind `switch`
  carry an order only in which message shows first.

**WG4-state-19 (minor; `hub-state`). If stage 2 is cut as `hub-gates`, the plan must list product
files per stage.**

`hub-state` 8 says that "the file sets of the two stages are disjoint as section 8 lists them". But
section 8 lists test prefixes only (`v` to `h`, then `g`). Neither section 8 nor section 2 says
whether these belong to stage 1 or 2:
- `G/baseline.py`, `G/gatelib.py`, `G/env.py` and `G/cmd_env.py`;
- `gate_plan`'s H-REPO row and `feature_route`'s hub change;
- `FR/ingest.py` and `S/toolchain.py`.

Row 4 of 1.4 (`survey story`, then `gate red`) spans both stages. A cut is sound: stage 1 alone leaves
`gate red` and `gate green` at a hub refusing, because `WT.detached` with no `repo` raises
`WorktreeError("hub")`. It is also worth making, since stage 2 is what meets the Gates group (`release`
in `BL`, `flags-jobs` in `GW`, `GR`, `GS`; WG4-state-10) and four promises not on the base.

*Resolution.* If the close cuts it, the plan gives a file list per stage. Stage 1 keeps every gate
file unchanged, with a test that each story gate refuses at a hub.

**WG4-state-20 (minor; `origin-refusals`, for the other three). Suite-wide properties that later units
must keep.**

`origin-refusals` holds three properties over code it does not own:
- `rn::light`: a fresh `vsdd status` imports no `vsdd.rules` module.
- `lk::switches`: every option of every registered command that takes `--run`, set against an
  unshipped marker, exits 2 with the state directory unchanged.
- D6: the default verdict of `store_step` in the suite.

These units add a status section, a store hook or options to run commands:
- `team-claims`: `status_claims` to `claims` to `delivery.host`, and `claims.guard` inside every
  `write_via_tmp`;
- `hub-state`: `status_hub`, and `--repo` on `gate wave`, `gate ingest`, `gate release` and
  `env start`;
- `origin-report`: `status_origin`.

None of their plans states these properties. A module-level import of a rule module in any of them
fails `rn::light` once stacked.

*Resolution.* `wave-4/ORDER.md` section 1 states the three as rules for every unit stacked above
`origin-refusals`.

**WG4-state-21 (minor; `team-claims`, `origin-refusals`). The marker helper "at the cut".**

`team-claims` 2 makes `U/_team_claims.py::caller` "the base's `survey_plan_project.caller_key`, then
`origin-refusals`' helper", switched "at the cut". But its section 8 does not list `origin-refusals`
below it. The two units share no product file and can be built at once (`team-claims` writes the
cross test `X/test_origin_refusals__team_claims.py`).

*Resolution.* `team-claims` keeps `caller_key`. It goes through `story_ready.write_caller`, which
`origin-refusals`' form F1 turns into one call of `CM.write`, so the caller is right in either landing
order. The "switch at the cut" is struck.

## What was checked and holds

- **Row order after `begin` and `answer`.** `FR/row_hub.py` sorts before
  `FR/row_team_claims.py`, so `hub-state`'s `lock_join` runs before `team-claims`' claim, which
  reads the lock entries (its D3). At a hub, team use is refused either way.
- **Before the opening sync.** `shipped_script` comes after `usage` and before `team-sync`'s row
  after `marker` (`D36-17`). The remaining risk is WG4-state-4's rows, which read state and write
  nothing.
- **Status, doctor and check names.** Status section ids `hub`, `claims` and `origin`, the keys they
  add, the problem codes, the repair and check ids, and doctor ids `delivery.hub` and
  `origin.report` are distinct. They are rows of the two additive tables. The doctor line ids fit
  `_aligned`, and `origin` is a section of `doctor.table.SECTIONS`.
- **Open schemas.** The top levels of the `status`, `survey`, `checkpoint-result` and `gate-result`
  schemas set no `additionalProperties`. So `hub-state`'s `hub`, `config.frame.repo` and
  `metrics.repos` need no schema edit, as its plan says.
- **The step store.** `store_step` is called through the module, `step_store.store_step(...)`, so
  D6's `__kwdefaults__` fixture reaches every in-process call. `R/step_results.py::_store` passes
  `origin=` explicitly, as `origin-refusals` intends.
- **Names `origin-report` reads.** `events.TS_READ_RE`, `SR.recent_events`, `callers.caller`'s cache,
  `status_rule_errors._one_line` and `checks_origin.TESTED_THROUGH` are at the stack's top, as it
  reads them. `start_line` and the marker helper of `origin-refusals` match its N3 and N5.
- **`--repo` in the story script.** `WF/story.js` already passes `--repo` to the story survey when
  its argument holds one, as `hub-state` needs.
- **Cross tests.** They follow `X/test_<provider>__<consumer>.py`, written by the consumer:
  - `X/test_origin_refusals__team_claims.py` (`team-claims`);
  - `X/test_{e2e_smoke,team_sync}__origin_refusals.py` (`origin-refusals`);
  - `hub-state`'s four.
  
  `origin-report` is After, with direct seam tests.
- **The ledger.** Every finding of `triage/widen-wave4.json` for the four units is taken by its plan.

## Which units can be built at once, and which in order

**At the same time:**
- **`origin-refusals` with `team-claims`.** They share no product file. Their test coupling runs
  through `story_ready.write_caller` (WG4-state-21), and the promise has its cross test.
- **`origin-report` with `hub-state`, once `origin-refusals` is on the stack.** They meet only in
  rows of `S/status_report.py` and `V/doctor/table.py`, both on the additive list.

**In order:**
1. `origin-refusals` first. `origin-report` is After it by `../ORDER.md` section 6 and reads its names
   (WG4-state-2, WG4-state-3, WG4-state-12). `hub-state` is After it in `S/preconditions.py` and
   `FR/steps.py`, both story path, and takes its markers (WG4-state-5).
2. `origin-report` before `team-claims` in `status.schema.json` and its spec twin, or one of them
   adds both properties (WG4-state-6).
3. `team-claims` before `hub-state` in `S/admission.py::admit`, `FR/units.py`,
   `G/feature_route.py::_measure` and the two spec files (WG4-state-1). The reverse also works, if the
   close prefers it; one order must be written.

**Stack order proposed:** `origin-refusals`, `origin-report`, `team-claims`, `hub-state`. `hub-state`
is also second to `release` in `G/baseline.py` (both plans say so), and its stage 2 waits on the
Gates group's units (WG4-state-10, WG4-state-19).
