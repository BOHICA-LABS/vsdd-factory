# Resolutions: wave 4, State group

What was decided on `REVIEW-state.md` and written into the four plans (`origin-refusals`,
`origin-report`, `team-claims`, `hub-state`). The plans cite this file as `RS`: section 2 for the
promises between units (`RS` P1 to P11, each normative for the builder that cites it), section 3
for the files two units change and every hunk in another unit's file, section 4 for what the
planning close must carry. The close copies section 2 into `wave-4/ORDER.md` and `../ORDER.md` 6,
and section 3 into `paths.txt`; that could not be done here, where only the four plans and this
file may be written. Paths as in `../ORDER.md`; `SP` = `rewrite/spec`; `FR` = `S/surveys`; `X/` =
`next/tests/cross/`; `RF` = `S/origin_refusal.py` (`origin-report` calls it `OX`); `CM` =
`U/caller_markers.py`; `SR` = `S/status_report.py`; `BL` = `G/baseline.py`; `GW`, `GR`, `GS` =
`G/gate_{wave,release,sweep}.py`. Every plan is under 28,000 bytes and keeps its eight sections.
Planned against trunk `5f43473b` and the stack's top `5e0cf9a3` (`plan-base`); what is said of a
unit on neither is its plan's promise. `REVIEW-gates.md` stood beside this file and was read
(WG4-gates-1, -4, -5); no resolution of another group did.

**Corrected at the planning close** (`RESOLUTIONS.md`; `ORDER.md` holds wherever this file
differs from it). Stage 2 of `hub-state` is cut as the unit `hub-gates` of wave 5 (P11;
`hub-gates.md`): wherever this file says "`hub-state`, stage 2", or names `hub-state` as the
writer of a hunk under `G/`, of `V/flags/plan_checks.py`, of `WF/ingest.js`, of
`U/test_jobs_rest_cli.py::test_repo_refused` or of the five cross tests, read `hub-gates`; the
five tests are `X/test_<provider>__hub_gates.py`, direct and never skipped. `hub-state` waits
for neither `release` nor `flags-jobs`. P5 gained a rule 4 and the terms of the three grants;
P9 says in what order the row reads its two facts. Section 4's items are decided in
`RESOLUTIONS.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG4-state-1 | fixed | One order: `team-claims` first, `hub-state` cut After it, in `S/admission.py::admit`, `FR/units.py`, `G/feature_route.py::_measure` and `SP/commands/{survey,checkpoint}.md` (P1, section 3). `hub-state` places its `site = ...` below `team-claims`' line; both plans say so |
| WG4-state-2 | fixed | `origin-refusals` exports `ALL_CODES`, every code an event may carry, tied to the table by `ms::table_tie`; `origin-report` D5, `F::bound` and `F::no_state` read it, and `C::from_file` asserts `refused` 1 and the code `not_shipped` in both projects (P2) |
| WG4-state-3 | fixed | One name, `do_of`; `not_shipped` with no wording gives `inline`'s text; `F::remedy_is_ox` compares `do_of` with the start of `parts(...)[1]` (P2) |
| WG4-state-4 | fixed | `hub-state`'s row after `usage` only refuses arguments and keeps a site fault on `ctx`; M2 and M4 stop in a row after `marker`, behind `shipped_script`; the order of the two rows after `usage` is stated in both plans and tested (P3) |
| WG4-state-5 | fixed | `hub-state` is After `origin-refusals`, second in `S/preconditions.py`, `FR/steps.py` and `U/test_jobs_rest_cli.py`; its markers come from `story_ready.write_caller` or `CM` (P1, P5) |
| WG4-state-6 | fixed | `origin-report` is the wave's one editor of `status.schema.json` and its spec twin and adds all four properties; `team-claims` hands over its three with the exact text and holds them by a cross test (P6) |
| WG4-state-7 | fixed | By the review's second option: `_fit` gains one loop that shortens every section's counted list before the core's three (`origin-report`'s hunk), so no share has to be budgeted; each key of this wave, and both of wave 3, keeps the convention it reads; `team-claims`' cross test fills the keys at their caps; the briefing's line is cut at 160 characters and tested beside other problems (P7) |
| WG4-state-8 | fixed | The proposed bound cannot hold: for `platform_unrecognised` the table's own `told` and `do` end the start line near character 663 (737 with no marker), and the unit may not shorten the table. The survey's `error` now leads with the remedy (`lead`), so the code and the whole `do` end within 560 characters for every code; u15 holds that head against a 700-character error. The cap of `workflow-result` stays (P4) |
| WG4-state-9 | fixed | The rule every script is held to is stated with its number (P4); a failing script on the stack is its owner's fix round before `origin-report` seals, and the return list is information. The stack holds `story.js` alone today. The promise's text for the Workflows group is section 4, item 4 |
| WG4-state-10 | fixed | By the second option, as `REVIEW-gates.md` WG4-gates-1 words it: `hub-state` adds `treejob.Scope.repo`, makes no `flags` row per member, runs its gate tests with flags off and writes the cross test that a hub gate with flags on fails "in a hub" (P9). The Gates group states the other side (section 4, item 5) |
| WG4-state-11 | needs-a-person | The plan now names Q1 to Q3 as needs of the fence with what it codes against (P5). The grant itself is three rows of `paths.txt` that only the orchestrating session can write; without Q1 the unit cannot land |
| WG4-state-12 | fixed | `origin-report` reads `step` (P2) |
| WG4-state-13 | fixed | `hub-state`'s `init --hub` refuses a clone with team use on (M10, `i::refused`); `team-claims` tells a hub by layout or entry, a superset of `VH.is_hub` (P8) |
| WG4-state-14 | fixed | The refused survey's `next.args` carries `repo` when `--repo` was given (P3) |
| WG4-state-15 | fixed | `origin-report`'s findings are ORP-1 to ORP-7; its old OR-5 is ORP-5, reworded for P4 |
| WG4-state-16 | fixed | `hub-state` writes OR-2 and OR-3 with its own spec edits and records the parts of `D36-8` and `D36-10`; `team-claims` writes ORP-1; each shared spec file has its order (section 3) |
| WG4-state-17 | fixed | The new row stands: `delivery.hub`, lines `delivery.hub.<name>[.<role>]`, as the master's unit row gives `hub-state` one row in `doctor`'s delivery section; `delivery.branches.hub` reads `skipped` and names `delivery.hub`; HS-7 gives T1 the ids (P10). The sentence of `wave-4/ORDER.md` 2 is the close's to correct |
| WG4-state-18 | fixed | Every hunk in a file that is no row table is named in section 3. `S/sync.py` stays off the additive list: `team-claims` is its one writer this wave and its four rows are a named hunk |
| WG4-state-19 | fixed | The product files of each stage are listed (P11); stage 1 leaves every gate file unchanged and `t::hub_refused` holds the story gates' refusal meanwhile. Whether stage 2 is cut as `hub-gates` stays the close's choice (section 4, item 6) |
| WG4-state-20 | fixed | The three suite-wide properties are rules for every unit above `origin-refusals` (P5); each of the other three plans cites them |
| WG4-state-21 | fixed | `team-claims` keeps `survey_plan_project.caller_key`; the switch at the cut is struck (P5) |

## 2. Promises

**P1. The order of the group, and the files two units change.** Stack order: `origin-refusals`,
`origin-report`, `team-claims`, `hub-state`. The After edges that hold it:

| Unit | After (this wave) | Why |
|---|---|---|
| `origin-report` | `origin-refusals` | It reads P2's and P4's names; `../ORDER.md` 6 |
| `hub-state` | `origin-refusals` | `S/preconditions.py`, `FR/steps.py`, `U/test_jobs_rest_cli.py`; every run command of its tests needs a marker judged shipped (P5) |
| `hub-state` | `team-claims` | `S/admission.py::admit`, `FR/units.py`, `G/feature_route.py::_measure`, `SP/commands/{survey,checkpoint}.md` |
| `hub-gates` (5; was `hub-state`, stage 2) | `hub-state`, `team-claims`, `release`, `flags-jobs` | `BL`; `G/env.py::_launch_locked`, the rows of `GW`, `GR`, `GS` and the tests of WG4-gates-5; `G/feature_route.py::_measure` |

`team-claims` waits for no unit of this group: what it needs of `origin-refusals` and of
`origin-report` is held by its two cross tests. `origin-report` and `hub-state` do not wait for
each other. Beyond this wave `hub-state` is After `survey-build`, `config-set`, `jobs-rest` (the
master) and, asked of the close, `survey-upkeep`, `team-sync`, `rules-bash`, `spike-walled`; it
meets `gate-release`, `gate-sweep`, `flags-plan` and `wf-ingest`, not on the base at its cut, by a
cross test it writes. Each unit of this wave is planned against the plan of the unit below it, not
against code, and is corrected for what was built before it is cut.

The story-path statements, by file (rule 2: no statement by two units; the second is cut After):

| File | First | Second (`hub-state`) |
|---|---|---|
| `S/admission.py` | `team-claims`: in `admit`, after the `not_holder` check, the added statement `claims.admit_claim(root, cycle, story, run)` | In `admit`, below that line: `site = SH.unit_site(...)`; `_config(root)` becomes `site.config`; `branch_exists` and `target_of` take `site.git`; `create_story(..., repo=site.name)`. Also `require_story`, `_wave_closed` |
| `FR/units.py` | `team-claims`: `admit_units` (the claim's state before the adoption call) | `cycle_units` (the stories of the run's repository) |
| `G/feature_route.py::_measure` | `team-claims`: before the comment "5.2's order", the `spec` claim | Stage 2: the two `hub` refusals go |
| `S/preconditions.py` | `origin-refusals`: `check` gains `origin=LEFT_OUT` and the branch after `hooks_alive` | `_commands`' `load`; the `ROWS` entry `layout_hub` |
| `FR/steps.py` | `origin-refusals`: the `check(...)` call of `survey_preconditions` gains `origin=` | `survey_usage` (the hub `Refuse` goes), `survey_begin` |
| `BL` | `release`: `NAMES`, `SOURCES`, one statement of `create` and, if WG4-gates-2 is taken, one of `load` | Stage 2: the six `closure_*` calls, `_baseline_safe_segment`, `load`'s signature, `_detached` |
| `G/env.py::_launch_locked` | `flags-jobs`: its statement after `record = _product_record(...)` | Stage 2: the tree and the configuration are the site's |

**P2. The codes, the remedy and the event** (`origin-refusals` provides; `origin-report` reads).
- `RF.EVENT_REFUSED = "origin.refused"`.
- `RF.ALL_CODES: tuple[str, ...]`: every code an event may carry: the keys of `RF.CODES` (among
  them `unjudged` and `session_cleared`), then `not_shipped`. `ms::table_tie`: it equals the
  `[code.*]` names of `SP/tables/script-origin-codes.toml` and `session_cleared`. A reader that
  wants "is this a code" asks `ALL_CODES`, never `CODES`, which leaves `not_shipped` out because
  that code has four wordings.
- `RF.start_line(workflow="", subject="") -> str`.
- `RF.do_of(code, *, workflow="", subject="", wording="") -> str`: the code's `do` with the start
  line written in, exactly as `RF.parts(...)[1]` begins for a verdict of that code. For
  `not_shipped`, `wording` is `file`, `changed`, `install` or `inline`; `""` gives `inline`'s,
  which is the start line alone and is also `file`'s. `origin-report` asks with the code alone:
  no event holds the verdict's `keys` or `name`.
- The tie both units test (`ms::parts`; `F::remedy_is_ox`): for a verdict of each code (for
  `not_shipped`, one whose `keys` hold `scriptPath`; for `unjudged`, no verdict),
  `RF.parts(verdict, workflow="story")[1]` begins with `RF.do_of(RF.code_of(verdict),
  workflow="story")`. No test asserts that `start_line(...)` is a substring of a remedy: the
  function drops its full stop and changes the case of its first letter.
- The event `origin.refused`, by `RF.event_fields`: `check` (`open`, `run`, `store`); `code`, one
  of `ALL_CODES`; `run` (the factory run, or `""`); exactly one of `command` (the command's words)
  and `step` (the step's name); `state` only when a verdict came; `workflow` only when the start
  line names one; beside them the log's own `ts`, `session_id` and `agent_type`. `origin-report`'s
  `newest.what` is `command`, else `step`.
- Test support: `CM.write(root, *, session_id, agent_id="", agent_type="", cwd=None,
  origin=<shipped>) -> key`, `CM.shipped()`, `CM.verdict(state, **keys)`.
- `C::from_file` (`origin-report`): a copy and an edited copy, both started with `scriptPath`, each
  refused by the real survey in its own project: `refused` is 1 and `codes[0].code` is
  `not_shipped` in both, and the lines are equal once `newest.ts` is replaced.

**P3. The rows of a survey at a hub.** `_load` sorts the modules of `FR` by name, so of the rows
after `usage`, `hub_usage` (`FR/row_hub.py`, `hub-state`) runs before `judge` (`FR/row_origin.py`,
`origin-refusals`).
- `hub_usage` may raise only the dispatcher's `Refuse` (M1, M3, M5, M6, M9: exit 2). For those it
  reads `factory.toml` and the arguments, nothing else. It then computes the site and the scopes
  (`ctx.site`, `ctx.scopes`); a `HubError` or `ArtifactError` there is kept as `ctx.site_fault`. It
  never raises `Stop`, reads no marker, writes nothing and starts no process.
- `judge` is then the first row that can stop a survey: a caller not judged shipped ends there
  with `project_ready`, `hooks_alive` and `shipped_script` listed, exit 1.
- `hub_site`, a row after `marker`, raises `Stop` for a kept fault: M2, M4, and the texts of
  `bad_path` and `not_a_repository`; exit 1, nothing written.
- So any caller is told exit 2 for a bad `--repo`, and a caller not judged shipped is told
  `[origin/<code>]` and never M2 or M4: nothing asks it to edit a story or to clone a repository,
  and `origin.refused` is written.
- `origin-refusals`' `next` on that refusal is `{kind: "workflow", command: <workflow>, args}`;
  `args` holds `subject` when one was given and `repo` when `args.repo` is a string that fits
  `[A-Za-z0-9][A-Za-z0-9._-]{0,63}` (never echoed otherwise). Until `hub-state` lands `--repo` is
  refused at `usage`, so `origin-refusals` tests it on `judge` directly.
- `hub-state`'s `f::refused`, each with a marker of `CM.write(..., origin=CM.verdict(
  "not_shipped"))` after the same input was accepted from a shipped one: (1) `survey wave` with no
  `--repo`: exit 2, M3; (2) `survey story` for a story whose member is not cloned: exit 1,
  `shipped_script` unmet, the error holds neither M4 nor "status --fix", `repos/` is unchanged,
  one `origin.refused` event; (3) `survey wave --repo api`: `next.args.repo` is `api`; (4)
  `rows_after("survey", "usage")` names `hub_usage` before `origin-refusals`' row.

**P4. The refused survey's `error`, and what every script returns.** A workflow's result keeps 600
characters of `summary` (`P/schemas/workflow-result.schema.json`; `WF/story.js` cuts there). Most
refusals do not fit: built for a workflow and a 64-character subject, the messages of the codes
table run from about 600 to about 1,000 characters before the row names that stand in front of
them, and `platform_unrecognised`, the code a newer Claude Code gives every run, is over 870 at
any subject. So the remedy must stand first in what a script passes on.
- `RF.lead(origin, *, workflow="", subject="") -> str`: the message's own sentences with the
  remedy moved to the front: the tag `[origin/<code>]`, the filled `do` of this verdict (its own
  wording for `not_shipped`), then `told`, then parts 3 and 4. `RF.LEAD_CHARS = 560`.
- The survey's `error` on this refusal names each unmet row: `hooks_alive: <its detail>` when
  there is no marker, then `shipped_script: <lead>`. The row's `detail` stays `RF.message(...)`,
  the four parts in the table's order.
- `ms::fits` (`origin-refusals`): for every state but `shipped`, each wording of `not_shipped`,
  `unjudged` and `session_cleared`; each workflow of the manifest and none; a 64-character
  subject; a marker and none: in that `error` the tag stands before the `do`, and the `do` ends at
  or before character `LEAD_CHARS`. Measured from the codes table as it stands: 544 at most
  (`unjudged`, no marker, an eight-letter workflow).
- **The rule every shipped script is held to** (`origin-report` 3.5; u14, u15): the first
  argument of a `workflow()` call is a quoted literal `'vsdd-factory:<roster name>'`, and the name
  `workflow` stands nowhere else in code but as a property or an object key. At a survey with `ok`
  false and no `run_id` the script returns at once `status: 'blocked'`, a `summary` that holds the
  first 560 characters of the survey's `error`, and `next` as given; it starts no other step, no
  checkpoint and no child, and does not ask again when the answer names its `workflow`.
- `OC.HEAD = 560` and `OC.REFUSED_ERROR`, 700 characters shaped as the real error; `F::remedy_is_ox`
  holds `OC`'s `HEAD` to `RF.LEAD_CHARS`.
- Sealing: u14 and u15 run over every shipped script in `origin-report`'s own run. A script on the
  stack that fails is its owner's fix round before `origin-report` seals; a script that lands above
  it meets both tests in its own run. Today the stack holds `WF/story.js` alone, and its
  `why.slice(0, 600)` passes.
- Spec: `origin-refusals` writes the `error`'s form into `topics/script-origin-routes.md`;
  `origin-report` words O-SCRIPT in its own table as "the head of the survey's `error`".

**P5. Markers, the fence, and three rules for every unit above `origin-refusals`.**
- Needs of the fence (`wave-4/ORDER.md` closes the test project builders to all). Q1: form F1 in
  `U/story_ready.py::write_caller`, `U/gate_project.py::_write_caller` and
  `U/state_fixtures.py::caller_marker` (the body becomes one call of `CM.write` with the same
  session, agent id and type, the verdict shipped), and the two case projects added to
  `TH/rule_projects.py`. Q2: forms F1, F3 and F4 in the tests of other units that the first full
  run shows refused, a closed class whose members the builder returns. Q3: one autouse fixture in
  `T/conftest.py` that makes the suite's default verdict of `store_step` shipped; `st::door` and
  `st::fresh` hold the product's default, `None`, against it. `origin-refusals` codes against all
  three being granted.
- A test of any unit takes its markers from `CM.write`, directly or through those builders, and
  never writes a marker file by hand. `team-claims`' `caller` is `survey_plan_project.caller_key`,
  which goes through `story_ready.write_caller`: right whichever of the two units lands first.
- Rule 1 (`rn::light`): a fresh `vsdd status` imports no module of `vsdd.rules`. No status
  section, store hook or dispatcher path imports one at module level.
- Rule 2 (`lk::switches`): every option of every run command, set against a marker not judged
  shipped, exits 2 with the state directory unchanged. An option added to a run command does
  nothing when it is parsed.
- Rule 3 (D6): in the suite a `store_step` call that passes no verdict stores; a test that wants
  the product's refusal puts the default back as `st::door` does.
- Rule 4 (added at the close, WC4-6): once `origin-refusals` is on a unit's base, a test of that
  unit that sends a step identity through the hook runner adds `OS.SHIPPED_ROW` to its entries
  (form F3) and `**OS.session(...)` to its payload (form F4). A test written before that, on a
  base without `origin-refusals`, is brought to the same forms as a member of Q2's class.
- The grants, as the orchestrating session ruled them (`ORDER.md` 1.2). Q1 as planned. Q2 as a
  class by form: the builder applies only F1, F3 and F4 and returns the list of files; the
  orchestrating session reads each member and sanctions it as a hunk at the unit's report; a
  change of another form is refused and named. Q3 on a condition: the fixture stands only
  beside `lk::store_calls`, a test of the unit that reads the plugin's source and holds that
  every product call of `store_step` passes `origin=`.

**P6. `status.schema.json`: one editor, four properties.** `origin-report` edits
`P/schemas/status.schema.json` and `SP/schemas/status.schema.json`; no other unit of the wave
does. It adds `origin` (its 3.2) and, handed over by `team-claims`, these three, verbatim but for
the file's own indentation, none of them in `required`:

```json
"work_claims": {
  "type": "array",
  "description": "Team use: the work claims in the mounted state, this clone's first; each one scope, cycle, name, email, clone, label, at, run, mine, unreadable. Cut from the end to 1,500 bytes, then a count.",
  "items": { "type": "object" }
},
"work_claims_more": {
  "type": "integer",
  "minimum": 0,
  "description": "Work claims past those listed."
},
"sync": {
  "type": ["object", "null"],
  "description": "Team use: this clone's last sync (clone, label, how, state, at, ahead, error, newer_plugin, and the lists unpublished, unknown, aside, settled, each beside a count); null without a clone record."
}
```

`team-claims` is the wave's one editor of `survey` and `checkpoint-result`. Its cross test
`X/test_origin_report__team_claims.py` skips, naming this promise, until the shipped schema
declares `work_claims`: (1) what `status_claims.collect` and `team-sync`'s `status_team.collect`
answer, with nothing and at their maxima, put into a valid status object, passes the shipped
schema; a `work_claims` that is a string, a `work_claims_more` of -1 and a `sync` that is a list
do not; (2) P7's case.

**P7. The object's bound and the briefing.** A section bounds its own key (1,500 compact bytes:
`sync`, `flags`, `hub`, `work_claims`, `origin`) and keeps one convention: what may be cut is a
list that stands beside an integer `<name>_more` in the same object, at the top level or inside
the section's object. They do: `work_claims` and `work_claims_more`; `origin.codes` and
`codes_more`; `hub.members` and `members_more`; `sync`'s four lists and `flags.stories`
(`../wave-3/RESOLUTIONS-state.md` P8). `origin-report` adds one loop to `SR._fit`, between `def
size()` and `changed = True`, changing no line that is there:

```python
    core = {key for key, _counter in order}
    while size() > OBJECT_BYTES:
        found = None
        for holder in (obj, *(v for v in obj.values() if isinstance(v, dict))):
            for key, value in holder.items():
                if holder is obj and key in core:
                    continue
                counter = holder.get(f"{key}_more")
                if (isinstance(value, list) and value
                        and isinstance(counter, int) and not isinstance(counter, bool)):
                    length = len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
                    if found is None or length > found[0]:
                        found = (length, holder, key)
        if found is None:
            break
        _length, holder, key = found
        holder[key].pop()
        holder[f"{key}_more"] += 1
```

While the object is over the bound, the longest counted list of a section loses its last entry
and its counter rises; only when no such list holds an entry do `stories`, then `problems`, then
`decisions` shorten, as built. A section's lists go first because what a person must act on is in
the core's three: left as it was, `_fit` would drop every problem and half the open decisions of
a team project before it dropped one of thirty claims. An object with no section key fits exactly
as before, so `status`'s tests stand unedited.

`F::fit` (`origin-report`), through `SR.fit`, by hand: an object under the bound is untouched;
over it, a top-level counted list, one inside an object and `origin.codes` shorten, longest first,
each counter rising by what left, and no story, problem or decision leaves while one of them
holds an entry; with them empty the three shorten as built; a list with no counter, a counter
that is `True` and a dict are untouched. `team-claims`' cross test (P6): a team project with
thirty claims, the core's three lists full and `sync` at its maxima: `bin/vsdd status --json` is
under `OBJECT_BYTES` and passes the schema, `work_claims_more` counts what left, and the core's
lists are whole while a claim is still listed.

The briefing keeps 12 lines and 1,200 characters and drops from the bottom, and a section's
problem stands after the core's. `origin-report` cuts its `fix` at `FIX_CHARS = 160`. `B::line`'s
two cases: with two rules' repeated `rule.error` problems before it, the `origin_refused` line is
in the briefing, whole; with ten other problems the briefing is inside its limits, holds the
project, driver and Next lines, and `vsdd status --json` still lists `origin_refused`.

**P8. A hub and team use.** Team use at a hub is not designed. `team-claims` tells a hub as
`project.layout == "hub"` or any `[[repo]]` entry, read from the configuration it already holds;
that is `VH.is_hub` or more, so a hub with no entry is refused too. Its `take` answers `refused`
and its `switch_refusal` M-SWITCH with the remedy `vsdd config set team.enabled false`.
`hub-state`'s `init --hub` on a project whose file has `team.enabled` true exits 2 with M10 and
writes nothing (`i::refused`; `i::remedies` runs the remedy, after which the same command prints
its block). `team-claims` expects that refusal and builds none of it.

**P9. The `flags` check at a hub** (the State side of `REVIEW-gates.md` WG4-gates-1).
- `hub-gates` makes no `flags` row per member. It adds `treejob.Scope.repo: str = ""`, and each
  per-member run of `gate wave`, `gate release` and `gate sweep` sets it to the member's name.
  `scope.root` stays the hub's root in a member's run.
- `flags-jobs` decides "in a hub" from two facts, read in this order: `getattr(scope, "repo",
  "")` is not empty; or the project's own configuration at the root,
  `config.load(<scope.root>/.factory/factory.toml)`, reads layout `hub`. It never decides from
  `scope.config`, which in a member's run is a view whose `layout` is `single`. In a hub its
  row fails "cannot measure: in a hub"; the per-repository form is `hub-run`'s (FJ-7).
- `hub-gates`' gate tests run with `[flags]` off. `X/test_flags_jobs__hub_gates.py`, written by
  `hub-gates`, a direct test: at a hub with `[flags]` on, each of the three gates, run through
  `GH.sites`, fails with that failure and none passes.

**P10. The doctor's lines at a hub.** `hub-state` adds the row `Check("delivery.hub", "delivery",
"vsdd.doctor.checks_hub:members", needs="config")`: `delivery.hub.<name>` for a member's state and
`delivery.hub.<name>.<role>` for D38's lines over its view. `doctor`'s line `delivery.branches.hub`
changes from `unmeasured` to `skipped`, its summary naming `delivery.hub`. HS-7 gives T1 the ids
for `SP/commands/doctor.md`.

**P11. `hub-state`'s two stages.** Their product files are disjoint, so the close may cut stage 2
as a unit `hub-gates`.
- Stage 1, all but the gates. New: `V/hub.py`, `S/hub.py`, `S/status_hub.py`,
  `V/doctor/checks_hub.py`, `FR/multi.py`, `FR/row_hub.py`. Hunks: `S/worktrees.py`,
  `S/admission.py`, `S/preconditions.py`, `FR/steps.py`, `S/route.py`, `V/project.py`,
  `H/fingerprint.py`, `R/merge_guard.py`, `S/locks.py`, `S/cmd_init.py`, `SR`,
  `V/doctor/table.py`, `S/status_checks.py`, `S/status_fix.py`, `V/doctor/checks_delivery.py`,
  `S/{spikes,cmd_cycle,toolchain,mount}.py`, `FR/{ingest,wave,verify,maintain,units}.py`,
  `R/auto_allow.py`, the corpus. Tests: `v`, `i`, `t`, `l`, `f`, `r`, `s`, `k`, `h`,
  `U/hub_project.py`, and the landed cases of those modules.
- Stage 2, the gates. New: `G/hubgate.py`. Hunks: `G/gatelib.py`, `BL`, `G/env.py`,
  `G/cmd_env.py`, `G/{gate_wave,treejob,gate_ingest,feature_route,gate_plan,schedule}.py`, `GR`,
  `GS`, `V/flags/plan_checks.py`, `WF/ingest.js`. Tests: `g`, the five cross tests, and the
  landed cases of those modules. `g::ingest` and `g::cross_hold` test stage-1 code
  (`FR/ingest.py`, the `feature` hold of `FR/row_hub.py`) that only a gate of stage 2 can reach.
- Meanwhile, with stage 1 alone: `WT.detached` with no `repo` raises `WorktreeError("hub")`, so
  `gate red` and `gate green` at a hub end not attempted with M8; `t::hub_refused` runs both
  through `bin/vsdd`. Every other gate, `env start`, `feature route` and `gate plan` keep the
  refusal they have, their landed hub cases unedited. Stage 2 turns that half of
  `t::hub_refused` into `g::story`.
- Spec files: `commands/{env-start,gate-red,gate-green}.md` with stage 2, the others with stage 1.
- Cut as `hub-gates`, stage 2 is After `hub-state`, `team-claims`, `release`, `flags-jobs`,
  `gate-release`, `gate-sweep`, `flags-plan` and `wf-ingest`, and its cross tests are direct ones.
- Decided at the close: it is cut, as a unit of wave 5 (`ORDER.md` 9.1). Two things moved with
  the cut. `g::ingest` and `g::cross_hold` stay `hub-gates`' tests through the real gates, and
  `hub-state` gains `f::ingest` and `f::cross_hold`, which hold the same stage-1 code through
  the survey and the checkpoint alone. `SH.baselined` is stage 1's reader of a member's
  baseline; `BL`'s writing under that name is stage 2's.

## 3. Files two units change, and hunks in another unit's file

For `paths.txt`. The story-path files are P1's table. The rest:

| File (owner) | Unit: hunk |
|---|---|
| `SR` (`status`; additive) | Rows: `origin-report` `Section("origin", "vsdd.state.status_origin")`; `team-claims` `Section("claims", "vsdd.state.status_claims")`; `hub-state` `Section("hub", "vsdd.state.status_hub")`. Statements: `origin-report` the loop of P7 in `_fit`; `hub-state` `_waves` reads `SH.wave_parts` |
| `V/doctor/table.py` (`doctor`; additive) | Rows: `origin-report` `Check("origin.report", "origin", "vsdd.doctor.checks_origin_report:report", needs="project")`; `hub-state` P10's |
| `V/doctor/checks_delivery.py` (`doctor`) | `hub-state`: the hub branch of `branches` (`skipped`), and `branches` over a member's view |
| `P/schemas/status.schema.json`, `SP/schemas/status.schema.json` (`status`) | `origin-report`: P6's four properties |
| `P/schemas/{survey,checkpoint-result}.schema.json` and their spec twins | `team-claims`: `elsewhere`, `hand_commits`; `sync`, `not_pushed`, `uncommitted` |
| `S/status_rule_errors.py` (`survey-story`) | `origin-report`: the line `one_line = _one_line` |
| `TW/universal.test.mjs` (`prelude`) | `origin-report`: appended at its end, the import and u14, u15 |
| `C/dispatch.py::main` (closed but for this hunk) | `origin-refusals`: the `run_gate` call after `_needs_check` |
| `S/steps.py::store_step`; `R/step_results.py::check`, `_store` | `origin-refusals`: the keyword `origin`, the door; `_origin_refusal`; `_store` passes `origin` |
| `T/conftest.py` | `origin-refusals`: Q3's fixture |
| `U/story_ready.py`, `U/gate_project.py`, `U/state_fixtures.py`, `TH/rule_projects.py` (builders) | `origin-refusals`: Q1 |
| `TH/cases/step-results.toml`, `TH/test_step_results.py::call` | `origin-refusals`: the project and session of each case with a step identity, two cases added; form F3 |
| Tests the first full run shows refused | `origin-refusals`: Q2's class of forms; likely `U/test_registers_spikes_{seam,support}.py`, `U/test_jobs_rest_cli.py`, `TH/test_{spike_bounds_support,rules_order_results,status_clear}.py`, three files of `X/` |
| `U/test_jobs_rest_cli.py` (`jobs-rest`) | `origin-refusals` first: its marker writer, form F1. `hub-state` second: `test_repo_refused` |
| `S/sync.py::ROWS` (`team-sync`; not additive) | `team-claims`: four rows, `early`, `switch`, `local`, `carried` |
| `S/adoption.py::RULES` (`survey-upkeep`) | `team-claims`: the rules `here` and `elsewhere` |
| `S/store.py::write_via_tmp`, `S/runs.py::run_require`, `S/cycles.py::cycle_open`, `S/commits.py::record_kinds` | `team-claims`: `_claim_guard`; `_bind_claims`; the decorator `_claimed_opening`; the row `work-claim` |
| `R/gate_guard.py::HUMAN_ONLY` (`gate-guard`) | `team-claims`: `"claim take"`, last |
| `V/policy/walls.toml`, `[callers].author`; `U/test_policy.py` | `team-claims`: `"claim release"`, last; `expected["author"]` |
| `team-sync`'s `sv:claims` (`U/test_team_sync_survey.py`); `survey-upkeep`'s `ad::claims` (`U/test_survey_upkeep_adopt.py`) | `team-claims`: the first patches `sync.claims_built` for its M-CLAIMS half; the second takes a key that is none of the three |
| `S/locks.py`, `S/cmd_init.py`, `S/status_fix.py`, `S/status_checks.py` | `hub-state`: `lock_join`; `--hub`, `--member`; `Repair("hub_members", ...)`; `_check_hub` and its id go |
| `S/worktrees.py`, `S/mount.py::state_remotes`, `R/merge_guard.py`, `H/fingerprint.py`, `WF/ingest.js` | `hub-state`: the fence's named hunks, each after the wave-3 unit that writes the file first |
| `S/route.py`, `V/project.py`, `S/{spikes,cmd_cycle,toolchain}.py`, `FR/{ingest,wave,verify,maintain}.py`, `R/auto_allow.py` | `hub-state`: its 2 and 3.6 to 3.9 |
| `G/{gatelib,cmd_env,gate_ingest,gate_plan,schedule,treejob}.py`, `GW`, `GR`, `GS`, `V/flags/plan_checks.py` | `hub-state`, stage 2: the hub and `--repo` refusals become 3.8; `PLAN_CHECKS` gains `("H-REPO", ("both",), GH.plan_rows)`, last; `schedule._wave_fixed` reads `SH.wave_parts`; `treejob.Scope.repo`. In `GW`, `GR`, `GS` `flags-jobs`' rows are other lines and come first |
| `S/preconditions.py::ROWS` | `hub-state`: `layout_hub` |
| `TH/cases/ordinary-commands.toml` (additive) | `hub-state`: `hub-state-1` to `hub-state-3` |
| `FR/` (rows found by module) | `origin-refusals`: `row_origin.py` (`judge`, after `usage`). `team-claims`: `row_team_claims.py` (`claim` after `begin`, `answer` after `answer`; checkpoint `bind` after `run`, `release` after `notify`). `hub-state`: `row_hub.py` (`hub_usage` after `usage`, `hub_site` after `marker`, rows after `begin` and `answer`; a checkpoint row after `assess`), `multi.py` (the frame) |

**Landed tests `hub-state` edits, one case each** (the hub case, found by `grep -n hub`). On the
stack: `U/test_{init_detect_cli,status_checks,cycles_cmd,cycles_toolchain,gate_plan_route,
doctor_delivery,survey,gate_wave_cli,route,registers_spikes_open,baseline_ingest}.py`;
`U/test_jobs_rest_cli.py::test_repo_refused`; `TH/test_rules_order_guard.py::test_hub`;
`TH/test_hook_core_fingerprint.py::test_tf_examples` (the fingerprint now holds `repo`);
`X/test_config_set__hook_core.py::test_tuples_partition_the_configuration` (its 18 and 9 become
reads of the tuples). Of units not on the base, six test names: `fr::refused` (`survey-build`);
`cli::usage` (`gate-release`, and `gate-sweep`'s test of that name); `cli::hub_refused`
(`gate-sweep`); c7 and f5 (`flags-plan`); `open::survey` (`wf-ingest`). In `U/test_gate_release_cli.py::test_usage`,
`U/test_gate_sweep_cli.py` and `U/test_gate_wave_cli.py`, which `flags-jobs` edits too
(WG4-gates-5), `hub-state` is second.

**Spec files two units write.**

| File | First | Second |
|---|---|---|
| `SP/commands/survey.md`, `SP/commands/checkpoint.md` | `team-claims`: `elsewhere`, `hand_commits`, `limits.stories_per_run`, the claim after the lock; `sync`, `not_pushed`, `uncommitted`, the claims a checkpoint removes | `hub-state`: `--repo`, the table of its 3.6, `multi`; in `survey.md` also OR-2's sentence of D2 (the listing on a `shipped_script` refusal) |
| `SP/tables/preconditions.toml` | `hub-state` alone: `layout_hub`, and OR-2: the common precondition gains "and the call is a step of a run of a shipped script" | - |
| `SP/topics/state-api.md` | `hub-state` alone: `lock_join`, and OR-3: `store_step(project, result, agent_type, head, *, agent_id="", origin=None)`, refusing `not_shipped_run` | - |
| `SP/topics/status-report.md` | `team-claims` alone: its claim lines (`D33-19`), and ORP-1: "The status object gains `origin` ([[schema:status]]); `launches` is null unless `vsdd status` was called with a caller marker." | - |

`origin-refusals` records `D36-8` and `D36-10` as `left-for-builder` with OR-2 and OR-3 as the
remainder; `hub-state` records those parts in its own outcome file, so both findings are whole
when `hub-state` lands.

## 4. What the planning close must carry

1. **The order.** P1's four After rows into `../ORDER.md` 6 and `wave-4/ORDER.md`; `hub-state`'s
   waits on `origin-refusals` and `team-claims` are new, the two on `release` and `flags-jobs`
   are `REVIEW-gates.md`'s.
2. **`paths.txt`.** Section 3, and P1's table for the story-path files, each with the test that
   holds it (the plans' section 2). `S/sync.py` does not join `additive-files.txt`.
3. **The fence** (WG4-state-11). The grant of Q1 to Q3 of P5, as rows of `paths.txt` with the
   class of forms last, and P5's three rules into `wave-4/ORDER.md` 1.
4. **The Workflows group.** P4's rule as a promise of every `wf-*` unit of waves 3 and 4
   (`spec.js`, `plan.js`, `ingest.js`, the spike and discover scripts; `wave.js`, `verify.js`,
   `maintain.js`, `feature.js`): their plans are checked against it now, since none of their
   planners saw it. A plan that cuts the survey's `error` shorter than 560 characters, or asks the
   survey again, fails u15.
5. **The Gates group.** P9: `flags-jobs` reads "in a hub" as P9 says and `r::hub` takes both
   forms; `release` and `flags-jobs` are first in `BL` and `G/env.py`; the two hunks of each test
   file of WG4-gates-5 are named.
6. **`hub-gates`.** Whether stage 2 of `hub-state` is cut as a unit of its own (P11 gives its
   files and its After set). The plan builds either way.
7. **`wave-4/ORDER.md` 2.** Its sentence "`hub-state`'s lines go under it" is replaced by P10.
8. **Units of wave 3.** At the landing of `team-sync` and `flags-plan`, their keys are read
   against P7's convention (a list beside `<name>_more` in the same object); a key that differs
   is a hunk of a fix round. `team-claims`' N1 and N2 are asked of `team-sync`.
9. **The spec round.** OR-1 before `origin-refusals` is cut. Then OR-4 (the codes table: D7,
   `lead`, the empty `<tested>`), OR-5, ORP-2, ORP-3, ORP-4, ORP-5 (`workflow-result`'s cap of
   600 against O-SCRIPT's words), ORP-6, HS-1 to HS-7, TC-1 to TC-4.
