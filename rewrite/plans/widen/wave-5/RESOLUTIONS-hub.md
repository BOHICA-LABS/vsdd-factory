# Resolutions: wave 5, the Hub and scripts group

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, `ORDER.md` 9; where this file
and `ORDER.md` differ, `ORDER.md` holds). `hub-run` is two units: its stage 1 keeps the key
`hub-run`, its stage 2 is `hub-deliver` (`hub-deliver.md`); "stage 1" and "stage 2" below mean
those. `team-records` is three units: the one that meets this file in `G/fixstories.py` and in
`SP/records/closure.md` is `team-handoff`; `S/decisions.py` stays `team-records`'. `flags-lifecycle`
is two: `flags-approve` holds its hunk of `S/decisions.py`. Corrected in place: P8 (`hub-run` is
first in `G/fixstories.py`; `HubError`; `_other_writer`), P9 (what `changelog` does with `repo`),
P10 (the flag rows at a hub are `hub-deliver`'s hunk), P11 (the cross test's name). Section 3 is
superseded by `paths.txt` and `ORDER.md` 1.1 and 8. Stage 2's test files are named for its key:
where this file says `U/test_hub_run_{deliver,release,flags}.py` (`d`, `r`, `f`) or
`X/test_wf_verify__hub_run.py`, read `U/test_hub_deliver_{story,release,flags}.py` and
`X/test_wf_verify__hub_deliver.py`; its findings HR-1, -4, -5 (the sentence on P2), -7 and -8 go to
`extra-widen-hub-deliver.json`.

What was decided on `REVIEW-hub.md` and written into the two plans (`wf-release`, `hub-run`). The
plans cite this file as `RH`: section 2 holds the readings both plans share (P1 to P11, each
normative for the builder that cites it), section 3 the lines of `paths.txt` and the order, section
4 what the planning close must carry to other groups, to units of earlier waves and to the user,
section 5 the texts moved out of the plans to keep them under their size (T1 to T7 of `hub-run`,
W1 to W3 of `wf-release`), which are part of those plans. No finding is rejected and none needs a
person; "carried" names what only the close can write.
Only the two plans and this file could be written here: `hub-gates.md`, `ORDER.md`, `paths.txt`
and the plans of the Records group are corrected by the close from sections 3 and 4. Paths as
`../ORDER.md`; `SH`, `VH` = `S/hub.py`, `V/hub.py`; `WT` = `S/worktrees.py`; `FR` = `S/surveys`;
`GH`, `GI`, `GW`, `GR` = `G/{hubgate,gate_integration,gate_wave,gate_release}.py`; `RL`, `RF` =
`G/release{,_files}.py`; `TC`, `SCK` = `V/flags/{tree_checks,story_checks}.py`; `RR` =
`FR/row_release.py`; `RJ`, `MJ` = `WF/{release,multi}.js`; `HS`, `HG`, `REL`, `WV` =
`../wave-4/{hub-state,hub-gates,release,wf-verify}.md`; `SB` = `../wave-3/survey-build.md`. Both
plans are under 28,000 bytes and keep their eight sections. Planned against the trunk
`df1669a3`; what is said of a unit that is not on it is that unit's promise. Checked in the code at
that commit before deciding: `S/decisions.py::_stale`, `spec_locked`, `amendment_live`;
`S/digests.py::release_digest`; `FR/__init__.py` (`run_checkpoint`, `rows_after`);
`FR/steps.py::checkpoint_{assess,decide,answer}`; `FR/outcome.py::assess`;
`FR/ingest.py::{decision_kind,close_detail}`; `S/runs.py::run_set`; `S/cycles.py::cycle_close`;
`G/fixstories.py`; `workflow-lib/prelude.js` (`safe`, 124,798 bytes); the schemas
`release-result` and `workflow-result`; `methods/retrospective.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG5-hub-1 | fixed here; carried: `paths.txt`, `hub-state`'s cut | One rule, P1 and P2, all of it `hub-run`'s. The decision keeps its form: at a hub its `digest` is the hub head over every member (P1), which is what `HS` D7 with `SB` 3.2 already makes the `verify` close write. `_stale` measures a `release` decision at a hub by that head (a hunk of `S/decisions.py`, After `team-records`). `RL.approval` takes `repo=`: a member's approved commit comes from the heads read with the digest, kept in the closure as `release.heads`, so the second member is not refused when the first member's branch has moved. `r::approval` works the cases by hand. Carried: section 3's lines; section 4, items 1 and 2 |
| WG5-hub-2 | fixed | P3. A member's own marker is `release.repos.<name>.done` (`published` under `release` is already the list of publish commands). The top level is written once, after the last member's `done`. `r::partial` holds the top level absent after member 2 fails; the cross test holds `RR.published` `("", "")` and runs the case through `RJ` |
| WG5-hub-3 | fixed | By a grammar, not by a second key: every reader takes a release's `version` and `tag` as one or more `safe()` words (P3), which D3's default form passes and which also holds in the run that relays the command (a `released.repos` list would be empty there). `wf-release` 3.2, 3.3, 5.4 and r11; `hub-run` D3. D3 stays the user's question, with the grammar as its bound (section 4, item 9) |
| WG5-hub-4 | fixed | `wf-release` writes `X/test_hub_run__wf_release.py` (P11) on `hub-run`'s `U/hub_run_project.py::release_hub`; the hand-off is gone from its section 4; r5 takes a hub member's line as stub text |
| WG5-hub-5 | fixed | The preferred way (P5): the joined `gate release` answer holds WV-7's keys and no `metrics.repos`; `gate ingest` keeps it. `verify.js` is not edited and no round is needed. `X/test_wf_verify__hub_run.py` gives the real joined answers to `node TW/verify_scenario.mjs dump`; `g::joined`'s release case is edited. HR-1 is now only the stale sentence of `workflows/verify.md` |
| WG5-hub-6 | fixed | P5: `GH.joined(results, head)` stays as `HG` promises it; `hub-run` adds `GH.joined_release(sites, results, head)` and `GI.owed(root, config)`, and takes two statements of `GR`'s hub path, After `hub-gates` (section 3) |
| WG5-hub-7 | fixed | (a) One head, over every member (P1): `GI.head`, used by `GI.work`'s `sha`, by `DU.integrate`, by M12's check and at `GR`'s hub call site; `GI.passed_at(root, config)` takes no head from its caller. (b) `integrate` is due when a wave of the cycle is closed or the precondition `verify_ready`'s first clause holds (`hub-run` 3.4), so M12's remedy always finds the stage due; `f::integration_first` runs it on a fast-route cycle and on one in which `web` has no story |
| WG5-hub-8 | fixed | P6. (a) `gate integration` runs in `WT.integration_path(root, repo=<member>).parent`. (b) `hub-run` takes a hunk in `WT.unit_tree`: the hub-level `verify` unit's tree is `.worktrees/_integration`; `f::grounded`. The sentence for `topics/worktrees.md` is HR-7 (S1) |
| WG5-hub-9 | fixed | P7, as a measurement: the `multi` frame closes when no row of `SH.DUE` holds; a run at which nothing is due is not counted stuck; `MJ` adds M13 when its own word was `partial` or `blocked` and the checkpoint answers `done`. The hunk of `FR/multi.py` is `hub-run`'s, stage 1; `s::close` goes through the real checkpoint |
| WG5-hub-10 | fixed | In `wf-release` itself, by a row and no round of `survey-build`: `RR` registers a checkpoint row after `assess` that, in a `release` run whose release is published, drops the decision `assess` named, so `checkpoint_decide` asks the close rule (the table takes rows; `FR/steps.py` is not edited). s2's second case is a plain test through the real checkpoint; `rw::assess_row` holds the row by hand. WREL-1 becomes the spec sentence for S3. Carried: section 4, item 8 |
| WG5-hub-11 | fixed here; carried: `flags-lifecycle` | P9, in `hub-run`: rows are `fn(root, cycle, *, repo="")`; the change-log part passes `repo` at a hub only; `stories` keeps the member's. `r::hub` holds two members' change logs. Open for the close: `flags-lifecycle`'s `changelog` takes the keyword (section 4, item 3); until it does, a hub release fails loudly in the part |
| WG5-hub-12 | fixed here; carried: `ORDER.md` 1.1, `team-records` | P8: one owner for the second hunk, `hub-run` (stage 1; `gate contracts` is its first caller), with one argument of `GW`'s failing path; `c::wave_fix`. Order in `G/fixstories.py`: `team-records`, then `hub-run`. `D/newfix.py::_serve`: `flags-lifecycle`, then `hub-run`. Carried: the row of `ORDER.md` 1.1 (section 3) |
| WG5-hub-13 | fixed | The first option, which is the spec's ("Ends: ... decisions `spec` and `release`"): P7. The `multi` run holds the amendment while `synthesize` is due and its close opens `spec`; `s::synthesize` goes through the real survey, the hook runner and the checkpoint. `SH.DUE` keeps its `synthesize` row |
| WG5-hub-14 | fixed here; carried: `hub-state`'s launch notes | `hub-run` takes the five names from the tree at its cut and names them in its return; it writes no second reader of a remote url. Carried: section 4, item 1 |
| WG5-hub-15 | fixed | P4: the job's limit sums `REL` 3.1's over the members released; `r::hub_pr` on the double |
| WG5-hub-16 | fixed here; carried: `flags-lifecycle` | P10, under `hub-run`'s Changed promises. Open for the close: `flags-lifecycle`'s rows at a hub (section 4, item 4); until then a hub with flags on gets `ok` false with the line, never a pass |
| WG5-hub-17 | fixed | The keys are written once, in `commands/release.md` "At a hub" (`hub-run`; P3), and `wf-release`'s bullet of `records/closure.md` links to it. `hub-run` does not edit `closure.md`: its order is `wf-release`, then `team-records` |
| WG5-hub-18 | fixed here; carried: `paths.txt` | Section 3 lists every line with its hunk; both returns ask for them. Open for the close: writing `paths.txt` |
| WG5-hub-19 | fixed here; carried: `ORDER.md` 1.1 | `hub-run`'s return lists each changed statement of `D/` as built with the test that holds it; its table names `flags-lifecycle`'s H2 in `D/pr.py::body` as first. Carried: `D/pr.py`'s row of `ORDER.md` 1.1 |
| WG5-hub-20 | fixed | P5: `<category>:<name>/<path>:<clause>`, by hand in `f::joined` |
| WG5-hub-21 | fixed | `hub-run` 3.1: `rebuilt` matches a delivered story whose `source` begins `integration:<C>:contracts.<P>.`; by hand in `c::pairs_examples` |
| WG5-hub-22 | fixed here; carried: HR-8 (S3) | The refusal no longer names a step that cannot be run: `a hotfix cycle at a hub is not built in this release`, a limit in `commands/release.md`. Refusing where the cycle opens is HR-8 (S3). Carried: section 4, item 6 |
| WG5-hub-23 | fixed | `RR.facts` gains `failures`, the steps of the cycle's runs that did not end `done`, by workflow, through 5.4's grammar; r6, r8 and `rw::examples` hold it |
| WG5-hub-24 | fixed | `hub-run` 2 restates the bytes: the stamped prelude is 124,798 |

## 2. Readings the two plans share

**P1. The hub head.** One set, every member, and one string. `SH.hub_heads(root, config=None) ->
dict[str, str]`: for each `[[repo]]` entry its name and the head commit of its integration branch
(`SH.site(root, name).branch`, read in its directory); only `HubError`, `ConfigError` and
`GitError` leave it (a member that is not `present` is `HubError`). `SH.head_of(heads) -> str`: the
SHA-1 hex of the sorted lines `<name> <head>`, the string `SH.head(sites)` gives for those members
(`HS` 3.2). Both are additions to `SH` by `hub-run`, stage 1; where `hub-state` built a public
function that gives the map and the string, it is used and named in the return. `GI.head(root,
config)` is `SH.head_of(SH.hub_heads(root, config))`. The same string is: the `head` of a
hub-level survey (`verify`, `release`, `multi`; `HS` 3.6); `gate integration`'s `sha`; the `sha` of
the joined `gate release` answer and of its standing record (`HG` 3.1); the `digest` the `verify`
close gives `release@C` (`HS` D7 with `SB` 3.2). `f::head_tie` (stage 2) holds all five on a hub
where `web` has no story in the cycle. A difference at `GR`'s hub call site is mended there (P5's hunk); one
in `FR` stops the builder, who names it: `FR` is closed beyond P7's hunk.

**P2. The approval of a release at a hub.**
1. *The decision.* `S/decisions.py::_stale`, the `release` branch, gains a first statement
   (`hub-run`, stage 2, After `team-records`; imports inside the function): when the project's
   configuration loads and `VH.is_hub` holds, the decision is stale when `SH.head_of(
   SH.hub_heads(project))` is not its `digest`, or when that cannot be measured (`HubError`,
   `GitError`: stale, never approved). A configuration that does not load, and a single project,
   take today's statements unchanged. So the survey's `release_approved` and route row 18 read a
   hub's decision as `HS` 3.6 promises.
2. *The command.* `RL.approval(root, cycle, *, repo="") -> Approval(ok, commit, begun, error)`;
   `""` is today's. For member `m` at a hub, in this order: (a) the closure's top level is written:
   the answer at once; (b) `release.repos.<m>.approved` is set: that commit, `release@C` stored
   `approved` being enough (`REL` D2's "begun", a member); (c) `release@C` is stored `approved`
   and either *fresh*, `heads = SH.hub_heads(...)` and `SH.head_of(heads)` is the `digest`, so
   `A` is `heads[m]` and `release.heads` is written as `heads` where it differs, or *carried*,
   `release.heads` is set and `m`'s integration head is still `release.heads[m]`, so `A` is that
   commit; (d) else refused with M-APPROVE's text for `stale` (`REL` 3.7), nothing written. The
   heads and the digest come from one read, so no head is trusted that was not hashed. Limit, in
   `commands/release.md`: once a member's branch has moved the decision reads `stale`, as `REL` D2
   says of a single project, and a survey then names `verify`; the next approval finds the members
   done and goes on with the rest.
3. `r::approval`, by hand, a hub of `api` then `web`: fresh, both released in one job; a kill
   after `api` landed, the command again: `web` goes on though `decision_status` reads `stale`;
   `web`'s branch moved by a delivery and no new approval: M-APPROVE, nothing written; after a new
   `verify` and approval: `web` released from the new head; the decision stored `revise`: refused;
   `web` not cloned: `_stale` true, refused.

**P3. The release closure at a hub, and the words.** One record, the hub's `closure(C,
"release")`, written only by `closure_update`:
- `release.heads`: `{name: commit}` (P2).
- `release.repos.<name>`: `REL` 3.4's keys for that member, and `done`: `{version, tag}`, written
  by that member's last part alone, where a single project writes the top level.
- The top level `version` and `tag`: written once, in one `closure_update`, after the last
  member's `done`: each the words `<name>-<the member's value>` of the released members in release
  order, joined by one space (D3). Until then both are absent, `RR.published(root, C)` is `("",
  "")` and the `release` checkpoint does not close the cycle.
- **The words.** Every reader of a release's `version` or `tag` (`RJ`: in the survey's `released`
  and in the command's answer) takes one or more words separated by single spaces, 64 at most,
  each `safe()`; anything else prints `not shown` and is `""` in a result. A single project's
  value is one word. An answer to D3 keeps this grammar.

**P4. What `vsdd release --run R` answers at a hub.** Row 11 of `O4` 6.1 is kept: the five keys
on `REL` 3.3's paths, one job.
- The members released are those with a delivered story in the cycle, in the order story
  dependencies give (the function behind `frame.order`); a member with none is not released; no
  member at all: `ok` false, exit 1.
- Before the first member begins, `REL` 5.1's refusals before a part are measured for every
  member (P2's approval, the version files, the tag format); one that fails: `ok` false, nothing
  written.
- Then `RL.PARTS` once a member, with a `Rel` whose git root and configuration are the site's,
  whose `repo` is the member's name, whose closure object is `release.repos.<name>`, whose last
  part writes `done`, whose baseline is `VH.unit_subject("release", name)`; `RL.released` reads the
  member's own versions (`done.version` of each closed cycle).
- A member that fails ends the call: `ok` false, exit 1, `error` `<name>: <its line>`, `state` its
  last part done, `version` and `tag` the words of the members done so far (`""` with none). The
  top level is not written. Again: the members done are passed by measurement.
- All done: the top level (P3); `ok` true, `published`, the words. `awaiting_merge` does not occur:
  a hotfix cycle at a hub is refused, exit 1, `a hotfix cycle at a hub is not built in this
  release`.
- The job's limit is `REL` 3.1's, summed over the members released: `limits.gate_minutes` and, for
  each member whose view delivers by `pr`, its `ci_wait_minutes` twice.

**P5. The joined release answer and the integration gate** (WV-7).
- `GH.joined(results, head)` stays as `HG` 3.1 promises; `gate ingest` calls it and keeps
  `metrics.repos`.
- `GH.joined_release(sites, results, head) -> dict` (new, in `GH`; `results[i]` is `sites[i]`'s
  measurement): `GH.joined(results, head)` without `metrics.repos`, and with `metrics.required`,
  the union in the first member's order; `metrics.needs`, true where a member's is;
  `metrics.holdout_batches` and `metrics.holdout`, the first member's that has a batch;
  `metrics.base`, SHA-1 of the lines `<name> <base>`; `diff_patch`, one text of each member's `git
  diff --src-prefix=a/<name>/ --dst-prefix=b/<name>/ <base> <sha>`, run in its directory, `""`
  when one cannot be made; each finding's `location.path` gains `<name>/`, and its key the same
  in its path field: `<category>:<name>/<path>:<clause>`.
- `GR`'s hub path, two statements in `hub-gates`' lines (`hub-run`, stage 2, After `hub-gates`):
  before a member is measured, `GI.owed(root, config)`, whose text, when not empty, is the gate's
  not-attempted answer (with `--only baseline` too); the join is `GH.joined_release(sites, results,
  GI.head(root, config))`.
- `GI.passed_at(root, config) -> bool`: the integration gate's evidence holds `passed` at
  `GI.head(root, config)`. `GI.owed(root, config) -> str`: `""` when `commands.integration` is
  unset or `passed_at` holds, else M12.
- `verify.js` is not edited: an answer with no `metrics.repos` passes its `usable()` (`WV` 3.4).

**P6. The reviewed tree at a hub.** `<root>/.worktrees/_integration`, read as
`WT.integration_path(root, repo=<a member>).parent`, holds member `<name>`'s integration tree at
`<name>/` (`HS` 3.4). `gate integration` runs the suite there; `WT.integration_path(root)` with no
`repo` raises at a hub and is not called. `WT.unit_tree(root, "verify", "")` at a hub is that
directory (`hub-run`'s hunk in the statement `hub-state` changed, stage 2): a finding of the
hub-level `verify` unit cites `<name>/<path>`, as the joined patch prints it, and `step_results`
grounds it in the member's integration tree. Every other hub-level unit keeps the root.

**P7. The `multi` frame.** `hub-run`'s hunk of `FR/multi.py`, stage 1, void in a part that
`hub-state`'s cut carries:
- `close_rule(ctx)`: true when no row of `SH.DUE` holds, measured at the checkpoint; a row that
  raises counts as holding. Closed with no decision is `done`, not closed `partial` (the base's
  `checkpoint_answer`).
- A row `Row("checkpoint", "assess", "multi_idle", fn)` in that module's `ROWS`: in a `multi` run
  at which no row of `SH.DUE` holds, a decision of `ctx.assessed` whose `detail.reason` is
  `stuck` is dropped (`ctx.assessed["decision"] = None`); a blocked step's decision stays.
- The amendment. In the module's own `survey_begin(ctx)` (a frame module's step of that name runs
  after the built-in one, when `ctx.run_id` is set), when the `synthesize` row holds and the
  latest `spec` decision is stored `approved`: `runs.run_set(root, run, amendment=True)`, so the
  set is unlocked for this run until it ends (`decisions.amendment_live`). `decision_kind(ctx)` is `"spec"` when
  the run record's `amendment` is true, else `""`; `close_detail(ctx)` is
  `FR.ingest.close_detail(ctx)` with the summary `the specification set after the hub's synthesis
  is ready to approve`. A closed run that held the amendment therefore ends `needs_human` with
  `spec` open.

**P8. Fix stories that name a member.** `fixstories.fix_units(root, *, cycle, run, origin, groups,
criticality, kind="fix", repo="")`; `repo` reaches `_frontmatter`, which writes the line `repo:
<name>` after `kind:` when it is not empty; every writer of a fix story goes through
`_frontmatter`. The hunk is `hub-run`'s, stage 1, with one argument of `GW`'s failing path (the
site's name), After `hub-gates`. It is first in the file (the planning close: `ORDER.md` 9.2):
`team-handoff` adds, first in `_write_story`, the call of its `_minted(...)`, and the unit that is
synced second onto the other gives that call, `_minted` and its `_frontmatter` call the argument
`repo`. `_one`'s `except` gains `HubError` (`V/hub.py`; parent `Exception`), which `admit` raises
at a hub. Until `hub-run` lands, a failed `gate wave --repo api` answers a refusal line with `HS`'
M2 for the group: loud. `D/newfix.py::_serve`: `flags-lifecycle`'s H3 first, then `hub-deliver`'s
`repo=`, passed to `fixstories.fix_units` and to `_other_writer` alike; no unit of M3 touches the
file.

**P9. `RF.SECTIONS`.** Rows are `fn(root, cycle, *, repo="") -> list[str]`. The change-log part
passes `repo=<member>` at a hub and calls a row as today in a single project. `stories` at a hub
keeps the delivered stories whose `repo` is the member. `flags-lifecycle`'s `changelog(root, cycle,
*, repo="")` prints, with `repo` not empty, the lines of the delivered stories whose `repo` is
that member; it calls no reader of `TC`. A row that does not take the keyword fails the member's
part at a hub (`part changelog crashed`, `REL` 5.1). In `RF`, `flags-lifecycle`'s row line is first;
`hub-run`'s hunk is the caller and `stories`.

**P10. `TC`'s readers.** `TC.last(project, gate, *, repo="")`, `TC.removal(project, config, tree,
*, today="", repo="")`, `TC.on(..., repo="")`: with `repo` the member is read; at a hub with none
each raises `SCK.FlagsUnmeasured`; a single project is unchanged. The rows of `flags-lifecycle`
pass the run's member (`ctx.site.name`) and, in a hub-level run, each name of `VH.names(config)`
in turn, and put no `FlagsUnmeasured` of a hub into `ctx.errors`: `hub-deliver`'s named hunk of
`V/flags/lifecycle.py` and `S/surveys/row_flags_life.py` (the planning close: `ORDER.md` 9.3;
`hub-deliver.md` 3.5).

**P11. The cross test of a release at a hub.** `X/test_hub_deliver__wf_release.py` is `wf-release`'s.
It skips, naming `hub-deliver` and HS-6, until `U/hub_run_project.py` holds `release_hub` and
`dispatch.commands()` holds `("release",)`. `U/hub_run_project.py::release_hub(tmp_path, *,
broken="") -> (root, cycle)` (`hub-run`'s file; the function is added by `hub-deliver` with the release at a hub, so
that the test never meets a hub the command still refuses): a hub of `api` and `web` (at `repos/web é`), a delivered story each, `web`'s
depending on `api`'s, `release@<cycle>` approved at the hub head, caller markers as the closed
builders write them; `broken="web"` gives `web`'s view a `release.publish` command that exits 1.
The test runs the real `survey release` and `vsdd release --run <id> --wait 120 --json` and lays
both answers over `clean` (`node TW/release_scenario.mjs dump clean <file>`). Clean: `done`, M5
with each member's word, one `release` relay. Broken: `blocked`, the summary holds `web:`; the
closure's top level is absent and `RR.published(root, cycle)` is `("", "")`; a second real survey's
answer, given to `RJ`, never ends `done`.

## 3. `paths.txt` and the order

Lines to write, each a named hunk unless it says `own`. `(1)`, `(2)` are `hub-run`'s stages.

**`wf-release`, own:** `WF/release.js`; `TW/release_scenario.mjs`, `TW/release.test.mjs`;
`T/lint/test_release_workflow.py`; `S/surveys/row_release.py`; `U/test_wf_release_{rows,seam}.py`;
`U/wf_release_breaks.json`; `X/test_hub_state__wf_release.py`; `X/test_hub_run__wf_release.py`.
**Hunks:** `TH/cases/ordinary-commands.toml` (`wf-release-1` to `-5`, appended);
`SP/workflows/release.md`; `SP/records/closure.md` (one bullet after `verify.json`'s; first, before
`team-records`). Generated: its row of `H/workflow-scripts.toml`.

**`hub-run`, own:** (1) `G/{gate_contracts,gate_integration,repos,hubdue}.py`;
`G/cmd_{gate_contracts,gate_integration,repos_split}.py`; `C/cmd_repos_scan.py`; `WF/multi.js`;
`TW/multi_scenario.mjs`, `TW/multi.test.mjs`; `T/lint/test_multi_workflow.py`;
`U/hub_run_project.py`; `U/test_hub_run_{gates,repos,due,seam}.py`; `U/hub_run_breaks.json`. (2)
`U/test_hub_run_{deliver,release,flags}.py`; `X/test_wf_verify__hub_run.py`.

**`hub-run`, hunks.**

| File (owner) | Hunk | Stage; order |
|---|---|---|
| `S/hub.py` (`hub-state`) | `DUE`: four rows; `hub_heads`, `head_of` (P1) | 1; After `hub-state` |
| `S/surveys/multi.py` (`hub-state`) | P7: `close_rule`, `decision_kind`, `close_detail`, the amendment mark in `survey_begin`, the row `multi_idle` | 1; After `hub-state` |
| `G/fixstories.py` (`gate-wave`) | P8: `repo` through `fix_units`, `_one`, `_write_story`, `_frontmatter` | 1; After `team-records` |
| `G/gate_wave.py` | P8: the failing path's `fix_units` call, one argument | 1; After `hub-gates` |
| `P/skills/setup/SKILL.md`; `TH/cases/ordinary-commands.toml` | As the plan's section 2; `hub-run-1` to `-5` | 1 |
| `U/test_skills_control_support.py`, `T/lint/test_skills_control_files.py`, `U/test_skills_control_commands.py`, `T/lint/test_lint_xref.py`, `U/test_index_wall_markers.py`, `U/test_hub_state_route.py` | The named cases of the plan's section 2 | 1; `test_skills_control_commands.py` After `co-skills-control-tests` |
| `D/{deliver,remote,governed,checks}.py`; `D/local.py`; `D/pr.py`; `D/newfix.py::_serve` | The statements of the plan's table | 2; `local.py` After `co-state`; `pr.py` and `newfix.py` After `flags-lifecycle` (H2, H3) |
| `S/decisions.py` (`team-records` here) | P2: the first statement of `_stale`'s `release` branch | 2; After `team-records`; `flags-lifecycle`'s F-APPROVE changes other statements |
| `S/worktrees.py` | P6: `unit_tree`, one branch | 2; After `hub-state` |
| `G/hubgate.py`; `G/gate_release.py` (`hub-gates`' lines) | P5: `joined_release`; the hub path's two statements | 2; After `hub-gates` |
| `G/release.py`, `G/release_land.py`, `G/cmd_release.py` (`release`) | P2 to P4, by function at the cut; the hub refusal goes; the limit | 2; After `release` |
| `G/release_files.py` | P9: the caller and `stories` | 2; After `flags-lifecycle`'s row |
| `V/flags/tree_checks.py` (`flags-jobs`) | FJ-7, P10 | 2; After `flags-jobs` |
| `U/test_hub_state_trees.py`, `U/test_hub_gates.py`, `X/test_flags_jobs__hub_gates.py`, `U/test_flags_jobs_r.py`, `U/test_release_cmd.py` | The hub case of each, as the plan's section 2 names it | 2 |
| `SP/commands/{gate-contracts,gate-integration,repos-split,repos-scan,release}.md`, `SP/workflows/multi.md`, `SP/topics/multi-repo{,-state}.md` | The plan's section 2 | 1, but `release.md` 2 |

**Rows for `ORDER.md` 1.1.** `G/fixstories.py`: `team-records` (T-MINT, the first statement of
`_write_story`), then `hub-run` (P8). `D/newfix.py`: `flags-lifecycle`, then `hub-run`;
`team-records` leaves the file. `D/pr.py`: `flags-lifecycle` (H2 in `body`), then `hub-run`.
`S/decisions.py`: `team-records`, then `flags-lifecycle` and `hub-run` in other statements.
`G/release_files.py`: `flags-lifecycle`'s row, then `hub-run`. `FR/multi.py`, `WT.unit_tree`,
`SH`: `hub-run` After `hub-state`. `records/closure.md`: `wf-release`, then `team-records`.

**The order of building.**
- `wf-release` is cut now from `df1669a3` and shares no product file with `hub-run` or
  `hub-gates`; s1, s2 and its two cross tests skip until their providers are on one tree. It waits
  for no round: WREL-1 is its own row.
- `hub-gates` before `hub-run`. `hub-run` stage 1 before stage 2 (M12 calls `GI.owed`; stage 2
  adds `release_hub` to stage 1's builder file); the close may cut them as two units.
- Stage 1 After `hub-state`, `hub-gates`, `team-records` (in `G/fixstories.py`) and
  `co-skills-control-tests`. Stage 2 also After `release`, `flags-jobs`, `flags-lifecycle`,
  `team-records` (`S/decisions.py`), `co-state`.
- No round `fix-verify-hub` and no round of `survey-build` is asked for.

## 4. For the planning close

1. **`hub-state`, at its cut** (its launch notes). (a) The public names of five things `hub-run`
   calls by description: the row form of `SH.DUE` and that `frame.due` reads it; the function
   behind `frame.order`; the writer of the exclude lines; D1's reader of a member's url; the
   function behind a hub-level survey's `head`. (b) That `head` is over every member, and the
   `verify` close gives `release@C` that string as its `digest` (P1). (c) P7's parts of
   `FR/multi.py` and P6's branch of `WT.unit_tree` are `hub-run`'s hunks unless its cut carries
   them.
2. **`hub-gates.md`, corrected by `hub-run`'s section 4:** the `head` of `GR`'s hub path is P1's,
   over every member, not over `GH.sites(every=True)`; its `g::joined` release case and the row of
   its 1.3 on `metrics.repos` end with `hub-run` (P5); the fix-story hunk is `hub-run`'s (P8).
3. **Records group, `flags-lifecycle`:** `changelog(root, cycle, *, repo="")` (P9); H3 and H2
   first in `D/newfix.py::_serve` and `D/pr.py::body`.
4. **Records group, `flags-lifecycle`:** its rows at a hub, as P10 says; a hub case in
   `rel::unmeasured`.
5. **Records group, `team-records`:** first in `G/fixstories.py::_write_story` and in
   `S/decisions.py`; its `_minted(...)` passes `repo` when it is cut after `hub-run` (P8);
   `closure.md` after `wf-release`'s bullet.
6. **S3, with no unit to come** (beside REL-1): HR-8, the hotfix opening at a hub answers the
   base's M5 and queues the request, so that no hotfix cycle is built that `vsdd release` then
   refuses; HR-5, the sentences of `commands/{survey,checkpoint}.md` for P2 and P7; WREL-1 and
   WREL-2, sentences only.
7. **S1:** HR-7, `topics/worktrees.md`: P6's sentence beside `hub-state`'s.
8. **WREL-1, if the close prefers the frame's own rule** (a round of `survey-build`): `RR`'s
   second row is then the meanwhile and is removed by that round; nothing else of `wf-release`
   changes.
9. **The user.** D3 of `hub-run`: a hub's top-level `version` and `tag` are the members' words, or
   a version of the hub's own; either keeps P3's grammar. D4 of `hub-run`: a member made by `split`
   has no remote. Both were open before the review; no finding adds a question for the user.
10. **Wave 6.** `proof-drivers`: the hub through `multi`, `verify` and `release` now ends without
    a hand-made decision (WG5-hub-1, -5, -13). `team-delivery`, `hand-commits`: `release.landed`
    at a hub is `release.repos.<name>.landed` (P3).

## 5. Texts moved out of the plans

Moved to keep each plan under its size, unchanged but where a finding of section 1 is named; each
is normative for its builder as the plan's own text is. T1 to T7 are `hub-run`'s, W1 to W3
`wf-release`'s, and the abbreviations in each are its plan's.

**T1. The story-path statements of `D/`** (stage 2; the plan's section 2 holds the rule, D6, and
the other rows). `D/pr.py` is cut After `flags-lifecycle`, whose H2 in `body` is not touched;
`D/local.py` After `co-state`. The return lists each statement as built with the test that holds
it (WG5-hub-19).

| File: statements | Change |
|---|---|
| `D/deliver.py`: the configuration read of `_ran_in_pr_mode`, `_after_run`, `_story_branch`; in `_after_run`, `_under_lock`, `_adopt`, `_conflict_files`, `_cleanup`, each call that passes the project root to git, `checks`, `governed.measure` or `worktrees`, and `local.move_branch`'s | the site's; `home`, and `repo=` for `worktrees` |
| `D/local.py`: the `gitrun.git` statement of `move_branch`, `_branch_head`, `_worktree_holding`, `carries_trailer`, `trailer_commit` | `home` |
| `D/{pr,remote,governed,checks}.py`: each statement that passes the project root to `gitrun.git`, `is_ancestor`, `branch_remote`, `merge_base_of{,_commits}`, a function of `remote`, or `worktrees.detached`; the configuration read of `close_pull` and `_run_build` | `home`, `repo=`; the site's |

**T2. Landed tests edited,** each a named hunk. `U/test_skills_control_support.py`: `NOT_BUILT` is
`{}`, `SAMPLES` gains `members`. `T/lint/test_skills_control_files.py`: the test that pins `repos
scan` unregistered flips. `U/test_skills_control_commands.py` (after
`co-skills-control-tests`): `ALL_LINES`' hub line; `test_hub_scan_stops` holds exit 0.
`T/lint/test_lint_xref.py`: the design-command example patches `SL.command_names_design`.
`U/test_index_wall_markers.py`: a row `repos` of `SKIPPED`. The hub case of `HS`'
`t::deliver_refused` and `r::row3`, `HG`'s `g::joined` (its release case: WV-7's keys and no
`metrics.repos`) and `X/test_flags_jobs__hub_gates.py`, `FJ`'s `r::hub`, `REL`'s `rc::refusals`.
**The skill's hunk** (stage 1), `P/skills/setup/SKILL.md`: the `sh` line `vsdd init --auto-allow
<scope> --hub` gains ` <members>`; `vsdd init --hub <members>` is added; step 4's stop goes:
`<members>` is `--member <name>=<path>` once a confirmed repository, as listed; step 7, with
`--hub`: the scan, that line, `hub.block` shown as text to paste.

**T3. `vsdd repos scan [--list] [--count]`** (`needs="none"`; the main session). It lists each
directory to depth 3 under the start that holds a `.git` directory, and the start when it holds
one and a manifest; it enters no repository found and no `node_modules` or dot directory, and at
2,000 directories stops and says so. Reply `{ok, error, root, repos: [{name, path, url,
manifests, depends_on}], unread: [{path, why}]}`, by path; `name` is the base name in lower
case, `""` outside `VH.NAME_RE`; `url` by `HS` D1, through its reader (WG5-hub-14); edges by the
plan's 5.4. `--list`: a line a repository, the `--member` word as typed (`'web=repos/web é'`),
then the url or `no remote`; one unnamed as `# <path>: give it a name`. `--count`: the number.
Both: exit 2. None found: exit 0. **Its grammar** (the plan's 5.4; closed, no grant). A manifest:
the package name and the dependency names of `Cargo.toml`, `package.json` and `pyproject.toml` as
`tomllib` or `json` parse them, and in `go.mod` the lines `module <path>` and `require <path>
<version>`, single or in a `require (` block. An edge: one's manifest names another's package;
all else gives none, and the person confirms the list.

**T4. Messages** (the `remedies` tests run each as typed). M1 `<command>: this project is not a
hub: /vsdd-factory:setup --hub shows the block to add`. M2 `commands.integration is not set: add
integration = "<command>" under [commands] in .factory/factory.toml`. M3 `gate integration
measures every member: run /vsdd-factory:multi without repo`. M4 `repos split: no approved spec
decision chose topology=split: vsdd decide spec approve topology=split`. M11 `finding <key>:
names no member repository: a person decides`. M12 `the integration gate has not passed at
<sha12>: run /vsdd-factory:multi stage=integrate`. `MJ`'s M5 to M10 and M13 are a sentence each:
M5 ends "Give each new member a remote and write its url in its `[[repo]]` entry."; M8 and M9,
"Run /vsdd-factory:multi again."; M10 names `/vsdd-factory:verify`; M13 is "The checkpoint found
no stage left due." (WG5-hub-9). The hotfix refusal of P4 names no command and has no remedy
test (WG5-hub-22).

**T5. Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). F1 after `git
init -b develop "repos/web é"`, `git rev-parse --verify --quiet HEAD` there exits 1 until a
commit. F2 `git diff --src-prefix=a/web/ --dst-prefix=b/web/` prints `--- a/web/f.txt`. F3 `git
cat-file -e <a member's commit>` in the hub exits 1.

**T6. The tests of P5 to P8,** as the plan's section 7 names them.
- `s::close`, `s::synthesize` (P7), through the real `survey multi` and `checkpoint multi` on the
  hub: nothing due: `done`, and again past the stuck limit; a row due: `partial`; `synthesize` due
  and `spec` approved: the run record's `amendment` is true, the architect's write to a file of
  the specification set is allowed by the hook runner with the lock's real row (and blocked in a
  run in which the row is not due), and the close answers `needs_human` with `spec` open.
- `c::wave_fix` (P8): a failed `gate wave --repo api` serves a story whose file holds `repo: api`
  and that admission takes; a single project's fix story has no `repo` line.
- `f::joined`, `f::grounded`, `f::integration_first`, `X/test_wf_verify__hub_run.py` (P5, P6):
  WV-7's keys and the key form worked by hand for two members, no `metrics.repos`; a reviewer's
  finding at `api/<file>` of the hub-level `verify` unit grounds through `step_results`, one at
  `repos/api/<file>` does not; M12, then its remedy run as typed, on a fast-route cycle with no
  wave and on a cycle in which `web` has no story, after which the gate is attempted; the cross
  test gives the real joined baseline and measured answers to `node TW/verify_scenario.mjs dump
  clean <file>`: the run goes on to its reviews and never ends with `WV`'s M11. It skips, naming
  `wf-verify` and WV-7, until that scenario module stands.

**T7. The findings `hub-run` writes** (`extra-widen-hub-run.json`, each with its text). HR-1
(W7), the sentence of `workflows/verify.md` on M11 at a hub, which no gate answer meets once P5
is built. HR-2 (S1, G7), a report key for the integration suite, so that a failure can name a
repository. HR-3 (K1), `skills/setup.md` steps 4 and 7, `topics/skill-file.md` F-d. HR-4 (G4a,
G4b), `commands/story-{deliver,new-fix}.md` at a hub. HR-5 (S3),
`commands/{survey,checkpoint}.md`: P2's staleness of a `release` decision at a hub and P7's close
of the `multi` frame. HR-6 (B2, A6a), the `multi` row "integrate reviews" of
`tables/step-methods.toml`, the `## When` of `review-system` and `holdout-eval`. HR-7 (S1),
`topics/worktrees.md`: P6's sentence. HR-8 (S3), the hotfix opening at a hub answers the base's
M5 and queues the request.

**W1. The spec sentences of `wf-release`** (moved out of `wf-release.md`, whose abbreviations
these are; changed only where a finding of section 1 is named).
`SP/workflows/release.md`: (a) Arguments: its 3.1; "`repo` is refused by the survey". (b)
`survey`: "Under `config.frame` the survey also answers `released` (`version` and `tag`, empty
until the release is published; at a hub each is the members' words) and `retro`, the cycle's
facts." (WG5-hub-3). (c) `release`: 3.3's step; D1's first sentence; "`awaiting_merge`: the merge
back conflicts and the decision `merge.back` is open; the run ends for the person with no
retrospective, and is started again once it is settled. `ok` false: the run ends `blocked` with
the command's line. A run whose survey names the release published asks nothing."; "computed
from the route" gains "by [[command:release]]'s rule". (d) `retro`: for "from the cycle's step
records": "from facts the tool measures: the clerk's survey gathers them and the script writes
them into the researcher's task, since no agent may read a run record", then 3.5's six keys in
words (WG5-hub-23); "skipped with `retro=false` and when the survey names `retro` done; a step
that does not end `done` is named in the summary and the cycle still closes" (WG5-hub-10). (e)
"Where it stops": D5, M6, 1.3's limit.
`SP/records/closure.md` (S2a's; REL-6, handed by `ORDER.md` 3), one bullet after `verify.json`'s:
"`release.json` holds under `release` what `vsdd release` did, and at its top level `version` and
`tag`, written by the command's last part alone: on them the `release` checkpoint closes the
cycle. At a hub the keys under `release` are a member's, under `release.repos.<name>`, and the
top level is written once, after the last member: [[command:release]], 'At a hub'."
(WG5-hub-17). `hub-deliver` writes that section and not this file; `team-handoff`'s hunk in
`closure.md` comes after this bullet.

**W2. The messages of `release.js`.** None names a command; a remedy is the tool's text, relayed
whole. M1 "release reads retro=<true or false>, cycle=<id> and repo=<name>: <what is wrong>." M2
"The survey's answer is unusable: <why>." M3 "The release command's answer is unusable: ok is
<ok> and state is "<state>"." M4 "Release <V> waits for a person: it does not merge back into the
integration branch, and the decision merge.back is open." M5 "Release <V> is published (tag
<T>). The retrospective is <written | skipped (retro=false) | written by an earlier run | not
written: ...>." M6 "Release <V> is published, but the checkpoint answered "<status>": the cycle
is not closed. <its error>" M7 "The script stopped on an error: <e>", after "Release <V> is
published. " when it is. `<V>` and `<T>` are the words of P3, or `not shown`. **The facts'
sentence `F`** of the researcher's task (its 3.3): "Facts measured by the tool. Reviews by
perimeter: `<p>`: `<units>` units, `<passes>` passes, `<rounds>` rounds, `<converged>` converged,
`<open>` not converged, `<advisory>` advisory, `<dismissed>` dismissed and `<waived>` waived
findings; ... Spikes: `<count>` `<verdict>`, ... Decisions: `<count>` `<kind>`, ... Runs:
`<count>` `<workflow>`, ... Steps that did not end done: `<count>` `<workflow>`, ... Not
measured: `<names>`." (the steps clause: WG5-hub-23). An empty list prints `none`, an empty
verdict `open`; entries left out add "`<n>` entries of the survey's facts were unusable."; no
usable object gives "Facts: none were measured."

**W3. Facts about tools, `wf-release`.** `UT` 1 refuses `require`, `process`, `fetch` or `module`
before a `.` or `(` anywhere in `RJ`'s own part, comments included. `UT` 6 and 10 want a call
that is neither the clerk's nor a spike runner's; their stubs take only `units`, `config` and
`limits` from a profile's survey and answer the `release` relay with the schema's empty object,
`ok` true: only a state told under `config` reaches `retro` (D2). `UT` 7 wants `--outcome
failed` on the first close when that call throws. An open object passes an undeclared key
(platform item 37). `safe()` is `/^[A-Za-z0-9][A-Za-z0-9._\/-]*$/` (`prelude.js`). **Its corpus
entries,** appended to `TH/cases/ordinary-commands.toml` (clerk, `where = "root"`, each `vsdd -C
{root} ...`): `wf-release-1` to `-5`, 3.3's commands with `c-1` and `r-1`: the survey plain, and
with `--cycle c-1 --repo api`; the release; the close plain, and with `--outcome failed`. One the
base blocks is reported, not added.
