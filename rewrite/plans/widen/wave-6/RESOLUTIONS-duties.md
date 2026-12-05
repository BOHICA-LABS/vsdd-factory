# Resolutions: wave 6, the Duties and proofs group

What was decided on `REVIEW-duties.md` and written into the two plans (`proof-drivers`,
`flags-duties`). The plans cite this file as `RD`. Section 1 is the findings, one line each. Section
2 holds the readings both plans state identically. Section 3 holds texts moved out of
`proof-drivers` to keep it under its size, corrected for the findings; section 4 the same for
`flags-duties`. Those two sections are part of the plans: a builder reads them where its plan says
`RD` 3.x or 4.x. Section 5 is what the planning close must carry to `paths.txt`, the order files,
other groups, other waves and the user.

Only the two plans and this file could be written here. `ORDER.md`, `paths.txt`, `../ORDER.md`, the
plans of other groups and waves and the spec pages are corrected by the close from section 5. Both
plans are under 28,000 bytes (`proof-drivers` 27,924; `flags-duties` 27,961) and keep their eight
sections. Planned against the trunk `df1669a3`; what is said of a unit that is not on it is that
unit's promise.

Checked in the code at that commit before deciding: `next/tests/e2e/probe.py` (`run_attempt`,
`OPTIONS_DEFAULTS`, `_plugin_copy`, `_copy_platform`, `_run_record`, `_refused_step_calls`,
`run_checks`, the public aliases at its end); `next/tests/e2e/run.py` (`_load_problems`,
`_build_drift`, the aliases); `next/tests/e2e/legs.py` (`LEGS`, `leg_of`, `probe_for`,
`load_arguments`); `next/tests/e2e/probes/story.py` (`_oracle`, `NotMeasurable`,
`check_integration_holds_change`); `next/tests/e2e/fixtures/load.py` (`_resolve_overlay`,
`_step_remote`, the two exception classes); `next/tests/doubles/gh/control.py` (`seed`); the
sample (`tools/lint.py`, `.gitignore`, `.factory/factory.toml`, `tally/stats.py`);
`vsdd/state/route.py` (`_workflow`, the `human` row); `vsdd/state/status_report.py` (`_waves`) and
`schemas/status.schema.json`; `vsdd/state/detection.py` (`detect_values`);
`vsdd/state/cmd_config_set.py`; `vsdd/gates/planlib.py` (`READINESS`, `impl_method`, `stories_of`,
`lacks`); `vsdd/gates/baseline.py` (`read_sarif`, `sarif_relative`, `judge_findings`);
`vsdd/state/cycles.py` (`closures_list`, `closure_read`). Read beside them:
`../wave-7/{proof-green,proof-brown,RESOLUTIONS-proofs}.md`, `../wave-5/origin-proof.md` 3.1 with
`../wave-5/RESOLUTIONS-{proof,hub}.md`, `../wave-4/e2e-smoke.md` (D6, its section 2),
`../wave-4/paths.txt`, and the ledger entries `P3REQ-02`, `P3REQ-03`, `P3REQ-05`, `D36-13`,
`D31-5`, `D31-8`, `d31-fix-2-C1-2`.

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, and `ORDER.md`, which holds
over this file). `flags-duties` is three keys, a plan each: `flags-duties-a` (part A),
`flags-duties-b` (part B) and `flags-duties` (part C); `FDU` below means the three, and 4.1 and
4.2 belong to the parts that cite them. `proof-drivers` stays one unit. Stage 2 of
`flags-lifecycle` is the unit `flags-approve`; delivery in a hub's members is `hub-deliver`'s.
Settled since: the hunk of `sample-project.md` is granted (PD-1 is withdrawn); a hub's members
deliver locally in `brown-hub` (3.1, 3.3; PD-3 is not built in 1.0); D4 of `flags-duties`
stands; the rehearsals of 3.4 are one series with wave 7's (`LAUNCH-NOTES.md`). Section 5 is
carried by `ORDER.md`, `paths.txt` and `RESOLUTIONS.md`.

Paths as `../ORDER.md`; `PDR`, `FDU` = `proof-drivers.md`, `flags-duties.md`; `RP` =
`../wave-7/RESOLUTIONS-proofs.md`; `PD` = `E/proofs`; `FX` = `E/fixtures`; `PB`, `RN`, `LG`, `PS`,
`LD` = `E/{probe,run,legs,probes/story,fixtures/load}.py`; `OD` = `E/origin_driver.py`; `PG`,
`PBF` = `SP/packaging/proof-{greenfield,brownfield}.md`; `C` = `uv run --no-sync python -B
tests/e2e/proofs/run.py`, from `next/`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG6-duties-1 | fixed in the plan; two sentences need a person | `RP` 2 item 1 is folded into `PDR`, row by row. N3: the record gains `commit` (and `dirty`), 3.2. N8: `RC.KEEP` also matches `runs/**/*.json`. N9 (a): the recipe `empty` has no remote, D5 rewritten to that plan, the double on `PATH` and never called; the user's answer is still owed (section 5, item 9). N9 (b): `green`'s phase `build` ends with the opening row `drive-open`, `session /vsdd-factory:drive`, expecting `open=brief`; an opening row's `id` may not be `decide`, `drive`, `say` or `recovered`. N10: the known lint finding moves to `tally/units.py`, the recipe ships `tools/lint_sarif.py`, and `brown-ingest` gains two `terminal vsdd config set` rows after `setup`. N11: the act `commit` is in `DR.ACTS`, PD-2 is withdrawn and the old question 5 is closed. N12: the condition `waves=passed`. `SC.load` refuses a script whose `proof` is not its file's stem. The `PBF` sentences of runs 1 and 4 are in 3.3; the last paragraph's is written as planned and is the user's (item 9). The scripts and recipes moved here: 3.1, 3.2. For the close: the group row of `ORDER.md` 2 (item 2) |
| WG6-duties-2 | fixed | `PDR` 3.3: `<command>` is compared with `next.command` as `status` prints it, the bare word; `SC.load` and `--until` refuse one that holds `/` or `:` with the remedy "status prints the bare name: write next=workflow:wave"; `sc::grammar` holds both; D2 no longer says "the bare name of". A script that ends with `--until` never held says so in `stop.detail` and on standard error. The rehearsal lines (3.4) spell `next=workflow:wave`. For the close: `proof-green.md` 8.2 still spells `--until next=workflow:/vsdd-factory:verify` (item 5) |
| WG6-duties-3 | fixed in the plan; carried: three order files | `PDR` 4.3 states what it takes of `e2e-smoke` (D6's definition, by name) and of `flags-duties` (nothing), and decides the cut: one unit, cut when `origin-proof`'s builder is done; the hub half is no second unit and first runs at the sync onto `hub-run` (`pj::hub` skips until then; 1.3). Carried: `ORDER.md` 1.1, 2 and 3 and `../ORDER.md` 4 (items 2 and 3). The planner's report sentence on `extra` is corrected in section 2, S1 |
| WG6-duties-4 | fixed in the plans; the hunk is asked | A recipe's file is `recipe.toml`, so `LD`'s own refusal ("holds no overlay.toml", exit 2, nothing made) answers for a proof's shape (`pj::ties`). The format has `[state]` and `[[member]]` (3.2). `sample-project.md` has one order of editors: `e2e-smoke`, then one hunk of `proof-drivers` that names the seven shapes, the recipe format and `story-behind-flag` (3.3); `FDU` hands its sentence to that hunk and FD-3 keeps only the tier's page, the count and the two comments. Asked of the close: the hunk (item 1); until it is granted its text is PD-1 |
| WG6-duties-5 | fixed; needs a person for the sentence | `PDR` section 2 no longer rewrites `PBF`'s run 3. `legacy-tally` is built as the stand-in and the rehearsal's fixture. The sentence lands only on the user's answer "synthetic" (3.3; item 9) |
| WG6-duties-6 | fixed | `PDR` 3.2: `origin` is `RC.origin_of(turns)`, `OD.judge` over the session turns' verdicts with the `not_applicable` ones left out; none left is `not_applicable`. 3.1: exit 0 needs `origin.state` `passed` on both paths, the script's end and `--until`, as `RP` 3.2 and N6 read it. The record's `origin_driver` entry follows `OD.check_origin_driver`'s rule and is tied to it (`dr::origin`). `dr::origin` gains the run that ends on a reply and the `--until` stop with nothing launched |
| WG6-duties-7 | fixed | `PDR` 3.2: a turn's `refused_steps` is the refusals new in that turn (the count of `PB.refused_step_calls` for the attempt less that of the newest earlier attempt of the same session), and `e2e-smoke` D6 is named as the one definition of a prompt count; `totals` gains `refused_steps`. `rc::keys` holds a refusal in a session resumed twice to one. The public reader gives no agent id or `tool_use_id`, so the difference is the form that keeps item 52's rule in one home; carried: item 6 |
| WG6-duties-8 | fixed | `PDR` 5.2: when row 4 meets the fingerprint its last act met, the rule refused the typed answer, and the stop is `needs_person` with the session's `result` text (else the last line of its `stderr.txt`) as `detail` and the `--say '/vsdd-factory:decide <id> <answer>'` line as `resume`; `no_progress` stays for row 5. `dr::stops` runs an answer the real rule refuses. `FDU` changes nothing: section 2, S4 says when the case arises |
| WG6-duties-9 | fixed | `PDR` 3.1: before the first act `run.py` writes `run.json` as `PB.run_record(D)`'s default with `tier` and `claude_version` set, and copies the plugin by `PB`'s rule; `run_attempt` reuses the copy. 4.2 ties the copy to its home; PD-4 asks the public name of `PB._plugin_copy`. `cm::paths` has the script whose first act is `terminal` |
| WG6-duties-10 | fixed, in a narrower form | `PDR` 3.5: `harness` is the stories of kind `chore` whose `PL.impl_method` is `PL.READINESS["harness"]`; `reds` the newest red record of each story of kind `feature` or `fix`. The proposed "every readiness method" is not taken: the ledger's outcome of `P3REQ-02` says a `ci` chore is ordered like a change story, so it may merge after the fix story's red and would fail the ancestry for no fault. `jr::examples` gains the three cases |
| WG6-duties-11 | fixed | `FDU` 4 and 8: part C is cut from a join over A, and its real story run and `tier.py --legs behind-flag` are made with A below |
| WG6-duties-12 | fixed | `FDU` 3.5: `FY` raises `LD.LoadRefused` and `LD.LoadFailed` and defines no class; `lg::refusals` runs a refused flag load through `RN`'s `main`. C3: `_leg_overlay` answers `story-ready` for no key, a member of `LG.OVERLAYS` for itself, and raises `NotMeasurable` for anything else, which `PB.run_checks` reports as a failed check; `lg::oracle` has `../x` and `holdout`. A break each |
| WG6-duties-13 | fixed in the plans; carried: `paths.txt`, one count | Both plans ask for their paths and hunks (their section 2); the lines are item 1. FD-3 names the count in `plugin-release.md`; `FDU` 3.5 says the leg is a seventh story leg. The cost a release: item 10 |
| WG6-duties-14 | needs a person (the orchestrating session) | `PDR` 8 no longer plans a real run inside wave 6: no real run is a condition of the unit's close. The rehearsal lines are 3.4, for the orchestrating session to schedule, and the probe of the plain reply is listed with the probes not shown (`PDR` question 4; item 10) |

## 2. Readings both plans share

- **S1. Two grammars under `E/fixtures/`, told apart by the file's name.** An overlay holds
  `overlay.toml` and `factory/**` and is loaded by `LD`: `story-ready`, and `flags-duties`'
  `story-behind-flag`, whose `overlay.toml` holds `LD`'s keys alone and whose `product/` is a
  directory `LD` does not read. A recipe holds `recipe.toml` (3.2) and is built by `PD/projects.py`:
  `brownfield`, `no-tests`, `legacy-tally`, `hub`. `LD._resolve_overlay` refuses a directory with no
  `overlay.toml` before anything is made, so `load.py brownfield <dir> --local` exits 2. There is no
  third grammar. `flags-duties` loads its overlay by name through `FY.load` over
  `LD.load("story-behind-flag", ...)`; it does not use `load`'s `extra` (the planner's report said
  it did). `load.py story-behind-flag <dir> --local` alone is the first step of `FY.load`: the story
  without the product layer, the flags not on; the sample's page names `FY` as the loader.
- **S2. `sample-project.md` has one order of editors.** `e2e-smoke` (wave 4; `E1-1`, E2S-1) edits it
  first. `proof-drivers` then writes one hunk, 3.3's, which carries the sentence on
  `story-behind-flag` taken from `FDU` 3.5. `flags-duties` edits no line of the page.
- **S3. No file of `E/` is written by both.** `flags-duties` changes statements of `LG`, `RN` and
  `PS` (its C1 to C3) and adds `FX/story-behind-flag/`, `FX/flag_layer.py` and `E/flag_leg.py`.
  `proof-drivers` reads `LG.probe_for("pr", run_dir).env`, `RN.{claude_version, version_tuple,
  build_drift, plugin_source, MIN_CLAUDE_CODE}` and `PS.{ALLOWED_TOOLS, SPIKE_TOOLS}` (`PS` is
  `ST` in `PDR`), none of which C1 to C3 changes, and adds `PD/`, `E/briefs/tally.md` and four
  directories of `FX/`.
- **S4. F-APPROVE in a proof.** The architect proposes a flag system only in the three cases of its
  duty (the code has one, a person asked, the state is `requested`), which `flags-duties`' section
  in `architecture` carries whole. No recipe and no request of a script meets one, so the scripts'
  answer `spec = "approve"` stands. Should a run's architect propose one all the same, the rule
  refuses the plain approval (`flags_needed`, with `../wave-5/flags-lifecycle.md`'s M1), and the
  driver stops `needs_person` with that line as `detail` (WG6-duties-8).
- **S5. O-DRIVER has one home, `OD`.** Every session of either unit is a `PB.run_attempt`.
  `flags-duties` leaves `check_origin_driver` last in `probe_for`'s list. `proof-drivers` folds the
  turns' verdicts with `RC.origin_of` and calls nothing of `OD` but `judge`.
- **S6. The build order of the group.** At the same time: `proof-drivers` and any part of
  `flags-duties`. In order: `origin-proof`'s builder done, then `proof-drivers` and `flags-duties`
  part C; `flags-duties` part A, then part B and part C; `proof-drivers`, then `proof-green` and
  `proof-brown`; `e2e-smoke`'s hunk of `sample-project.md`, then `proof-drivers`'; `flags-duties`'
  builder, then `lint-close` part B; in `M/review-story-diff.md` `flags-duties` and `hand-commits`
  in either order, the second syncing.

## 3. `proof-drivers`: texts moved out of its plan

### 3.1 The five scripts (its 3.3)

In every script: caps `setup` (2 and 5 dollars at the cheap and the roster tier, 15 minutes, tools
`story`), `brief` (3 and 8, 20, `story`), `drive` (20 and 80, 180; tools `none` in `green`, `spike`
elsewhere: D3); answers `brief`, `spec`, `plan`, `release`, `merge`, each `approve`; every goal
`next=done`; the key `proof` is the file's stem. `SETUP` is three rows: `session
/vsdd-factory:setup`; `reply extended`; `reply No to each of the four offers.` (expect
`condition=ready`). `F <text>` is `session /vsdd-factory:feature <text>`.

| Script (recipe; total, cheap and roster) | Phases: opening rows, in order |
|---|---|
| `green` (`empty`; 60, 250) | `build`: `SETUP`; `session /vsdd-factory:brief notes/tally.md`; `reply The notes answer every section and the draft is ready: finish the brief, run the product-owner pass and the checkpoint without asking again.` (expect `open=brief`); then the row `drive-open`: `session /vsdd-factory:drive`, caps `drive`, no `workflow`, expect `open=brief` (N9 b). The driver pauses at the `brief` decision in that session, so row 4 of the loop types each of the three decisions into it, and no loop row `drive` is played in the phase. `feature`: `F Set the project homepage in pyproject.toml to https://example.org/tally intent=enhancement` |
| `brown-ingest` (`brownfield`; 60, 250) | `ingest`: `SETUP`; `terminal vsdd config set commands.lint 'uv run --no-project python tools/lint_sarif.py'`; `terminal vsdd config set commands.lint_report sarif:build/lint.sarif` (N10). `feature`: the row `mark`: `commit tally/audit.py=audit` (N11; the only turn of that act); `F Add median(values) to tally/stats.py intent=feature`. `bugfix`: `F spread([]) raises the message of max(), not the package's own intent=bug-fix` |
| `brown-bare` (`no-tests`; 40, 150) | `ingest`: `SETUP`. `bugfix`: as above. `second`: `F spread() of a generator raises ValueError intent=bug-fix` |
| `brown-import` (`legacy-tally`; 25, 80) | `import`: `terminal vsdd import --auto-allow extended` (expect `condition=ready`, `next=workflow`) |
| `brown-hub` (`hub`; 60, 250) | `ingest`: `SETUP` with `--hub` and, before the offers, `reply Yes: api and web.`; then `terminal vsdd config set delivery.mode local`, the hub's setting, which each member's view takes (and one such row for a member whose `[[repo]]` entry holds its own `delivery` table, in the form the built command takes: named in the builder's return). `feature`: `F Add the median to the summary and show it in the report intent=feature`. Where the run is to end at the wave it is started with `--until waves=passed` (N12) |

The act `commit`, step by step: the row's destination is checked at load (5.1); at run time the
recipe's `<source>.txt` is copied to `<project>/<destination>`, which must not exist; then `git -C
<project> add -- <destination>`, `git commit -q -m "Add <destination>"` and, when `git rev-parse
--abbrev-ref @{u}` succeeds, `git push -q`, each with the project's own git identity, a closed
standard input and no `VSDD_*` or `CLAUDE*` variable. The turn has `attempt` null, `exit_code` 0 or
the failing step's, and its snapshot, in which one ref of `refs/heads` has moved.

A `terminal` row's words: `shlex.split(text)`; the first must be `vsdd`, the rest are passed as
argv to the run's `plugin/bin/vsdd -C <project>`: no shell reads the line, so a value with spaces is
one quoted word, as in the two `config set` rows.

### 3.2 The recipes, their files, and the stand-in (its 2 and 3.4)

A recipe is the directory `FX/<name>/`: `recipe.toml` beside its sources, each named
`<source>.txt` (D6). The keys, closed:

| Key | Holds |
|---|---|
| `base` | `"sample"`: the fresh copy, `make_sample_repo.sh -n`. Another recipe's name: that recipe's base, `remove` and `[files]` applied first. `""`: `git init -b main` with the identity and `commit.gpgsign false` of `make_sample_repo.sh` |
| `remove` | Paths of the tree removed, before `[files]` is laid |
| `remote` | `true`: the bare origin of `PDR` 3.4. Default `false` |
| `[files]` | destination = source: laid into the checkout; then one commit |
| `[state]` | destination = source, the destination relative to the state branch's root: one parentless commit of `factory-artifacts`, mounted at `.factory` by `git worktree add` |
| `[[member]]` | In `hub` alone: `name`, and `base`, `remove` and `[member.files]` as above, built at `repos/<name>` |

An unknown key, a destination that is absolute, holds `..` or lies under `.git` or `.factory`, and
a source that is no file are `PJ.Refused`, before anything is made.

| Recipe | Built |
|---|---|
| `empty` | No directory. `git init -b main`, identity and `commit.gpgsign false` as `make_sample_repo.sh`; one commit holding `notes/tally.md`, the copy of `E/briefs/tally.md`: `init` on a branch with no commit is not shown. No remote (D5) |
| `brownfield`, `no-tests` | `make_sample_repo.sh -n`; the recipe's `remove`, then its `[files]`; one more commit; the remote |
| `legacy-tally` | The sample copy; the recipe's `[state]` files as one parentless commit of `factory-artifacts`, mounted at `.factory` by `git worktree add`; the remote |
| `hub` | A repository with one commit; `repos/api` and `repos/web`, each a clone of its bare `<run>/remotes/<name>.git`, excluded by `.git/info/exclude` |

The files:

- `FX/brownfield/` (`base = "sample"`, `remote = true`).
  - `tally/spread.py`: `spread(values)` returns `max(values) - min(values)`; an empty sequence
    raises `max`'s message and a generator is used up. It holds no lint finding.
  - `tally/units.py`: `label(value, unit)`, and one unused `import os`: the known lint failure, in a
    file no request of a script names (N10).
  - A passing test of each under `tests/`; `.github/workflows/ci.yml`.
  - `tools/lint_sarif.py`: under 40 lines, standard library, every import used (the sample's lint
    checks `tools/` too). It imports the sample's `tools/lint.py` from its own directory, runs
    `lint_file` over `iter_python_files()`, prints the same lines, writes `build/lint.sarif` under
    the project root (the directory made; `build/` is in the sample's `.gitignore`) and exits 1
    with a finding, else 0. The report is `{"version": "2.1.0", "runs": [{"tool": {"driver":
    {"name": "tally-lint"}}, "results": [...]}]}`, a result `{"ruleId": "unused-import" or
    "syntax-error", "message": {"text": <the message>}, "locations": [{"physicalLocation":
    {"artifactLocation": {"uri": <the path relative to the project, POSIX>}, "region":
    {"startLine": <n>}}}]}`: the form `vsdd.gates.baseline.read_sarif` reads, and `pj::recipes`
    reads the report with that function.
  - `audit.txt`: not in `[files]`; the source of `brown-ingest`'s `commit` row. A module docstring,
    an unused `import sys` and one function: laid at `tally/audit.py` it is exactly one lint finding.
- `FX/no-tests/`: `base = "brownfield"`, `remove = ["tests", "tools/junit_runner.py", ".github"]`,
  `remote = true`.
- `FX/legacy-tally/` (`base = "sample"`, `remote = true`): `[state]` lays pre-1.0 state with the
  directories and frontmatter keys of `importer_layouts.LAYOUTS["in-flight"]`, but about `tally`:
  contracts for `mean`, `variance`, a `draft` `median`; an open epic, a story `merged`, one
  `in-progress`.
- `FX/hub/` (`base = ""`, `[files]` one `README.md`). Member `api`: `base = "sample"`, and it gains
  `pyproject.toml` (`name = "tally"`) and `tally/summary.py`. Member `web`: `base = "sample"`,
  `remove = ["tally", "tests", "README.md"]`, so the sample's `tools/` and `.gitignore` stay; its
  files are `pyproject.toml` (`dependencies = ["tally"]`) and `report/render.py`, which formats
  `summary`'s mapping and imports nothing of `tally`. A test each.

The stand-in. `W` = `U/proof_drivers_world.py` is the tests' `--claude`, behind a `sh` wrapper
(`exec <python> -B <W> "$@"`). It takes the first unused entry of `$PROOF_WORLD` whose `match`
begins its `-p` prompt, plays the entry's acts through real code and prints its `result`. Acts:
`init`; `open <kind>` (as `LD.make_ready`); `expand` (the prompt as
`payload("UserPromptExpansion/decide", ...)` through `run_hook`: the real `decisions` rule, whose
refusal is the entry's result); `evidence`, `drop`; `step` (a step record under `local/runs/`);
`pull` (a pull request in the double's state); `world` (`write_fake_world`: a shipped or an
improvised launch); `await <path>`; `exit`.

### 3.3 The spec sentences (its section 2)

**`PG`,** a paragraph after "**Runs:**": "Driven by `tests/e2e/proofs/run.py green`: the recipe
`empty`, an empty repository that holds the brief's copy and has no remote; the script
`tests/e2e/proofs/scripts/green.toml`; and the record `proof.json` in the run directory.
`/vsdd-factory:drive` is typed once, after the brief conversation, and each decision is typed as
`/vsdd-factory:decide` into the session that drives." `proof-green` adds its paragraph after it.

**`PBF`.**

- The four runs gain their names: `brown-ingest`, `brown-bare`, `brown-import`, `brown-hub`, each
  started as `tests/e2e/proofs/run.py <name>`.
- Run 1 gains: "Its lint failure is reported as SARIF: a part measured only as a failed exit status
  cannot fail a later gate ([[record:baseline]]). After the baseline is approved a person pushes one
  commit with a new lint failure: the wave gate of the feature fails on it and passes once it is
  fixed."
- Run 2 gains: "A second bug fix follows; its cycle schedules no CI story (P3REQ-03)."
- Run 4 gains: "Both repositories exist beforehand; one `ingest` run measures a baseline for each
  (P3REQ-05). Its members deliver locally: the pull request double serves one repository, so
  this run shows the hub's gates and scripts, not a member's pull requests."
- The last paragraph, planned and the user's to confirm (`PDR` question 2): "and none of the four
  runs above changes" becomes "and of the four runs above only run 1 holds such a commit, the one
  that brings its new lint failure, which the gates list".
- Run 3 is not edited (WG6-duties-5). Only on the user's answer "synthetic" to `PDR` question 3
  does it become: "An import fixture in the shape of a pre-1.0 project, synthetic: no content of a
  real project is committed. `vsdd import`, then the feature the importer queued."

`proof-brown` adds its one sentence after these.

**`sample-project.md`,** one hunk, asked of the close, made after `e2e-smoke`'s. The sentence "The
sample exists in five shapes, as fixture overlays:" and its five bullets become:

> The sample exists in seven shapes. Two are fixture overlays, a directory with `overlay.toml` and
> `factory/**`:
>
> - `story-ready`: the package with its tests, initialised, with one admitted story (E2,
>   [[packaging:e2e-story-tier]]), defined below;
> - `story-behind-flag`: the same story behind the flag `median`, with the flag system's product
>   files under `product/`. It is loaded by `tests/e2e/fixtures/flag_layer.py <directory> --local |
>   --remote <dir>`, which lays the product files, approves the specification with its flag system
>   and fills the configuration, so the flags are on; `load.py` alone leaves them off (F4; the leg
>   `behind-flag` of [[packaging:e2e-story-tier]]).
>
> Five are built for the proofs by `tests/e2e/proofs/projects.py`, without `load.py`, which refuses
> them because they hold no `overlay.toml`:
>
> - `empty`: an empty repository with the brief's copy and no remote (E3,
>   [[packaging:proof-greenfield]]);
> - `brownfield`: the package with its tests, a lint command that writes SARIF, one known lint
>   failure, a remote and no factory state (E4, run 1, [[packaging:proof-brownfield]]);
> - `no-tests`: the same with no tests and no CI (E4, run 2);
> - `legacy-tally`: the package with pre-1.0 factory state on its state branch (E4, run 3);
> - `hub`: two small repositories under a hub (E4, run 4).
>
> The last four are recipes: `tests/e2e/fixtures/<name>/recipe.toml` (`base`, `remove`, `remote`,
> `[files]`, `[state]`, `[[member]]`; a destination to a source) beside sources named `<name>.txt`.

If the user rules that `empty` has a remote, or that run 3's fixture is cut from a real project,
the bullet follows the answer.

### 3.4 The real runs (its section 8)

The orchestrating session makes them, from a shell outside the Bash sandbox, signed in: one command
a proof, `C <script>`; a stop prints the command that goes on. The cost is at most the script's
total, in dollars at the cheap and the roster tier; only a story (0.39 to 1.26 dollars) has been
measured, and the first run's `totals` replace the booking. `--strict-mcp-config` stays in every
session's line through `PB._command` (`../wave-4/RESOLUTIONS.md` 5, question 6, at its default); a
yes there changes only what the caps `story` and `spike` name, through `PS`.

No real run is a condition of the unit's close (WG6-duties-14). The lines, for the orchestrating
session to schedule, alone or as one series with wave 7's (`RP` 4.1, 5.1):

- `C green --until open=spec`: setup, the brief, `drive`, one typed decision, `spec.js`. It is also
  the probe of `PDR` question 4.
- On a tree that does not ship `wave.js`: `C green --until next=workflow:wave`. On a tree that
  ships it the driver goes on into the wave, and the condition to stop on is `open=release` or
  `waves=passed`.
- `C brown-ingest --until open=spec`.
- `C brown-import --until next=workflow`: no session. It ends `stopped` at `until` and exits 1,
  because `origin` is `not_applicable`: nothing was launched. The record is what is read.
- The rest as wave 4 and `hub-run` are built; `C brown-hub --until waves=passed`.

A condition is judged only on the snapshot after an act, and an act of a driving session ends when
the driver stops for a person or turns off: a condition that a state in the middle of a session
would meet is never seen.

### 3.5 Wave 5 as read, and facts about tools (its 4.2 and 4.3)

Wave 5, read again on 2026-12-02 after its three groups' resolutions stood (times as `ls -l`).

| Place in the plan | Plan, section (file time) | Name taken | Integrated | If it changes |
|---|---|---|---|---|
| 3.3 `reply`; 3.1, 3.2, 6 | `origin-proof.md` 2, 3.1 (01:25); `../wave-5/RESOLUTIONS-proof.md`, the `PB` hunk | `extra_argv`, appended at the end of `_command`; the entry's `origin`; `OD.judge(verdicts)`; `check_origin_driver(evidence)`; `expects_run=bool(probe.workflow)` | yes | `DR`'s turn; D2; `RC.origin_of` |
| 3.3 `brown-hub`; 3.4 `hub` | `hub-run.md` 1.4, 3.3, 3.5 (01:18); `../wave-5/RESOLUTIONS-hub.md` 4, item 10 | `repos scan --list`; `/vsdd-factory:multi`; `verify` and `release` at a hub end without a hand-made decision | yes | Data alone |
| The answers | `wf-release.md` 1.4, row 1 (01:18); `flags-lifecycle.md`, F-APPROVE (01:16) | `release` after `decide release approve`; of F-APPROVE nothing (section 2, S4) | yes | Nothing; an answer `approve flags=<v>` |

Facts, each read in the code at the base or in the platform record.

1. Evidence is "kept until the subject's unit closes" (`SP/records/evidence.md`), and a cycle's
   close prunes its runs under `local/runs/` and its evidence (`cycles._prune_runs`,
   `_prune_evidence`): hence `kept/` and both globs of `RC.KEEP`.
2. Item 69: `-p` with `--resume <id>` and `--plugin-dir` expanded a typed plugin command (one
   session seen). A plain reply is not shown: `PDR` question 4.
3. The tree's tests run a person's command on the slave of `pty.openpty()`.
4. `route._workflow("wave")` returns `{"kind": "workflow", "command": "wave", "args": {}}`: the bare
   word. A `human` next may carry `/vsdd-factory:setup` as its command: a condition names such a
   next by its kind alone.
5. `status`' `cycle.waves` maps each wave of the plan to `open`, `gating` or `passed`, `passed`
   when its wave closure is closed (`status_report._waves`; the schema's description). `hub-state`
   changes `_waves` for a hub (its section 2): `waves=passed` there is that unit's promise.
6. `detection.detect_values`: `delivery.mode` is `pr` with any remote, else `local`; `delivery.ci`
   is `required` with `.github/workflows`. `planlib.lacks`: `scaffold` with no source file at the
   integration head; `harness` with no test command, report or test file; `ci` only with a remote.
7. `baseline.judge_findings`: a part of mode `exit` that failed at the baseline "cannot fail this
   gate"; a part of mode `ids` fails on an identity the baseline does not hold. The identity of a
   SARIF finding is the tool, the rule, the path and a hash of the line's text
   (`_sarif_finding`), so the inherited finding stays one identity while line 2 of
   `tally/units.py` stands. `sarif_relative` reads `commands.lint_report` as `sarif:<path>`.
8. The sample's `tools/lint.py` checks `tally`, `tests` and `tools`, prints `path:line: message`
   and writes no report; its `factory.toml` holds `lint_report = ""`.
9. `vsdd config set <key> <value>` is a person's command; a text key takes the value as typed
   (`cmd_config_set.py`), and nothing is committed: the next flush reports the change.
10. `PB._run_record` answers, with no `run.json`, `{tier, budget_usd: 0, claude_version: "",
    attempts: [], cost_usd: 0.0, warnings: []}`; `run_attempt` calls
    `record["attempts"].append(...)`; `_plugin_copy` copies only where `plugin/` is absent.
11. `PB.refused_step_calls(attempt)` returns `(agent type, tool, input)` triples read from every
    transcript in the attempt's `platform/`, which `_copy_platform` fills with the whole session
    folder: a resumed session's later attempt repeats the earlier ones.

### 3.6 The open questions, in full (its section 8)

1. **The user** (`RP` 2, item 6 a). E3 with a remote or without. `PG` asserts three typed
   decisions; with a remote, readiness schedules a CI chore whose merge of `.github/**` waits for a
   person, a fourth. Planned: none, and `../ORDER.md` 7's "each uses the `gh` double" holds for E3 as
   the double on `PATH`, not called. A yes is `remote = true` for `empty`, and `PG`'s sentence
   changes.
2. **The user** (`RP` 2, item 6 b). Run 1's hand commit. `PBF` ends "and none of the four runs above
   changes"; planned: 3.3's sentence. Another answer takes the act `commit` out of `brown-ingest`
   and leaves `proof-brown`'s B2 and B3 without their turn.
3. **The user.** Is E4's import fixture cut from a project of theirs (`PBF` says "cut from
   `vantage` or `opnrynkr`")? `legacy-tally` is shaped on the importer's own test layout, so run 3
   on it shows the importer on a fixture of its own kind. It is built as the stand-in; `PBF`'s
   sentence is not edited until the answer.
4. **A probe not shown** (`RP` 2, item 7). Does a plain reply typed by `-p --resume <id>` continue
   a skill's conversation (`setup`'s scope question, `brief`'s sections)? Item 69 shows a typed
   command only. No: the openings become `terminal vsdd init --auto-allow extended` and one
   `session /vsdd-factory:brief` with the reply's sentence. That is data, no code.
5. **Settled** (the orchestrating session, 2026-12-02). Every member with a remote is detected as
   `pr`, and the double serves one repository: `brown-hub` carries the `terminal vsdd config set`
   row of 3.1, and PD-3 is not built in 1.0.

## 4. `flags-duties`: texts moved out of its plan

### 4.1 Wave 5 as read (its section 4)

Read before, and again after, both groups' resolutions stood; the plans' times as `ls -l` gave
them.

| Here | Plan, section | Name taken | Integrated | If it changes |
|---|---|---|---|---|
| 3.4 `approval`; 3.5 `FY`'s approval | `FL5` 3.2, D1, H1 | `flags_needed`; M1; "the toolchain file among `files`, `decision` in `accepted`" | yes, Dec 2 01:16 | the code and line `rl` asserts; what `FY` opens |
| 3.4 the removals | `FL5` 3.3, D4, D7 | `merge.flag-<stem>`; M4; kind `fix`, `flag_change: remove` | yes, Dec 2 01:16 | the canned ids and lines |
| 2 C1; `lg::probe` | `OP5` 2 (`LG`), 3.1 | `check_origin_driver(evidence) -> Result`, last in each list | yes, Dec 2 01:25 | the branch's place |

### 4.2 Facts about tools (its section 4)

Run on a copy of the base (`git archive df1669a3 next rewrite/spec`, outside the repository).

1. `AF`, `UL`, `SF` and the method, homes, xref and skill lints: 341 passed, 1 xfailed. With a
   trial section before `## Do not` in the 24 files, FLAG out, A4's row and step, six fail and no
   other: `AL`'s `test_common_texts` and two of `TestFlagRoom`; `SF`'s `test_tables`, `test_texts`,
   `test_checks_are_loud`. With A4's hunks in `SS` and `SF`, `skills-authoring`'s five test files
   pass (41).
2. `check.py` runs `node --test` over `tests/workflows/*.test.mjs`.
3. `test_lint_homes.py` holds both check tables' ids equal.
4. `LD.set_key` replaces a line that exists; the sample ships no `[flags]`: D6.

Read at the base for WG6-duties-12: `RN._load_problems` imports `LoadFailed` and `LoadRefused` from
`tests.e2e.fixtures.load` and catches those two and `OSError`; `PS.check_integration_holds_change`
calls `_oracle(evidence)` outside its `try`, and `PB.run_checks` turns any exception of a check
into a failed result "not measurable: <repr>".

## 5. What the planning close must carry

1. **`paths.txt`.**
   - `proof-drivers`, `own`: `next/tests/e2e/proofs/{__init__,run,driver,script,projects,record,
     junit_red}.py`; `next/tests/e2e/proofs/scripts/{green,brown-ingest,brown-bare,brown-import,
     brown-hub}.toml`; `next/tests/e2e/briefs/tally.md`;
     `next/tests/e2e/fixtures/{brownfield,no-tests,legacy-tally,hub}/*`;
     `next/tests/unit/proof_drivers_world.py`; `next/tests/unit/test_proof_drivers_{script,driver,
     projects,record,cmd,junit}.py`; `next/tests/unit/proof_drivers_breaks.json`. `hunk`:
     `rewrite/spec/packaging/proof-greenfield.md` and `proof-brownfield.md` (3.3; `proof-green` and
     `proof-brown` add theirs after); `rewrite/spec/packaging/sample-project.md` (3.3; after
     `e2e-smoke`'s). `legacy-tally` is a fifth fixture, beyond the four shapes of the fence. No hunk
     in a file under `next/` of another unit. `next/tests/e2e/proofs/` is not `own` as a whole:
     wave 7 adds `green_checks.py` and `brown_checks.py` there.
   - `flags-duties`, `own`: `next/tests/lint/test_flag_duties.py`;
     `next/tests/unit/flags_duties_breaks.json`; `next/tests/workflows/flag_scenario.mjs`,
     `next/tests/workflows/flag.test.mjs`; `next/tests/unit/test_flags_duties_real.py`,
     `next/tests/unit/flags_duties_project.py`; `next/tests/e2e/fixtures/story-behind-flag/*`;
     `next/tests/e2e/fixtures/flag_layer.py` and `next/tests/e2e/flag_leg.py` (new files in
     `e2e-story`'s directory); `next/tests/unit/test_flags_duties_{overlay,leg}.py`. `hunk`: the 24
     method files of `SP/tables/flag-duties.toml` under `next/plugins/vsdd-factory/methods/`;
     `next/tests/lint/test_agents_architect_files.py`; `next/tests/lint/checks.toml`;
     `next/plugins/vsdd-factory/skills/author/SKILL.md`;
     `next/tests/unit/test_skills_authoring_support.py`;
     `next/tests/lint/test_skills_authoring_files.py`; `next/tests/e2e/legs.py`,
     `next/tests/e2e/run.py`, `next/tests/e2e/probes/story.py` (C1 to C3, story path, after
     `origin-proof` and `co-e2e`); `next/.github/workflows/e2e.yml` (the `story` matrix);
     `rewrite/spec/tables/{flag-duties,lint-checks}.toml`,
     `rewrite/spec/topics/flag-system-choice.md`.
2. **`ORDER.md` of this wave.**
   - Section 1, the last sub-bullet of "The findings", as `RP` 2 item 2 asks: `proof-drivers`
     builds `P3REQ-02` part 4 as code and the fixtures and drivers of `P3REQ-03` and `P3REQ-05` part
     9, whose assertions are `proof-brown`'s.
   - 1.1, the rows of `proof-drivers`: of `e2e-story`, `PB.run_attempt` with its option `watch`,
     `PB.{Probe, Result, refused_step_calls, project_slug, run_record}`, `RN.{claude_version,
     version_tuple, build_drift, plugin_source, MIN_CLAUDE_CODE}`, `LG.probe_for("pr",
     run_dir).env`, `PS.{ALLOWED_TOOLS, SPIKE_TOOLS}`, `LD.{E2E, REMOTE_ADDRESS, main}`; of
     `origin-proof`, `extra_argv`, the entry's `origin`, `OD.judge`; of `e2e-smoke`, D6's definition
     of a prompt count, by name; of `skills-control`, `/vsdd-factory:drive` and `decide`; of
     `wf-release` and `wf-feature`, what `status`' `next` names; of `hub-state` and `hub-run`,
     `init --hub --member`, `repos scan --list`, `/vsdd-factory:setup --hub`, by name; of
     `importer`, `vsdd import` and the layout `in-flight` of `U/importer_layouts.py`, read. Gone:
     `SM.runner`, its recipes, `EVERY_SESSION`, `kill_watch`, `load`'s `extra`. The row gains "the
     record its consumers read: `RP` 3.1".
   - 1.2 gains the rows: `SP/packaging/sample-project.md` (`e2e-smoke`): `proof-drivers`, one hunk,
     after it; `E/run.py`, `E/probes/story.py`, `next/.github/workflows/e2e.yml` (`e2e-story`):
     `flags-duties`, C2 to C4, with the row of `E/legs.py`; `U/test_skills_authoring_support.py`,
     `T/lint/test_skills_authoring_files.py` (`skills-authoring`): `flags-duties`, A4.
   - Section 2, the row "Duties and proofs": "what each proof asserts, as code a stand-in can run"
     becomes "each driver's command and the record it leaves (`../wave-7/RESOLUTIONS-proofs.md`
     3.1)"; "`load`'s `extra`" goes.
   - "Across the groups": "`check.py e2e-smoke` and the proofs' drivers on one smoke runner" is
     answered no: they share `PB.run_attempt` and D6's definition of a prompt count (`PDR` D7).
   - Section 3, the row of `proof-drivers`: "`load`'s `extra` for the proofs' fixtures" is closed as
     not built: the proofs' shapes are built without `load` (`PDR` D6). "`watch`" is used (D4); "the
     legs" are not; the MCP servers are answered at the default (3.4).
3. **`../ORDER.md` 4.** The row of `proof-drivers`: After `origin-proof` alone (with `e2e-story`,
   on the trunk); `e2e-smoke`, `hub-run` and `wf-release` are taken by name, and the hub half
   (`brown-hub`, the recipe `hub`, `pj::hub`) first runs at the unit's sync onto `hub-run`. The
   row's Owns gains what item 1 lists. The row of `flags-duties`: three cuts, A, then B over A, then
   C over A and over `origin-proof` and `flags-lifecycle` stage 2.
4. **The stack order of the group:** section 2, S6.
5. **To wave 7** (`proof-green.md`, `proof-brown.md`, `RP`).
   - The asked rows of `RP` 3.1 now stand in `PDR`: N3 (`commit`), N8, N9 (a) and (b), N10, N11,
     N12's condition. The marks **asked** and the cross tests' skips on N3 can go once the unit is
     built.
   - A condition spells the bare command. `proof-green.md` 8.2, R5, reads `--until
     next=workflow:/vsdd-factory:verify`, which the driver now refuses; it is `next=workflow:verify`,
     and by 3.4's last paragraph it holds only on a tree where the driving session ends before
     `verify`. N12's condition is `waves=passed`; `proof-brown.md` 8.2 writes it in place of
     "`<N12's condition>`".
   - `../wave-5/RESOLUTIONS-hub.md` 4, item 10, says a hub's `verify` and `release` now end without
     a hand-made decision, where `RP` N12 and `proof-brown` 1.3 still read HR-1 as "`verify` ends
     `blocked` at a hub". Whether run 4 stops at the wave or runs to its release is wave 7's to
     state; the driver serves both.
   - Names the checks may rest on: the opening row of `green` that types `drive` has the `row`
     `drive-open`; the lint tool is `tally-lint`, its report `build/lint.sarif`, the inherited
     finding in `tally/units.py`; the mark is `tally/audit.py`; `RC.read` raises `OSError` for no
     file and `ValueError` for no object; the record also holds `dirty`, which `RP` 3.4's rule may
     require false.
   - The driver's exit 0 now needs `origin.state` `passed` on both paths, as `driver_ok` reads it.
     A `--until` stop before any workflow was launched exits 1 with `origin` `not_applicable`: the
     cross tests of both units assert `record` and not the exit, which holds.
   - `proof-green`'s own reader of step refusals (its D5) stays its own: it needs the agent id and
     the `tool_use_id`. The record's `refused_steps` is the same quantity a turn.
6. **To `e2e-smoke` (wave 4) and E2.** `e2e-smoke`'s D6 is named by two later units as the one
   definition of a prompt count; a public function for it (`proof-green`'s Q5 asks the same) would
   end the second readers. PD-4 asks E2 for public names of `RN._directory_problem`,
   `LG._double_env`, `LD._step_remote` and `PB._plugin_copy`. `e2e-smoke` edits
   `sample-project.md` before `proof-drivers` does.
7. **To `release-tools` (wave 5), R1.** FD-3: "the six story legs" in its hunk of
   `plugin-release.md` becomes "the story legs", or seven.
8. **To E2 and B6.** FD-3: `e2e-story-tier.md` gains the leg `behind-flag` and its cost;
   "eighteen" in two comments of `T/lint`.
9. **For the user.** `PDR` questions 1 to 3 (3.6): E3 with or without a remote; run 1's hand commit
   and `PBF`'s last paragraph; whether E4's import fixture is cut from a project of theirs. With
   them, `RP` 2 items 6 c and 6 d, which this group does not touch.
10. **For the orchestrating session.** When the rehearsals of 3.4 run, how many, and whether they
    are one series with wave 7's (WG6-duties-14). The probe of `PDR` question 4, with the probes
    not shown of `RP` 2 item 7. `PDR` question 5 (delivery in a hub's members). `FDU` open question
    1 (D4: who names the intent of a flag request). The cost of the seventh story leg: about a
    dollar with a retry and one attempt of at most 12 minutes on every run of the story tier, a
    release's among them; expected 0.4 to 0.7 dollars, not measured.
