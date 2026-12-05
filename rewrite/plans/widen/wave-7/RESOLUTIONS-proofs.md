# Wave 7, group Platform proofs: what was done with each finding of `REVIEW-proofs.md`

Written by the group's integrator on 2026-12-02. Only the two plans (`proof-green`, `proof-brown`) and
this file were changed. Each plan is under 28,000 bytes (27,953 and 27,839) and keeps its eight
sections. Code read: the trunk commit `df1669a3`. One thing changed after the review was written: `../wave-6/proof-drivers.md`
now stands (00:57 on 2026-12-02; 34,777 bytes, over its cap, not integrated, its own seam review not
seen). The review found no such plan; the plans are corrected against it, and it is cited as `PDR`.
Where `PDR` lacks something a check needs, the row is marked **asked** and listed in section 2.

The plans cite this file as `RP`. Section 3 holds the texts both plans rest on, stated once so that the
two cannot differ. Sections 4 and 5 hold passages that were moved out of a plan to keep it under the
cap, corrected for the findings: where a plan says `RP` 3.x, 4.x or 5.x, the text here is part of that
plan, and a builder or the orchestrating session reads it with the plan. "The close" names what
`ORDER.md`, `paths.txt`, `../wave-6/ORDER.md`, another group's plan or a spec page must still receive:
the integrator may not write those. Paths are abbreviated as in `../ORDER.md`; `EP` = `E/proofs`; `PB`
= `E/probe.py`; `RC` = `EP/record.py`; `DRV` = `uv run --no-sync python -B tests/e2e/proofs/run.py`,
from `next/`; `PG`, `PAGE` = `SP/packaging/proof-{greenfield,brownfield}.md`; `O7` = `ORDER.md` of this
wave; `L4` = `../wave-4/LAUNCH-NOTES.md`.

## 1. One line per finding

- **WG7-proofs-1: fixed.** One contract with one numbering, N1 to N12, stands in 3.1 and both plans refer to it; neither keeps a list of its own. It is written against `PDR` 3.1 to 3.4: the record is read through `RC.read` alone, `proof` holds the script's name (`green`, `brown-ingest`, `brown-bare`, `brown-import`, `brown-hub`) in place of a `run` key, and every `marks.*` key is gone: the checks read `turns`, `snapshots/<n>.json`, `kept/` and, for the start configuration, the first commit of the state branch. Six rows are asked of `proof-drivers` (N3, N8, N9, N10, N11, N12's `--until`); brown's PB-1 is withdrawn and is N10, an overlay that unit builds. For the close: section 2, items 1 to 3.
- **WG7-proofs-2: fixed.** `PDR` records the launch's ruling: the drivers carry no assertion but `P3REQ-02` part 4. `proof-brown` builds B8 (`P3REQ-03`) and B11 (`P3REQ-05` part 9) and records its part of each; `proof-drivers` keeps the fixtures and drivers and records its own. `P3REQ-02` part 4 is read back through the record's `checks`. Brown's builder writes one sentence into `PAGE` ("The assertions are code: ..."); the sentences on run 1, run 2 and run 4 are `proof-drivers`', which writes the page first (section 2, item 1). For the close: `../wave-6/ORDER.md` 1 and its group row still give the old split (item 2).
- **WG7-proofs-3: needs-a-person.** Planned, and coded against: the new lint failure is one commit a person pushes to the target branch before the standard feature is typed (N11; `PDR` PD-2 and its question 5). No other way was found: no session can be made to write a lint failure, only `gate wave` and `gate release` measure lint, and between a cycle's opening and its wave the driver has no turn. It is a hand commit of D33, so T-NOTICE lists it and `PAGE`'s last paragraph must change (section 2, item 6 b). B3 reads the mechanism: a failed wave round with a `/lint` finding at a commit that still holds the pushed file unchanged, then a `done` round; a failed round whose findings were trimmed is "not measurable: findings trimmed", never a fail.
- **WG7-proofs-4: fixed.** B4 passes when `first_release` is False in every `verify` answer, the first cycle's `baseline` is `ingest` and a later cycle's is the `version` of the cycle before it. The stand-in world opens the second cycle through `CY.cycle_open(..., baseline=surveys.feature.baseline_of(root))`.
- **WG7-proofs-5: fixed.** `feature_delta` reads the baseline as the code writes it (`P`'s `version`), resolves the tag through `release.tag_format` and accepts a value already in tag form. The world opens the feature cycle with `baseline_of`'s value after `cycle_close`. Break B10 is pinned to the mapping.
- **WG7-proofs-6: fixed.** One rule for the three proofs, 3.4: a diff of the tracked files of the plugin, `next/tests/e2e` and the doubles between the record's commit and the new one; a run stands only when every path is on its proof's closed list, given by path. No Python module of the plugin is on a list but the importer, which only `vsdd import` imports. For the close: the rule into `O7` 1.1 (item 3).
- **WG7-proofs-7: fixed.** The scratch home is 3.3, for every run whose script types `setup`: by `PDR` 3.3 that is E3 and E4's runs 1, 2 and 4 (run 3 types `vsdd import`). The check is `proof-team`'s stamp file. Brown's PB-2 is written only if rehearsal R1 answers no. The passage of `proof-team` lands after the proofs' commit and is no fix: it reruns nothing of E4 (3.4). For the close: `O7` 2 and 3 and `proof-team.md` say "runs 1 and 3" (items 3 and 4).
- **WG7-proofs-8: fixed.** One run order, 3.5; both plans' 8.2 refer to it. For the close: into `O7` 1.1; `proof-team.md`'s paragraph agrees with it but for the cap of six sessions, which the orchestrating session may set otherwise (items 3, 4 and 8).
- **WG7-proofs-9: fixed.** `prompts_wave` is not measurable when a `workflowProgress` agent of the judged attempts has no transcript; a refusal is counted once by agent id and `tool_use_id` across the attempts of the session; it is attributed by the agents' `step.recorded` lines (`wave`, `story`, or none), other steps' refusals being a figure. `GC` has its own reader, tied to `PB.refused_step_calls` by a test. Two breaks were added.
- **WG7-proofs-10: fixed.** Both `main`s exit 2 with their M1 and write or print no report when `run.json` or `proof.json` is absent, holds no object or names another proof; `judge` still returns its object. Exit 1 is kept for a judged record. `proof.json` has one reader, `RC.read`.
- **WG7-proofs-11: fixed.** Each module defines `Check = namedtuple("Check", "name fn")` and lists its checks as such; brown's `checks_for` returns them.
- **WG7-proofs-12: fixed.** Brown's row 2 of 1.4 is dropped; D5 says no driver imports `BC`.
- **WG7-proofs-13: fixed.** `PR.is_survey_payload` is cited at the base and the skip is gone. N8 of the old list is dropped: neither unit makes `EP/__init__.py`.
- **WG7-proofs-14: fixed.** `ref="refs/heads/main"`, `digest=` the 40 hex of `HEAD`, the branch not moved before the decision is settled.
- **WG7-proofs-15: fixed,** in another form. B2 reads every failed stage of every closure of every cycle. The proposed test by ancestry cannot fire: with N11 every gate's head descends from the pushed commit, and the lint check's finding names no file. B2 holds instead that at each such stage's commit the pushed file still stood unchanged, and that at the end the lint report still holds every identity of the baseline's lint part.
- **WG7-proofs-16: fixed,** in another form. "Every untouched contract in no story file" would fail a story that rightly cites an untouched contract beside the one it changes. B5 holds that no story of the cycle is for untouched contracts alone, with the plan gate passed and one untouched contract at least.
- **WG7-proofs-17: fixed.** B11 counts the `ingest` runs with `parent` `""`: exactly one, its `repository` `""`. The fact is asked of `hub-run` by name (item 5).
- **WG7-proofs-18: fixed.** Green's 8.1 states the cut point of `O7` 1; an earlier cut is a question for the close.
- **WG7-proofs-19: fixed.** 3.2: a proof's run passes when the driver's command exited 0 and the checks' command exits 0. Both check files hold `driver_ok`, `hooks_healthy` and `caps`; green's own `origin_driver` check is dropped, the driver's being read back, as in brown.
- **WG7-proofs-20: fixed** in the plans: each asks the close for four lines of `paths.txt` and its page; green's sentence reads "above the limit the user set (0 until then) it fails". For the close: item 3.
- **WG7-proofs-21: fixed.** Both plans say that a rehearsal typed by hand has no hook capture and no O-DRIVER until `origin-proof` is on the tree; brown's R2 "yes" names `workflow.launched` with `workflow: "ingest"` (5.1).

## 2. For the close and for the user

1. **Into `../wave-6/proof-drivers.md`,** before the unit is cut. The asked rows of 3.1: N3 (`commit`); N8 (`RC.KEEP` gains `runs/**/*.json`); N9 (a) and (b) (the recipe `empty` without a remote, which answers its question 2; `drive` typed before the `brief` approval); N10 (the known lint finding in a file no request names, a SARIF report, the two `config set` rows); N11 (the act `commit` in `DR.ACTS`, its PD-2, which answers its question 5); N12's `--until` condition for `brown-hub`. In `PAGE`, which it writes first: run 1, "Its lint failure is reported as SARIF: a part measured only as a failed exit status cannot fail a later gate ([[record:baseline]]). After the baseline is approved a person pushes one commit with a new lint failure: the wave gate of the feature fails on it and passes once it is fixed."; run 4, "Both repositories exist beforehand; one `ingest` run measures a baseline for each (P3REQ-05)."; and item 6 b's sentence.
2. **`../wave-6/ORDER.md`.** Section 1, the last sub-bullet: `proof-drivers` builds `P3REQ-02` part 4 as code and the fixtures and drivers of `P3REQ-03` and `P3REQ-05` part 9, whose assertions are `proof-brown`'s (B8, B11). Section 2, the row "Duties and proofs": "what each proof asserts, as code a stand-in can run" becomes "each driver's command and the record it leaves (`../wave-7/RESOLUTIONS-proofs.md` 3.1)". 1.1 gains that contract in the row of `proof-drivers`.
3. **`O7`.** Section 6: 3.1. Section 1.1: 3.2 to 3.5. Section 1, "With `proof-drivers` stay ...": the assertion of `P3REQ-05` part 9 is `proof-brown`'s. Sections 2 and 3: `setup` is typed in E3 and in E4's runs 1, 2 and 4, not "runs 1 and 3". `paths.txt`, for `proof-green`: `EP/green_checks.py`, `U/test_proof_green_checks.py`, `U/proof_green_breaks.json`, `X/test_proof_drivers__proof_green.py`, `PG` after `proof-drivers`; for `proof-brown` the same five with `brown` and `PAGE`.
4. **`proof-team.md`.** "E4's runs 1 and 3" becomes E3 and E4's runs 1, 2 and 4; its order of the three proofs is 3.5; leg S and 3.3 are one method.
5. **`hub-run` (wave 5).** Fixed by name: a hub-level `ingest` opens one run with `parent` `""` and `repository` `""`, a member's run naming it as `parent`.
6. **For the user.** (a) E3 with or without a remote. `PG` asserts three typed decisions; with a remote, readiness schedules a CI chore (`planlib.lacks`) whose merge of `.github/**` waits for a person (`SP/topics/human-stops.md`), a fourth. Planned: no remote, and `../ORDER.md` 7's "each uses the `gh` double" holds for E3 as the double on `PATH`, not called; else `PG`'s sentence changes. (b) Run 1's hand commit. `PAGE` ends "and none of the four runs above changes"; planned: "and of the four runs above only run 1 holds such a commit, the one that brings its new lint failure, which the gates list". (c) Whether a pass at the cheap tier is the proof, or the roster tier must pass too. (d) The limit of the prompt count (planned 0) and of the escape rate (planned none).
7. **Probes not shown.** P10-3 (4.1). Whether a headless session signs in under a scratch `HOME` and `CLAUDE_CONFIG_DIR`, and whether a plain reply typed by `--resume` continues `setup`'s conversation (5.1, R1; `PDR`'s question 1).
8. **For the orchestrating session.** The cap of six sessions in 3.5. Whether, on a later commit that holds the passage of `proof-team`, the hunk in `P/skills/setup/SKILL.md` is exempt from 3.4: a diff by file cannot exempt a hunk, so the ruling is written.

## 3. Texts both plans rest on

### 3.1 The driver's record (N1 to N12)

The promise is `PDR` 3.1 to 3.4. **asked**: `PDR` did not hold it when this was written (00:57).
**Corrected at the wave's close** (`RESOLUTIONS.md`, WC7-5, WC7-6): read again at 02:50 on
2026-12-02, `PDR` and its group's resolutions (`../wave-6/RESOLUTIONS-duties.md` 3.1, 3.2 and 5,
item 5) hold each asked row, as the column "Where" now says. Each row is read once more on
`proof-drivers`' built tree before `proof-green` and `proof-brown` are cut, and a row that tree
lacks is corrected in the proof's plan first. A cross test skips only while `EP/record.py` is no
file; once it is, a missing row fails.

| | Of the driver | Where | Read by |
|---|---|---|---|
| N1 | The run directory: `project/` (the hub's root in `brown-hub`), `plugin/`, `run.json`, an `attempt-<n>/` a session by `PB.run_attempt` with its hooks captured, `snapshots/`, `kept/`, `proof.json`. `PB.collect` reads it | `PDR` 3.1 | both |
| N2 | `RC.read(run_dir) -> dict`, the one reader of `proof.json`: neither check file parses the file itself. `proof` is `green`, or `brown-ingest`, `brown-bare`, `brown-import`, `brown-hub` (E4's runs 1 to 4); `tier`; `state`, `stop.reason`; `origin.state`; `checks`, `[{name, group, ok, text, counted}]`, `origin_driver` among them and, in `brown-bare`, `fix_red_reads_junit` | `PDR` 3.2, 3.5 | both |
| N3 | The record's `commit`: the 40 hex of `HEAD` of the tree `plugin/` was copied from (beside it `dirty`: a run whose record says `dirty` true is no run of `K`) | **asked**; `PDR` 3.2 | both: `record`; 3.4 |
| N4 | `turns`, in order, each with `n`, `phase`, `row` (an opening row's `id`, or `decide`, `drive`, `say`, `recovered`), `act` (`session`, `reply`, `terminal`, and N11's `commit`), `prompt`, `into`, `session_id`, `attempt` (its `n` in `run.json`; null without a session), `tools`, `decision` (`{id, kind, choice}` or null), `exit_code`, `killed`, `snapshot` | `PDR` 3.2, 3.3 | both |
| N5 | `snapshots/<n>.json`, taken after turn `n` (0: after the build): `status`, the whole reply of `vsdd status --json`; `heads`, each ref of `refs/heads` and `refs/tags` with its commit | `PDR` 3.2 | green `route_done`; brown B2, B3, B9 |
| N6 | `DRV <proof> [--dir D] [--tier cheap\|roster] [--total USD] [--until COND] [--claude BIN] [--claude-home H]`; exit 0 only when the script ended or `--until` held, O-DRIVER passed and each counted check passed | `PDR` 3.1 | 8.2 of both; the cross tests |
| N7 | The stand-in: `U/proof_drivers_world.py` behind `--claude` (a `sh` wrapper), fed by `$PROOF_WORLD` | `PDR` 2 | the cross tests |
| N8 | `RC.KEEP` also matches `runs/**/*.json`: `kept/runs/<run>/steps/<workflow>/<subject>/<name>.<n>.json` holds each step record after the release pruned `local/runs/` | **asked**; `PDR` 3.2 (`kept`), D4 | green `escape_rate` |
| N9 | Script `green`: (a) the recipe `empty` has no remote (section 2, item 6 a); (b) phase `build` ends its opening rows with `session /vsdd-factory:drive`, expecting `open=brief`, so that each of the three decisions is typed into the driving session; (c) the cap `drive` allows no tool beforehand, and `setup` is answered `extended` | (a), (b) **asked**: `PDR` 3.4 and D5; D2. (c) `PDR` D3, 3.3 | green |
| N10 | `brown-ingest`, the recipe `brownfield`: the known lint finding lies in a file no request of the script names (`PDR` 2 puts it in `tally/spread.py`, which the bug fix edits); the lint command writes a SARIF report; `[commands] lint` and `lint_report` name the command and the report before `ingest` measures, by rows `terminal vsdd config set commands.lint <command>` and `terminal vsdd config set commands.lint_report <path>` after `setup`, or by detection | **asked**; `../wave-6/RESOLUTIONS-duties.md` 3.1 (the two rows, `commands.lint_report sarif:build/lint.sarif`) and 3.2 (the finding in `tally/units.py`) | brown B1, B2 |
| N11 | `brown-ingest`, the first opening row of phase `feature`, act `commit`: as the person, one new file that holds exactly one lint finding and that no request names, committed on the branch checked out in `project/` and pushed to its upstream; the turn has `attempt` null and a snapshot. It is the only turn of that act | **asked**; `PDR` 3.3 (the act `commit`, its text `<destination>=<source>`; PD-2 withdrawn) | brown B2, B3 |
| N12 | What the scripts hold: `brown-ingest` recovers two contracts or more and its feature changes none of one; `brown-bare` has a remote, no tests, no `.github`, and a phase `second`, and types the person's lines before its first run (the test command, `test_report` as `junit:build/junit.xml`, the tests glob `["tests/**"]`), as `brown-ingest` types four (ORCH-521); `brown-import` begins with `terminal vsdd import --auto-allow extended`; `brown-hub` has two members and one request across both, and is run with `--until` a condition that holds when the wave has closed, `verify` and `release` at a hub being `hub-deliver`'s and asserted by no check (`O7` 10.6) | `PDR` 3.3, 3.4; the condition **asked**: `PDR` 3.3, `waves=passed` | brown B5, B7 to B13 |

`PDR` 3.2 now says what `RC.read` does with an absent file (`OSError`) and with one that holds no
object (`ValueError`). Both check files take either, and a result that is no object, as "no record"
(exit 2, M1). A condition's `<command>` is the bare word `status` prints (`next=workflow:verify`):
`PDR` 3.3 refuses one that holds `/` or `:`.

### 3.2 When a proof's run has passed

A proof's run has passed when the driver's command exited 0 **and** the checks' command exits 0 on its
directory; neither alone is a pass. So that the second is never read alone as a pass over a stopped
driver or a failed O-DRIVER, each check file holds the same three checks after `record`:

- `driver_ok` (group `enforceable`, counted): the record is on an exit 0 path of `PDR` 3.1 (`state`
  `done` with `stop.reason` `""`, or `stopped` with `until`), `origin.state` is `passed`, and each
  counted entry of its `checks` is ok. `checks` or `origin` absent: not measurable.
- `hooks_healthy` and `caps`: the two entries of `PB.GENERAL_CHECKS` of those names, taken from that
  public tuple by `name`, their `fn` run on the evidence. They hold over a chain of sessions: no event
  line of a bad type anywhere; `vsdd validate` and every cap. ONE SPARING, ruled on 2026-12-05
  (ORCH-508), made in `green_checks.py`: where the probe's `hooks_healthy` fails with exactly its
  sentence for `n` lines of `rule.timeout`, and every one of those lines carries `cause` `load` (the
  product's own mark of a deadline the machine caused, ORCH-168), and they number at most two in a
  leg, the check answers ok and names each (rule, hook event, milliseconds), and the report's figure
  `hooks` lists them; every other answer of the probe stands word for word, its not-measurable
  answers too. `brown_checks.py` follows by a rider of proof-brown; until then the cross test holds
  the three checks equal on worlds that carry no such line.

The other five entries of that tuple judge one story session (its last attempt against the story
script; twelve agent starts) and stay the story tier's, which passed on the same commit (`O7` 1.1). A
session's end and its origin are the driver's stops and O-DRIVER (`PDR` 3.1).

The three checks are written twice, once a file, and held equal by
`X/test_proof_green__proof_brown.py`, `proof-brown`'s (`O7` 6, row 3; WC7-15).

### 3.3 The scratch home

**Replaced at the wave's close** by the home rule of `O7`, THE ORDER OF THE RUNS (WC7-9; the
orchestrating session's ruling of 2026-12-02): a run signs in from the caller's home; the stamp's
`find` reads the person's whole Claude Code configuration directory but what a session writes by
itself; a scratch directory is used only once leg B-R1 has shown that a session signs in there.
What follows is kept for its reasons; where it differs, `O7` holds.

`L4` and `O7` 3: a run that types `setup` keeps `HOME` and the Claude configuration directory in a
scratch directory and holds that nothing outside it was written. By `PDR` 3.3 the scripts `green`,
`brown-ingest`, `brown-bare` and `brown-hub` type it. Each such run is started as `HOME=<D>/home DRV
<proof> --dir <D> --claude-home <D>/home/.claude ...`, with the sign-in token and `UV_CACHE_DIR`
exported in that shell, after `touch <D>/stamp`. Afterwards `find` over the caller's own
`~/.claude/settings.json`, `~/.claude/CLAUDE.md` and the shim's path, with `-newer <D>/stamp`, prints
nothing; that is the method of `proof-team`'s leg S. A file that other running sessions write
(`~/.claude.json`, `~/.claude/projects/`) is not in the list: it is newer whatever the run did. If a
session does not sign in that way (section 2, item 7), the script's `setup` rows become `terminal vsdd
init --auto-allow extended` (`PDR`, question 1), no `setup` is typed, and no scratch home is needed.

### 3.4 After a fix: which runs are made again

**As corrected at the wave's close** (WC7-1, WC7-2): the rule stands, and `O7`, THE ORDER OF THE
RUNS, holds it with the three closed lists in one place: M5's is written there (its diff also reads
`next/tests/team`, which its run executes), `E/team_run.py` and the plugin's `README.md` are on
E3's and E4's, and the two written exemptions (the passage; `LG.MINUTES`) are there.

One rule for the three proofs. On the new commit `K2`: `git diff --name-only <the record's commit> K2
-- next/plugins/vsdd-factory next/tests/e2e next/tests/doubles`. A run is made from a detached tree
of its commit and the driver refuses a build that drifted (`PDR` 3.1), so the tracked files at the
record's commit are what the run executed, and no `__pycache__` shows. A run stands only when every
path printed is on its proof's closed list of paths its sessions never execute, given by path (E3's
in `proof-green.md` 8.2; E4's, a run each, in 5.2; M5's in `proof-team.md`); otherwise the story run
is made, then the run again, whole. No Python module of the plugin is on a list (an import is an
execution) but the importer, `S/imports/` and `S/cmd_import.py`: at the base only `cmd_import.py`
imports the package, and the dispatcher imports that module only to resolve `vsdd import` or to list
every command. A change of a checks file alone needs no run: its command is run again on the kept
directory. No run is resumed across commits. The passage of `proof-team` in
`P/skills/setup/SKILL.md` lands after the commit on which the three proofs passed and is no fix: it
reruns nothing (`O7` 2).

### 3.5 The three proofs' runs, in order

**Taken whole into `O7`, THE ORDER OF THE RUNS** (WC7-7), which adds the two real runs that lie
outside the proofs' window (the recipe's; leg S) and what stands on `K`.

On the one commit `K`, after what `O7` 1.1 lists held there:

1. M5-a (`pytest tests/team`), which starts no session.
2. Together: M5-b (two sessions), E3 (one) and E4's runs 3 and 2 (one each), the cheapest of E4.
3. E4's runs 1 and 4 when M5-b has ended.

At most six sessions of the proofs run at once, unless the orchestrating session sets another number.
Unit builds and fix rounds may run beside them (`../ORDER.md` 7: the user documents are written beside
the proofs); no whole-suite run and no other real session does. Each run has its own run directory,
project, plugin copy and double state; the runs share the tree of `K` (read only), the sign-in and the
`uv` cache.

## 4. `proof-green`: passages moved out of its plan

### 4.1 Rehearsal R2: P10-3 (its 8.2)

`brief`, `spec` and `plan` under `drive`; 20 dollars, an hour; typed by hand, so it has no hook
capture and no O-DRIVER until `origin-proof` is on the tree: its "yes" names the origin by the
`workflow.launched` line. `$W` is the stack's top; `R` is new under `~/.cache/vsdd-factory/e2e/`.

Set-up: `mkdir -p R/project && cd R/project && git init -q -b main`, a local identity, `git commit -q
--allow-empty -m init`; `cp -R $W/next/plugins/vsdd-factory R/plugin`; `R/plugin/bin/vsdd init
--auto-allow extended`, exit 0 (else a finding for S1, and no session); `cp
$W/next/tests/e2e/sample-project/README.md notes.md`.

Sessions, each the line of `PB._command` (`claude -p "<line>" --plugin-dir R/plugin --permission-mode
default --settings '{"sandbox":{"enabled":false},"attribution":{"commit":"","pr":""}}' --output-format
json --model sonnet --effort medium --max-budget-usd <cap> --setting-sources project,local
--strict-mcp-config [--resume <sid>]`), with `PATH=R/plugin/bin:$PATH`,
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, `VSDD_TEST_TIER=sonnet:low`, in `R/project`, standard input
closed:

- **a** `/vsdd-factory:brief notes.md` (0.5 dollars a turn), then, resumed, "Take every answer from the
  notes; I add nothing." until it asks nothing, and "The draft is ready." (ten turns at most);
- **b** `/vsdd-factory:drive`, a new session (1 dollar);
- **c** `/vsdd-factory:decide brief approve` with `--resume <b's id>` (8 dollars);
- **d** `/vsdd-factory:decide spec approve`, resumed (8 dollars).

**Yes:** b ends by itself, `local/driver.json` `paused` at `brief`, no denial; c's result has b's
session id, and the event log holds `decision.recorded` (`brief`), then in that session
`workflow.launched` with `workflow: "spec"`; c ends paused at `spec`; d launches `plan` likewise and
ends with the driver `off` (the next is `wave`, which this tree does not ship); `drive` was typed once.
The plan closure's `waves` give the booking's counts.

**No, and what each changes:** the typed command is not expanded in the resumed session (zero turns, no
`decision.recorded`): the driver types into an interactive session, as `../wave-5/origin-proof.md` 3.2
drives one, and green's D2 falls; recorded and nothing launched: a fix round on K1 or H7; `vsdd driver
on`, `pause` or an edit of the draft among the denials: H6; another session id after `--resume`: H7,
S2b; `workflow: ""`: K1.

## 5. `proof-brown`: passages moved out of its plan

### 5.1 Rehearsals R1 to R3 (its 8.2)

Legs for the orchestrating session from the stack's top (`$W` =
`/Users/jmagady/dev2/vsdd-factory-units/fix-battery-import`), `$D` new under
`~/.cache/vsdd-factory/e2e/`. R1 and R2 are typed by hand: no hook capture and no O-DRIVER until
`origin-proof` is on the tree. `S` is the line of `PB._command` as 4.1 gives it, with `--allowedTools
"<list>"`.

- **R1: `setup`, never typed for real** (0.5 dollars, 5 minutes a turn). `sh
  $W/next/tests/e2e/make_sample_repo.sh -n $D/project; cp -R $W/next/plugins/vsdd-factory $D/plugin;
  touch $D/stamp`. In `$D/project`, with `HOME=$D/home CLAUDE_CONFIG_DIR=$D/home/.claude
  PATH=$D/plugin/bin:$PATH` and the owner's sign-in token exported in that shell: `S` with `-p
  "/vsdd-factory:setup"`, `--allowedTools "Bash Read Write Agent"`, a cap of 0.5, into `$D/s1.json`;
  then with `-p "extended" --resume <its session_id>`; then with `-p "no"` for the four offers.
  **Yes:** `$D/project/.factory/factory.toml` holds `scope = "extended"`; `vsdd -C $D/project status
  --json` reads `condition` `ready`; 3.3's `find` prints nothing; `find $D/home -type f` shows what was
  written. **No:** a session that does not sign in, or a resumed turn that does not go on from the
  scope question: `PDR`'s question 1 is answered no, the `setup` rows become `terminal vsdd init
  --auto-allow extended`, and brown's builder writes PB-2.
- **R2: `ingest` and the approval** (8 dollars, 45 minutes), on R1's project: `S` with `-p
  "/vsdd-factory:ingest"`, then `-p "/vsdd-factory:decide spec approve"`. **Yes:** the event log holds
  `workflow.launched` with `workflow: "ingest"` in that session (the origin: item 107); the `spec`
  decision opened, then approved; B1 reads `mode` `exit`, which is N10, measured.
- **R3: `vsdd import`** (no session), in `$W/next`: `uv run --no-sync python -B -c "import pathlib,
  tempfile; from tests.unit import importer_layouts as L; r = L.legacy_project(pathlib.Path(
  tempfile.mkdtemp()), 'in-flight'); print(r, L.run_import(r))"`, then `sh
  plugins/vsdd-factory/bin/vsdd -C <r> status --json`. **Yes:** `state` `imported`; `next` is `feature`
  with a request of the report.
- With `proof-drivers` built (`PDR` 8): `DRV brown-ingest --until open=spec` and `DRV brown-bare --until
  open=spec`; `DRV brown-import --until next=workflow`; the later phases as `wf-feature`, `wf-wave`,
  `wf-verify` and `release` close; `DRV brown-hub` with `hub-run`.

### 5.2 The paths a run's sessions never execute (its 8.2; the lists of 3.4)

Closed, by path. A path that is on no list makes the run again. **As corrected at the wave's
close:** the row "each" also holds `E/team_run.py` and `P/README.md`; `O7` has the lists as they
hold.

| Run | Its list |
|---|---|
| each | `WF/{discover,maintain}.js`; `EP/green_checks.py`, `EP/scripts/green.toml` and the three other `brown-*.toml`; `E/briefs/`, `E/smoke/`, `E/tier.py`; `E/fixtures/{story-ready,holdout,story-behind-flag}/` |
| 1, `brown-ingest` | also `WF/multi.js`; `S/imports/`, `S/cmd_import.py`; `E/fixtures/{no-tests,legacy-tally,hub}/` |
| 2, `brown-bare` | also `WF/multi.js`; `S/imports/`, `S/cmd_import.py`; `E/fixtures/{legacy-tally,hub}/` |
| 3, `brown-import` | also `WF/{ingest,multi}.js`; `E/fixtures/{brownfield,no-tests,hub}/` |
| 4, `brown-hub` | also `S/imports/`, `S/cmd_import.py`; `E/fixtures/{brownfield,no-tests,legacy-tally}/` |

### 5.3 Facts about tools (its 4.4)

- A lint part of mode `exit` that failed at the baseline "cannot fail this gate"
  (`BL.judge_findings`). The sample's `factory.toml` holds `lint_report = ""`, and its `tools/lint.py`
  prints `path:line: message` and writes no SARIF: hence N10.
- Only `gate wave` and `gate release` measure lint (`gate_wave.py`'s check `lint`, which
  `gate_release.py` reuses for its baseline part): no story gate does.
- The lint check answers with one failure, "lint fails on what the baseline does not list: <n> new,
  <m> failed", and names no file (`gate_wave.py`, the baseline judgement of its lint check): hence B2
  and B3 read the tree at the stage's `sha`, and tell the new finding from the inherited one by
  whether the pushed file still stood there.
- Evidence is dropped when a unit closes (the driver's watch keeps it under `kept/`). The rounds of a
  tracked closure stay, but `GW.trim_rounds` empties the `findings` of every round but the newest
  when the closure nears its cap: a failed round with none is "not measurable: findings trimmed".
- `PR.is_survey_payload` is public at the base (the last lines of `E/probe.py`).
- `EP` needs no `__init__.py`: with one in `tests/` and `tests/e2e/` and none in `proofs/`, the
  module imports as a namespace package (`proof-green.md` 4.4 a).
