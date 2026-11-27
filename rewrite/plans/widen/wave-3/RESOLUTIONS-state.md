# Resolutions: wave 3, State group

What was decided on `REVIEW-state.md` and written into the four plans (`survey-build`, `team-sync`,
`flags-plan`, `flags-story`). The plans cite this file as `RS`: section 2 for the promises between
units built at the same time (`RS` P1 to P15, each normative for the builder that cites it),
section 3 for the files two units change and their order, section 4 for what the planning close
must carry, section 5 for one hunk handed on with its fact. The close copies section 2 into
`wave-3/ORDER.md` 6 and section 3 into `paths.txt`; that could not be done here, where only the
four plans and this file may be written. Paths as in `../ORDER.md`; `X/` is `next/tests/cross/`;
`FR` = `S/surveys`; `GR`, `GS` = `vsdd.gates.{gate_release,gate_sweep}`; `SCK`, `SC`, `PC` =
`V/flags/{story_checks,scanner,plan_checks}.py`. Every plan is under 28,000 bytes and keeps its
eight sections. Planned against trunk `8e1bbf81`; what is said of a unit not on the trunk is its
plan's promise. The resolutions of the Gates, Rules and Workflows groups stood beside this file
when it was finished and were read; where one of them states a promise to a unit of this group
(Gates Q1 to Q14, Workflows S1 to S8, WG3-rules-10), the plan here takes that form, and section 4
says where the two sides still differ.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG3-state-1 | fixed | The story becomes a frame (`survey-build` D1). `team-sync` names no hunk in `S/survey.py`: its one survey change is the row `FR/row_team_sync.py`, and the `story` leg of its `sv:*` tests is the cross test (P1). Not cut After `survey-build`; the meanwhile is stated in both places |
| WG3-state-2 | fixed | The verify checkpoint reads `GR.standing` at the commit of `ref` for `proven` and the packet's lines; the gate's part of `required` is `GR.required`'s; `VERIFY_REQUIRED` keeps only the workflow steps, in step with `GR.reviews`; `baseline_parts` leaves `config.frame` (P2, which is Gates Q1 to Q4 from this side). The rounds of the `release` perimeter are `gate-release`'s `review_rounds` (Gates Q1) |
| WG3-state-3 | fixed; (d) needs-a-person | (a) `merge.<s>` is opened with `digest` the closure's `delivery.patch_id`, asserted by `mg::merge`. (b) `descope` calls `close_pull`; `survey-build` holds no host code and its proofs for closing a pull request are gone. (c) `run_set(..., cycle=None)` is `delivery-governed`'s hunk (Gates Q9); `survey-build` names none and its checkpoints read the cycle from the run record. (e) `hotfix/<v>` reaches the remote by a person's push, and the hotfix opening notes the remedy. All P3. (d) The batched `maintain` decision is not built in wave 3: each waiting story gets its own `merge.<s>` (`mg::each`); the close names the taker (section 4) |
| WG3-state-4 | fixed | An adoption conflict is the closure key `adoption`, never a delivery state; `story_unit.build` and a packet row of `survey-build` read it (P4) |
| WG3-state-5 | fixed | `flags-story` passes `extra` only for the `story` perimeter, with the test `item::other_perimeters`; `survey-build`'s `vd::close` gains a flags-on case (P5) |
| WG3-state-6 | fixed | One home, `SCK`: `criteria_texts`, `names_flag_off` (case folded), `reads`, `bypasses`. `flags-plan` is cut After `flags-story`, drops `PL.criterion_text` and its own counter, and ties F-REQUIRE to s4 (P6) |
| WG3-state-7 | fixed | The evidence record holds counts and ids only: `PC.evidence_form` for `spec` and `plan`, `SCK.stamp` under `EVIDENCE_BYTES` for `red` and `green`; the results keep the lists whole; `c1` and `red::bounds` write a record at the maxima (P7) |
| WG3-state-8 | fixed | The F-FILL row runs only in a run that holds the lock. A refused fill is a line of `config.notes`, is remembered in `local/flags.json`, is the status problem `flags_fill_refused`, and makes `PC.plan` answer `unmeasured` until a fill succeeds (P12) |
| WG3-state-9 | fixed | `SYNC_BYTES` and `FLAGS_BYTES`, 1,500 compact bytes each, with the cuts stated; `flags-plan` writes the cross test of both keys; neither edits `status.schema.json`, which the design leaves open (P8) |
| WG3-state-10 | needs-a-person | State side done: `survey-build` 3.8 judges gated stages by their gates and `review` by the tool's verdict in every frame, with one cap rule; it answers `config.frame.{items, ui, scenario_rounds_used}` and `intake`'s `data.covers`; the `maintain` close does the three things of Gates Q6 (P9). That is Workflows S1a to S1e but for the ingest packet rows. Not provided, for the close to strike or give a taker: S1f (`discover`, `spike`), S2's `spike_findings` (`story-rest` N1) and `wf-ingest` N4 (section 4) |
| WG3-state-11 | fixed | By Workflows S4: `story-rest` writes the statements in `WF/story.js`; `flags-story` writes `X/test_flags_story__story_rest.py`, takes no hunk there and needs no After (P10). `flags-story` is the wave's one editor of `story-unit` and adds `review_items` alone (section 4 for `spike_findings`) |
| WG3-state-12 | fixed | Inside the group every shared file has its order (section 3): `flags-story` adds its own statement in `S/story_unit.py` and is first there; `team-sync` is first in `G/jobs.py` and `S/gitrun.py`; `S/catalogue.py` has two named hunks. Across groups the plans take the orders the other groups wrote: `rules-bash` before `flags-story` in `R/secrets.py`, `prelude` before `survey-build` in `S/survey.py`, `team-sync` before `team-harness` in `ci.yml`; the rest is listed for the close |
| WG3-state-13 | fixed | `st::same_as_base` compares the base's keys with team use off and no `[flags]`; no unit of this group changes an expected value (P14). `prelude`'s edit is section 4's |
| WG3-state-14 | fixed | `Frame.steps` is keyed `(table, step)`; `Ctx.hold` is the field through which a row holds a close, with `vd::hold` (P15) |
| WG3-state-15 | fixed | By the review's second option: `WR-init-detect-F1-1` is `left-for-builder` in `team-sync`, the write side handed to S2a as TS-5 with its hunk and fact (section 5). The fix itself would not fit the plan |
| WG3-state-16 | fixed | One table of `metrics.flags` for each gate goes into the header of `SP/tables/flag-checks.toml`; FP-4 is withdrawn; `flags-story`'s description of `metrics` covers both writers (P7) |
| WG3-state-17 | fixed | One predicate, the base's: a story whose blocking decision is stored `rejected`. `flags-plan` D8 leaves it out of the judged; in `flags-story` D8 it is not delivered, so its flag stays unfinished (P11) |
| WG3-state-18 | fixed | Section 8 of `survey-build` and of `flags-story` now says the real story run is made from the worktree before the unit lands |
| WG3-state-19 | fixed | Spike worktrees have one remover, `status`'s repair, with the asker clause as a hunk; `survey-build` has no `remove_spike` and no spike repair; its evaluation row reads by path; repair ids use underscores (P13). The `admission_files` repair is dropped and handed on (section 4) |

## 2. Promises between units built at the same time

Each is stated in the same words in the plans that cite it. A cross test is written by the unit
named and first runs when both units are on the trunk.

**P1. The story is a frame** (`survey-build` provides; `team-sync`, `flags-plan`, every later row).
`survey story` runs `FR`'s `survey` table and `checkpoint story` its `checkpoint` table, so a
`FR.Row` of any unit runs for `story` (`st::rows_reach`). `team-sync` changes no statement of
`S/survey.py`; its row is `FR.Row("survey", "marker", "team_sync", fn)`, and `fn(ctx)` raises
`FR.Stop` with the text of `sync.opening(ctx.root)` when that is not empty. Until `survey-build`
is on the trunk, `survey story` on a team clone starts with no fetch and no M-CLAIMS, as after
`team-core`. Cross test `X/test_survey_build__team_sync.py` (`team-sync`): `bin/vsdd survey story`
on a team clone, each state's refusal with exit 1 and no lock taken, M-CLAIMS, and a start once
`synced` with claims built.

**P2. Verify and the release gate** (`gate-release` provides; `survey-build`). Gates Q1 to Q4,
from this side.
- As `gate-release` 3.3 and 3.5 and Gates Q1 and Q3 give them: `GR.standing(project, cycle, *,
  head="") -> dict`, which runs no project command and never raises: `{ok, error, cycle, sha,
  base, route, required, checks: {check: "passed" | "failed" | "due" | "not due"}, out_of_date,
  complete, proven: [ids], flaky}`; `GR.review_rounds(project, subject) -> list[dict]`, each
  round `{run, round, sha, passed, findings, needs, batches, holdout, proven}`;
  `GR.required(route) -> tuple[str, ...]`; `GR.reviews(route) -> frozenset[str]`; `GR.ROUTES`;
  `GR.DESIGN_CHECKS`.
- The verify checkpoint calls `GR.standing(root, cycle, head=<the commit of ref>)`. `ok` false:
  `proven` is not written and the release packet quotes `error`. Each id of `proven` that is an
  existing `verification-property` entry goes to the closure's `decisions.PROVEN_KEY`; any other
  id is dropped and named in the packet. `complete` false, or `out_of_date` not empty: a line of
  the release packet for each check. The close itself is the verdict's. `standing`'s `proven` is
  what the last passed round of `GR.review_rounds(project, "")` carries (Gates Q1): the cross
  test sees both agree.
- `config.frame` of `verify` is `{route, first_release, required}`: `baseline_parts` has no
  reader and is gone (Gates Q3). `required` is `required_checks(route, kind,
  first_release).checks`: `baseline` when `GR.required(route)` holds it, `measured` when it holds
  any other check, then the steps of `VERIFY_REQUIRED[route]`.
- `VERIFY_REQUIRED` (`FR/verify.py`), the workflow steps that are no gate check: `standard`, a
  first release, kind `maintenance`: `adversarial`, `security`, `scenarios`, `ui-review`;
  `bugfix`: `adversarial`, `security`, `scenarios`; `hotfix`: `adversarial`; `trivial`: none. It
  is in step with `GR.reviews`: `security`, `ui-review` and `scenarios` are in `checks` exactly
  when `security`, `ui` and `scenarios` are in `GR.reviews(route)`; no name of it is in
  `GR.DESIGN_CHECKS`. Held by `rt::`'s D4 case and by `gate-release`'s
  `X/test_survey_build__gate_release.py` (Gates Q3).
- The rounds of the `release` perimeter reach the verdict through
  `verdicts.ROUND_SOURCES["release"]`, which is `GR.review_rounds` (Gates Q1). While that source
  gives no round the verdict is `no_result` with `problems` and `verify` stays open, `ok` false
  (`vd::unmeasured`).
- At the `release` close, beside `cycle_close`: the evidence subjects `<cycle>` and
  `<cycle>.<check>`, for each check of `GR.DESIGN_CHECKS`, are dropped (Gates Q4).
- `WT.target_of(root, config, cycle: dict) -> tuple[str, str]` (`survey-build` 3.5) is what
  `gate-release` reads for the head of a cycle (Gates Q2).
- Cross tests: `X/test_gate_release__survey_build.py` (`survey-build`): a real release record,
  the real `checkpoint verify`: `proven` in the closure, the packet's lines.
  `X/test_survey_build__gate_release.py` (`gate-release`): Q2 and Q3.

**P3. The merge decision, descoping, the run's cycle** (`delivery-governed` and `survey-build`).
- `delivery-governed` 3.2: a wait leaves in the story closure's `delivery`, by one
  `closure_update`: `state` `awaiting_merge`; `needs_person` (`configured`, `protected_path` or
  `dependency`); `detail`; `run`; `at`; `head`; `patch_id` (or `""`); `dependencies`; `pr`.
- (a) The checkpoint opens `merge.<story>` through `FR.packet.open_unit_decision(root, cycle=,
  kind="merge", unit=<story>, detail=<delivery.detail>, run=, digest=<delivery.patch_id>,
  dependencies=<delivery.dependencies>, ref=<delivery.pr>)`. The states (`survey-build` 5.2,
  `mg::states`): the last `delivery.state` is `awaiting_merge` and there is no `merge.<s>`: opened;
  open: the run is `needs_human`; approved after `delivery.at`: nothing, the next `survey story`
  delivers; `awaiting_merge` again with a later `at` (another patch): opened again with the new
  digest; rejected: descoped; the closure holds `descoped`: nothing. An empty `patch_id` is passed
  as it is: delivery answers no bound need from it, so the decision is opened again after each
  wait and its packet quotes `detail`.
- (b) `vsdd.delivery.governed.close_pull(root, cycle, story) -> {ok, state, pr, error}`, never
  raising: `closed`, `none`, `already` with `ok` true; `kept`, `failed` with `ok` false; its proofs
  are `delivery-governed` 5.3's. `survey-build`'s `descope` calls it first; `ok` false keeps the
  story (`state` `kept`, the `error` in `notes`) and the next survey repeats.
- (c) `runs.run_set(project, run_id, *, agents=None, amendment=None, request=None, cycle=None)`
  is `delivery-governed`'s hunk in `S/runs.py`, as Gates Q9 gives it; `survey-build` names no hunk
  there. Because `story new-fix --maintain` may move a standing run into a maintenance cycle,
  every checkpoint of `survey-build` reads the cycle from the run record
  (`runs.run_read(root, run)["cycle"]`), not the one its survey picked.
- (d) Not built in wave 3: `maintain`'s one batched decision (section 4). In a `maintain` run each
  waiting story gets its own `merge.<s>`; an approval records the dependencies it names, which
  delivery reads from every `merge` record, so a dependency approved once is not asked for twice.
- (e) `survey-build` makes the local `hotfix/<v>` (`WT.target_of`) and pushes nothing. In `pr`
  mode the branch reaches the remote by a person's push (`delivery-governed` D7, G-T; Gates Q12),
  until the user answers that plan's question 1. The `feature` survey that opens a hotfix cycle
  in `pr` mode adds G-T's remedy as a line of `config.notes`: "`hotfix/<v>` is not on <remote>: a
  person pushes it once (git push <remote> hotfix/<v>), then run the story again" (`hf::open`).
- Cross tests: `X/test_delivery_governed__survey_build.py` (`survey-build`): a real wait, the real
  checkpoint, `merge.<s>` with the digest; a `reject`, the real survey, `close_pull`, the story
  descoped. `X/test_survey_build__delivery_governed.py` (`delivery-governed`, its N7).

**P4. The adoption conflict** (`survey-build`; `delivery-governed` 3.7 stands). A conflict is the
story closure's top-level key `adoption`: `{kind: "conflict", detail: <M7's text>, at}`, written by
`admit_units` through `closure_update` under the parent's lock, and emptied (`{}`) once
`adoption.decide` answers anything else. `delivery` is never written for it: beside admission's
`base`, `branch`, `run` and `at`, delivery alone writes `delivery`, and no `refused` with
`needs_person` survives. `story_unit.build` answers `blocked = {kind: "conflict", decision: "",
open: True}` when `adoption.kind` is `conflict` and no decision blocks. The packet row `conflict`
(`FR/row_packets.py`) adds the line `Adoption: <detail>`, scrubbed and clipped as `packets` does,
to a `blocked` packet of the story; if the built `stuck` packet does not run `FR`'s packet table,
the line is a hunk in `S/packets.py::_stuck_extra`, returned at the cut.

**P5. The flag items and the other perimeters** (`flags-story`; `survey-build`). The store-reading
call of `verdicts._rebuild` passes `extra=` only for the `story` perimeter, a subject that is a
story id; for `spec`, `plan`, `wave` and `release` it passes `None`. `item::other_perimeters`:
with flags on, a wave verdict and a spec verdict rebuild exactly as with flags off.
`survey-build`'s `vd::close` runs with flags on too, once `flags-story` is below it.

**P6. One home for the flag primitives** (`flags-story` provides; `flags-plan`, cut After it).
In `SCK`: `criteria_texts(body) -> dict[str, str]` (a criterion runs from its heading to the next,
outside code fences; a heading line is one `story_unit.acs` gives an id for);
`names_flag_off(text) -> bool`, `"flag off" in text.casefold()`, as both tables say ("compared
without case"); `reads` and `bypasses(tree, config, *, added=None, repo="", rev="") ->
Found(items, problems)`. A read is keyed or unkeyed; a bypass is a bypass pattern's match in a
`source` file no `interface` glob fits; the marker excuses a bypass only among a story's added
lines, so a whole tree (`added=None`) has no marked line. A `rev` that is not empty is handed to
`SC.scan(rev=)`: `flags-plan` adds that keyword and is the one caller that passes it.
`flags-plan` builds no reader and no counter: F-REQUIRE's criterion clause is
`names_flag_off(criteria_texts(body)[id])`; D6's `keyed` and `unkeyed` are the items of
`SCK.reads(tree, config, rev=head)`, `bypasses` the count of `SCK.bypasses(...)`'s; `problems` not
empty is `unmeasured`. The tie is in `flags-plan`'s q2: over 200 generated story bodies the
criterion clause of F-REQUIRE and s4 answer alike.

**P7. `metrics.flags`: two shapes, one table, bounded evidence** (`flags-plan`, `flags-story`).
- The header of `SP/tables/flag-checks.toml` (`flags-plan` edits it) gains this table:

| Gate | Built by | Keys in the gate result | Written |
|---|---|---|---|
| `spec`, `plan` | `PC._metrics` | `state`, `ran`, `head`, `counts`, `would_require`, `exempt`, `permanent`, `unmeasured`, `more` | on every path, flags off included |
| `red`, `green` | `SCK.evidence()` | `settings`, `key`, `change`, `states`, `moved`, `back`, `missing`, `not_a_flag` (each with `<name>_n`), `withdraw`, `reads`, `on_suite`, `unmeasured`; the green result also `review_items` | while flags are on; absent otherwise |

- The evidence record has one cap for the whole record, `gate_evidence.EVIDENCE_CAP`, 8,000
  bytes, so it holds counts and ids only; the gate result keeps the lists whole.
  `PC.evidence_form(metrics)`: `state`, `ran`, `head` and `counts` as they are; of
  `would_require`, `exempt` and `permanent` the first `SCK.LIST_MAX` (8) ids, a story id or a flag
  key and no text, each beside `<name>_n`, its total; of `unmeasured` the first 8 lines, each cut
  at `SCK.NAME_MAX` (100), with `unmeasured_n`; no `more`. `c1` writes the record at the maxima (40
  entries a list, texts of 200 characters) and sees it written.
  `SCK.stamp` keeps `metrics.flags` in a red or green record under `SCK.EVIDENCE_BYTES`, 1,200
  compact bytes: it drops entries of `unmeasured`, then of `not_a_flag`, `missing`, `back` and
  `moved`, the last entry first, and keeps every `_n`. `red::bounds`: the largest red record the
  base accepts, less 1,200 bytes, is written with the flag evidence at its maxima; a larger one
  meets the base's `over_cap`.
- `flags-story`, the wave's one editor of `evidence-record`, declares `metrics` (object: "`flags`:
  the flag checks' evidence: spec and plan always, red and green while flags are on").
  `flags-plan`'s FP-4 is withdrawn and it edits no schema.

**P8. The status object: a budget for each section's key** (`team-sync`, `flags-plan`).
`status`'s `_fit` shortens `stories`, `problems` and `decisions` only, so each section bounds the
compact JSON of its own key. `status_team.SYNC_BYTES = 1500`: `error` is cut at 200 characters;
then, while over, the longest of `unpublished`, `unknown`, `aside`, `settled` loses its last entry
and its `<name>_more` rises. `status_flags.FLAGS_BYTES = 1500`: each `reason` is cut at 80
characters; then, while over, `stories` loses its last entry (`stories_more` rises), then the
lists of `fill` lose theirs, each beside a `<name>_more`. Each unit tests its own key at the
maxima (`rp:*`; s2). The cross test `X/test_team_sync__flags_plan.py` is `flags-plan`'s, the later
of the two: a project whose core object is at `_fit`'s floor, a clone record at the maxima of
`sync` and a flag state at the maxima of `flags`; `bin/vsdd status --json` prints an object under
8,192 bytes that holds both keys. Neither unit edits `status.schema.json`: the design schema
(`rewrite/spec/schemas/status.schema.json`) has no `additionalProperties`, so a section's key
validates undeclared. If the built schema is closed, that is returned at the cut and `team-sync`
adds both `sync` and `flags` as optional properties, one editor a wave.

**P9. Stages the tool judges, the frame keys, the `maintain` close** (`survey-build` provides;
`wf-spec`, `wf-plan`, `wf-ingest`, `gate-sweep`).
- (a) In every frame, `survey-plan`'s six and `survey-build`'s five, through
  `FR/row_stages.py` (`FR.Row("survey", "done", "stages", fn)`) and the checkpoint row
  `review_verdict` (after `assess`). A gated stage (`checks` of `spec` and `feature`, `schedule` of
  `plan`, `coverage` of `ingest`) is in `done`, and counts for the close, when its gate, measured
  now, passes, with or without a step record: a clerk's relay stores none. `schedule` also needs
  `waves` in the plan closure. `review` is in `done`, and counts for the close, by the tool's
  verdict and never by a step named `review`: `verdicts.verdict(root, <the unit's subject>,
  workflow=<frame>)`, and for the `spec` frame also the verdict of the subject `scenarios`; both
  must close. For `spec`, `done` also holds the names in `data.covers` of each final `done`
  record named `intake`, `-retry<n>` cut (Workflows S1d).
- `unit_outcome.verdict_closes(verdict, perimeter) -> bool` is the one rule
  (`SP/topics/convergence.md`):

| Perimeter (frames) | `converged` | `blocked`, reason `cap` | Another `blocked` | No counted pass, `no_result` |
|---|---|---|---|---|
| `spec` (`spec`, `ingest`, a `standard` or amended `feature`) | closes | closes: no arbiter rules at the specification, and the packet's `review` section lists the open findings with both positions | holds; opens `<kind>.<unit>` by `VERDICT_ROWS` | holds; `ok` false with `problems` |
| `plan`, `story`, `wave` | closes | holds; opens `finding.<unit>` (`finding.plan`) | holds; opens `<kind>.<unit>` | holds |
| `release` (`verify`) | closes | closes, as `survey-build` 3.2 has it ("a counted verdict at the commit of `ref`"): decision `release` is the stop, and its packet says the loop did not converge and lists what is open (`SP/workflows/verify.md`, "Ends") | the same | holds |

  "Holds" is a line in `ctx.hold` (P15): the checkpoint ends `blocked` when it opened a decision,
  else `partial`. The `story` row is the built behaviour of `unit_outcome._decision`. Path A of
  every frame with a perimeter prints `rounds_used` and `waived` from that verdict.
- (b) `config.frame` keys added by rows. `items`, for frames at the perimeters `spec` and `plan`:
  the loop-1 items the unit's verdict will ask for, `verdicts.items(root, workflow, subject) ->
  list[str] | None`, the public name of `verdicts-rest`'s join over `ITEM_SOURCES` (R8), a hunk in
  `S/verdicts.py` if that unit built the join private and never a second join; `None` gives `[]`
  and a line in `config.notes`. For `spec`: `ui`, the boolean `project.ui` of the configuration;
  `scenario_rounds_used`, `verdicts.rounds_used(root, "scenarios", workflow="spec")`.
- (c) The `maintain` close (`gate-sweep` GS-1), as Gates Q6 gives it. `GS.sweep_data(project,
  run) -> list[dict]` (it raises `StoreRefused("unsafe_id")` and `StoreCorrupt`) and
  `GS.drop_run(project, run) -> None`. The frame closes when the run holds a done record valid as
  `sweep-data` or `sweep_data` is not empty. (1) `closure(c, "maintain")["report"]` takes the
  findings and `fixable` of `sweep_data(root, run)` beside the step records', and says "the
  dependency audit was not measured" when no entry is `audit`. (2) A finding of the triage step's
  record of severity `critical` whose key no `fixable` list holds opens `finding.maintain`. (3)
  After the report is written, `drop_run(root, run)`. `StoreCorrupt`: `ok` false and nothing
  closed. `fr::sweeps`; cross test `X/test_gate_sweep__survey_build.py` (`survey-build`).
- (d) What this meets, with the consumer's cross test: Workflows S1a and S1b (`wf-plan` N1, N2,
  N4; `X/test_survey_build__wf_plan.py`), S1c and S1d (`wf-spec` N2 to N5;
  `X/test_survey_build__wf_spec.py`), S1e but for the packet rows (`wf-ingest` N2;
  `X/test_survey_build__wf_ingest.py`); `unit_tree` (`survey-build` 3.5) for all three. Not met:
  S1f, S2's `spike_findings` and `wf-ingest` N4 (section 4).

**P10. F-ITEMS in `WF/story.js`** (`story-rest` provides, by Workflows S4; `flags-story`).
`story-rest` writes the statements: `flagItems` starts as `u.review_items` when that is an array
and becomes `g.metrics.flags.review_items` of each passing green entry `takeGreen` returns; each
pass's prompt names `items` and `flagItems`; a `flagItems` entry is covered only when a review
record of the pass marks it `checked`; with them the scenario `sr::flag items` and a sentence in
`SP/workflows/story.md`. `flags-story` takes no hunk in `WF/story.js`, needs no After on
`story-rest`, and writes the cross test `X/test_flags_story__story_rest.py`, not run: a real
green result into the node harness; `checked` converges, `not_checkable` does not. Until
`story-rest` is on the trunk, with flags on, a story behind a flag does not converge and `story
deliver` refuses "no converged review verdict" (`item::refused_meanwhile`).

**P11. A descoped story** (`flags-plan`, `flags-story`, `survey-build`). One predicate, at the
base: `story_unit.unit_decisions(root, cycle, story)["blocking"]` is not `None` and its `status`
is `rejected`. `survey story` refuses on that reading (M6), and `survey-build`'s `descope` acts on
it and then records `descoped: <decision>` in the closure; once `survey-build` adds `merge` to
`UNIT_DECISION_KINDS`, a rejected `merge.<s>` counts too. `flags-plan` D8: the judged stories are
neither `dropped`, delivered (`decisions.story_done`) nor descoped (a case of q2). `flags-story`
D8: a descoped story is not delivered, so a flag with one behind it is unfinished and stays at
its default (`env::wave`, case F).

**P12. F-FILL: the lock, and a refusal that is heard** (`flags-plan`). `step(ctx)` of
`FR/row_flags_fill.py` calls `fill(ctx.root)` only when an entry of
`locks.lock_entries(ctx.root)` has `run` equal to `ctx.run_id`: the run holds the lock. A
`discover` run, a `spike` run and a report-only `maintain` run hold none, and for them the row
does nothing. A `refused` answer is heard in four places. Its `error` is a line of
`config.notes`, by the way `survey-plan`'s `settle` step puts T21's refusals there (read at the
cut). `fill` writes `refused: {at, error}` into `local/flags.json`, but not when the refusal is
the busy lock; the next fill that is not refused writes `refused: null`. `status_flags` reports
the problem `flags_fill_refused` with the error as text and, as `fix`, M5's remedy when the error
is M5's, else "start the workflow again: its survey fills first". `PC.plan` answers `unmeasured`,
"the last fill was refused: <error>", while the memory holds `refused`, so the plan gate never
passes on a table the survey could not write (q3). f5 covers the row and the four places.

**P13. Spike worktrees, evaluations, repair ids** (`survey-build`; `status`, `spike-bounds`,
`spike-walled`). A spike worktree has one remover, `status`'s `spike_worktrees` repair, under
that unit's proof. `survey-build` removes none: its checkpoint row `spike_prune` calls the
repair, `WT` gains no `remove_spike`, and its `REPAIRS` are `dead_runs` and `descoped_worktrees`.
Its hunk in the repair, in the file as `status` built it: the retention clause "`recorded` plus
`spikes.retain_days` is past" gains "or the entry's asker is a step of a story
(`spikes.unit_of(asker)` is `story/<id>`) and `decisions.story_done(<id>)`"
(`sp::asker_delivered`). The sentence for `SP/topics/worktrees.md`, and as SB-F2 for
`config/spikes.md` and `topics/named-spikes.md`: "a spike worktree is removed once its entry is
recorded and `spikes.retain_days` have passed, or its asking story is delivered; never while the
entry is open; one with changes is kept and listed; the branch is kept". The checkpoint row
`evaluation` reads its file by the `path` `evaluation_write` returns and walks no directory under
`holdout/evaluations/`. Repair ids use underscores: `team_sync`, `team_aside`, `dead_runs`,
`descoped_worktrees`.

**P14. `st::same_as_base`** (`survey-build`). For `survey story` and `checkpoint story` at every
step of the story-ready project, the test compares the keys the base prints, with the values
typed in the test. A key another unit adds (`review_items`, a line of `config.notes`) is not
compared, and the project has team use off and no `[flags]`, so the rows `team_sync` and
`flags_fill` change nothing.

**P15. Two additions to `FR/__init__.py`** (`survey-build`). `Frame.steps` is keyed by `(table,
step)`: `("survey", "flush")` and `("checkpoint", "flush")` are two keys. `Ctx.hold: list[str]`,
empty by default: a row appends a reason, and the `closure` step closes nothing while the list is
not empty; the unit stays open and the reasons join the result's `error`. `vd::hold`: a row that
appends to `ctx.hold` keeps open a unit whose close rule holds.

## 3. Files two units change: who is first, and the hunks for `paths.txt`

Inside the group. "First" lands first; the second replays onto it, and no statement has two
editors.

| File | First | Second |
|---|---|---|
| `S/survey.py` | `prelude` (Workflows S7): `_empty` | `survey-build`, its owner: everything below `survey-plan`'s `FRAMES` branch goes; `_empty` and `_empty_config()` stay. `team-sync` and `flags-plan` name no hunk |
| `S/story_unit.py` | `flags-story`: one statement, `unit["review_items"] = _flag_items(...)`, directly before `_validate(unit)` in `build`, and the new `_flag_items` | `survey-build`, its owner: `UNIT_DECISION_KINDS`; the cells `deferred`, `open_pr` and `blocked` of `build`'s literal; nothing between the literal and `_validate(unit)` |
| `G/jobs.py` | `team-sync`: `JobSpec.self_collect`, branches in `_spawn_worker` and `worker_main` | `flags-story`: one call in `command_env`, before `return env` |
| `S/gitrun.py` | `team-sync`, its owner: the `subprocess.run` call of `git()`, the network form, `NETWORK_COMMANDS`, `subcommand` | `flags-plan`: `cat_file_batch(cwd)` appended, its environment from the helper behind `flags-core`'s `git_bytes`; no statement of `git()` |
| `S/catalogue.py` | Either: `survey-build`, one row in `_status_rows`; `flags-plan`, the keyword `tidy` of `stamp` | |
| `S/verdicts.py` | Either: `flags-story`, the keyword `extra` and the store-reading call; `survey-build`, the public name `items`, if `verdicts-rest` built none | |
| `S/status_report.py` | Additive: one `Section` each of `team-sync`, `flags-plan`, `survey-build` | |
| `V/flags/story_checks.py`, `V/flags/scanner.py` | `flags-story` writes the first and passes `rev` on | `flags-plan`, cut After it, reads the first and adds `rev` to `scan` in the second |
| `P/schemas/` | `flags-story`: `story-unit` (`review_items`), `evidence-record` (`metrics`), `implement-data` (a description). `team-sync`: `clone` (`newer_plugin`) | Nobody: `status` is not edited |
| `SP/tables/flag-checks.toml` | `flags-plan`: the header and its rows | `flags-story` edits `flag-story-checks.toml` only |

Hunks of this group in files it does not own, each asked for `paths.txt`: `survey-build`:
`S/catalogue.py::_status_rows`, `S/verdicts.py` (`items`), the `spike_worktrees` repair of
`status`, `FR/__init__.py`, `FR/feature.py`, `FR/routes.py`, `FR/packet.py`, `S/cmd_survey.py`,
and the story-path statements of `S/{preconditions,route,unit_outcome}.py` its section 2 lists. `team-sync`: `G/jobs.py`, `S/clone.py`,
`V/policy/walls.toml` (`"sync"` in `[callers].author`), `U/test_policy.py` (`expected["author"]`),
`next/.github/workflows/ci.yml` (the job `git-floor`), `doctor`'s `CHECKS`. `flags-plan`:
`G/gate_spec.py`, `G/planlib.py`, `G/gate_plan.py`, `V/flags/scanner.py`, `S/gitrun.py`,
`S/catalogue.py::stamp`, `S/artifacts.py` (`headings`), `V/config.py::leaf`. `flags-story`:
`G/gatelib.py`, `G/jobs.py::command_env`, `G/env.py::_launch_locked`, `R/secrets.py`,
`S/verdicts.py`, `S/story_unit.py::build`.

Across groups, for the close to order in `paths.txt`, and for `U/test_policy.py` to name the
places in `wave-3/ORDER.md`:

| File | This group | The other unit |
|---|---|---|
| `R/secrets.py` | `flags-story`: the body of `named_secret_variables`; `_flag_key(ctx)`, called first in the `Bash` path of `check` | `rules-bash` rewrites the segment loop to `shell.walk` and is first (WG3-rules-10): `flags-story` is second, After it, `check` read again at the cut; or two anchors, as the close writes |
| `G/gate_spec.py` | `flags-plan`: the row in `CHECKS`, `--only flags`, the statement for `metrics["flags"]` | `wf-spec`: `metrics.items` in `measure` (Workflows S5): other statements, either order |
| `V/config.py` | `flags-plan`: a fifth form in `leaf` | `prelude` (H7), `origin-verdict` (`_LOCKED_HOOK_RULES`, D7): three functions, any order, each a named hunk and not a row |
| `S/artifacts.py` | `flags-plan`: the line `headings = _headings` | `spike-walled`: another statement |
| `S/runs.py` | Nobody of the group | `delivery-governed`: `run_set`'s keyword `cycle` (Gates Q9) |
| `V/policy/walls.toml`, `U/test_policy.py` | `team-sync`: `"sync"` in `[callers].author`; `expected["author"]` | `spike-walled`, `gate-sweep` |
| `next/.github/workflows/ci.yml` | `team-sync`: the job `git-floor`, below the marker, first (Gates Q14) | `team-harness`, cut After `team-sync` |

The order of the group: `flags-story` before `flags-plan` (P6). `survey-build`, `team-sync` and
`flags-story` can be built at the same time; `survey-build` is second in `S/story_unit.py` and
`flags-story` second in `G/jobs.py`, each a replay. From outside the group: `survey-build` after
`prelude` in `S/survey.py`; `flags-story` after `rules-bash` in `R/secrets.py`.

## 4. For the planning close

**Rows for `wave-3/ORDER.md` 6**, each a promise with its cross test: P1, P2, P3, P9 (three
workflow units and `gate-sweep`), P10; and the order `flags-plan` After `flags-story`.

**Against the other groups' resolutions.** What Gates 4.2 carries to `survey-build` is written
into its plan: the digest (1; 3.2), `close_pull` (2; 3.3, 5.2, 5.3), the `maintain` row of Q6 (3;
3.2, P9 c), `required_checks` in step with `GR` and no `baseline_parts` (4; 3.1, 3.7, D4), the
hotfix remedy and the 1.3 row (5; D3, 1.3), the cycle read from the run record (6; 3.1), the
evidence of a cycle dropped at its close (7; 3.2). Where the two sides still differ, or a plan
of another group must say something this file cannot write:
1. `gate-release` (Gates): Gates section 3 has `X/test_gate_release__survey_build.py` hold
   "`review_rounds(project, "")`, `proven`". `survey-build` reads `proven` from `standing` at the
   commit of `ref`, as `REVIEW-state.md` asks, and the test sees that it equals the last passed
   round's (P2). Nothing changes in `gate-release`.
2. `delivery-governed` (Gates): its sentence on `maintain`'s one `merge` decision (3.2) has no
   builder in wave 3. G4B-4 need not cover the adoption conflict: P4 quotes it.
3. `story-rest` (Workflows S2): `spike_findings` is not provided, so S3, D7 and the rows marked
   N1 are struck, as its plan provides for. If the close lists S2 with a unit that fills the key,
   `flags-story`'s hunk in `story-unit.schema.json` gains the optional property in the words of
   Workflows S2: one line, and the one editor stays.
4. `wf-ingest` (Workflows S1e): the packet rows of WI-1 are not provided. `wf-spike-discover`
   (S1f): not provided; its meanwhile stands.
5. `prelude` (Workflows S7): it is first in `S/survey.py`. If it lands after `survey-build`, its
   H6 and H8 change values that `st::same_as_base` types for the refused paths, and it returns
   that edit at its cut (P14).
6. `rules-bash` (WG3-rules-10): `flags-story` takes the second place in `R/secrets.py`.
7. `status` and `verdicts-rest` (wave 2): one clause in the `spike_worktrees` repair (P13); the
   public `verdicts.items` (P9 b).

**Handed on; the close names a taker for each.**
- `maintain`'s one batched `merge` decision (`SP/tables/decision-kinds.toml`, kind `merge`).
  Proposed: the unit of wave 4 that builds `maintain.js`, with a hunk in `FR/maintain.py`. The
  open point is what `reject` of the batch does: `close_pull` closes only for a story whose own
  `<kind>.<story>` decision is rejected.
- `spike_findings` in the story unit (`P3OPS-14`, part 5; `story-rest` N1). The open point: no
  table says which agent rows a story dispatches, so the survey cannot prove with
  `spikes.covers` that a finding may reach every step. Meanwhile the asking step asks again and
  the ledger's cache answers under `covers`.
- The ingest packet's rows (`wf-ingest` WI-1, S4): `close-out`.
- Workflows S1f: a `discover` scan that closes with decision `ideas` and a `spike` checkpoint
  that answers `ok` true, neither with a step record (`wf-spike-discover` WSD-4). It was not in
  `REVIEW-state.md` and is not in `survey-build`'s plan; the rule of P9 (a) would take it as one
  more row.
- Old spike admission files (`spike-bounds` SB-5, second half). `survey-build` no longer deletes
  them: the store's owner should, with a remover of its own; until then nothing is deleted.
- The write side of `WR-init-detect-F1-1` (section 5): S2a.

**Questions for a person or a probe**, none new: `survey-build` questions 1 and 2 (a closed
spike's branch; a hotfix's version); `delivery-governed` question 1 (may the tool push
`hotfix/<version>`); the probes of `team-sync` (git 2.34.1 and sshd in `ubuntu:22.04`),
`flags-plan` (a shell start-up variable in a hook process) and `flags-story` (whether a step
returns the gate's `metrics` whole).

## 5. The write side of `WR-init-detect-F1-1`, handed to S2a (TS-5)

`team-sync` makes `gitrun.git` decode git's output with `errors="surrogateescape"`, so a path
that is not UTF-8 travels on as a string with lone surrogates. `store._encoded` (trunk
`S/store.py:202`) ends both branches with `.encode("utf-8")`, which raises `UnicodeEncodeError`
on such a string; the error is no `StoreError` and nothing catches it. Any record that lists such
a path then fails at its write. `team-sync` escapes names in its own clone record only.

The hunk: both calls become `.encode("utf-8", "backslashreplace")`. The fact, run in a directory
made with `mktemp -d`, Python 3.11.7: for `name = b"caf\xe9.txt".decode("utf-8",
"surrogateescape")`, `json.dumps({"path": name}, separators=(",", ":"), ensure_ascii=False)`
raises on `.encode("utf-8")` ("surrogates not allowed"); with `"backslashreplace"` it gives
`b'{"path":"caf\\udce9.txt"}'`, which is valid UTF-8 and which `json.loads` reads back to the
same string, so that `os.fsencode` of it is `b'caf\xe9.txt'`; a string without a lone surrogate
encodes to the same bytes as before. The test: a closure that lists such a name is written by
`write_record` and read back equal; `U/test_state_store.py` holds the rest. The catches of
`UnicodeDecodeError` in `detection.py` are dead once `team-sync` lands. The close may instead
give the hunk to `team-sync` as a fifth story-path statement; it was left out of that plan for
its size alone.
