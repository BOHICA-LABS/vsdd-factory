# Unit plan: `proof-team-1` (wave 7; package M5; the first of the three cuts of `proof-team`)

Brief `SP/packages/M5.md` (`SP` = `rewrite/spec`); its page `SP/packaging/proof-team.md` (`PT`; "PT n"
is its scenario n) and the four tables `SP/tables/{sync,team,work-claim,team-delivery}-checks.toml`.
`proof-team` is cut in three parts, each a unit with a plan of its own (ruled on 2026-12-02; `O7` =
`ORDER.md` here, section 4 and THE ORDER OF THE CUTS): **this part,** the tools, the driver of the
run and the eight scenarios whose checks are M1's and M6's; `proof-team-2.md`, the other 36, the
run's other checks and the leg `team`; `proof-team-3.md`, the passage of `setup`. Subsections 3.1 to
3.7 and decisions D1 to D9 are numbered once over the three files: `proof-team` 3.6 is part 3's.
`RT` = `RESOLUTIONS-teamproof.md`: its sections 2 and 3 are part of this plan, and where `RT` says
"the plan" it means these three files; `O7` holds over both. **Base:** `T0`, the tree of
`team-harness` when its fixes are done; planned against `df1669a3`, read as **code** for M1, M6 and
`E/`. **Promises:** `TH` = `../wave-3/team-harness.md` 3 with its launch notes (code on `T0`: read
it there); `TC`, `OR` = `../wave-4/{team-claims,origin-refusals}.md`. Paths as `../ORDER.md`; `TT` =
`T/team`; `PB`, `RU`, `LG`, `TI`, `RN` = `E/{probe,run,legs,tier,team_run}.py`; `ST` =
`E/probes/story.py`; `GR`, `W`, `H` = `TT/{gitread,walk,harness}.py` (`GR` is this unit's name for
the reader; `O7` calls it `TG`); `F` the state branch. Trees: `T0`; `T1` with `team-claims`; `T2`
with `team-records`, `team-handoff` and `team-mint`; `T3` with `team-delivery`, `hand-commits` and
what builds HC-1 to HC-4. Tests: `b` = `TT/test_proof_team_base.py` (`sNN` is `test_sNN_*`); `k`,
`n` = `TT/test_proof_team_{tools,run}.py`; `l` = `T/lint/test_proof_team_page.py`.

## 1. Scope

**1.1 Built by this unit.** A reader of the recorded git calls; a mirror; the scenario support
(`W`, but `W.to`); the table of the 44 scenarios; a two-story overlay; the driver of the two-session
run, with the checks a rehearsal on `T1` can meet; the eight scenarios of `T0`: s08, s10 to s13,
s16, s18 and s22, in the one file `b` (the six files by `PT`'s groups are part 2's); `PT`'s
sentences; the lint of the page.

**1.2 Already there.** At `df1669a3`: the sync's states (`S/sync.py::_result`); `sync.M_CLAIMS` (no
run starts on a team until `S/claims.py` exists); `init`'s `notice` and `team.use`
(`S/cmd_init.py::_Team`); `gitrun.{NETWORK_COMMANDS, subcommand}`; `PB.run_attempt`;
`E/fixtures/load.py::load`, whose overlay may be a path. On `T0`: `TH`'s harness.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A check's own failing and passing case | Its package (`PT`) | No scenario repeats one: each needs C, a fault of `TT/remote.py` or two processes |
| `W.to`; the other 36 scenarios; the run's checks that read M4's records and O-DRIVER; the leg `team` | `proof-team-2` | `l:complete` holds the eight alone while `TT/test_proof_team_delivery.py` is no file; `tier.py --legs team` is `e2e-story`'s own refusal of an unknown leg until part 2 |
| The passage of `setup` | `proof-team-3`, after M5 | `l:not_yet` fails while `SU` (`P/skills/setup/SKILL.md`) names team use and `TT/PASSED` is absent |
| The team page | `docs-user-3` | The same test |
| The notice without the line | M6: PT-3 (section 6), a round before the proofs' commit | Not this unit's file |

**1.4 Ordinary use.** `PT` leads to rows 1 to 3. No corpus: no rule of this unit reads shell text.

| # | Must work | Test |
|---|---|---|
| 1 | `pytest tests/team`: the eight scenarios, each ending as its paragraph of `PT` says | `RT` 3.4, the rows of tree `T0` |
| 2 | `GR.network(t.a.git_calls())` after a sync; `mirror(t)` under B | `k:reader`, `k:mirror` |
| 3 | `python -B tests/e2e/team_run.py --dir D [--tier T] [--timeout M] [--only stories] [--assert-only]` | `n:paths`, `n:overlap` |
| 4 | Refused, first accepted: the rows of `RT` 2.2 (the directory, `--only`, the `claude` version, build drift, the sandbox, a project the plugin refuses); a git call the reader cannot read; a mirror for a remote not the team's; a builder's root outside `a/` | `n:refusals`, `k:unread`, `k:mirror_proof`, `k:overlay` |

## 2. Files

**New.** `GR`; `TT/mirror.py`; `W`; `TT/scenarios.py` (`CHECKS`, n to the brackets of `PT`; `TREE`,
n to its tree: `RT` 3.4; both whole, for all 44); `TT/fixtures/two-stories/`; `RN`; `b`, `k`, `n`,
`l`; `U/proof_team_1_breaks.json`.

**Extended,** each a line of `paths.txt`.
- `H` (H1 of `RT` 2.3). `make_team` and `Team.clone` gain `root_name=None`: the name of the root the
  builder returned, so B's root is `b/<that name>`; `make_team` raises `bad_root`, the remote not
  made, when that root is no direct child of `<directory>/a` or is not named as asked. `marker`'s
  body becomes one call of `OR`'s `caller_markers.write`, with a keyword `origin` that defaults to
  the shipped verdict (`D36-9`): made here if `origin-refusals` is on the base, else owed at the
  meeting (`O7`, THE ORDER OF THE CUTS). Held: `TH`'s own tests of both (`tc:built`, `tr:who`).
- `RU` (R1): after `load_problem_line = _load_problem_line`, the one statement `process_sandboxed =
  _process_sandboxed`, which `RN` calls. One assignment; nothing else in the file.

**Generated.** None. **Shipped bytes (D42):** none.

**Spec files.** `PT`: "The harness" gains "A reader of the recorded git calls tells a fetch, a
listing and a push by the product's table of network commands; a call it cannot read, and any other
git command that may contact a remote, fails the scenario. A mirror is a second bare repository that
follows the first." "One run through the platform" gains D2 and D8; "What it gates" D7; no
scenario's words change (D5). Stale elsewhere, a finding: PT-2 (B5), `packaging/sample-project.md`
gains the overlay `two-stories`.

**Not touched.** The rest of `TT`; the builders of `U/` (called on a clone's root, never copied);
`E/fixtures/`; `PB`; `LG`, `TI` (part 2); `S/cmd_init.py` (PT-3); `SU`; every script and agent file.
**Story-path statements changed:** none. Test support: `H.make_team` on `W.two_stories` or
`_repo.make_project`; no new path is ignored.

## 3. Interfaces this unit provides

**3.1 `GR`.** `Net(verb, remote, refspecs, lease, call)`. `REMOTE_COMMANDS`, the git subcommands
that may contact a remote: `gitrun.NETWORK_COMMANDS`, `pull`, `clone`, `submodule`, `fetch-pack`,
`send-pack`, `archive` with `--remote`, and `remote` followed by `update`, `show`, `prune` or
`set-head`. `network(calls) -> list[Net]`: the calls of `gitrun`'s three, read by 5.4's grammar;
`unread(calls) -> list[Call]`: a call of the three outside the grammar, and every call of another
member; `into_heads(nets)`, a fetch whose destination begins `refs/heads/`; `bare_fetches(nets)`, a
fetch with no refspec; `unleased(nets, branch)`, a push to `refs/heads/<branch>` with no
`--force-with-lease=refs/heads/<branch>:<40 hex>`; `assert_read(calls)` raises
`HarnessError("unread_call")`, and every scenario that reads calls runs it.

**3.2 `mirror(team, name="mirror") -> Mirror`.** `git clone --mirror` of `team.remote.bare` at
`remote/<name>.git`; `address` (`https://github.com/acme/<name>.git`); `refresh()` (`git fetch
+refs/*:refs/*`); `serve(clone)` points the clone's remote at `address` through an `insteadOf`, only
while that remote's URL is the team's (`not_ours`).

**3.3 `W`.** A command runs through `Clone.vsdd` or `Clone.run`; a record is made by the product.
`two_stories(directory, *, root_name="proj") -> Path` (`load(str(TWO_STORIES), directory /
root_name, local=True)`; that root); `synced(clone, *, bound=120.0) -> dict` (`vsdd sync --json` as
a person, again while `pending`; `sync_pending`); `survey(clone, workflow, subject="") -> Result`,
as the caller the wall table grants the survey; `at_once(*steps) -> list`: one thread a step behind
one barrier, a step a callable that runs its clone's commands, all joined inside 300 s
(`not_joined`); `tracked(repo, rel, ref=F) -> dict | None` (`None` when absent, else `unreadable`);
`claims(team, cycle) -> dict` (the files `cycles/<cycle>/claims/<scope>.json` on the remote's `F`,
by `TC`'s layout). `to(clone, story, position, *, run)` is part 2's (`proof-team-2.md` 3.3).

**3.4 The overlay `two-stories`.** `story-ready`'s files byte for byte (`k:overlay`), and `S-1.02`,
"Add `value_range()`", contract `BC-1.01.002`, which changes only the new `tally/spread.py` and
`tests/test_spread.py`, so both pull requests merge; `"W-01" = ["S-1.01", "S-1.02"]`; one
`oracle.py` for both stories, which `RN` runs; no `.claude/settings*.json`.

**3.5 `RN`.** `main(argv) -> int`, `argv` as `TI` sends a leg's (a first word `story` is ignored):
`--dir`, `--tier`, `--timeout M` (minutes, each session's limit; default the story probe's),
`--claude`, `--claude-home` (none by default: a session signs in from the caller's home, `O7`'s home
rule), `--only stories`, `--assert-only`. In order, each step in the exact form of `RT` 2.2: the
refusals; `make_team(<dir>, project=partial(W.two_stories, root_name="project"), team=True,
root_name="project")`, so `<dir>/a` and `<dir>/b` are run directories of `PB`; a third,
`<dir>/b-wave`, whose `project` links to B's root; in each its `run.json`, as `RU` writes one before
a first attempt (`tier`, `budget_usd`, `timeout_minutes`, `claude_version`, `workflow`); the checks
of pull requests 1 and 2 set to `pass`; two children of itself, each one `PB.run_attempt` of
`/vsdd-factory:story S-1.01` (in `<dir>/a`) or `S-1.02` (`<dir>/b`) with the story probe's tools and
the session environment `RT` 2.2 gives key by key (`RN` builds it itself: the double's state lies at
`<dir>/remote/gh`, where `LG._double_env` names `<run directory>/gh-double`, so no name of `LG` is
imported); when both have ended, a third: `/vsdd-factory:wave` in `<dir>/b-wave`. `_report` builds
every ending:

| Path | Exit | `<dir>` holds |
|---|---|---|
| Refused (1.4 row 4; `make_team` raised; the overlay does not load) | 2 | One line on standard error, with the code |
| Every counted check passed | 0 | `run.json`: `{leg, tier, claude_version, cost_usd, attempts: [{n, clone, session_id, exit_code, killed, seconds, cost_usd, agent_starts}]}`; `attempt-1/report.json`: `{ok, failed, checks, attempts: [{n, cause}]}` |
| A session failed or was killed at its limit; a check failed or could not measure | 1 | The same keys; `failed` names each |

Checks (`PB.Result`), one table `RN.CHECKS` of `(name, fn)` that part 2 extends by rows. **Built
here:** for each session, on its own run directory, `session_ended`, `named_workflow_ran`,
`tier_applied`; `runs_overlapped` (on the remote's `F`, the commit that added each story's claim is
an ancestor of the one that removed the other's); `no_refused_write` (D8). **Part 2's rows:**
`origin_driver`, `stories_merged`, `merged_by`, `integration_holds`, `no_claim_left`,
`nothing_aside`, `wave_gate`. `RN.CLAIM_CODES` is D8's tuple.

**Changed promises.** `H.marker` writes an origin; `make_team` may raise `bad_root`.

## 4. Interfaces this unit needs

**At the base** (opened at `df1669a3`): 1.2's; `mount.STATE_BRANCH`; `PB.{Probe, Result, collect,
check_session_ended, check_named_workflow_ran, check_tier_applied}`, which read the tier, the budget
and the workflow from a run directory's `run.json`; `RU.{claude_version, version_tuple, build_drift,
plugin_source, MIN_CLAUDE_CODE}`; `ST.{ALLOWED_TOOLS, BUDGET_USD, TIMEOUT_MINUTES}`; the double's
`control.{read, set_checks, force}`; `run_attempt` sets a signal handler, so it runs in a main
thread only.

**Seams.** Through real code, in section 7: M1 and M6 at the base; `TH` on `T0`. Same wave: this
part needs nothing of another unit and promises nothing to one (`O7` 6). `proof-drivers` (6) asks
E2 for other public names (its PD-4); it never asks `process_sandboxed`, whose one writer is R1.

**EARLY CUT.** The whole table is `RT` 3.5; this part's rows:

| Unit (state) | Needed, by name | Code or name | Redo if changed |
|---|---|---|---|
| `team-harness` (fix pass; `TH` 3.1 to 3.6) | `make_team(directory, *, project, team, address, path) -> Team`; `marker`; `HarnessError.code`; `Team`, `Clone`, `Outsider`, `Remote`, `Hold`, `Sshd`, `Call`, `long_history`; the job `team` | Code, on `T0` | The calls of `W` and the scenarios |
| `origin-refusals` (built; `OR` 3.5) | `U/caller_markers.py::write(root, *, session_id, agent_id, agent_type, cwd, origin) -> key` | Code where it is below; else the call is owed at the meeting | `marker`'s call |
| `team-claims` (built; `TC` 3) | `cycles/<cycle>/claims/<scope>.json`, a story's `story.<id>.json`, removed when its run ends; the four codes of D8 | Name | `claims`, `runs_overlapped`, `CLAIM_CODES` (tied in part 2: `g:codes`) |

**Cut: when the fixes of `team-harness` are done, from its tree** (ruled; `O7`).

**One home.** Read, never retyped: the network commands (`gitrun`, a subset of `GR`'s set:
`k:reader`); `STATE_BRANCH`; the survey's caller (the wall table); the story probe's tools, budgets
and limits; `RU`'s refusals; the spec, in `T/lint/` through `CK.design_path` alone (`CK` =
`next/tools/check.py`, loaded by path once, as `T/lint/test_lint_homes.py` loads it): the one handle
there, as `docs-user` uses it. Tie: `l:brackets`. New shared names: 3.1 to 3.5's;
`RU.process_sandboxed`; the overlay; `scenarios.{CHECKS, TREE}`.

**Facts about tools.** `TH` T1 to T6; `SP/topics/team-git-facts.md`. Platform: item 80 (a sandboxed
Bash binds no loopback port: where `CI` is unset `s16` skips on a bind that fails, for no other
reason; where it is set a failed bind fails it); `PR3-1` (run directories lie under `~/.cache`);
item 102. Not shown: whether two headless sessions run at once in two projects under one sign-in
(rehearsal T-R3 of `O7`).

**AS READ** (`RT` 3.1, checked at the close: `RESOLUTIONS.md` 3): `TH` 3.1 to 3.6; `OR` 3.5; `TC`
3. Wave 5 cut `team-records` in three (`team-records`, `team-handoff`, `team-mint`): `T2` names all.

## 5. Design decisions

- **D1. Three parts:** `M_CLAIMS` refuses every run on a team before `T1`, which 36 scenarios need;
  the passage waits for the proof.
- **D2. The run is three sessions:** A and B each run `/vsdd-factory:story` on one story of `W-01`
  at once, then B runs `/vsdd-factory:wave`. A standalone story takes `story.<id>` alone and a wave
  run holds `cycle` (`work-claim-scopes.toml`): two wave runs cannot be at the same time.
- **D3. A driver of its own with child processes** (4's last fact), which the tier finds through
  `RUNNERS` (part 2). The sessions get no clock skew and no git wrapper (the launcher clears
  `PYTHONPATH`); the second story shares no file with the first.
- **D4. The reader fails what it cannot read** (5.4), and every remote command it has no grammar for.
- **D5. No scenario asserts seconds by the harness's clock;** `PT`'s time clauses are the product's
  own answers. 16: "at once" is the cause, ssh's own line and no limit's. (15 and 42 are part 2's.)
  Every wait has a bound.
- **D6. A failing scenario is a finding** on the package of its first check, returned with its
  output: no `skip`, `xfail` or loosened assertion but `s16`'s skip of section 4.
- **D7. "Passes in CI"** is the job `team` of `ci.yml`, both legs, green in the workflow a push of
  `rewrite/v1` starts (P10-11). Until then two local runs stand in: macOS outside the sandbox, and
  the job's steps in `docker run ubuntu:22.04` on a copy without `.git`. What they allow is the
  user's question, built at `O7`'s default.
- **D8. "No refused write to the other's unit":** none of `RN.CLAIM_CODES` (`claim_not_held`,
  `claim_held`, `claim_lost`, `claim_held_elsewhere`) is in a line of a clone's event log, in a tool
  result of its sessions' transcripts, or among the `problems` of `vsdd status --json` run on the
  clone after the run.

D9 is part 2's.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| A network call outside the grammar, or another remote command; `vsdd sync` `pending` at the bound; a tracked file absent, not JSON | `unread_call`; `sync_pending`; `None`, `unreadable` | `k:unread`, `:synced`, `:tracked` |
| `RN`: a session with no result, a claim never added or removed, an unreadable event log, transcript or `status` answer | The check fails, counted, "not measurable: ..." | `n:blind` |
| No loopback bind; a directory `tëam dir [x]` | `s16` skips with the bind's error where `CI` is unset, and fails with the daemon's output where it is set; `s08` runs in one | `k:skip_reason` |

No broad `except` but around each check of `RN`: failed, counted, the fault's `repr`.

**5.2 Kill points and shared state.** `RN` writes, in order: the team, the three run records, the
double's checks, the story sessions, the wave session, `run.json`, the report, every record by a
rename. It never resumes: a `--dir` that holds anything is refused, and after a kill `--assert-only`
reports what is there. A signal or a passed limit ends each child by its pid; each child's
`run_attempt` ends its session's group.

**5.3 Destructive actions.** `Mirror.serve` rewrites a URL only while it is the team's
(`k:mirror_proof`). `RN` ends only its own children (`n:limit`) and removes nothing. Forced pushes
and deletions are `Outsider`'s, under `TH`'s proof.

**5.4 Text the unit reads but does not control.**
1. Git's argv: a scenario's pass rests on it, and what the reader cannot read fails. Grammar: `git`,
   pairs `-c <k>=<v>` and `-C <dir>`, then `fetch [--no-tags | --quiet | --prune | --depth=<n> |
   --unshallow]* <remote> [[+]<src>:<dst>]*`; `push [--force-with-lease=<ref>:<40 hex> | --quiet |
   -u]* <remote> <src>:<dst>`; `ls-remote [--exit-code | --heads]* <remote> [<ref>]*`. Every other
   call of `REMOTE_COMMANDS` is unread. An option the product passes and the list lacks is added at
   the build, with its row of `k:reader`. Closed.
2. A command's JSON, event lines, transcripts: parsed as JSON; D8's literals. Closed. Outside:
   nothing known.

## 6. Findings

The triage gives this key none: `D33-30` is `proof-team-3`'s (the passage). Parts met here, the
holder keeping the id: `D36-9` (`origin-refusals`): markers through the one helper, `H.marker`.
`ORCH-16` is D7's condition; `D33-24` and `WB-delivery-pr-2` leave no part. Written here: **PT-2**
(section 2). **PT-3** (M6; major) is entered by the orchestrating session at the close and built by
a round before the proofs' commit: `_NOTICE_OFF` becomes T-JOIN's sentence, with no line (`RT` 2.4
has the text and M6's test).

## 7. Tests

A scenario builds its team under `tmp_path`, ends as PT n says, clause by clause, and asserts what
it counted. **Its break** takes out of the product the refusal, lease, lock or step its first
bracketed check names (8: no push on `missing`). `U/proof_team_1_breaks.json`
(`rewrite/tools/run_breaks.py`) holds one a scenario and a tool at least; a scenario that passes on
its break is a finding. **The eight,** each with the harness calls that force its case, are the rows
of tree `T0` in `RT` 3.4.

| Test | Proves | Break |
|---|---|---|
| `k:reader` (K16) | By hand from T-REMOTE and T-PUSH: both forms of each verb; a fetch into `refs/heads/x`, one with no refspec; `pull`, `remote update`, `clone`: unread; a plain `git remote`: no call; a push with no lease, a lease of 39 hex, one on another ref; `-c`, `-C` first; `NETWORK_COMMANDS` a subset of the set | Read `+a:refs/heads/x` as tracking; drop `pull` from the set |
| `k:unread`, `:mirror`, `:mirror_proof`, `:synced`, `:tracked`, `:skip_reason` | 5.1, 5.3, each first accepted | Pass an unknown option |
| `k:overlay`, `:walk` | The overlay loads, shares `story-ready`'s files, has both stories in `W-01` and no settings file; `a/proj` and `b/proj` exist, neither its clone's `HOME`; `bad_root`; `at_once` joins two steps and names one that does not end | Drop `S-1.02` |
| `n:paths`, `:refusals`, `:blind`, `:limit`, `:overlap` | 3.5 by key, type and exit on every path, the stand-in `--claude` writing a result, its start and end files and its environment's keys; each run directory's record and the two roots (`RT` 2.2); a row a refusal; 5.1; 5.2; both story children started before either ended | Start B after A |
| `l:brackets`, `:complete`, `:not_yet` | `scenarios.CHECKS` is `PT`'s brackets and holds every check of the four tables; the scenarios with a test are the eight of `T0`, each once, while part 2's file `TT/test_proof_team_delivery.py` is absent, and 1 to 44 once it stands; 1.3's rows 3 and 4 | Drop a bracket |

The environment: the template's and Q14's three rules of `TH`; children run with `-B`; no path of a
fixed length; no test pins a count of `RN.CHECKS`.

## 8. Order of work, and what the builder returns

On `T0`: `GR`, the mirror, `W` less `to`, `scenarios.py`, `k`; the overlay; H1, R1; `RN`, `n`; s08,
s10 to s13, s16, s18, s22; `PT`'s sentences; `l`; the breaks table. Once, through the queue: the unit's line, in which
`tests/team` is named by its path (the folder lies outside `testpaths` and stays out of it), with
`--durations=0`, `tests/lint` and the four story-path files; `tools/check.py static`; `run_breaks.py`; outside the sandbox for
`s16`. No builder starts a session. Return: the template's seven items; ran and skipped counts; the
suite's time and the load average; each failing scenario (D6); each hunk; `TH`'s names as `T0` holds
them.

**The runs** are the orchestrating session's: `O7`, THE ORDER OF THE RUNS (T-R2, T-R3 for this
part). **Open questions:** none for the builder; the user's are `RESOLUTIONS.md` 4.
