# Unit plan: `hub-deliver` (wave 5; package G7 at a hub; the second of two units)

Brief `SP/packages/G7.md` (`SP` = `rewrite/spec`), with the hub halves of delivery (HS-6), of the
flag checks (FJ-7) and of the release answer (WV-7). The Hub group planned `hub-run` in two stages
with disjoint product files; the planning close cut them apart (`O5` 9.1). **This unit** is stage
2: delivery, `new-fix` and release at a hub, the `flags` check a repository, the flag rows at a
hub, the joined release answer. **`hub-run`** (`HR` = `hub-run.md`) is stage 1. Base: a join of
built trees (section 4); the plan was written against `df1669a3`. **Promises (P):** `HS`, `HG`,
`REL`, `FJ`, `WV` = `../wave-4/{hub-state,hub-gates,release,flags-jobs,wf-verify}.md`; `FS` =
`../wave-3/flags-story.md`; `FL`, `TR` = `{flags-lifecycle,team-records}.md` here; `O4`, `O5` =
wave 4's and this wave's `ORDER.md`. `RH` = `RESOLUTIONS-hub.md`: its P2 to P6, P9 to P11 and T1,
T4 to T7 are normative where cited, as `O5` 9 corrects them; where it says "stage 2" it means
this unit, and in `RH` the letters `RR` mean `FR/row_release.py`. `RREC` =
`RESOLUTIONS-records.md` (P5, L2). Paths as `../ORDER.md`, `O5`, `RH`; `LC`, `RW` =
`V/flags/lifecycle.py`, `FR/row_flags_life.py`; `GI` = `G/gate_integration.py`; `d`, `r`, `f` =
`U/test_hub_deliver_{story,release,flags}.py`; `x::n` is `test_<n>`.

## 1. Scope

**1.1 Built.** `story deliver` and `story new-fix` at a hub; `vsdd release` at a hub with its
approval (HS-6); the `flags` check a repository (FJ-7), and with it the flag lines of a
checkpoint, a packet and a pull request at a hub; the joined release answer (WV-7); the reviewed
tree of the hub-level `verify` unit.

**1.2 Already there** (on the base). `HR`'s `GI.{head, passed_at, owed}`,
`fixstories.fix_units(..., repo=)`, `SH.{hub_heads, head_of}`, `U/hub_run_project.py`; `FL`'s `LC`
and `RW` with its hunks in `D/pr.py`, `D/newfix.py` and `RF`; `TR`'s `S/decisions.py`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The release perimeter's reviews inside `multi` (`HR` D5) | `verify.js`, not edited: 3.4's answer passes its `usable()` | `X/test_wf_verify__hub_deliver.py` |
| A hotfix cycle at a hub; `release --repo` | A limit in `SP/commands/release.md`; HR-8 refuses its opening | Exit 1, `a hotfix cycle at a hub is not built in this release`; exit 2 (`r::refused`) |
| Team use at a hub | Nobody: refused (T-SWITCH; `HS`' M10), so `MT.mint` answers `off` there | - |

**1.4 Ordinary use.** Through `bin/vsdd` on `U/hub_run_project.py`. No shell grammar changes and
no corpus entry is added.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `story deliver` for a story of `api`, local and `pr`; `new-fix --verify` for a finding at `api/<file>`; `new-fix --maintain` for a due flag of `web` | merged in `api`, no ref of the hub's own repository moved; a fix story and a cleanup story carrying `repo` | `d::local`, `::pr`, `::newfix`, `::cleanup_repo` |
| 2 | `vsdd release --run R` at a hub, local and `pr`, again after a member failed | each member with a delivered story, in order, its own change log; the top level last | `r::hub`, `::hub_pr`, `::partial`, `::approval` |
| 3 | With `[flags]` on at a hub: the three gates; `checkpoint story` for a story of `api`, `checkpoint maintain` under `--repo api`, `checkpoint verify`; a pull request of `api` | `flags` measured a member; every row `ok`, no line "not measured" for a missing member; the packet a block a member; `api`'s own runbook | `f::per_repo`, `::rows_hub`, `::packet_members`, `::pr_member` |
| 4 | `gate release` under the hub-level `verify`; a `verify` finding at `api/<file>` | WV-7's keys, no `metrics.repos`; grounded; M12 until the integration gate passed | `f::joined`, `::grounded`, `::integration_first` |
| No | Each first accepted: a finding of no member; `release --repo`; a hotfix cycle; `new-fix` with a member not cloned | M11, the finding stays blocking; exit 2; exit 1; the line with `HubError`'s text, no traceback | `d::owner`, `r::refused`, `d::member_missing` |

## 2. Files

**Bytes shipped:** about 16,000, all in hunks; no new shipped file (D42).

**New.** `d`, `r`, `f`, `X/test_wf_verify__hub_deliver.py`, `U/hub_deliver_breaks.json`.

**Story-path statements that change;** beyond them only additions. Rule (D6): a function of
`D/` that runs git at the project root gains `home=None` (`None`: the root, as today), which its
git statements read; `_deliver` takes the site once and passes it down.

| File: statements | Change |
|---|---|
| `D/{deliver,local,pr,remote,governed,checks}.py`: the statements `RH` T1 lists (`local.py` after the batch `co-state`; `pr.py` after `FL`'s H2 in `body`) | `home`, `repo=`; the site's |
| `D/newfix.py::_serve` (second, after `FL`'s H3): its call of `fixstories.fix_units` and its call of `_other_writer` | Each gains `repo=_repo_of(root, record, finding)`; a `None` is not served (M11) |
| `S/decisions.py::_stale`, the `release` branch (after `TR`); `WT.unit_tree` (after `hub-state`) | `RH` P2, item 1; P6 |

In `S/decisions.py` `flags-approve` changes two cells of `KINDS` and adds a row of
`SETTLE_CHECKS`: other statements (`O5` 1.1). Held, unchanged, by `U/test_story_ready.py` and
the landed tests of `D/`, `S/decisions.py` and `WT`: every row of the base in a single project
stands.

**Extended, off the story path,** each by function.
- `GH.joined_release`, new; two statements of `GR`'s hub path (`RH` P5).
- `TC.measure` and its readers `last`, `removal`, `on` (3.3). `removal` after `FL`'s FL-6, where
  that unit made the hunk.
- `G/release.py`, `G/release_land.py`, `G/cmd_release.py` (3.2; by function at the cut); `RF`:
  the caller of a `SECTIONS` row, and `stories`.
- `LC`: the new private `_members`; the calls of `TC`, `SCK` and `ST.value` in `items`, `due`,
  `open_removals`, `packet_release`, `pull_sections`, `debt` and `cleanup`; `cleanup`'s `except`
  tuple gains `HubError`. `RW`: its two checkpoint rows pass `ctx.site` (3.5). `flags-approve`'s
  hunk of `LC` is the first statement of `_write_cleanup`: another function.
- `U/hub_run_project.py` (`HR`'s): `release_hub`, appended (`RH` P11).

**Landed tests edited,** each a named hunk, the hub case of each: `HS`' `t::deliver_refused`
(`U/test_hub_state_trees.py`); `HG`'s `g::joined`, its release case (`U/test_hub_gates.py`:
WV-7's keys and no `metrics.repos`), and `X/test_flags_jobs__hub_gates.py` (flags now measured a
member); `FJ`'s `r::hub` (`U/test_flags_jobs_r.py`); `REL`'s `rc::refusals`
(`U/test_release_cmd.py`).

**Generated.** None. **Spec files.** `SP/commands/release.md`: "At a hub" (`RH` P2 to P4, the
closure's keys, the limits), after `release`. `SP/topics/flag-lifecycle.md` (F3's page, after
`FL`): one passage, "At a hub", 3.5's sentences. `records/closure.md` is `wf-release`'s: its
bullet links to `release.md`. Others': HR-1, -4, -5, -7, -8.

**Not touched.** `G/fixstories.py`, `GW`, `SH`, `FR/multi.py`, `WF/` (`HR`'s and others'); `S/`
but the two hunks; the prelude, `TW/{harness,universal.test}.mjs`.

**Test support.** `U/hub_run_project.py` on `HS`' `U/hub_project.py` (`api`; `web` at `repos/web
é`); `FL`'s `U/flags_lifecycle_project.py`; `REL`'s `U/release_cmd_project.py`. The hub's own
repository holds no branch or commit of a member: git at the wrong root fails (`RH` T5, F3).

## 3. Interfaces this unit provides

**3.1 Delivery and fix stories at a hub.**
- `deliver.home_of(root, story) -> Site`: `SH.unit_site(root, "story", story)`, imported inside; a
  `HubError` is `checks.refused` with its text.
- `newfix._repo_of(root, record, finding) -> str | None`: `""` in a single project; the run's
  `repository`; in a hub-level run the member the first segment of `location.path` names (3.4).
  `None`: not served, M11, and it stays blocking. A `multi` run stays refused.
- `_serve` passes that value to both writers: `fixstories.fix_units(..., repo=)` and `FL`'s
  `_other_writer(root, cycle, run_id, finding, repo=)`, so a cleanup story at a hub carries the
  line `repo: <name>` (`RREC` P5) and admission takes it.

**3.2 `vsdd release --run R` at a hub** (P: `REL` 3.1 to 3.4): one job, as `RH` P2 to P4 state
it: the approval a member's (`RL.approval(root, cycle, *, repo="")`, `release.heads`, `_stale` by
the hub head `SH.head_of(SH.hub_heads(project))`); every member's refusals first; `RL.PARTS` once
a member with a delivered story, in dependency order, its closure object `release.repos.<name>`,
its last part writing `done`; the top level, the words `<name>-<version>` and `tag` likewise, in
one write after the last; the limit summed over the members. `RF.SECTIONS` rows are called
`fn(root, cycle, repo=<member>)` at a hub and as today in a single project (`RH` P9); `FL`'s
`changelog(root, cycle, *, repo="")` then prints the lines of the delivered stories whose `repo`
is that member.

**To `wf-release`** (`O5` 6.1; `RH` P4, P11). At a hub the command keeps row 11's five keys
(`ok`, `error`, `state`, `version`, `tag`); it answers `published` only once the closure holds
the top level, written after the last member; a failing member ends the call `ok` false with
`error` `<name>: <its line>` and the top level absent; `version` and `tag` are words (`RH` P3).
`U/hub_run_project.py::release_hub(tmp_path, *, broken="") -> (root, cycle)`. The cross test
`X/test_hub_deliver__wf_release.py` is `wf-release`'s.

**3.3 The `flags` check a repository** (FJ-7), in `TC.measure`: with `scope.repo` set the member
is measured: settings by `ST.value(<the root's own configuration>, key, repo)`, every `SCK` call
with `repo=`, F-USED expecting the records whose `repo` is the member and those a delivered story
of it names, its own runbook, `MEM`'s entry named `VH.unit_subject(gate, repo)`. `TC.last(project,
gate, *, repo="")`, `TC.removal(project, config, tree, *, today="", repo="")` and `TC.on(...,
repo="")`: with `repo` the member is read; at a hub with none each raises
`SCK.FlagsUnmeasured`; a single project is unchanged; a scope with none fails as built.

**3.4 The joined release answer** (WV-7): `RH` P5. `GH.joined_release(sites, results, head)`,
called at `GR`'s hub path with `GI.head(root, config)`, is `GH.joined`'s object with WV-7's keys
and no `metrics.repos`: `verify.js` reviews it unedited. A finding's `location.path` and its
key's path field gain `<name>/` (`<category>:<name>/<path>:<clause>`): the reviewed tree is `RH`
P6's. With `GI.owed(root, config)` not empty the answer is not attempted, M12.

**3.5 The flag rows at a hub** (`O5` 9.3; `RH` P10). One private reader in `LC`, `_members(root,
config, site=None) -> tuple[str, ...]`: `("",)` in a single project; `(site.name,)` in a run
that names a member; every name of `VH.names(config)` in a hub-level run. Each function below
loops over it and passes `repo=<member>` to every `TC`, `SCK` and `ST.value` call it makes.

| Function of `LC` | At a hub |
|---|---|
| `items(root, config)`, by `RW`'s row `flag_items`; `open_removals(ctx)` and `due(project, run)`, by `flag_removals` | The run's member, from `ctx.site`; in a hub-level run each member. A member that cannot be measured is one line of `problems` and of `ctx.errors`; a hub as such is no longer "not measured" |
| `packet_release(root, cycle, detail)` | For each member, the line `<name>:` and its rows over `WT.integration_path(root, repo=<name>)`; `WT.integration_path(root)` with no `repo` is not called |
| `pull_sections(root, story)` | The story's `repo`: its settings and its runbook, not the hub's |
| `cleanup(..., repo="")`, `cleanup_ready`, `debt(root)` | `repo` to `TC.removal`; a `debt` row gains `repo` at a hub; `cleanup` answers a `HubError` as its line `finding <key>: <text>` |

A single project runs every statement as `FL` built it (`FL`'s tests, unedited).

**3.6 Messages.** M11, M12's use at `GR`, M-APPROVE's text for `stale` and the hotfix refusal:
`RH` T4, exact; the `remedies` tests run each remedy as typed.

**Changed promises,** each keyword's default today's: `TC`'s readers gain `repo`, and at a hub a
call with none raises; `RF.SECTIONS` rows and `RL.approval` gain `repo`. A hub's `gate release`
answer has no `metrics.repos`; `GH.joined` stands for `gate ingest`. At a hub `_stale` reads a
`release` decision by the hub head, and `WT.unit_tree` of `verify` is `RH` P6's.

## 4. Interfaces this unit needs

**At the base** (each opened at `df1669a3`): `decisions._stale`; `ST.value(config, key,
repo="")`; `D/newfix.py::_serve`; `cycles.closure_update`; `worktrees.integration_path`.

**EARLY CUT.**

| Unit | Needed, by name | Fixed in | Code, or the name | Redone on a change |
|---|---|---|---|---|
| `hub-run` | `GI.head(root, config)`, `GI.passed_at(root, config) -> bool`, `GI.owed(root, config) -> str`; `SH.hub_heads(root, config=None) -> dict`, `SH.head_of(heads) -> str`; `fix_units(..., repo="")`; `U/hub_run_project.py` | `HR` 3.1, 3.6; `RH` P1 | Code | 3.2, 3.4; `release_hub` |
| `hub-state`, `hub-gates` (in `hub-run`'s tree) | `SH.unit_site`, `VH.{names, is_hub, unit_subject, HubError}`, `WT`'s `repo`, `ctx.site`; the `verify` close's digest; `GH.sites(root, run, *, repo="", every=False)`, `GH.joined(results, head)`, `TJ.Scope.repo`, `GR`'s hub path | `HS` 3.1 to 3.7, D7; `HG` 2, 3.1 | Code | 3.1, 3.4, 3.5 |
| `release` (in that tree) | `RL.{PARTS, work, result, released, approval}`, `Rel`, `RD.land`, `RF.SECTIONS`, the closure's keys | `REL` 3.2 to 3.8; `O4` 6.1, row 11 | Code | 3.2's hunks |
| `flags-jobs`, `flags-story` (in that tree) | `TC.{measure, last, removal, on}`; `SCK.{reads, bypasses, entries, records, FlagsUnmeasured}` | `FJ` 3.1, 3.5; `FS` 3.1 | Code | 3.3 |
| `flags-lifecycle` | 3.5's functions of `LC` and the two checkpoint rows of `RW`; H2 first in `D/pr.py::body`; H3 first in `D/newfix.py::_serve`, with `_other_writer(root, cycle, run_id, finding, repo="")` and `LC.cleanup(root, *, cycle, run, finding, repo="")`; its row of `RF.SECTIONS`, `changelog(root, cycle, *, repo="")`; FL-6 | `FL` 2, 3.3 to 3.5 | Code | 3.1, 3.5 |
| `team-records` | `S/decisions.py` as it leaves it; `_stale` untouched | `TR` 3.1 | Code | `_stale`'s hunk |
| `flags-approve` | Nothing called: the first statement of `LC._write_cleanup`, two cells of `KINDS`, a row of `SETTLE_CHECKS` | `flags-approve.md` 2 | The name: a sync keeps both | - |
| `wf-verify` | `usable()`, its scenario module's `dump` | `WV` 3.4, 3.5 | The name: the cross test skips until that module stands (`RH` T6) | the cross test |
| `wf-release` | It writes `X/test_hub_deliver__wf_release.py` on `release_hub`; row 11 is unchanged | 3.2 | - | the builder |

**Earliest cut: when the builders of `hub-run`, `flags-lifecycle` and `team-records` are
done, from a join of their built trees** (with `flags-approve`'s where its builder is done by
then), the batch `co-state` on it (`O5` 8).

**One home.** New shared names: `GH.joined_release`; `RL.approval`'s `repo`; `release.heads` and
`release.repos.<name>.done` (`commands/release.md`); `newfix._repo_of`; `deliver.home_of`;
`release_hub`. Read, never retyped: the hub head (`HR`'s `GI.head`); the members
(`VH.names`). **To others:** `proof-drivers` (6): rows 1 to 4; `team-delivery`, `hand-commits`
(6): `release.landed` at a hub is `release.repos.<name>.landed`.

**Facts about tools.** `RH` T5's F2 and F3 (the diff prefixes; a member's commit in the hub).

## 5. Design decisions

- **D3.** A hub's top-level `version` and `tag` are the members' words; `release.js` reads each
  as `safe()` words, and an answer to question 2 keeps that grammar (`RH` P3).
- **D6.** Delivery at a hub is the single project's, given the member's home; state stays at the
  hub.
- **D8.** Where the spec is silent on a hub, `RH` P2 to P6 decide: the approval binds the one
  hub head; a member's approved commit comes from the heads read with the digest.
- **D9.** Flags at a hub are the single project's functions over one member at a time: one
  reader of the members in `LC`, no second form of any line.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A finding of no member; a member with no delivered story; one member's parts fail; an `RF.SECTIONS` row that takes no `repo` | M11; not released; `ok` false, the member named, the top level absent; `part changelog crashed` | `d::owner`, `r::hub`, `r::partial` |
| The hub head not measured (a member not cloned, git fails); a member's branch moved since the approval; `release.heads` no object | `_stale` true; M-APPROVE's text, nothing written | `r::approval` |
| `new-fix` for a member that is not cloned; a cleanup story whose member is no entry | The line `finding <key>: <HubError's text>`; nothing admitted, no traceback | `d::member_missing` |
| A member whose flags cannot be measured (no integration tree, its record unreadable); a reader of `TC` called with no `repo` at a hub | That member's line, in `ctx.errors` too: never a pass; `SCK.FlagsUnmeasured` | `f::unmeasured_member`, `f::per_repo` |

No broad `except` is added.

**5.2 Kill points and shared state.** A hub release writes `release.heads`, each member's parts
(`REL` 5.2) and `done`, the top level last: the next call goes on at the first part not done
(`r::partial`). Delivery and the flag rows add no write of their own.

**5.3 Destructive actions.** None new: a member's integration tree is set only through the
home; delivery's proofs are the single project's, read in the member's home
(`d::no_git_at_hub`).

**5.4 Text the unit reads but does not control.** All closed; none is a grant. A finding's
first path segment: equality with a member's name. A story's `repo`: equality with an entry
(`HS` 5.4).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3REQ-05` (`hub-state` holds it) | WV-7's keys | the outcome file: "Built here: WV-7's keys" |
| FJ-7, WV-7, HS-6 (entered by the units that wrote them) | 3.3 with 3.5; 3.4; 3.1 and 3.2 | `fixed` |

Written here (`extra-widen-hub-deliver.json`, each with its text in `RH` T7): HR-1, HR-4, HR-5
(its sentence on P2, the staleness of a `release` decision at a hub), HR-7, HR-8.

## 7. Tests

A refusal test first shows the input accepted. No test pins a count.

| Test | Proves | Break |
|---|---|---|
| `d::local`, `::pr`, `::no_git_at_hub`, `::newfix`, `::cleanup_repo`, `::owner`, `::member_missing`, `::remedies` | Row 1: every git call's cwd is under the member; the cleanup story of a due flag of `web` holds `repo: web` after `kind:` and is admitted, in a single project it has no such line | One call at the root; `repo` not passed to `_other_writer`; `HubError` out of `cleanup`'s tuple |
| `r::hub`, `::hub_pr`, `::partial`, `::approval`, `::refused` | Row 2: two members in order, one job, each change log its own stories, again a no-op; `pr` mode on the double within the summed limit; member 2 fails: the top level absent, then mended and published; `RH` P2's cases | A member with no story released; the top level after member 1; refuse member 2 on a stale decision; one member's limit |
| `f::per_repo`, `::rows_hub`, `::packet_members`, `::pr_member`, `::unmeasured_member` | 3.3 by hand: a flag of `api` read only in `web`; a reader with no `repo` at a hub raises. 3.5 by hand, a hub where `api` has a live temporary flag and `web` none: the item written in a run of `api` and in a hub-level run, none in a run of `web`; the release packet holds `api:` and `web:` with their rows; with the hub's runbook `docs/hub.md` and `api`'s `docs/api-flags.md`, the pull request of a story of `api` names the second; a member with no integration tree gives its line and `ok` false | The hub's settings for a member; the rows called with no member; one block for the hub |
| `f::joined`, `::grounded`, `::integration_first`, `::head_tie`; `X/test_wf_verify__hub_deliver.py` | 3.4, `RH` P5 and P6, by T6. `RH` P1's five strings are one | `<name>/` before the category; the root as the tree; keep `metrics.repos`; the head over the members with a story |

`U/hub_deliver_breaks.json` holds these as `{id, file, old, new, tests, why}`, one at least for
each hunk of section 2. Environment: the template's and `../wave-3/ORDER.md` 6.4; a job is
awaited with `--wait 120`; a child Python gets `-B`.

## 8. Order of work, and what the builder returns

Before the start: section 4's cut; this plan corrected for the trees it joins. Order, each with
its tests: `D/` and `newfix`; `_stale`, `G/release*.py`, `release_hub`; `TC`, then `LC` and
`RW`; `GH`, `GR`, `WT`; the landed tests of section 2; the cross test; then the two spec files
and `rewrite/tools/spec_lint.py`. Measured set: `O5` 1's, with the landed files of 2 and `FL`'s
and `HR`'s test files. The unit changes story-path code: the real story run is made from the
worktree before it lands. Return: the template's seven items; each hunk of a (P) file and each
changed statement of `D/` as built, with its test; HR-1, -4, -5, -7, -8.

**Open questions.** 1 (the orchestrating session, at `hub-state`'s cut): `RH` section 4, item
1; a base whose `verify` close does not write `RH` P1's string as `release@C`'s digest stops the
builder. 2 (the user): D3. No probe.
