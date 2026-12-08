# Unit plan: `proof-green` (wave 7, group Platform proofs; package E3)

Brief `SP/packages/E3.md` (`SP` = `rewrite/spec`); it implements `PG` = `SP/packaging/proof-greenfield.md`,
read with `SP/packaging/{tests-e2e,e2e-story-tier}.md`, `SP/skills/{drive,decide,brief}.md`,
`SP/rules/{decisions,auto-allow}.md`, `SP/topics/{convergence,verdicts,status-report}.md` and
`SP/platform.md`. **Base:** `df1669a3`, read as code. **Promises** (none on the trunk): `PDR` =
`../wave-6/proof-drivers.md` 3.1 to 3.4, read again at 02:50 on 2026-12-02 with its group's
resolutions (`../wave-6/RESOLUTIONS-duties.md` 3.1, 3.2; **asked** marks a row this plan asked for:
each now stands there, and is read on the tree at the cut); `WR` = `../wave-5/wf-release.md`; `WW`, `WF`, `ES` =
`../wave-4/{wf-wave,wf-feature,e2e-smoke}.md`; `RP` = `RESOLUTIONS-proofs.md`, whose sections 3 and 4
are part of this plan. Paths as `../ORDER.md`; `EP` = `E/proofs`; `GC` = `EP/green_checks.py`; `RC` =
`EP/record.py` and `DRV` = `uv run --no-sync python -B tests/e2e/proofs/run.py` (both `PDR`'s); `gt` =
`U/test_proof_green_checks.py`, `gt::x` its `test_x`; `PB` = `E/probe.py`; `SR` = `U/story_ready.py`;
`CY`, `DE`, `VD`, `TC` = `vsdd.state.{cycles,decisions,verdicts,toolchain}`; `PL` =
`vsdd.gates.planlib`; `R` = a run directory; `P` = the project's one cycle of kind `product`; `O7` =
this wave's order file.

## 1. Scope

**1.1 Built.** One file of checks, `GC`: the six assertions of `PG` as functions `fn(evidence) ->
PB.Result` over the record the greenfield driver leaves, the driver's own verdict read back, the figures
of platform items 7, 21 and 22, and a command that judges a run directory and starts no session. Its
test on a stand-in's records, its breaks table, one cross test. With it, the run plan (8.2).

**1.2 Already there** (read). No file of E3. `PB.collect(run_dir) -> Evidence`, `PB.run_checks`,
`PB.Result(name, group, ok, text, counted=True)`, `PB.{event_lines,GENERAL_CHECKS}`; an `Attempt`'s
`result`, `records`, `transcripts`. Scripts `spec`, `plan`, `story`, `ingest` only.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The driver, its record, O-DRIVER's judgement; the recipe `empty`, `E/briefs/tally.md` | `proof-drivers` (6) | No greenfield record: exit 2, M1 (`gt::paths`); its verdict is read back (`gt::driver_ok`) |
| The other five of `PB.GENERAL_CHECKS`, which judge one story session | The story tier, on the same commit (`RP` 3.2) | Not in `CHECKS` (`gt::table`) |
| A limit for the prompt count and the escape rate | The user (`RESOLUTIONS.md` 4) | Arguments; defaults 0 and none (`gt::prompts`, `gt::escape_examples`) |

**1.4 Ordinary use.** `C` = `cd next && uv run --no-sync python -B tests/e2e/proofs/green_checks.py`. The
unit reads no shell text; the corpus is unchanged.

| # | Row (the file that leads there) | Must | Test |
|---|---|---|---|
| 1 | `C R [--max-prompts N] [--max-escape X]` after the driver ended, and again (8.2) | every check judged; `R/proof-green.json` written, the limits in it; exit 0 or 1 | `gt::clean_world`, `gt::paths`, `gt::prompts` |
| R1 | `C` with no directory, or one whose `run.json` or `proof.json` is absent, no object or another proof's | exit 2, M1, nothing written | `gt::paths`, `gt::remedy` |
| R2 | Each violation `PG` exists to show (3.3) | that check fails, exit 1 | the check's own test |

## 2. Files

Shipped in the plugin: **0 bytes** (D42).

**New.** `GC`. `gt`. `U/proof_green_breaks.json`. `X/test_proof_drivers__proof_green.py`. The four
are `own` lines of `paths.txt`, and `PG` a hunk line. **Extended,
generated:** none.

**Spec files.** `PG`, after `proof-drivers`' sentences on the driver, one paragraph after the
assertions: "The checks are `tests/e2e/proofs/green_checks.py`, run on the directory the driver
leaves. The prompt count is that of the session that ran the waves, started with no pre-allowed tool
at the scope `extended`: its own denied calls and the refused calls of the steps of `wave` and
`story`; above the limit the user set (0 until then) it fails. The escape rate is the share of
reviewers' findings first raised at the wave or release perimeter whose scope an earlier perimeter
reaches; round and holdout findings are not counted; it is recorded, and fails only above a limit that
is given."

**Not touched.** `PB`, `E/{run,legs,tier,kills}.py`, `SR`, the rest of `EP` (no `__init__.py` is made
here: 4.4 a) and `E/briefs/` (`proof-drivers`, `proof-brown`). No `test_*.py` under `E/`.

**Test support.** `gt`'s own `world(tmp_path, **faults) -> Path`, state records through the stores
only: (1) `R/project` by `SR.make_project` (cycle `c-1`; `brief`, `spec` approved by `SR.SESSION`; the
plan closure); (2) the story's frontmatter set to `kind: chore`, `impl_method: repo-setup` in its file,
a second wave by `CY.closure_update`, a toolchain file, `TC.toolchain_apply`; (3) `DE.decision_open(root,
cycle="c-1", kind="release", packet=..., digest=<the 40 hex of HEAD>, ref="refs/heads/main")` and, the
branch not moved, `DE.settle_decision(root, "release", "approve", [], "", SR.SESSION)`; (4)
`runs.run_open`, review records by `steps.store_step`, copied to `R/kept/runs/`; (5)
`CY.cycle_close(root, "c-1", version="0.1.0")`, the tag `v0.1.0`, a request by `requests.request_new`,
a `feature` cycle by `CY.cycle_open(..., baseline=surveys.feature.baseline_of(root))`; (6) event lines
by `vsdd.events.EventLog`; (7) the driver's files: `proof.json` through `RC.build`, as the tree at
the cut signs it (where it cannot be called without a driver: JSON in N2 to N5's form, said in the
return), `run.json` by `PB.run_record`, `snapshots/` in N5's form; the cross test holds all three
against a real `DRV`. A fault changes one step. All under `tmp_path`; nothing is tracked.

## 3. Interfaces this unit provides

**3.1 `GC`** (standard library, `PB`, `RC`, the tree's `vsdd` package).

```python
PROOF = "green"; REPORT = "proof-green.json"
Check = namedtuple("Check", "name fn")          # GC's own: PB's is an underscore name
CHECKS: tuple[Check, ...]                       # in 3.3's order
def judge(run_dir, *, max_prompts=0, max_escape=None) -> dict   # the report; never raises
def figures(evidence) -> dict                   # never raises: a figure not taken is {"error": text}
def main(argv=None) -> int
```

`C R [--max-prompts N] [--max-escape X] [--json]`. `_report` alone builds the object:
`proof`, `ok`, `failed`, `commit`, `tier`, `limits` (`max_prompts`, `max_escape`), `sessions` (`[{n,
typed, session_id, exit_code, cost_usd, agent_starts}]`), `checks` (`[{name, group, ok, text,
counted}]`), `figures` (`prompts`, `escape`, `agent_starts`, `cost_usd`), `not_shown`. No clock value.
`figures.prompts` is `{count, other, by_class}` or `{error}`; `by_class` holds one row a class of
refused call, `{class, method_named, agent, tool, form, count}`, and where more than one session
launched `wave` the rows stand per session beside the `error`. `not_shown` is a list of sentences: what
E3 does not show for a product with nothing to start (no demo evidence; no evaluated hidden scenario);
empty when the project's configuration holds `[commands] run`; one sentence naming the error when the
configuration does not read. It never raises and fails no check; `main` prints each as `not shown: ...`.

| Path | Exit | Report |
|---|---|---|
| Every counted check passed | 0 | written; `ok` true, `failed` `[]` |
| A counted check failed or could not measure | 1 | written; `failed` names them |
| `run.json` or `proof.json` absent or no object, `proof` not `green`, no attempt; a usage error | 2 | none written or printed; M1, or argparse's line |

On the third row `judge` still returns the object, its one check `record` failed; `main` prints M1 and
exits 2. **Errors.** None of the three raises: a check that raises is `PB.run_checks`' "not measurable"
result (`gt::corrupt`); whatever the read raises (`_unusable`, `RC.read`, `PB.collect`, under `judge`'s
one guard) is the third row, its reason `the run's attempts do not read: <error>`. **M1:** `green_checks:
<path> is not the record of a greenfield run (<reason>): pass the directory the driver printed`;
`gt::remedy` runs the remedy.

**3.2 The driver's record** is `RP` 3.1, one text for both proofs, against `PDR` 3.1 to 3.4. Read here:
N1 (the run directory), N2 (`RC.read`, the one reader of `proof.json`), N3 (`commit`, **asked**), N4
(`turns`), N5 (`snapshots/<n>.json`: `status`, `heads`), N6 (`DRV`'s line), N7 (the stand-in), N8
(`kept/runs/`, **asked**) and N9 (the script `green`: no remote and `drive` typed before the `brief`
approval, both **asked**; no tool allowed beforehand).

**3.3 The checks.** `ev` = `PB.event_lines(project)`, in file order; "the drive session" is the
`session_id` of the turn whose prompt is `/vsdd-factory:drive`. Counted unless marked.

| Check (group) | Passes when | A failure means; the fix's owner |
|---|---|---|
| `record` | N2, N3 hold: `proof` `green`, `commit` of 40 hex | The driver (E3) |
| `driver_ok` (enforceable); `hooks_healthy`, `caps` | `RP` 3.2: the record on an exit 0 path of `PDR` 3.1, `origin.state` `passed`, each counted entry of its `checks` ok; the two of `PB.GENERAL_CHECKS`, `hooks_healthy` with the one sparing of `RP` 3.2 (ORCH-508: at most two `rule.timeout` lines of cause `load` in a leg, each named in the answer and listed in the report's figure `hooks`) | What the driver stopped on; O-DRIVER: P2, P3, K1 (a script of its own passed); the hook core |
| `sessions` (low touch) | Each turn with an `attempt`: `exit_code` 0, not `killed`, its result's `is_error` false, `num_turns` above 0; each `act` is `session` or `reply`, or `terminal` typing `vsdd init --auto-allow extended` (`RP` 3.3); no `row` is `say`; a `row` `drive` stands in the phase `feature` alone, at most once: the driver's own, a new session typing `/vsdd-factory:drive` after a turn of that phase that ended of its own with a workflow as next (the feature command's session ends with its run: ORCH-643); in phase `build` one prompt is `/vsdd-factory:drive` | The workflow last launched there, or the driver's cap; a row `drive` in the phase `build`, or a second one in `feature`: K1, H7 (no resume: `PDR` D2) |
| `three_decisions` (low touch) | Of `DE.decisions_list(project, cycle=P)` the settled are `brief`, `spec`, `release` and the TAKEN `merge` decisions (ORCH-653: every reason of the packet's line `waits for a person's merge decision:` is the dependency rule's, `dependency <entries>` or `<path> is not read as a manifest (<why>)`; typed once, by the driver's row `decide`, a `reply`, `approve`): `approved`, `settled_by` `session`, by the drive session (the build phase's: ORCH-643); none `open`; phase `build`'s turns with a `decision` are those three, in that order, the taken merges between `spec` and `release`, each `into` the drive session; the passing answer names each taken merge, its story and its reasons | A fourth stop, by kind: `plan` W5, `merge` D of another cause (a protected path, `delivery.merge = "human"`) or not answered by the script's row, `blocked`, `finding` W2, W3, A4, `spec-gap` W4 |
| `config_by_code` (low touch) | `A` = `factory.toml` in the state branch's root commit (4.4 e), `Z` = the file now, `T` = the file `TC.TOOLCHAIN_REL` names, by `tomllib`: every key that differs is in `commands`, `commands.env`, `paths` or `flags.approved` (`[flags]` itself is a person's table, `config/flags.md`: a changed key of it fails), unset in `A` (absent or the blank template's value; for `paths.source` alone also the catch-all `["**"]` that `vsdd init` writes when it found no source folder, which the product's own toolchain application replaces by code: ORCH-440, ORCH-555), `T`'s value in `Z` (a key of `flags.approved`, the table F-FILL alone writes, holds the value of `T`'s `[flags]` that it mirrors, `enabled` excepted: the approval decides it); one at least; `commands.test` set; `TC.toolchain_plan(project)["lines"]` is `[]` | The application (S3); no toolchain (A2b, W4); a person's edit |
| `scaffold_alone` (enforceable) | The first wave of `CY.closure_read(project, P, "plan")["waves"]` holds one story `s`, `PL.impl_method(PL.story_meta(project, s)[0])` `repo-setup`; each `step.recorded` line of workflow `story` before the first `step.recorded` line of workflow `wave` whose subject is that first wave has subject `s`; one exists (ORCH-494: a real wave writes no `integration-r<k>` step: its recorded steps are its reviews and its gate is a stage of the wave's unit) | `plan schedule` (G); no scaffold chore (W5, A3); `wave.js` (W3) |
| `driver_resumed` (low touch) | After each of the three `decision.recorded` lines the next `workflow.launched` line has the drive session's id, `resume` false, `workflow` `spec`, `plan`, `release` in turn; after a taken merge's line (ORCH-653) the next has the drive session's id, `resume` false, `workflow` `wave` | K1, H7, S2b, S2c |
| `route_done` (restartable) | The snapshot of the newest turn of the phase `build` that typed `release`'s decision (ORCH-502: a delivered feature types a `release` decision of its own in the phase `feature`; a turn row that carries no phase reads as the build phase's): `status`' `next.kind` `done`, `cycle` null, `driver.state` `off` | The route (S3); the close (G7, W7) |
| `feature_delta` (lean) | One cycle of kind `feature`, opened after `P` closed, `route` `trivial`; its `baseline` is `P`'s `version`, or the tag `release.tag_format` makes of it, and that tag resolves (4.4 b); a launch of `feature` in the session of phase `feature`'s first turn | W6, S5; G7 |
| `prompts_wave` (low touch) | D5's count is at most `max_prompts` | H6: each call listed |
| `escape_rate` (enforceable) | Measured (D6): `story`, `wave`, `release` each have a review record under `kept/runs/`; the rate at most `max_escape` when given | N8; above: D9's cure (A4) |
| `agent_starts` (lean; not counted) | Reported: a wave's starts, its stories, starts a story (D7) | Budgets (item 22) |

## 4. Interfaces this unit needs

**4.1 At the base** (opened). `PB` as 1.2; `DE.decisions_list(project, *, cycle=None, kind=None) ->
[(id, record)]`, the record's `status`, `settled`, `settled_by`, `settled_by_session`;
`CY.{cycles_dir,cycle_read,closure_read,closure_update,cycle_close}`, `CY.cycle_open(project, *, kind,
title, request, id=None, baseline="")`; `surveys.feature.baseline_of(root)`: the newest closed cycle's
`version` (`0.1.0`, no tag), else `import`, `ingest`, `""`; `vsdd.config.load(root).get("release",
"tag_format")`, `v{version}` by default; `PL.story_meta(project, story) -> (meta, rel)`,
`PL.impl_method(meta)`; `VD.PERIMETERS` (`workflows`, `methods`);
`TC.{TOOLCHAIN_REL,toolchain_plan,toolchain_apply}`; `DE.settle_decision`, and `DE.decision_open`, which
refuses `bad_digest` for a `release` whose `ref` is not `refs/...` or whose digest is no whole commit
id; `runs.run_open`, `steps.store_step`; `vsdd.events.EventLog`; `SR.{make_project,SESSION}`. Events,
each with `session_id` and `agent_id`: `decision.recorded` (`decision`); `workflow.launched`
(`workflow`: the manifest's name of the script, `""` for one it does not hold; `resume`);
`step.recorded` (`workflow`, `subject`, `name`).

**4.2 Seams.** `X/test_proof_drivers__proof_green.py` runs `DRV green --dir D --claude <N7's wrapper>
--until open=brief` on a `$PROOF_WORLD` and holds that `GC.judge(D)` returns 3.1's keys with `record`
ok. It skips, naming `proof-drivers`, only while `EP/record.py` is no file; once it is, a record that
lacks `commit` (N3), `turns` (N4) or `checks` (N2) fails, naming the row. `proof-brown`: no shared
file or helper; `RP` 3.2's three checks are held equal in both files by its cross test
`X/test_proof_green__proof_brown.py` (`O7` 6, row 3): `GC.CHECKS` holds a `Check` named `driver_ok`,
`hooks_healthy` and `caps`, each `fn(evidence) -> PB.Result`. E3's sessions run `WF/{story,wave}.js`
as `team-delivery` (6) leaves them: nothing is taken by name.

**EARLY CUT.**

| Unit | Needed, by name | Fixed where; at the base? | Code or name | Redo if it changes |
|---|---|---|---|---|
| `proof-drivers` (6) | N1 to N9; the row `drive-open` | `PDR` 3.1 to 3.4, D2, D5, which hold N3, N8, N9 (a), (b). Not at the base | Code at the cut (8.1): `RC.read` imported, `DRV` run by the cross test; a row the tree lacks is corrected here before the cut | `record`, the readers of 3.3, `world` |
| `e2e-smoke` (4) | D6's count; its plan names no function | `ES` D6 | Name: `GC` counts by D5; `gt::prompt_tie` | One function |
| `wf-wave`, `wf-feature` (4), `wf-release` (5) | The first `step.recorded` line of workflow `wave` whose subject is the plan closure's first wave (ORCH-494: no step name is read); a cycle `feature`, `trivial`, its `baseline`; `/vsdd-factory:release` after `decide release approve` | `WW` 3.4; `WF` 3; `WR` 1.4, 3.1; not there | Name: records and events are read | A literal each |
| `proof-brown` (7) | Nothing in code; `RP` 3.1 is one text | `RP` | Name | 3.2 |

**4.3 One home.** The perimeters: `VD.PERIMETERS`. The toolchain: `TC`. The readers: `PB`; `proof.json`:
`RC.read`. The tag: `release.tag_format`. Item 52's rule: `PB.refused_step_calls`; `GC`'s reader
repeats it to keep the agent id and the `tool_use_id`, tied by `gt::prompt_tie` (one attempt, the same
count). **New shared names:** `GC.{CHECKS,Check,judge,figures,PROOF,REPORT}`; the report
`proof-green.json`.

**4.4 Facts about tools.** (a) In a scratch tree with `__init__.py` in `tests/` and `tests/e2e/` and
none in `proofs/`, `python3 -B -c "import tests.e2e.proofs.green_checks as g; print(g.X)"` printed `1`.
(b) `git rev-parse --verify --quiet "refs/tags/v0.1.0^{commit}"` printed the commit, exit 0, with the
tag; `refs/tags/0.1.0^{commit}` printed nothing, exit 1. (c) A typed command in a resumed `-p` session
with the plugin loaded is expanded and keeps the launching session's id (items 69, 2); a hook's permit
admits a call absent from the allowed tools in the default mode (items 7, 30); a step's refusal is in
its transcript, not in `permission_denials` (item 52). (d) A cycle's close removes its ended runs from
`local/runs/` (`CY._prune_runs`, read). (e) On an orphan branch of two commits mounted by `git
worktree add .factory state`, `git -C .factory rev-list --max-parents=0 HEAD` printed one commit and
`git -C .factory show <it>:factory.toml` the first text, not the file's; `init` makes that first
commit (`S/cmd_init.py::_create_branch`).

**AS READ.**

| Place here | Plan, section | Name taken | Integrated | If it changes |
|---|---|---|---|---|
| 3.2, 3.3; 8.2 | `PDR` 3.1 to 3.4, 5.2, D2, D3, D5, question 1 | N1 to N9; `DRV`'s line; the turn and snapshot keys; a condition `next=workflow:<bare word>` | yes (Dec 2 02:30; `RESOLUTIONS.md` 3); wave 6's close not run | The readers, `world`, the legs of `O7` |
| 3.3 `driver_ok` | `../wave-5/origin-proof.md` 3.1, through `PDR` 3.2 | `origin.state`; the check `origin_driver` | no (Dec 2 00:16) | One check |
| 3.3 `driver_resumed`, `route_done` | `WR` 1.4 row 1, 3.1 | The workflow `release` after `decide release approve` | no (Dec 2 00:08) | One literal |

## 5. Design decisions

- **D1. The checks are a command of their own:** the driver is built first and carries no assertion of
  `PG` (`PDR`, "Ruled"), so it cannot import them. `GC` reads its verdict back (`driver_ok`, `RP` 3.2).
- **D2. A typed decision reaches a headless run by resuming the driven session** (`PDR` D2):
  `SP/rules/decisions.md`, step 5, adds the resume only for a flag paused "in this session". `PG`'s
  "after each decision" needs all three typed there: N9 (b), `drive` typed before the `brief` approval,
  where it pauses at once.
- **D3. "Three typed decisions" is counted in the product cycle** (`SP/skills/drive.md`), the turns of
  phase `build`; what the later feature opens is outside it, and so is the drive of the driver's own that follows the
  feature command's session (ORCH-643). Beside the three the judge takes the merge decisions of dependency changes that
  the script answers, each named in its answer (ORCH-653, the orchestrating session's ruling of 2026-12-05).
- **D4. "No edit by a person" is measured from the state branch's first commit,** which `init` makes
  (`SP/skills/setup.md`), and from the turns' acts: `config.changed` announces a write by code as it
  does a person's (`SP/records/config-fingerprint.md`).
- **D5. The prompt count** is taken over the attempts of the one session that launched `wave`; none or
  two such sessions, `--allowedTools` in one of its lines or a scope not `extended`: not measurable.
  It is the sum of those attempts' `len(result.permission_denials)` and the refused step calls (item
  52) of the agents whose `step.recorded` lines are of `wave` or `story`, or that have none, each
  counted once by agent id and `tool_use_id`: a resumed session's folder is copied whole into every
  attempt. Other steps' refusals are the figure `prompts.other`. A `workflowProgress` agent of those
  attempts' records with no transcript: not measurable, never 0. THE COUNT IS A MEASURE WITH A CEILING
  GIVEN (`--max-prompts N`, default 0, the aim; smoke probe 7 asserts 0 at `extended`): above the
  ceiling `prompts_wave` fails with the count by class, at or under it the check passes and names the
  classes. A SECOND LIMIT HOLDS AT ANY CEILING: a refusal of a command a method names (`METHOD_NAMED`:
  `cd <worktree> && <the command as the configuration prints it>`, `git -C <worktree> <verb>`,
  `vsdd -C <project dir> ...`, a worktree being the project, a path under its `.worktrees/` or one
  `git worktree list` names) fails the check, since the approval rule must read what the methods name. Every counted
  refusal has one class of `CLASS_ORDER` (a configured command with more around it; git after cd or
  two verbs in one; a git verb the table does not read; a plain file move; an interpreter one-liner
  or a test line that is no configured command; a read program; a tool refusal with the rule's code;
  other). A denial is read in the platform's keys (`tool_name`, `tool_input.command`, `reasonCode`).
- **D6. The escape rate.** A finding is one of a review record (a `done` step record with a `pass`,
  its workflow and method a row's of `VD.PERIMETERS`) of `story`, `wave` or `release` under
  `kept/runs/`, counted once a `key`, at the first of the three that holds it. It **escaped** when
  that is `wave` and its scope `unit`, or `release` and its scope `unit` or `integration`
  (`SP/topics/convergence.md`: each perimeter's reach). Scope `spec` is left out. The rate is escaped
  over all; with no finding it is null, and measured.
- **D7. Agent starts.** A session's: the distinct agent ids of its `PreToolUse` payloads. A wave's: the
  distinct `agent_id` of `step.recorded` lines of `wave` with its subject, or `story` with one of its
  stories.
- **D8.** `_write` is `GC`'s own: `PB`'s writer is an underscore name and `E/` is closed.

**5.1 When it cannot measure.** Each row: the check `ok` false, "not measurable: <what>", exit 1
(`gt::not_measurable`, parametrised; `gt::corrupt`).

| Input | Check |
|---|---|
| The record's `checks` or `origin` absent | `driver_ok` |
| A turn whose attempt or result is absent; an `act` or prompt outside 5.4 (a turn the platform's `api_error` ended before its first model answer, whose row was played again, is passed over and named: no session of the proof) | `sessions` |
| No cycle of kind `product`, or two; a decision record that does not read; no turn that typed `/vsdd-factory:drive`, or more than one, the passed-over turns not counted (`<n> turns typed /vsdd-factory:drive, not one`) | `three_decisions`; `driver_resumed` |
| No state branch, `git` failing, a root commit with no `factory.toml` or no TOML; no toolchain file; `toolchain_plan` `refused` | `config_by_code` |
| No plan closure, no wave, no story file, no `step.recorded` line of the first wave; no event file | `scaffold_alone`, `driver_resumed` |
| No turn for `release`, no snapshot of it, a `status` with no `next`; no `version`, `git` missing | `route_done`; `feature_delta` |
| D5's rows (`<n> session(s) launched wave`, `agent <id> holds no transcript`); no `permission_denials` list | `prompts_wave`; the figure then is `{error}`, with `by_class` per session where the sessions are several |
| No `kept/runs/`; a step file that is no JSON; a perimeter with no review record | `escape_rate` |
| A story id or tag with a space or `é` | data, never a path segment (`gt::odd_names`) |

`GC`'s broad `except`s are three: in `figures` (each figure in its own guard: the error's text is the
figure), `judge`'s one guard over the whole read (3.1's third row) and `_not_shown`'s (its one sentence).

**5.2 Kill points.** One write: `R/proof-green.json.tmp`, then `os.replace`. A kill between leaves the
old report or none; the next call writes the same bytes (`gt::report_atomic`). No lock, no state.

**5.3 Destructive actions.** None: `GC` deletes nothing and replaces only `R/proof-green.json`, its own
name (`gt::writes_one_file`).

**5.4 Text the unit reads but does not control.** One surface, closed: a turn's `prompt`; a grant rests
on it. Grammar: `^/vsdd-factory:(setup|brief|drive|decide|feature)( .*)?$`, `drive` bare; or a first
character that is not `/` (a reply); or `vsdd init --auto-allow extended`. Anything else fails
`sessions`. `gt::typed_grammar`: a second reader, written from `PG`'s sentence "Runs", agrees over
generated lines. No model prose is read. Open surfaces: none.

## 6. Findings

None is assigned: `rewrite/findings/triage/widen-wave7.json` holds no entry of this unit, and the
ledger's one entry of E3, `AU-P2-12`, is fixed. Handed on with no entry (`O7` 3): P10-3, leg G-R2 of `O7`
(WB-skills-control-5 stays the orchestrating session's); the figures of items 7, 21 and 22, which
`figures` gives. `P3REQ-02` part 4, `P3REQ-03` and `P3REQ-05` part 9 are not this unit's.

## 7. Tests

`gt`, on `world`; each check's test first shows it `ok` on the clean world. `B<n>`: an entry of
`U/proof_green_breaks.json` (`{id, file, old, new, tests, why}`, in `GC`).

| Test | Proves | Break |
|---|---|---|
| `gt::paths` | 3.1's table: exit code and key set on every path; no `run.json`, no `proof.json`, `proof` `brown-bare`: exit 2, no file | B1: `_report` drops `limits` |
| `gt::clean_world`, `gt::table` | Row 1, through `C` as a child process (`-B`). `CHECKS` holds `Check`s named as 3.3; a raising one is reported under that name | B2: `main` returns 0 always |
| `gt::driver_ok` | `stopped` at `needs_person`; `origin.state` `failed`; a counted check of the record not ok: fail. `done`, and `stopped` at `until`: pass | B15: `origin` unread |
| `gt::sessions` | A second prompt `/vsdd-factory:drive`; a row `drive` in the phase `build`; a second row `drive` in the phase `feature`; one whose turn before it did not end of its own; the feature phase's one own row `drive` passes (ORCH-643); a killed turn; a `decide` of zero turns; `/vsdd-factory:spec` typed; `terminal vsdd config set`; a `say` | B3: the row `drive` passes |
| `gt::three_decisions` | Three pass; three with two taken merges pass and are named (ORCH-653); a settled `merge` with a bare packet, of a protected path, typed by another row or twice, typed before `spec`: fail; `release` open; one typed into another session; `spec` typed twice | B4: `settled_by` unread. B5: `== 3` to `>= 3` |
| `gt::config_by_code` | A key outside the tables; a toolchain key with another value; a key set in `A`; nothing changed | B6: the table test dropped |
| `gt::scaffold_alone` | Two stories in the first wave; a `feature` story there; another story's step before the gate | B7: the event half dropped |
| `gt::driver_resumed` | Another session id; no launch after a decision; `plan` after `brief`; `workflow` `""` | B8: the id not compared |
| `gt::route_done` | `next.kind` `workflow`; an open cycle; the driver `on` | B9: the last snapshot read |
| `gt::feature_delta` | Baseline `0.1.0` with the tag `v0.1.0`, and `v0.1.0` itself: pass. `0.1.0` and no tag; `tag_format` `rel-{version}` and the tag `v0.1.0`; no baseline; `standard`; no feature cycle: fail | B10: the stored value resolved without `tag_format` |
| `gt::prompts` | Item 52 and D5 by hand: none, 0; a denial, 1; a refused call of a `story` step, 1, and 1 when two attempts' copies hold it; of a `spec` step, 0 and `other` 1; a hook's block, 0; an agent with no transcript: not measurable; `--max-prompts 1` passes 1, stored | B11: step refusals not added. B21: no transcript reads 0. B22: counted a copy |
| `gt::escape_examples` | D6 by hand from `PG`'s sentence: none, null; 2 `unit` at story, 0 of 2; `unit` at story, `integration` at wave, 0 of 2; a new `unit` key at wave, 1 of 2; one key at both, 0 of 1; `unit`, `integration`, `system` at release, 2 of 3; `spec`, left out; `--max-escape 0.5` passes 0.5, fails 0.51 | B12: `release` reaches `integration` |
| `gt::escape_kept` | The figure stands after the close pruned `local/runs/` | B13: `local/runs/` read |
| `gt::agent_starts` | D7 by hand on six lines; 900 starts do not fail | B14: lines counted, not ids |
| `gt::not_measurable`, `gt::corrupt`, `gt::odd_names` | 5.1, row by row; no traceback | B16: no `kept/runs/` reads as no finding |
| `gt::remedy` | M1's remedy as typed: exit 0 or 1 | B17: M1 names no directory |
| `gt::report_atomic`, `gt::writes_one_file` | 5.2 (`os.replace` raising); 5.3 | B18: written in place |
| `gt::typed_grammar`; `gt::starts_nothing` | 5.4. A `claude` on `PATH` that writes a marker leaves none | B19: the pattern loses `^`. B20: a `claude --version` call |
| `gt::prompt_tie`; the cross test | 4.3; 4.2 (it skips only while `EP/record.py` is no file; a missing row fails) | - |

Environment: the template's list; no test pins a count of checks, a path's length or a bound in seconds.

## 8. Order of work, and what the builder returns

**8.1 The build.** Cut when `proof-drivers`' builder is done, from its built tree, which holds `RC`
and `DRV` (`O7`, THE ORDER OF THE CUTS; `close-out`'s rounds bind the runs, not this cut). Steps: `world` and `gt::clean_world`; the
checks in 3.3's order, each with its test; `figures`; the command; the breaks table; the cross test;
`PG`'s paragraph. The set: `gt`, `T/lint`, the four files of the story path, through the queue. Touch
nothing outside section 2. Return the template's seven items, `run_breaks.py`'s last line, and N1 to
N9 as the tree met them.

**8.2 The run plan** (the orchestrating session's; a shell outside the Bash sandbox). `$W` = a detached
tree of the commit; `R` under `~/.cache/vsdd-factory/e2e/` (`PR3-1`). Every session is
`PB.run_attempt`'s (`PB._command`: `--permission-mode default`, which Claude Code 2.1.333 accepts,
and `--strict-mcp-config`, which stays: question 6), on `R/plugin`, a copy of `$W/next/plugins/vsdd-factory`, in `R/project`; O-DRIVER judges
each (`PDR` 1.1).

**The proof, leg E3.** On `K`, the one commit. (1) `DRV green --tier cheap --dir R --total 75`; (2)
`C R`. It has passed when (1) exited 0 and (2) exits 0, neither alone (`RP` 3.2). Booked as the group
books: 0.115 dollars a start cheap, 0.21 roster (a story's 0.69 and 1.26 for 6 starts), the cap four
times that; starts = 80 + 8 a story + 8 a wave, the counts from G-R2. At 6 stories in 4 waves, 160
starts: cheap 18 dollars expected, 75 capped, about 3 hours; roster 34, 135, about 5. A failed check
is a fix round on the owner 3.3 names.

**Everything else of the runs is `O7`'s, THE ORDER OF THE RUNS,** which holds over `RP` 3.3 to 3.5
and 4.1: the home rule (E3's script types `setup`); what is made again after a fix on `K2`, with
E3's closed list of paths its sessions never execute; the order of the three proofs' runs; the
rehearsals G-R1 to G-R6 (the story tier with its `pr` leg, run once for this plan and
`proof-team`'s; P10-3; smoke probe 7; then, with `proof-drivers` built, the driver to `open=spec`,
to the end of the waves, a condition's command being the bare word `status` prints, and whole with
`C R`), each with its command and cap; the passages of `docs-user` to compare after a run.

**Open questions.** None for the builder. The user's are `RESOLUTIONS.md` 4, each built at its
default: the tier (cheap first: 75 dollars capped, about 3 hours; roster 135 more, about 5); a
prompt count above 0 at `extended` fails E3 (D5; else `--max-prompts <n>`, no code); the escape
rate is recorded only; E3 has no remote (N9), so that `PG`'s three typed decisions can hold; a merge decision of a dependency change arises
without a remote and is taken when the script answers it (ORCH-653). The
probes not shown (P10-3; a scratch home's sign-in) are legs G-R2 and B-R1 of `O7`. The public name
of `ES` D6's count stays by name: `gt::prompt_tie` ties it.
