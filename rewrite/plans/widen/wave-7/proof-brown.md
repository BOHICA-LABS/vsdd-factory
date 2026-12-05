# Unit plan: `proof-brown` (wave 7, group Platform proofs; package E4)

Brief `SP/packages/E4.md` (`SP` = `rewrite/spec`); it implements `PAGE` =
`SP/packaging/proof-brownfield.md`, read with `SP/records/baseline.md`, `SP/tables/routes.toml` and
`SP/commands/{import,gate-wave}.md`. **Base:** `df1669a3`, read as code. **Promises** (not at the
base): `PDR` = `../wave-6/proof-drivers.md` 3.1 to 3.5 and 6, read again at 02:50 on 2026-12-02 with its group's
resolutions (`../wave-6/RESOLUTIONS-duties.md`; **asked** marks a row this plan asked for: each
stands there now, and is read on the tree at the cut); `HS`, `HG` =
`../wave-4/{hub-state,hub-gates}.md`; `HR` = `../wave-5/hub-run.md`; `SB` = `../wave-3/survey-build.md`;
`O7` = this wave's `ORDER.md`; `RP` = `RESOLUTIONS-proofs.md`, whose sections 3 and 5 are part of this
plan. Paths as `../ORDER.md`; `EP` = `E/proofs`; `BC` = `EP/brown_checks.py`; `RC` = `EP/record.py` and
`DRV` = `uv run --no-sync python -B tests/e2e/proofs/run.py`; `t` = `U/test_proof_brown_checks.py`,
`t::x` its `test_x`; `PR` = `E/probe.py`; `BL`, `PL`, `GW` =
`vsdd.gates.{baseline,planlib,gate_wave}`; `CY`, `DE`, `RU`, `WT` =
`vsdd.state.{cycles,decisions,runs,worktrees}`; `VH`, `SH` = `vsdd.hub`, `vsdd.state.hub`; `D` = a run
directory.

## 1. Scope

**1.1 Built.** One file of checks, `BC`: what `PAGE` asserts of E4's four runs, with `P3REQ-03`'s
assertion and `P3REQ-05` part 9's, as functions `fn(evidence) -> PR.Result` over the record a driver
leaves; `judge`, and a command that judges a run directory again. Its test on a stand-in's records,
the breaks table, one cross test. The run plan is 8.2.

**1.2 Already there.** No file of E4; a check, a run directory and a report have `e2e-story`'s form.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The drivers, recipes, scripts, `E/briefs/`; O-DRIVER on each session | `proof-drivers` (6) | `BC` starts no session (`t::starts_nothing`); the driver's verdict is read back (B0b) |
| `P3REQ-02` part 4: the fix story's red gate reads a JUnit report | `proof-drivers` (`PDR` 3.5): `fix_red_reads_junit` in the record of `brown-bare` | Read back by B0b; not in `CHECKS` (`t::table`) |
| The other five of `PR.GENERAL_CHECKS`, which judge one story session | The story tier, on the same commit (`RP` 3.2) | Not in `CHECKS` (`t::table`) |
| "The wave is not closed before both parts are" | `hub-state`'s test of `SH.wave_closed` (`HS` 3.2) | B13 holds the positive half |
| `verify` and `release` at a hub | `hub-deliver` (5), which builds both | Asserted by no check: run 4 ends at the wave (N12; `O7` 10.6) |

**1.4 Ordinary use.** `C` = `cd next && uv run --no-sync python -B tests/e2e/proofs/brown_checks.py`.
The unit reads no shell text and adds no corpus entry.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `C <D>` on a passing record of run 1, 2, 3, 4 (8.2); with `--json` | exit 0, each check `ok`; the report object alone | `t::passes[1..4]`, `t::paths` |
| R1 | `C` with no directory, two, or one whose `run.json` or `proof.json` is absent, no object or no brownfield run's | exit 2, M1, nothing on standard output | `t::usage` |
| R2 | What each check exists to catch (3.2) | exit 1, the check in `failed` | section 7 |

## 2. Files

Shipped in the plugin: **0 bytes** (D42): every file is under `next/tests`.

**New.** `BC`: section 3. `t`: section 7, with the stand-in worlds `world(tmp_path, run,
**faults) -> Path`. `U/proof_brown_breaks.json`. `X/test_proof_drivers__proof_brown.py` and
`X/test_proof_green__proof_brown.py` (4.2). The five are `own` lines of `paths.txt`; `PAGE` a hunk.

**Extended, generated.** None.

**Spec files.** `PAGE`, one sentence after the assertions: "The assertions are code:
`tests/e2e/proofs/brown_checks.py`." The sentences on runs 1, 2 and 4 and on run 1's commit are
`proof-drivers`', which writes the page first (`RP` 2, items 1 and 6 b).

**Not touched.** The rest of `EP` (`proof-drivers`'; no `__init__.py` is made: a namespace package).
`PR`, `E/run.py`, `fake_claude.py`, the project builders, `SP/packaging/sample-project.md`,
`next/plugins`: a defect a check shows in the tool is a finding for its package.

**Test support.** `U/baseline_project.py`, `U/wave_project.py`, `U/gate_plan_project.py` (`story_md`),
`U/importer_layouts.py` (`legacy_project`, `run_import`), `U/hub_project.py` (`HS`),
`U/fixtures/e2e/fake_claude.py::write_fake_world` for a session's payloads. Every state record goes
through its store's writer (`CY.cycle_open`, a later cycle with
`baseline=surveys.feature.baseline_of(root)`; `closure_update`; `DE.settle_decision`;
`requests.request_new`; `BL.create`, `BL.take`); the driver's files are made as `proof-green`'s
world makes them: `proof.json` through `RC.build`, as the tree at the cut signs it (else JSON in N2
to N5's form, said in the return), `run.json` by `PR.run_record`, `snapshots/` in N5's form; the
cross test holds all three against a real `DRV`.

## 3. Interfaces this unit provides

**3.1 `BC`** (standard library, `PR`, `RC` and `vsdd`; each `vsdd` import inside the function that
uses it).

```python
PROOF = "brown"; FAST = ("trivial", "bugfix", "hotfix")
RUNS = {"brown-ingest": 1, "brown-bare": 2, "brown-import": 3, "brown-hub": 4}   # N2's names
Check = namedtuple("Check", "name fn")   # BC's own: PR's is an underscore name
CHECKS: dict[int, tuple[Check, ...]]     # run -> its checks, in 3.2's order
def checks_for(run: int) -> tuple        # ValueError("run <n> is none of 1 to 4")
def judge(run_dir) -> dict               # never raises
def main(argv=None) -> int
```

`judge` builds one object on every path, in `_report`: `{proof, run, commit, tier, ok, failed, not_shown,
checks}`; `checks` is `[Result._asdict()]`, `failed` the names of the counted checks not `ok`, `not_shown` the
sentences of what the run does not show (no demo evidence, no holdout evaluation: ORCH-457; as built by the
round widen-proof-brown-r2; since the round widen-proof-brown-r3 read from the run's project by `_not_shown`,
proof-green's function word for word: `[]` when the configuration holds a `[commands] run`, one sentence when the
configuration does not read, whatever the way it fails, and never a raise; a seam test holds the two judges'
lists equal), printed by `main` as `not shown: <sentence>` lines beside the verdict.

| Path | `ok`, exit of `main` | Keys |
|---|---|---|
| Every counted check passed | true, 0 | all eight |
| A check failed, could not measure or raised (`PR.run_checks`: "not measurable") | false, 1 | all eight |
| `run.json` or `proof.json` absent or no object (`RC.read`'s `OSError` or `ValueError`), `proof` no key of `RUNS` | false; `main` exits 2 with M1 and prints no report | `run` 0, `commit` `""`, `not_shown` `[]`, `checks` the one result `record` |
| Usage (R1) | 2 | none printed |

`main` prints a line a check, then `PASS` or `FAIL`; with `--json` the object alone. **M1:**
`brown_checks: <path> is not the record of a brownfield run (<reason>): pass the directory the driver
printed`; `t::usage` then passes a stand-in's directory and sees exit 0. **Changed promises.** None.

**3.2 The checks.** Each is a `Check` named as below, its function `check_<name>`, counted, of group
`brown` (B0b's keep `RP` 3.2's); `root` = `evidence.project`. The standard cycle's `cycle.json` holds
`route` `standard`, a fast one's a route of `FAST`; cycles are ordered by `opened`, then id.
"Delivered": `DE.story_done(root, story)` and the closure `state` `closed`, `position` `delivered`.
The mark (run 1) is N11's commit and its one file (3.3); "stood at `<sha>`": the file there is byte
for byte the mark's. The owner is where the fix round goes (`../ORDER.md` 7).

| # | Run | Name | Reads | Passes when | A failure means: owner |
|---|---|---|---|---|---|
| B0 | all | `record` | `RC.read(D)` (N2, N3) | `proof` a key of `RUNS`; `commit` of 40 hex | E4 (the driver) |
| B0b | all | `driver_ok`; `hooks_healthy`, `caps` | the record; the two of `PR.GENERAL_CHECKS` | `RP` 3.2: an exit 0 path of `PDR` 3.1, `origin.state` `passed`, each counted entry of the record's `checks` ok | what the driver stopped on; O-DRIVER: P2, P3, K1; `fix_red_reads_junit`: G (`P3REQ-02` part 4) |
| B1 | 1 | `baseline_lists_lint` | `BL.read(root, "ingest")`; `DE.spec_approved(root)` | `parts["lint"]`: `mode` `ids`, `count` at least 1; `parts["tests"].mode` `ids`; approved | `exit`: no `lint_report` (E4, N10). No record: W9, G1 |
| B2 | 1 | `inherited_passes` | every stage of every closure (`CY.closures_list`, each cycle) that is `failed` with a finding whose `key` ends `/lint`; `cycle.json`; the configured `lint` run in the checkout (`UV_OFFLINE=1`, 120 s), its report read by `BL.read_sarif` | the mark stood at each such stage's `sha`; each cycle `closed` with a `version`; the report holds every identity of the baseline's lint part | lint failed a gate with the new finding gone, or a gate never passed: G6a, G7, S3 (`survey-upkeep`). The inherited finding gone: not measurable (N10) |
| B3 | 1 | `new_lint_fails` | the mark; the `wave` closures' `gate-r<k>` rounds | a `failed` round with a `/lint` finding at a `sha` where the mark stood; a later round of that wave `done` | a new finding passed: G6a, G7. A round left open at its cap on the item `hand:<12>` of the mark: W3 (HC-1). No act `commit`: N11. A failed round with no findings: not measurable, "findings trimmed" (4.4) |
| B4 | 1 | `verify_delta` | the survey answers of workflow `verify` in every attempt (3.3); `cycle.json` | at least one; in each `config.frame.first_release is False`; the first cycle's `baseline` is `ingest`, a later one's the `version` of the cycle before it | `True`: S3 (`FR/verify.py`). Another baseline: W6, S3. None, no boolean: not measurable: W7, the capture |
| B5 | 1 | `coverage_untouched` | `BL.read(...).contracts`; `catalogue.entries(root, "contract")`; `PL.stored_delta`; the `plan` closure; `PL.stories_of`'s files | the plan closure `closed`; one recovered id at least is in neither `contracts_changed` nor `contracts_added` (untouched); no story of the cycle but a `chore` is for untouched contracts alone: of the contract ids that stand in its file, one at least is not untouched (a story with none is not judged) | a story for an untouched contract: G5 (P-COVER). None untouched: not measurable (N12) |
| B6 | 1 | `fast_story_delivered` | a fast cycle; `PL.stories_of`; the `story` closures | one story not a `chore`, with `PL.admitted_by`, delivered, its `delivery.merged_sha` an ancestor of the integration head | W6, S3 (admission), G4. The release before it left open on a `hand:` item: W7 (HC-2, `verify.js`) |
| B7 | 2 | `readiness_scheduled` | the first cycle: `PL.{stories_of, impl_method, READINESS, admitted_by}`; the `plan` closure's `waves` | for `harness` and for `ci`, exactly one `chore` of that method, admitted or in a wave | G5 (`lacks`, `_readiness`), W6. No remote: N12 |
| B8 | 2 | `second_cycle_no_ci` | two cycles; `delivery.checks.ci_required(root, config)`; `[delivery] ci`; the second's `PL.stored_delta` | the first's `ci` chore delivered; `ci` still reads `none`; `ci_required` true; the second has no story of method `ci`, no `readiness` entry of need `ci` | a CI story again: G5 (G11), G4a. One cycle: not measurable (N12) |
| B9 | 3 | `import_route` | `.factory/local/import-report.json`; `status.next` in the snapshot of the turn whose act is `terminal` and whose prompt begins `vsdd import` (N4, N5); `BL.read(root, "import")`; `cycle.json` | `state` `imported` or `finished`; a request queued: `next` is `{kind: workflow, command: feature, args: {request: <an id of the report>}}`, none: `kind` `done`; the cycle opened afterwards holds that `request`, `baseline` `import` | S5, S3 (route row 4). No such turn: N12 |
| B10 | 3 | `import_feature_delivered` | that cycle's stored delta and stories | `route` one of the four words; each admitted story not a `chore` delivered | W6, S5 |
| B11 | 4 | `hub_ingested_both` | `VH.names(config)`; `SH.baselined(root, name)`; `DE.decisions_list(root, cycle="_standing", kind="spec")`; `RU.runs_list(root, workflow="ingest")` | two members or more, each baselined; one `spec` decision, approved; of the runs with `parent` `""` exactly one, its `repository` `""` | G1, W9 (`hub-gates`), S3: `P3REQ-05` part 9 |
| B12 | 4 | `hub_one_story_each` | the stored delta's `cross_repo`; `PL.stories_of`, `meta["repo"]` | `cross_repo` names two members or more; each has exactly one story not a `chore` | W6, G5 (H-REPO), W12 |
| B13 | 4 | `hub_wave_closes_with_both` | the wave of those stories (the `plan` closure's `waves`); `SH.wave_parts(root, cycle, wave)` | a part for each member of `cross_repo`, its closure `closed`; each story delivered | W3, W12, G6a |

**3.3 Readers** (one function each): `cycles(root)` (the records under `CY.cycles_dir` but
`_standing`, ordered); `stages(closure)` (the objects of its `stages`, the `gate-r<k>` ones by `k`);
`survey_answers(evidence, workflow)` (the `tool_input` of each payload for which
`PR.is_survey_payload` holds and whose `workflow` is the one asked); `delivered(root, story)`;
`stands_in(text, ident)` (5.4); `mark(record, run_dir) -> (sha, path)`: the one turn of act `commit`,
the one ref of `refs/heads` whose commit differs between the snapshots before and after it, and the
one path `git diff --name-only <sha>^ <sha>` prints; `stood(root, sha, mark)`: `git rev-parse
<sha>:<path>` equals `<mark>:<path>`.

## 4. Interfaces this unit needs

**4.1 At the base, read there.** `PR.{Result, Evidence, collect, run_checks, is_survey_payload,
GENERAL_CHECKS}`, `Attempt.payloads`. `BL.read(project, name) -> Baseline | None`;
`Baseline.parts[<part>].{mode, count, ids}`, `.contracts`; `BL.{ident, read_sarif, sarif_relative}`.
`CY.{cycles_dir, cycle_read, closure_read, closures_list, cycle_open}`. `DE.{spec_approved,
decisions_list, story_done}`. `RU.runs_list(project, *, live=None, workflow=None, subject=None)`, a
run's `parent` and `repository`. `PL.{stories_of, stored_delta, impl_method, admitted_by, READINESS}`.
`delivery.checks.ci_required(root, config)`. `vsdd.config.load`. `catalogue.entries(root, kind)`.
`WT.{is_ancestor, target_head}`. Record shapes, each from its writer: a wave round (`GW`:
`stages["gate-r<k>"]` with `state` `done` or `failed`, `sha`, `findings[].key`; a key ends
`/<check>`: `treejob.py`); the route's answer (`state/surveys/routes.py::_no_cycle`); the stored delta
(`gates/feature_route.py::_store_delta`: `route`, `readiness[].need`, `contracts_changed`,
`contracts_added`, `cross_repo`); `local/import-report.json` (`SP/commands/import.md`: `state`,
`requests`).

**4.2 Seams.** Through real code of the base: `t::round_real` (a real `gate wave` on `wave_project`,
lint failing: B3's reader); `t::delta_real` (`vsdd feature route --delta-file` through
`bin/vsdd`: B7's and B8's reader); `t::import_real` (`run_import`, then B9's reader);
`t::baseline_real` (B1 on a record `BL.take` measured). Cross test
`X/test_proof_drivers__proof_brown.py`: for each name of `RUNS`, `DRV <name> --dir D --claude <N7's
wrapper> --until condition=ready` on a `$PROOF_WORLD`, then `BC.judge(D)` returns 3.1's keys with
`record` ok and `run` its number. It skips, naming `proof-drivers`, only while `EP/record.py` is no
file; once it is, a record that lacks `commit` (N3), `turns` (N4) or `checks` (N2) fails, naming
the row. **`X/test_proof_green__proof_brown.py`,** this unit's: `O7` 6, row 3 has the promise and
its six cases (the `Check`s `driver_ok`, `hooks_healthy`, `caps` of `GC.CHECKS` and of
`BC.checks_for(1)` return equal `(name, group, ok, counted)`); it skips, naming `proof-green` and
`RP` 3.2, only while `EP/green_checks.py` is no file.

**The driver's record** is `RP` 3.1, one text for both proofs, against `PDR` 3.1 to 3.4. Read here: N1
to N7 and N10 to N12; the rows once **asked** (N3's `commit`; N10's lint finding in a file no request
names, `tally/units.py`, reported as SARIF; N11's act `commit`, which lays `tally/audit.py`; N12's
condition, `waves=passed`) stand in `PDR` (`O7` 10.7).

**EARLY CUT.**

| Unit | Needed, by name | Fixed where; at the base? | Code or name | Redo if it changes |
|---|---|---|---|---|
| `proof-drivers` (6) | N1 to N7, N10 to N12 | `PDR` 3.1 to 3.5; N3, N10, N11 and N12's condition asked; nothing at the base | Code at the cut: `RC.read` imported, `DRV` run by the cross test; the asked rows by name | `judge`, the stand-in's writer, `mark`, B9's reader |
| `survey-build` (3, round 4) | `config.frame.first_release`, a boolean, of the `verify` survey | `SB` 3.1; `../wave-4/ORDER.md` 6; not at the base | Name: the stand-in's payload carries it | B4's key |
| `hub-state` (4), `hub-gates`, `hub-run` (5) | `VH.names(config) -> tuple`; `SH.baselined(root, name) -> bool`; `SH.wave_parts(root, cycle, wave) -> [(repo, closure \| None)]`; a story's `repo`; `U/hub_project.py`; `cross_repo` names members; a hub-level `ingest` opens one run with `parent` `""` and `repository` `""` (asked of `hub-run` by name: `RP` 2, item 5) | `HS` 3.1, 3.2, 3.6; `HG` 3.1, 3.2; `HR` 1.1 | Code, imported in B11 to B13; `t::hub_*` skip, naming `hub-state`, until `vsdd.state.hub` imports | B11 to B13, run 4's world |
| `proof-green` (7) | `GC.CHECKS`, a tuple of `Check(name, fn)` holding `driver_ok`, `hooks_healthy`, `caps` (`O7` 6, row 3) | `proof-green.md` 3.1, 4.2 | Name: the cross test above | That test |
| `team-delivery`, part B; `hand-commits` (6) | Run 1's pushed commit is a hand commit: T-NOTICE lists it at both gates; `wave.js` gives the reviewer `hand:<12>` with its patch and returns `coverage_missing` until it is `checked` (HC-1); `verify.js` likewise at the release (HC-2, by the unit wave 6's close names) | `../wave-6/RESOLUTIONS-team.md` 4, items 1 and 5; no | No code: run 1's sessions meet it; leg B-R5 rehearses it before `K` | B3's and B6's owners |

Of `wf-feature`, `wf-verify`, `release`, `survey-upkeep` and `wf-release`, `BC` takes no name: 8.2's
sessions run them. **The cut:** from `proof-drivers`' built tree when its builder is done (`O7`, THE
ORDER OF THE CUTS; `close-out`'s rounds bind the runs, not this cut).

**4.3 One home.** Read, never retyped: `PL.READINESS`, `BL.ident`, `PR.Result`; `proof.json`:
`RC.read`; `t::tie_routes` holds `FAST` against the `route` enum of `route-data.schema.json` less `""`
and `standard`. New shared names, home `BC`: `checks_for`, `judge`, `Check`, `PROOF`, `RUNS`. No
underscore name of another module is imported.

**4.4 Facts about tools.** `RP` 5.3: a lint part of mode `exit` cannot fail a gate (hence N10); only
`gate wave` and `gate release` measure lint; the lint check's finding names no file (hence B2 and B3
read the tree at the stage's `sha`); `GW.trim_rounds` empties older rounds' findings near the cap.

**AS READ.**

| Place here | Plan, section | Name taken | Integrated | Changes if the name changes |
|---|---|---|---|---|
| 3.1; B0 to B3, B9; 4.2; 6; 8.2 | `PDR` 3.1 to 3.5, 6, questions 2 and 3 | N1 to N7, N10 to N12 (the act `commit`; `--until waves=passed`); `DRV`'s line; whose the assertions are | yes (Dec 2 02:30; `RESOLUTIONS.md` 3) | `judge`, `mark`, B9's reader, 8.2 |
| B11, B12 | `HG` 3.1, 3.2 | a baseline a member; `feature route` at a hub | yes (`../wave-4/RESOLUTIONS.md`) | B11, B12 |
| B13; 8.2, run 4 | `HR` 1.1; `../wave-5/hub-deliver.md` 1.1 | `multi.js`; delivery at a hub, now `hub-deliver`'s | yes (wave 5 closed 02:46) | Run 4's sessions |

## 5. Design decisions

- **D1. The checks read the tool's tracked records, not the sessions' results,** which the driver
  judges: what `PAGE` asserts is in closures, `cycle.json`, the baseline and the stored delta, which
  outlive the run. Two facts do not, and the driver's record holds them (N5, N11).
- **D2. "A new one does" is read from a failed round of a wave gate,** which runs lint. The finding
  arrives as one commit a person pushes before the standard feature is typed (N11): no session can be
  made to write a lint failure, and between a cycle's opening and its wave the driver has no turn. It
  is a hand commit of D33, which the gates list (T-NOTICE) and the wave's reviewer must check
  (HC-1): `PAGE`'s last paragraph changes (the user's question). A
  lint failure where the mark stood is the new one's; where the mark is gone it is not (4.4).
- **D3. "Delta scope" is the survey's own word,** `first_release` false in the captured payload:
  no gate record holds a scope.
- **D4. "Asks for no story" is held as: no story is for untouched contracts alone,** with the plan
  gate passed. A story that cites an untouched contract beside one it changes is the delta's.
- **D5. `judge` writes nothing, and no driver imports `BC`:** the drivers are built first.

**5.1 When it cannot measure.** Each is `ok` false, "not measurable: <what>", never a pass
(`t::unmeasured`, a row each): the record's `checks` or `origin` absent; no turn of act `commit`,
two, or none or several refs moved by it; the configuration not loading; no baseline record, or
`BaselineError`; no cycle of the route asked for; a closure with no `stages`; a failed round with no
findings; the lint command unset or over 120 s, or its report unreadable; no survey answer, or
`first_release` no boolean; the report file absent, no object, `requests` no list; `git` failing;
`vsdd.state.hub` not importable. Legal and unexpected: a member or story id with a space or a
non-ASCII letter (`web é` in run 4's world); a contract id over 24 characters (`BL.ident`). The one
broad `except` is `PR.run_checks`'s.

**5.2 Kill points and shared state.** None: `BC` writes nothing.

**5.3 Destructive actions.** None. B2's lint run changes no tracked file of the checkout
(`t::lint_leaves_tree`: `git status --porcelain` the same before and after).

**5.4 Text the unit reads but does not control.** All closed; text outside its grammar is "not
measurable", and none grants anything in the product. (a) A finding's `key`: the part after its last
`/` is `lint` (`t::round_real`). (b) `import-report.json`: an object, `state` a string, `requests`
a list of objects with a string `id`. (c) A story file, for a contract id:
`stands_in` is true when the id occurs with no letter, digit, `.` or `-` on either side. (d) The
survey payload, by `survey.schema.json`'s keys. (e) A turn's `prompt`, for B9: it begins `vsdd import`.

## 6. Findings

None is triaged here yet. Parts taken by name (ruled at the launch: `PDR`, "Ruled" and its section
6), each recorded in the unit's outcome file; both ids join `widen-wave7.json` under this key when
their holders close (`RESOLUTIONS.md`, WC7-14):

- **`P3REQ-03`** (holder `wf-feature`), the part "E4: the assertion": B8, `t::second_cycle`. Recorded
  `left-for-builder`: "Built here: E4's assertion as code; remainder: the briefing line
  (`close-out`); the fixture and driver (`proof-drivers`); run 2".
- **`P3REQ-05`** part 9 (holder `hub-state`), its assertion: B11, `t::hub_ingest`. Recorded likewise,
  remainder "the fixture and driver (`proof-drivers`); run 4".
- **`P3REQ-02`** part 4: not planned here (1.3).

Written by this unit: **PB-2** (K1, E4), only if rehearsal R1 answers no (`RP` 5.1): a headless
session cannot answer `setup`'s scope question. PB-1 is withdrawn: the SARIF report is N10.

## 7. Tests

All in `t`; worlds under `tmp_path`, each passing `vsdd validate` (`t::worlds_validate`). The breaks
are data: `U/proof_brown_breaks.json`, `{id, file, old, new, tests, why}` for
`rewrite/tools/run_breaks.py`; every `file` is `BC`, each check has an entry.

| Test | Proves | Break (id) |
|---|---|---|
| `paths`, `usage`, `no_record` | 3.1's table: keys, types, exit; no `run.json`, no `proof.json`, `proof` `green`: exit 2, nothing printed; M1 and its remedy | `record-missing-passes` |
| `passes[1..4]`, `table`, `starts_nothing` | 1.4 row 1. `CHECKS` hold `Check`s named as 3.2, a raising one reported under that name. No child but git and B2's lint, each with the template's environment | `raise-passes`: a raising check left out |
| `driver_ok` (table) | `stopped` at `needs_person`; `origin.state` `failed`; `fix_red_reads_junit` not ok: fail. `done`, and `stopped` at `until`: pass | `origin-unread` |
| `baseline` (table), `baseline_real` | B1: `exit` mode; `ids` with count 0: fail. Count 1: passes | `lint-mode-any` |
| `inherited` (table), `lint_leaves_tree` | B2: a `/lint` stage where the mark stood: passes; one after the mark's file changed, in a `wave` and in a `verify` closure: fails; a cycle not closed: fails; the report without the baseline's identity: not measurable | `last-round-only`; `lint-not-run` |
| `new_lint` (table), `round_real` | B3, worked from `PAGE`: no failed round; `/suite` alone; `/lint` where the mark's file is changed; never `done` after: fail. `/lint` where the mark stood, then `done`: passes. Findings `[]`: not measurable | `any-failed-round`; `mark-unread`; `trimmed-fails` |
| `delta` (table) | B4: no answer; `first_release` true; a string; a second cycle with `baseline` `ingest` or `""`: fail. False twice, the second cycle's baseline the first's `version`: passes | `delta-truthy`: `not x` for `x is False`; `baseline-ingest-all` |
| `coverage` (table) | B5: none untouched: not measurable; a story citing an untouched contract and the added one: passes; a story citing untouched ones alone: fails; `BC-1.01.001` does not stand in `BC-1.01.0011` | `empty-untouched-passes`; `substring`; `one-uncited-passes` |
| `fast_story` (table) | B6: admitted, not delivered; merged off the integration branch; a `chore` alone: fail | `fast-no-merge` |
| `readiness` (table), `delta_real` | B7: none, one, two stories a need; a chore neither admitted nor in a wave | `any-chore` |
| `second_cycle` (table) | B8: one cycle; the `ci` chore undelivered: not measurable. A `ci` story or need in the second: fails. Neither: passes | `one-cycle-passes`; `readiness-unread` |
| `import_route` (table), `import_real` | B9: queued and `next` `done`; another request's id; the cycle on another request: fail. None queued and `done`: passes | `any-request` |
| `hub_ingest`, `hub_stories`, `hub_wave` (tables) | B11 to B13: a member with no baseline; two `ingest` runs with `parent` `""`: fail; one, with a member's run under it: passes; two stories in one member, none in the other; a part open | `one-member`; `child-runs-counted`; `stories-any-repo`; `part-open` |
| `unmeasured`, `tie_routes` | 5.1's rows; 4.3 | `unmeasured-default`: a reader answering `{}` for a file it cannot read |
| The two cross tests | 4.2 | - |

No test reads a clock, depends on where `tmp_path` lies, or pins a count of another unit's table.

## 8. Order of work, and what the builder returns

**8.1 The build.** On the tree: `proof-drivers`, its builder done. Steps: 3.3's readers with
`unmeasured`; B0 to B6 on run 1's world; B7 to B10; B11 to B13; `judge`, `main`; the breaks table; the
two cross tests; `PAGE`'s sentence. The set: `tests/unit/test_proof_brown_checks.py` and `T/lint`, through
the queue for test lines. Return: the template's seven items; each skip with the unit and need it
names; N1 to N7 and N10 to N12 as `proof-drivers`' tree met them.

**8.2 The runs** are the orchestrating session's, from a shell outside the Bash sandbox; every session
is `PR.run_attempt`'s, O-DRIVER around it (`PDR` 1.1), `--strict-mcp-config` in its line (question 6 of
`../wave-4/RESOLUTIONS.md` 5 stands), `gh` the double. For each name of `RUNS`, on the one commit `K`:
`DRV <name> --tier cheap --total <cap> --dir <D>` (`brown-hub` also `--until waves=passed`: N12), then
`C <D>`. A run has passed when the first exited 0 and the second exits 0, neither alone (`RP` 3.2).

**Everything else of the runs is `O7`'s, THE ORDER OF THE RUNS,** which holds over `RP` 3.3 to 3.5,
5.1 and 5.2: the legs E4-1 to E4-4, each with what its script plays, its booking and its cap at
both tiers; the home rule, for runs 1, 2 and 4, which type `setup`; what is made again after a
fix on `K2`, with each run's closed list; the order of the three proofs' runs;
the rehearsals B-R1 to B-R5, the last being run 1 to the close of its feature's wave, the first
real review of a hand commit (B3); the passages of `docs-user` to compare after a run.

**Open questions.** None for the builder. The user's (run 1's hand commit with `PAGE`'s last
paragraph; the tier) are `RESOLUTIONS.md` 4, built at their defaults. The probe is leg B-R1; on a
no, `setup` is not typed and PB-2 is written.
