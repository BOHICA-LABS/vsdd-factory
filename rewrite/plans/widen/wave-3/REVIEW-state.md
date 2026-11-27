# Seam review of wave 3, group State

Units: `survey-build`, `team-sync`, `flags-plan`, `flags-story`. Read in full: the four plans in
`wave-3/`, with `../SHARED-FILES.md`, `../ORDER.md` sections 1 to 6, and `wave-3/ORDER.md` (its
planning-groups row for State). `wave-3/paths.txt` is not written yet, so "inside another unit's lines"
is judged against the Owns column of `../ORDER.md` section 4. Read beside them, for the seams across
groups: `wave-3/{delivery-governed,gate-release,gate-sweep,story-rest,prelude,rules-bash,spike-walled,
wf-spec,wf-plan,wf-ingest}.md`, and of wave 2 `survey-plan.md` 3.1 to 3.6, `status.md` 3.1 to 3.3 and
5.3, `team-core.md` 3.5, `baseline.md` 3.2 and 3.6, `gate-plan.md` 3.1, and `ORDER.md` sections 6 and 9.
The code is trunk `8e1bbf81`. Opened there: `S/{survey,story_unit,admission,gitrun,commits,catalogue,
decisions,gate_evidence,spikes,store,worktrees,verdicts}.py`, `G/{gatelib,jobs,env}.py`,
`V/schema.py`, `C/dispatch.py`, the shipped schemas `story-unit`, `evidence-record`, `gate-result`,
`implement-data`, `closure-record`, and the design schemas under `rewrite/spec/schemas/`. Findings
entries were read in `rewrite/findings/ledger.json`. Paths are abbreviated as in `../ORDER.md`.

## Verdict

The four plans fit together once the close settles eleven seams; none is a blocker, because every
mismatch is named in at least one of the plans or has a one-place fix. Four of the majors are inside
the group:

1. `team-sync` adds its opening sync as a branch in the story body of `S/survey.py`, and `survey-build`
   deletes that body (WG3-state-1).
2. `flags-story` hands its F-ITEMS hook to `verdicts` for every perimeter, so with flags on no wave,
   verify, spec or plan verdict can be measured. As a result none of `survey-build`'s closes can happen
   (WG3-state-5).
3. `flags-plan` and `flags-story` each build a reader of criterion text and a counter of flag reads and
   bypasses, and they disagree on case (WG3-state-6).
4. `team-sync` and `flags-plan` each add a key to the status object that `status`'s `_fit` cannot
   shorten, and neither has a byte budget (WG3-state-9).

Four majors are on the seam with other groups, where `survey-build` is the provider:

- `gate-release` provides no `review_rounds` (WG3-state-2).
- `delivery-governed`'s merge decision needs a digest and its own pull-request closer (WG3-state-3).
- The conflict unit is encoded in a delivery state that `delivery-governed` retires (WG3-state-4).
- The Workflows group asks `survey-build` for about a dozen things it does not plan (WG3-state-10).

`flags-plan` also has two majors of its own:

- Its `metrics.flags` cannot fit the evidence record's 8,000-byte cap (WG3-state-7).
- Its F-FILL refuses in silence and writes a person's file in frames that take no lock
  (WG3-state-8).

`flags-story` needs `story-rest` to carry its review items, and `story-rest` does not plan it
(WG3-state-11).

## Findings

### Majors

**WG3-state-1 (major; `survey-build`, `team-sync`). Two plans place opposite instructions on one
statement of `S/survey.py`.**
`team-sync` section 2 adds, after `output["next"] = _route_next(root)` (trunk `S/survey.py:85`), the
branch `if marker is not None: refusal = sync.opening(root)`. That line lies in the story-only body
below `if workflow != _BUILT_WORKFLOW` (line 29). `survey-build` section 2 deletes the whole body: "All
below `SV`'s `FRAMES` branch goes (`story` is a frame)". Each plan makes its hunk conditional on the
other ("If it puts the story survey into that table, the branch in `S/survey.py` is not added";
"if either plan names such a hunk it is second and cut After survey-build"). Neither builder can know
which case holds, and `wave-3/ORDER.md` 1 rule 2 forbids two units changing one statement.
`team-sync`'s `sv:*` tests run `story` through that branch.

*Resolution.* The close decides now that the story becomes a frame (`survey-build` D1).
- `team-sync` names no hunk in `S/survey.py`. Its row `FR/row_team_sync.py` (after `marker`) is its
  only survey change, and it reaches `story` once `survey-build` is on the trunk.
- The `story` leg of `sv:*` moves into `X/test_survey_build__team_sync.py`. The `spec` leg stays in
  `sv:*`.
- If the close also wants M-CLAIMS to refuse `survey story` on a team before `survey-build` lands, it
  cuts `team-sync` After `survey-build` instead. Without that, a team clone can start a story run
  without a fetch until then. That was already true after `team-core`.

Write this in `wave-3/ORDER.md` and `paths.txt`.

**WG3-state-2 (major; `survey-build`, `gate-release`). The verify close needs a function that
`gate-release` does not provide, and the table of required checks is typed twice.**
`survey-build` section 4 returns this need of `gate-release`: `gate_release.review_rounds(project, "")`,
whose rounds carry `proven: list[str]`. From those rounds `survey-build` writes the verify closure's
`proven` (`decisions.PROVEN_KEY` = `"proven"`, read by `proven_properties`), and its status row
`proven` reads them. `gate-release` 3.5 provides
`GR.standing(project, cycle, *, head="") -> {ok, ..., required, checks, out_of_date, complete,
proven: [ids], flaky}` and `GR.required(route)`, and names `survey-build` as their consumer. It has
no rounds and no `review_rounds`. As planned, `proven` is never written, which `survey-build` 5.1 calls
"not written, the packet says so", and status `proven` never shows.

Separately, `survey-build` D4 builds `VERIFY_REQUIRED` with its own route table. It types trivial's
baseline parts `suite`, `traceability`. `gate-release` `GR.ROUTES` types the same rows and is the gate's
home. `survey-build` says "gate-release and wf-verify may import it", but `gate-release` does not.

*Resolution.* `survey-build`'s verify checkpoint calls `GR.standing(root, cycle, head=<commit of
ref>)`:
- `proven` (each id an existing `verification-property` entry) goes to the closure.
- `complete` and `out_of_date` go to the release packet, which says what is not standing. The spec
  `workflows/verify.md`, "Ends", has the packet list what is open.

`config.frame.baseline_parts` and the gate part of `required` come from `GR.ROUTES` and
`GR.required(route)`. `VERIFY_REQUIRED` keeps only the workflow steps that are no gate check
(`adversarial`, `security`, `scenarios`, `ui-review`), with a tie test. The close records `standing`
as the promise in `wave-3/ORDER.md` 6. `X/test_gate_release__survey_build.py` goes through
`standing`.

**WG3-state-3 (major; `survey-build`, `delivery-governed`). The merge decision and descoping differ
from what governed delivery reads.**
`delivery-governed` 3.2 is the promise `../ORDER.md` 6 names for `survey-build`. It differs from
`survey-build` 3.2 and 5.3 in five places:
- (a) **The digest.** The checkpoint must open `decision_open(..., kind="merge", subject=<story>,
  digest=delivery.patch_id, dependencies=delivery.dependencies)`. Delivery answers a bound need only
  by `merge.<story>` stored `approved` *whose digest is the story's patch id now* (D1). `survey-build`
  opens `merge.<s>` with "`pr`, `needs_person`, `detail`, `dependencies`" and no digest
  (`open_unit_decision` takes `digest=""` by default, survey-plan 3.5). Every approval would then
  read "merge.<story> was approved for another patch". The delivery waits again, and the checkpoint
  opens the decision again: a person is asked without end.
- (b) **Closing the pull request.** `delivery-governed` provides `close_pull(root, cycle, story) ->
  {ok, state, pr, error}` with its own proofs (its 5.3) "to survey-build". `survey-build` 5.3 closes
  the pull request itself through `host.close`, with a second set of proofs. That gives two closers
  for one destructive act.
- (c) **The run's cycle.** `delivery-governed` N8 asks of `survey-build` for
  `runs.run_set(project, run, *, cycle=<id>)`, so that `story new-fix --maintain` can move a
  standing run to the maintenance cycle. `survey-build` does not provide it, and `S/runs.py` is in no
  wave-3 unit's Owns. `delivery-governed`'s ordinary use row 6 refuses meanwhile.
- (d) **The batched maintain decision.** `maintain`'s one batched `merge` decision
  (`SP/tables/decision-kinds.toml`: "In maintain, dependency changes are batched into one decision
  per run"; `delivery-governed` 1.3 and 3.2) is handed to `survey-build`. Its `maintain` frame does
  not plan it.
- (e) **The hotfix branch.** `survey-build`'s same-wave need says `delivery-governed` "publishes
  `hotfix/<version>`". `delivery-governed` D7 says the tool never pushes a target branch (G-T: a
  person pushes it), and its open question 1 asks the user.

*Resolution.*
- (a) `survey-build` passes `digest=delivery.patch_id`, and `mg::merge` asserts it.
  `X/test_survey_build__delivery_governed.py` (delivery-governed's) already covers it.
- (b) `survey-build`'s descope calls `close_pull` and keeps no host code of its own. Its 5.3 row for
  pull requests goes.
- (c) The close gives `run_set(..., cycle=)` an owner. `survey-build`, whose survey writes the run, is
  the natural one: a named hunk in `S/runs.py`.
- (d) `maintain` opens one `merge` decision per run with its stories' `dependencies`, or the close
  hands it on with an owner.
- (e) `survey-build` 1.3 and section 4 say that `hotfix/<v>` reaches the remote by a person's push in
  `pr` mode until the user answers.

**WG3-state-4 (major; `survey-build`, `delivery-governed`). The `conflict` unit is stored in the
delivery-state form that `delivery-governed` retires.**
`survey-build` D8 stores an adoption conflict as the closure's last `delivery.state` `refused`, with
`needs_person` `conflict` and `detail` M7, "so the built stuck packet quotes it". Against the base and
the plans, this has four problems:
- `delivery-governed` 3.7: "`refused` with `needs_person` set is gone".
- The shipped `closure-record` schema lists `needs_person` as `protected_path`, `dependency` or
  `configured`, and already has `delivery.state` `conflict`, meaning a merge conflict.
- G4B-4 moves `S/packets.py`'s quotation of `needs_person` (line 219, today only for `refused`) to
  `awaiting_merge`, so the stuck packet may stop quoting it.
- The survey becomes a second writer of `delivery.state`. Today it is written by `story deliver`;
  admission writes only `base`, `branch`, `run` and `at`.

*Resolution.* Store the adoption conflict outside `delivery`: a closure key `blocked` or `adoption`,
`{kind: "conflict", detail: M7, at}`, read by `story_unit.build`'s `blocked` and by a packet row of
`survey-build`'s own (its `row_packets.py`). Leave `delivery.state` to delivery. Tell
`delivery-governed` in `wave-3/ORDER.md` 6 that no `refused` with `needs_person` survives.

**WG3-state-5 (major; `flags-story`, `survey-build`). With flags on, every verdict that is not a story's
becomes unmeasurable.**
`flags-story` section 2 makes `_compute`, the one store-reading caller of `_rebuild` (trunk
`S/verdicts.py:522`), pass `extra=` with no condition. In every pass, `extra` calls
`review_items(project, <subject>, since=, head=)`, and 3.5 has `review_items` raise `FlagsUnmeasured`
for "no story file". A raise "makes the pass not `ok`, with a line in `problems`". `verdicts-rest` 3.3
gives `rebuild` the perimeters `spec`, `plan`, `wave` and `verify`, under subjects `""`, `scenarios`
and `W-01`, where no story file exists. `survey-build` closes `wave`, `verify` and the units of
survey-plan D8 "only with the verdict `converged`" (its `review_verdict` row). With flags on, no wave
closes and no spec or plan unit closes. The failure is loud, but it stops ordinary use.

*Resolution.* `extra` is passed only for the `story` perimeter, a subject that is a story id.
`flags-story` adds a test: with flags on, a wave verdict and a spec verdict over their records rebuild
exactly as with flags off. Name it among `flags-story`'s `item::` tests, and give
`survey-build`'s `vd::close` a flags-on case at the cut.

**WG3-state-6 (major; `flags-plan`, `flags-story`). Two homes for the criterion text, for "flag off" and
for the read and bypass counts.**
`flags-story` N2 asks that F-REQUIRE read criterion text through `story_checks.criteria_texts(body)`
and that F-CHOICE count through `story_checks.reads` and `bypasses`, "one home, in `story_checks.py`".
`flags-plan` does neither, and both plans build at once:
- F-REQUIRE reads text through `gate-plan`'s P-TEXT reader (†), or a new `PL.criterion_text(body)`.
- D6 counts `keyed`, `unkeyed` and `bypasses` itself, through `SC.scan(rev=)`.
- It lists `flags-story`'s files as "Not touched", and says "nothing needed either way".

No cross test is named. The rules already differ, so a story can pass `gate plan` and then fail `gate
red` on the same text:
- `flags-plan` folds case for `flag off` ("`Flag Off` counts"; q2's break is "compare `flag off`
  with case"). `flags-story` D4 does not say that it folds case.
- `flags-story` D4 bounds a criterion by `story_unit.acs` headings outside fences, while `flags-plan`
  uses P-TEXT's bounds.
- `flags-story` D5 lets a marked line excuse a bypass. `flags-plan`'s D6 has no marker.

*Resolution.* One function for each fact:
- `criteria_texts` (pure, tied to `acs`) and the read and bypass classification live in
  `story_checks.py`.
- `SCK.reads` and `bypasses` take the `rev` that `flags-plan` adds to `SC.scan`, so F-CHOICE counts
  the head without a checkout.
- `flags-plan` is cut After `flags-story` (a gate check cannot stand on a missing import, as at wave
  1), and drops `PL.criterion_text` and its own counter.
- Both D4s say "case-folded".
- A tie test holds F-REQUIRE's and s4's verdicts equal over generated story bodies.

If the close prefers the reverse, the primitives go in `PC` and `flags-story` is cut After
`flags-plan`. Either way, it is one home and one order.

**WG3-state-7 (major; `flags-plan`; `flags-story` minor). `metrics.flags` does not fit the evidence
record.**
`gate_evidence.evidence_write` writes every record with `cap=EVIDENCE_CAP` (8,000 bytes; trunk
`S/gate_evidence.py:36`, 152). `gate-plan` 3.1 writes the `spec` and `plan` records through it.
`flags-plan` puts all nine keys of `metrics.flags` in that record, and the lists can hold
`LIST_MAX = 40` entries with texts cut at 200 characters. `permanent` alone can reach 40 ×
`{key, permanent_because, default_because}`, about 20 KB. The write is then refused with `over_cap`.
`PL.guarded` turns that into "could not measure", so a project with many flags can never pass
`gate spec` or `gate plan`.

`flags-story` bounds its lists (8 names of 100 characters). Its roughly 4 KB still rides on a red
record that already carries `frozen`, `tests` and `criteria`, so a story behind a flag can cross the
cap where the same story without one does not. Its 5.1 accepts "the base's refusal".

*Resolution.*
- In the evidence record, `metrics.flags` holds counts and ids only, each list cut to 8 with its
  total. The full lists stay in the gate result.
- `flags-plan` c1 writes a record at the maxima and asserts it is written.
- `flags-story` `red::bounds` builds the largest red record the base accepts and adds the flag
  evidence to it.

**WG3-state-8 (major; `flags-plan`, `survey-build`). F-FILL refuses in silence, and it writes
`factory.toml` in frames that take no lock.**
- **Silence.** `FR/row_flags_fill.py`'s `step(ctx)` calls `fill(ctx.root)` and raises nothing.
  `fill`'s `refused` (FT invalid, lock busy, the proof of 5.3 failing, M5) goes nowhere: not into
  `config.notes`, not into a status problem (3.6 lists `flags_requested`, `flag_key_in_session` and
  `flag_defaults_disagree`), and `announce` records only what changed. A refusal that persists, such
  as M5's inline `approved` keys, leaves `[flags.approved]` stale for good. The plan gate then judges
  against the old state: with `enabled` missing, flags read as requested, and F-REQUIRE passes stories
  that carry no flag. That is a check passing because the step before it could not write.
- **The lock.** D12 runs the row "in every frame". That includes the lock-free `discover` and `spike`
  frames and `survey-build`'s report-only `maintain`, whose own design writes nothing. survey-plan
  T21 applies the toolchain "only under the lock", and its refusals go to `config.notes`.

*Resolution.*
- A `refused` fill adds its `error` as a line of `config.notes`, as survey-plan T21 and
  `survey-build`'s `baseline_take` do. It is remembered in `local/flags.json`, and `status_flags`
  turns it into a problem `flags_fill_refused` with M5 or the parse error as `fix`.
- The row runs only in a frame that holds its lock, read from `ctx.frame.lock` and, for `maintain`,
  `config.frame.report_only`.
- f5 covers both.

**WG3-state-9 (major; `team-sync`, `flags-plan`, with `status`). The status object's byte budget, and
its schema.**
`status` 3.1: "`_fit` shortens `stories`, then `problems`, then `decisions` until the compact JSON is
under 8,192 bytes". A section's `collect` adds keys that `_fit` never touches.
- `team-sync` adds `sync`, with `unpublished`, `unknown`, `aside` and `settled` (five entries each),
  `error` (git's text) and `newer_plugin`.
- `flags-plan` adds `flags`, with `stories` (20 departures, each with a reason) and `fill` (the
  announce lists and `disagree`).

Neither key has a byte bound. Together with a full core object they can pass the cap, which `_fit`
cannot then meet. Secondly, the two plans disagree on the schema: `team-sync` edits
`status.schema.json` to add an optional `sync`, while `flags-plan` adds `flags` with "no schema
edited", assuming the schema is open. `status`'s plan does not say which holds, and its `tm::schema`
validates every path.

*Resolution.*
- Each section's key gets a stated budget (for example 1,500 compact bytes) and cuts its own lists to
  meet it, with `<name>_more` counts.
- One test, written by the second of the two to land, fills the core object to `_fit`'s floor and both
  keys to their maxima, and asserts the object is under 8,192 bytes.
- The close reads the built `status.schema.json`. If it is open, `team-sync` drops its schema hunk. If
  it is closed, `flags-plan` adds `flags` as a row and the close orders the two hunks (`team-sync`
  asked for this).

**WG3-state-10 (major; `survey-build` as provider, Workflows group and `gate-sweep`). Needs that other
groups' plans place on `survey-build`, which it does not plan.**
None of these is in `../ORDER.md` 6. Each plan returns it as a need, and `survey-build` provides none
of them:
- `story-rest` N1: `spike_findings: list[dict]` in the story unit and in `story-unit.schema.json`
  (see WG3-state-11 for the schema).
- `wf-spec`:
  - N2: `config.frame.ui`.
  - N3: the `spec` close on two verdicts, `verdict(project, "", workflow="spec")` and
    `verdict(project, "scenarios", workflow="spec")`, each `converged` *or `blocked` with `cap`*.
  - N4: `config.frame.scenario_rounds_used`.
- `wf-plan`:
  - N1: `schedule` done when the `plan` gate passes and the closure holds `waves`, with no step
    record.
  - N2: "a cap opens `finding.plan`".
  - N4: `rounds_used` and `waived` from the plan verdict.
- `wf-ingest`:
  - N2: `review` judged by `rebuild` at perimeter `spec`, cap 2, done on `converged` *and on `cap`*,
    and `config.frame.items`.
  - N4: packet rows for an ingest close.
- `gate-sweep` GS-1: the `maintain` checkpoint reads `GS.sweep_data`, opens the `finding` decision
  from the triage findings, and drops the evidence subject `sweep`. `survey-build`'s `maintain`
  closes on a done record valid as `sweep-data` and writes `report` only.

There is also a contradiction. `survey-build`'s `review_verdict` closes a unit "only with the verdict
`converged`", and a `blocked` verdict opens `<kind>.<unit>`. `wf-spec` and `wf-ingest` close at the
cap, and `wf-plan` opens `finding.plan` at the cap. The units of `wave-3/ORDER.md`'s "Across the
groups" row would not fit.

*Resolution.* The close settles each item as a row of `wave-3/ORDER.md` 6: a promise with its cross
test (`X/test_survey_build__wf_{spec,plan,ingest}.py` and `X/test_survey_build__story_rest.py` are
already named by their consumers), or struck with the consumer's meanwhile. `VERDICT_ROWS` states,
frame by frame, what a cap does: close and say so in the packet, or open `finding.<unit>`. One rule,
matching `SP/topics/convergence.md`. `survey-build` 3.1 and 3.2 gain the `config.frame` keys it
accepts.

**WG3-state-11 (major; `flags-story`, `story-rest`; `survey-build`). The script half of F-ITEMS has no
taker, and `story-unit.schema.json` would have two editors.**
`flags-story` N1 needs `WF/story.js` to read `u.review_items` and each passing green result's
`metrics.flags.review_items`, name them in a pass's prompt, and count only `checked`. The cross test
`X/test_flags_story__story_rest.py` is to be written "theirs". `story-rest`'s plan has none of it
(no `review_items`, no `flagItems`). Meanwhile, with flags on, a story behind a flag never converges
and `story deliver` refuses: loud, but ordinary use with flags is closed for the wave.

`SHARED-FILES.md` (schema files) allows one editor of a shipped schema per wave. `flags-story` edits
`story-unit.schema.json` (`review_items`). `story-rest` N1 asks `survey-build` to add
`spike_findings` to the same schema, and `survey-build` says "no schema edit".

*Resolution.*
- The close gives `flags-story`'s N1 to `story-rest` (its three statements, its scenario and the cross
  test), or gives the hunk to `flags-story` cut After `story-rest`, as N1 offers.
- If `story-rest`'s N1 is accepted, `flags-story`, as this wave's one editor of `story-unit`, adds
  both optional properties, `review_items` and `spike_findings`. `survey-build` then fills
  `spike_findings` in `story_unit.build`, as a separate statement (WG3-state-12).

### Minors

**WG3-state-12 (minor; all four, and Rules, Workflows, Gates). Files that two units of the wave change,
with no order named.** `wave-3/ORDER.md` 1 rule 2 requires the plans to say which unit is second.
- **`S/story_unit.py`.** `survey-build` changes the `"deferred": []` and `"open_pr": ""` cells of the
  `unit = {...}` literal in `build` (trunk lines 318 to 359), and `flags-story` adds a row to the same
  literal after `"acs"`. That is one statement, and `flags-story`'s "either order" does not meet the
  rule. Fix: `flags-story` adds `unit["review_items"] = _flag_items(...)` as its own statement before
  `_validate(unit)`. Order: `survey-build` second, a replay only.
- **`G/jobs.py`.** `team-sync` changes `JobSpec`, `_spawn_worker` and `worker_main`; `flags-story`
  inserts one call in `command_env`. Different statements: `team-sync` first (`../ORDER.md` gives it
  "one field in `G/jobs.py`"), `flags-story` second.
- **`S/gitrun.py`.** It is `team-sync`'s file this wave, and its `git()` changes (network form, group
  kill, decoding). `flags-plan`'s `cat_file_batch` needs "git's environment". If that environment is
  factored out of `git()`, the two units change the same statements. `flags-plan` takes the
  environment from the helper behind `flags-core`'s `git_bytes`, appends its function, and is second.
- **`S/catalogue.py`.** `survey-build` adds a row to `_status_rows` (line 504); `flags-plan` adds a
  keyword to `stamp` (line 908). Both hunks are named in `paths.txt`, and either order is replayed.
- **Across groups.**
  - `R/secrets.py`: `flags-story` puts `_flag_key` first in `check`'s Bash path, where `rules-bash`
    rewrites the segment loop to `shell.walk`.
  - `V/config.py` (not a row, so the additive merge does not cover it): `flags-plan` changes `leaf`,
    `prelude` adds H7 and `origin-verdict` adds `_LOCKED_HOOK_RULES` and D7.
  - `S/artifacts.py`: `flags-plan` (`headings`) and `spike-walled`.
  - `V/policy/walls.toml` and `U/test_policy.py`: `team-sync` (`[callers].author`), `spike-walled`
    and `gate-sweep`. `SHARED-FILES.md` wants the places in `U/test_policy.py` named in
    `wave-3/ORDER.md`.
  - `next/.github/workflows/ci.yml`: `team-sync` (`git-floor`) and `team-harness`.

**WG3-state-13 (minor; `survey-build`, with `flags-story`, `prelude`, `team-sync`, `flags-plan`).
`st::same_as_base` pins answers that the other units of the wave change.** The test types "the base's
keys and values" for `survey story` and `checkpoint story` at every step. On the stack:
- `flags-story` adds `review_items` to every unit.
- `prelude` H6 and H8 change the refused paths' `config`.
- `team-sync`'s `team_sync` row and `flags-plan`'s `flags_fill` row run in the story survey.

Whichever lands second breaks the test. *Resolution:* the test compares on the base's keys, with team
use off and no `[flags]`. Each of those units' plans names the expected value it changes, as an edit
returned at its cut.

**WG3-state-14 (minor; `survey-build`). `Frame.steps` and `review_verdict` against survey-plan's
`FR.Ctx`.**
- `Frame.steps` maps a step name to a function, but the `survey` and `checkpoint` tables share the
  names `flush` and `answer` (survey-plan 3.4), so a frame that overrides one is ambiguous. Key it by
  `(table, step)`.
- `review_verdict` is a row after `assess`, yet it must hold the close made at `closure`. survey-plan's
  `Ctx` has `root`, `frame`, `cycle`, `subject`, `run_id`, `errors` and `push`, and no field through
  which a row can hold a close. Name the field `survey-build` adds to `FR/__init__.py` (for example
  `ctx.hold: list[str]`, read by the close rule), with its test.

**WG3-state-15 (minor; `team-sync`). WR-init-detect-F1-1 is marked `fixed`, but the change moves the
crash.**
Decoding git's output with `surrogateescape` in `gitrun.git` removes the `UnicodeDecodeError`. A path
that is not UTF-8 now travels on as a string with lone surrogates. `store`'s writer encodes with
`json.dumps(..., ensure_ascii=False).encode("utf-8")` (trunk `S/store.py:204`), which raises
`UnicodeEncodeError` on such a string. That error is neither a `StoreError` nor caught. Any record
that lists such a path (a failure line, a closure, an evidence record) then fails later than before.
`detection.py`'s catches of `UnicodeDecodeError` become dead code. `team-sync` escapes names only in
its own record (`\xNN`), and `n:decode` reads an index entry back.

*Resolution:* the write side gets one rule, in `store`'s dump (escape lone surrogates as `\xNN`, as
`team-sync` does), as a hunk asked for `paths.txt`, plus a test that writes a record holding such a
name. Or the entry stays `left-for-builder` with the write side handed to S2a.

**WG3-state-16 (minor; `flags-plan`, `flags-story`). One key, two shapes.**
- The two shapes. `flags-plan` 4 says "both write `metrics.flags` with `state` and `unmeasured` of
  the same types". `flags-story` 3.4's keys have no `state`. `flags-plan` writes the key on every path,
  flags off included, while `flags-story` writes it only while flags are on.
- The schema. FP-4 asks C1 to declare `metrics` in `evidence-record`, which `flags-story` declares
  this wave, describing it "while flags are on".

*Resolution:* the header of `SP/tables/flag-checks.toml` gives one table of `metrics.flags` per gate
(`spec`/`plan` and `red`/`green`). FP-4 is withdrawn. `flags-story`'s description covers both
writers.

**WG3-state-17 (minor; `flags-plan`, `flags-story`, `survey-build`). Descoped stories.** `survey-build`
adds the closure key `descoped` (D2). `flags-plan` D8 judges "the cycle's stories neither `dropped`
nor delivered", and `flags-story` D8 calls a flag finished when "every story behind it that is not
`dropped` is delivered". A descoped story is neither dropped nor delivered, and no shared predicate
says so. *Resolution:* one predicate, for example `FR.units.descoped(root, cycle, story)`, named in
both D8s, with a test case each. For `flags-story`, a descoped story keeps its flag unfinished; say
so.

**WG3-state-18 (minor; `survey-build`, `flags-story`). The real story run before landing.**
`wave-3/ORDER.md` 1 rule 3 requires a unit that changes story-path code to be run through the real
story run from its worktree. `team-sync` section 8 says so. `survey-build` (the survey, the
checkpoint, admission, `remeasure`, `story_unit`) and `flags-story` (`gatelib`, `jobs`, `env`,
`verdicts`, `story_unit`) do not. *Resolution:* one sentence in each plan's section 8.

**WG3-state-19 (minor; `survey-build`, with `status`, `spike-bounds`, `spike-walled`). Repairs over
another unit's things.**
- `survey-build`'s `spike_units` and `status`'s `spike_worktrees` both remove spike worktrees, under
  different rules (asker delivered against `recorded` plus `retain_days`).
- `admission_files` deletes files of `spike-bounds`' admission store.
- `spike-walled` asks that any walk of `holdout/evaluations/*` take only names matching
  `CYCLE_ID_RE`, and walled spike entries live there.
- Repair ids differ in form: `team-sync`'s `team-sync` and `team-aside` against the underscores of
  `status`'s core and `survey-build`.

*Resolution:*
- One repair for spike worktrees, `status`'s, with `survey-build`'s asker rule as a row of it, which
  P3REQ-12 states once.
- `admission_files` uses `spike-bounds`' own path function and proof.
- `survey-build`'s evaluation check reads by path, never by walking the directory.
- Repair ids use one form.

## Which units can be built at the same time, and which in order

Files the four share: `S/survey.py` (`survey-build`, `team-sync`); `S/story_unit.py` (`survey-build`,
`flags-story`); `S/catalogue.py` (`survey-build`, `flags-plan`); `S/gitrun.py` (`team-sync`,
`flags-plan`); `G/jobs.py` (`team-sync`, `flags-story`); `S/status_report.py` (three of them; additive).
`flags-plan` and `flags-story` share no file, but they share facts (WG3-state-6).

**At the same time**, with the resolutions above:
- `survey-build` and `team-sync`, once `team-sync` names no hunk in `S/survey.py` (WG3-state-1).
  Their only other common file is the additive `S/status_report.py`.
- `survey-build` and `flags-plan`: `S/catalogue.py` holds two additions in different functions, and
  `S/status_report.py` is additive. `X/test_survey_build__flags_plan.py` first runs when both are on
  the trunk.
- `survey-build` and `flags-story`, once `flags-story` adds `review_items` as its own statement
  (WG3-state-12). `survey-build` is then second in `S/story_unit.py`, a replay only. WG3-state-5 is a
  code change in `flags-story`, not an order.
- `team-sync` and `flags-story`: different statements of `G/jobs.py`, with `flags-story` second.
- `team-sync` and `flags-plan`: `S/gitrun.py`, provided `flags-plan` only appends a function and
  changes no statement of `git()`, with `flags-plan` second.

**In order:**
- **`flags-story`, then `flags-plan`**, for one home of the criterion reader and of the read and
  bypass classification (WG3-state-6). F-REQUIRE and F-CHOICE are gate checks, and a gate check cannot
  stand on a function that is not there yet. The reverse order is acceptable if the close puts the
  primitives in `plan_checks.py`.
- **`survey-build`, then `team-sync`**, only if the close keeps `team-sync`'s opening sync for `story`
  before `survey-build` lands (WG3-state-1, second branch).
- **Across groups.** These are promises with cross tests, each a row of `wave-3/ORDER.md` 6, or After
  where the close prefers:
  - `survey-build` with `gate-release` (`GR.standing`, WG3-state-2).
  - `survey-build` with `delivery-governed` (WG3-state-3, WG3-state-4).
  - `flags-story` with `story-rest` (WG3-state-11).
