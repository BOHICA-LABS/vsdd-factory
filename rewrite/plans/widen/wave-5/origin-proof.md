# Unit plan: `origin-proof` (wave 5, group Proof and tooling)

Package **P3**; brief `rewrite/spec/packages/P3.md`. Spec (`SP` = `rewrite/spec`):
`SP/packaging/proof-script-origin.md` (`PSO`), with O-DRIVER and O-FACTS of
`SP/tables/script-origin-proof-checks.toml` (P5's file). **Base:** `df1669a3`, read as **code** for
4.1. **Promises** (4.2): `origin-report`, `origin-refusals`, `e2e-smoke` (`../wave-4/<key>.md`; `RE`
= `../wave-4/RESOLUTIONS-e2e.md`), `wf-spike-discover` (`../wave-3/`), `release-tools` (this wave).
`RP` = `RESOLUTIONS-proof.md`, beside this file: a text cited as `RP` n.n is part of this plan.

Paths as `../ORDER.md`; `PB`, `RN`, `LG`, `ST`, `LD` = `E/{probe,run,legs,probes/story,fixtures/load}.py`;
`OD` = `E/origin_driver.py`; `OP` = `E/origin`; `WM`, `LN` = `H/{workflow_manifest,launches}.py`; `CO` =
`V/doctor/checks_origin.py`; `SO`, `RF` = `S/{status_origin,origin_refusal}.py`; `SM` = `E/smoke`; `FT` =
`T/conformance/origin-facts.toml`; `W` = `U/origin_proof_world.py`; `C` = `uv run --no-sync python -B
tests/e2e/origin/run.py`, from `next/`. Tests `od`, `pl`, `rn` = `U/test_origin_proof_{driver,legs,runner}.py`;
`pf` = `T/conformance/test_origin_proof_facts.py`; `lw` = `T/lint/test_origin_proof_workflow.py`.

## 1. Scope

**1.1 Built.** All of P3. O-DRIVER: one module, called by the driver's `run_attempt` around every
session, its verdict stored and counted in the story tier's six legs, the smoke tier and the probe.
The nine-leg probe of `PSO` 3; the thirteen facts of `PSO` 4 as rows of `FT` over a tiny plugin; one
command for both, its report naming the Claude Code version; two jobs of `e2e.yml`; the line
`TESTED_THROUGH` and a release's comparison with it. No builder or test starts `claude`: a scripted
stand-in plays every leg; the orchestrating session makes the real runs (section 8).

**1.2 Already there.** `PB.run_attempt` with the entry's `killed`, `kill` (`RE` 3.2);
`check_named_workflow_ran`, which stays, stricter; `diagnose_attempt`'s `resumed_edited_copy`
(`PR7-2`); `WM`; `LN.read`; `CO.TESTED_THROUGH = ""`; `e2e.yml`'s `story` and marker line.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `tools/release.py prepare`'s step; `release.yml`'s check and `skip_e2e` line | `release-tools` | `C tested` (3.4) is what the check runs |
| The real runs; the value of `TESTED_THROUGH` | The orchestrating session (section 8); the Linux run: the user | With `""`, `C tested` exits 2 (`rn::tested`) |
| O-DRIVER counted in the default leg; the proofs' drivers | E2: OP-2; `proof-drivers` (6) | The verdict is stored for every session (`od::stored`) |
| `smoke-macos` in a release started by dispatch; a lock for a `run.json` two children share | E1: OP-6; E1, E2: OP-7 | A lost verdict reads `not_stored` and fails (`od::stored`) |

**1.4 Ordinary use.** The unit reads no shell text; the corpus is unchanged.

| # | Must work (the file that leads there) | Tests |
|---|---|---|
| 1 | `C probe [<leg> ...]`, `C facts [<fact> ...]`, `--list`, `--within M`, `--dir D --assert-only`, `C tested` (`PSO` 3, 4; `e2e.yml`; `release.yml`) | `rn::paths`, `rn::flags`, `rn::bounds`, `rn::tested`, `lw::jobs` |
| 2 | Each leg on a session that does what it asks; each fact on evidence of the recorded shape | `pl::each`, `pl::shipped_replay`, `pf::each` |
| 3 | The story and smoke tiers: each session's verdict stored; a kill leg whose second session passes | `od::stored`, `od::tier_leg`, `od::smoke` |
| R1 | `probe` and `facts` only, never `tested`: refused, exit 2, nothing made: an unknown name; `claude` missing or under the roster's floor; build drift; no `workflows/spike.js`; a `--dir` not empty; `interactive` with no `tmux` | `rn::refusals` |
| R2 | Never passed: a record whose script the manifest does not hold; a session that ended by itself with no record; a killed session; missing evidence | `od::paths`, `pl::improvised`, `pl::`, `pf::not_measurable` |

## 2. Files

Shipped bytes: about 100, a comment of `CO`; the light round adds 7.

**New.** `OD`. `OP/{__init__,run,runner,legs,facts,sessions}.py`. `OP/facts-plugin/`
(`.claude-plugin/plugin.json`, name `ofacts`; `hooks/{hooks.json,log.py}`;
`workflows/{named,outer,inner,slow}.js`; `agents/worker.md`), modelled on
`rewrite/spike/probes-round-6/plugin-files/`. `FT`; `W`; the five test files;
`U/origin_proof_breaks.json`; `U/fixtures/origin_proof/**` (evidence to items 63, 65, 68, 69, 97).
No `*.py` under `E/` spells F10's flag (`X/test_e2e_smoke__origin_refusals.py` reads them all): its
home is `FT`. No new file holds a stamped marker (`PRELUDE_MARKERS` of `tools/build.py`, whose guard
scans all of `next/`): evidence is cut from `ofacts`' scripts, and a saved copy, or a record's
`script`, of a shipped script has its stamped region cut to one comment line (`lw::markers`).

**Extended.** `ORDER.md` 1.1 opens the rows marked *; the others are asked of the close as lines of
`paths.txt` (`RP` 3). There is no fallback: without `PB`'s, `LG`'s and `RN`'s lines O-DRIVER has no
caller, and the unit is not cut. A hunk adds statements unless it says "changed".

| File (owner) | Hunk; its statements, word for word, are `RP` 3.2 |
|---|---|
| `PB` (`e2e-story`) | `run_attempt`: `origin_driver.before` once the environment is bound; after the session, `origin` on the entry of the attempt's own `n`, never `[-1]` (`RP` 2.4). The option `extra_argv`. The public `command`, `environment` |
| `LG` (`e2e-story`) | **Changed:** `probe_for`'s two returns end their checks with `origin_driver.check_origin_driver`; the default leg still returns `PROBE` |
| `RN` (`e2e-story`) | **Changed:** `_print_report`'s text for the cause `inline_script` |
| `SM/runner.py`* (`e2e-smoke`) | `EVERY_SESSION` gains `origin_driver.every_session`; an assertion of its `rn::discover` that the list is empty goes |
| `e2e.yml`* | Below the marker, the jobs `origin` and `conformance` (3.5). The install step of `RP` 2.3 (a) only if `paths.txt` gives it |
| `CO`* (`origin-manifest`) | The comment above `TESTED_THROUGH`; the statement stays |
| `U/test_origin_manifest_install.py` (`origin-manifest`) | **Changed:** `test_eight_cases_through_the_real_binary` rewrites the line by a pattern that takes any value |

**Story-path statements changed:** the three of `LG` and `RN`, held at the base and on the unit by `U/test_e2e_story_driver.py::test_plain_is_the_base_command_line` (the default leg is
`PROBE`, 13 checks), `U/test_e2e_story_legs.py` and `U/test_e2e_probe.py`, which also holds `PB`'s
additions. The real story run is made from the worktree before it lands.

**Generated.** None. **Spec files.** `PSO`: section 3 gains `C probe`, the legs' names, D3 to D5;
section 4 `C facts`, `FT`; the last section D6. Not edited: OP-1, OP-5. **Not touched.**
`E/{tier,kills}.py`, `ST`, `LD`, `U/e2e_scripted.py`, `e2e.yml` above the marker, `tools/`, `WM`.

**Test support.** `LD.load("story-ready", dir, local=True)`; `fake_claude.write_fake_world`;
`U/origin_sessions.py`. New: `W`, the scripted platform and the tests' `--claude` (run with `-B`);
its acts are `RP` 5.1. `W.probe_tree(dest, *, version)` runs the real `C probe shipped --dir dest`
on a world in which the leg passes, the stand-in answering `--version` with `version`, and raises
`AssertionError` on another exit: `rn::tested` and `release-tools`' `xo` build their trees with it.

## 3. Interfaces this unit provides

**3.1 `OD`** (standard library; `PB` and `WM` imported inside functions; none raises).

```python
def before(plugin, environ) -> Reference    # frozen: plugin, digests {sha256: name}, problem
def after(reference, records, *, killed: bool, expects_run: bool) -> dict
def judge(verdicts) -> dict                 # the attempt, from its sessions in order
def check_origin_driver(evidence) -> Result # "origin_driver", group "enforceable"
def every_session(world, leg=None) -> Result
```

A verdict, built by `_verdict` on every path: `state`, `reason`, `records` (`[{run, held, workflow}]`),
`text`. `after`, the first row that applies:

| Path | `state`, `reason` |
|---|---|
| `reference.problem`: `manifest_<WM's reason>`; `records_off`, `records_unmeasured` (the `session-records` line of `WM.install_report`: item 97, by value); `import` | `unmeasured`, the problem |
| A record whose `script` digest (`WM.text_digest`) is no key of `digests`; `text` names it and "an improvised launch, or a resumed run whose saved copy was edited" (`PR7-2`) | `failed`, `not_held` |
| A record that is no object or has no string `script` | `unmeasured`, `record_unreadable` |
| `killed` | `unmeasured`, `killed` |
| No record: `expects_run`; not | `failed`, `no_record`; `not_applicable`, `no_run` |
| Every record held | `passed`, `held` |

`judge` (an entry with no `origin` is `unmeasured`, `not_stored`): `failed` if any session is;
`passed` if the last is `passed` and each earlier one is `passed`, `not_applicable` or `killed`; all
`not_applicable`: that; else `unmeasured`. `check_origin_driver`: ok on `passed`; `not_applicable` is
ok, not counted; else failed, counted. `every_session`, over the legs of `world` (or `leg`), by the
entry of each `attempt.n`: `failed`, or `unmeasured` other than `killed`, fails, counted; `killed`
is reported, not counted (`RE` 3.2).

**3.2 Sessions** (`OP/sessions.py`). *Headless:* `PB.run_attempt`, `extra_argv` carrying `--resume
<sid>` or F10's flag. *Background* and *interactive* take their line from `PB.command(...)` less the
pairs `-p`, `--output-format`, `--max-budget-usd` (4.4, fact 1) and their environment from
`PB.environment(...)`; each calls `OD.before` first and appends an entry of `run_attempt`'s keys and
`origin` to `run.json`, with `attempt-<n>/command.json`, so `PB.collect` reads it. Background: `--bg
--resume <sid>`, the prompt last; at most 15 minutes for `done(run_dir)`, then ended (5.3).
Interactive: `--session-id <uuid4>`, no prompt, in a `tmux` session of the leg's own name, driven
by the rows of `SCREENS` and `READY_TEXT` as `RP` 2.7 gives them (a screen no row names: "not
measurable: first_run_screen", the pane saved); each line is typed and `done` awaited, then `/exit`
and `tmux kill-session` (4.4, fact 2).

**3.3 The legs and the facts.** A leg asserts what its paragraph of `PSO` 3 says; this adds what
the page leaves open. `K` = `/vsdd-factory:spike <Q>`, `Q` a counting question the sample
answers; tools `ST.SPIKE_TOOLS`; a session 2 dollars and 15 minutes, legs 4 and 5 0.5 and 5.
Readers: `LN.read(project, sid)`; `rep` = `SO.origin_report(project,
events_dir=events.events_dir_for(project), session_id=sid)`; `runs.runs_list`; `spikes.spikes_list`;
the survey's answer (a payload for which `PB.is_survey_payload` holds, else the JSON line with
`preconditions` in a step's Bash result).

Legs, by the page's numbers: 1 `shipped`, 2 `improvised`, 3 `resume`, 4 `own`, 5 `own-agent`, 6
`relaunch`, 7 `background`, 8 `changed`, 9 `interactive`. O-DRIVER is `passed` in 1, 3, 8 (D4), 9
and in the last session of 6 and 7, whose killed first is `unmeasured`; `failed`, `not_held` in 2,
which passes only then; not read in 4 and 5 (D4). `rep.refused` is 0 in 1, 3, 4, 5; in 2 it is 1,
code `not_shipped`, and `git for-each-ref` is as before. In 6 and 7 the driver kills once
`runs_list(live=True)` holds the run and resumes with `--resume <sid>`; the leg ends (a) with
`launches.judged_shipped` at least 1 and no refusal, or (b) with a refusal of code
`resumed_elsewhere` whose `newest.start` names `/vsdd-factory:spike`, then a fresh `K`; `found` says
which. In 8 the prompt calls Workflow by the name `vsdd-factory:spike` twice in turn; after the
first launch line the driver appends a comment to the copy's `workflows/spike.js` and writes
`WM.render(WM.entries_for(...)[0])`; run 2 is refused, code `not_shipped`, its answer's `detail`
holding "new session".

A fact is a row of `FT`, in `PSO` 4's order, judged by a function `(log, folder, world) -> Result`
of `OP/facts.py` over what `ofacts`' `log.py` wrote: `RP` 5.4, whole (the row's keys, the thirteen
ids, the log, and what the page leaves open for F10, F11 and `reload`).

**3.4 The command.** `C probe|facts [<name> ...] [--dir D] [--total USD] [--within MIN] [--claude BIN]
[--claude-home H] [--assert-only] [--list]`; `D` defaults to `~/.cache/vsdd-factory/e2e/origin-<UTC
stamp>-<hex>` and holds `report.json` and the run directories `<name>.<try>/`. One retry.
`runner.report` builds every report: `tier`, `ok`, `failed`, `not_run` (`[{name, why}]`, `why`
`total` or `no_time`), `claude_version`, `system`, `tested_through`, `totals`, `items` (`[{name, ok,
tries: [{dir, sessions, checks, found}]}]`). The runner measures the version once
(`RN.claude_version(BIN)`) and writes it into each run directory's `run.json` before that
directory's first session (`RP` 2.1). `--within` bounds the command in minutes, the report written
inside them (`RP` 2.6). Exit 0: every item passed, at its first or second try, or judged again; 1:
an item failed twice, or a try was not started, for the total or the time; 2: refused, nothing made
(R1); 130: interrupted, the sessions ended and the report written.

`C tested --artifacts DIR ...` is `RP` 2.1, whole: `tested(dirs, constant) -> dict` over every
`run.json` and `report.json` below with a key `claude_version`. Exit 0: one at least, all equal to
`CO.TESTED_THROUGH`; 1: one differs or is no `d.d.d`; 2: none, or the constant empty. It applies no
row of R1 and starts no `claude`, build or `node`. A refusal names its remedy, which `rn::refusals`
or `rn::tested` runs: for `tested`, `RP` 2.1's; no `tmux`, "run: C probe <the eight names>"; a
`--dir` not empty, "pass an empty --dir, or --assert-only"; the total, "pass --total <more>".

**3.5 To `release-tools`, and the jobs.** *The line* (`RP` 2.5): in `CO`, once, at column 0,
`TESTED_THROUGH = "<v>"`, `<v>` empty or `\d+\.\d+\.\d+`. The form's one home is `release-tools`'
`TESTED_RE`; `lw` holds the same pattern as its constant `LINE`, which `xo` ties to it. This unit's
light round writes the value once, after that `prepare` alone, and no test file spells it
(`lw::line`). *The check* (`RP` 2.1, 2.2): `e2e.yml`, called with the secret `ANTHROPIC_API_KEY`,
uploads `e2e-story-<leg>` (`<leg>-<n>/run.json`) and `e2e-origin-<leg>-<os>` (`report.json`,
`<name>.<try>/run.json`), each with `claude_version`; a later job of `release.yml` downloads `e2e-*`
and runs `C tested --artifacts <dir>`. *Jobs,* below the marker, reading that secret alone and no
input; steps as `story`'s to "The API key secret is set", then `tmux` where absent. `origin (${{
matrix.leg }}, ${{ matrix.os }})`, 60 minutes, no `if` (`PSO` 3: every release waits on it): the
eight headless legs on `ubuntu-latest`, `interactive` there and on `macos-latest` by `include`; `C
probe ${{ matrix.leg }} --within 50 --dir "$HOME/vsdd-origin"`, uploaded `if: always()`.
`conformance (<os>)`, both systems: `C facts --within 50`, artifact `e2e-conformance-<os>`; its
`if` is `RP` 2.2's, word for word: `smoke-macos`'s, and not when `release.yml` calls (O-FACTS runs
weekly and on demand). **Changed promises:** `probe_for` (callers: `RN.main`, tests reading a check
by name); the cause's text (no reader).

## 4. Interfaces this unit needs

**4.1 At the base** (opened). The names of 1.2 and 3.3; `PB.{Probe,collect,Result,run_record,
project_slug}`; `RN.{claude_version,build_drift,plugin_source,MIN_CLAUDE_CODE}`;
`WM.{read,text_digest,entries_for,render,install_report}`; `load_ci`, `general_problems` of
`T/lint/test_ci_workflow.py`.

**4.2 EARLY CUT.** Each unit below is on the base as built code: only `pl::shipped_replay` skips,
naming `wf-spike-discover` and its 3.4, while the tree holds no `workflows/spike.js`. No cross
test of this unit's: `release-tools` consumes 3.4 and 3.5 and writes `xo`, on `W.probe_tree` and
`lw.LINE`.

| Unit | Needed, by name | Fixed in; at the base | Code or name | Redo if its review changes it |
|---|---|---|---|---|
| `origin-report` | `SO.origin_report(root, *, events_dir, session_id="") -> dict`: `refused`, `codes[].code`, `newest.start`, `launches.judged_shipped` | Its 3.1; not at the base | Code (`pl::report_seam`) | The legs' readers |
| `origin-refusals` | The row `shipped_script` with `detail`; the codes `not_shipped`, `resumed_elsewhere`, `platform_unrecognised`, each in `RF.ALL_CODES` (`pl::codes_tie`); the wording "new session" | Its 3.1 to 3.3; not there | Code, through `W`'s real survey | Legs 2, 8, F10; a test of its that pins a message with the constant empty: a hunk of the light round |
| `e2e-smoke` | `SM.runner.EVERY_SESSION`; `world.legs[name].{run_dir,attempt}` | Its 3.2, `RE` 3.2; an entry's call form is not fixed (question 5) | Name; owed at the meeting: its `rn`, `sc`, `pr` on the joined tree | `every_session`'s signature |
| `wf-spike-discover` | `WF/spike.js`; the typed command; `node tests/workflows/spike_scenario.mjs dump quick` | Its 3.1, 3.4; not there | Code: `pl::shipped_replay`, the real legs | The replay's commands |

`release-tools` is cut first, against this plan. This unit can be cut when the
builders of `origin-report` and `e2e-smoke` are done, from a join of their built trees on
`wf-spike-discover`'s.

**4.3 One home.** The manifest, its digest, the variable's reading: `WM`. The command line and
environment: `PB`. **New shared names:** `OD`'s five functions; the entry's `origin`;
`PB.{command,environment}`, `extra_argv`; `C tested`; `--within`; `W.probe_tree`; `lw.LINE`; `FT`;
the artifacts `e2e-origin-*`, `e2e-conformance-*`.

**4.4 Facts about tools.** `RP` 5.2, unchanged: (1) `claude --help` of 2.1.333; (2) round 7's pane
texts and keys; (3) item 64.

## 5. Design decisions

- **D1.** O-DRIVER has one caller, `run_attempt`: the reference is in memory before the session
  whichever driver starts it (a smoke leg runs in a child); a check reads the stored verdict.
- **D2.** The probe and the facts are a command, not story legs (a leg of `tier.py` is one `run.main
  story` call; `story`'s matrix is tied to `--list-legs` above the marker): `LG.LEGS` and the
  `conformance` line of `test_tier_refusals`, opened by `ORDER.md` 1.1, are not used.
- **D3.** Any session `failed` fails the attempt: the driver's retry of an improvised launch
  (`PR7-6`) cannot rescue a tier leg, the tier's second try can. The default leg keeps its 13
  checks, held by landed tests (OP-2).
- **D4.** Legs 4 and 5 do not read the verdict: an ad-hoc script is `not_held` by design. Leg 8 is
  `passed`: both records hold the loaded text (item 64); a reference taken afterwards would fail it.
- **D5.** A background or interactive session cannot go through `run_attempt`, which waits for a
  printed result; both reuse its line. `extra_argv`, no wrapper: the recorded line is the executed.
- **D6.** The builder leaves `TESTED_THROUGH` empty; when the nine legs have passed here the
  orchestrating session sets it to the report's version. The Linux run is no precondition: a
  release's own end-to-end run is on Linux.

**5.1 Cannot measure; unexpected input.**

No manifest, one unreadable or empty, the variable at `1` or `x`, `WM` not
importable: 3.1's first row, and `C` refuses first (`od::paths`, `rn::refusals`). A record `[]` or
without `script`: `record_unreadable`; one with a lone surrogate or of 2 MB is judged by its digest
(`od::paths`). `run.json` unreadable, an entry with no `origin`: `not_stored` (`od::stored`). No
launch record, events, payload, ledger, log line or run directory, `SO` raising, a session id
`../x`, a wait past its bound, a pane with no known screen: "not measurable: <what>" (`pl::`,
`pf::not_measurable`, `rn::bounds`). A `--dir` with a space and `é`, `FT` unparsable: exit 2. Broad `except`: `OD`'s
functions (`unmeasured`, `error`) and the runner's call of a judge.

**5.2 Kill points and shared state.** Each write of `run.json` is a temporary name and a rename. In
the story tier and the probe it has one writer at a time, the session's own driver; smoke probe 10
runs two children in one directory, so the verdict goes to the entry of the attempt's own `n` (`RP`
2.4). A kill between the entry's write and the verdict's, or an update lost between two writers
(OP-7), leaves no `origin`: `not_stored`, never passed (`od::stored`). After a kill of the runner,
also one between the seed of 3.4 and the first session, `C --dir D` is refused and `--assert-only`
judges what is there.

**5.3 Destructive actions.** `RP` 5.5, whole: a process is signalled only when its command line
holds this run's plugin directory, a `tmux` session is ended only by the leg's own name, and leg 8
writes only under the run's plugin (`rn::kill_proof`, `pl::changed`).

**5.4 Text read but not controlled.** `RP` 5.5, whole; all closed: the run records, a grant, with
their grammar and `od::differential`; the session folder's four patterns; the pane's texts,
triggers only (OP-4).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D36-13` | 1 One function (`od::paths`). 2 The `script` field, never the file (`od::script_field`). 3 The reference before the session (`od::before_first`, `pl::changed`). 4 Killed is `unmeasured`; the attempt's rule (`od::attempt_examples`, `od::tier_leg`). 5 Every driver (`od::stored`). 6 `named_workflow_ran` unchanged. 7 The cause's text (`od::cause_text`) | `left-for-builder`: "Built here: parts 1 to 7 for the six legs, the smoke tier and the probe; remainder: OP-2 (E2), the proofs' drivers (`proof-drivers`)" |
| `D36-16` | 1 macOS: item 94. 2 Linux: F1 in `conformance (ubuntu-latest)`. 3 ASCII if they differ: P1's. 4 The probe stays in the tier: F1 | `left-for-builder`: "Built here: 2 and 4 as code; remainder: the Linux run (question 1) and, if it differs, P1's part 3" |
| `D36-20` | 1 The constant: there. 2 `prepare`: R1. 3 The comparison: `C tested`; its step: R1. 4 `skip_e2e`: R1. 5, 6 The message, doctor: built. 7 The value: section 8. 8 The report's version (`rn::paths`) | `left-for-builder`: "Built here: 3's comparison, 8, the line's form; owed: 7; remainder for R1: 2, 4, 3's step" |
| `PR7-2` (`e2e-story`'s); item 97; `RE` 3.2 | The verdict's text; 3.1's first row; `every_session` | Built; `PR7-2`'s part in the outcome file |

Written here, each with its text in `RP` 4. **OP-1** (P5): O-DRIVER's `runs` names `run_attempt`.
**OP-2** (E2): count `origin_driver` in the default leg. **OP-3** (E1; backlog): the conformance
tier's harness rows and alias record have no unit. **OP-4** (P3, open list): pane texts are
triggers only. **OP-5** (E2, E1, B7): the pages that name `C` and the two jobs. **OP-6** (E1):
`smoke-macos`'s `if` takes `conformance`'s clause. **OP-7** (E1, E2): two children share one
`run.json` with no lock; `PB`'s own `[-1]`.

## 7. Tests

Own set: the five files, section 2's landed files, `T/lint/test_e2e_story_workflow.py`, smoke's
`rn`, `sc`, `pr`. Environment: the template's; `HOME` temporary,
`--claude-home` given, children with `-B`; no test reads `rewrite/`, pins a count, or waits over 120
seconds. Breaks: `U/origin_proof_breaks.json`, first the Break column.

| Test | Proves | Break |
|---|---|---|
| `od::paths`, `script_field`, `differential` | 3.1's table, keys and types on each path; 5.1; a record whose `scriptPath` file is shipped and whose `script` is not; 5.4 (1) | The file read; no record `passed`; names compared |
| `od::attempt_examples` | By hand from O-DRIVER's sentence (K killed, N not applicable): none U; P; F; K U; K,P P; K,K U; K,F F; F,P F; P,K U; unstored,P U; N N; N,P P | Every `unmeasured` forgiven; the last alone |
| `od::stored`, `before_first` | Through `run_attempt` and the stand-in: `origin` after a passing, an improvised, a killed, an interrupted session, the default leg too; with another attempt's entry appended between the two writes, on its own `n` and the other without (`RP` 2.4); a session rewriting the copy's manifest is judged by the first | `before` after the session; no write when killed; `[-1]` |
| `od::tier_leg`, `smoke`, `cause_text` | `run.main`, `boundary`: ok for killed then passing, failed for an improvised second; no such check in the default leg. `every_session` on each state. The new text | The check in `PROBE`; `killed` counted |
| `pl::each`, `not_measurable`, `improvised`, `changed` | Each leg: a world that passes and, per check, one failing it alone and one without its evidence. Leg 9 before a screen no row names: `first_run_screen`, the pane saved. Leg 2 fails when O-DRIVER passes; leg 8's second launch carries the loaded text, nothing written outside the run's plugin | A check's condition; `passed` accepted |
| `pl::shipped_replay`, `report_seam`, `codes_tie` | `W` plays the dump's commands through the real hooks, survey, ledger and checkpoint: leg 1 passes; the real survey refuses an inline launch: leg 2 passes | `launch` not sent; a code retyped |
| `pf::each`, `not_measurable` | Each row of `FT` on round 6's fixtures and `U/fixtures/origin_proof/`, passing and failing; `log.py` on each payload | A judge passing on no log line |
| `rn::paths`, `flags`, `refusals`, `bounds`, `kill_proof`, `tested` | 3.4: exit and keys; one retry, a new directory; R1, each remedy run; the bounds, `--within` by `RP` 2.6's examples; 5.3, the proof failing. `tested` by hand: none, 2; all equal, 0; one other or `""`, 1; the constant empty, 2; each remedy; on a tree `W.probe_tree` wrote, the constant patched to its version and no `claude` on `PATH`: 0 | A third try; no proof; `any` for `all`; the seed dropped; the retry's test of the time left |
| `lw::jobs`, `line`, `markers` | `general_problems` empty; both jobs below the marker, one secret, no input; `origin`'s legs are `C probe --list`'s, no `if`, `--within 50`; `conformance`'s `if`; the artifact names; the line, once, by `LINE`; no `test_*.py` or `*.test.mjs` spells its value; no new file holds a marker, read from `tools/build.py` | A leg dropped; a second line; the clause dropped |

## 8. Order of work, and what the builder returns

**Before the cut:** section 2's hunks stand in `paths.txt` as `RP` 3 words them, else no cut; 4.2's
names held against what was built.

**Steps:** `OD`, `od`; `PB`'s hunk, then `LG`'s and `RN`'s, the landed files after each; `W`;
`OP/{sessions,legs,runner}.py`, `pl`, `rn`; the facts plugin, `FT`, `pf`; `SM`'s row; `e2e.yml`,
`lw`; `CO`'s comment, the landed test's hunk; `PSO`, and where the base holds
`tests/design/packaging/`, `uv run --no-sync python -B tests/design/fill.py --write` after it; the
breaks table; `tools/check.py static`; the own set once. The builder starts no session and sets no
version.

**The return:** the template's seven items; each name of 4.2 that differs; OP-1 to OP-7.

**Then the orchestrating session** (`RP` 5.3): from the worktree, the real story run, the nine legs
and the facts, each `found` to the platform record; the light round `fix-tested-through`; after
X3, the first run of `e2e.yml` on GitHub's runners, which shows a runner's screens (`RP` 2.7).

**Open questions** (1 to 3 in full: `RP` 5.6).
1. The user. The Linux run (F1 for `D36-16`, leg 9, the facts), with the secret
   `ANTHROPIC_API_KEY`, which the owner sets; until then `ASCII_ONLY` rests on macOS alone.
2. Probes (legs 7, 9, `reload`): `--bg --resume <sid>` with the driver's flags and a `--plugin-dir`
   plugin; the trust keys, the ready text, a runner's first screens. If not as built, the leg is
   "not measurable" until its data change.
3. Probe. The permission mode `default`, which 2.1.333's help does not list. If refused: a round on
   `PB._command` (E2) first; every tier stops until then.
4. Probe, at the first release started by dispatch: that `github.workflow_ref` names the caller
   (`RP` 2.2). If not, `conformance` runs there, as before.
5. `e2e-smoke`: how the runner calls an `EVERY_SESSION` entry (built `fn(world, leg=None)`). The
   close: `RP` 3. The orchestrating session: the version race, `RP` 2.3, (b) built, (a) worded.
