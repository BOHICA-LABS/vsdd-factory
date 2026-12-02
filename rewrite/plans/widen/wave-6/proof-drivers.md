# Unit plan: `proof-drivers` (wave 6, group Duties and proofs)

Packages **E3**, **E4**; briefs `SP/packages/{E3,E4}.md` (`SP` = `rewrite/spec`). Spec:
`SP/packaging/{proof-greenfield,proof-brownfield}.md` (`PG`, `PBF`), with `sample-project.md`,
`SP/skills/{drive,decide}.md`, `SP/tables/routes.toml`, platform items 2, 7, 69, 91. **Base:**
`df1669a3`, read as **code**. **Promises** (4.3): `origin-proof`, `hub-run`, `wf-release`
(`../wave-5/`); `hub-state`, `wf-feature` (`../wave-4/`). **Ruled** (the launch): a proof's
checks are `proof-green`'s and `proof-brown`'s (7), but P3REQ-02 part 4; this unit fixes each
driver's command and the record it leaves, which they read as `RP` =
`../wave-7/RESOLUTIONS-proofs.md` 3.1 (N1 to N12). `RD` = `RESOLUTIONS-duties.md`: its section 3
is part of this plan.

Paths as `../ORDER.md`; `PD` = `E/proofs`; `DR`, `SC`, `PJ`, `RC`, `JR` =
`PD/{driver,script,projects,record,junit_red}.py`; `PB`, `RN`, `LG`, `ST`, `LD` =
`E/{probe,run,legs,probes/story,fixtures/load}.py`; `OD` = `E/origin_driver.py`; `DD` =
`T/doubles/gh`; `FX` = `E/fixtures`; `W` = `U/proof_drivers_world.py`; `C` = `uv run --no-sync
python -B tests/e2e/proofs/run.py`, from `next/`; `<run>` = a run directory. Tests `sc`, `dr`, `pj`,
`rc`, `cm`, `jr` = `U/test_proof_drivers_{script,driver,projects,record,cmd,junit}.py`.

## 1. Scope

**1.1 Built.** One command that plays a proof, on the real platform or a stand-in. It builds a
*recipe*'s project, then follows a *script*, a data file: the turns a person types first, then a
loop that reads `vsdd status --json` and types a decision's answer or `/vsdd-factory:drive`.
Every session is a `PB.run_attempt`, so O-DRIVER judges each. A watch passes each pull request's
checks on the `gh` double and keeps every evidence and step record. A run leaves one record,
`proof.json`. Five scripts; five recipes (the four further shapes of `sample-project.md`, the
import fixture); the brief; one check as code. No builder or test starts `claude`.

**1.2 Already there** (read). The driver (`PB`, `RN`), the loader, the sample, `DD`; four skills
and four workflow scripts; `vsdd import`, `status`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| E3's and E4's assertions as code, but P3REQ-02 part 4 | `proof-green`, `proof-brown` (7): a file each under `PD`, reading 3.2 | `C` judges 3.2's `checks` only (`cm::exit`) |
| `brown-hub` and the recipe `hub` held to the real hub commands | This unit, at its sync onto `hub-run` and `hub-deliver` (4.3): no second unit | `pj::hub` skips, naming unit and row |

**1.4 Ordinary use.** The unit reads no shell text and ships no rule: no corpus entry.

| # | Must work (the file that leads there) | Tests |
|---|---|---|
| 1 | `C --list`; `C <proof>`; each flag (`PG`, `PBF`; section 8); again after a stop | `cm::paths`, `cm::flags`, `cm::resume` |
| 2 | A decision the script answers, typed into the driving session, by the real `decisions` rule; `drive` when `next` is a workflow | `dr::decide_real`, `dr::loop_examples` |
| 3 | Each recipe builds its shape; each shipped script loads; the watch; `brown-bare`'s check | `pj::recipes`, `pj::import_dry_run`, `pj::hub`, `sc::shipped`, `dr::watch`, `jr::examples` |
| R | Refused, exit 2: 3.1's list. Stopped, exit 1: each `stop.reason`. Never exit 0: an `origin.state` other than `passed` | `cm::refusals`, `dr::stops`, `dr::origin` |

## 2. Files

**Shipped bytes: 0.** Every path is under `next/tests/`.

**New.**
- `PD/{__init__,run,driver,script,projects,record,junit_red}.py`;
  `PD/scripts/{green,brown-ingest,brown-bare,brown-import,brown-hub}.toml` (3.3; `RD` 3.1).
- `E/briefs/tally.md`: a person's notes under the `brief` skill's seven headings; `In:` `mean`,
  `median`, `spread` of a sequence of numbers. Under 60 lines, no instruction to an agent.
- `FX/{brownfield,no-tests,legacy-tally,hub}/`: a recipe each, `recipe.toml` beside sources named
  `<name>.txt` (D6): `RD` 3.2. None holds an `overlay.toml`, so `LD` refuses each by its own
  rule (exit 2, nothing made: `pj::ties`); none is a `.gitignore`.
- `W`; the six test files; `U/proof_drivers_breaks.json`.

Every path above and the three spec hunks are lines of `paths.txt`.

**Extended.** None. **Story-path statements changed.** None. **Generated.** None.

**Spec files** (each sentence: `RD` 3.3). `PG`: the driver's command, recipe, script and record.
`PBF`: the runs' names; run 1's SARIF and pushed-commit sentences; run 2's second fix
(P3REQ-03); run 4's one `ingest`; the last paragraph (question 2); run 3's sentence waits for
question 3. `sample-project.md` (E1's page): one hunk, granted, after `e2e-smoke`'s: the shapes by
name, the recipe format, `flags-duties`' `story-behind-flag`. `PBF`: the hub run delivers its
members locally (D8).

**Not touched.** Every other file under `E/`, `DD`, `U/importer_layouts.py`.
No file here spells the flag `X/test_e2e_smoke__origin_refusals.py` looks for.

**Test support.** `fake_claude.write_fake_world`; `TH/runner_helpers.{payload,run_hook}`; projects
through `PJ`. New: `W`, the tests' `--claude`, fed by `$PROOF_WORLD`: `RD` 3.2, last paragraph.

## 3. Interfaces this unit provides

**3.1 The command.** `C <proof> [--dir D] [--tier cheap|roster|<model[:effort]>] [--total USD]
[--until COND] [--say TEXT] [--claude BIN] [--claude-home H] [--assert-only] [--list]`. `<proof>`:
a name under `PD/scripts/`, or a script's path. `D` defaults to
`~/.cache/vsdd-factory/e2e/proof-<proof>-<UTC stamp>-<hex>` (`PR3-1`) and holds `project/`,
`plugin/`, `run.json`, `attempt-<n>/`, `gh-double/`, the remotes, `snapshots/`, `kept/`,
`proof.json`. One builder, `RC.build`, makes the record on every path. Before the first act
`run.py` writes `run.json`, `PB.run_record(D)`'s default with `tier` and `claude_version` set,
and copies the plugin as `PB` does (`shutil.copytree(RN.plugin_source(), D/plugin,
symlinks=True)`, once; `run_attempt` reuses it): a first act `terminal` finds `plugin/bin/vsdd`.

| Path | Exit | `state`, `stop.reason` |
|---|---|---|
| The last goal held; `origin.state` `passed`; each counted check passed | 0 | `done`, `""` |
| `--until` held on a snapshot after an act; `origin` and the checks likewise | 0 | `stopped`, `until` |
| Either, but `origin.state` is not `passed` or a counted check failed | 1 | as above |
| A stop of 5.2 or 5.1 | 1 | `stopped`: `expect`, `needs_person`, `no_progress`, `turns`, `total`, `timeout`, `session`, `origin`, `status`, `terminal` |
| Interrupted: the session ended, the record written | 130 | `stopped`, `interrupted` |
| `--list`; refused | 0; 2 | no record |

`--assert-only` judges the record anew and starts nothing. `--say TEXT` types `TEXT` once into the
driving session. A stop prints `stop.resume`, the command that goes on: `C <proof> --dir D`, with
`--total <more>` after `total`, `--say '<answer>'` after `needs_person`. A script that ends with
`--until` never held says so in `stop.detail` and on standard error. Refused, each naming a
remedy that `cm::refusals` runs: an unknown proof; a script or an `--until` outside 3.3; `claude`
missing or under the roster's floor; build drift; a tree that is no git checkout (3.2's
`commit`); a `--dir` 3.4 refuses or that holds another proof; another tier than the run's; the
last session alive. `main` raises nothing; `SC.load` raises `ScriptError(ValueError)`.

**3.2 The record,** `<run>/proof.json`: written atomically after every act, read by
`RC.read(run_dir) -> dict` (no file: `OSError`; no object: `ValueError`), every key on every path.

| Key | Holds |
|---|---|
| `schema`, `proof`, `recipe`, `script` | `1`; the names, `proof` the script's file stem; `{path, sha256}` of the script as played |
| `commit`, `dirty` | In `next/` of the tree `plugin/` was copied from: `git rev-parse HEAD`, 40 hex; whether `git status --porcelain -- plugins/vsdd-factory tests/e2e tests/doubles` prints a line |
| `project`; `tier`, `claude_version`, `total_usd` | `PJ.build`'s summary; as started |
| `state`, `stop`, `phase` | 3.1; `stop` is `{reason, detail, resume}` |
| `turns` | In order, below |
| `snapshots` | A count: `snapshots/<n>.json`, `{n, at, exit, status, heads, fault}`, taken after turn `n` (0: the build): the whole reply of `vsdd status --json`; each branch and tag with its commit (a member's as `<name>:<ref>`) |
| `origin`; `checks` | `RC.origin_of(turns)`: `OD.judge` over the session turns' verdicts in order, the `not_applicable` ones left out; none left: `not_applicable`, `no_run`. `[{name, group, ok, text, counted}]`: `origin_driver`, from `origin` by `OD.check_origin_driver`'s rule (`passed`: ok; `not_applicable`: ok, not counted; else failed), and, in `brown-bare`, `fix_red_reads_junit` |
| `totals` | `{cost_usd, booked_usd, agent_starts, seconds, sessions, denials, refused_steps}` |
| `kept`, `watch_faults` | The count of files under `kept/`: copies, at their relative paths, of the files of `<project>/.factory/local/` matching `RC.KEEP` (`("evidence/**/*.json", "runs/**/*.json")`); the watch's faults, 50 at most |

A turn: `n`, `phase`, `row` (an opening row's `id`, or `decide`, `drive`, `say`, `recovered`),
`act`, `prompt`, `into` (the session resumed, or `""`), `session_id`, `attempt` (its `n` in
`run.json`; `null` for `terminal` and `commit`), `tools`, `workflow` (D2), `decision` (`{id, kind,
choice}` or `null`), `exit_code`, `killed`, `seconds`, `cost_usd`, `agent_starts`, `denials` (the
count of the result's `permission_denials`), `refused_steps` (new in this turn:
`len(PB.refused_step_calls(attempt))` less that of the newest earlier attempt of the same
`session_id`, whose records a resumed session's folder repeats; never below 0), `runs` (the
verdict's `records` new in this turn), `origin` (`{state, reason}`), `expect` (`""`, `held`, or
the failed condition), `snapshot`. A turn's prompt count is `denials + refused_steps`, as
`e2e-smoke` D6 defines it, the one definition: summed over a run, each refusal counts once.

**3.3 A script** (`SC.load(path) -> Script`). Keys: `proof`, the file's stem; `recipe`;
`max_turns` (60); `[total]` and each `[caps.<name>]`'s `usd`, tables of `cheap` and `"*"` as
`PB`'s; `[caps.<name>]` also `minutes` and `tools` (`none`; `story`, `ST.ALLOWED_TOOLS`; `spike`,
`ST.SPIKE_TOOLS`); `[answers]`, a decision kind to the words after the id; `[[phase]]`: `name`,
`goal`, `drive` (`/vsdd-factory:drive`), `caps`, and opening rows `[[phase.open]]`: `id` (none of
`decide`, `drive`, `say`, `recovered`), `act`, `text`, `caps`, optionally `workflow`, `expect`.

Acts (`DR.ACTS`). `session`: a new session prompted with `text`. `reply`: `text` typed by
`--resume <id>` into the newest session that ended by itself (none: a new session). `terminal`:
`text` being `vsdd <words>` (`shlex.split`, no shell), run as the person: the run's
`plugin/bin/vsdd -C <project>`, standard input a pseudo-terminal, no `VSDD_*` or `CLAUDE*`
variable. `commit`: `text` being `<destination>=<source>`; as the person, the recipe's
`<source>.txt` laid at that new path, committed and, where the branch has an upstream, pushed;
a git step that fails, or a path that stands: stop `terminal`. The last two have no attempt.

A condition, read from a snapshot's `status`: `condition=<word>`, `next=<kind>[:<command>]`,
`open=<kind>`, `cycle=open|none`, `waves=passed` (`cycle.waves` not empty, each `passed`); a
`goal` or `expect` is a list, all holding. `<command>` is compared with `next.command` as
`status` prints it, the bare word; one that holds `/` or `:` is refused by `SC.load` and by
`--until`: "status prints the bare name: write next=workflow:wave". The five scripts, with their
caps, answers and totals, are `RD` 3.1.

**3.4 The recipes.** `PJ.RECIPES`, a name to its recipe directory (`empty`: none);
`PJ.build(recipe, run_dir) -> dict`:
`{recipe, directory, slug, remote, double, members: [{name, path, remote}], base: {<branch>: <sha>}}`.
How each is built is `RD` 3.2. A recipe with `remote = true` (E4's runs 1 to 3) gets a bare
origin, `<run>/origin.git`, by `PJ.add_remote(tree, bare, address, branch)` (as `LD`'s remote
form leaves it), at `LD.REMOTE_ADDRESS`, and `control.seed(<run>/gh-double, <run>/origin.git)`;
`empty` (D5) and `hub` (PD-3) get `control.seed(<run>/gh-double, "")` alone. Errors: `PJ.Refused`
(exit 2: an unknown recipe; a directory `PJ.directory_problem(path) -> str | None` names);
`PJ.Failed(step, reason)` (exit 1, the directory left).

**3.5 `JR.check_fix_red_reads_junit(run_dir) -> PB.Result`** (`enforceable`, counted), over the
stories of every cycle (`PL.stories_of`). `harness`: those of kind `chore` whose
`PL.impl_method(meta)` is `PL.READINESS["harness"]`, each with the `delivery.merged_sha` of its
story closure (`CY.closure_read`). `reds`: for each story of kind `feature` or `fix`, the
`red.*.json` of highest `seq` under `kept/evidence/<id>/`, where one stands. It passes when
`reds` is not empty, each `passed` with a non-empty `tests` (read from the report alone:
`SP/commands/gate-red.md`); `harness` is not empty; and each harness `merged_sha` is an ancestor
of each red `sha`. A `ci` chore, which P-ORDER may deliver after the fix, and a chore's own red
are in neither set. Nothing kept, no harness chore, one not delivered, an unreadable story file
or record, an unknown commit: `ok` false, "not measurable: <what>".

**3.6 To other units.** `proof-green`, `proof-brown`: `RC.read`, the run directory, `PB.Result`; a
script row they need is a hunk the close names. **Changed promises.** None.

## 4. Interfaces this unit needs

**4.1 At the base** (each opened). `PB.run_attempt(probe, run_dir, options)`: a watch that raises
ends the session; the cap is the probe's table while `run.json` holds `budget_usd` 0; it appends
to `run.json`'s `attempts` and makes `plugin/` only where none stands (3.1);
`attempt-<n>/platform` is the whole session folder, so a resumed session shows its earlier
records. `PB.{Probe, Result, refused_step_calls, project_slug, run_record}`; `RN.{claude_version,
version_tuple, build_drift, plugin_source, MIN_CLAUDE_CODE}`; `ST.{ALLOWED_TOOLS, SPIKE_TOOLS}`;
`LD.{E2E, REMOTE_ADDRESS, main}`; `LG.probe_for("pr", run_dir).env` (the double);
`control.{seed, read, set_checks}`; `dispatch`'s `require_person`; `status`'
`condition`, `cycle` (its `waves`), `decisions`, `next`; `decisions.parse_decide`;
`PL.{stories_of, impl_method, READINESS}`,
`CY.closure_read` (`PL`, `CY` = `vsdd.gates.planlib`, `vsdd.state.cycles`);
`detection.detect_values`, `PL.lacks` and `vsdd.gates.baseline.read_sarif`, as `RD` 3.5 reads
them.

**4.2 One home, and facts about tools.** Four rules are held a second time, each tied to its
home through a public entry (`pj::ties`, `cm::paths`, `dr::origin`): `PJ.directory_problem` to
`LD.main`'s exit 2; `PJ.add_remote` to what `LD.load(..., remote=...)` leaves in git's
configuration; the plugin copy to `run_attempt`, which reuses it (PD-4); `origin_driver`'s `ok`
and `counted` to `OD.check_origin_driver`. **New shared names:** `RC.read`, `RC.KEEP`,
`RC.origin_of`, `proof.json`, `DR.ACTS`, `PJ.RECIPES`, `PJ.build`, `recipe.toml`. Facts about
tools: `RD` 3.5.

**4.3 EARLY CUT.**

| Unit | Needed, by name | Fixed in; at the base | Code, or the name | Redone if it changes |
|---|---|---|---|---|
| `origin-proof` (5) | `options["extra_argv"]`, appended by `PB._command`; the entry's `origin`, `{state, reason, records: [{run, held, workflow}], text}`, judged with `expects_run=bool(probe.workflow)`; `OD.judge(verdicts) -> dict`; `OD.check_origin_driver(evidence) -> Result` | Its 2 (`PB`'s hunk), 3.1; not at the base | **Code:** cut at `built` | `DR`'s turn; `dr::origin`, `dr::reply` |
| `hub-state`, `hub-run` (4, 5) | `vsdd init --hub --member <name>=<path>` (a member needs a remote); `vsdd repos scan --list`, an edge where one's manifest names another's package; `/vsdd-factory:setup --hub`, `/vsdd-factory:multi` | `hub-state` 3.3; `hub-run` 1.4, 3.3 | The name: `pj::hub` skips, naming unit and row, until `dispatch.commands()` holds `repos scan` and `init` takes `--hub` | The manifests; `brown-hub` |

Other workflows are met through `status`' `next` alone; a script spells only
`/vsdd-factory:feature <text> intent=<a word of FR.INTENTS>` (`wf-feature` 1.4, row 1). Of
`e2e-smoke` only D6's definition (3.2): no smoke runner, no `kill_watch`, no `extra` of `load`
(D6, D7). Of `flags-duties` nothing: its `FX/story-behind-flag/` keeps `LD`'s `overlay.toml`,
and its hunks in `LG`, `RN` and `ST` change no name read here (`RD` 2). `co-e2e` stands below.
**The cut: one unit, when `origin-proof`'s builder is done, from its built tree.** `hub-run`,
`hub-deliver`, `wf-release` and `e2e-smoke` are taken by name; the hub half first runs at the sync
onto `hub-run` and `hub-deliver`. Of `team-delivery-a` (`ORDER.md` 6.1): a story run whose delivery answers
`queued` ends `partial`, no decision, a `workflow` next: row 5 of 5.2 types `drive` again. **WAVE 5 AS READ:** `RD` 3.5.

## 5. Design decisions

- **D1. A proof is data played by one loop:** a correction after a rehearsal is a row.
- **D2. A decision is typed into the driving session,** with `--resume`: the `decide` skill goes
  on driving only where the driver's steps are in front of the session. So a `drive` turn right
  after a `decide` turn shows a driver that did not resume: the proof's check reads it. A turn's
  `workflow` (O-DRIVER's `expects_run`) is `next.command` for a `drive` turn, the row's own for
  an opening row, else `""`. In `green`, `drive` is an opening row, typed before the `brief`
  approval: all three decisions go into that session.
- **D3. E3 drives with no tool allowed beforehand,** in the default mode at scope `extended`: the
  configuration whose prompt count `PG` takes (item 7). E4's turns get `ST.SPIKE_TOOLS`; setup and
  the brief `ST.ALLOWED_TOOLS`: nothing else approves `vsdd init`.
- **D4. The watch** (`DR.watch`: every 2 s while a session runs, once after it; it answers `""`).
  Each `OPEN` pull request of `control.read` with no entry in `checks` gets `set_checks`' `pass`;
  each file matching `RC.KEEP`, new or changed, is copied under `kept/`: a unit's evidence goes
  when it closes and a cycle's runs when it closes, and the proofs' checks and 3.5 read `kept/`.
- **D5. E4's first three recipes have a remote and the double; `empty` has none** (planned;
  question 1): with one, readiness schedules a CI chore whose merge of `.github/**` waits for a
  person, a fourth decision beside `PG`'s three. `../ORDER.md` 7's "each uses the `gh` double"
  holds for E3 as the double on `PATH`, never called. A yes is `remote = true`: data.
- **D6. Shapes with no factory state are built without `load`,** which runs `init`; sources are
  `.txt`, or a fixture's unused import would fail `check.py static`.
- **D7. The proofs do not run on the smoke runner,** whose probe is one session tried twice; a
  proof is one chain of sessions, tried once. Shared: `PB.run_attempt` and D6's count. The MCP
  servers (`../wave-4/RESOLUTIONS.md` 5, question 6): the default.
- **D8. A hub's members deliver locally** (ruled): after `SETUP`, `brown-hub` carries `terminal
  vsdd config set delivery.mode local` (`RD` 3.1); `pj::hub` holds each member's view to `local`.
  PD-3 is not built in 1.0.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `status` exits other than 0 or 1, prints no object with `next` and `decisions`, or takes over 120 s | `fault` in the snapshot; stop `status` | `dr::stops` |
| `run.json` unreadable; an entry with no `origin`; no result | Exit 2; `unmeasured`, never exit 0; stop `session` | `cm::refusals`, `dr::origin` |
| The watch: the double's state unreadable, a file gone before its copy (its one broad `except`) | A line in `watch_faults`; the answer `""` | `dr::watch` |
| A script's unknown key, act, condition, caps name or recipe; a `proof` off its stem; a reserved `id`; an answer `parse_decide` refuses; a recipe's unknown key; a destination (a recipe's, a `commit` row's) that is absolute, holds `..` or lies under `.git` or `.factory`; a source that is no file | Exit 2, nothing made | `sc::grammar`, `pj::refusals` |
| A decision id outside `[A-Za-z0-9._@-]+`; `--say` text with a quote | Stop `needs_person`; one argv word, no shell | `dr::stops`, `cm::flags` |

**5.2 The loop, kill points and shared state.** After the build and after every act a snapshot is
taken. After an act, `--until` holding on it stops the run (`until`); else the first row that
applies:

| # | When | Act |
|---|---|---|
| 1 | The snapshot has a `fault` | Stop `status` |
| 2 | An opening row of the phase is not done | That row; its `expect` failing on the next snapshot: stop `expect` |
| 3 | The phase's goal holds | The next phase; after the last, `done` |
| 4 | An open decision whose kind has an answer, the first as `status` lists them | `reply`: `/vsdd-factory:decide <id> <answer>` |
| 5 | `next.kind` is `workflow` | `session`: the phase's `drive` |
| 6 | Otherwise | Stop `needs_person` |

Before a session: `turns` at `max_turns`; `total` when the booked sum and the turn's cap pass it.
When row 4 or 5 meets the fingerprint (`next`, the decision ids, `cycle`, `heads`) its last act
met: after row 5, `no_progress`; after row 4 the rule refused the typed answer (a stale digest,
`bad_key`, F-APPROVE's `flags_needed`): `needs_person`, `detail` that session's `result` text,
else the last line of its `stderr.txt`, `resume` with `--say '/vsdd-factory:decide <id>
<answer>'`. After one: `origin` on a `failed` verdict; `timeout`; `session`. The code is one loop
over this table. An act writes the attempt and `run.json` (`run_attempt`'s), the snapshot,
`proof.json`, in that order, each atomically. A kill between two leaves an attempt the record
lacks: the next `C --dir D` adds a turn `recovered` for it and goes on; it refuses while the last
pid lives (`cm::resume`).

**5.3 Destructive actions.** None: the driver deletes nothing and signals no process but through
`run_attempt`; `PJ.build` writes only into a `<run>/project` that does not exist.

**5.4 Text the unit reads but does not control.** All closed; none is a grant: `status --json` and
`kept/` (JSON keys; 5.1's id pattern), the script and the recipes (3.3, 5.1), run records (`OD`).

## 6. Findings

The triage gives this unit none. Parts of findings others hold, recorded in its outcome file:

| Id (holder) | Part here | Outcome |
|---|---|---|
| `D36-13` (`origin-proof`) | O-DRIVER around each session of a proof: stored a turn, judged a run, counted in the exit (`dr::origin`) | "Built here: the proofs' drivers" |
| `P3REQ-02` (`wf-feature`) | Part 4: 3.5, run by `C brown-bare` (`jr::examples`) | "Built here: 4, as code; its real run: `proof-brown`" |
| `P3REQ-03`; `P3REQ-05`, part 9 | The fixtures and drivers (`brown-bare`'s `second`; `hub`) | Named; asserted by `proof-brown` |

Not taken: `PR7-1` part 3: this driver resumes a session, never a run. **PD-1,** **PD-2:**
withdrawn (the hunk is granted; the acts are built). Written here: **PD-3** (G4a): the double
holds one repository; not built in 1.0 (D8). **PD-4** (E2): public names for
`RN._directory_problem`, `LG._double_env`, `LD._step_remote`, `PB._plugin_copy`.

## 7. Tests

Environment: the template's; `--claude-home` temporary; children with `-B`; no test reads
`rewrite/`, pins a count, or waits on a clock (`await`: a file, 120 s at most). Own set: the six
files; `U/test_e2e_{probe,story_driver}.py`, `U/test_origin_proof_driver.py`; `T/lint`; the four
story-path files. Breaks: `U/proof_drivers_breaks.json`, first the Break column.

| Test | Proves | Break |
|---|---|---|
| `sc::grammar`, `sc::shipped` | 3.3, each refusal beside the accepted form: `next=workflow:/vsdd-factory:wave` refused, its remedy accepted; `waves=passed` on none, one `gating`, all `passed`; each shipped script loads, `proof` its stem, its recipe and `commit` source there, its answers passing `parse_decide` | An unknown act accepted; `/` accepted |
| `dr::loop_examples` | 5.2 by hand, on injected snapshots: each row; two decisions; a workflow beside a decision; a `queued` story (a `workflow` next, the heads moved): `drive` again; the fingerprint twice, after row 5 and after row 4; `--until` not judged on the build's snapshot; the total and `max_turns`, each reached and one past | Row 5 before row 4; `>=` for `>` |
| `dr::decide_real`, `dr::reply` | Through `C` and `W`: the typed answer settles an open `brief` by the real rule; the reply's `command.json` holds `--resume <id>`; a killed session is not resumed | Another decision's id; no `extra_argv` |
| `dr::origin`, `cm::exit` | A shipped launch: `passed`, exit 0; an improvised one: stop `origin`; no `origin`: `unmeasured`, exit 1; a run ending on a reply into a session that launched nothing, after a `passed` turn: `passed`, exit 0; `--until` with nothing launched: `not_applicable`, exit 1; 4.2's tie | `failed` not stopping; the reply kept in the fold |
| `dr::watch`, `dr::stops` | D4: a `pull` gets `pass`; an evidence and a step record written, awaited and dropped are under `kept/`; 5.1's faults. Each `stop.reason`, its `resume` line run; an answer the real rule refuses: `needs_person`, the reason in `detail` | The copy only at the session's end; `no_progress` for it |
| `pj::recipes`, `refusals`, `ties` | `RD` 3.2 for each recipe, one under a path with a space and `é`; `brownfield`'s lint report read by `read_sarif`: one finding, in `tally/units.py`; `empty` has no remote; `no-tests` no test command; 5.1; 4.2's ties; `LD.main` on a recipe: exit 2, nothing made | `[files]` laid before `remove` |
| `pj::import_dry_run`, `pj::hub` | The real `import --dry-run` on `legacy-tally`: `planned`, one request, nothing nonconforming; `repos scan --list`, `init --hub` on `hub` (4.3) | Both stories `merged`; `web`'s dependency dropped |
| `rc::keys`; `cm::paths`, `flags`, `refusals`, `resume` | 3.2's keys on each path of 3.1, `commit` of 40 hex; a refusal in a session resumed twice counts once; a `terminal`-first script: `plugin/bin/vsdd` stands, a later `command.json` names that copy; a `commit` turn: `attempt` null, the branch moved in its snapshot and at the origin; each flag; each remedy run; 5.2's kill | A key absent when stopped; a finished turn typed again; the session's whole count |
| `jr::examples`, `cm::bare_check` | 3.5 by hand: nothing kept; a passed red with tests on a merged harness chore (pass); with a `ci` chore merged after the red, a `fix` story with no red, the chore's own red (each still passes); the newer of two reds failing; `tests` empty; no harness chore; one no ancestor; an unknown commit | `any` for `all`; the lowest `seq`; every chore a harness |

## 8. Order of work, and what the builder returns

**Before the cut:** `origin-proof` built; `co-e2e` below; 4.3 held against that tree.
**Steps,** each module with its tests: `RC`; `SC`; `PJ`, the recipes, the brief; `W`; `DR`;
`run.py`; `JR`; the scripts; `PG`, `PBF`; the breaks table; `tools/check.py static`; the own set
once. The builder starts no session. **The return:** the template's seven items; each name of
4.3 that differs; PD-3, PD-4; N1 to N12 of `RP` 3.1 as built.

**Then the orchestrating session,** from a shell outside the Bash sandbox, signed in: one
command a proof, `C <script>`. No real run is a condition of this unit's close: the rehearsals
of `RD` 3.4 are one series with wave 7's (`LAUNCH-NOTES.md`).

**Open questions** (each in full: `RD` 3.6). The user's, each built at its default (`ORDER.md` 9): (1)
E3 with a remote or without (planned: none, D5); (2) run 1's hand commit, and `PBF`'s last
paragraph with it; (3) E4's import fixture from a project of theirs (`legacy-tally` is built).
A probe: (4) a plain reply typed by `-p --resume <id>`: the first rehearsal answers it, and
both forms of the opening rows are planned (no: `terminal` rows). (5) is settled: D8.
