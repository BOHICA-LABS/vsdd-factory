# Resolutions: wave 7, the planning close

Written on 2026-12-02 by the close's integrator. Read: the three group returns
(`rewrite/findings/results/plan-wave7-{proofs,teamproof,docs}.json`, `result.integrated`), the three
group records and reviews, `REVIEW-cross-groups.md`, the four plans the groups wrote, the 26 notes of
`../launch/plan-wave7-close.json`, each taken as decided, `../wave-4/LAUNCH-NOTES.md` and the three
launch tools, and, for the tables AS READ, the plans of waves 4 to 6 as they stood between 02:25 and
02:55 (wave 5's close ended at 02:46 and is read as closed; wave 6's had not run, but its three
groups' resolutions stand, `RESOLUTIONS-duties.md` since 02:30). Written or corrected here: the
plans `proof-green.md` and `proof-brown.md`; the six new plans `proof-team-{1,2,3}.md` and
`docs-user-{1,2,3}.md`, with `proof-team.md` and `docs-user.md` turned into maps of them;
`ORDER.md`, `paths.txt`, `LAUNCH-NOTES.md`; paragraphs marked "at the wave's close" in
`RESOLUTIONS-{proofs,teamproof,docs}.md`; this file; and `../ORDER.md`. Nothing under `next/`,
`rewrite/spec/`, `rewrite/history/` or `rewrite/tools/` was touched; the ledger and the generated
files are the orchestrating session's. Every plan is under 28,000 bytes and keeps its eight
sections. Abbreviations as `ORDER.md`: `RP`, `RT`, `RS` are the three group records, `PDR` =
`../wave-6/proof-drivers.md`, `RD` = `../wave-6/RESOLUTIONS-duties.md`.

"Fixed" means the plans and the wave's record now say it. Where the orchestrating session must
still act, the line says "carried:" and section 6 lists the act.

## 1. The cross review, one line a finding

| Id | Outcome | What was done |
|---|---|---|
| WC7-1 | fixed | M5-b follows the one rerun rule. `ORDER.md` 9, "After a fix", holds the rule and the closed lists of all three proofs in one place; M5's is written there by path, checked against what `RN`'s three sessions launch: the nine workflow scripts other than `story.js`, `wave.js` and `spike.js` (a story's step may ask a spike), the importer, `E/proofs/`, `E/briefs/`, `E/smoke/`, every directory under `E/fixtures/`, the plugin's `README.md`, and of `tests/team` the test files, `scenarios.py`, `gitread.py`, `mirror.py`, the breaks table and `PASSED`. Two things differ from the proposal, each because the run executes the path: M5's diff also reads `next/tests/team` (`RN` builds its team with `harness.py` and loads `fixtures/two-stories/`), and `E/sample-project/` is on no list of M5 (the overlay is laid onto it). `RT` 3.3 is replaced by a pointer; a fix of a check of `RN` alone is judged again with `RN --assert-only`; the runs share the tree of `K`, the sign-in and the `uv` cache |
| WC7-2 | fixed | `E/team_run.py` is on E3's list and on every run's of E4 (`ORDER.md` 9; `RP` 5.2 says so). `MINUTES["team"]` is settled before `K`: the new rehearsal T-R4, the whole run at the cheap tier on `proof-team-2`'s built tree, measures the wave session, and a session over 14 minutes changes the value in that part before it lands. If it must still change after `K`, it lands with `proof-team-3` under a written exemption: one integer, read by one statement of `E/tier.py` and only under `--within`, which no run of the proofs passes. `RT` 2.3's last sentence is corrected |
| WC7-3 | fixed; carried: the round | The round of PT-3 lands before `K`: `ORDER.md` 1.1 item 4, 8 ("Rounds") and 6.4. `proof-team-3` waits for `TP` and `proof-team-2` alone and keeps the test of the notice, `p:notice`; its After cell names the round, which is then long landed |
| WC7-4 | fixed | `proof-brown.md`: EARLY CUT gains the row of `team-delivery` part B and `hand-commits` (HC-1 at the wave, HC-2 at the release); B3's owners gain W3 for a round left open on `hand:<12>`, B6's W7 for the release before it; D2 says the wave's reviewer must check the commit. `ORDER.md` 9 adds rehearsal B-R5, `DRV brown-ingest --until waves=passed` on a tree that holds `proof-drivers`, `team-delivery` part B and `hand-commits`: the first real review of a hand commit, before `K`. The user's question on the page's last paragraph stays (section 4, question 4) |
| WC7-5 | fixed; carried: wave 6's order file | Since the review was written the group `duties` integrated `PDR` (02:29) and wrote `RD` (02:30). Read row by row: N3 (`commit`, with `dirty`), N8 (`RC.KEEP` with `runs/**/*.json`), N9 a (the recipe `empty` has no remote; `PDR` D5), N9 b (the opening row `drive-open`), N10 (two `terminal vsdd config set` rows; the finding in `tally/units.py`; `sarif:build/lint.sarif`), N11 (the act `commit`, `commit tally/audit.py=audit`; PD-2 withdrawn) and N12 (`--until waves=passed`) all stand there. Both plans, `RP` 3.1 and `ORDER.md` 6.4 and 10.7 say where; both units are cut only from a built tree of `proof-drivers` on which the rows hold, and a row that tree lacks is corrected in the proof's plan first (`LAUNCH-NOTES.md`, item 3). E3 is built with no remote, the default of the user's question 5. What is left is wave 6's close's: its `ORDER.md` 1 and 2 as `RD` 5 item 2 words them |
| WC7-6 | fixed | Both cross tests skip, naming `proof-drivers`, only while `EP/record.py` is no file; once it is, a record that lacks `commit`, `turns` or `checks` fails, naming the row (`proof-green.md` 4.2, `proof-brown.md` 4.2, `RP` 3.1). They assert the check `record`, never the driver's exit: a `--until` stop before any workflow was launched exits 1 (`RD` 5). The rule is a bullet of "Every unit" for every cross test of the wave |
| WC7-7 | fixed | One order, `ORDER.md` 9: M5-a; then M5-b, E3 and E4's runs 3 and 2 together; E4's runs 1 and 4 when M5-b has ended; six sessions at most. `RT` 3.3 is a pointer to it |
| WC7-8 | fixed | `proof-team-3.md` 3.6, "Who executes these lines", names E3 (script `green`, on the recipe `empty`, never `unmounted`) beside E4's runs 1, 2 and 4; `RT` 2.4 and the exemption of `ORDER.md` 9 say the same |
| WC7-9 | fixed | One text, the home rule of `ORDER.md` 9, cited by `RP` 3.3, by both proofs' 8.2 and by leg S: a run signs in from the caller's home; a stamp before each run that types `setup`; afterwards a `find` over the person's whole Claude Code configuration directory and the shim's path prints nothing but what a session writes by itself, which is measured by a control (leg G-R1) and never includes the settings files, `CLAUDE.md`, `agents/`, `commands/`, `skills/`, `hooks/`, `plugins/`; a scratch directory only once leg B-R1 has shown that a session signs in under one, passed as `--claude-home` with `HOME` beside it. `RN`'s `--claude-home` has no default |
| WC7-10 | fixed | Each part has its plan file, written from the ruled text: the cut of `proof-green` and `proof-brown` is "when `proof-drivers`' builder is done"; `proof-team-1`'s early cut is unconditional; HC-1 to HC-4 are built in wave 6 and `proof-team-2`'s After cell names their builders as wave 6's close will (today HC-1 and HC-3 in `team-delivery` part B; HC-2 and HC-4 by the units that close names); `docs-user-1` is cut at once. The sentence of `../wave-6/RESOLUTIONS-team.md` 4, item 1, "a unit of wave 7 must be given `verify.js`", is void: no unit of this wave takes that file |
| WC7-11 | fixed | The ruling on the leg's hunks is read by its citation of `RT` 2.3: every line there is sanctioned and written in `paths.txt` and `ORDER.md` 1.2, by statement: L1 to L4, T1 to T3, R1, U1, Y1, Y2, H1, S1 to S3 (`ORDER.md` 10.2 records the reading). T1 carries decision D9 |
| WC7-12 | fixed | `paths.txt`: one path or one plain glob a line, no brace; a key a part; the first part of a unit owns the files it creates and a later part holds `hunk` lines on the few it changes (`walk.py` and `team_run.py`; three pages, the generator and one line of a page). No part edits an earlier part's test file: every key has test files and a table of breaks of its own (`ORDER.md` 10.4), which is also what the launch tool reads a key's review set from. `* any next/docs/reference/*.md` stays. The readers of the launch tools and `unit_scope.py`'s `rules` were run over the file: every line has three cells, every key an `own` line, and no two keys of the wave own one path |
| WC7-13 | fixed | `docs-user-1.md` and `docs-user.md` name the base as the top of the stack (`df1669a3`, the worktree `fix-battery-import`), or the trunk once the stack has landed; section 5 has the sentence for the launch |
| WC7-14 | fixed; carried: the triage file | `proof-brown.md` 6 and `ORDER.md` 5: `P3REQ-03` and `P3REQ-05` join `widen-wave7.json` under `proof-brown` when `wf-feature` and `hub-state` close. `docs-user-3.md` 6 records "`D33-30` part 3, the team page: built here"; the id stays with `proof-team-3`. With a key a part, the two entries of the file are `proof-team-3` (`D33-30`) and `docs-user-1` (`ORCH-7`) |
| WC7-15 | fixed | Promise 3 of `ORDER.md` 6.1: the three shared checks under fixed names in both files, held equal by `X/test_proof_green__proof_brown.py`, which `proof-brown` writes and owns, over six made cases. Both test worlds build `proof.json` through `RC.build` as the tree at the cut signs it, `run.json` by `PB.run_record`; where `RC.build` cannot be called without a driver the builder writes the JSON in N2 to N5's form and says so |
| WC7-16 | fixed, in another form | The statement has one writer, and no light round is asked. `PDR`'s PD-4 asks E2 for four public names (`_directory_problem`, `_double_env`, `_step_remote`, `_plugin_copy`); it never asks `process_sandboxed`, so R1 stays `proof-team-1`'s sanctioned hunk, one assignment in the block of public bindings `E/run.py` already has. `RN` imports no underscore name and does not import `LG`'s environment: that function names `<run directory>/gh-double`, where the team's double lies at `<dir>/remote/gh`, so `RN` builds its five keys itself and `n:paths` holds them (`ORDER.md` 7 and 10.3) |
| WC7-17 | fixed | `ORDER.md` 1.3 and 8: `docs-user-1` lands after `co-load-tests` and `co-check-bound` (disjoint functions of `tools/check.py`; a sync merges); `proof-team-3` quotes S3 again from the tree that holds `co-skills-control-tests`, and says what it found; `proof-team-2` is cut After `co-e2e`. `docs-user-1.md`'s EARLY CUT names both batches of `check.py` |
| WC7-18 | fixed | `ORDER.md` 9: the recipe's run (leg D-R1) and leg S are placed outside the proofs' window, each with its command and cap (D-R1's cap, 8 dollars and 45 minutes, is set here: the plan gave none); the table "The passages of `docs-user` to compare after a run" names the passages by key and run; the `pr` rehearsal runs once, as leg G-R1 (`--legs plain,pr`) |
| WC7-19 | fixed | `X/test_proof_team__docs_user.py` skips only while `TP` is absent; with `TP` present a missing fence on either side fails, naming `proof-team` 3.6 (`docs-user-3.md` 4; `proof-team-3.md` 4; promise 1). `docs-user-3` is cut After `proof-team-3`, so the test never skips on its base |
| WC7-20 | fixed | `ORDER.md` and this file call the two modules `TG` (`tests/team/gitread.py`) and `GEN` (`tools/gen_reference.py`); each group's plans keep their own `GR` and say so. `ORDER.md`'s head tells the job `team` of `ci.yml` from the leg `team` of `e2e.yml`, and the user's question 3 names both. In `tests/lint/`, `proof-team-1`'s `l` reads the design through `CK.design_path`, loaded by path, as `docs-user` does; no test of the wave reads `rewrite/spec/skills/` or `config/` |

## 2. Findings the group integrators left open, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG7-proofs-3 | needs-a-person | Built at its default: run 1's new lint failure is one commit a person pushes (the act `commit` of `PDR`), a hand commit that T-NOTICE lists and the wave's reviewer checks. The proof's page ends "and none of the four runs above changes"; the sentence planned in its place is in section 4, question 4. Rehearsal B-R5 shows whether the wave converges on it |
| WG7-teamproof-1 | fixed | Ruled: HC-1 to HC-4 are built in 1.0, in wave 6; scenarios 34, 35 and 38 are not reworded. `proof-team-2.md` is planned on a tree that holds all four (its 1.3 and EARLY CUT; `ORDER.md` 4, 6.4, 8). Carried: wave 6's close names the builders of HC-2 and HC-4 |
| WG7-teamproof-19 | fixed; one part needs-a-person | The early cut of part 1 is ruled yes: `proof-team-1` is a key, cut when the fixes of `team-harness` are done (`../ORDER.md` 4). Whether M5 passes on the two local runs is the user's (section 4, question 6), built at the default `ORDER.md` 9 gives |
| WG7-docs-3 | fixed | Ruled: the first branch. The orchestrating session made the three tool changes of `RS` R1 (`rewrite/tools/unit.sh` runs the generator after `tools/build.py`; `resolve_generated.py` takes `next/docs/reference/*.md` as wholly generated; the row "Generated text" of `../SHARED-FILES.md`), and R1 d is a bullet of `LAUNCH-NOTES.md`, "Every unit". `docs-user-1` is cut at once |

**The sentence of R1 for `../SHARED-FILES.md`,** as it stands in the row "Generated text": "the six
pages of `next/docs/reference/`, by `tools/gen_reference.py`, once `docs-user` (7) has built it",
with, in the rule's cell, "From `docs-user` on, every sync runs `tools/gen_reference.py` after it,
and a unit that changes a source of a page runs it and commits the pages". There "`docs-user`" is
now the key `docs-user-1`.

**Group resolutions the close changed,** because a ruling or the cross review came after the group
closed. WG7-proofs-6, -7, -8: the rerun rule, the scratch home and the run order are `ORDER.md` 9,
with M5 under the same rule and the caller's home the default. WG7-proofs-1, -18: the asked rows
stand in `PDR`; the cut is "when `proof-drivers`' builder is done". WG7-proofs-19, -11: the three
shared checks are tied by a cross test. WG7-teamproof-4, -6: every hunk of `RT` 2.3 is a line of
`paths.txt`; `MINUTES` is settled by T-R4. WG7-teamproof-9: PT-3 before `K`. WG7-teamproof-10 and
WG7-docs-1: the cross test's skip is on `TP` alone. WG7-teamproof-11: E3 is named. WG7-teamproof-16
and WG7-docs-8: one handle on the design in `tests/lint/`. WG7-docs-10: R4's lines became `paths.txt`'s,
without braces and a key a part. WG7-docs-12: R5's table is in `ORDER.md` 9.

## 3. The tables AS READ: each row that was not "yes", and what was found

Checked against the plan named as it stood at the time given (2026-12-02). "Changed" names what was
corrected here; "open" is for the orchestrating session.

| Plan here, place | Read in | Found | Changed; open |
|---|---|---|---|
| `proof-green` 3.2, 3.3, 8.2; `proof-brown` 3.1, B0 to B3, B9, 4.2, 8.2 | `PDR` 3.1 to 3.5 (02:29) with `RD` 3.1, 3.2, 5 (02:30) | Integrated. N1 to N12 hold: the record's `commit` and `dirty`; `RC.read` (`OSError`, `ValueError`); a turn's keys, a superset of N4; `snapshots/<n>.json` with `status` and `heads`, the refs; `RC.KEEP` with `runs/**/*.json`; `empty` without a remote; the row `drive-open`; the two `config set` rows and the finding in `tally/units.py`; the act `commit` (`tally/audit.py`); `waves=passed`; `fix_red_reads_junit` in `brown-bare`'s record. A condition's command is the bare word. The tool-free drive is `PDR` D3, not D4. PD-2 is withdrawn. The driver's exit 0 needs `origin.state` `passed` on both paths | Changed: both plans' heads, 4.2, EARLY CUT, AS READ and 8.2; `RP` 3.1; `ORDER.md` 6.4, 9, 10.6, 10.7. Open: the signature of `RC.build`, which `PDR` names without arguments (read at the cut: `LAUNCH-NOTES.md`, item 3) |
| `proof-green` 3.3 `driver_ok` | `../wave-5/origin-proof.md` 3.1 (01:25; wave 5 closed, the plan unedited) | `check_origin_driver(evidence) -> Result`, name `origin_driver`, group `enforceable`; `PDR` 3.2 takes it into the record's `checks`, `not_applicable` ok and not counted | None |
| `proof-green` 3.3 `driver_resumed`, `route_done` | `../wave-5/wf-release.md` 1.4 row 1, 3.1 (01:18; closed) | `/vsdd-factory:release` after `decide release approve` (route row 18) | None |
| `proof-brown` B13; run 4 | `../wave-5/hub-run.md` 1.1, 1.4 (02:18) and `hub-deliver.md` (02:20; wave 5 closed 02:46) | `multi.js` is `hub-run`'s; delivery, `new-fix`, `verify` and `release` at a hub are `hub-deliver`'s, cut from `hub-run`; a hub's `verify` and `release` no longer end at a hand-made decision | Changed: `proof-brown.md` 1.3, AS READ; `RP` N12; run 4 ends at its wave (`ORDER.md` 10.6) |
| `proof-brown` B11 (asked of `hub-run` by name) | `../wave-4/hub-gates.md` 1.4 row 3, 3.3; `../wave-4/hub-state.md` D5; `../wave-5/hub-run.md` | `gate ingest` at a hub is one run over every member, a baseline each; that a hub-level `ingest` workflow run has `parent` `""` and `repository` `""`, with a member's run under it, is stated in no plan | Open: read on the trees of `hub-gates` and `hub-run` before `proof-brown` is cut (`LAUNCH-NOTES.md`, item 4); B11 answers "not measurable" rather than guess |
| `proof-brown` B4 | `../wave-4/ORDER.md` 6.4 | `config.frame.first_release` is a boolean, "met as built" | None |
| `proof-team` `RT` 3.1, row 1 (s14, s21, s24 to s30, s43) | `../wave-5/team-records.md` 3, `team-handoff.md` 3.1 to 3.3, `team-mint.md` (02:12 to 02:16; closed) | M3 is three units. `decide`'s `published` and `sync`, `sync.unpublished`, M-UNPUB: `team-records`. `vsdd claim release <scope> [--cycle <id>]`, `cycles/<cycle>/red/<story>.json`, the checkpoint's `sync`, `not_pushed`, `uncommitted`, `mint`: `team-handoff`. The five other minting sites: `team-mint` | Changed: tree `T2` names all three; `proof-team-2.md` EARLY CUT and After cell; `ORDER.md` 4, 6.4, 8 |
| `RT` 3.1, row 2 (`origin_driver`) | `../wave-5/origin-proof.md` 3.1 | As above; `run_attempt` stores each attempt's `origin` | None |
| `RT` 3.1, row 3 (3.6) | `../wave-5/hub-run.md` 2 (02:18) | "`P/skills/setup/SKILL.md`: its `--hub` lines and steps 4 and 7": step 5 is not changed | None |
| `RT` 3.1, row 4 (s6, s23, s32, s33, s36, s37, s40, s44; `RN`) | `../wave-6/team-delivery.md` 3 (02:04) with `RESOLUTIONS-team.md` (02:05) | `delivery.merged_by` `{person, clone, how}`, `delivery.{pushed, landed}`, `queued`, `gate wave`'s `pending` and `metrics.elsewhere`, a wave run's `next` of kind `human` stand. Part B builds HC-1 and HC-3; from part B every delivery answer holds `hand_items` | Open: wave 6's close has not run; the builder of `proof-team-2` reads each name on `T3`. A scenario or test that writes a delivery answer out in full must hold `hand_items: []` (`RESOLUTIONS-team.md` 4, item 9): none of this wave's does, since each uses the product |
| `RT` 3.1, row 5 (s28, s29, s34, s35, s37 to s39) | `../wave-6/hand-commits.md` 1.3, 3 (01:59) | `metrics.{hand_commits, hand_start, hand_more}`, `hand.<12>.patch`, `hand:<12 hex>`, `delivery.hand_commits` `[{commit, author}]`, the packet's line stand. HC-2 (W7) and HC-4 (G3) are still findings with no builder; the `history_` scenarios end `blocked` with the decision `blocked.<W>`, reason `environment` | Open: wave 6's close names who builds HC-2 and HC-4 (`LAUNCH-NOTES.md`, item 5) |
| `RT` 3.1, row 6 (the leg's place) | `../wave-6/flags-duties.md` 2, C1 to C4 (02:29) | The leg `behind-flag`: one entry of `LEGS`, `FLAGS["behind-flag"] = ("--overlay", "story-behind-flag")`, one of the matrix; it also changes `refusals`' pair tuple, `leg_of`, `probe_for`, and adds `--overlay` to `E/run.py` | Changed: `team` is last in three lists, and where the leg of `flags-duties` is not on `T3` the second to land merges them (`ORDER.md` 1.3, 8). L4 and C1 change different statements of `refusals` |
| `RT` 3.1, row 7 (`l`) | `../wave-5/release-tools.md` 2, 3.5 (01:31; closed) | `from tests.design import design_path` under `U/` and `TH/`; under `T/lint/`, `CK.design_path` | Changed: `l` uses `CK.design_path` (WC7-20) |
| `RT` 3.1, row 8; `docs-user` Seams | `docs-user-3.md` 4; `proof-team-3.md` 3.6 | The fence's line; `TP` | Changed: the skip (WC7-19) |
| `docs-user` AS READ, row 1 | `../wave-6/lint-close.md` 1.3, 3.1, T18, D16 (01:44) with `RESOLUTIONS-tree.md` (01:47) | `SL.link_targets(text) -> list[str]` is public in part A's 3.1; D16: after part B every `open` cell is empty and L-DOC's alone keeps its clause while the generator is no file; the unit is proposed in two parts, A cut After `origin-refusals` | Changed: `docs-user-1.md` cites D16. Open: wave 6's close keeps R2 (a) to (c) and names the keys of the two parts |
| `docs-user` AS READ, row 2 | `../wave-6/docs-contrib.md` 3.6, 4, D4, DC-F1 (01:42) | `count_problems(texts)`, `staging_problems(texts)`, `heading_problems(texts, headings)`; `WAITS`; DC-F1 hands the map's line for `docs/team.md` to `docs-user` | None; the line is `docs-user-3`'s |
| `docs-user` AS READ, row 3 | `../wave-5/release-tools.md` 2, 3.5; `wf-release.md` 1.4; `hub-run.md` 1.4 row 2 | `next/docs/migrating-from-rc.md`; `CK.design_path`; `/vsdd-factory:release`, `/vsdd-factory:multi` | None |
| `docs-user` AS READ, row 4 | `../wave-5/team-handoff.md` 3.2; `../wave-4/team-claims.md` 1.4 | `vsdd claim release <scope> [--cycle <id>]` is `team-handoff`'s; `vsdd claim take` | Changed: `docs-user-3.md` EARLY CUT, AS READ |

Not checked against code: no unit of waves 5 and 6 is built. Every plan tells its builder to read a
name on its base before calling it and to return what differs.

## 4. Questions for the user

Each is planned and built at its default; none blocks a cut. needs-a-person.

| # | Question | Default the plans build | What a different answer changes |
|---|---|---|---|
| 1 | A prompt count above 0 at the scope `extended`, in the session that ran the waves of the greenfield proof | It fails E3 (`prompts_wave`, limit 0) | A figure kept as a limit of `auto-allow`: `--max-prompts <n>` on the checks' command, no code |
| 2 | A limit for the escape rate | None: the rate is recorded, and fails only above a limit that is given | `--max-escape <x>` on the checks' command |
| 3 | Which check names become required at cutover step X4: of the job `team` of `ci.yml` (`pytest tests/team`, on macOS and at git 2.34) and of `git-floor`; and whether the entry `team` of the matrix of the job `story` of `e2e.yml` (three real sessions, on demand and before a release) is among them | None is assumed; the required checks stay as they are until the user names them at X4 | The list of X4 |
| 4 | E4's run 1 brings its new lint failure as one commit a person pushes: a hand commit of D33. The proof's page ends "and none of the four runs above changes" | Built so (no other way was found: no session can be made to write a lint failure, only `gate wave` and `gate release` measure lint, and the driver has no turn between a cycle's opening and its wave). The page's sentence becomes "and of the four runs above only run 1 holds such a commit, the one that brings its new lint failure, which the gates list" (`proof-drivers` writes it) | Another mechanism named by the user: a row of the script and B2, B3's reading |
| 5 | E3 with or without a remote. With one, readiness schedules a CI chore whose merge of `.github/**` waits for a person: a fourth typed decision beside the page's three | Without: the recipe `empty` has no remote; the `gh` double is on `PATH` and not called | With: `remote = true` in the recipe, and the page's "three typed decisions" changes |
| 6 | Does M5 pass on its two local legs (macOS outside the sandbox; a container at git 2.34), with the job `team` on the first push confirming, or only after that push (P10-11)? | `TP` is written on the two local legs and M5-b, so that `proof-team-3` and `docs-user-3` are cut; the cutover does not start before the job `team` is green on a push that holds `K`; a red job removes `TP` | "Only after the push": `TP`, and with it the passage and the team page, wait for the user's word on the push |
| 7 | Is a pass at the cheap tier the proof, or must the roster tier pass too? E3: 75 dollars capped and about 3 hours cheap, 135 more and about 5 hours roster. E4: 125 capped, 3 hours; 225, 4.5. M5-b: 18 capped; 90 | The cheap tier first, all three; then the roster tier on `K` in the same order. `TP` is written on the cheap pass; the cutover waits for the user's line | "Cheap is the proof": the roster runs are not made |

Open with the user from earlier waves and assumed by no plan here: the second clause of the D36
backstop (`D36R-F-1`); questions 6 and 7 of `../wave-4/RESOLUTIONS.md` 5 (the plugin's MCP servers
in a headless session: `--strict-mcp-config` stays; the secret `ANTHROPIC_API_KEY`).

**Probes owed,** each a leg of `ORDER.md` 9 with what a yes and a no change: P10-3 (G-R2: a typed
`decide` in a resumed headless session resumes the driver; `proof-green`'s D2 rests on it); a
scratch home's sign-in and a plain reply continuing `setup`'s conversation (B-R1; no: `setup` is
typed from the caller's home, or not at all, and PB-2 is written); two headless sessions at once
under one sign-in (T-R3); what a scheduled `maintain` needs (D-R1); P10-11 (the job `team` on the
first push).

## 5. For make_unit_args_w7.py

What the launch of a unit of this wave needs that `rewrite/tools/make_unit_args_w4.py` does not
write. The readers of `make_unit_args_w3.py` (`section`, `table_rows`, `after_units`, `notes_for`,
`cut_items`) and of `make_unit_args_w2.py` (`bullets`, `pytest_set`) read this wave's three files
unchanged: that was run at the close (eight rows of each table; eighteen bullets of "Every unit";
every key's bullets and items). The forms are those of wave 5's close (`../wave-5/RESOLUTIONS.md`
4) as `rewrite/tools/make_unit_args_w5.py` reads them: the tool of this wave is that tool with the
paths of wave 7 and the tables below. Its `cuts_rows`, `names` and the split of the third cell at
"with the batch" were held against this wave's section 8: every row has six cells; the third cell
of `docs-user-1` and of `proof-team-3` begins "The stack's top"; every other third cell names in
backticks, in lower case, only the units whose built trees make the base, then a batch.

**Fields.**
- The keys are eight: `proof-green`, `proof-brown`, `proof-team-1`, `proof-team-2`,
  `proof-team-3`, `docs-user-1`, `docs-user-2`, `docs-user-3`. `proof-team` and `docs-user` are no
  keys: their files here are maps.
- `plan`: `rewrite/plans/widen/wave-7/<key>.md` for every key. The builder is also given the
  resolutions file its plan names as part of the plan: `RESOLUTIONS-proofs.md` (`proof-green`,
  `proof-brown`), `RESOLUTIONS-teamproof.md` (the three of `proof-team`), `RESOLUTIONS-docs.md`
  (the three of `docs-user`).
- The units table: the section of `wave-7/ORDER.md` whose heading begins `4. The units`; no row
  uses "The same, and ...", and no key cell holds "(wave".
- The cuts table: the section whose heading begins `8. The order of the cuts`, one row a key, six
  cells: `Key`, `Cut when these builders are done`, `From which tree`, `Coded against a plan`,
  `Tests that skip until`, `Owed at the meeting`. In the second cell the backticked names are the
  units whose mark `built` the cut waits for ("None: at once" for `docs-user-1`); two keys also
  wait for a fact that is no unit: `TP` stands. In the third, the backticked lower-case names are
  the units whose built trees make the base, in join order, and after the words "with the batch"
  a close-out batch that must be on it ("The stack's top" for `docs-user-1` and, with the fact
  that the commit holds `TP`, for `proof-team-3`). In the fourth, the backticked names are the
  units the builder is told are plans.
- The runs: the section whose heading begins `9. The order of the runs`. It is for the
  orchestrating session and goes into no builder's notes.
- The notes file: `rewrite/plans/widen/wave-7/LAUNCH-NOTES.md`; the path file the shared text
  names: `rewrite/plans/widen/wave-7/paths.txt`.
- The After cells name units of five order files: `../wave-3/ORDER.md` (section `2. The units`:
  `team-harness`), `../wave-4/ORDER.md` (section `4. The units`: `team-claims`),
  `../wave-5/ORDER.md` (section `4. The units`: `team-records`, `team-handoff`, `team-mint`,
  `hub-run`), `../wave-6/ORDER.md` (its section 4 once its close has written it: `team-delivery`,
  `hand-commits`, `lint-close`, `docs-contrib`, `flags-duties`, `proof-drivers`; where that close
  cuts one of them in parts, the name here means its last part, but for `team-delivery` in
  `proof-team-2`'s row, which means its part B) and this wave's. Two names are in none:
  `co-e2e` and `co-skills-control-tests`, close-out batches (`../launch/co-<name>.json`). Two
  things in After cells carry no backticks and are no keys yet: "the units that build HC-2 and
  HC-4" and "the round that builds PT-3"; the orchestrating session fits their keys.
- The triage file names `proof-team` and `docs-user`: section 6, item 2.

**Checks that differ.**
- A unit is not cut when its After units have landed, but when every unit of the second cell of
  its cuts row is `built`; the tool must not stop on a unit of the After cell that is neither in
  that cell nor on the stack. The w4 check against `LANDED` holds for none of this wave's names
  but the two batches, once they have landed.
- The base is not `refs/widen/<key>/onto` of a worktree cut from the trunk: it is the commit the
  third cell names.
- `proof-team-3` and `docs-user-3`: the tool refuses the cut while `next/tests/team/PASSED` is
  not a file on the base.

**The sentence that replaces "Your worktree is cut from the trunk commit ..."**, by kind of base;
`<plans>` is the fourth cell's names.
- The stack's top (`docs-user-1`): "Your worktree is cut from the commit <base>, the top of the
  stack of closed units above the trunk (or the trunk, once that stack has landed): it holds what
  has landed of the widening (<LANDED>) and every closed level of the stack. No unit of waves 5
  and 6 is in it: <plans> are plans to you, as your row of rewrite/plans/widen/wave-7/ORDER.md
  section 8 says; a test of yours that needs one of them skips, naming it, and your unit is synced
  onto each when it closes."
- One unit's built tree (`proof-team-1`, `proof-green`, `proof-brown`): "Your worktree is cut
  from the commit <base>, the built tree of <unit>: its builder is done and its review is not, and
  below it stand the units it was cut from and the stack. Read that unit's code as your tree holds
  it; a name its review changes reaches you when your unit is synced onto it at its close.
  <plans> are plans to you, as your row of rewrite/plans/widen/wave-7/ORDER.md section 8 says."
- A join (`proof-team-2`, `docs-user-2`, `docs-user-3`): "Your worktree is cut from the commit
  <base>, a join of the built trees of <units, in order> (with the close-out batch <batch> on it):
  each of those units' builders is done and its review may not be. Read their code as your tree
  holds it; a name a review changes reaches you when your unit is synced onto that unit at its
  close. <plans> are plans to you, as your row of rewrite/plans/widen/wave-7/ORDER.md section 8
  says."
- The stack's top that holds `TP` (`proof-team-3`): the first sentence, with no plans, and after
  it (the tool's `--base-text`): "It holds next/tests/team/PASSED: the three proofs passed on the
  commit that file names. Below you stand proof-team-2, the round that built PT-3, hub-run and
  the batch co-skills-control-tests; nothing on your base is a plan to you."

**Each unit's own tests,** for the builder's line and the reviewer's and the confirmers' sets.
`pytest_set(key)` gives the test files of the key's lines of `paths.txt` (`own` and `hunk`) and
the spine. What differs:

| Key | Its set |
|---|---|
| `proof-team-1`, `proof-team-2`, `proof-team-3` | **`tests/team` is outside `testpaths` and is named by its path,** as `team-harness`' launch named it: the folder `tests/team` is added to the key's set, and the tool then leaves out the files inside it (a pytest line never names a folder together with a file inside it), so the harness's own tests and the earlier parts' scenarios run with the key's. The builder runs the line with `--durations=0`, outside the Bash sandbox for scenario 16. Added beside it: for part 1, `tests/unit/test_e2e_story_driver.py` (R1); for part 2, `tests/unit/test_e2e_story_legs.py` and `test_e2e_story_driver.py`, held unedited (`test_e2e_story_tier.py` is in its set by its hunk); for part 3 nothing (`tests/unit/test_skills_control_commands.py` is in its set by its hunk). The reviewer's and the confirmers' set is the key's own test files: `tests/team/test_proof_team_{base,tools,run}.py`; the six scenario files and `test_proof_team_leg.py`; `tests/team/test_proof_team_passage.py` and `tests/lint/test_proof_team_passage.py` |
| `proof-green` | `tests/unit/test_proof_green_checks.py`, the spine, and `tests/cross/test_proof_drivers__proof_green.py`: the provider is on its base |
| `proof-brown` | `tests/unit/test_proof_brown_checks.py`, the spine, and `tests/cross/test_proof_drivers__proof_brown.py`; `tests/cross/test_proof_green__proof_brown.py` first runs at the meeting with `proof-green` |
| `docs-user-1` | `tests/unit/test_gen_reference_pages.py`, `test_gen_reference_cmd.py`, the spine (its two lint files are in `tests/lint`), and `tools/check.py static`, whose `gen_reference` step no longer skips |
| `docs-user-2` | The spine (its two lint files are in `tests/lint`), with part 1's two files of `tests/unit` added by name (it has no line for them) |
| `docs-user-3` | The same two files, the spine (its lint file is in `tests/lint`), and `tests/cross/test_proof_team__docs_user.py`: both units are on its base |

No unit of the wave registers a command, adds an option, a schema, a hook rule, a status section
or a table row: no file that walks such a registry joins a set. The reviewer of `proof-team-2`
reads the three held files of `e2e-story` named above; the reviewer of `proof-team-3` reads the
skill's lint, `tests/lint/test_skills_control_files.py`.

**Each unit's table of breaks,** run with `rewrite/tools/run_breaks.py <key> <table>`:
`next/tests/unit/<key with underscores>_breaks.json` for each of the eight keys (`proof_green`,
`proof_brown`, `proof_team_1`, `proof_team_2`, `proof_team_3`, `docs_user_1`, `docs_user_2`,
`docs_user_3`): the form `make_unit_args_w5.py` checks against the key's `own` lines. A key with a
hunk in a file of a unit below it also runs that unit's table: `proof-team-2`, `proof_team_1`;
`docs-user-2`, `docs_user_1`; `docs-user-3`, `docs_user_1` (of which it turns one row) and
`docs_user_2`; `proof-team-1`, the table of `team-harness`, and `proof-team-2` and `proof-team-3`
those of `e2e-story` and of `skills-control`, where those units have one on the base.

**No real session.** No builder, fixer, reviewer or test of this wave starts a real `claude`
session, the Workflow tool or a proof's driver against the real platform; the checks of the two
proofs and `RN` are tested on a stand-in's records (`--claude <stand-in>`). Every real run is a leg
of `ORDER.md` 9 and the orchestrating session's.

**What else a builder of this wave must be told.**
- The first seven bullets of "Every unit" are this wave's and replace wave 4's first four; wave 4's
  two bullets for a unit that ships a workflow script or registers a command are left out: no key
  of this wave does either. The last four bullets are new (the generated reference pages; `-B`;
  the temporary folder; a cross test's skip).
- The owed column of its cuts row, word for word, as "what is owed when you meet <unit>".
- For the three keys of `proof-team`: `ORDER.md` 10.1 to 10.4. For `proof-green` and
  `proof-brown`: `ORDER.md` 10.6 and 10.7.
- For `docs-user-1`: it lands after two close-out batches that change `tools/check.py`; its sync
  merges them.

## 6. For the orchestrating session

1. **The cuts.** `ORDER.md` 8 gives each key its cut, its tree and what is owed at a meeting;
   `LAUNCH-NOTES.md`, "For the orchestrating session at a cut", what to read first. `docs-user-1`
   is cut at once; `proof-team-1` when the fix pass of `team-harness` is done.
2. **The triage,** `rewrite/findings/triage/widen-wave7.json`: `D33-30` to `proof-team-3`,
   `ORCH-7` to `docs-user-1`; `P3REQ-03` and `P3REQ-05` to `proof-brown` when `wf-feature` and
   `hub-state` have closed.
3. **The ledger.** PT-3 (M6; major; `RT` 2.4 has the text and the test) is entered now, and its
   round is cut so that it lands before `K`. PT-1 (E2), PT-2 (B5), DU-1 (B0), DU-2 (B6) are
   entered by the units that write them and taken by the spec round or `close-out`; PB-2 (K1, E4)
   only if leg B-R1 answers no.
4. **Wave 6's close** carries, for this wave: the keys of the units that build HC-2 and HC-4, and
   of the parts of `team-delivery`, `lint-close` and `flags-duties` (the After cells and the cuts
   table name the units); `RD` 5, items 2 and 5; `RS` R2 (a) to (c) for `lint-close`; that
   `proof-drivers`' lines of `paths.txt` leave `tests/e2e/proofs/green_checks.py` and
   `brown_checks.py` out; that no unit of wave 7 is given `verify.js`.
5. **The real runs:** `ORDER.md` 9, in its order; the first five rehearsals once the stack has
   landed; T-R4 before `proof-team-2` lands; D-R1 before `docs-user-2` lands; leg S before
   `proof-team-3` lands. The story run for `proof-team-2`, which changes story-path statements of
   the tier's driver.
6. **`TP`:** written by the orchestrating session alone, when `ORDER.md` 9 says M5 has passed; one
   line, `K`'s 40 hex.
7. **The job `team`'s `timeout-minutes`** if `pytest tests/team` passes 20 minutes on a leg of
   M5-a: a hunk of `team-harness`' job.
8. **`../PACKAGES.md`:** M5 is built by `team-harness`, `proof-team-1`, `-2`, `-3`; D2 by
   `docs-user-1`, `-2`, `-3`; the unit count is 106. Not edited here.
9. **The size cap** (D42): this wave ships 0.9 KB in the setup skill and at most 362 bytes in the
   plugin's `README.md`.

## 7. Without an owner

None. Every finding the wave's plans name has a package and a taker (`ORDER.md` 5 and 8). The two
ledger entries wave 5's close listed without packages (`widen-spec-round-2-C2-2`,
`widen-spec-round-2-C1-6`) are not this wave's.

## 8. Units moved, and what waits for what

Changes of `../ORDER.md`; no unit changed its wave.

- **`proof-team` is three units:** `proof-team-1` (After `team-harness` alone: cut when its fixes
  are done), `proof-team-2` (After `team-claims`, `team-records`, `team-handoff`, `team-mint`,
  `team-delivery`, `hand-commits`, the units that build HC-2 and HC-4, the batch `co-e2e`, and
  `proof-team-1`), `proof-team-3` (After `hub-run`, the batch `co-skills-control-tests`, the round
  of PT-3, `proof-team-2`, and the three proofs' pass). `close-out` left the After cell: its
  rounds bind the runs.
- **`docs-user` is three units:** `docs-user-1` (After nothing: cut at once; it lands after
  `co-load-tests` and `co-check-bound`), `docs-user-2` (After wave 6's builders and
  `docs-user-1`), `docs-user-3` (After `docs-user-2`, `proof-team-3`, and the three proofs' pass).
- **`proof-green`, `proof-brown`:** After `proof-drivers` alone, cut when its builder is done;
  `close-out` left the cell. The row says in one sentence how the two are split from
  `proof-drivers` by path.
- The head and the estimate say 106 units; the wave table says eight for wave 7 and when each
  starts; section 6 gained three rows for wave 7; chain 1 of section 8 names `proof-team-1`, then
  `proof-team-2`.

## 9. For the cutover

This is the last wave: no finding is triaged to a next one. What the cutover (CO2,
`rewrite/spec/packaging/cutover-steps.md`) needs to stand before step X0 is `ORDER.md` 11: the
three proofs passed on `K` and still standing by the diff rule; `TP`; `proof-team-3` and the three
keys of `docs-user` landed, each passage compared with its run; each proof's figures beside the
limits 1.0 ships with; PT-1, PT-2, DU-1, DU-2 written; the user's seven answers, above all the
check names of X4 and the tier; `CLAUDE_MP_PAT` replaced and checked by name and date before X5.

What each proof's pass and the documents' landing leave for it:
- **E3:** the prompt count, the escape rate, the agent starts of a wave and the cost, as figures
  (platform items 7, 21, 22); whether a count above 0 stays a failure (question 1).
- **E4:** the four runs' costs; the page's last paragraph on run 1's hand commit (question 4); run
  4 proves a hub to its wave's close, not a hub's `verify` and `release` (`ORDER.md` 10.6): a
  limit to show, or a longer run to order.
- **M5:** the job `team` green on a push that holds `K` (question 6); the leg `team`'s seconds a
  session; the check names for X4 (question 3). At X3 the root `next.yml` is deleted and the job
  runs from the promoted `ci.yml`: its first run there is read before X4.
- **The documents:** at X3 `tools/check.py` from the root runs `gen_reference --check`, which
  fails when it cannot measure; the reference pages are regenerated in the promotion commit if the
  move changes a source's path; `docs/migrating-from-rc.md` is `release-tools`'.
