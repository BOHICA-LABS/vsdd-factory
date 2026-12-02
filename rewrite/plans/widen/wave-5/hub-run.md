# Unit plan: `hub-run` (wave 5; packages G7, W12; the first of two units)

Briefs `SP/packages/{G7,W12}.md` (`SP` = `rewrite/spec`). The Hub group planned one unit in two
stages with disjoint product files; the planning close cut them apart (`O5` 9.1). **This unit** is
stage 1: the four commands, the due stages, `setup --hub`, `multi.js` with its frame's close, fix
stories that name a member. **`hub-deliver`** (`hub-deliver.md`) is stage 2: delivery, `new-fix`
and release at a hub, FJ-7, WV-7, the flag rows at a hub. Base `df1669a3`, read as code.
**Promises (P):** `HS`, `HG`, `WW`, `WV` = `../wave-4/{hub-state,hub-gates,wf-wave,wf-verify}.md`;
`SB` = `../wave-3/survey-build.md`; `O4`, `O5` = wave 4's and this wave's `ORDER.md`; `RX` =
`../wave-4/RESOLUTIONS-workflows.md`; `RH` = `RESOLUTIONS-hub.md` here: its P1, P5 (the two
functions of `GI`), P7, P8 and T2 to T7 are normative where cited, as `O5` 9 corrects them; where
`RH` says "stage 1" it means this unit, "stage 2" `hub-deliver`. Paths as `../ORDER.md`, `O5`,
`RH`; `GC`, `GI`, `RP`, `DU` = `G/{gate_contracts,gate_integration,repos,hubdue}.py`; `SC` =
`C/cmd_repos_scan.py`; `MJ`, `MS`, `MT`, `ML` = `WF/multi.js`, `TW/multi{_scenario,.test}.mjs`,
`T/lint/test_multi_workflow.py`; `c`, `p`, `u`, `s` = `U/test_hub_run_{gates,repos,due,seam}.py`;
`x::n` is `test_<n>`, `m::n` a test of `MT`.

## 1. Scope

**1.1 Built.** `vsdd gate contracts`, `gate integration`, `repos split`, `repos scan`; the due
stages of the route; `multi.js`, its tests and its frame's close; `setup --hub`; the member a fix
story names; the hub head; the hub model stated once.

**1.2 Already there.** Names only (walls, `origin.RUN_COMMANDS`, the prelude's literals, the
roster); `setup` step 4 stops.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `story deliver`, `story new-fix` and `vsdd release` at a hub; FJ-7; WV-7 with `GH.joined_release`; the flag rows at a hub | `hub-deliver` | `HS`' M8, as built; a hub's `gate release` answer keeps `metrics.repos` (`HG`) |
| The release perimeter's reviews inside `multi` (D5) | `verify.js`, not edited | - |
| An integration failure names no repository: no fix story | HR-2 (S1, G7) | `partial`, M6 (`m::integrate`) |
| A member's remote | A person (D4) | `url` is its path; M5 (`m::split`) |

**1.4 Ordinary use.** Through `bin/vsdd` on `U/hub_run_project.py`, and `MJ` in the harness. No
shell grammar changes; the corpus gains `hub-run-1` to `-5`, the clerk's five commands of 3.5.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `setup --hub`: `repos scan --list`, then `init --auto-allow core --hub <members>` (`api`, `'web=repos/web é'`); again when ready | the list, a hub of two; `hub.block`, nothing written | `p::scan`, `s::setup` |
| 2 | `/vsdd-factory:multi`, nothing due, again past the stuck limit; `stage=integrate`, `repo=api`, as text and object | survey, close, `done`; that stage; `--repo` to the survey | `m::idle`, `s::close`, `m::args` |
| 3 | `split`, `synthesize` due | members made, entries appended; the run holds the amendment, architect, then product-owner, `spec` opened | `m::split`, `p::split`, `m::synthesize`, `s::synthesize` |
| 4 | `contracts` due; `integrate` due | fails, the consumer's fix story, delivered, round 2 passes; the suite in `.worktrees/_integration`, each member at its head | `m::contracts`, `c::contracts`; `m::integrate`, `c::integration` |
| 5 | A failed `gate wave --repo api` | a fix story whose file holds `repo: api`, admitted | `c::wave_fix` |
| No | Each first accepted: 3.1's and 3.2's refused paths; a `stage` that is none; a member not cloned when a fix story is served | exit 2 or 1, 3.7's text, nothing written; the refusal line, no traceback | `c::refused`, `p::refused`, `m::bad_arg`, `c::member_missing` |

## 2. Files

**Bytes shipped:** about 180,000: `MJ` 135,000 (the stamped prelude is 124,798 at the base),
Python 45,000. None is shortened (D42).

**New.** `GC`, `GI`, `RP`, `DU`, `SC`, `G/cmd_{gate_contracts,gate_integration,repos_split}.py`,
`MJ`, `MS`, `MT`, `ML`, `U/hub_run_project.py` (to which `hub-deliver` adds `release_hub`, a named
hunk), `c`, `p`, `u`, `s`, `U/hub_run_breaks.json`.

**Extended.** `SH`: four rows of `DUE`; `hub_heads`, `head_of` (`RH` P1). `FR/multi.py`: `RH` P7.
The corpus. `P/skills/setup/SKILL.md`: its `--hub` lines and steps 4 and 7, by `RH` T2.

**Story-path statements that change;** beyond them only additions.

| File: statements | Change |
|---|---|
| `G/fixstories.py::fix_units`, `_one`, `_write_story`, `_frontmatter`: **first in the file** (`O5` 1.1, 9.2) | The keyword `repo=""`, down to the line `repo: <name>` after `kind:` when it is not empty (3.6). `_one`'s `except` gains `HubError`, imported inside |
| `GW`: the failing path's `fix_units` call (after `hub-gates`) | One argument, the site's name |

`team-handoff` is second in `G/fixstories.py`: it adds, first in `_write_story`, `if
MT.on(root): return _minted(...)` and the new `_minted`. The unit that is synced second onto the
other gives that call, `_minted`'s signature and its `_frontmatter` call the argument `repo`
(three lines, held by its `m:same_text`; `team-handoff.md` 2). Held, unchanged, by `U/test_story_ready.py` and the landed
tests of `fixstories` and `GW`: every row of the base in a single project stands.

**Landed tests edited,** each a named hunk (`RH` T2): `U/test_skills_control_support.py`,
`T/lint/test_skills_control_files.py`, `U/test_skills_control_commands.py` (after the batch
`co-skills-control-tests`), `T/lint/test_lint_xref.py`, `U/test_index_wall_markers.py` (a row
`repos` of `SKIPPED`; `team-handoff` adds other keys of that file), `U/test_hub_state_route.py`
(`r::row3`: `DUE` is no longer empty).

**Generated.** `tools/build.py`: `MJ`'s stamped region, its row of `H/workflow-scripts.toml`.

**Spec files,** under `SP/commands`: `gate-contracts.md` (3.1, D1, D2; its `--only` sentence
goes), `gate-integration.md`, `repos-split.md`, `repos-scan.md`. `SP/workflows/multi.md`: the
model once, with HS-3's sentences; 3.4's rules; `RH` P6's tree and P7; D5.
`SP/topics/multi-repo{,-state}.md`: the model's sentences go, a link stays. Others': HR-2, -3,
-5, -6. `SP/commands/release.md` is `hub-deliver`'s.

**Not touched.** `S/` but the hunks named; `D/`; `G/release*.py`, `GR`, `GH`, `TC` (`hub-deliver`'s
hunks); `WF/` but `MJ`, so `verify.js`; the prelude, `TW/{harness,universal.test}.mjs`.

**Test support.** `U/hub_run_project.py` on `HS`' `U/hub_project.py` (`api`; `web` at `repos/web
é`) and the After units' builders. The hub's own repository holds no branch or commit of a
member: git at the wrong root fails (F3).

## 3. Interfaces this unit provides

**3.1 The two gates.** `vsdd gate contracts --run <id>`, `vsdd gate integration --run <id>`: jobs,
attached as `gate_sweep.measure` does; no `--only` (D1). One builder each.

| Path | `ok`, `passed`, exit | Else |
|---|---|---|
| Usage; no hub, or the configuration invalid | the dispatcher's object, 2; false, false, 2 | M1 |
| The run unknown or ended; a member not cloned; `integration`: no command, a run with a repository | false, false, 1 | `HS`' M4; M2; M3; nothing written |
| The job runs; held; not held | the pending object, 0; true, true, 0; true, false, 1 | -; the evidence record; findings, and for contracts `fix_units` |
| 5.1; the job layer failed | false, false, 1 | the line |

- **Contracts** answers `wave-gate-data`, on `dispatch.empty_of`, so that `fix_units` cross the
  relay typed. A pair `(P, C)`: an `active` subsystem of member `C` lists in `depends_on` one of
  member `P`. `P`'s interface: `digests.digest` of its contracts not `retired`. The reference is
  `pairs["<P>.<C>"].digest` in the standing closure of workflow `contracts`. A pair is `new` (no
  reference: set now), `current`, `rebuilt` (changed, and a delivered story's `source` begins
  `integration:<C>:contracts.<P>.`: the reference moves) or `stale`: a finding, key
  `integration:<C>:contracts.<P>.<digest12>`, `high`, owner `implementer`, and, in a run with an
  open cycle, its fix story by `fixstories.fix_units(..., origin="contracts", repo=C)`. `sha`:
  SHA-1 of the hub head and the digests. `GC.pairs(root, config) -> {key: state}` writes nothing.
- **Integration** answers `gate-result`. Each member's integration tree is set to its
  integration head through `gatelib.integration_under_lock(..., repo=)`, one after another (D7);
  then the top level's `commands.integration` runs once by `ctx.run`, cwd `RH` P6's directory
  (`WT.integration_path(root, repo=<a member>).parent`), member `<name>` at `<name>/`. Exit 0
  holds; else one finding (`integration`, `devops`, `repro` the command) and `test_output`, the
  log. `sha` is `GI.head(root, config)`.
- **To `hub-deliver`** (`O5` 6.3): `GI.head(root, config) -> str` is
  `SH.head_of(SH.hub_heads(root, config))`, the one hub head (`RH` P1). `GI.passed_at(root,
  config) -> bool`: the gate's evidence holds `passed` at that head. `GI.owed(root, config) ->
  str`: `""` when `commands.integration` is unset or `passed_at` holds, else M12.

**3.2 `vsdd repos split`** (an argument: exit 2; `needs="mounted"`; `repos-split-result`), built by
`RP.split(root) -> dict`.

| Path | `ok`, exit | `repos` |
|---|---|---|
| No hub; no approved `spec` decision with `values.topology` `split` (`decisions.latest_decision`) | false, 1 | `[]`; M1, M4 |
| Each `repo` of an `active` subsystem has an entry; new names | true, 0 | the entries, nothing written; the entries, the new last |
| A name outside `VH.NAME_RE`; an occupied path; git refuses; the text not measured; `flush.lock` busy | false, 1 | the entries as they stand |

A new member: `git init -b <branches.integration> repos/<name>`, a first empty commit, the exclude
line; then one append for all, `[[repo]]` with `name`, `path`, `url` (D4), written as
`toolchain_apply` writes: under `flush.lock`, the new text parses to the old data plus these
entries, passes the loader, keeps the old text as its prefix.

**3.3 `vsdd repos scan [--list] [--count]`** (`needs="none"`; the main session): `RH` T3, the
walk, the reply `{ok, error, root, repos, unread}` and the two forms; `url` through `HS` D1's
reader; edges by 5.4.

**3.4 The due stages.** `DU.{split,synthesize,contracts,integrate}(root, config) -> bool`, the
rows of `SH.DUE` in that order. One that cannot measure answers true: its command says why.

| Stage | Due when |
|---|---|
| `split` | 3.2's decision stands and an `active` subsystem's `repo` names no entry |
| `synthesize` | a member exists, each is `SH.baselined`, one is the `repo` of no `active` subsystem |
| `contracts` | a pair is `new` or `stale` |
| `integrate` | `commands.integration` is set, a cycle is open, `GI.passed_at(root, config)` is false, and a wave among its closures has `SH.wave_closed` or the first clause of the precondition `verify_ready` holds (`SB` 3.6, row 17; its function, called): M12 is given only where this row holds |

**3.5 `multi.js`.** `/vsdd-factory:multi [stage=<name>] [repo=<name>]`; `parseArgs(args, 'rest',
['stage', 'repo'])`; a phase a stage, with Survey, Stories and Close. The opening, `end()` and
the result's keys are `wave.js`'s (`WW` 3.3; `RX` P2), with `workflow: 'multi'`, `subject: ''`,
`verdicts: []`: so u14 and u15 of `TW/universal.test.mjs` (`origin-report`) hold over `MJ`, and
its refused-survey path ends `blocked` as u15 asks (`O4` 6.1, row 4).

Steps, each clerk command with `--wait 540 --json`: `survey`, `vsdd survey multi [--repo <r>]`
(`S_SURVEY`; `config.frame.{repos,due}`); `runStories(todo)`, `todo` =
`s.units.filter(starts)`, the first call (`RX` P7); `split`, `vsdd repos split` (`S_REPOS_SPLIT`);
`synthesize-architecture`, architect, `multi-repo-synthesis`, then `synthesize-context`,
product-owner, `domain-spec`, each given the members' names and paths and the analysis,
architecture and product spec directories, the first also "Give every subsystem its `repo`.";
`contracts-r<k>`, `vsdd gate contracts --run <id>` (`S_WAVE_GATE`, for `fix_units`);
`integration-r1`, `vsdd gate integration --run <id>` (`S_GATE`); `close`, `close-2`, `vsdd
checkpoint multi --run <id> [--outcome failed]` (`S_CLOSE`).

Flow. An argument `safe()` empties, a `stage` outside 3.4, words in `rest`: `failed`, no step, M7;
`due` no list of 3.4's names: `failed`. The stages run are `due` in 3.4's order; with `stage`, that
one if due; with `repo`, `contracts` alone, the others named in the summary. A unit skipped or
not `done`: `partial`, M8, no stage. A stage's clerk `ok` false, or a step not `done`: `blocked`,
its reason. Contracts: no fix unit: `partial`, M9; else `runStories(g.fix_units)`, none delivered
(`done` with a `merged_sha`) or one skipped: `partial`, M8; then the next round, to
`RUN.limits.rounds`, then M9. Integrate: passed, M10; else `partial`, M6. Where the script's
word was `partial` or `blocked` and the checkpoint, which closes by measurement (`RH` P7),
answers `done`, the summary gains M13. No child gets a `repo` (`RX` P8); no step starts a
product, so no `--head` line is dictated (`lint::no_env`). `MS`
exports `UNIVERSAL` (`{args: {}, text: '', survey, children}`, `survey` adding a `frame` whose
`due` is `['synthesize']`) and the form `commands`.

**3.6 Fix stories that name a member** (`RH` P8; to `hub-deliver`, `team-handoff`,
`flags-lifecycle`). `fixstories.fix_units(root, *, cycle, run, origin, groups, criticality,
kind="fix", repo="")`; `repo` reaches `_frontmatter`, which writes the line `repo: <name>` after
`kind:` when it is not empty; every writer of a fix story goes through `_frontmatter`. At a hub
`admission.admit` raises `VH.HubError` (parent `Exception`) for a story that names no member
(`story_repo`, M2), an unknown one (`unknown_repo`, M6) or one not cloned (`member_missing`,
M4): `_one` catches it beside its four classes and refuses the group with its text.

**3.7 Messages.** M1 to M4, M12 and `MJ`'s M5 to M10 and M13: `RH` T4, exact; the `remedies`
tests run each remedy as typed. M11 is `hub-deliver`'s.

**Errors.** Nothing leaves `GC.work`, `GI.work`, `RP.split` or `SC`; only `Refuse` leaves a
command. **Changed promises,** the keyword's default today's: `fixstories.fix_units` gains
`repo`; a failed `gate wave --repo api` serves a fix story where `HG` left a refusal line.

## 4. Interfaces this unit needs

**At the base** (each opened):
`gatelib.integration_under_lock(root, head, *, wait, prepare=None)`; `fixstories.fix_units(root, *,
cycle, run, origin, groups, criticality, kind="fix")` and `_one`'s `except (AdmissionError,
WorktreeError, ArtifactError, StoreError)`; `decisions.{latest_decision, amendment_live}`;
`runs.run_set(..., amendment=)`; `FR.ingest.close_detail`; `FR.Row`, whose rows after `assess`
run before `checkpoint_decide`; `cycles.closure_update`; `digests.digest`;
`toolchain.toolchain_apply`; the prelude's `relay`, `step`, `runStories`.

**EARLY CUT.**

| Unit | Needed, by name | Fixed in | Code, or the name | Redone on a change |
|---|---|---|---|---|
| `hub-state` | `SH.{site, unit_site, members, head, wave_closed, baselined, DUE}`, `VH.{NAME_RE, names, is_hub, unit_subject, HubError}`, `WT`'s `repo`, `U/hub_project.py`; `survey multi`'s `config.frame`; `FR/multi.py` | `HS` 3.1 to 3.7, D7; `RH` P1. Five things not by name (`RH` section 4, item 1) are taken from the tree at the cut and named in the return | Code, on `hub-gates`' tree | 3.4's rows; `RP`'s calls; `RH` P1, P7 |
| `hub-gates` | `GH.sites(root, run, *, repo="", every=False)`, `TJ.Scope.repo`, the home's `repo=`; `GW`'s per-member run | `HG` 2, 3.1 | Code | `GI`; `GW`'s argument |
| `wf-wave` | `wave.js`'s opening and result keys, as text | `WW` 3.3 | The name | 3.5 |
| `origin-report` | u14, u15 | `O4` 6.1, row 4 | The name: they run over `MJ` once that unit is on the tree | 3.5's opening |
| `team-handoff` | Nothing: its `_minted` stands beside this unit's hunk | `team-handoff.md` 2 | - | The three lines |
| `hub-deliver` | Nothing: it takes 3.1's three functions of `GI`, 3.6 and `SH.{hub_heads, head_of}` | `hub-deliver.md` 4 | - | - |

**Earliest cut: when the builder of `hub-gates` is done, from its tree,** which holds
`hub-state`, with the batch `co-skills-control-tests` on it (`O5` 8).

**A CORRECTION OF `hub-gates.md`** (`RH` section 4, item 2; carried into that unit's launch
notes). The fix-story hunk and `GW`'s argument are this unit's (`RH` P8); meanwhile a failed
`gate wave --repo api` answers a refusal line, `HS`' M2. The `head` of `GR`'s hub path is over
every member (`RH` P1). Its 1.3's row on `metrics.repos` and `g::joined`'s release case end with
`hub-deliver` (`RH` P5).

**One home.** New shared names: section 3's; `SH.{hub_heads, head_of}`; "`<name>/` under
`.worktrees/_integration`" (`workflows/multi.md`). **To others:** `proof-drivers` (6): rows 1 to
5.

**Facts about tools.** F1 to F3, run under `mktemp -d` (a new repository's `HEAD`; the diff
prefixes; a member's commit in the hub): `RH` T5.

## 5. Design decisions

- **D1.** No `--only`: `SP/topics/gates.md` gives it to four other gates.
- **D2.** The contracts gate measures staleness, which state holds, not a client's correctness,
  for which no command key exists.
- **D4.** A member made by `split` has no remote and the tool makes none: `url` is its path,
  which another clone cannot fetch. Question 2.
- **D5.** `integrate` measures; the release perimeter is reviewed by `verify.js` alone. It has
  one loop a cycle, its measured rounds are `gate release`'s (`GR.review_rounds`), and `new-fix`
  serves a `multi` run nothing: a `review()` in `MJ` would make passes no round answers.
- **D7.** The home's lock is one for the hub, so two members' trees are not held at once: the
  hub-level run's lock keeps other runs out (M3); the suite runs under no delivery lock.
- **D8.** Where the spec is silent on a hub, `RH` P1 and P7 decide: one hub head; a `multi`
  frame that closes when no stage is due and amends for `synthesize`.

(D3 and D6 are `hub-deliver`'s.)

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A subsystem or contract file unreadable; the standing closure corrupt; a subsystem's `repo` that is no entry; a provider with no contract | not attempted, the path named; the pair in `metrics.skipped`, never `current` | `c::faults` |
| The suite cut at `limits.gate_minutes`; a tree not the tool's; the lock busy | not attempted: the job's line, the home's | `c::integration_faults` |
| A `repo` `A b`, `é`, `../x`, 41 letters | `split` refuses all, nothing made | `p::refused` |
| A manifest that does not parse, not UTF-8, over 1 MB; a link out of the tree | in `unread`, no edge; not followed | `p::scan_faults` |
| A fix story for a member that is not cloned, or for a name that is no entry | the group's refusal line with `HubError`'s text: no story admitted, no traceback | `c::member_missing` |
| A row of `SH.DUE` raises at the checkpoint; the `spec` decision unreadable in `begin` | not closed, `partial`; no amendment mark: the lock refuses the write | `s::close`, `s::synthesize` |

One broad `except` in each of `GC.work` and `GI.work`: not attempted, `<gate> crashed: <repr>`,
logged (`c::crash`).

**5.2 Kill points and shared state.** `repos split` writes, a member, init, commit, exclude
line, then the one append: a killed run leaves a repository and no entry, which the next adopts,
commits if F1 says none, and appends (`p::kill`). `gate contracts` writes fix stories, the
reference (by `closure_update`), the evidence: a story is found again by its `source`. The
amendment mark ends with its run.

**5.3 Destructive actions.** `split` deletes nothing: a path that holds something and no `.git`
directory is refused, untouched; a repository there is adopted, never re-initialised
(`p::proofs`). `set_integration` runs only through the home.

**5.4 Text the unit reads but does not control.** All closed; none is a grant. A subsystem's
`repo`: `VH.NAME_RE`. A manifest and an edge: `RH` T3's grammar; all else gives no edge, and the
person confirms the list. The suite: its exit status. A fix story's `source`: its prefix (3.1).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `AU-S2-08` | 1 one statement of the model, in `workflows/multi.md` (HS-3); 2 the override list is `config/repo.md`'s, cited; 3 the paraphrases go | `fixed` |
| `P3COV-04` | Part 5's reader: `gate integration` runs `commands.integration` | `fixed`, or "Built here: 5's reader" while a remainder is open |
| `WB-skills-control-3` (`hub-state` holds it) | The command with its `--list` reply, step 4's stop, the three tests | the outcome file: "Built here: ..." |

`P3REQ-05`'s WV-7, FJ-7, WV-7 and HS-6 are `hub-deliver`'s. Written here
(`extra-widen-hub-run.json`, each with its text in `RH` T7): HR-2, HR-3, HR-5 (its sentence on
P7, the close of the `multi` frame), HR-6.

## 7. Tests

A refusal test first shows the input accepted. No test pins a count.

| Test | Proves | Break |
|---|---|---|
| `c::paths`, `::refused`, `::remedies`, `::crash`, `::integration`, `::integration_faults` | 3.1's table, both gates, against the schemas; M1 to M3; row 4: the suite prints its cwd and each member's head; `GI.owed` by hand: no command, `""`; not passed at the head, M12; passed, `""`; a member's head moved since, M12 | The suite run at the root; `owed` empty for a moved head |
| `c::contracts`, `::pairs_examples`, `::faults`, `::wave_fix`, `::member_missing` | Row 4. By hand: no pair; `new`; `current`; a contract edited: `stale`; a story delivered whose `source` has the pair's prefix: `rebuilt`, another's not; a retired contract; two consumers. `RH` P8, by T6. With `web` not cloned, `gate contracts` and `gate wave --repo web` serve no story and answer the line with M4's text; cloned, they serve it | `new` read as stale; match the pair's key; drop the `repo` line; `HubError` out of the `except` |
| `p::split`, `::kill`, `::refused`, `::proofs`, `::remedies`, `::scan`, `::scan_faults` | 3.2 on every path; the old text a prefix; 5.2; M4 on a pty; 3.3, edges by hand: each manifest, none, a cycle | The file rewritten; a link followed |
| `u::examples`, `::route`, `::head` | 3.4 by hand, both sides of each condition, the empty hub, a fast-route cycle with no wave; `status` names `multi` with `args.stage`; `SH.head_of(SH.hub_heads(...))` is `SH.head` over every member, a member with no story counted, one not cloned a `HubError` | A condition dropped; the head over the members with a story |
| `s::commands`, `::setup`, `::close`, `::synthesize` | Each line of `node MS commands` through `bin/vsdd` on the hub: no usage error, its schema, 3.5's keys; row 1 as the skill dictates. `RH` P7, by T6 | `--stage` sent to the survey; close while a row holds; no amendment mark |
| `MT`: the `m::` tests of 1.3 and 1.4, `locked` (the lock refuses a write: `blocked`), `keys`, `walls`; `ML`: `node`, `no_env`, `reads`; `TW/universal.test.mjs` by `MS`'s profile, u14 and u15 once `origin-report` is on the tree | 3.5 on every path; M5 to M10, M13; no finding's text in a prompt; each member read is `required` in its schema | A stage not due run; a failed stage passed over |

`U/hub_run_breaks.json` holds these as `{id, file, old, new, tests, why}`. Environment: the
template's and `../wave-3/ORDER.md` 6.4; a job is awaited with `--wait 120`; a child Python gets `-B`.

## 8. Order of work, and what the builder returns

Before the start: `hub-gates` built, this plan corrected for its tree. Order, each with its
tests: `SH`, `GC`, `GI`, `fixstories` and `GW`'s argument; `RP`, `SC`; `DU`, `FR/multi.py`; the
skill; `MS`, `MJ` with `tools/build.py`, `MT`, `ML`; the corpus; the landed tests of section 2;
then the spec files and `rewrite/tools/spec_lint.py`. Measured set: `O5` 1's, with the landed
files of 2 and the files that walk `dispatch.commands()`. The unit changes story-path code and
ships a script: the real story run and a real `/vsdd-factory:multi` are the orchestrating
session's, from the worktree, before it lands. Return: the template's seven items; each hunk of
a (P) file as built, with its test; `hub-state`'s five names; the bytes of `MJ`; HR-2, -3, -5,
-6.

**Open questions.** 1 (the orchestrating session, at `hub-state`'s cut): `RH` section 4, item
1; a base whose hub-level `head` is not `RH` P1's stops the builder. 2 (the user): D4. No probe.
