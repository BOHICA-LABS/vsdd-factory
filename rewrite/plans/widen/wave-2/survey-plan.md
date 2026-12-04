# Unit plan: `survey-plan` (wave 2)

Packages S3, S4. Base: trunk `f8db295b` with seam 1 (`49c010cb`). Wave 1 as promised: section 3 of `W1/{cycles,records-locks,catalogue}.md`,
`W1/registers-ideas.md` 3.4, `W1/ORDER.md` 6 and 9. Paths as `ORDER.md`; `FR` = `S/surveys`;
`SP` = `rewrite/spec`; `W1` = `rewrite/plans/widen/wave-1`; `BL` = `vsdd.gates.baseline`; `RS` =
`RESOLUTIONS-state.md` (2: the promises; 3: the cross tests; 4: the part `survey-story`
builds); "standing" = `cycles.STANDING`.

## 1. Scope

**1.1 Built by this unit.** The per-workflow frame: three ordered row tables (survey steps,
checkpoint steps, packet sections) and a `Frame` row for `spec`, `plan`, `feature`, `discover`,
`ingest` and `spike`; `vsdd checkpoint brief`; route rows 4, 6 to 9 and 11 and the stale row;
request queueing; the notification; the approve, survey, plan fixture.

**1.2 Already there.** `run_survey` and `run_checkpoint` serve `story` only; `route.next_step`
builds rows 1, 2, 12 to 16 and answers `_guard()` for a hub, a file under `requests/`, a cycle
count other than one, a cycle not `product` and `standard`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| `wave`, `verify`, `release`, `maintain`; a story under a parent run; holdout evaluations; descoping, adoption, `conflict`; spike worktrees; rows 5, 17 to 19, a critical request beside an open cycle; the review verdict of the `spec` and `plan` perimeters; taking an import's parts (`BL.take_job`) | `survey-build` (3) | Exit 2 "not built yet" (T2); M5 (T9); the guard (T14); the packet line "the tool has not recomputed this review" (T17); green takes the parts (`baseline` O4) |
| A hub, `--repo`, `multi`, row 3 | `hub-state` (4) | Exit 2; the guard (T2, T14) |
| `notify.channel = "github-issue"` | G4a's host module (`D33-18`): a need | `notify.failed`, as at the base (T22) |
| A dead session's lock-free run (SP-F1); the run record's push answer | `survey-build` (3); `status` (2): a row each (`RS` 6; 3.4) | Its next survey ends it (T4); not stored |
| The story path (`RS` 4): `amend` and `open-spike` settled, the story held; D9 in `survey story`; the story checkpoint's push; rows 10, 12, 14's clause, the spike line, a `feature` cycle past row 11 | `survey-story`, after the first real run | As built: `not_built`; the guard (T14) |

**1.4 Ordinary use.** No shell text is read: no corpus. The rows run through `bin/vsdd`; the
files of `SP/workflows/` lead to them.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `survey spec`, `checkpoint spec --run` | run, lock; decision `spec`; unit closed | T3, T17 |
| 2 | After `spec approve`: `survey plan`, `checkpoint plan` | toolchain applied, plan closed, `next` `wave` | T24 |
| 3 | `survey feature --request-uri <text>`, no cycle open | `CR-001`, cycle `feature-1`, run | T8 |
| 4 | The same beside an open cycle; later `--subject CR-001` | queued, no lock; then started once | T9 |
| 5 | `survey feature --amend` with an `active` amendment request | in the open cycle, amendment held | T10 |
| 6 | `discover` (also `--subject ID-001`), `ingest` (also `--subject <ref>`) | 3.1, D8 | T18 |
| 7 | `survey spike --question-uri <q>` beside a held lock | a run, no lock | T4 |
| 8 | `checkpoint brief`, twice, and after `revise` | 3.3 | T15 |
| 9 | The same survey after a kill; after `revise stage=<s>` | re-entry or takeover; entries cleared | T5, T7 |
| 10 | Refused: each unmet precondition; a survey while the unit's decision is open | exit 1, no lock | T6 |
| 11 | `route.next_step` in each state of 3.6 | 3.6 | T12, T13, T16 |

## 2. Files

**New.** `FR/__init__.py` (the frame, the tables, `run_survey`, `run_checkpoint`);
`FR/{spec,plan,feature,discover,ingest,spike}.py` (a `FRAME` each); `FR/{done,outcome,packet,brief,
settle,routes,notify,notify_worker}.py`; `S/cmd_checkpoint_brief.py`; `U/survey_plan_project.py`;
`U/test_survey_plan_{frame,done,request,routes,brief,close,settle,notify,fixture}.py`;
`X/test_{gate_plan,baseline,importer,team_core}__survey_plan.py`.

**Extended**, by additions and R1 (accepted: `ORDER.md` 1); no other story-path line changes.
- `S/survey.py`, `S/checkpoint.py`: before the `_BUILT_WORKFLOW` refusal, `if workflow in
  FRAMES: return surveys.run_survey(inv, args)` (`run_checkpoint`). In the second: a branch in
  `_notify_channel` for a channel in `notify.CHANNELS`; `notify_channel = _notify_channel`.
- `S/cmd_survey.py`: `--amend`, `--intent`, `--severity`; the strings saying "not built yet".
- `S/preconditions.py`: `ROWS`, `COMMON` (3.4); one `elif` in `check` for a workflow of `FRAMES`.
- `S/route.py`, R1: the `_request_queued` guard becomes `routes.before_rows(root, config)`,
  returned when not `None` (`None` for the base's story-ready project); the lines below stay.
- `S/unit_outcome.py`: `blocked_row = _row_blocked_record`.

Existing tests that change: `U/test_route.py::test_unbuilt_state_is_loud` (no cycle: `done`; a bad
request file: the corrupt line); `U/test_survey.py::test_survey_unbuilt_is_exit_2_with_whole_object`
(`feature` becomes `wave`); `U/test_unit_outcome.py`, `U/test_checkpoint_mapping.py` (`C2-1`).

**Generated.** None; no schema is edited (D5).

**Spec files.** `SP/commands/survey.md`: 3.1, D1 to D7, D11, and "On a usage refusal the
whole object prints in the schema's empty form ([[topic:command-conventions]])"; `checkpoint.md`:
3.2, D8 to D10, D12, that sentence; `checkpoint-brief.md`: 3.3. `SP/tables/preconditions.toml`: the
row names. `SP/tables/routes.toml`: rows 4 and 11 as `P3REQ-01` and `CL-R5` word them, the stale
row, `AU-P2-05`'s header. Other owners' files: findings (6).

**Not touched.** The other modules of `S/`; `P/schemas/`; `U/story_ready.py`; `TW/`, `WF/`, `E/`.

**Test support.** `U/survey_plan_project.py`, on `U/state_fixtures.py` (real stores) and
`story_ready.write_caller`, `run_vsdd`. Artifact files follow `W1/ORDER.md` 7 rule 4; one project
path holds a space and `é`.

## 3. Interfaces this unit provides

**3.1 `vsdd survey <workflow> [--subject <id>] [--cycle <id>] [--amend] [--intent <v>] [--severity
<v>] [--request-uri <t>] [--guidance-uri <t>] [--question-uri <t>]`.**

| Frame | Lock | Cycle; run subject | Preconditions beyond the common | Gated stage | `config.frame` |
|---|---|---|---|---|---|
| `spec` | yes | the open cycle; `""` | `cycle_open`, `brief_approved` | `checks`: `spec` | `amendment` |
| `plan` | yes | the open cycle; `""` | `cycle_open`, `spec_approved`, `own_spec` | `schedule`: `plan` | - |
| `feature` | yes | the open cycle, or opens `feature-<n>`; `""` (D4) | `baseline_exists`; with `--amend`: `cycle_open`, `gap_amended` | `checks`: `spec` | `request`, `queued`, `route`, `amendment`, `intent`, `severity`, `baseline` |
| `discover` | no | standing; `""` (scan), or `ID-<n>`, `brief`, `text` (assess) | - | - | `mode`, `sources` (names), `ideas_dir` |
| `ingest` | yes | standing; `""` (project) or `<ref>` | with a subject: `reference_present` | `coverage`: `ingest` | `mode`, `source`, `inventory` |
| `spike` | no | standing; `""` or a name | - | - | `question` |

Options: `feature` takes all (`--subject` names a request, D6; `INTENTS` as
`SP/workflows/feature.md`, `SEVERITIES` as [[table:severity]]); `spec`, `plan` guidance;
`discover` subject, request; `ingest` subject, guidance; `spike` subject, question. A gate is
called under `FR.GATE_SUBJECTS[g]` (`spec`, `plan`; `""` for `ingest`: P1), its answer's
`subject` not compared. Every path but D prints the 20 keys of `survey.schema.json`; one
function builds the object.

| | Path | `ok`, exit | What differs |
|---|---|---|---|
| A | Started; B: re-entered (same session, workflow, subject, no step record), the same `run_id` | true, 0 | `run_id`; `scope` (`plan`, `feature`: `full` or `delta`); `done`; `units` (a fast-route `feature`: the cycle's story units, admitted to the run); `config`: `tier_override`, `review_rules`, `holdout`, `notes` (list), `revise` (`{}` or `{stage, note}`), `guidance`, `frame` |
| C | Queued | false, 1 | `error` M2; `config` as A's, its `frame` `{"queued": <CR>}` |
| D | A gate of a done stage is being measured | true, 0 | the pending object; run and lock kept |
| E | No marker; a precondition unmet. F: the unit's own decision is open (M1) | false, 1 | `preconditions`; nothing written but C's file |
| G | Lock held by a live run; a flush `failed` or `partial` | false, 1 | the holder, `stale_at`; the flush's error |
| H | A fault after the lock: a corrupt record, a gate not measurable | false, 1 | lock released, run ended, no `run_id` |
| J | An option the frame does not take; an unbuilt workflow; a hub; a bad escape; a text over its cap; an unknown intent or severity; no request to take | exit 2 | the dispatcher's empty form |

**3.2 `vsdd checkpoint <workflow> --run <id> [--outcome <word>]`**: its six keys on every path;
exit 2 as at the base.

| Path | `ok`, exit | `status` | Writes |
|---|---|---|---|
| The frame's close rule holds (D8) | true, 0 | `needs_human` when its decision is open, else `done` | decision, one `closure_update` (entries, `state: closed`, `closed`, `decision`), the gates' evidence dropped, notification, flush, push, release |
| A blocked record, or the stuck count (`FR/outcome.py`) | true, 0 | `blocked` | decision `<kind>.<unit>`, entries |
| Neither; `--outcome failed`; an ended run | true, 0 | `partial`; `failed`; from the closure | entries; entries; nothing |
| A write or the flush failed; a push answer not `ok` (`off`, `no_remote`, `team` are) | false, 1 | as computed | the lock is released all the same |

**3.3 `vsdd checkpoint brief`** (`needs="initialised"`, no run): `FR/brief.py::open_brief(root, *,
session="", run="", assessment="") -> dict`, also the `discover` assess close.

| State | Result |
|---|---|
| No cycle open but a hotfix | `cycle_open(kind="product", request="brief")`, decision `brief` (`files=[<brief>]`, its digest), flush: `needs_human`, `progress` true |
| A product cycle whose `brief` decision is absent (a kill), `revise`, or open with another digest; open with the same | the decision opened again; `needs_human`, `progress` false |
| No brief file, or one failing `check_paths`; `brief` approved or another cycle open; `drop` | exit 1; "cycle <id> is open"; M4 |

**3.4 For later units.** `FR.Frame(workflow, lock, options, preconditions, gates, decision, begin,
close)`. As built since `survey-build` (wave 3, its 3.1; added here on 2026-12-04 for
`WB-survey-build-1`): the frame also carries `steps` (default none), a map from `(table, step)`
to the frame's own function, run in place of the table's built-in while the rows after that
step still run; `FR.preconditions_step` is the one implementation every frame points its
preconditions step at, and the cycle it checks is the one `FR.pick_cycle` picked for the frame
(`pick=False` keeps the cycle the frame's request step chose). On first use the package imports each module of `FR/` once, in name order (not
`notify_worker`, a script), taking its `FRAME` into `FR.FRAMES` and its `ROWS` into the tables:
a later frame or row is one new module (`FR/<workflow>.py`, `FR/row_<x>.py`), no edit here.
`FR.Stop(Exception)` (`error`, `code=1`, `fields`) is the one exception a step raises; only
`Refuse` leaves `run_survey` and `run_checkpoint`. `FR.Row(table, after, name, fn)` goes after
the named step of `survey` (`usage`, `marker`, `request`, `preconditions`, `waits`, `flush`,
`begin`, `settle`, `done`, `answer`), `checkpoint` (`run`, `stages`, `assess`, `decide`,
`closure`, `notify`, `flush`, `push`, `release`, `answer`) or `packet` (`decided`, `changed`,
`issues`, `recommended`, `toolchain`, `estimate`, `ideas`, `assessment`, `review`: each
`fn(root, cycle, detail) -> list[str]`; `issues` reads `data.feasibility.issues`, `recommended`
`data.recommended`). A step of the first two is `fn(ctx)`; `FR.Ctx` has `root`, `frame`,
`cycle`, `subject`, `run_id`, `errors` and, after `push`, `push`: the answer of `commits.push`.
`preconditions.ROWS: dict[str, fn(root, cycle, subject) -> (bool, str)]`; a frame names its
rows, `COMMON` those of all; `cycle_open` is one open cycle, no hotfix; `own_spec`: the request
is not `brief`, or `own_spec_status` is `approved`; `gap_amended`: an `active` amendment
request; `reference_present`: `.reference/<ref>` is a git work tree.

**3.5 Library.** `FR.done.stages(root, frame, cycle, subject, *, run, wait=0, retry="") -> dict`
(`state` `ok`, `pending` or `failed`; `done`; `gates`: each measured gate's answer, by name;
`error`). `FR.feature.baseline_of(root) -> str`: the tag of the newest closed cycle with a
`version`; else `import`, else `ingest`: the first with its standing closure `closed`, the
standing `spec` decision approved and `BL.read(root, name)` a record; else `""`.
`FR.plan.plan_scope(root, cycle) -> str`: `delta` with a baseline or a plan closed before.
`FR.plan.plan_ready(root, cycle) -> bool`: the plan
closed, no `plan` decision open. `FR.packet.open_unit_decision(root, *, cycle, kind, unit="",
detail, run="", digest="", files=(), accepted=()) -> dict`: the packet's head is
`packets.render`'s (`# <id>`, a blank line, the question in one line: `VSDD_DECISION_SUMMARY`).
`FR.notify.notify(root, opened, *, session) -> None`, never raises.

**3.6 The route.** `next_step` as built, plus: row 4 `{workflow, "feature", {request: "CR-NNN"}}`;
6 and the stale row `human` with `args.decisions`; 7 `ingest` (`baseline_of` is `""`); 8 `human`,
command `/vsdd-factory:brief`; 9 `{kind: "done"}`; 11 `feature`.

**Messages with a remedy** (T23 runs each). M1 "<unit> waits on decision <id>: `vsdd decide <id>
<choice> [key=value ...] [-- note]`; the packet is <path>". M2 "queued: <CR> starts when
cycle <id> closes: /vsdd-factory:feature <CR>". M4 "the brief was dropped; close the cycle:
vsdd cycle close --cycle <id>". M5 "a critical request opens a hotfix cycle, which is not built
yet; <CR> is queued".

**Changed promises** (callers by `grep` at the base). `next_step` (`survey`, `checkpoint`): guard
states gain rows.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): what the story path's survey and checkpoint call;
`dispatch.decode_text` and its longest word match (so `("checkpoint", "brief")` wins);
`runs.run_open`; `admission.admit`; `gate_evidence.registered_gate`, whose functions are called
`fn(root, subject, run, wait=, retry=)` and answer `ok`, `passed`, `state`, `error`.

**Seams.** Wave 1, through the real code (T8 to T10, T17, T21, T24): the calls `W1/ORDER.md` 9
hands this unit, with `cycle_next_id`, `request_new`, `request_read`, `request_set`,
`requests_list`, `toolchain_plan`, `decision_open(..., accepted=())`,
`registers.apply_selection(project, values, decided, *, config)`. Same wave, promises of `RS`
2, each stood in by a fixture; the cross tests (section 2, `RS` 3) are written, not run. P1,
`gate-plan`: the gates `spec` and `plan`; `metrics.estimate = {stories, waves, agents}` in the
`plan` answer; `waves` in the `plan` closure; from `feature route`, `cycle.json.route`, `delta`
in `closure(cycle, "feature", "")` and `run_set(amendment=True)` on `standard`; admission by
`gate plan --story`. P2, to it: `plan_scope`, `FR.feature.INTENTS`, `SEVERITIES`.
P3, `baseline`: `BL.read(project, name) -> Baseline | None`, `BaselineError`; the gate
`ingest`; a lister of standing closures skips `state: "baseline-page"`. P4, `importer`: an
import leaves `baseline_of` `import` and its requests queued. P5, `team-core`: with team use on
`commits.push` answers `ok`, `state` `team`.

**One home for each fact.** Read, not retyped: `decisions.KINDS`, `artifacts.registry()`, the
limits of `config`. New shared names: those of 3.4 and 3.5, `FR.GATE_SUBJECTS`,
`FR.feature.INTENTS`, `SEVERITIES`, `FR.notify.CHANNELS`, `unit_outcome.blocked_row`,
`checkpoint.notify_channel`. `FR/outcome.py` counts failed runs by the rule of
`unit_outcome.failed_runs` over another run set: T20 ties the two; folding them is SP-F2.

**Facts about tools.** Git 2.50.1, a `mktemp -d` clone, the state branch a linked worktree: `git
diff --name-only -z <commit> -- specs` printed the modified and the deleted tracked file (`arch
é/a b.md`, raw), not the untracked one; `git ls-files -z --others --exclude-standard -- specs`
printed that.

## 5. Design decisions

- **D1.** A stage is the `step.name` of a final `done` record, `-retry<n>` cut; scripts name a
  stage's closing step by the first word of its heading (`schedule`, `coverage`, `delta`). `intake`
  adds the names of `data.covers` matching `[a-z][a-z0-9-]{0,39}`.
- **D2.** A gated stage is done only when its registered gate, measured now, passes.
- **D3.** `revise` or `hold`, settled at T, clears the closure entry `values.stage` names (default
  `review`) and each later one whose `at` is not after T; records of runs started before T no
  longer count.
- **D4.** `feature` runs under subject `""`: one `feature` closure a cycle, holding
  `gate-plan`'s `delta` too (D3 leaves it); the `CR` id is `run.request` and
  `config.frame.request`. `discover` is assess with a subject or a request text; `ingest <ref>`
  reads `.reference/<ref>`. `inventory`: at most 60 rows `{dir, files, languages}` from `git
  ls-files -z`, depth 2, the rest as `(other)`.
- **D5.** Per-workflow values go under `config.frame`: a new required schema key would fail the
  fenced scenarios of `TW/`.
- **D6.** A `feature` request is written once `project_ready` and `hooks_alive` hold, before any
  other check: the text is a `CR` id, or the body of a `queued` or `active` request (that one), or
  new; with none, the cycle's `active` request, else the oldest queued. Row 4 also needs
  `feature`'s preconditions met.
- **D7.** A unit's exceptional decision is `<kind>.<unit>`, the unit its subject, else its
  workflow.
- **D8.** Close rules. `spec`, a `standard` or `--amend` `feature`, `ingest`: `review` and each
  gated stage done; decision `spec` with `spec_digest`, its files, and `accepted` the `ADR` ids not
  `rejected`. `plan`: `schedule`, `review`; decision `plan` when `stops.plan` is `always` or the
  `plan` gate's answer, measured for `schedule` at this checkpoint, has `metrics.estimate.agents
  > stops.plan_ceiling_agents`, unless `plan` is stored `approved` after the newest entry. A
  fast `feature`: every story closure merged, one at least. `discover`: `register` (`ideas`) or
  `synthesize` (`open_brief`). `ingest <ref>`: `port-analysis`. `spike`: a done record. A close
  drops the evidence (`gate_evidence.evidence_drop`) of each gate the frame measured, under
  the gate's own name: `spec`, `plan`, `ingest`.
- **D9.** A latest `spec` decision stored `approved` that reads `stale` is opened again, in its
  cycle, by a frame's next survey or checkpoint; the packet lists the files changed since its
  commit.
- **D10.** The `plan` checkpoint sets an amendment request `done` once the cycle's own `spec`
  decision was approved after its `received`.
- **D11.** A lock-free frame uses `run_open`: the session's live run of the workflow and subject is
  returned when it has no step record, else ended; the checkpoint ends the run. `run.request`
  holds 1,200 bytes at most.
- **D12.** `notify.CHANNELS = {"command": ...}`: `/bin/sh -c <notify.command>` in a detached
  worker, 60 s, `VSDD_DECISION_ID`, `_KIND`, `_SUMMARY`, `_PACKET` in its environment, never in the
  command text; a failure is `notify.failed`.
- **D13.** A brief is a draft when no `decisions/brief.json` of any cycle holds its digest.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `factory.toml` invalid; a closure, run, step, decision or request file corrupt; `BL` absent or raising | survey: exit 1 naming the file, or path H; checkpoint: `ok` false, lock released; route: a `human` line naming it | T6, T19, T14 |
| A gate not registered; pending; `ok` false. An artifact of an entry gone or invalid | not done; path D; path H. Not done | T5, T7 |
| The `plan` answer without `metrics.estimate.agents`; no brief title; `.reference/<ref>` no work tree | `ok` false, plan open; exit 1; unmet | T17, T15, T18 |
| `apply_selection` or `toolchain_apply` refuses | the survey starts; the reason in `config.notes` | T21 |
| `--subject` `../x`, `CR-1`, a space, `é`, `*`; a text of 1,201 bytes; `%zz` | exit 2 | T2 |
| A request text with a newline, `---`, `é`; the same text twice | one request, read back equal | T8 |
| The notify command absent, failing or past 60 s; no worker | `notify.failed`; the checkpoint unchanged | T22 |
| A packet row's `data` key absent or of another type | the line "the <step> step returned no <field>", never an empty section | T17 |

**5.2 Kill points and shared state.** Every write is a store's; `run_begin` alone takes the lock.

| Operation | Writes, in order | A kill after n leaves | The next run |
|---|---|---|---|
| `survey feature` | 1 request; 2 flush; 3 run, lock; 4 `cycle.json` | 1: a queued request. 3: a run naming no cycle on disk | D6 finds the request by its body; re-entry or takeover repeats 4 |
| A checkpoint | 1 decision; 2 closure; 3 notify; 4 flush; 5 push; 6 release | 1: an open decision, no entries. 2 to 5: a live run | path F; takeover: the records still count |

`checkpoint brief`: 3.3, row 2. A unit's state is one table:
(`open`, close rule) to `closed`; (`closed`, `revise`, `hold` or an amendment) to `open`; the same
state again writes nothing.

**5.3 Destructive actions.**

- Clearing stage entries (D3): the unit's decision is stored `revise`, and each entry's `at` is
  not after its `settled` (T7).
- Replacing an approved `spec` record (D9): it is the latest, stored `approved`, reads `stale`, and
  git lists the record file committed and unchanged; else nothing is replaced: "flush first" (T16).
- Ending a lock-free run (D11): its session, workflow and subject are the call's (T4).

**5.4 Text the unit reads but does not control.** All closed.

1. A request text chooses the request that runs: no grant. Grammar: `REQUEST_ID_RE.fullmatch` of
   the stripped text, else byte equality of bodies, else new.
2. Step records decide a stage: an early step, measured by `check_paths`, the gate and the digest a
   person approves (T7, T17). Grammar: D1.
3. Git's `-z` listings and `notify.command` decide nothing.

## 6. Findings

- **`P3SEAM-19`**: 1 the options (T2); 2 `survey.md`; 3 `workflows/feature.md` (W6): a finding with
  the text. `fixed`.
- **`P3COV-06`**: 1 the checkpoint runs the channel, 2 `command` (T22); 3 `github-issue`: G4a; 4
  `config/notify.md` (S1): a finding. `left-for-builder`: "Built here: 1, 2; remainder for G4a: 3".
- **`P3OPS-08`**: 1 earlier runs' records count (T5, T7); 2 the mark: `P3REQ-08`; 3 the two
  fixtures (T5, T10). `fixed`.
- **`P3OPS-10`**: 1 the route row, 2 the decision opened again by a frame (T16; by `survey
  story`: `RS` 4); 3 the briefing: `RS` 4; 4 stories wait: built. `left-for-builder`,
  remainder S3.
- **`P3OPS-14`**: 1 to 3 (the call, the hold, the route line): `RS` 4; 4 `cycles`; 5
  `story-rest`. `left-for-builder`: "Built here: nothing; remainder for S3: 1 to 3; W2: 5".
- **`P3OPS-24`**, **`P3REQ-01`**: D6, rows 4 and 11, "queued, activated once" (T9, T12). `fixed`.
- **`P3REQ-08`**: the `feature` survey sets `amendment` when the cycle's route is `standard` and
  `own_spec_status` is not `approved` (T10); `records/run.md` (S2a): a finding. `fixed`.
- **`CL-R2`**: 1 `cycles`; 2 the `spec` survey's mark: the latest `spec` decision stored
  `approved`, the request `brief`, `own_spec_status` `""` (T3); 3 row 12: `RS` 4; 4 `own_spec`
  (T6); 5 `close-out`. `left-for-builder`, remainder parts 3 and 5.
- **`CL-R5`**: row 11: a `CR` cycle whose `feature` closure is not closed and whose unit has no
  open decision (T12). `fixed`.
- **`S3B-survey-3`**: the sentence of section 2. `fixed`.
- **`step4-survey-2-fix-3-C2-1`**: tests only, as its ledger entry words them; both mutants shown.
  `fixed`.
- **`AU-P2-05`**: the header of `routes.toml` gains the eleven sequences of
  `rewrite/history/design-v1/pipeline.md`, lines 268 to 280; question 4. `left-for-builder`,
  remainder W7.

Handed by wave 1: `RI-2` (T21). Written here: SP-F1 (S3, `RS` 6), SP-F2 (`close-out`), SP-F3
(four `VSDD_DECISION_*` rows of `tables/environment.toml`, H1), SP-F4 (S3, `survey-build`: the
story joins the tables).

## 7. Tests

`U/test_survey_plan_<file>.py::test_t<n>_...`: `frame` T1 to T4, T6, T23; `done` T5, T7; `request`
T8 to T10; `settle` T16, T21; `routes` T12 to T14; `brief` T15; `close` T17 to T20; `notify`
T22; `fixture` T24. A refusal test first shows the input accepted.

| | Proves | Break |
|---|---|---|
| T1 | 3.1, 3.2: keys, types, exit on every path of every frame, against the schemas | drop `config.notes` on path B |
| T2 | path J; 5.1's inputs; a module added to `FR/`: its row and its frame land | let `--amend` through on `spec` |
| T3 | row 1; `CL-R2`: none; an earlier approval (mark); own approved; own `revise`; a `CR` cycle | mark on any approval |
| T4 | row 7; D11: no record, the same run; a record, ended; another session's untouched | lock `spike` |
| T5 | `P3OPS-08`: none; a closure entry; this run; a dead earlier run; one before a `revise`; another subject. D2, the gate's subject | read this run only |
| T6 | paths E, F for each row of `ROWS`, met then unmet | skip `own_spec` |
| T7 | D3: `at` before, at, after T; `stage=` absent, unknown; an artifact gone; `covers` | compare `at` with `<` |
| T8 | row 3; 5.1's texts; each kill of 5.2 | mint again for an equal body |
| T9 | row 4, M2, the queue's order, activated once; M5 | queue after `run_begin` |
| T10 | row 5 (the request by the store); `P3REQ-08`: `standard` after `delta`, killed, resumed with the mark | mark only on `--amend` |
| T12 | rows 4, 11 and their fixtures of `routes.toml`; an import stood in: a queued request gives `feature`, `CR-001`; none `done` | drop "could run" from row 4 |
| T13 | rows 6 to 9, D13 | read open cycles only |
| T14 | the guard: a hub, two cycles, closed waves; the corrupt line; a story-ready project as at the base | `done` for two cycles |
| T15 | 3.3, each state | a second cycle on the second call |
| T16 | D9: reopened once, the changed files named; an uncommitted record untouched | skip the committed test |
| T17 | D8: 599, 600, 601 agents in `metrics.estimate`; `always`; an approved `plan`; no `estimate`. Evidence dropped on a close, kept on `partial`. Packets within `PACKET_CAP`, 3.5's head; the review line; a row's key absent | compare with `>=` |
| T18 | row 6; the inventory of a tree with `a b/é.py` | open the cycle in `discover.py` |
| T19 | 3.2's fault row; the lock released; a `team` answer exits 0; a row after `push` sees `ctx.push` | release inside the `try` |
| T20 | `outcome`: each blocked kind; stuck at 1, 2, 3 runs; the tie | count this run twice |
| T21 | `RI-2` once; a refusal in `notes`; `toolchain_apply` only under the lock | apply in the story survey |
| T22 | `none`; `command`: the variables, `$(` in a summary unexpanded; 5.1's row; `github-issue` | the summary in the command text |
| T23 | M1, M2, M4, M5, each remedy run as the refused caller | name `--request` in M2 |
| T24 | row 2, `plan schedule` stood in | skip `toolchain_apply` |

The environment is the template's; T22 waits 20 s at most.

## 8. Order of work, and what the builder returns

Before starting: the base passes `tests/unit` (`--ignore-glob='tests/cross/*'`) and holds
section 4's wave 1 code, `registers-ideas` too. Order: section 7's test files in their order,
each with its code; the cross tests; the spec files and `python3 -B
rewrite/tools/spec_lint.py`. While working: `tests/unit/test_survey_plan_*.py`, the test files
section 2 names, `test_checkpoint*.py`, `test_preconditions.py`; the whole suite and
`tools/check.py` once. Not to touch: any line of the story path but those section 2 names.
Return: the template's seven items.

**Open questions.**
1. Probe: does the detached notify worker outlive a clerk's step on Linux (item 43)? Yes: as
   built. No: the command runs attached, bounded at 10 s.
2. The user: an issue as a notification needs an operation the host module lacks (`D33-18`).
3. The user: D9 unlocks an edited specification until it is decided again; or keep approval
   and lock and only report?
4. The user: the trivial route's `verify`: "suite and traceability only" (the design) or
   "baseline only" (`workflows/verify.md`)?
