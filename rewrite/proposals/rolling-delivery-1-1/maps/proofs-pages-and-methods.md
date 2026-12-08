# Map: proofs, pages and methods (what proves and what describes waves in 1.0)

Area: `proofs-pages-and-methods`. Written for the designer of rolling delivery (release 1.1). It changes
nothing in 1.0: every change named below is a change of 1.1.

## 0. What this map is, and what was read

**Read whole:** the two files of the owner's words (`user-row-114.the-row-alone.txt`,
`user-row-114.the-relayed-answer.txt`); the five proof scripts under
`next/tests/e2e/proofs/scripts/`; `next/tests/e2e/proofs/script.py`, `driver.py`, `run.py`, `record.py`;
`next/tests/e2e/team_run.py`; `next/tests/team/scenarios.py`; the method `methods/review-wave.md`; the skill
`skills/drive/SKILL.md`; the spec pages `README.md`, `conventions.md`, `topics/waves.md`, `workflows/wave.md`,
`topics/wave-script.md`, `commands/gate-wave.md`, `commands/plan-schedule.md`, `commands/story-new-fix.md`,
`commands/claim-take.md`, `workflows/story.md`, `tables/preconditions.toml`, `tables/routes.toml`,
`tables/limits.toml`, `tables/work-claim-scopes.toml`, `tables/team-delivery-more-checks.toml`,
`topics/run-lock.md`, `topics/prelude-run-stories.md`, `topics/team-claims.md`, `topics/story-admission.md`,
`records/closure.md`, `packaging/proof-greenfield.md`, `packaging/proof-brownfield.md`,
`packaging/proof-team-run.md`, `skills/drive.md`.

**Read in the parts that name a wave** (found by `grep -i wave`, then the passage read): `green_checks.py`
(lines 1-330, 330-800, 940-1380, 1960-2480, 2560-2718), `brown_checks.py` (lines 1-930, 1100-1280,
2020-2305), `tests/e2e/probe.py` (lines 555-800, 1108-1126), every method, agent, skill and user page that
names a wave, and every file of `rewrite/spec` that names a wave (162 files; the passages, not the whole
files, except those listed above).

**The tree read:** the working tree of the repository `vsdd-factory` (the product under `next/`, the
specification under `rewrite/spec/`; every path below is relative to that repository. A bare
`topics/…`, `commands/…`, `workflows/<name>.md`, `tables/…`, `records/…`, `schemas/…`, `packaging/…`,
`packages/…`, `rules/…`, `artifacts/…`, `config/…`, `skills/<name>.md` and, in 1.11 and 1.12,
`agents/<name>.md` is a page under `rewrite/spec/`. A bare `methods/<name>.md`, `skills/<name>/SKILL.md`,
`assets/…` and, in 1.8 and 1.9, `agents/<name>.md` is a shipped file under `next/plugins/vsdd-factory/`.
`docs/…` is `next/docs/`; a bare `tests/…` is `next/tests/…`; the judges (`green_checks.py`,
`brown_checks.py`), `script.py`, `driver.py`, `run.py` and `record.py` are under
`next/tests/e2e/proofs/`, and `team_run.py` and `probe.py` under `next/tests/e2e/`) at `git rev-parse HEAD` =
`d66579128a91296d104258877586a93b7e54200d` (branch `rewrite/v1`), on 2026-12-07. Line numbers are of that
tree. The owner's row names the landed trunk `5ea4ac367c9a…`; this map did not compare the two.

**Not done:** no test, no proof, no session and no product command was run. Product code under
`next/plugins/vsdd-factory/py` and `workflows/` is another reader's area: it was opened only to confirm a
name a judge imports (section 4 says which).

**Words.** "The rule" below is 1.0's rule that a wave closes before the next opens. "The judge" is a
`*_checks.py` file. "Counted" means a failed check makes the proof fail. A claim marked *inferred* is
this reader's reasoning, not a sentence of the tree.

---

## 1. What 1.0 does in this area

### 1.1 The five proof scripts name no wave

`next/tests/e2e/proofs/scripts/green.toml`, `brown-ingest.toml`, `brown-bare.toml`, `brown-import.toml`,
`brown-hub.toml`. None holds the word "wave", none uses the condition `waves=passed`, none names a wave
gate or a wave close. Every phase's goal is `goal = ["next=done"]`; the only other conditions used are
`expect = ["condition=ready"]`, `expect = ["open=brief"]` and (import) `expect = ["condition=ready",
"next=workflow"]`. Every phase is driven by the default drive text `/vsdd-factory:drive`
(`script.py::Phase.__init__`, line 470). `[answers]` approves `brief`, `spec`, `plan`, `release` and
`merge`. Caps: `[caps.drive]` is 20 USD (cheap) / 80 USD and 420 minutes a session; `[total]` 60/250 USD
(green, ingest, hub), 40/150 (bare), 25/80 (import); `max_turns = 60`.

So the scripts reach waves only through the product: the drive session reads `vsdd status --json` and
launches what `next` names. A script proves waves only through what the judges read afterwards.

### 1.2 The script grammar and the driver

- **`waves=passed` exists in the grammar and is used by no shipped script.**
  `script.py::parse_condition` (lines 119-148) accepts exactly `condition=<word>`, `next=<kind>[:<command>]`,
  `open=<kind>`, `cycle=open|none` and `waves=passed` (line 146). `script.py::condition_holds` (lines
  155-175) reads it from the status object: `waves = (status.cycle or {}).waves or {}` and answers
  `bool(waves) and all(state == "passed" for state in waves.values())` (lines 172-174). The same grammar
  serves `--until` (`run.py::_check_until`, line 340). The refusal text of a `next` condition spelled with
  a path names the wave command as its example: `"status prints the bare name: write next={name}:wave"`
  (line 137).
- **The driver's no-progress guard reads the wave map.** `driver.py::_fingerprint` (lines 953-961) is the
  JSON of `[status.next, the open decision ids, cycle.id, cycle.waves, the heads]`. `_repeat_guard` (lines
  964-976) stops the run `no_progress` when a `drive` act meets the fingerprint its last `drive` act met.
- **The driver plays one session at a time.** `driver.py::_play` (lines 769-884) is one loop: a snapshot
  (`vsdd status --json` plus every branch and tag head, `Driver.snapshot`, lines 242-264), then the first
  row that applies: a fault; an opening row; the phase goal; an answerable decision (typed as
  `/vsdd-factory:decide <id> <words>` into the driving session with `--resume`, `play_decide`, lines
  350-361); `next.kind == "workflow"` (a new session prompted with the phase's `drive`, its expected
  workflow `next.command`, `play_drive`, lines 363-369); else `needs_person`. Each session is one
  `tests.e2e.probe.run_attempt` (`_session_turn`, lines 396-441); the probe carries `agent_budget=900`
  (`_probe`, line 112).
- **The watch** (`Driver.watch`, lines 686-700) gives every open pull request of the delivery double a
  passing `ci` check (`_watch_pulls`, lines 706-715) and copies `.factory/local/evidence/**/*.json` and
  `.factory/local/runs/**/*.json` under `<run>/kept/` (`record.py::KEEP`, line 27; `_watch_keep`, lines
  717-732). The judges read step records from `kept/runs/`.
- **A release is never approved unverified.** `driver.py::_release_not_verified` (lines 916-941) stops
  `needs_person` unless the release decision's question begins with `the cycle is verified at ` and its
  packet holds no line `- the review loop did not converge`.

### 1.3 The record and the run command

`run.py` and `record.py` name no wave. `record.py::build` (lines 42-97) writes `proof.json`: the script's
path and sha256, the commit the plugin was copied from, the turns, the folded origin verdict
(`record.py::origin_of`, lines 167-189, through `tests/e2e/origin_driver.py::judge`), the counted checks.
Exit 0 only when the origin is `passed` and every counted check passed (`record.py::ok_of`, lines 234-239).

### 1.4 The greenfield judge: which checks name a wave

`green_checks.py::CHECKS` (lines 2696-2712), in order: `record`, `driver_ok`, `hooks_healthy`, `caps`,
`sessions`, `three_decisions`, `config_by_code`, `scaffold_alone`, `driver_resumed`, `route_done`,
`feature_delta`, `feature_effect`, `prompts_wave`, `escape_rate`, `agent_starts`. All are counted but
`agent_starts`. A check that cannot measure answers `not measurable: …` with `ok` false
(`_not_measurable`, line 154), so it fails the proof.

Five checks and two texts name a wave:

| Check | Function, lines | What it reads | What it requires |
|---|---|---|---|
| `scaffold_alone` | `_check_scaffold_alone`, 979-1040 | The product cycle's plan closure (`vsdd.state.cycles.closure_read(project, cycle, "plan")`), its `waves` map; the story file of the first wave's one story (`vsdd.gates.planlib.story_meta`, `impl_method`); the event log's `step.recorded` lines | `waves` not empty (else not measurable); the FIRST key of `waves` holds exactly one story; that story's implement method is `repo-setup`; walking the event log in file order, every `step.recorded` line of workflow `story` that comes before the first `step.recorded` line of workflow `wave` whose `subject` is that first wave id has that story as subject; at least one such story step exists; such a wave line exists |
| `driver_resumed` | `_check_driver_resumed`, 1043-1123 | `decision.recorded` and `workflow.launched` lines of the event log; the taken merge decisions (`_taken_merges`, 696-738) | After each taken `merge.<story>` decision's line the next `workflow.launched` line is the drive session's, is not a resume, and its `workflow` is exactly `wave` (line 1090); on the lines that remain, the launches after the three decisions are `spec`, `plan`, `release` in turn, by the drive session, never a resume |
| `prompts_wave` | `_check_prompts_wave`, 2185-2218, over `_prompts_figure`, 2095-2172 | `workflow.launched` lines whose `workflow` is `wave`; the attempts and subagent transcripts of the launching session; `step.recorded` lines by `agent_id` | EXACTLY ONE session launched `wave` (line 2108; otherwise the error `"<n> session(s) launched wave"`, not measurable); the project's scope is `extended`; that session was started with no `--allowedTools`; every agent of the session holds a transcript. The count is the session's `permission_denials` plus the refused step calls of agents whose `step.recorded` workflows are `wave` or `story` (line 2155), each once by `(agent, tool_use_id)`; refusals of other workflows' steps are `prompts.other`. It fails above `--max-prompts` (default 0) and, at any ceiling, on a refusal of a command a method names (`METHOD_NAMED`, 2002-2006) |
| `escape_rate` | `_check_escape_rate`, 2283-2298, over `_escape_rate`, 2255-2280, and `_findings_of`, 2228-2252 | The step records under `<run>/kept/runs/**/steps/*/*/*.json`; the perimeter rows `vsdd.state.verdicts.PERIMETERS[name]` for `PERIMETER_NAMES = ("story", "wave", "release")` (line 67) | For EACH of the three perimeters at least one `done` review record with a `pass` whose `step.workflow` and `step.method` are a row's (else `"no review record of <name>"`, not measurable). A finding escaped when it was first raised at `wave` with scope `unit`, or at `release` with scope `unit` or `integration`; scope `spec` is not counted. Fails only above `--max-escape` when one is given |
| `agent_starts` (not counted) | `_agent_starts`, 2301-2341 | The plan closure's `waves`; `step.recorded` lines | A figure per wave id: the distinct agents of the wave's own lines (workflow `wave`, subject the wave id) and of its stories' lines, split per story |

Texts: `_not_shown` (lines 2441-2460) prints `"no holdout evaluation at a wave's gate or at verify: a
product with nothing to start has no evaluated hidden scenario in 1.0"`; the help of `--max-prompts`
(lines 2662-2664) says `"the ceiling of the wave session's prompt count"`.

Checks that name no wave but fix the shape rolling delivery meets:

- `sessions` (`_check_sessions`, 332-460): the build phase holds exactly one turn whose prompt is
  `/vsdd-factory:drive`; no other session types the drive skill but the feature phase's one driver row.
- `three_decisions` (`_check_three_decisions`, 493-578): `brief`, `spec`, `release` settled `approved`
  by the drive session, typed in that order; beside them only merge decisions the dependency rule opened
  (`_dependency_reason`, 634-640), each typed once between `spec` and `release`.
- `route_done` (`_check_route_done`, 1155-1196): the snapshot after the release decision reads `next.kind
  == "done"`, no cycle, the driver `off`.
- `record` (`_check_record`, 162-198): the script played is `scripts/green.toml` with the digest
  `SCRIPT_SHA256` (line 84). A changed script is no proof until the constant moves
  (`tests/cross/test_proof_drivers__proof_green.py` holds the two equal).

### 1.5 The brownfield judge: which checks name a wave

`brown_checks.py::CHECKS` (lines 2035-2077), by run: run 1 `brown-ingest`, run 2 `brown-bare`, run 3
`brown-import`, run 4 `brown-hub`. Every check is counted.

| Check (run) | Function, lines | What it reads | What it requires |
|---|---|---|---|
| `new_lint_fails` (1, B3) | `check_new_lint_fails`, 644-695 | Every closure of every cycle whose `workflow` is `wave` (`vsdd.state.cycles.closures_list`, line 661); its `stages` entries keyed `gate-r<k>` (`stages()`, 240-250, `_ROUND`, line 86); each stage's `state`, `sha` and `findings` keys | Each wave closure holds at least one `gate-r<k>` stage; some stage is `failed` with a finding key ending `/lint` at a commit where the marked file stood byte for byte (`stood`, 350-358); and a LATER round of the same wave closure is `done`. A failed round with no findings is not measurable ("findings trimmed") |
| `inherited_passes` (1, B2) | `check_inherited_passes`, 586-641 | Every closure of every cycle (any workflow), its `gate-r<k>` stages | Every cycle closed with a version; every failed `/lint` stage stood at the mark; the lint report still holds the baseline's identities |
| `readiness_scheduled` (2, B7) | `check_readiness_scheduled`, 834-907 | The first cycle's plan closure `waves`, or on a fast route the feature closure's `readiness-<need>` stages | For `harness` and `ci`: exactly one chore story of the need's method, and it is a member of some wave of `waves`, or admitted (`planlib.admitted_by`), or named by its readiness stage |
| `hub_wave_closes_with_both` (4, B13) | `check_hub_wave_closes_with_both`, 1220-1267 | The last cycle's stored delta (`cross_repo`), its plan closure `waves`, `vsdd.state.hub.wave_parts(root, cycle, wave)` | ONE wave of the plan closure holds every cross-repository story (`_the_cross_wave`, 260-275: none, or several, is a failure `_WaveChoice`); `wave_parts` answers a part for each cross member with `state == "closed"`; each cross story is delivered (`delivered`, 297-317: story done, closure `closed`, position `delivered`) |

Also: `_lint_findings` (466-492) runs lint itself because, as its docstring says, "only the wave and
release gates measure lint"; `_not_shown` (2087-2111) carries the same two sentences as the green judge
(a seam test holds the two equal); `check_fast_story_delivered` (789-827) and
`check_import_feature_delivered` read no wave: they read admission (`planlib.admitted_by`), delivery and
ancestry of `delivery.merged_sha` on the integration head. `check_record` (113-141) holds each script to
`SCRIPT_DIGESTS` (lines 69-74).

### 1.6 The team proof

**The one run through the platform**, `next/tests/e2e/team_run.py`:

- Three sessions on two clones (`_SESSION_ORDER = ("a", "b", "b-wave")`, line 58): A types
  `/vsdd-factory:story S-1.01` and B types `/vsdd-factory:story S-1.02` at once; when both have ended, B
  types `/vsdd-factory:wave` (`main`, lines 449-458, "D2: the wave session starts when both story sessions
  have ended"; `_session_probe`, 660-689; `_workflow_of`, 528-529). `--only stories` leaves the wave
  session out. `_link_wave_root` (821-828) gives the wave session a run directory whose `project` is a
  link to B's root.
- The stories are read from the fixture's wave: `_stories()` returns
  `_overlay()["plan"]["waves"]["W-01"]` (lines 115-116); the overlay
  `next/tests/team/fixtures/two-stories/overlay.toml` holds `[plan.waves] "W-01" = ["S-1.01", "S-1.02"]`.
- `_refuse_platform` (749-770) refuses the run unless the plugin source holds `workflows/story.js` and,
  when the wave session runs, `workflows/wave.js`.
- `CHECKS` (lines 390-396): `session_ended`, `named_workflow_ran`, `tier_applied` (each per session,
  from the probe), `runs_overlapped`, `no_refused_write`.
  - `named_workflow_ran` is `tests/e2e/probe.py::check_named_workflow_ran` (lines 561-602): the last
    attempt of a session holds EXACTLY ONE run record, whose `script` and the file at `scriptPath` are the
    plugin's `<workflow>.js` byte for byte, and whose status is `completed`; an earlier attempt holds at
    most one record.
  - `check_runs_overlapped` (156-227) reads the remote's state branch: for each story, the commit that
    added `cycles/<cycle>/claims/story.<story>.json` is an ancestor of the commit that removed the other
    story's claim. A claim never added or never removed is not measurable (failed, counted).
  - `_check_no_refused_write` (280-344): none of `CLAIM_CODES = ("claim_not_held", "claim_held",
    "claim_lost", "claim_held_elsewhere")` (line 73) in a line of either clone's event log, in a tool
    result of any session's transcripts, or in the `problems` of `vsdd status --json` run on each clone
    after the run.
- `_seed_double_checks` (851-857) pre-passes pull requests 1 and 2 only.

**The scenarios**, `next/tests/team/scenarios.py::CHECKS`: scenario 33 is `["T-WAVE"]`, 34 is
`["T-NOTICE", "T-ITEMS", "T-GAP", "T-NEVER"]`. The table is tied to the page
`rewrite/spec/packaging/proof-team.md` and to the four check tables by
`next/tests/lint/test_proof_team_page.py` (`test_checks_is_the_pages_brackets`,
`test_checks_hold_every_check_of_the_four_tables`). The page's sentences: 33, "A wave on a team. With four
free stories and a limit of two, A's wave run claims two and B takes the others; with the agent budget
set so that one story fits, A claims one and starts that one; a run with nothing left but stories held
elsewhere returns `partial` and names the holder; the clone that holds the cycle claim when all are in
runs the gate [T-WAVE]"; 34, "A hand commit on the integration branch. C pushes one that breaks a test.
The wave gate lists it, fails on the new failure and offers a fix unit that names it; …"; 37, "… a
different one closes the story `unreviewed` and becomes a `hand:` item of the wave; …". T-WAVE's unit
test is `next/tests/unit/test_team_delivery_wave.py`.

`TESTED_FILES["groups"]` names six files (`test_proof_team_claims.py` … `test_proof_team_refs.py`); none
of the six stands under `next/tests/team/` in the tree read (section 4).

### 1.7 The tests that hold the judges, the scripts and the pages

- **Break rows.** Each judge has a table of mutations a test must catch:
  `next/tests/unit/proof_green_breaks.json` (140 rows; rows B7, B11, B14, B22, B50, B56, B64, B81, B102,
  B111, B119 name a wave in their `old` text or in their reason), `proof_brown_breaks.json` (a wave on 19
  lines, rows not listed here), `proof_drivers_breaks.json` (none),
  `proof_team_1_breaks.json`. A row is `{id, file, old, new, tests, why}`; `old` must stand in the file
  (`next/tests/lint/test_breaks_rows_stand.py`, name read, file not opened). A changed check moves its rows.
- **Fixtures write a wave map.** `next/tests/e2e/fixtures/load.py::make_ready` (lines 150-202) closes the
  plan closure with `record["waves"] = …` from the overlay's `[plan.waves]`; the overlays
  `story-ready`, `story-behind-flag` and `two-stories` each hold `[plan.waves]`.
- **The user pages are held to headings.** `next/tests/lint/test_docs_user_pages.py::SKELETON` holds
  `concepts.md` to the `##` headings "The specification chain", "Stories and waves", "Tests before code",
  "Review and convergence", "Holdout scenarios", "Spikes", "Glossary", in order.
- **A method's `## When` names only steps a script builds.** `next/tests/lint/test_when_step_names.py`
  harvests the step names of the shipped scripts and holds every step-shaped token of every method's
  `## When` to them.
- **The roster.** `next/tests/lint/roster.toml` `[workflows]` holds `wave = { calls = ["story"] }`; its
  comment: "wave, feature, verify, maintain and multi call story, and story calls none … a workflow
  another workflow calls may hold no workflow() call of its own". `next/CLAUDE.md`: "Adding or removing
  an agent, skill or workflow also means editing `tests/lint/roster.toml`."

### 1.8 The methods an agent reads (`next/plugins/vsdd-factory/methods/`)

Nine of the 77 method files name a wave (`decompose`, `story`, `review-stories`, `review-wave`,
`review-story-diff`, `holdout-eval`, `security-review`, `ui-review`, `holdout-scenarios`). The sentences
that carry the rule, or lean on it:

- `decompose.md` line 11: "the readiness chores in `E-0`, each alone in a wave before every other story:
  no story owes a declared dependency on one." Line 12: "stories that write the same module declare an
  order between them by `depends_on` unless their dependencies already place them in different waves".
  Line 25 (Do not): "Assign waves: the tool computes them."
- `story.md` line 12: "Stories that write the same module declare an order between them by `depends_on`
  unless their dependencies already place them in different waves; no story owes a declared dependency on
  a readiness chore, which stands alone in a wave before every other story." Line 27 (Do not): "Plan
  waves: the tool computes them."
- `review-stories.md` line 7 (Inputs): "the waves as scheduled, where the task gives them". Line 14: "two
  stories of one wave that write the same files with no order declared between them, counted wave by wave:
  for each wave of two or more stories one `coverage` entry, its `item` the wave's id, its `note` the files
  the stories share or the key of the finding (a readiness chore stands alone in a wave before every other
  story and no story is admitted before it is delivered: no story owes a declared dependency on one)"; and
  "a criterion that needs what a story depending on it, or a story of a later wave, is to deliver" is a
  blocking finding. Line 16: for the plan-level clauses "the `repro` is the plan's own evidence, quoted:
  … and, where the task gives it, the wave as scheduled."
- `review-wave.md` (whole file, 32 lines): "The `review-adversary-l<loop>-p<pass>` step of a `wave` gate.
  From round two, the fix commits only are given." Inputs: "The integration worktree; the commit range and
  the diff patch; the stories of the wave; the contracts; the deferred findings, with their keys; the review
  rules; the claims to verify." Step 2: "Where the stories meet: a call against a definition another story
  changed; one thing defined twice; shared state; an error crossing the seam unhandled." Step 3: a deferred
  finding still there keeps its owner: "the wave's fix story is of the kind that owner builds". Step 5:
  `scope` `integration` (`unit`: one story alone at fault; `system`: only the whole product shows it). A
  `hand:<12 hex>` item is `checked` only when the patch was read.
- `review-story-diff.md` line 14: a finding the story's own stages cannot fix is deferred with scope
  `integration`: "the story's loop hands the rest to the wave, whose fix story is of the kind that owner
  builds."
- `holdout-eval.md` line 4: "The `review-holdout-b<i>-l<loop>-p<pass>` step of a `wave` gate and of a
  `verify`"; line 11: "A product started for a wave or a system runs the commit named; the step that needs
  it starts it, and none relies on one an earlier step started."
- `security-review.md` line 4 and `ui-review.md` lines 4 and 12: their steps "of a `wave` gate and of a
  `verify`"; `ui-review.md` repeats the start sentence.
- `holdout-scenarios.md` line 4: "a `plan` run's schedule fix, when the plan gate names a wave with no
  hidden scenario."

### 1.9 Agents, skills and assets

- `agents/story-writer.md` line 19: "You write `depends_on` and `priority`, never a wave plan: the tool
  computes the waves." `agents/adversary.md` line 41 lists the method `review-wave`.
  `agents/holdout-evaluator.md` line 3 (description): "Use for the holdout rounds of a wave gate and a
  verify."
- `skills/retro/SKILL.md` lines 4 and 13: the scope is "`last run`, `wave <N>` or `release`".
- `skills/drive/SKILL.md` names no wave, and is the loop that plays them one after another: step 3's
  `workflow` row, "Call the Workflow tool with exactly two keys … At the run's end take `next` and
  `progress` from its result, do step 4, come back here"; step 4, "Count the runs in a row whose result
  does not say `progress: true`. At two, run `vsdd driver off`"; step 6, "Start nothing that `next` did not
  name." Its description: "Runs the factory pipeline from where it stands, one workflow after another,
  until a person is needed." It is typed once in the greenfield proof and is the session whose prompts
  the proof counts.
- `assets/design-system/constraints.yaml` line 11: "Custom CSS reviewed at wave gate for potential token
  creation".
- No template names a wave. There is no `commands/` folder in the plugin: the commands a person types are
  the skills and the workflows.

### 1.10 The user pages (`next/docs/`, `next/README.md`)

- `docs/concepts.md` lines 17-24, under the heading "Stories and waves": "A wave is a set of stories that
  are safe to run beside each other; the plan schedule layers the waves so that what a story depends on
  lands first. Waves are delivered one after another, and a wave's checks run on the integration head
  when its stories are in." Line 11: "the plan cuts the specification into stories and lays them into
  waves". Line 32: "the evidence a story's wave shows is measured against the tests that existed before
  the implementation did". Line 48: "When the waves have run, the holdout scenarios are demonstrated
  against what landed". Glossary, line 76: "gate — a measured check a run must pass: red, green, spec,
  plan, wave, release, demo, ingest."; line 81: "wave — a set of stories delivered together, and the
  checks run after it."
- `docs/architecture.md` lines 29 and 35-36: "the plan workflow cuts it into stories and layers the
  waves"; "the wave checks on the integration head after a wave".
- `docs/running-the-pipeline.md` lines 21-23, 54-58 ("It ends with the schedule stored and the first wave
  queued"), 60-63 ("### /vsdd-factory:wave — Builds one wave: it delivers the wave's stories, then runs
  the wave gate to convergence. You hear from it when a story's decision is yours."), 131 (multi: "the
  integrate stage closes the wave over every member's part"); the "Driving" section describes
  `/vsdd-factory:drive` and names no wave.
- `docs/configuration.md` line 22 and `docs/troubleshooting.md` line 73 name the wave gate in passing.
  `README.md` line 7: "the plugin's workflows carry it through stories and waves".
- `docs/reference/` is generated by `tools/gen_reference.py` from the tree (never edited): `workflows.md`
  (the `wave` workflow's meta, "Run after the plan is ready. With no argument it takes the next open
  wave."; verify's "a cycle whose wave is closed"), `cli.md` (`vsdd gate wave --wave <WAVE> [--repo]
  [--settle]`, `vsdd status --wave <W>`, `vsdd story new-fix --wave <WAVE>`, "layer the waves …"),
  `configuration-keys.md` (`limits.stories_per_wave_run` default 24, `evidence.wave_demo`), `skills.md`,
  `agents.md`.

### 1.11 The specification: the pages that STATE the rule

Each row is a page of `rewrite/spec` with the sentence. These are the places a delta of 1.1 must answer
one by one.

| Page | Sentence (line) |
|---|---|
| `workflows/wave.md` | "Preconditions: the plan is ready; the baseline check passed; every earlier wave is closed; `[commands]` is configured" (12-13; again as the survey stage's Gate, 24-25). "A wave whose own gate waits on a decision (`finding.<wave>`, opened when the gate loop reached its cap) is not closed, and no later wave starts, because nothing more should be built on an integration head that has failed its gate. The route's first answer is then "human" with that decision; it does not return `wave` for a survey that would refuse." (120-123). "A story that waits on its own decision … does not hold its wave: `--settle` moves it, with its dependents, to a later or trailing wave, the wave gates and closes without it, and the next wave starts with every story that does not depend on it." (116-119). "The survey precondition "every earlier wave is closed" and the route's "could run" test are one function. A scenario test holds the second case: a wave gate at its cap gives a route of "human" with that decision on the first try." (125-127). "`done` (next is the next wave or `verify`)" (131). The section opens: "One rule, written here, in the route table and in [[topic:human-stops]]." (114) |
| `tables/preconditions.toml` | wave: "The plan is ready; the baseline check passed; every earlier wave is closed; [commands] is configured" (25). story: "the story is admitted (it is in an open wave, or a fast route or a fix round admitted it); its dependencies are delivered" (29). verify: "every wave is closed, or the cycle has no plan … and every story admitted to it is delivered" (34). The named rows: "`story_admitted` (the story is in the open wave, or its closure carries `admitted_by`), `dependencies_delivered` (every `depends_on` story holds `delivery.merged_sha`) … `baseline_check` (the plan closure carries `waves`), `earlier_waves_closed` (each key of `waves` sorting before the subject's wave is closed)" (75-79) |
| `tables/routes.toml` | "A story waiting on its own decision does not stop later waves; a wave whose gate is waiting on a decision does ([[workflow:wave]])." (19-20). Rows: "a spec-gap decision was settled amend and nothing else in the open wave can run" → `feature with amend` (101); "every unit of the open wave that could run is held by its active settlement request" → human (139); "a wave is open, or a later wave has runnable stories" → `wave` (147-148, with the hub comment 149-160: `args.repo` is the first member "whose part of the open wave is not closed"); "all waves closed (or, in a cycle with no plan, …)" → `verify` (163). The mode summary: "greenfield `brief` -> stop `brief` -> `spec` -> `plan` -> `wave` -> `verify` -> stop `release`" (39-40) |
| `commands/gate-wave.md` | "Nothing is measured while a story of the wave is pending: the pending stories are named, and the measurement waits for them." (30-31). "With `--settle` it first moves stories that wait on a person to a later wave, together with their dependents, when no delivered story depends on them, creating a trailing wave if this is the last one" (34-35). "Only the wave that is open is measured" (36). "a wave whose own gate waits on a decision is not closed, and no later wave starts." (100-101) |
| `topics/human-stops.md` | "These are queued, not blocking: the blocked unit waits, and the route continues with every other unit that does not depend on it. The one exception is a wave whose own gate waits on a decision, which holds the waves after it" (76-78) |
| `workflows/verify.md` | "Preconditions: a cycle is open; every wave is closed, or the cycle has no plan …" (21-23) |
| `workflows/story.md` | "the story is admitted (it is in an open wave, or a fast route or a fix round admitted it); its dependencies are delivered" (19-21) |
| `workflows/multi.md` | "Waves are project-wide (the plan's wave map covers every story), but a wave is built and gated repository by repository, since each `wave` run takes the lock of one repository and branch. … A wave is closed when every repository that has stories in it has closed its part, and the survey's "every earlier wave is closed" reads that." (96-101). The integrate stage runs when "… a wave of the cycle is closed or the verification readiness holds" (66-67) |
| `topics/team-use.md` | "One thing is put in a row: the cycle-level runs of one cycle (`spec`, `plan`, `feature`, `wave`, `verify`, `release`), which all take that cycle's `cycle` claim. That is a choice, and it costs no parallel work: the pipeline's own preconditions already let only one of them run at a time in a cycle, since each wave needs the one before it closed and `verify` needs them all." (78-82) |
| `tables/work-claim-scopes.toml` | cycle scope, `why`: "One at a time in a cycle means one clone drives a wave and its gate, one writes the plan, one verifies, one releases. The pipeline's own preconditions already order these runs one after another within a cycle, so the claim takes no parallel work away" (72-77) |
| `topics/team-claims.md` | "One clone at a time drives the wave, because the `wave` run holds the cycle claim; the gate is run by whichever clone holds it once every story is delivered, descoped or moved" (91-93) |
| `packaging/proof-team-run.md` | "a wave run holds the cycle and a standalone story its `story.<id>`, so two wave runs never overlap (D2)" (18-19) |
| `rules/tests-first.md` | "## Wave order needs no hook of its own — The old `validate-wave-gate-prerequisite` blocked a dispatch for a later wave while an earlier wave's gate was pending. In 1.0 the tool creates a story's worktree only when the story is ready …, a builder can write project code only inside a story worktree (`story_only`), and the tool refuses to close a wave without its evidence. An agent started out of order has nowhere to write." (114-120) |
| `topics/run-lock.md`, `records/lock.md` | "Every run that can merge into the integration branch takes the same scope, so a standalone `story` run and its wave exclude each other" (run-lock 21-22; lock.md 23). "A second run on the same scope gets `ok: false` with the holder" (23-24). Team section: "The lock stays on the clone and keeps one clone to one run; nothing in it changes." (124-125) |
| `topics/workflow-shape.md` | "Once preconditions pass, the survey takes a lock scoped to the repository and branch the run writes. A second run that would write the same branch is refused." (109-111) |
| `commands/plan-schedule.md`, `workflows/plan.md`, `artifacts/toolchain.md` | "`vsdd plan schedule` puts the scaffold story alone in the first wave, so every other story starts after the build and test commands exist." (plan-schedule 25-27; plan.md 145-146; toolchain 55). The layering: "puts each unplaced `repo-setup` chore alone, then each `toolchain` chore alone, by id; then a wave takes the stories whose dependencies are done or placed earlier, by priority then id, up to `limits.stories_per_wave_run`" (plan-schedule 37-40) |
| `skills/drive.md` | description: "Runs the factory pipeline from where it stands, one workflow after another, until a person is needed."; "It lives in the main session because a workflow may nest only one level." |
| `packaging/proof-greenfield.md` | "the scaffold story runs alone in the first wave" (30) |
| `packaging/proof-brownfield.md` | "the cross-repository change yields one story per repository and the wave closes when both repositories' parts close." (39-40) |

### 1.12 The specification: the pages that DEPEND on the rule

These do not state the order, but their text is true only while a cycle has one open wave at a time, or
they use the wave as the unit of a gate, a survey, a claim, a status, a limit or a measure. Grouped; each
with the phrase that binds it.

**The wave as a stored thing**

- `topics/waves.md` (whole, 38 lines): "A wave is a group of stories built in parallel. The wave is the
  one plan fact not in a story file"; membership in `cycles/<cycle>/units/plan.json`; progress and gate
  rounds in `units/wave.<W-NN>.json`; in a hub `wave.<W-NN>.<repo>.json`, "the wave is closed when every
  one of them is"; "the assignment of each hidden scenario to the earliest wave that covers its
  contracts"; the survey's `config.frame.fix_stories`; "Whether a story is in progress is derived: its
  wave is open and it is not done".
- `records/closure.md`: `wave.W-02.json` (10); the plan closure's `waves` map, "A wave the map holds with
  no story is the footprint of a move" (25-28); "A wave's record holds its gate rounds,
  `stages.gate-r<k>`, each with its stories (ids), its failed checks, `needs` and the cut findings of a
  failed round" and the hub parts under subject `W-NN.<repo>` (29-34); `flaky` (47); "A story's
  `admitted_by` says how it became ready: `plan`, or the run that admitted it" (49-50).
- `schemas/closure-record.schema.json` (`waves`, 108-110; 137), `schemas/wave-gate-data.schema.json` (a
  pointer to the shipped schema), `schemas/evidence-record.schema.json` (the gate names; "Wave records:
  the base the wave measured from …", 50-87), `records/evidence.md` (25-29), `records/holdout-evaluation.md`
  ("`wave.W-01-1.json` for a wave, so a story's evaluation is under its story's claim and a wave's under
  the cycle's", 26-27), `records/baseline.md` (59-60, 81-86, 124: the green, wave and release gates
  compare against the baseline), `tables/identifiers.toml` (Wave, `W-NN`, "Per cycle, by vsdd plan
  schedule", 155-158), `conventions.md` (71: `.worktrees/_integration/` "for wave and release gates";
  145: `W-NN`), `topics/stored-and-derived.md` (23-27), `topics/computed-status.md` (21: "A story is
  `ready` … The plan's closure places it in a wave, or a run's closure records its admission"),
  `topics/state-api.md` (72-74), `artifacts/story.md` (20-22: "The wave is the one fact not in the story
  file"), `commands/list.md` (44-45: "the in-progress status of a story that the plan's waves place").

**The wave as the unit of the status, the briefing and the route**

- `topics/status-report.md` and `schemas/status.schema.json`: `cycle.waves` — "Gate status of each wave:
  `open`, `gating`, `passed`. A wave is `passed` when its wave closure is closed, `gating` while that
  closure stands open, `open` with none yet; `passed` is the only passing value." (limit 60 waves);
  `cycle.wave` — "Counts for the open wave"; `stories` — "The open wave's stories with their positions"
  (30 listed); `running` — "The live run the first non-stale lock entry holds … One"; the key `wave` that
  `vsdd status --wave W` adds. (`script.py::condition_holds` and `driver.py::_fingerprint` read
  `cycle.waves`.)
- `commands/status.md` (`--wave W`; "the open wave's stories with their positions and computed
  statuses"), `topics/briefing.md` (the sample: "Build: wave W-02, 3 of 5 stories delivered, 1 blocked.",
  "Running: wave W-02, started 14:02 in this session. Do not start it again.", "When the running workflow
  returns, start the command in `next` with the Workflow tool and repeat", "Next: /vsdd-factory:wave"),
  `rules/session-briefing.md` (44: the session "adds no count and no claim of its own about other stories
  or the wave").

**The wave as the unit of a gate, a review perimeter and a fix round**

- `topics/gates.md`: "The gate names are eleven: `red`, `green`, `demo`, `spec`, `plan`, `wave`,
  `release`, `ingest`, `contracts`, `integration`, `sweep`." (18-19); what the `wave` job runs (27-33).
  Note: the gate named `integration` is the hub's cross-repository gate (`commands/gate-integration.md`),
  not the wave gate, although the wave script names its gate step `integration-r<k>`.
- `topics/verdicts.md`: the perimeter table, row "wave | wave | `review-wave` adversary;
  `security-review` security-reviewer; `ui-review` ui-reviewer | architect | `rounds` | implicit" (33);
  "A wave and a release are measured rows: their passes carry the rotation's holdout scores and their
  rounds come from the wave and release gates" (36-37); "Loops are read by workflow and subject" (39-40).
- `topics/convergence.md`: "A story review reaches `unit` findings. A wave reaches `unit` and
  `integration`. Release reaches those and `system`." (28-29); "The design gets at least three independent
  fresh looks at every change before release, one at each perimeter, each with a wider view: the story
  review against its contracts, the wave review of how stories fit together, and the system review in
  `verify`." (93-95); the measured checks at the wave and release perimeters (109-).
  `topics/prelude-converge.md` (26: `wave: ['unit', 'integration']`), `topics/glossary.md` (89, 94, 134),
  `overview.md` (33: "three widening perimeters (story, wave, release)"; 88: "At every point of no return
  (merge, closing a wave, opening a decision, publishing) the tool checks the evidence again"),
  `decisions.md` D9 (105-106: "one clean review pass on the final commit at each perimeter (story, wave,
  release)"), `topics/trust-layers.md` (38), `topics/workflow-shape.md` (18).
- `commands/story-new-fix.md`: "`vsdd story new-fix --wave <id>`, `--verify` or `--maintain`" (14); "`--wave`
  serves a run whose workflow is `wave` and whose subject is the wave id … `--round` names the origin the
  fix stories' titles carry (`wave:<W>:r<k>`, `verify:r<k>`, `maintain`)" (33-36).
- `commands/gate-release.md` (24-32: the suite and lint rows are judged "by the wave gate's own reader";
  122: "the gate lists the hand commits since the last wave"), `commands/gate-plan.md` (63-67: P-WAVES,
  "the stored waves are current", and P-SCEN, "every wave has scenarios or a reason … the P-SCEN:uncovered
  finding names a wave with no hidden scenario"), `commands/checkpoint.md` (22, 34: the wave frame admits
  stories; "the wave's and verify's close rules"), `commands/gate-demo.md` (24-25), `commands/gate-contracts.md`
  (11, 27), `config/component.md` (14-15), `topics/holdout-findings.md` (20: scope "`integration` at a wave
  and `system` at release"; 32-34), `artifacts/holdout-scenario.md` (18), `topics/worktrees.md` (22, 83,
  100), `topics/long-commands.md` (51), `topics/prelude-steps.md` (106: `JOB_COMMANDS` holds `'gate wave'`),
  `tables/step-methods.toml` (67-71: the `wave` row), `tables/methods.toml` (311: `review-wave`; 387, 392),
  `topics/agent-file.md` (147), `agents/adversary.md` (50), `topics/flag-lifecycle.md` (32, 38),
  `tables/flag-checks.toml`, `tables/flag-story-checks.toml`, `tables/flag-release-checks.toml` (the `flags`
  check "of the wave, release and sweep jobs"), `topics/script-origin-limit.md` (92-97: the backstop "can
  refuse to close a wave, a verification or a release"), `topics/story-life.md` (69-71), `workflows/feature.md`
  (110), `workflows/spec.md` (211), `workflows/ingest.md` (185).

**The wave as the unit of the plan, the limits and the budgets**

- `workflows/plan.md` (10, 56, 60, 97-98 "A pass names `sha` and, in `metrics.waves`, the story ids of every
  wave", 105-108 "The review task of every pass ends with the waves of the measure before it, `Waves as
  scheduled: <wave>: <ids>; …`", 122 and 169 "`next` is `wave`"), `agents/story-writer.md` (10, 30-31,
  51-52), `tables/limits.toml` (`stories_per_run` / `limits.stories_per_wave_run`, "Stories per wave run",
  at the limit `partial`; `rounds`, "Review rounds: wave, verify"), `tables/config-keys.toml`
  (`limits.stories_per_wave_run` default 24; `convergence.rounds`; `evidence.wave_demo`; the meanings of
  `commands.fidelity` and the fuzz command), `schemas/config.schema.json` (69, 83),
  `topics/project-configuration.md` (55, 60, 138, 143, 180, 257), `topics/prelude-run-stories.md` (the batch
  rule: `fit = floor((limits.agents - RUN.agents - CLOSE_RESERVE) / story_agents)`, `batch =
  units.slice(0, min(fit, limits.stories_per_run))`; "The platform's 1,000-agent counter is shared and
  hard"), `topics/risks-pipeline.md` (R6 "The 1,000-agent ceiling, 16 concurrent agents and same-session
  resume — a large wave cannot finish in one run"; R11 "Auto-deferral of blocked stories changes the wave
  plan without a person — nothing is dropped: the release gate requires every planned story to be delivered
  or descoped by a person, and deferrals are listed in the wave result"; R12), `topics/risks-state.md`
  (item 4: "a wave run checkpoints per wave"), `topics/state-commits.md` (23), `platform.md` (item 7 "wave
  count is E3's"; item 22 "A six-story wave is not measured yet"), `decisions.md` D4 (59), D19 (192:
  "Yes, batched once per wave through an amendment run"), `topics/amendments.md` (9-30: "When nothing else
  in the open wave can run, the route returns `feature` with `amend: true`"; "one run covers the wave's
  gaps"; "the waiting stories are released into the open or a trailing wave"; "In 1.0 this is a wave's
  shape only"), `topics/compaction-and-cold-start.md` (42), `rules/auto-allow.md` (209-213),
  `topics/tool-call-approval.md` (60), `rules/write-scopes.md` (146), `skills/retro.md` (17).

**The wave on a team and at a hub**

- `topics/team-claims.md` "A wave on a team" (83-94): "a `wave` run takes the batch it will start … and
  leaves the others free, so that it holds no story it does not work on. The claim precedes the admission:
  the batch is the first N units, in `cycle_units`' order, that start and are not held elsewhere, and the
  limit the wave's script reads falls to the first of them this clone does not hold — one blocked by an
  adoption conflict after the claim, or one lost in a race, starts nothing — so a wave starts no story
  that is not claimed. … Nothing waits inside a run: the next `wave` run looks again."
- `tables/work-claim-scopes.toml`: the `story.<id>` scope's `when` (44-54: N is "the smaller of
  `limits.stories_per_run` … and the number that fits the agent budget"; "The free stories after those
  stay free for another clone"); the `cycle` scope covers `cycles/<cycle>/cycle.json`,
  `cycles/<cycle>/units/*.json` less `story.*`, and `holdout/evaluations/<cycle>/*.json` less the story
  ones (78-86). `schemas/work-claim.schema.json` (14: `subject`, "for example the wave a cycle claim is
  driving").
- `tables/team-delivery-more-checks.toml` T-WAVE (32-45, quoted in 1.6), `tables/team-delivery-checks.toml`
  (T-NOTICE: "a part of `vsdd gate wave` and `vsdd gate release` (binding)"; T-ITEMS: "at the wave and
  release perimeters, in each round whose range holds the commit"; "At a wave's cap an item still open is
  an uncovered item"), `topics/team-delivery.md` (56-57, 67-73, 104-105), `topics/team-records.md` (91),
  `topics/team-use.md` (step 9 "Close the wave and release. Whoever holds the cycle claim runs the gate";
  the table of what runs in parallel, 70-76), `tables/team-checks.toml` (138), `decisions-later.md` D33
  clause 4 ("two machines cannot both take the same story, wave or specification change"),
  `packaging/proof-team.md` (scenarios 33, 34, 37), `packages/M4.md`, `packages/M5.md`, `packages/M2.md`,
  `registry.d/d33.toml` (the summaries of M4 and M5).
- `topics/multi-repo.md` (11), `topics/multi-repo-state.md` (14-15, 23), `topics/survey-at-a-hub.md` (11:
  `--repo` "required by `survey wave` and `survey maintain` at a hub"; 25).

**The proofs and the test layers**

- `packaging/proof-greenfield.md` (14, 30, 40, 52-57), `packaging/proof-brownfield.md` (18, 39-40, 55-56),
  `packaging/proof-team.md`, `packaging/proof-team-run.md`, `packaging/tests-e2e.md` (82: "The count over a
  whole wave is taken in the greenfield proof"), `packaging/e2e-story-tier.md` (82),
  `packaging/tests-workflows.md` (58-63: "three wave cases (clean gate, one integration finding fixed
  through a fix story, a …)"; 116), `packaging/tests-conformance.md` (44-45), `packaging/tests-python.md`
  (64: "a wave gate at its cap gives "human" with that decision on the first try"),
  `packaging/sample-project.md` (80, 102-103: `make_ready(root, *, cycle, title, waves, …)`),
  `packaging/documentation.md` (19), `packaging/build-plan.md` (50, 60-61),
  `packaging/workflow-manifest.md` (22), `packages/E3.md` ("the wave-scale prompt count"), `packages/W3.md`,
  `packages/G6a.md`, `packages/G5.md`, `packages/F6.md`, `packages/F2.md`, `packages/C1.md`,
  `packages/S1.md`, `packages/W5.md`, `packages/B8.md`.

**The registry** — `registry.toml` holds `[topic.waves]`, `[topic.wave-script]`, `[command.gate-wave]`,
`[schema.wave-gate-data]`, `[workflow.wave]`, and summaries that name waves for `package.G6a`, `package.W3`,
`topic.gates`, `topic.amendments`, `topic.multi-repo-state`, `command.plan-schedule`, `config.evidence`,
`workflow.plan`.

### 1.13 Mentions that are NOT the product's waves

So that a search for the word does not mislead: "wave N" also names the waves of the rewrite's own build.
These are not the product's rule: every `plan widen/wave-<n>/…` and `plan wave-2 …` citation (in
`commands/survey.md`, `checkpoint.md`, `checkpoint-brief.md`, `gate-release.md` 49, `doctor.md`,
`topics/verdicts.md` 90, `worktrees.md` 99/105, `status-report.md` 72, `survey-at-a-hub.md` 8/24,
`rules/auto-allow.md` 18/203-204, `tables/decision-kinds.toml` 46, `packaging/tests-python.md` 33-35);
"built in wave 3 of the widening" (`topics/walled-findings.md`, `spikes.md`, `information-walls.md`); all
of `decisions-later-2.md`'s wave lines; `topics/platform-proven-7.md` and `-8.md`; the finding ids
`WB-gate-wave-5`, `WB-wf-wave-3`. The eighteen files of `conflicts/` record conflicts found between pages
and their repairs; they are not of a kind the README's table lists and were not read past the grep.
`source-index.json` is an index of sources.

### 1.14 The registry, and how a page is shaped

**The registry.** `rewrite/spec/registry.toml` (2,458 lines): one table per thing, `[<kind>.<id>]`, with
`summary`, `package` (for the kinds that get built), `group` and `sources`. Its head, between `# generated:
packages start` and `# generated: packages end`, is written by `rewrite/tools/gen_packages.py` from the
blueprint's section 9 and is not edited by hand. Counts in the tree read: 74 package, 89 topic, 62
command, 48 schema, 32 packaging, 31 artifact, 24 config, 22 table, 20 agent, 17 rule, 15 record, 13
skill, 12 workflow, 4 doc. **Registrations a later decision added live in `registry.d/<name>.toml`**, "Same
format as rewrite/spec/registry.toml": `d31.toml` (packages F1 to F6 and their pages), `d33.toml` (packages
M1 to M6, six topics, a config, two records, two schemas, three commands, nine tables, two packaging
pages), `d36.toml`, and smaller ones. A package there carries `summary`, `delivers`, `depends`, `source`.
The checks are `python3 rewrite/tools/spec_lint.py` (names, links, packages, sizes) and
`python3 rewrite/tools/sections.py coverage`.

**Rules every page keeps** (`README.md`): one fact, one place; every thing in the registry; links written
`[[kind:id]]` and pointing at a registered thing; no file over 16 KB and no line over 400 characters;
schemas as JSON Schema, tables as TOML; no history; frontmatter `kind`, `id`, `package`, `sources`.

**A command page** (read: `commands/gate-wave.md`, `commands/plan-schedule.md`, `commands/story-new-fix.md`,
`commands/claim-take.md`): frontmatter; `# \`vsdd <words>\``; one sentence; `## Syntax`; `## What it does`;
where needed a section of its own subject (`## Mutation, clone fidelity and the UI check`, `## How the
findings are served`); `## Who may call it`; `## Writes`; `## Output and failure cases`; then one closing
section per later capability, titled `## Feature flags (decision D31; built when the build widens)` and
`## Team use (decision D33; built when the build widens)`, each opening "Not on the thin slice path."

**A workflow page** (read: `workflows/wave.md`, `workflows/story.md`): frontmatter; `# \`<name>\``; one
sentence; a paragraph "Arguments: … Preconditions: … Script skeleton: [[topic:<name>-script]]"; `## Stages in
order` with one `### <stage>` each, a list of "Step and agent", "Given", "Returns", "Gate" and sometimes
"Checked again by"; `## Details`; a section on re-entry (`## Starting again and limits` / `## Resumption and
what it returns`); a section for a rule of its own (`## Waves and open decisions`); `## Ends` (or `## Where
it stops for a person`); the same closing capability sections.

**A check table** (read: `tables/team-delivery-more-checks.toml`): a header comment with `# sources:`, then
one table per check, `[T-NAME]`, with `form`, `runs`, `reads`, `refuses` and `unmeasured`.

**A capability decided later** (read: D33): an entry `### D<n>` in a decisions page with "Question.",
"Decided." (numbered clauses, the owner's words quoted), "What the answer changes.", and later "Answered
<date>" points; a topic page for the capability end to end (`topics/team-use.md`: a table part → pages →
package; the path in numbered steps; "What runs in parallel, and what the claims put in a row"; "What was
decided, and why"; "What nothing here measures"; "Where each clause of D33 ends"); a section in
`topics/decisions-built.md`; the packages in `registry.d/`; a proof page (`packaging/proof-team.md`:
harness, numbered scenarios each ending with the checks in brackets); and the closing section on every
existing page the capability touches. The last decision in the tree read is D42
(`decisions-later-2.md`).

---

## 2. Hard constraints

Each is something 1.0 measures, guards or records in this area that a rolling design must keep at equal
strength. "Lives in" names where 1.0 holds it.

**H1. Readiness chores are delivered before any other story takes a step.** Lives in: the layering
(`commands/plan-schedule.md` 25-27, 37-40); the methods, which tell the story-writer that "no story owes a
declared dependency on" a readiness chore (`methods/decompose.md` 11, `methods/story.md` 12,
`methods/review-stories.md` 14); the green judge's counted check `scaffold_alone`. Under the plain rule "a
story starts when every story it depends on is delivered", the scaffold, the harness chore and every
story with no declared dependency are ready together, because the order comes from the wave and not from
`depends_on`. Lost, builders start before the build and test commands exist, and "a wrong command shows
… in every story" instead of once (`workflows/plan.md` 147-149).

**H2. Two stories that write the same module are never in flight together without an order.** Lives in:
`methods/decompose.md` 12 and `methods/story.md` 12 ("declare an order between them by `depends_on` unless
their dependencies already place them in different waves"); the plan review's coverage item per wave
(`methods/review-stories.md` 14). In 1.0 "different waves" is an order. Under rolling it is not: a story
of a later layer starts as soon as its own dependencies land, beside a slow story of an earlier layer it
does not depend on. The exemption, and a guard counted "wave by wave", would both be weaker.

**H3. Every delivered change passes an integration perimeter before the release perimeter.** Lives in:
the perimeter table (`topics/verdicts.md` 28-34; `vsdd.state.verdicts.PERIMETERS`, read by
`green_checks.py::_perimeters`); decision D9, accepted on "at least three independent fresh looks at every
change before release, one at each perimeter" (`topics/convergence.md` 93-95); the method `review-wave`
("Where the stories meet"); the wave job's measured checks (suite, lint, build, mutation, clone fidelity,
UI, flags, the holdout rotation); the green judge's `escape_rate`, which is not measurable, and so fails,
without a review record of each of the three perimeters. A rolling design must show that every landing
lies in the commit range of some integration measure that passed, and that no landing follows the last
measure before `verify`.

**H4. Nothing more is built on an integration head that failed its gate.** Lives in: `workflows/wave.md`
120-123, `commands/gate-wave.md` 100-101, `tables/routes.toml` 19-20, `topics/human-stops.md` 76-78; a
scenario test holds it (`packaging/tests-python.md` 64). This is the reason 1.0 gives for the rule. The
relayed answer leaves the 1.1 form open (a gate that stops admission, or a measure that files fix stories;
the lead recommends: stop what depends on what is red). Whatever is chosen is weaker than 1.0 for the
stories that go on, and the design must say so and bound it.

**H5. `verify` starts only when every wave is closed.** Lives in: `tables/preconditions.toml` 34,
`workflows/verify.md` 21-23, `tables/routes.toml` 163. Beside it, R11's mitigation: "the release gate
requires every planned story to be delivered or descoped by a person, and deferrals are listed in the wave
result" (`topics/risks-pipeline.md`). Rolling needs an equal end condition: every planned and every
admitted story delivered or descoped by a person, every integration measure closed, the last one at the
head `verify` reads.

**H6. A story that waits on a person does not hold the others, and is never dropped in silence.** Lives
in: `--settle` (`commands/gate-wave.md` 34-37), the wave result's list of deferrals (R11), the team rule
that a story another clone holds is put in `pending` "and never moves it with `--settle`" (T-WAVE). A
design without waves has no "later or trailing wave" to move a story to; the list a person reads must
survive.

**H7. The records the judges read exist, or have a named successor of equal content.** The judges read,
and fail when they cannot: (a) the plan closure's `waves` map, and its first key holding the scaffold
alone (`scaffold_alone`, `agent_starts`, `readiness_scheduled`, `hub_wave_closes_with_both`; the fixtures'
`make_ready`); (b) closures whose `workflow` is `wave`, with `stages.gate-r<k>` holding `state`, `sha` and
cut `findings` (`new_lint_fails`, `inherited_passes`); (c) `step.recorded` events with `workflow` `wave`
and the wave id as `subject`, and `workflow.launched` events with `workflow` `wave` (`scaffold_alone`,
`driver_resumed`, `prompts_wave`, `agent_starts`); (d) step records under `kept/runs/` whose
`step.workflow` and `step.method` are a perimeter row's (`escape_rate`); (e) at a hub,
`vsdd.state.hub.wave_parts` with a part a member and `state: closed`; (f) `status.cycle.waves`
(`waves=passed`, `_fingerprint`).

**H8. A proof is one driving session, counted.** Lives in: `sessions` (exactly one `/vsdd-factory:drive`
in the build phase), `three_decisions`, `driver_resumed`, and `prompts_wave`, which requires that exactly
one session launched the wave workflow and counts that session's refusals over the steps of `wave` and
`story`. It is E3's measure of platform item 7 (`packaging/proof-greenfield.md` 51-55, `platform.md` item
7). If the lead keeps several batches in flight, the count must still be one figure over one session, over
every batch run it launched; "at least one batch was clean" would be weaker.

**H9. A judge never passes what it cannot read, and every check has its breaks.** Lives in:
`_not_measurable` / `_unmeasurable` (failed, counted); the script digests (`green_checks.SCRIPT_SHA256`,
`brown_checks.SCRIPT_DIGESTS`); the break tables of 1.7; `driver.py::_release_not_verified`. A check of
1.1 that replaces a wave check needs its own not-measurable answers and its own break rows, and a script
that changes moves its digest.

**H10. Two clones never take the same story, and the proof shows real overlap.** Lives in: the claim by a
push the remote takes from one clone only (`topics/team-claims.md` 32-39); T-WAVE ("it claims no story the
run will not start"); `team_run.py::check_runs_overlapped` and `_check_no_refused_write`. Note the second:
it fails on any of the four claim codes anywhere. Under rolling, two clones that admit from one frontier
at once will race for the same story as a matter of course; a design in which the loser of that race
prints `claim_lost` or `claim_held` makes this check fail on a correct run, and a design that drops the
check loses the proof that no clone wrote into another's unit.

**H11. One writer at a time for each shared record of a cycle.** Lives in: the run lock, one run per
clone and branch scope (`topics/run-lock.md` 21-26, 124-125); the `cycle` claim, held by the `wave` run,
covering `cycles/<cycle>/units/*.json` less the story closures (`tables/work-claim-scopes.toml` 66-86);
the sentence that this "takes no parallel work away" because the pipeline already orders these runs.
Several batches side by side, in one clone or in several, are several runs that deliver into one
integration branch and write the plan closure, the admissions and the integration measure's closure. The
design must name which record each batch may write and what keeps two from writing the same one; the
1.0 sentence that the claim costs no parallel work stops being true and must be answered, not left.

**H12. The session's run records are each the shipped script, completed.** Lives in:
`probe.py::check_named_workflow_ran` (exactly one run record in a session's last attempt) and the origin
judge (`origin_driver.py::after`, one `{run, held, workflow}` row a record). A lead session that launches
several batch runs holds several records by design; the check must become "every record is the shipped
script, byte for byte, and completed", never "one of them is".

**H13. The budgets and the close reserve.** Lives in: `topics/prelude-run-stories.md` (a batch starts only
if `RUN.agents + n * story_agents + CLOSE_RESERVE <= limits.agents`; "The platform's 1,000-agent counter is
shared and hard, so this check is what keeps the reserve for the checkpoint, which releases the lock and
pushes state"); `limits.agents_per_run` default 900, `limits.agents_per_story` default 40,
`limits.stories_per_wave_run` default 24 (`tables/config-keys.toml`); the proofs' caps per session and in
total (1.1). A batch that cannot checkpoint leaves a lock held and state unpushed.

**H14. Every hidden scenario is evaluated, and the must-pass ones are never rotated out.** Lives in: the
assignment "of each hidden scenario to the earliest wave that covers its contracts" (`topics/waves.md`
25-26), the plan gate's P-SCEN ("every wave has scenarios or a reason", `commands/gate-plan.md` 63-67),
the rotation seed "drawn from the wave and the head" (`commands/gate-wave.md` 52-55). Without waves the
design must say at which integration measure a scenario falls due and what the seed is drawn from.

**H15. Specification gaps are approved by the owner, in batches.** Lives in: decision D19 ("Yes, batched
once per wave through an amendment run", `decisions.md` 189-193), `topics/amendments.md` ("When nothing
else in the open wave can run, the route returns `feature` with `amend: true`"). The batch boundary is the
wave; rolling needs another boundary that still asks once for many gaps and never lets an agent apply an
unapproved change.

**H16. The pages' own rules.** A delta written "in the pages' own form" keeps: one fact in one place,
16 KB and 400 characters, links that resolve in the registry, frontmatter with `sources`, and a registry
entry with a package for every new thing (1.14). The relayed answer adds that no page of `rewrite/spec` is
touched before 1.0 ships, so the delta stands in a folder of its own until then.

**H17. The call edges.** Lives in: `tests/lint/roster.toml` (`wave = { calls = ["story"] }`; "a workflow
another workflow calls may hold no workflow() call of its own"); `workflows/story.md` 14-17 ("Only `story`
is ever called by another workflow, and it calls none. A static test enforces both"); `skills/drive.md`
("It lives in the main session because a workflow may nest only one level"). A batch workflow may call
`story` children; no workflow may call a batch workflow. So the lead's loop lives in the main session.

---

## 3. The seams

The smallest places where rolling delivery changes this area, each with what could stand in its place.
Every one is a change of 1.1.

**S1. The condition `waves=passed`** (`script.py::parse_condition` line 146, `condition_holds` lines
172-174, the example text at line 137). No shipped script uses it. Could stay as it is if the status keeps
`cycle.waves` as a computed view (the lead's recommendation on the open question of whether a plan still
names waves); else it is replaced by a condition over what rolling stores, for example "every planned
story delivered" and "the last integration measure passed".

**S2. The driver's fingerprint** (`driver.py::_fingerprint` line 959). If `cycle.waves` leaves the status
object, the no-progress guard reads one fact less. The replacement is the figure that moves when rolling
makes progress with `next` unchanged: the set of delivered stories, the stories in flight, the last
integration measure. (The heads are already in the fingerprint. *Inferred*, not checked: which refs
`projects.heads_of` lists was not read, so whether a landing by pull request moves a listed head is not
known; if it does not, the heads alone do not show a landing.)

**S3. The greenfield judge**, five checks and two texts (1.4):
- `scaffold_alone`: replace "the first wave holds one story" by "each readiness chore was delivered
  before any other story's first recorded step", read from the event log and the chores' delivery
  closures; keep the not-measurable answers.
- `driver_resumed`: line 1090 expects the launch after a taken merge to be `wave`; it becomes the name of
  whatever the lead launches.
- `prompts_wave`: the launcher set (line 2105-2108) and the workflow set `{"wave", "story"}` (lines 2082,
  2155) become the batch workflow's name; "exactly one session launched it" stays, over all its runs. The
  check's name, the figure key `prompts` and `--max-prompts`' help carry the word.
- `escape_rate`: `PERIMETER_NAMES` (line 67) and the rule at line 2275 follow the perimeter's key, should
  the product rename the `wave` perimeter.
- `agent_starts`: the figure per wave becomes a figure per batch or per integration measure.
- New checks rolling needs in order to be proven at all, none of which 1.0 has: that a story started
  while an unrelated story of an earlier layer was still in flight (the frontier was used); that no story
  was admitted twice; that every landing lies inside a passed integration measure's range. *Inferred*: the
  `tally` brief's plan must then hold at least two dependency chains of different length, or the first of
  these cannot be measured.
- `green.toml` itself needs no change (it names no wave); its digest moves only if it does.

**S4. The brownfield judge**, three checks (1.5): `new_lint_fails` reads closures of workflow `wave` and
their `gate-r<k>` rounds: it becomes the integration measure's closure, with the same round shape if the
measure keeps one. `readiness_scheduled`'s `wave_member` test becomes "a planned story of the cycle".
`hub_wave_closes_with_both` requires one wave to hold every cross story and reads `wave_parts`: it becomes
"the integration measure that covers the cross stories closed with a part for each member". The four
brown scripts need no change.

**S5. The team proof** (1.6): the session list of `team_run.py` (two story sessions, then one wave
session), `_stories()` reading `plan.waves.W-01`, `_refuse_platform` asking for `workflows/wave.js`,
`named_workflow_ran` per session, and the two-story overlay. A rolling run through the platform is two
clones each running the lead's command at once over a plan with more stories than one batch takes, ending
on: every story delivered once; every claim added by one clone only; the overlap shown from the claim
history; no write into another's unit. The relayed row already says "the team proof's script is written
again". Scenario 33 and the row T-WAVE are rewritten with it, and `tests/team/scenarios.py::CHECKS`
follows the page's brackets. The fixture loader's `make_ready(waves=…)` and the three overlays'
`[plan.waves]` follow whatever the plan closure stores.

**S6. The methods** (1.8): nine files, of which three carry a rule that takes its order from the wave,
one is the integration perimeter's own method, and five only name the wave gate:
- `decompose.md` 11-12, `story.md` 12, `review-stories.md` 14 and 16: the two rules that take their order
  from the wave (H1, H2). Either the tool computes the order (an implied dependency of every story on the
  undelivered readiness chores; an implied order between stories that share a module) and the methods say
  so, or the story-writer declares every such order by `depends_on` and the plan review counts unordered
  pairs over every two stories with no dependency path between them, not "wave by wave".
- `review-stories.md` 7: "the waves as scheduled" as a review input becomes the order as computed.
- `review-wave.md`: the method of the integration perimeter; its inputs name "the stories of the wave"
  and "the commit range": under rolling, the stories landed since the last measure and that range. The
  file's name is a registered method (`tables/methods.toml` 311, `tables/step-methods.toml` 67-71,
  `agents/adversary.md`), tied to the script's step names by `tests/lint/test_when_step_names.py`.
- `review-story-diff.md` 14, `holdout-eval.md` 4 and 11, `security-review.md` 4, `ui-review.md` 4 and 12,
  `holdout-scenarios.md` 4: the phrase "of a `wave` gate" and "hands the rest to the wave".
- The shipped agent files `agents/story-writer.md` 19 and `agents/holdout-evaluator.md` 3,
  `skills/retro/SKILL.md` 4 and 13,
  `assets/design-system/constraints.yaml` 11.

**S7. The drive skill** (`skills/drive/SKILL.md` steps 3 to 6; spec `skills/drive.md`). It is the only
loop 1.0 has in the main session, and it is strictly one run after another. The lead's loop of the owner's
text (land what is green and reviewed, recompute what is ready, admit, launch the next batch, several
batches side by side) either becomes this skill's loop, or `next` keeps naming one workflow whose single
run does the rolling inside itself. The first changes steps 3, 4 (no-progress is counted over "runs in a
row") and 6 ("Start nothing that `next` did not name"), the briefing's driver line
(`topics/briefing.md`), and what the green proof's `sessions` and `prompts_wave` read. The second keeps
the skill and the proof's shape and gives up "several batches side by side" for one run's `parallel()`.

**S8. The user pages** (1.10): `docs/concepts.md` "Stories and waves" (the heading is held by
`tests/lint/test_docs_user_pages.py::SKELETON`; the sentence "Waves are delivered one after another" is
the rule in a person's words) and its two glossary lines; `docs/architecture.md` 29, 35-36;
`docs/running-the-pipeline.md` 21-23, 54-63, 131 and "Driving"; `README.md` 7. The reference pages
regenerate from the workflow metas, the command help and the key table.

**S9. The specification** (1.11 to 1.14): a decision entry after D42; one topic that carries the
capability end to end in the form of `topics/team-use.md`; a check table in the form of T-WAVE for the
frontier, the admission claim and the integration measure; pages for whatever replaces or joins
`workflow:wave`, `topic:wave-script`, `topic:waves`, `command:gate-wave` and the `--wave` mode of
`command:story-new-fix`; new rows for `table:preconditions` (in place of `earlier_waves_closed` and the
"open wave" half of `story_admitted`) and `table:routes` (rows 101, 139, 147, 163); the closing section
"(decision D<n>; …)" for every page of 1.11 and 1.12; a registration file under `registry.d/`; a section
in `topics/decisions-built.md`; and proof pages. The pages of 1.11 are the ones whose sentences become
false; those of 1.12 change a word or a unit.

**S10. The tests that hold all of the above** (1.7): the break tables, the two digest ties, the user-page
skeleton, the when-step lint, the roster's `[workflows]` rows, the team page lint. Each moves with the
thing it holds; none may be dropped to let a page or a check change.

---

## 4. What was not found, and what was not read

- **Not found:** the six scenario files of the team proof's second part
  (`test_proof_team_claims.py`, `…_setups.py`, `…_decisions.py`, `…_handoff.py`, `…_delivery.py`,
  `…_refs.py`). `tests/team/scenarios.py::TESTED_FILES` names them; under `next/tests/team/` the tree read
  holds `test_proof_team_base.py`, `test_proof_team_run.py` and `test_proof_team_tools.py` only. So where
  scenario 33 (T-WAVE) is played end to end was not seen; only its unit test
  `tests/unit/test_team_delivery_wave.py` (its head was read).
- **Not found:** a user page for team use (`docs/team.md`; the lint reads it "when it stands").
- **Not found:** a proven platform fact that the cap on agents running at once counts a child workflow's
  agents with its parent's. The spec holds: item 102, "The cap is per workflow, `min(16, available CPUs -
  2)`, by the Workflow tool's description: 14 on this 16-CPU machine. Calls beyond it queue. … Not shown:
  a machine with another CPU count; more than twenty calls; two workflows at once; what a nested child's
  calls count against." (`topics/platform-proven-8.md` 86-101); item 56, two workflows launched in one
  session seconds apart "ran interleaved and completed … Not shown: two launches at the same instant"
  (`topics/platform-proven-5.md` 207-211); and that the 1,000-agent counter is shared by parent and child
  (`platform.md` item 20; `tables/config-keys.toml`, `limits.agents_per_run`).
- **Not read:** the product code the judges import (`vsdd.state.cycles`, `vsdd.gates.planlib`,
  `vsdd.state.verdicts`, `vsdd.state.hub`, `vsdd.state.status_report`, the workflow scripts), beyond
  confirming that `status_report.py` writes the word `gating` near its line 352, that
  `verdicts.py::PERIMETERS` stands at its line 100 and that `workflows/wave.js` exists. Those are other
  readers' areas.
- **Not read whole:** `green_checks.py` lines 800-940, 1380-1960 and 2480-2560 (the configuration check,
  the effect reader and the refusal classes: no wave by grep); `brown_checks.py` lines 930-1100 and
  1280-2020 (the second-cycle, import and effect checks: no wave by grep); `tests/e2e/probe.py` outside
  the lines named; `tests/e2e/origin_driver.py` (outline only); `tests/e2e/legs.py`, `tier.py`, `run.py`
  (the story tier's runner); `tests/team/harness.py`, `walk.py`; the unit tests of the judges (counted by
  grep: `test_proof_green_checks.py` names a wave on 94 lines, `test_proof_brown_checks.py` on 73); the
  smoke tier.
- **Not read whole:** most pages of 1.12; each was read at the lines that name a wave. The eighteen
  `conflicts/` pages and `source-index.json` were not read.
- **Not compared:** the tree read against the landed trunk the owner's row names, and against the tree
  the five proof legs in flight were started from.
- **Not read:** `rewrite/history/design-v1` beyond a grep. The rule's sources there: `pipeline.md` lines
  384 (preconditions), 899-938 (the wave playbook and "Waves and open decisions"), 1200 (the hub), 2508
  (R6); `hooks.md` line 1143 (wave order needs no hook).

---

## 5. Questions for the designer

1. **Readiness chores (H1).** Does the tool give every story an implied dependency on the cycle's
   undelivered readiness chores, or does the story-writer now declare it? The methods say today that no
   story owes one.
2. **Same-module stories (H2).** Is the order between stories that write one module computed by the tool,
   or declared by `depends_on` always, with the plan review counting every unordered pair that can be in
   flight together? The wave-by-wave coverage item of `review-stories` has no meaning without layers.
3. **The integration perimeter's subject (H3, H7).** Verdict loops "are read by workflow and subject". What
   is the subject of an integration measure taken after a batch of landings: a counter in the cycle, the
   measured head, the set of stories landed since the last measure? The fix rounds, the `finding.<subject>`
   decision, the holdout evaluation file and the escape rate all hang on it.
4. **A red measure (H4).** The lead recommends that a red measure stops only what depends on what is red.
   The spec says of a hand commit that broke the integration branch: "What the commit broke is new since
   the baseline, so the next green or wave gate fails on it" (`topics/team-delivery.md` 71). *Inferred*
   from that sentence, not checked in the gate's code: a story cut from a red integration head may fail
   its own green gate on a failure that is not its own. Is that the intended stop for independent
   stories, or do they need a base that passed?
5. **The lead's place (S7, H8, H17).** Is the loop the drive skill's, with several workflow runs alive in
   one session, or one workflow run that rolls inside itself? The first is the owner's text; it changes
   what "one driving session" and "two runs with no progress" mean and what the greenfield proof counts.
   The second keeps both and is narrower than the relayed answer asks.
6. **Sixteen.** The owner's text says batches "of up to 16 tasks"; the lead's reading says "at most
   sixteen agents". The spec's measured cap is `min(16, CPUs - 2)` per workflow, and whether a child's
   agents count against its parent's cap is recorded as not shown. Which of the two is the batch's size,
   and does the design need a probe of the cap with children and with two runs at once before it fixes
   the number?
7. **The claim inside one clone (H11).** 1.0's run lock keeps one clone to one run, and the work claim is
   a push that exists only with team use on. What is the atomic claim for two batches in one clone with
   team use off, where there may be no remote: the file lock the run lock already uses, or a claim file
   written under it?
8. **A lost admission race (H10).** When two clones admit from one frontier, the loser is normal. What
   does the loser record, so that the proof can still demand that no clone was refused a write into
   another's unit?
9. **The shared records (H11).** Which run writes the plan closure, the admissions and the integration
   measure's closure while several batches run, and does the `cycle` claim still exist as one claim?
10. **The end (H5).** What closes the building part of a cycle and lets `verify` start, and how does it
    prove that no landing came after the last integration measure?
11. **Scenarios and amendments (H14, H15).** At which measure does a hidden scenario fall due, and what
    replaces "once per wave" as the batch of specification gaps the owner approves?
12. **Waves as a view.** If a plan still names waves as a computed grouping, do `cycle.waves`, the plan
    closure's `waves` map and `W-NN` stay as they are for readers (the status, the judges, the fixtures,
    `vsdd status --wave`), with only their power to hold a story back removed? That choice decides how
    many of the seams S1 to S5 are a rename and how many are a new record.
13. **The proofs of 1.1.** Are 1.0's three proofs played again on the rolling product with their checks
    carried over (S3 to S5), and is a fourth measure wanted that shows the gain the owner asked for: the
    critical path as the longest dependency chain, not the count of waves?
14. **Where the delta lives.** The relayed answer forbids touching `rewrite/spec` before 1.0 ships. Is
    the delta written as whole replacement pages in a folder of its own, or as the closing sections "
    (decision D<n>; …)" that 1.0's pages use for D31 and D33, to be laid into the pages when 1.1 opens?
