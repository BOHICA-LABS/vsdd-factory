# Seam review: wave 5, the Hub and scripts group (`wf-release`, `hub-run`)

Written 2026-12-02 for the planning close of wave 5. Read: `wf-release.md` and `hub-run.md` in
full; `../SHARED-FILES.md`; `../ORDER.md` sections 4, 6 and 8; `ORDER.md` here (1, 1.1, the
group's row of 2, 3); `../wave-4/{hub-gates,hub-state,release,flags-jobs,wf-verify,wf-wave}.md`,
`../wave-4/ORDER.md` 6.1 to 6.4 and 9.1 to 9.8, `../wave-3/survey-build.md` 3.1 to 3.6, and of
this wave `flags-lifecycle.md` and `team-records.md` where they meet these two. `paths.txt` here
is not written yet. Code read at the trunk commit `df1669a3` (cited `file:line` are at that
commit): `workflow-lib/prelude.js`, `WF/plan.js`, `S/surveys/{__init__,steps,outcome}.py`,
`S/{decisions,digests,cycles,runs,spikes,worktrees,verdicts}.py`, `G/{fixstories,treejob}.py`,
`D/newfix.py`, `C/dispatch.py`, `H/origin.py`, `V/config.py`, `V/policy/walls.toml`,
`R/step_results.py`, `grounding.py`, `TW/universal.test.mjs`, the schemas
`wave-gate-data`, `release-result`, `repos-split-result`, `methods/retrospective.md`,
`skills/setup/SKILL.md`. Paths are abbreviated as in `../ORDER.md`.

**Verdict.** Not ready to cut as planned. One blocker: no plan says how a release is approved at
a hub, so `hub-run` cannot build `vsdd release` there from its plan, and `release.js` cannot
reach it. Twelve majors. Most of them are about how the hub's release and integration gates
meet the hub's state, and about two files shared with the Records group. `wf-release` builds
alone, as planned, once WG5-hub-10 has an owner. The two units share no product file and can
be built at the same time.

## Findings

### WG5-hub-1 (blocker): the approval of a release at a hub is planned by no unit

Plans: `hub-run`, `wf-release`.

A `release` decision binds one `ref` and its commit. The verify close writes "decision `release`
(`ref`, the commit as digest)" (`survey-build` 3.2). `decisions._stale` measures it by
`digests.release_digest(project, ref)`, which runs one `git rev-parse` in the project root's own
repository (`S/decisions.py:306-316`, `S/digests.py:33-58`). At a hub that repository holds no
branch or commit of a member (`hub-gates` F3), and the hub-level head is `SH.head`, a SHA-1 of
lines and not a commit (`hub-state` 3.2, 3.6). `RL.approval` (release D2) accepts a release that
has not begun when "`T`'s head is its digest, which becomes `A`", and `A` is the one parent of the
release commit and the base of the check that only release files changed (D3). At a hub there are
N targets and N approved commits. `hub-run` 3.6 runs `RL.PARTS` once a member "with a `Rel` whose
git root and configuration are the site's", and says nothing of `A`, of the decision's digest, or
of D2's "begun" test.

What follows:
- (a) `r::hub` cannot pass unless the builder invents an approval rule.
- (b) Whatever the verify close writes at a hub, the survey's `release_approved` (M10) measures
  it in the hub's own repository.
- (c) Once the first member's `target` part has moved its branch, D2's "begun" test reads
  `release.approved`. At a hub that key is `release.repos.<first>.approved`, so the second member
  is "not begun" and is measured against a decision that may now read `stale`.

Resolution: fix one rule now and give each part an owner. For example:
- The verify close at a hub stores the members' integration heads in the decision
  (`heads: {name: commit}`), with `digest` = `SH.head` over them. This is a hunk of
  `survey-build`'s `FR/verify.py` with `hub-state`'s.
- `_stale` for a `release` decision at a hub recomputes that `SH.head` instead of calling
  `release_digest`. This is a hunk of `S/decisions.py`, which is `team-records`' file this wave,
  so it comes After `team-records`.
- `RL.approval` at a hub counts the release as begun once any `release.repos.<name>.approved` is
  set, and a member's `A` is `heads[name]`. This is `hub-run`'s hunk.

Until the close rules, stage 2's release at a hub cannot be cut. Stage 1 can.

### WG5-hub-2 (major): a partial hub release must not write the closure's top level, or the cycle closes with a member unreleased

Plans: `hub-run`, `wf-release`.

`release`'s last part, `published`, is "done when the closure's top-level `version` and `tag`" are
there, and it writes them (release 3.2, 3.4). `hub-run` 3.6 redirects "the closure object" to
`release.repos.<name>` and writes the top level "after the last" member. It does not say where a
member's own `published` marker lives: if it means `release.repos.<name>.{version, tag}`, those
are the keys the `commit` part writes first. Nor does any test hold the top level empty while a
later member has failed (`r::partial` checks only that "earlier members [are] still published").

If the top level is written once a member has finished, the next `/vsdd-factory:release` goes
wrong with no failure anywhere:
1. `RR.published` reads it as published (`wf-release` 3.5).
2. `release.js` skips the command (D2).
3. The `release` checkpoint closes the cycle (`survey-build` 3.2) with member 2 unreleased.

Resolution:
- Name the per-member marker, distinct from the keys `commit` writes (for example
  `release.repos.<name>.published: {version, tag}`).
- Write the top level only in the last member's `published` part.
- `r::partial` asserts that the top level is empty and that `row_release.published(root, C)` is
  `("", "")` after member 2 fails.
- The cross test of WG5-hub-4 runs the same case through `release.js`.

### WG5-hub-3 (major): the hub's top-level version and tag do not pass `release.js`'s grammar

Plans: `hub-run` D3, `wf-release` 3.2, 3.3, 5.4.

At a hub, `hub-run` writes the top-level `version` and `tag` as "the words `<name>-<version>` in
release order", and says "no reader parses them". `release.js` does read them: the result's
`version` and `tag` are `""` when not `safe()`, and the task and the messages print `not shown`.
`safe()` is `/^[A-Za-z0-9][A-Za-z0-9._\/-]*$/` (`prelude.js:3915`), which a space fails. So every
hub release returns `version: ""` and `tag: ""`, M5 reads "Release not shown is published (tag not
shown)", and the retrospective is told "released as `not shown`". D3 is still the user's
question (hub-run question 4).

Resolution: fix the seam now, whatever the user answers.
- `RR` answers `config.frame.released.repos = [{name, version, tag}]` from `release.repos.<name>`
  (empty in a single project).
- `release.js` shows each entry through `safe()` in M5 and in `T`, and keeps `version`/`tag` of
  the result as the top-level strings when `safe()` takes them.
- A test of `RJ` with the hub form (r4 or a new r11), and the same answers in the cross test of
  WG5-hub-4.

Alternatively `hub-run` writes the top level in a form `safe()` takes. That is the user's D3.

### WG5-hub-4 (major): the cross test of `vsdd release` at a hub as `release.js` reads it has no writer

Plans: `wf-release` (needs_same_wave), `hub-run`.

`wf-release` gives `hub-run` "its test of `vsdd release` at a hub [, which] gives each real
answer to `node SC dump clean <file>`". `hub-run`'s plan has no such test. `r::hub` tests the
command alone, and the only cross test it writes is `X/test_wf_verify__hub_run.py`. By
`../ORDER.md` 6 the consumer writes `X/test_<provider>__<consumer>.py`, and here the consumer is
`wf-release`.

Resolution: `wf-release` writes `X/test_hub_run__wf_release.py`.
- It skips, naming `hub-run` and HS-6, until `U/hub_run_project.py` and a `vsdd release` that
  answers at a hub are on the tree.
- Then, at a hub of two members, it runs the real `vsdd release --run R` and the real `survey
  release`, and gives both answers to `node TW/release_scenario.mjs dump clean <file>`.
- A clean release: `done`, M5 naming each member (WG5-hub-3), one release relay.
- A member 2 that fails: `blocked` with the member named, and `released` empty (WG5-hub-2).

Drop the hand-off from `wf-release`'s needs_same_wave. Also, `r5`'s "hub's text" is
`release`'s meanwhile refusal, which `hub-run` removes. `r5` takes it as stub text, never as a
constant read from `G/cmd_release.py`.

### WG5-hub-5 (major): `verify` at a hub stays `blocked`, and HR-1 asks a change of a closed file with no owner

Plans: `hub-run` (1.3, HR-1, question 2); `wf-release` at a hub.

`verify.js`'s `usable()` ends `blocked` with M11 on any gate answer that holds `metrics.repos`
(`wf-verify` 3.4, v9). `hub-run` keeps it ("the joined release answer gains keys;
`metrics.repos` stays") and asks for a light round on `WF/verify.js`. Every shipped script but
`ingest.js` is closed to this wave (`ORDER.md` 1, the fence), and no unit, round or order is
named for it. Until it lands, no hub opens `release@C`, `release.js` never runs at a hub except
on a decision made by hand, and `X/test_wf_verify__hub_run.py` pins the failure.

Resolution, preferred: `hub-run` leaves `metrics.repos` out of the joined `gate release` answer
once WV-7's keys are in it, and keeps it for `gate ingest`.
- `verify.js` then needs no edit.
- `X/test_wf_verify__hub_run.py` asserts that the real joined answer passes `usable()` through
  `node verify_scenario.mjs dump`.
- `g::joined`'s release case moves with it (`hub-run` already edits `U/test_hub_gates.py`).

Otherwise the close names the round (`fix-verify-hub`, one statement of `usable()`), After
`hub-run` stage 2 and before `proof-drivers`.

### WG5-hub-6 (major): `GH.joined(results, head)` cannot compute WV-7's keys or M12 as promised

Plans: `hub-run` 3.8; `hub-gates` 3.1 (same group, planned).

`hub-run` puts WV-7's keys and M12 inside `GH.joined`. They need things the promised signature
does not carry:
- each member's git directory, base and sha, for `git diff --src-prefix=a/<name>/ ...`;
- `root` and the top level's `commands.integration`, for M12;
- `GI.passed_at(root, head)`, also for M12;
- the gate's name, because `gate ingest` shares the function.

`hub-run`'s "Changed promises" names no new signature.

Resolution: state the change, for example `GH.joined(results, head, *, gate="", root=None,
sites=())` with `results` paired to their sites and defaults that keep `hub-gates`' behaviour.
Alternatively, a separate `GH.joined_release(root, config, sites, results, head)` called from
`GR`'s hub path. Either way, the call site in `GR` is a hunk in `hub-gates`' lines, sanctioned
to `hub-run` in `paths.txt`, After `hub-gates`.

### WG5-hub-7 (major): the integration pass that `gate release` waits for can be unreachable, and M12's remedy can do nothing

Plan: `hub-run` 3.1, 3.4, 3.8, M12.

1. The two heads differ. `gate integration`'s `sha` is `SH.head` over every `present` member.
   `gate release`'s joined `head` is `SH.head` over `GH.sites(..., every=True)`, which are the
   members with a story in the cycle (`hub-gates` 3.1). In a cycle where one member has no
   story the two never match, so `GI.passed_at(root, head)` stays false and `verify` gets M12
   for good.
2. `integrate` is due only when "a wave among [the cycle's] closures has `SH.wave_closed`".
   A cycle on a route with no waves (`trivial`, `bugfix`: `survey-build` row 17's second clause)
   reaches `verify` with no wave closure. `gate release` then answers M12, "run
   /vsdd-factory:multi stage=integrate", and `multi` runs a named stage only "if due": the
   remedy does nothing (UNIT-TEMPLATE K13).

Resolution:
- One function for the integration head, for example `GI.head(root, config)`, used by
  `GI.work`'s `sha`, by `DU.integrate` and by M12's check.
- `integrate` is due exactly when M12 would hold: `commands.integration` set, a cycle open, the
  cycle's waves closed or, with no waves, each admitted story delivered or descoped, and
  `passed_at` false.
- `f::integration_first` runs M12's remedy on a fast-route cycle and on a cycle in which `web`
  has no story.

### WG5-hub-8 (major): the reviewed tree at a hub clashes with `hub-state`'s worktree promise

Plans: `hub-run` 3.1, 3.8 and the convention "`<name>/` under `.worktrees/_integration`";
`hub-state` 3.4 (wave 4).

1. `GI` runs the suite with "cwd `WT.integration_path(root)`". Once `hub-state` is on the
   tree, `integration_path` with no `repo` passes through `_git_root`, which raises
   `WorktreeError("hub")` at a hub (`hub-state` 3.4; `../wave-4/ORDER.md` 9.4, item 5).
   `.worktrees/_integration` at a hub is a plain directory that holds the members' trees.
2. `R/step_results.py` grounds every reviewer finding in `WT.unit_tree(project, workflow,
   subject)` (`R/step_results.py:109,235`). `worktrees.unit_tree` is documented as "the tree a
   unit's finding paths are relative to" (`S/worktrees.py:368-371`). `hub-state` makes the tree
   of a hub-level unit, `verify` among them, the hub root, where a member lives at its `path`
   (`repos/api`, `repos/web é`), not at `<name>/`.
   - A `verify` reviewer's finding at `api/src/x.py`, which is the path the joined patch shows,
     fails grounding, and the step is blocked.
   - This shows only once `hub-state`, `hub-run`, `wf-verify` and `step-results` meet.

Resolution:
- For 1: `GI` names the directory itself, for example `WT.integration_path(root,
  repo=<first member>).parent`, or `root / ".worktrees" / "_integration"` read from
  `classify_worktree`.
- For 2: one tree. A sanctioned hunk in `S/worktrees.py::unit_tree` (`hub-state`'s file) makes
  a hub-level `verify` unit's tree `.worktrees/_integration` at a hub, with a test that grounds
  `api/<file>` through `step_results`. The alternative, grounding in the root by the member's
  path, grounds in each member's main checkout, which is the wrong commit.
- `hub-run`'s convention sentence goes beside `hub-state`'s in `topics/worktrees.md`.

### WG5-hub-9 (major): `checkpoint multi` decides `multi.js`'s status, and its close rule is unspecified

Plans: `hub-run` 3.5; `hub-state` 3.6 (wave 4).

`multi.js` takes `wave.js`'s `end()`, where the checkpoint's word is the run's (`wf-wave` D5;
`WF/plan.js`, `out.status = c.status`). The base `steps.checkpoint_answer` answers `done` only
when the frame's close rule closed, and `partial` otherwise (`S/surveys/steps.py:555-571`). For
`multi`, `hub-state` says only "its checkpoint closes no unit and returns `next`".
- If the rule never closes, every `multi` run ends `partial`: row 2's `done` (`m::idle`) holds
  only on the stub.
- If it always closes, a run whose contracts gate still fails reports `done`, which is a silent
  pass. `wave.js`'s M2 guards only the other direction.

Resolution: fix the rule now, as a measurement. For example: closed when no row of `SH.DUE`
holds after the run, else `partial`. Owner: `hub-state`'s `FR/multi.py` at its cut, or a
sanctioned hunk for `hub-run`. `multi.js` says so when its word was `partial` or `blocked` and
the checkpoint answers `done`. A test through the real `checkpoint multi` (extend `s::commands`).

### WG5-hub-10 (major): WREL-1 — `wf-release`'s ordinary-use row 5 fails in the real tool, and no one owns the fix

Plans: `wf-release` 1.4 row 5, D4, r7, s2; `survey-build` (wave 3, in fix rounds).

`steps.checkpoint_decide` opens the decision that `outcome.assess` names, and returns before it
asks the frame's close rule (`S/surveys/steps.py:390-405`). `assess` names one for any blocking
record of the run (`S/surveys/outcome.py:33-49`), and a `blocked` decision when the run added
no stage and the count of such runs reaches the stuck limit (`:57-73`).
- A `retro` step that is not `done` (row 5, r7) therefore leaves a published cycle unclosed: the
  status is `blocked`, M6.
- Runs with `retro=false`, or with `retro` done earlier, add no stage, so they count toward
  `stuck` and do the same.
- The next survey refuses with M10 (REL-1), which costs a new `verify`.
- D4 ("the retrospective never holds the release") is not met. r7 passes on a stub, and s2's
  second case is only "reported by name if it fails". WREL-1 is written as S3 "with no unit to
  come".

Resolution: give WREL-1 an owner before `wf-release` lands, as a light round of
`survey-build`. Either the `release` frame asks its close rule first when the closure holds
top-level `version` and `tag`, or its `assess` leaves out the `retro` record and the stuck count.
Until then:
- s2's second case is `xfail(strict=True)` and names WREL-1, as `../wave-4/ORDER.md` 9.3 does;
- row 5's "Must" says what does happen: `blocked`, M6, a decision for the person.

### WG5-hub-11 (major): at a hub each member's change log lists every member's stories, and the row signature cannot be scoped

Plans: `hub-run` 3.6; `release` 3.5 (wave 4); `flags-lifecycle` H5 (Records group).

`RF.SECTIONS` rows are `fn(root, cycle) -> list[str]`. `stories` renders the cycle's delivered
stories, and `flags-lifecycle` adds `("flags", "vsdd.flags.lifecycle:changelog")` with the same
signature. `hub-run` runs `RL.PARTS` once a member with the site's configuration, but
`G/release_files.py` is not among its files and nothing passes the member to the rows.
- Each member's change log gets every member's story lines, and the flag lines of the hub (or
  `not measured`, once `TC` raises at a hub: WG5-hub-16).
- No check fails, so this is silent.

Resolution: fix the row signature across both groups now, as `fn(root, cycle, *, repo="")`.
- The change-log part calls each row with `repo=<member>` at a hub.
- `stories` keeps only the stories whose `repo` is the member.
- `flags-lifecycle`'s `changelog` takes the keyword and passes it to `TC`'s readers.
- `r::hub` holds two members' change logs.
- In `paths.txt`, `hub-run`'s hunk in `RF` (the call and the `stories` row) comes After
  `flags-lifecycle`'s row.

### WG5-hub-12 (major): `G/fixstories.py` has two editors this wave and neither the order nor the hunks are written

Plans: `hub-run` (its correction of `hub-gates.md`, D/ table); `team-records` (Records group);
`ORDER.md` 1.1.

- `team-records` puts T-MINT in `G/fixstories.py::_write_story` ("first: `if MT.on(root): return
  _minted(...)`") and touches no line of `D/newfix.py`.
- `hub-run` adds `repo` to `fix_units` and writes it in `_write_story`. It also still waits in
  `D/newfix.py` "third, after `team-records`", following 1.1, which places T-MINT there.
- 1.1 names `fixstories.py` nowhere.
- `_minted` must carry `repo` too. Otherwise a team clone at a hub writes fix stories that
  admission refuses (`hub-state` M2).
- If `hub-gates`' cut does not carry the correction, a failed `gate wave --repo api` serves no
  fix story, and `g::wave` does not test that path.

Resolution: 1.1 gains a row for `G/fixstories.py`.
1. `team-records`: the first statement of `_write_story`.
2. Then `fix_units(..., repo="")`, with the `repo:` line in `_frontmatter`, which both writers
   use.
   - It goes to `hub-gates` if its launch notes can still take it, with a failing case of
     `g::wave` that serves a story with `repo: api`.
   - Else it goes to `hub-run`, After `hub-gates` and `team-records` in that file.

`D/newfix.py`'s order becomes `flags-lifecycle`, then `hub-run`.

### WG5-hub-13 (major): the `synthesize` stage cannot run in the shipped tool, and the route would loop on it

Plans: `hub-run` 1.3 row 2, 1.4 row 3, 3.4; `hub-state` (question 1).

The architect writes the specification set after `spec` is approved (the split requires it). No
plan makes the `multi` run hold the amendment, so the spec lock refuses the write, and the plan
tests that refusal (`m::locked`).
- Row 3's `m::synthesize` passes only on stubs.
- Because `SH.route` gives `multi stage=synthesize` whenever that row holds, the person is sent
  back to a stage that always ends `blocked`.

Resolution: the close rules now. Either the hub-level `multi` survey holds the amendment while
`synthesize` is due, and its checkpoint opens `spec` (`hub-state`'s `FR/multi.py` at its cut,
or a sanctioned hunk), or `synthesize` is a limit in `workflows/multi.md` and `SH.DUE` gets no
`synthesize` row.

### WG5-hub-14 (minor): `hub-state` names four things `hub-run` calls only by description

Plans: `hub-run` question 1; `hub-state` 3.2, 3.6, D1.

They are:
- the row form of `SH.DUE`, and that `frame.due` reads it;
- the function behind `frame.order`, which is also the release order at a hub;
- the writer of the `.git/info/exclude` lines;
- D1's reader of a member's remote url.

`repos scan` must not write a second url reader (one home).

Resolution: `hub-state`'s launch notes give the public names. Failing that, `hub-run` takes
them from `hub-gates`' tree at its cut and names them in its return.

### WG5-hub-15 (minor): the job limit of a hub release counts one member

Plans: `hub-run` 3.6; `release` 3.1.

`limit_seconds` is `gate_minutes` plus `ci_wait_minutes` for each landing of the cycle (2; a
hotfix 3). At a hub one job lands two branches for each member in `pr` mode. `hub-run`'s hunk
of `G/cmd_release.py` is only "the hub refusal goes", so the job is cut off mid-landing and the
re-run meets WG5-hub-1(c).

Resolution: the limit counts every member's landings. `r::hub` in `pr` mode on the double.

### WG5-hub-16 (minor): `TC`'s readers raise at a hub, and `flags-lifecycle` calls them with no `repo`

Plans: `hub-run` 3.7, Changed promises; `flags-lifecycle` 5.1.

With FJ-7, `last`, `removal` and `on` raise `SCK.FlagsUnmeasured` at a hub when called with no
`repo`. `flags-lifecycle` catches it as a line of `ctx.errors`, and the base checkpoint answers
`ok` false whenever `ctx.errors` holds a line (`S/surveys/steps.py:572-574`). So "`flags-lifecycle`'s
calls stand" holds in a single project only. With `[flags]` on, a hub's checkpoints that run
those rows answer `ok` false.

Resolution: say it under Changed promises. `flags-lifecycle`'s rows pass the run's member (or
skip at the hub level with a note, not an error) once FJ-7 is on the tree. The close picks one,
with a hub case in `rel::unmeasured`.

### WG5-hub-17 (minor): the hub release's closure keys are in no record spec, and `records/closure.md` has three editors

Plans: `wf-release` 2 (REL-6 bullet); `hub-run` 3.6; `team-records` (Team use sentences).

`release.repos.<name>`, the per-member marker (WG5-hub-2) and the hub's top-level form go into
no file of `SP/records/`. `wf-release`'s bullet says "written by the command's last part alone".

Resolution: `hub-run` adds one clause after `wf-release`'s bullet, or writes the keys in
`commands/release.md` "At a hub" and links to them from `closure.md`. The close orders the
hunks in `closure.md`: `wf-release`, then `team-records`, then `hub-run`.

### WG5-hub-18 (minor): `paths.txt` lines asked for by neither plan in full

Plans: both.

`paths.txt` is not written yet. Lines are needed for:
- `hub-run`'s files outside its row of `../ORDER.md` 4 and outside 1.1: `G/hubdue.py`,
  `C/cmd_repos_scan.py`, `G/cmd_{gate_contracts,gate_integration,repos_split}.py`,
  `G/cmd_release.py` (the glob `G/release*.py` does not match it), `G/gate_wave.py` (under the
  condition of WG5-hub-12), `G/fixstories.py`, `G/hubgate.py`'s `GR` call site (WG5-hub-6);
- the landed tests of other units that `hub-run` edits: `U/test_hub_state_{trees,route}.py`,
  `U/test_hub_gates.py`, `X/test_flags_jobs__hub_gates.py`, `U/test_flags_jobs_r.py`,
  `U/test_release_cmd.py`, `U/test_skills_control_{support,commands}.py`,
  `T/lint/test_skills_control_files.py`, `T/lint/test_lint_xref.py`,
  `U/test_index_wall_markers.py`;
- `wf-release`'s `S/surveys/row_release.py`, `U/test_wf_release_{rows,seam}.py`,
  `U/wf_release_breaks.json` and `X/test_hub_run__wf_release.py` (WG5-hub-4).

Resolution: the close writes each line with its hunk.

### WG5-hub-19 (minor): `hub-run`'s story-path statements are named by kind, not by statement

Plan: `hub-run` 2.

`hub-run`'s table names categories ("each call that passes the project root to git ..."), not
statements. Two other units also change `D/`: `co-state` is first in `D/local.py`, and
`flags-lifecycle` (H2, `body`) is first in `D/pr.py`, which `hub-run`'s shared-file list does not
name.

Resolution: the builder's return lists each statement as built, with the test that holds it.
The close puts `D/pr.py`'s order in 1.1.

### WG5-hub-20 (minor): where `<name>/` goes in a finding key

Plan: `hub-run` 3.8.

"Each finding's `location.path` and key gain `<name>/`". The key grammar is
`<category>:<path>:<symbol or clause>` (`workflow-lib/finding-key.md`), and a prefix before the
category makes it `api/integration`.

Resolution: `<category>:<name>/<path>:<clause>`, worked by hand in `f::joined`.

### WG5-hub-21 (minor): `rebuilt` matches a story's `source` to the wrong key

Plan: `hub-run` 3.1.

"A story whose `source` is the pair's key is delivered". A fix story's `source` is its first
finding's key (`G/fixstories.py:64-75`), `integration:<C>:contracts.<P>.<digest12>`, not `<P>.<C>`.

Resolution: match the delivered story by the finding-key prefix `integration:<C>:contracts.<P>.`,
by hand in `c::pairs_examples`.

### WG5-hub-22 (minor): a hotfix at a hub is refused late, with a remedy that names no command

Plan: `hub-run` 1.3.

`vsdd release` refuses only after the whole hotfix cycle has been built and verified. "Release
the fix in an ordinary cycle" names no command (K13).

Resolution: name the commands in the remedy, and run them in `r::refused`. Or refuse where the
hotfix cycle opens at a hub, which is a question for `survey-upkeep`/`hub-state`.

### WG5-hub-23 (minor): the retrospective's facts lack "the failures" the method asks for

Plan: `wf-release` 3.5, 6 (`WB-agents-analysis-4` part 3 "fixed").

`methods/retrospective.md` expects "the pass counts, the findings by perimeter, the spikes, the
failures". The facts carry no failures, apart from decision kinds, and carry findings only as
advisory, dismissed and waived counts. The method puts a missing fact under `Inconclusive:`, so
nothing breaks.

Resolution: add a `failures` fact, for example the run records of the cycle by checkpoint status
or the steps not `done` by workflow, through 5.4's grammar. Or write the gap into the outcome's
text.

### WG5-hub-24 (minor): the size of the stamped prelude

Plan: `hub-run` 2.

`hub-run` gives the stamped prelude as 124,337 bytes at the base. `workflow-lib/prelude.js` is
124,798 bytes (`wf-release`'s figure), and `WF/plan.js`'s stamped region is 124,937.

Resolution: restate the bytes shipped. Nothing approaches D42.

## Seams checked and found consistent

- `GH.sites`, `TJ.Scope.repo` and the per-member gates, as `hub-run` calls them, match
  `hub-gates` 3.1. FJ-7 and WV-7 go to `hub-run`, and `hub-gates` leaves both (its 1.3, 8). Only
  `GH.joined`'s signature differs (WG5-hub-6).
- Jobs: `gate contracts` and `gate integration` are on the prelude's `JOB_COMMANDS`
  (`prelude.js:4080`). `repos split` is not, and is a run command with no `--run` that is already
  listed (`H/origin.py:72`, `[callers].pipeline`). `repos scan` is in `operator`. `gate *` is
  covered by `measure` and by the marker battery's `gate` prefix.
- `S_WAVE_GATE` (with `fix_units`), `S_GATE`, `S_RELEASE` and `S_REPOS_SPLIT` are already in the
  prelude. Neither script edits the prelude, the harness or `UT`, and both export a
  `UNIVERSAL` that `UT` reads (`args`, `text`, `survey`, `children`).
- `release.js`'s survey, relay and close commands match `survey-build` 3.1 and 3.2 and row 11.
  `RR`'s sources match the base signatures (`cycles.closures_list`, `runs.runs_list`,
  `spikes.spikes_list`, `decisions.decisions_list(project, *, cycle)`, `verdicts._closure_form`),
  and `steps.survey_answer` writes `config.frame` and `config.notes` before the rows after
  `answer` (`S/surveys/steps.py:299-308`). `row_hub` and `row_release` write different keys of
  `config.frame`.
- `survey release --repo` is refused with M1 in a single project and M9 at a hub (`hub-state`
  3.6, "the others"), matching `wf-release`'s cross test.
- In both scripts: `merged_sha` is read from a child's result, no step starts a product (so no
  `--head` line), `next` comes from each close, there are u14 and u15, the first `runStories()`
  call is `starts`, and there is a manifest row each (generated, never merged) and an additive
  corpus.
- `commands.integration` is a key of the loader (`V/config.py:99`). `topology=split` is a key of
  the `spec` approval (`S/decisions.py:94-96`). A `[[repo]]` url only has to be a non-empty
  string, so D4's path passes the loader.
- `setup`'s argument hint is already `[--hub]` (D41 answer 16).
- Spec files: `wf-release` edits `workflows/release.md` and `records/closure.md`. `hub-run` edits
  `commands/{gate-contracts,gate-integration,repos-split,repos-scan,release}.md`,
  `workflows/multi.md` and `topics/multi-repo*.md`. The sets are disjoint. The hub model is
  stated once (`AU-S2-08`), and `release.md` keeps only a link to it.

## What can be built at the same time, and what in order

- `wf-release` and `hub-run` share no product file. The only common files are the generated
  manifest and the additive corpus, so they can be built at the same time. `wf-release` is cut
  now. `hub-run` waits for `hub-gates`. The cross test of WG5-hub-4 is `wf-release`'s and skips
  until `hub-run` is on the tree.
- `wf-release` and `hub-gates` share nothing and can be built at the same time.
- In order:
  - `hub-gates` before `hub-run`. `hub-run` calls `GH.sites`, `GH.joined`, `Scope.repo` and the
    home's `repo=`, and changes `GH.joined` and possibly `GW` and `fixstories` after it
    (`../ORDER.md` 6, chain 3).
  - Split `hub-run` in two, as its question 4 offers.
    - **hub-run-a** is stage 1: the four commands, `DU`, `setup`, `multi.js`. It is After
      `hub-gates`, and after the rulings of WG5-hub-7, -8, -9 and -13.
    - **hub-run-b** is stage 2: `D/`, `G/release*.py`, `GH.joined`, `TC`. It is After
      hub-run-a, because M12 calls `GI.passed_at`.
    - hub-run-b is also After `flags-lifecycle` in `D/newfix.py`, `D/pr.py` and the `RF` row
      (WG5-hub-11), After `team-records` in `G/fixstories.py` (WG5-hub-12) and `S/decisions.py`
      (WG5-hub-1), After `co-state` in `D/local.py`, and After `co-skills-control-tests` in
      `U/test_skills_control_commands.py`.
    - Its release hunks wait for WG5-hub-1's ruling.
  - Before `wf-release` lands: the `survey-build` round for WREL-1 (WG5-hub-10).
  - If WG5-hub-5 takes the round rather than `hub-run`'s change: `fix-verify-hub`, After
    hub-run-b and before `proof-drivers`.

## Answers to the planners' questions that fall to this review

- `wf-release` question 1. Partly. `hub-run` keeps row 11's five keys and answers `published`
  only after the last member. But the per-member marker must be named (WG5-hub-2), the
  top-level form fails `safe()` (WG5-hub-3), and the test through `dump` is `wf-release`'s own
  cross test (WG5-hub-4). `awaiting_merge` cannot occur at a hub, because a hotfix is refused
  there, so `r5` stands.
- `hub-run`: FJ-7 and WV-7 are `hub-run`'s, as both plans say. The `fix_units` correction
  follows WG5-hub-12. D5 (reviews in `verify.js` alone) stands, provided WG5-hub-5 is resolved.
  Without that, no hub reaches its release decision.
