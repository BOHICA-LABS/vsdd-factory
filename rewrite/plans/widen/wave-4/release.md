# Unit plan: `release` (wave 4; package G7, `vsdd release`)

Brief `SP/packages/G7.md`. Spec (`SP` = `rewrite/spec`): `SP/commands/release.md` and
`SP/records/baseline.md` (edited here); `SP/workflows/release.md`,
`SP/topics/{governed-delivery,hotfix-cycle,long-commands,digests}.md`,
`SP/tables/team-delivery-checks.toml`, D38, D41 (answers 2, 3). Base: trunk `5f43473b`. **Against
code** (the trunk; the stack's top `plan-base`, `5e0cf9a3`): `D/` as `delivery-governed` left it,
`G/{jobs,gate_wave}.py`, `S/`, `C/dispatch.py`; `BL` as `gate-release` left it (closed,
`b3ea920e`). **Against promises:** `SB` = `../wave-3/survey-build.md` 3.1, 3.2, 3.5 (being built);
`SU` = `../wave-3/survey-upkeep.md` 3.1, 3.2, D3, D6 (not cut). Paths as `../ORDER.md`; `RL`, `RF`,
`RD` = `G/release{,_files,_land}.py`; `BL` = `G/baseline.py`; `WT` = `S/worktrees.py`; `rl`,
`rf`, `rd`, `rc` = `U/test_release_{work,files,land,cmd}.py`; `RG4` = `RESOLUTIONS-gates.md`
here: what this plan cites of it is read with the plan. `C` the cycle; `T` its target branch; `IB`, `RB` = `branches.{integration,release}`; `A` the approved commit; `V`
the version; `R` the release commit; `W` the tool's branch `release-<V>`.

## 1. Scope

**1.1 Built by this unit.** `vsdd release --run <id>`, a job keyed by the cycle: 3.2's table of
eight parts, each measured from git and the closure and done at most once, the standing `release`
baseline with its row of `BL.SOURCES` among them. Local mode moves branches as local delivery
does, `pr` mode through pull requests of the host module (`D33-27`).

**1.2 Already there.** Nothing of the command. The wall table, `merge_guard.GOVERNED`, the schema
`release-result` and the loader's `[release]` name it; `BL.load` is strict for a `baseline` no
`SOURCES` row takes; `surveys.feature.baseline_of` names the newest closed cycle's `version`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub; `--repo` | `hub-run` (5) | exit 1, `the project layout is a hub: its release is not built yet`; exit 2 (`rc::refusals`) |
| The host's release page (`release.github_release`, default `true`, read in `pr` mode alone): `D/host.py` is closed and has no such call | `team-delivery` (6): REL-5 | M-HOST before anything is written, under the default too: a limit, in the spec (`rl::host_release`; row 5) |
| Flag lines of the change log; the claim; T-NOTICE's reading of `release.landed`; hand commits | `flags-lifecycle` (5), a row of `RF.SECTIONS`; `team-claims`; `team-delivery`, `hand-commits` (6) | None printed; not read |
| A survey after `T` moved; the route and checkpoint while `merge.back@C` is open | S3: REL-1; REL-7 | D2's limit (`rl::renewed`); `vsdd status` lists the decision (`rl::merge_back`) |

**1.4 Ordinary use.** Through `bin/vsdd` and a real job. No shell text is read; the corpus gains
`release-1` (row 1's command, the clerk, at the root), reported if the base blocks it.

| # | Row (the file that leads to it) | Result | Test |
|---|---|---|---|
| 1 | `workflows/release.md`: `vsdd release --run R --wait 540 --json` after `decide release approve`; local, a `standard` cycle | exit 0, `published`; `T`, `RB` and the tag at `R`, the files at `V`; the real `checkpoint release` closes the cycle | `rc::launcher` |
| 2 | With `--wait 0`, then again; again when done; after a publish command failed and was mended | pending, then the result; the same answer, no write; that command and the later parts | `rc::pending`, `rl::again`, `::publish_retry` |
| 3 | A hotfix cycle opened by `SU` 3.1, local | the tag at `R` on `hotfix/<v>`; `R` merged into `IB`; `RB` moved when it was an ancestor of `R` | `rl::hotfix` |
| 4 | Row 3 with a conflict; then a hand merge and `decide merge.back approve`, or `reject` | `awaiting_merge`, exit 0, `merge.back` open; then `published` | `rl::merge_back` |
| 5 | Rows 1 and 3 in `pr` mode, the default configuration | M-HOST; after its remedy `W` and the tag pushed, a pull request each for `RB`, `IB` and `T` merged at `R`, no target branch pushed | `rd::pr`, `::pr_hotfix` |
| 6 | The next cycle's first locked survey and green gate | `baseline_take` takes the parts at `R`, `mutation` too; not strict | `rl::baseline_next` |
| 7 | An older line's hotfix released; a hotfix cut from another release than the record's | the record left, a note; strict (`metrics.baseline_error`) | `rl::hotfix_line` |
| No | Not approved, stale, held; a run of another workflow, or ended; `T` moved; the tag elsewhere; M-HOST | exit 1, nothing moved | `rc::refusals`, `rl::refused` |

## 2. Files

**New.** `RL` (the table, `work`, the approval, the version), `RF` (version files, the change
log), `RD` (landing), `G/cmd_release.py`; `U/release_cmd_project.py`, `U/release_oracle.py`; the
four test files. About 70 KB shipped, by the stack's like files: `D/deliver.py` 37 KB,
`D/governed.py` and `D/local.py` 17 KB each.

**Extended.** `BL`, story-path code, as `gate-release` left it (its `story_gate`, `story_parts`
and reassigned `PARTS` are not touched); every changed statement, each held unedited by
`U/test_baseline_record.py::{test_bad_name,test_approved_never_replaced}`,
`U/test_baseline_green.py::test_tag_is_strict` and `U/test_story_ready.py`, which pass at the base:
- `NAMES = ("ingest", "import")` gains `"release"`.
- `SOURCES` gains a third row, last: `(lambda value: bool(value), "release")` (D8).
- In `create`, `_refuse_approved(root)` becomes `if name != "release": _refuse_approved(root)`.
- In `load`, added before `return record`: `if name == "release" and _other_line(root, cycle,
named, record): raise BaselineError("no_record", ...)`, naming both. New `_other_line`: the
cycle's `kind` is `hotfix` and `named`, its tag, is not `record.release_tag`.

`hub-gates` (5) changes other statements of `BL`, second, After this unit (`RG4` Q4).
`TH/cases/ordinary-commands.toml`: 1.4's entry. No landed test holds a closed list this unit adds
to. **Generated.** None; no schema edit (both schemas are open).

**Spec files.** `SP/commands/release.md`: 3.2's table (prepare is `commit` and `release_branch`,
publish the rest), D2 to D11, 3.3's states, 3.7; under "Team use", what is built and M-HOST's
limit. `SP/records/baseline.md`: the name `release`; D8 under "Written by"; the two sentences of
`RG4` Q8 (WR-gate-release-C1-3).

**Not touched.** `D/` (closed: only its public names are called); `S/`, `WF/`, `P/schemas/`,
`V/config.py`, the builders of `U/`.

**Test support.** `U/release_cmd_project.py`, on `SB`'s and `SU`'s
`U/survey_{build,upkeep}_project.py` and, for `pr` mode, `U/delivery_pr_fixtures.py::deliverable_pr`
with the `gh` double: `make(tmp_path, *, mode, kind, route, version_files, publish, released=())`
delivers a story, approves `release@C` at the target's head and opens a `release` run. One
project holds `pkg é/package.json` and `docs é/CHANGE LOG.md`. No fixture.

## 3. Interfaces this unit provides

**3.1 The command.** `Command(words=("release",), needs="mounted", output="release-result",
failure={})`; `--run` required. `run`: the run by `runs.run_require`, of workflow `release`; no
hub; then `jobs.attach(JobSpec(command="release", subject=C, commit="",
work="vsdd.gates.release:work", args={cycle, run, session}, error_shape=dispatch.empty_of(
"release-result"), session_id=, limit_seconds=))`, the limit `limits.gate_minutes` plus, in `pr`
mode, `delivery.ci_wait_minutes` for each landing the cycle has (2; a hotfix 3). A result of
another run is not served: attach again, as `story deliver` does. Exit 0 when `ok`, else 1.

**3.2 The parts.** `RL.PARTS`, a line a part, `("<name>", "<module>:<function>"),` between `# >>>
release parts` and `# <<< release parts`; each `fn(rel) -> Step(done, wait="", error="")`. `work` is
one loop: the first part not done does its writes; an `error` or a `wait` ends the call. Parts are
measured, never remembered (D1): a later fix adds a row. `Rel` is frozen: the job context, the
configuration, the run and the header's names.

| Part | Done when, measured | Else it |
|---|---|---|
| `commit` | `W`, else the closure's `release.commit`, names a commit that passes D3's check | D3 |
| `release_branch` | `RB` is `T`; `R` is in `RB`; a hotfix whose `RB` is no ancestor of `R` (D6) | `land(RB)` |
| `tag` | `refs/tags/<tag>^{commit}` is `R`; `pr`: also on the remote | D9 |
| `publish` | each `(place, text)` of `release.publish` is in `release.published` | D10 |
| `baseline` | `BL.read(root, "release").head` is `R`; an older line whose note is written (D8) | `BL.create(root, "release", head=R, release_tag=tag, contracts=<ids of catalogue.entries(root, "contract")>, replace=True)`; an older line: the note |
| `merge_back` | no hotfix; `R` is in `IB`; `merge.back@C` stored `rejected` | `land(IB)`; a conflict: D7 |
| `target` | `R` is in `T` | `land(T)` |
| `published` | the closure's top-level `version` and `tag` | writes them; removes the local `W` (5.3) |

**3.3 The result.** `RL.result(state, *, ok, error="", version="", tag="")` builds every path but
the first and third; keys `ok`, `error`, `state`, `version`, `tag`.

| Path | `ok`, exit | `state` | `version`; `tag` |
|---|---|---|---|
| Usage | false, 2 | the dispatcher's object: the five keys, empty | |
| Refused before a part (5.1) | false, 1 | `""` | `V` once computed; `""` |
| The job runs | true, 0 | `{ok, state: "pending", retry}` alone, the job layer's | absent |
| A part failed or could not measure | false, 1 | the last part done, or `""` | `V`; the tag once at `R` |
| Waits for `merge.back` | true, 0 | `awaiting_merge` | `V`; the tag |
| Done, now or found so | true, 0 | `published` | `V`; the tag |
| The job layer failed | false, 1 | `""`; its line in `error` | `""` |

**Errors,** both in `RF`. `ReleaseError(Exception)`, `message`; `ReleaseFileError(ReleaseError)`,
`path`, `why`; raised by `RF` and `version_of`. Nothing leaves `work` (5.1's last row); only
`Refuse` leaves `run`.

**3.4 The closure,** `closure(C, "release")`, by `closure_update`. Under `release`: `approved`,
`version`, `tag`, `commit`, `branch`, `landed` (`[{branch, commit, pr}]`, for T-NOTICE), `published`
(`[[place, text]]`), `merge_back` (`""`, `landed`, `rejected`), `notes`. Top level, written by the
last part alone: `version`, `tag`, on which `SB` 3.2's checkpoint closes the cycle.

**3.5 `RF`.** `release_files(config) -> tuple[str, ...]`; `read_version(text, entry) -> str`,
`write_version(text, entry, version) -> str`; `changelog(text, version, day, lines) -> str`;
`SECTIONS`, rows `("<name>", "<module>:<function>")`, each `fn(root, cycle) -> list[str]`, today
`stories`.

**3.6 `RD.land(rel, branch, *, title, create=False) -> Landing(state, commit, pr, error)`**; `state`
is `landed`, `conflict` or `refused`; a landing is appended to `release.landed` once. With `R` in
the head the branch is landed.

- **Local,** under `local.LOCK`. The head an ancestor of `R`: `local.move_branch(ctx, b, old, R)`;
absent with `create` (`RB` alone): `update-ref refs/heads/<b> R ""`. Else a merge in the
integration worktree, proved and set through `gatelib`'s one home of those lines (`gate-sweep`'s
context manager; `ORDER.md` 9.4), never a copy: `merge --no-ff --no-commit R`, the commit `Merge
release <V> into <b>`, `move_branch`; unmerged entries: `merge --abort`, `conflict`.
- **`pr`,** the head by `remote.fetch`. `W` is pushed again, as in D3, when the remote lacks it (a
host may delete a merged head); then the pull request of `W` into the branch (`host.find`: a
merged one is landed, an open one used, else `host.open_pull`); CI as `delivery.ci` asks, polled
each `pr.CI_POLL` to `ci_wait_minutes`; `host.merge(run, repo, n, R, "merge", title, "")`;
`mergeable` `conflicting`: `conflict`.

**3.7 Messages.** `rl::remedies` runs each remedy and sees `published` (a skill as the `vsdd` calls
its workflow makes; `decide`, `config set` on a pty, as `U/test_config_set_cmd.py::_run_bin`). M-TAG
to M-FILE and 5.1's other refusals end `; then run /vsdd-factory:release again`.
- M-APPROVE `release@<c> is <status>: vsdd decide release@<c> approve`; for `stale`, `revise` and
a `T` that is not at the approved commit, `...: run /vsdd-factory:verify`.
- M-HOST `release.github_release is true and no release page can be published yet: run vsdd
config set release.github_release false, then /vsdd-factory:release again`.
- M-TAG, M-BRANCH, M-DIRTY, M-CONFLICT, M-PUBLISH, M-FILE: the six texts, each with its remedy,
are in `RG4` section 5, moved unchanged.

**3.8 Other names.** `RL.approval(root, cycle) -> Approval(ok, commit, begun, error)` (D2);
`RL.version_of(root, config, cycle, approved) -> str`; `RL.released(root) -> list[tuple[str, str]]`,
the version and id of each closed cycle that has one, highest first.

**3.9 Changed promises.** `BL.create` and `BL.load`, for the name `release` alone. Callers by
`grep`: `gatelib._baseline_prepare`, `gate_wave` (three), `surveys.feature._baseline_record`:
unchanged for the two old names.

## 4. Interfaces this unit needs

**At the base** (each opened). `jobs.{JobSpec, attach}`; `dispatch.{Command, Refuse, Reply,
empty_of}`; `runs.run_require`; `cycles.{cycle_read, closure_read, closure_update, closures_list}`;
`decisions.{decision_read, decision_status}`; `surveys.packet.open_unit_decision`; `store.locked`;
`gitrun.git`; `WT.{detached, is_ancestor}`; `catalogue.entries`; `callers.caller`; `BL.{create, read}`; `deliver.title`; `local.{LOCK,
lock_wait, hook_git, move_branch, unmerged, sandbox_in}`; `checks.{delivery_mode, ci_required}`;
`pr.{chosen_remote_name, CI_POLL}`; `remote.{address, fetch, push}`; `host.{serves, find, read,
open_pull, checks, merge, job_run}`.

**Seams,** After, real code in the named test once cut. `SB`: `WT.target_of(root, config,
cycles.cycle_read(root, C)) -> (branch, head)` (the record, not the id), `WT.hotfix_branch(id)`;
`release@C` carries `ref` and the commit as `digest`; its 3.2's checkpoint (`rc::launcher`). `SU`:
the opening (`rl::hotfix`); its row `baseline_take`, D6 (`rl::baseline_next`);
`surveys.feature.hotfix_version`, which D4's last-number rule calls and does not retype.
`delivery-governed`: `D/`'s public names (`rd::pr`); `governed.measure`, handed here, is not
called (`RG4` Q6). `origin-verdict` promise 14: the command takes `--run`. `gate-sweep`:
`gatelib`'s home (`rd::local_merge`; `ORDER.md` 9.4). `SB`, at its correction (`ORDER.md` 9.3):
a `merge` decision that names no story, REL-7 among its readers (`rl::merge_back`).
**Same wave:** no name called, no cross test. `origin-refusals` refuses a `--run` command with
no shipped caller marker: these tests write markers only through the closed builders `RG4` Q7
names. Provided: 3.2, 3.3, 3.4 and `RF.SECTIONS`, to the units `RG4` section 3 lists.

**One home.** Read, never retyped: the story title (`deliver.title`), `local.LOCK`,
`merge_guard.HOTFIX_PREFIX` (a hotfix's `V` is `WT.hotfix_branch(id)` less it), `pr.CI_POLL`. New
shared names: those of section 3; `release` in `BL.NAMES`.

**Facts about tools,** F1 to F5 (`update-ref`, tags and their push, the TOML rewrite): `RG4`
section 5, moved unchanged.

## 5. Design decisions

- **D2. The approval.** Published (the closure's top level): the answer at once. Begun
(`release.approved` set): `release@C` stored `approved` is enough, and the release goes on from
the recorded `A`: its own commit makes the decision read `stale`. Not begun: `decision_status` is
`approved` and `T`'s head is its `digest`, which becomes `A`. Limit, in the spec: a survey between
`T`'s move and the close reads `stale` and the route names `verify`; the next approval finds the
release published, and the cycle closes.
- **D3. The release commit** is made in `WT.detached(root, A, "release-<job key>")`: the version
files, the change log, `git add --` them, `git commit -F` (`Release <V>`, nothing else) through
`local.hook_git`. The check: one parent, `A`; `git diff --name-only -z --no-renames A R` not
empty and within `RF.release_files`; each version file reads `V`. Then `update-ref
refs/heads/<W> R ""`; in `pr` mode `remote.push(ctx, root, remote, W, R)`. A `W` found is adopted
only if it passes the check. No `merge` decision is asked: the `release` decision is the person's
word (`RG4` Q6).
- **D4. The version** (question 1). A hotfix cycle: its id's. Else the base raised by the route:
`standard`, the second number (or the only one) by one, later numbers 0; `trivial`, `bugfix`,
`hotfix` and no route, the last number by one; another route: refused. The base: the highest of
`released`; with none, what the first version file holds at `A`, else `0.0.0`. A first release
(no baseline, none released) whose file holds a version above `0.0.0` takes it as it stands. A
version is 1 to 4 dotted groups of digits.
- **D5. `T` last:** its move makes the decision stale, so every part that can fail comes first.
- **D6. `RB`** moves by fast-forward or pull request; absent in local mode it is created at `R`; a
hotfix on an older line leaves it, with a note.
- **D7. `merge.back`.** On a conflict, with no decision or one settled `approved`: opened by
`open_unit_decision(root, cycle=C, kind="merge", unit="back", detail=, run=)`; the part waits.
`approve` means "try again", `reject` ends the part (question 2).
- **D8. The baseline** (`RG4` Q2). One standing record, of the highest release: the part replaces
it, though the specification is approved, unless `released` holds a version above `V` (an older
line): then it adds one line to `release.notes`. Every `baseline` no other row takes maps to it
(the version `baseline_of` writes, the tag `SU` writes). `load` serves it to a cycle that is no
hotfix, whose line every release reaches, and to a hotfix cut from its release; a hotfix on
another line is strict until it closes (a limit, in the spec). Its parts are written `none`:
`SU`'s `baseline_take` takes them at `R`, `mutation` too, and `gatelib._baseline_prepare` the
story parts at a story's base.
- **D9. The tag** is annotated (`git tag -a -m "Release <V>" <tag> R`, through `hook_git`); `<tag>`
is `release.tag_format` with `{version}` once, valid by `git check-ref-format`; in `pr` mode F4's
push. Never moved.
- **D10. Publish.** Each command in order, in `detached(root, R, ...)`, through `ctx.run`, recorded
after exit 0; a kill between the two runs it again (REL-4).
- **D11.** Pull requests merge by `merge`, so `R` stays in the branch's history. The change log's
day is the date of `release@C`'s `settled`.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result (test) |
|---|---|
| `factory.toml` invalid; the run unknown, ended, of another workflow; no cycle record | exit 2; exit 1 naming it (`rc::refusals`) |
| `release@C` absent, open, `revise`, `stale`; `T` not at `A`; the record or the closure corrupt | M-APPROVE; `ok` false with the path (`rl::refused`, `::corrupt`) |
| A version file absent at `A`, not UTF-8, unparsable, its key absent or no string, outside 5.4; `tag_format` without `{version}` or giving no ref name; the change log's path absolute or with `..` | M-FILE, before any part (`rf::faults`) |
| The tag at another commit, here or on the remote | M-TAG (`rl::tag_elsewhere`) |
| `W` fails D3's check; a commit hook changed another file | M-BRANCH; `W` not made (`rl::branch_proofs`) |
| `local.LOCK` busy; `.worktrees/_integration` not the tool's; the sandbox; `move_branch` `dirty`, or `stale` five times | `ok` false: the seconds waited; `gate-wave`'s line; git's line; M-DIRTY; `<b> keeps moving` (`rd::cannot`) |
| `pr`: no remote, or one the host module cannot serve; `HostError`; `RemoteError`; a push not `accepted`; CI failed, absent or pending at the limit; `mergeable` unknown; no merge | `ok` false with the module's line or the check's link (`rd::pr_faults`) |
| `BL.create` or `open_unit_decision` refuses; the store busy | `ok` false with the code (`rl::store_faults`) |
| No delivered story; a title with a newline, of 300 characters, with `é`; a path with a space | a heading alone; one line, cut at 120; written (`rf::odd`) |
| A part raises anything else (`work`'s one broad `except`) | `ok` false, `part <name> crashed: <repr>`; the traceback in the job log (`rl::crash`) |

**5.2 Kill points and shared state.** `rl::kill_points` raises at each gap (`RL.point`) and runs
again: one commit, one tag, one landing a branch, each publish command once.

| Part | Writes, in order | A kill leaves | The next run |
|---|---|---|---|
| `commit` | `release.approved`, `version`; the commit; `W`; the push; `release.commit` | an unreferenced commit; then `W` | makes another; adopts `W` |
| a landing | the move or merge; `release.landed` | the branch holds `R` | reads it, appends once |
| `tag`; `published` | the tag, the push; `version` and `tag`, `W` removed | a local tag; `W` | pushes; removes it |
| `publish` | a command runs; its record | it ran unrecorded | runs it again |

`baseline` is `BL.create`'s own order; `merge_back` writes the decision or a landing. The closure
is written only by `closure_update`. A landing reads, decides and moves under `local.LOCK`, and
`move_branch` moves only from the head read. Two calls are one job.

**5.3 Destructive actions** (`rl::proofs`, `rd::proofs`: each proof fails, nothing is touched). A
version file is edited only in the tool's own detached tree, and the text kept only when it parses
to the old document with the one key changed (F5). A branch moves only from the head read; a pull
request merges only at `R` (`--match-head-commit`); `W` and the tag are the only refs pushed, never
forced. `W` is removed by `update-ref -d refs/heads/<W> R` (F2), and only when `R` is in `T`.
`BL.create(replace=True)` skips the approval test for the name `release` alone, and the part
calls it only for the highest release (D8).

**5.4 Text the unit reads but does not control.** Closed.
1. **A version file** (a grant: the tool writes into a file of the product). By `key` and the
path's suffix: `.toml` or `.json` with a dotted key, read by `tomllib` or `json`; no `key`: the
whole file is the version and a newline. The value is a string. The write replaces one quoted
occurrence of the old value, the first after which the document parses equal to the old one but
for the key; none: refused. Everything else is M-FILE. Tests: `rf::grammar`; `rf::differential`:
`U/release_oracle.py`, a second writer from these sentences that sets the key in the parsed
document, against `write_version` over 300 seeded documents a form.
2. **The change log:** the section `## <V> - <day>`, a blank line, the lines, a blank line, goes
before the first line that begins `## `, else at the end; an absent file starts `# Changelog`;
with a line `## <V>` there, nothing is added. A story line is `- <title> (<id>)`, the title on
one line, control characters dropped.
3. **The host's answers:** `D/host.py`'s grammar; `ls-remote` by F4's two shapes. Outside the
grammars, one ledger entry: REL-4.

## 6. Findings

**`D33-27`** (the triage), in five parts, each with its tests in `RG4` section 4: 1 to 4 are
built here, 5 is M4's. Outcome `left-for-builder`: "Built here: 1 to 4; remainder for M4: 5 and
the release page (REL-5)". As second builder:
**`CL-R4`**, "Built here: a maintenance release raises the last number; remainder for W7: verify's
check list"; **`D33-18`**, "Built here: G7's calls, all through `D/host.py`". G7's other entries
are not this unit's.

Written here (`extra-widen-release.json`), each with its text in `RG4` section 4. **REL-1** (S3):
the approval that `release_approved` and route row 18 read. **REL-2** (S3): the highest release,
not the newest closed cycle, in `baseline_of` and `SU` D3. **REL-3** (G4a): `move_branch`'s
`dirty` text. **REL-4** (G7's open list): a publish command run twice; the version forms refused.
**REL-5** (G4a, M4): `host.release`, which ends M-HOST. **REL-6** (W7, S2a): `awaiting_merge` and
3.4's keys in the spec. **REL-7** (S3): an open `merge.back` stops neither route nor checkpoint.
In the outcome file, with no entry: `governed.measure` (`RG4` Q6); WR-gate-release-C1-3, "built".

## 7. Tests

A refusal is first run to `published` with its cause absent. No test pins the rows of `RL.PARTS`,
`RF.SECTIONS`, `BL.NAMES` or `BL.SOURCES`: each reads the table it judges.

| Test | Proves | Break |
|---|---|---|
| `rc::launcher`, `::pending`, `::refusals` | 1.4 rows 1, 2; 5.1's first row; the real survey and checkpoint | Write `version` in the first part; key the job by the run |
| `rc::paths` | 3.3: keys, types and exit on each path, against the schema | Build a refusal without `result` |
| `rl::again`, `::publish_retry`, `::kill_points` | Row 2; D10; 5.2 | Skip a part by a stored flag; record before the command runs |
| `rl::version_examples` | D4, by the seven rows worked by hand, in `RG4` section 5 | Take the newest closed cycle; raise the last number on `standard` |
| `rl::refused`, `::renewed`, `::corrupt`, `::crash`, `::remedies` | D2: fresh, begun, published; an approval after `T` moved ends `published` and the real checkpoint closes; 5.1; 3.7 | Read the computed status when begun; begin on a stale one |
| `rl::hotfix`, `::merge_back`, `::baseline_next` | Rows 3, 4, 6; D6; D7: none, open (`vsdd status` lists it; `ORDER.md` 9.3's readers), approved after a hand merge, approved and still conflicting, rejected; the real `baseline_take` takes `mutation` at `R` | Move `RB` on an older line; open the decision twice; drop the `SOURCES` row |
| `rl::hotfix_line` | Row 7; D8 by the three schedules of `RG4` Q2, worked by hand there | Write the record on an older line; drop `load`'s statement; refuse a cycle that is no hotfix |
| `rl::tag_elsewhere`, `::branch_proofs`, `::proofs`, `::host_release`, `::store_faults` | 5.1, 5.3, M-HOST | `tag -f`; adopt any `W` |
| `rf::grammar`, `::differential`, `::faults`, `::odd`, `::changelog` | 5.4; by hand: an empty log, two sections, the heading present, no story | Replace the first match unchecked |
| `rd::local_merge`, `::cannot`, `::proofs` | 3.6, local: in, ancestor, diverged, conflict, absent; a `T` moved by hand is merged, never reset | `update-ref` without the old value |
| `rd::pr`, `::pr_hotfix`, `::pr_conflict`, `::pr_faults`, `::landed`, `::pr_resume` | Row 5 on the double: no push of `T`, `IB` or `RB` in its log; a merged, an open and a closed pull request found; CI. `W` gone from the remote after the first merge is pushed again; CI pending at the limit, then the next call merges; 3.1's limit, 2 and 3 waits | Push the branch; merge without the head; one wait for a hotfix |

Environment: the template's and `../wave-3/ORDER.md` 6.4. A job is awaited with `--wait 120`;
`rd::pr` waits 60 s at most. Own runs: the four test files, `U/test_baseline_{record,green}.py`,
`U/test_delivery_local.py`, then the wave's measured set.

## 8. Order of work, and what the builder returns

**Before the builder starts,** on the trunk and passing: `delivery-governed`, `gate-release`,
`gate-sweep`, `survey-build`, `survey-upkeep`; this plan corrected for the names `SB` and `SU`
built. **Steps,**
each with its tests: (1) `RF`, the oracle; (2) `BL`'s statements, `RL`; (3) `RD`; (4) the command,
the corpus entry; (5) the spec files, `tools/check.py static`, the whole suite once, less
`tests/cross/`. `BL` is story-path code: the real story is run from the worktree before the unit
lands. **The return:** the template's seven items; item
3 names what `SB` and `SU` built otherwise; item 6: `D33-27` in five parts, `CL-R4`, `D33-18`,
REL-1 to REL-7.

**Open questions.** 1 (the user). The version: D4, with no major release and no version a person
names; another rule changes `RL.version_of` alone. 2 (the user). `merge.back`: D7's reading of
`approve` and `reject`. 3 (a probe, with P-GH of `delivery-pr`): the four host questions of
`RG4` section 7; a yes to the release call lets `team-delivery` build REL-5's part, the others
change the double and `RD`'s `pr` lines.
