# Unit plan: `survey-story` (wave 2; after the first real run)

Packages S3, S4 (briefs `SP/packages/{S3,S4}.md`; `SP` = `rewrite/spec`). Written by the planning
close of wave 2 from `RESOLUTIONS-state.md` section 4 (`RS` 4): the part of `survey-plan` that
rewrites code the story run uses. **The unit waits for the first real run** (`../ORDER.md` 3) and
its fix round; this plan is then corrected for that code and for what `survey-plan`, `status`,
`cycles`, `records-locks` and `registers-spikes` built. Base at the writing: trunk `4ee27b22`,
where sections 2 and 4 were read. Plans it builds on: `survey-plan.md` (`SV`: its D1 to D13, 3.4,
3.6), `status.md` (`ST`: 3.3), `../wave-1/cycles.md` (`CY`: 3.2, 5.2), `../wave-1/ORDER.md` 9.
Paths as `../ORDER.md`; `FR` = `S/surveys`; tests `ts`, `tr`, `tc` =
`U/test_survey_story_{settle,routes,close}.py`, `ts::x` its `test_x`.

## 1. Scope

**1.1 Built by this unit.** `spec-gap amend` and `blocked open-spike` settled, with their request
files; a story held while its request is active; a stale approved specification opened again by
`survey story` (`SV` D9); the story checkpoint's push through the checkpoint table; route rows
10, 12, 14's clause and the spike line; two rows of `status`'s section table: the stale
specification, and the rules with repeated `rule.error` events (HC-3).

**1.2 Already there** (trunk `4ee27b22`). `decisions.KINDS` holds both choices with `built=False`
(`S/decisions.py` lines 124, 132); `settle_decision` refuses them `not_built` (line 491).
`survey._decision_refusal(root, cycle_id, subject)` (line 210) refuses a story for an open or a
rejected decision only. `checkpoint.run_checkpoint` calls `_push_gap(root)` once (line 115).
`route.next_step` answers `_guard()` for a cycle that is not `product` and `standard` (line 53)
and builds rows 12 to 16. From `survey-plan`, on the stack: `FR.Row`, `FR.Ctx`, the step `push`,
`routes.before_rows` (R1). From `status`: `SR.SECTIONS` and `FR/row_push_record.py`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The story survey and checkpoint as rows of `FR`'s tables (SP-F4); a dead session's lock-free run (SP-F1) | `survey-build` (3) | The two hunks of section 2 stand in the built functions |
| A spike served inside the story run (`P3OPS-14` part 5, `S5P-N7`) | `story-rest` (3) | The story is held, M3 (`ts::hold`) |
| The walled spike | No unit (`spike-bounds` question 1) | `registers-spikes` refuses the asker |

**1.4 Ordinary use.** No shell text is read: no corpus row. Through `bin/vsdd`.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `vsdd decide blocked.S-1.01 open-spike name=x`, then `survey story --subject S-1.01` | a spike request; the survey refused with M3; after the spike is closed, the story runs | `ts::spike` |
| 2 | `vsdd decide spec-gap.S-1.01 amend`, `survey feature --amend`, the spec approved, `checkpoint plan` | the request `done`; the story runs again | `ts::amend` |
| 3 | A story checkpoint with `state.push` on and a remote | pushed; the answer in the run record | `tc::push` |
| 4 | `survey story` after an approved specification file was edited | the `spec` decision opened again, once; the survey refused naming it | `tc::reopen` |
| 5 | `route.next_step` for the fixtures of `SP/tables/routes.toml` that rows 10, 12, 14 serve | the row | `tr::rows` |
| 6 | `vsdd status` after row 4's edit; after three `rule.error` events of one rule | the problems `spec_stale`; `rule_errors` | `tc::status_rows` |
| 7 | Refused: `open-spike name=../x`; a second settlement of a settled decision | `bad_name`; the store's `not_open`; nothing written | `ts::refused` |
| 8 | Unchanged: the story-ready project of the first real run, every step | as at the base | `U/test_route.py`, `U/test_survey.py`, `U/test_checkpoint*.py`, unedited but for section 2 |

## 2. Files

**New.** `FR/push_rows.py` (3.2; neither a frame nor a row, so the package's loader takes nothing
from it); `S/status_spec_stale.py`, `S/status_rule_errors.py` (3.3), each `__all__ = []`; the
three test files.

**Extended.** Each a named hunk of `paths.txt`; nothing else in the file changes.
- `S/decisions.py` (`records-locks`'): the two `built=False` go; in `settle_decision`,
  `requests.settlement_wants(kind, choice, stored_values)` before the record is written (its
  `bad_name` is the refusal) and `requests.settlement_sync(project, cycle, record)` after it; a
  `StoreError` from the sync (`except StoreError`, nothing logged) leaves the record standing:
  the next `requests_reconcile` writes the request or raises.
- `S/survey.py` (the slice's): two lines opening `_decision_refusal`, calling 3.1's `hold`; three
  lines in the unmet-precondition return, D1.
- `S/checkpoint.py` (the slice's): `_push_gap(root)` at its one call becomes
  `surveys.push_rows(root, run_id)`; `_push_gap` stays as the body of the step where no remote is
  configured.
- `S/route.py` (the slice's), below `survey-plan`'s R1. R2: the kind test of line 53 becomes
  `kind in ("product", "feature") and route == "standard"`. R3: row 12 reads `_brief_approved(root)
  and cycles.own_spec_status(root, id) in ("", "revise")` (`CL-R2`). R4: `routes.wave_rows(...)`
  before rows 15 and 16: row 10, `feature` with `{amend: true}`; row 14 also when an amendment is
  approved after the plan's `closed` stamp; the spike line, `human` with `args.spikes`.
- `S/status_report.py` (`status`'s; additive): two rows before `# <<< sections`,
  `Section("spec-stale", "vsdd.state.status_spec_stale")` and `Section("rule-errors",
  "vsdd.state.status_rule_errors")`.
- Existing tests that change: the `not_built` cases of `U/test_state_decisions.py` and
  `U/test_cycles_settlement.py` (both choices now settle); in `U/test_route.py` only the cases R2
  to R4 serve. Every other story-path test passes unedited.

**Generated.** None. **Spec files.** `SP/topics/decisions.md`, `SP/commands/decide.md`,
`SP/tables/decision-kinds.toml`: "until the survey holds the waiting unit, both refuse
`not_built`" goes. `SP/tables/routes.toml`: the spike line. `SP/commands/survey.md`: the hold and
D1. `SP/commands/checkpoint.md`: the story push. `SP/topics/status-report.md`: the two problems.
`SP/topics/hook-failure.md` is read back: its sentence on repeated `rule.error` events is now
true.

**Not touched.** `FR/__init__.py` and the frames; `S/{requests,cycles,spikes}.py`; the hook core;
`WF/`, `TW/`, `E/`. **Test support.** `U/survey_plan_project.py` (`survey-plan`'s),
`U/story_ready.py`, `U/state_fixtures.py`; one project path holds a space and `é`.

## 3. Interfaces this unit provides

**3.1 The hold.** `FR.settle.hold(root, cycle, story) -> dict | None` (a function added to
`survey-plan`'s `FR/settle.py`, a named hunk): `requests_reconcile(root, cycle)` first; then the
first `active` request of the cycle whose `decision` is `blocked.<story>` or `spec-gap.<story>`,
as `{request, decision, spike}`; `None` when none. Raises only `StoreCorrupt`. The survey's
refusal for a held story:

| Held by | `ok`, exit | `error` |
|---|---|---|
| A spike request | false, 1 | M3 |
| An amendment request | false, 1 | "story <s> waits on amendment <CR>: /vsdd-factory:feature --amend" |
| Nothing | - | as built (the decision check, then the flush) |

**3.2 `FR.push_rows(root, run_id) -> str`.** Runs the checkpoint table's step `push` and every
row placed after it (`status`'s `push_record`), with an `FR.Ctx` whose `push` is the answer of
`commits.push(root)`; returns the error text, or `""` when the answer is `ok` (`off`,
`no_remote` and `team` are). Never raises: a row that raises is the error "the push row <name>
failed: <exception>".

**3.3 The two status rows** (`ST` 3.3's module form; file reads only).
- `status_spec_stale.problems(root, obj)`: when the latest `spec` decision is stored `approved`
  and `decision_status` reads `stale`: `{code: "spec_stale", text: "the specification changed
  after decision <id> approved it; the next survey opens that decision again, or undo the
  change", fix: "vsdd survey spec"}` (`P3OPS-10` part 3).
- `status_rule_errors.problems(root, obj)`: over `SR.recent_events(events.events_dir_of(os.environ,
  root))` (the two newest daily files; or the events `status` already read, if its build keeps
  them in `obj`), each rule id with `RULE_ERROR_REPEATS = 3` or more `rule.error` events:
  `{code: "rule_errors", text: "the rule <id> failed <n> times since <day>: its last error was
  <detail, 120 characters>", fix: "restart Claude Code; vsdd explain --last shows the block"}`;
  `brief(obj, session_id)` gives one `problems` line naming the rules (HC-3).

**Messages with a remedy.** M3 "story <s> waits on spike <name>: /vsdd-factory:spike open <name>
-- <first body line>"; `ts::remedy` runs it as the refused caller. **Changed promises** (callers
by `grep` at the base): `settle_decision` settles two more choices (`cmd_decide`; `rules-order`'s
`decisions` rule, which relays the store's code); `next_step` gains rows where it answered the
guard (`survey`, `checkpoint`, `status`).

## 4. Interfaces this unit needs

**In the code at the base** (each opened at `4ee27b22`): the functions of 1.2;
`decisions.{decision_status, decisions_list, settle_decision}`; `story_unit.unit_decisions`;
`route._workflow`, `_human`, `_wave_state`, `_plan_closed`.

**Seams,** through real code (all are below this unit).
- `cycles` (`CY` 3.2): `requests.settlement_wants(kind, choice, values) -> str`
  (`amendment`, `spike`, `""`; raises `StoreRefused("bad_name")`), `settlement_sync(project,
  cycle, record) -> dict | None`, `requests_reconcile(project, cycle) -> list[str]`,
  `cycles.own_spec_status(project, cycle) -> str`.
- `registers-spikes`: `spikes.named_entry(project, name) -> dict | None`.
- `survey-plan`: `FR.Row`, `FR.Ctx` with `push`, the checkpoint table's step `push`,
  `routes.before_rows`, `FR/settle.py`, its D9 reopening (`FR.settle` reopens for a frame; this
  unit calls the same function from `survey story`).
- `status`: `SR.SECTIONS`, `Section(id, module)`, `SR.recent_events(events_dir) -> list[dict]`,
  `runs.run_set(push=)`, `FR/row_push_record.py`.
- `hook-core`: `events.events_dir_of(environ, root)` behind `main.events_dir_of`; the event type
  `rule.error` with `rule` and `detail`.

No unit is built at the same time against this one: no cross test. **One home.** Read, never
retyped: the settlement table (`requests`), `decisions.KINDS`, the route's helpers, the event
type's name (`model`'s constant). New shared names: `FR.push_rows`, `FR.settle.hold`,
`RULE_ERROR_REPEATS`.

**Facts about tools.** None new: the unit starts no process. The stale reading rests on
`decision_status` (`records-locks`), which reads the stored digest against the files.

## 5. Design decisions

- **D1** (`SV` D9, question 3 there). A latest `spec` decision stored `approved` that reads
  `stale` is opened again by `survey story` too: in the unmet-precondition return, when
  `spec_approved` is the unmet row and the stored status is `approved`, the survey calls the
  reopening `survey-plan` built and refuses naming the decision. Proof before the record is
  replaced: `SV` 5.3's (the latest, stored `approved`, reads `stale`, its record committed and
  unchanged).
- **D2.** The hold reads requests, not decisions: a settled `open-spike` holds the story until
  `requests_reconcile` marks the request `done` (a closed spike of that name, recorded after the
  request's `received`: `CY` D10).
- **D3.** The sync after the write may fail without undoing the settlement: the record is the
  person's answer; the request is derived and `requests_reconcile` writes it at the next survey.
- **D4.** `push_rows` is a function, not a frame: the story checkpoint keeps its built order and
  gains only the rows placed after `push`, so `status` stores the answer for stories too.
- **D5.** A rule is "repeated" at three `rule.error` events in the two newest daily files: one
  failure is the block's own message; `SP/topics/hook-failure.md` gives no number, so the constant
  is named and the spec file states it.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A request, decision or closure file corrupt | the survey: exit 1 naming the file; the route: a `human` line naming it; `status`: `unreadable` | `ts::corrupt`, `tr::corrupt` |
| `settlement_sync` raises `StoreError` | the settlement stands, exit 0; the next survey's reconcile writes the request | `ts::sync_fault` |
| `name=` of 49 characters, `a.b`, `../x`, with a space | `bad_name`, nothing written | `ts::refused` |
| The event directory absent or unreadable; a line that is no JSON object; a `rule.error` with no `rule` | no problem from this row; `status` core's `unreadable`; skipped | `tc::status_rows` |
| A push row raises; `commits.push` answers `failed` | the checkpoint's `ok` false with the text; the lock released | `tc::push` |

**5.2 Kill points and shared state.** Settling: 1 the decision record, 2 the request. A kill
after 1 leaves a settled decision with no request: `requests_reconcile` at the next survey writes
it (`ts::kill`). The reopening: `SV` 5.2. Nothing else writes.

**5.3 Destructive actions.** Replacing an approved `spec` record (D1): `SV` 5.3's proof, and
`tc::reopen` has it fail (an uncommitted record) with nothing replaced.

**5.4 Text the unit reads but does not control.** Event lines: JSON objects with `type`, `rule`,
`ts`; anything else is skipped; they feed a notice, no grant. A request's first body line is
printed in M3, cut to 120 characters, never run. Closed.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3OPS-14` | 1 the call (the hunk in `S/decisions.py`), 2 the hold (3.1), 3 the route line (R4). 5: `story-rest` | `left-for-builder`: "Built here: 1 to 3; remainder for W2: 5" |
| `P3OPS-10` | 2 the decision opened again by `survey story` (D1); 3 the briefing and status line (3.3) | `fixed` with `survey-plan`'s parts 1, 2 for the frames, 4 |
| `CL-R2` | 3 row 12 (R3). 5: `close-out` | `left-for-builder`: "Built here: 3; remainder: 5" |
| HC-3 (`hook-core`'s finding) | 3.3's second row | `fixed` |

Written here: SS-1 (S3, `survey-build`): the two hunks of `S/survey.py` and the call of
`push_rows` move into `FR`'s tables when the story joins them (SP-F4).

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `ts::spike`, `::amend`, `::remedy` | Rows 1, 2; M3 run as the refused caller | Settle without the sync; hold on a `done` request |
| `ts::hold` | D2 by hand: no request; `queued`; `active` naming another story; `active` naming this one; `done`; a spike closed before `received`, after it | Read decisions, not requests |
| `ts::refused`, `::sync_fault`, `::kill`, `::corrupt` | Row 7; 5.1; 5.2: the request written by the next reconcile, once | Sync before the write; undo the record |
| `tr::rows`, `::corrupt` | Rows 10, 12, 14 and the spike line against the fixtures of `routes.toml`; row 14's clause either side of the plan's `closed` stamp; a `feature` cycle past row 11 no longer meets the guard; 5.1 | Drop the stamp comparison; answer the guard |
| `tr::story_ready` | Row 8: `next_step` over the first real run's project at each step equals the base's answers, typed in the test | R2 without the `standard` test |
| `tc::push` | Row 3 through a real `checkpoint story`: `pushed`, and the run record's `push`; a row after `push` sees `ctx.push`; 5.1's two faults | Call `commits.push` twice; swallow a row's exception |
| `tc::reopen` | Row 4: opened once, the changed files named; a second survey does not open it again; 5.3 | Skip the committed test |
| `tc::status_rows` | Row 6: `spec_stale` only when stored `approved` and stale; 2 events: none; 3: the problem and the briefing line; another rule's events not counted; 5.1 | Count every `rule.error`; `>` for `>=` |

The environment is the template's. No test waits.

## 8. Order of work, and what the builder returns

Before the start: the first real run has passed and its fix round is on the trunk;
`survey-plan`, `status`, `cycles`, `records-locks`, `registers-spikes` and `hook-core` are on the
stack; this plan is corrected for them and for the run.

Order: `ts` with the hunk in `S/decisions.py` and `FR.settle.hold`; the two lines in
`S/survey.py`; `tr` with R2 to R4; `tc` with `FR/push_rows.py`, the checkpoint's call, D1's three
lines; the two status modules and their rows; the spec files, then `python3 -B
rewrite/tools/spec_lint.py`. While working: the three test files with `U/test_route.py`,
`U/test_survey*.py`, `U/test_checkpoint*.py`, `U/test_state_decisions.py`,
`U/test_cycles_*.py`, `U/test_status_*.py`; before reporting, the whole suite once and
`tools/check.py static`, waited for inside the turn. Not to touch: any line of a story-path file
but the hunks of section 2.

Return: the template's seven items; in (3), each existing test edited, by name; in (4), a search
of `rewrite/spec` for `not_built` beside `amend` or `open-spike`.

**Open questions.** For the user (asked once, with `survey-plan`'s question 3): D1 unlocks an
edited specification until it is decided again; or keep approval and lock and only report?
Default: opened again.
