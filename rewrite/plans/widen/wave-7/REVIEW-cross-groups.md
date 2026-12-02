# Wave 7: review across the planning groups

Written on 2026-12-02 by the cross-group reviewer, before any code of the wave is written. Only this
file was written. Paths are abbreviated as in `../ORDER.md`; also `SP` = `rewrite/spec`, `EP` =
`E/proofs`, `TT` = `T/team`, `SU` = `P/skills/setup/SKILL.md`, `TP` = `TT/PASSED`, `K` = the one
commit the three proofs pass on, `RP`, `RT`, `RS` = `RESOLUTIONS-{proofs,teamproof,docs}.md` here,
`PDR` = `../wave-6/proof-drivers.md`, `PG`, `PAGE` = `SP/packaging/proof-{greenfield,brownfield}.md`,
`O7` = this wave's `ORDER.md` (still the preparation's draft of 2026-12-01).

## 0. What was read

- The three group returns, whole: `rewrite/findings/results/plan-wave7-{proofs,teamproof,docs}.json`
  (`result.integrated`, with `result.review`: proofs 21 findings, 1 blocker, 8 majors, 20 fixed and
  1 for a person; teamproof 21, 1 and 10, 19 fixed and 2 for a person; docs 14, 1 and 3, 13 fixed
  and 1 for the orchestrating session).
- The 26 notes of `rewrite/plans/widen/launch/plan-wave7-close.json`, each taken as settled.
- The four plans: `proof-team.md` and `docs-user.md` whole, `proof-green.md` and `proof-brown.md`
  whole (each carries crossing interfaces in its sections 3, 4 and 8); `RP`, `RT` and `RS` whole.
- `../ORDER.md` sections 2 to 8; `../SHARED-FILES.md`; `O7` (draft); no `paths.txt` stands yet.
- `rewrite/findings/triage/widen-wave7.json` (two entries: `D33-30` to `proof-team`, `ORCH-7` to
  `docs-user`) and the ledger's entries for `D33-30`, `ORCH-7`, `P3REQ-02`, `-03`, `-05`,
  `d33-fix-2-C2-3`, `D36-9`, `ORCH-16`.
- For the crossing rows with other waves: `PDR` (01:13) in its sections 3 and 6;
  `../wave-6/RESOLUTIONS-team.md` (02:05) section 4; `../wave-6/{lint-close,docs-contrib}.md` where
  `docs-user` cites them; `../wave-5/release-tools.md` 3.5; `../wave-4/origin-refusals.md` 3.1;
  the close-out batches of `/Users/jmagady/dev2/vsdd-factory-units/.orch/co_batches.json` that
  name a file of this wave; `rewrite/tools/unit_scope.py`, which reads `paths.txt`.
- Checked in git: `df1669a3` is the top of the stack, 43 commits above `rewrite/v1`'s head, not on
  the trunk; at the trunk's head `V/doctor/checks_delivery.py` has no `mode`.

## 1. The interfaces that cross the groups

| Provider | Consumer | Interface | Stated alike on both sides |
|---|---|---|---|
| `proof-team` part 3 (3.6) | `docs-user` part 3 | After step 5 of `SU`, a `text` fence holding the one line `vsdd config set team.enabled true`; no `[team]` in `SU`; cross test `X/test_proof_team__docs_user.py`, `docs-user`'s | Yes: `proof-team.md` 4 Seams, `RT` 2.4 and 4 item 4, `docs-user.md` 4 Seams and `RS` 3.2 item 2 use the same words. The skip condition is WC7-19 |
| The orchestrating session | `proof-team` part 3, `docs-user` part 3 | `TP`, one line, the commit M5 passed on | Yes (`RT` 4 item 2; `RS` R3, R4) |
| `RP` 3.1 to 3.5 | `proof-green`, `proof-brown` | The driver's record N1 to N12, the pass rule, the scratch home, the rerun rule, the run order | Yes between the two: both plans cite `RP` and keep no list of their own |
| `RP` 3.3 to 3.5 | `proof-team` | The stamp-file method, one rerun rule, one run order (proofs' `needs_inside_wave`) | No: `RT` 3.3 keeps a rerun rule and an order of its own (WC7-1, WC7-7) and leg S's form of the method differs (WC7-9) |
| `proof-team` (3.6, `RT` 2.4) | `proof-brown` | The passage reruns no run of E4; E4 types `setup` in runs 1, 2 and 4 | Yes (`proof-brown.md` 8.2; `RP` 3.3, 3.4); E3 is not named (WC7-8) |
| `proof-team` part 1 (`RT` 2.3 R1) | `proof-team` (`RN`) | `RU.process_sandboxed` | One plan; the same need is asked another way by `PDR`'s PD-4 (WC7-16) |
| `proof-drivers` (wave 6) | `proof-green`, `proof-brown` | `RC.read`, `DRV`'s line, N3, N8, N9 (a, b), N10, N11, N12's `--until` | Not yet: WC7-5 |
| `team-delivery`, `hand-commits` and the builders of HC-1 to HC-4 (wave 6, note 18) | `proof-team` part 2 | `RT` 2.1's two promises; the rows of `RT` 3.5 | As `RT` 2.1 words them; HC-4's builder is named by wave 6's close |
| The same (wave 6) | `proof-brown` run 1 | The `hand:<12>` item of run 1's pushed commit at the wave and release perimeters | Not stated by either side: WC7-4 |
| `lint-close`, `docs-contrib` (wave 6) | `docs-user` | `SL.link_targets`, T18 with D16; `DL.count_problems`, `staging_problems`, `heading_problems`; `WAITS`' second row | Yes: `lint-close.md` 3.1, D16, T18 and `docs-contrib.md` 3.6 now hold them in the same words |

No plan of the wave registers a command, adds a row to a policy table or adds a row to a file
another plan of the wave also changes: the shared rows (`E/legs.py`, `e2e.yml`, `E/run.py`, the two
setup tests, for `proof-team`; `next/README.md`, `T/lint/checks.toml`, `SP/tables/lint-checks.toml`,
for `docs-user`) have one writer in the wave each. The files of the four units are disjoint by path;
the only same-name definitions are the deliberate copies of WC7-15. Bytes against D42: `SU` gains
0.9 KB (`proof-team` part 3), `P/README.md` grows to at most 1,600 bytes (`docs-user` part 1);
`proof-green` and `proof-brown` ship nothing.

## 2. Findings

### WC7-1 (major) The team proof's rerun rule is not the one rule of the three

`RP` 3.4 is "one rule for the three proofs": after a fix on `K2`, `git diff --name-only <the
record's commit> K2 -- next/plugins/vsdd-factory next/tests/e2e next/tests/doubles`, and a run
stands only when every printed path is on its proof's closed list of paths its sessions never
execute; "M5's in `proof-team.md`". `proof-team.md` 8 sends the reader to `RT` 3.3, which keeps an
open list instead: "M5-b again when the fix is in `WF/{story,wave}.js`, `D/`, a story gate,
`S/{claims,sync,handoff}*` or the story roster's files". No closed list of M5 exists. A fix in a file
M5-b's sessions do execute but `RT` 3.3 does not name (the survey and the checkpoint, the hook core
and the rules, `S/cmd_init.py`, which `make_team`'s clones run, the plugin's other agent files) leaves
M5-b's earlier pass standing, and "E3, E4 and M5 passed on one commit" would be claimed for a commit
M5-b never ran on. Also `RT` 3.3 says the runs "share the sign-in alone", where `RP` 3.5 names the
tree of `K`, the sign-in and the `uv` cache.

**Resolution.** M5-b follows `RP` 3.4: the close writes M5's closed list by path into THE ORDER OF
THE RUNS (for instance `WF/{ingest,multi,discover,maintain,spec,plan,brief,feature,verify,release}.js`,
`S/imports/`, `S/cmd_import.py`, `EP/`, `E/briefs/`, `E/smoke/`, the directories of `E/fixtures/`
but `story-ready/`, `E/sample-project/`, each read against what `RN`'s three sessions launch), and
`RT` 3.3's sentence is replaced by "M5-a again, whole, after any fix; M5-b by `RP` 3.4". A fix of a
check of `RN` alone is judged again with `RN --assert-only` on the kept directory, as `RP` 3.4 has it
for a checks file.

### WC7-2 (major) A fix or a tuning of the team leg after `K` makes E3 and E4 run again

Two files of `proof-team` lie in `RP` 3.4's diff and on neither proof's closed list (`proof-green.md`
8.2; `RP` 5.2):
- `E/team_run.py`, which neither `DRV` nor a session of E3 or E4 imports. Any fix of `RN` after `K`
  makes E3 and E4 run again, whole.
- `E/legs.py`. `RT` 2.3 and 4 item 8 plan to set `MINUTES["team"]` "after M5-b's cheap run", and
  M5-b runs on `K`. `DRV` imports `E/legs.py` (`PDR` PD-4 asks a public name for `LG._double_env`),
  so the file cannot simply join the closed lists, and the tuning is a change of a path both other
  proofs execute. `RT` 2.3's "settled before Y1 lands" cannot hold: nothing before `K` measures the
  wave session (R3 is `--only stories`).

**Resolution.** `E/team_run.py` joins the "each" row of `RP` 5.2 and E3's list. `MINUTES["team"]`
is set before `K` by a cheap run of the whole two-session run on part 2's tree (R3 without
`--only`), or its change after the proofs waits with part 3 and gets a written exemption like the
passage's (`RP` 2 item 8). THE ORDER OF THE RUNS says which.

### WC7-3 (major) PT-3 has no place before `K`, and after `K` it makes all three proofs run again

PT-3 replaces `_NOTICE_OFF` in `S/cmd_init.py` (M6). `proof-team.md` 1.1 cuts part 3 "when M5 has
passed and PT-3 has landed"; `RT` 1's build order reads "PT-3's round, then part 3, after M5 has
passed"; `RT` 4 item 3 only says "before part 3 is cut". Nothing puts PT-3 before `K`. Landed after
`K`, it is a change of a plugin module that every run executes (`vsdd init` under `setup` in E3 and
E4's runs 1, 2 and 4; every clone of `make_team` in M5): by `RP` 3.4 ("no Python module of the plugin
is on a list but the importer") E3 and E4 run again whole, and by WC7-1's rule M5 too. The notice also
breaks D33 today (step 5 shows it word for word to a person), which is one more reason to land it
first.

**Resolution.** PT-3's light round lands before `K`, beside the close-out's last rounds, and THE
ORDER OF THE CUTS says so; part 3 keeps `k:notice` and waits for `TP` only.

### WC7-4 (major) E4's run 1 is the first real run of the hand-commit review, and no plan says so

`RP` 3.1 N11 and `proof-brown` D2 bring run 1's new lint failure as one commit a person pushes
(WG7-proofs-3). Wave 6 notices such a commit "with team use on or off" (`../ORDER.md` 4,
`hand-commits`): T-NOTICE lists it at the wave and release gates, `team-delivery`'s part B puts
`hand:<12>` with its patch into the wave reviewer's prompt and holds the verdict open as
`coverage_missing` until the item is `checked` (HC-1, `../wave-6/RESOLUTIONS-team.md` 4 item 5), and
at the release B6 or HC-2 does the same if wave 6's close opens `verify.js` (its item 1). So run 1's
feature wave converges only if a real reviewer checks the item, which no rehearsal shows
(`proof-team`'s s34 holds HC-1 at the tool level, with no model). `proof-brown`'s EARLY CUT names no
row of `team-delivery` or `hand-commits`; B3's and B6's "failure means: owner" name G6a, G7, S3 and
W6 only, so a run that stays open on the item until its cap is sent to the wrong package; `RT` 2.1
even notes that "a release with a hand commit otherwise ends at the cap with a person".

**Resolution.** `proof-brown` 4 EARLY CUT gains, by name, `team-delivery` part B (HC-1:
`hand:<12>` in the wave's review prompt, `coverage_missing`) and whichever of B6 or HC-2 wave 6's
close builds; B3's owner column adds W3 (HC-1) and B6's W7 (B6 or HC-2) for a round left open on a
`hand:` item; THE ORDER OF THE RUNS adds a rehearsal, `DRV brown-ingest --until` the close of the
feature's wave, once `proof-drivers`, `team-delivery` part B and `hand-commits` are on one tree,
before `K`. The user's question on `PAGE`'s last paragraph (note 23) stays as listed.

### WC7-5 (major) The driver's record the checks read is not yet in its provider's plan

Every check of both proofs reads `RP` 3.1 through `RC.read`. `PDR`, as it stood at 01:13, takes
`RP` 3.1 as its contract in its head and makes `RESOLUTIONS-duties.md` part of the plan, but that
file does not exist yet (the duties group has a review of 01:59 and no resolutions), and its
sections 3.1 to 3.4 still lack the asked rows: N3 (no `commit` key in 3.2's table); N8 (`RC.KEEP`
is `("evidence/**/*.json",)`); N9 (a) (3.4: "Each but `hub` gets a bare origin", and D5 "Each proof
has a remote"); N9 (b) (script `green`'s phase `build` has no `session /vsdd-factory:drive` row);
N10 (no SARIF report, no `config set` rows); N11 (`commit` is no act of `DR.ACTS`: PD-2 is a finding
only); N12's `--until` condition for `brown-hub`. Without N3 `record` fails on every run of both
proofs and `RP` 3.4's diff has no base commit; without N8 `escape_rate` cannot measure; without N9
(b) `three_decisions` cannot pass. The plan is not integrated: these rows stay open for the
orchestrating session and wave 6's close, which carries `RP` 2 items 1 and 2.

**Resolution.** Wave 6's close writes the seven rows into `PDR` 3.1 to 3.4 before `proof-drivers`
is cut, and `../wave-6/ORDER.md` 1 and 2 as `RP` 2 item 2 words them; `proof-green` and
`proof-brown` are cut only from a tree whose `RC` holds them. If a row is refused, the check that
reads it is corrected in the proof's plan before that cut. N9 (a) is the user's question "E3 with or
without a remote" (note 23): both plans build its default, no remote, and `PDR` D5 is corrected to it.

### WC7-6 (major) The proofs' cross tests skip when they cannot measure, for ever

`proof-green.md` 4.2 and `proof-brown.md` 4.2: each cross test "skips, naming `proof-drivers` and
N3, while the record lacks `commit`". The skip does not end when `proof-drivers` is on the tree: if
the driver never writes `commit`, the cross test reports skipped on every stack and in the main
checkout, the gap first shows when `record` fails on the real run, and the remedy is a driver fix
and a new run. `docs-user` uses the loud form for the same kind of need (`RS` WG7-docs-13: "the skip
only while `L/docs_contrib_lint.py` is no file, a missing name an error").

**Resolution.** Both cross tests skip only while `EP/record.py` is no file; once it is, a record
without N3's `commit` (or any other row of `RP` 3.1 the test reads) fails, naming the row.

### WC7-7 (minor) Two orders of the three proofs' runs

`RP` 3.5: M5-a; then together M5-b, E3 and E4's runs 3 and 2; E4's runs 1 and 4 when M5-b has
ended; at most six sessions at once. `RT` 3.3, which `proof-team.md` 8 cites: "M5-a first ... Then
M5-b, E3 and E4 together", which is seven sessions with E4's four, over `RP`'s cap. **Resolution.**
THE ORDER OF THE RUNS takes `RP` 3.5; `RT` 3.3's paragraph is replaced by a pointer to it.

### WC7-8 (minor) The passage's exemption names E4 but not E3

`proof-team.md` 3.6 and `RT` 2.4 hold that the passage changes only lines no run of E4 executes,
because none types `setup` on an `unmounted` clone. E3's script `green` types `setup` too (`RP` 3.3;
`PDR`'s `SETUP`), on the recipe `empty`, which has no remote and is never `unmounted`; `RP` 2 item 4
asked for "E3 and E4's runs 1, 2 and 4". **Resolution.** 3.6's last sentence names E3 beside E4's
runs, so the exemption of `RP` 3.4 (note 10) covers every run that types `setup`.

### WC7-9 (minor) One scratch-home method, written two ways, and against note 22's default

`RP` 3.3, which `proof-green` and `proof-brown` 8.2 use, starts a run as `HOME=<D>/home DRV ...
--claude-home <D>/home/.claude` (`PB::_environment` sets `CLAUDE_CONFIG_DIR` from `--claude-home`,
so this is the same move as R1's `HOME=... CLAUDE_CONFIG_DIR=...`) and checks with `find` three
named files (`~/.claude/settings.json`, `~/.claude/CLAUDE.md`, the shim) against a stamp. `RT` 3.2's
leg S holds instead that nothing outside the scratch directory is newer than the stamp. "That is
the method of `proof-team`'s leg S" (`RP` 3.3) is so in name only: a write by `setup` to another file
of the person's configuration (`settings.local.json`, `agents/`, `commands/`) passes `RP`'s `find`
without being measured. And note 22 settles the default: the proofs sign in from the caller's home,
as the story tier does; a scratch `CLAUDE_CONFIG_DIR` is used only once R1 of `proof-brown` has
answered. **Resolution.**
One text, in THE ORDER OF THE RUNS: runs sign in from the caller's home; before each run that types
`setup`, `touch <D>/stamp`; afterwards a `find` over the person's Claude Code configuration
directory (settings, `CLAUDE.md`, agents, commands, plugins, the shim), excluding only the files a
session writes by itself (`~/.claude.json`, `projects/`, session folders), prints nothing; a
scratch directory, if R1 shows it signs in and it is chosen, is passed as `--claude-home` with
`HOME` beside it. `RP` 3.3, the two plans' 8.2 and leg S cite it.

### WC7-10 (minor) Sentences the settled notes overrule, still in the plans

- `proof-green.md` 8.1 and `proof-brown.md` 4.2 cut the unit "when `proof-drivers`' builder is done
  and `close-out`'s rounds have landed": note 2 cuts it when that builder is done; the close-out
  binds the runs.
- `proof-team.md` 4 and `RT` 4 item 6: part 1's early cut "if the close rules that early cut":
  ruled yes by note 17.
- `proof-team.md` 8 question 1 and `RT` 4 item 1 (who builds HC-1 and HC-4; the alternative of
  rewording `PT` 34 and 35): ruled by note 18; part 2's After cell names the builders as wave 6's
  close names them (today HC-1 and HC-3 in `team-delivery` part B, HC-2 by wave 6's close's ruling
  on `verify.js`, HC-4 with no builder yet). `../wave-6/RESOLUTIONS-team.md` 4 item 1's "a unit of
  wave 7 must be given `verify.js`" is void by the same note.
- `docs-user.md` 4 ("the earliest cut") and `RS` 3.2 item 4: "whether the three parts become units
  of their own is the close's ruling": ruled by note 16, and part 1 is cut at once.

**Resolution.** The close writes each part's plan file (note 24 c) from the ruled text.

### WC7-11 (minor) The leg's sanctioned hunks: note 19's list is shorter than `RT` 2.3

Note 19 sanctions "its hunks beyond the fence ... (`RT` 2.3): in `tests/e2e/legs.py` the row of
FLAGS, RUNNERS and runner(); one statement of `tests/e2e/tier.py::_run_leg`; the loop line of the
tier's test; `root_name` and `marker` in `tests/team/harness.py`". The integrated `RT` 2.3 has more:
L3's `MINUTES`, L4 (the "built legs" message of `refusals`), T1 (`_legs_requested`), a second
statement of `_run_leg` (T2 besides T3), R1 (`E/run.py`), Y2 (the header of `e2e.yml`), and part
3's S2 `PINNED["setup"]` and S3 `VALUE_WORDS`. T1 carries D9: without it `tier.py` with no `--legs`
runs `team`, and the story run of `../ORDER.md` 7 changes its booking. **Resolution.** The close
reads the note by its parenthetical and writes `RT` 2.3's lines whole (L1 to L4, T1 to T3, R1, U1,
Y1, Y2, H1, S1 to S3), each named by statement, and says so in `RESOLUTIONS.md`.

### WC7-12 (minor) The lines asked of `paths.txt` are not all in the form `unit_scope.py` reads

- `RS` R4 writes brace globs (`next/docs/{getting-started,...}.md`,
  `rewrite/spec/packaging/{reference-pages,documentation}.md`); `unit_scope.py` matches with
  `fnmatch.fnmatchcase`, which has no braces, so each would match nothing and every page would be
  `OUTSIDE` at the seal. `RP` 2 item 3's "the same five with `brown`" is prose.
- Each part is a key (notes 16, 17). The later parts change the earlier parts' files: `docs-user`
  part 2 the seven pages and `GR`'s run, part 3 `GR` (`WITHHELD = ()`), `getting-started.md`'s link
  line, `T/lint/test_docs_user_pages.py` (`dp::team_page`) and the breaks table; `proof-team` part 2
  `TT/walk.py` (`W.to`), `E/team_run.py` (`RN`'s checks), the rows of `TT/test_proof_team_{claims,
  setups}.py` and the breaks table; part 3 `TT/test_proof_team_tools.py` (`k:notice`). `RS` R4 says
  "R4's lines hold for all three", which `unit_scope.py`'s `who == key` cannot read, and no two
  units of a wave own one path. **Resolution.** One path or plain glob a line; the first part of each
  unit owns its files, a later part holds `hunk` lines on the files it changes, and the `*  any
  next/docs/reference/*.md` line (which the tool reads) stays.

### WC7-13 (minor) `docs-user` names its base "the trunk `df1669a3`"

`docs-user.md` 4 and `RS` 3.2 item 4 cut part 1 "from the trunk `df1669a3`". `df1669a3` is the top
of the stack (the worktree `fix-battery-import`), 43 commits above `rewrite/v1`, which is frozen at
`0cb20ebbb` until the landing. Cut from the trunk's head, part 1 would lack names it reads "at the
base", among them `checks_delivery.mode` (`dp::d38`). **Resolution.** The launch names the base as
the stack's top, or the trunk once the stack has landed, with the sentence note 24 asks for in place
of "Your worktree is cut from the trunk commit".

### WC7-14 (minor) Findings: two claims the triage file does not hold, one part nobody records

- `proof-brown` claims `P3REQ-03` (its E4 assertion, B8) and `P3REQ-05` part 9 (B11);
  `widen-wave7.json` assigns neither to any unit. Note 0 rules both parts to `proof-brown` and says
  `P3REQ-03` joins this wave's triage when `wf-feature` closes; `P3REQ-05` (status `open`, holder
  `hub-state`) needs the same line when `hub-state` closes. No other plan of the wave claims either.
- `D33-30`'s proposed resolution has three parts; `proof-team` builds part 2 and records "remainder
  for M6: part 1 (PT-3); for D2: the team page". `docs-user` claims only `ORCH-7` and names no part
  of `D33-30`, so the team page lands with no record against the finding. **Resolution.** The holder
  keeps the id (one unit an id); `docs-user` part 3's plan records "`D33-30` part 3, the team page:
  built here" in its outcome, and the close lists both lines of the triage file in `RESOLUTIONS.md`.
- Every other assignment matches: `D33-30` is in `proof-team`'s `findings_claimed`, `ORCH-7` in
  `docs-user`'s; no finding is claimed twice.

### WC7-15 (minor) The shared checks and the driver's record are copied by hand in both proofs

`RP` 3.2's `driver_ok`, `hooks_healthy` and `caps`, and `Check = namedtuple("Check", "name fn")`,
are defined in both `green_checks.py` and `brown_checks.py` ("each check file holds its own copy"),
with no test tying them: a later fix of one leaves the other proof stricter or looser. And both
tests write the driver's `run.json`, `proof.json` and `snapshots/` by hand "in N2 to N5's form",
where `PDR` 3.1 names one builder of the record, `RC.build`. **Resolution.** A cross test
`X/test_proof_green__proof_brown.py` (or one test in each) runs the three shared checks of both
files over the same records and asserts equal results; both test worlds build the driver's files
through `RC.build` once `EP/record.py` is on the tree.

### WC7-16 (minor) Public names of `E/` asked two ways

`proof-team` part 1 adds `process_sandboxed = _process_sandboxed` to `E/run.py` as its own hunk
(`RT` 2.3 R1) and builds the session's `PATH` "as `LG._double_env` builds it"; `PDR` writes PD-4, a
finding for E2, for public names of `RN._directory_problem`, `LG._double_env` and `LD._step_remote`.
Two plans meet one need of `e2e-story`'s files in two ways, and `RN` either imports an underscore
name or repeats `_double_env`. **Resolution.** One light round on E2 (or `co-e2e`, which already
edits `E/legs.py`) adds all four public bindings before `proof-drivers` and `proof-team` part 1 are
cut; R1 leaves `proof-team`'s lines, and `RN` imports `LG.double_env`.

### WC7-17 (minor) Close-out batches on files of this wave that the plans do not name

`co-load-tests` (cut) and `co-check-bound` (waits for it; "must have landed before `lint-close` is
cut") edit `next/tools/check.py`, where `docs-user` part 1 rewrites `_run_gen_reference`;
`co-skills-control-tests` (cut) edits `U/test_skills_control_commands.py` ("the setup keys read from
a fixed list"), whose `VALUE_WORDS` `proof-team` part 3's S3 quotes as the base holds it; `co-e2e`
edits `E/legs.py` (named by `proof-team`). By note 6 each batch lands first. **Resolution.** THE
ORDER OF THE CUTS lands `docs-user` part 1 after `co-load-tests` and `co-check-bound` (disjoint
functions: a sync merges); part 3 of `proof-team` re-quotes S3 from the tree that holds
`co-skills-control-tests`.

### WC7-18 (minor) The documents' run-bound passages and the real runs beside the proofs

`RS` R5 lists the passages a run settles (E4's runs and R1 for `getting-started.md`; P10-3 for
`running-the-pipeline.md`; leg S for `team.md`), and `RS` WG7-docs-12 notes that the proofs' plans
name no page. `RP` 3.5 allows no real session beside the proofs, yet two real runs of other plans
have no place: the recipe's run (note 13: a headless `claude -p "/vsdd-factory:maintain"`) and leg
S. The story tier's `pr` leg is rehearsed twice (`proof-green` R1 `--legs plain,pr`, `proof-team` R1
`--legs pr`). **Resolution.** THE ORDER OF THE RUNS places the recipe's run and leg S outside the
proofs' window, names after each run the passages of R5 to compare, and runs the `pr` rehearsal once
(green's R1 covers both).

### WC7-19 (minor) `docs-user`'s cross test can skip for ever

`X/test_proof_team__docs_user.py` "skips only while `SU` has no `text` fence with a line starting
`vsdd config set team.`". It is written by `docs-user` part 3, which lands with or after
`proof-team` part 3 and once `TP` stands; a fence written under another info string, or a line
changed, would make it skip rather than fail. **Resolution.** It skips only while `TP` is absent;
with `TP` present, no such fence after step 5 of `SU` fails, naming `proof-team` 3.6.

### WC7-20 (minor) Names that collide across the groups

- `GR` is `TT/gitread.py` in `proof-team.md` and `next/tools/gen_reference.py` in `docs-user.md`;
  `O7` 6 and `RESOLUTIONS.md` should not abbreviate either as `GR`.
- `team` is ci.yml's job (`pytest tests/team`, M5's "passes in CI", note 9) and, from part 2, a leg
  of `e2e.yml`'s job `story` (real sessions, booked 18 and 90 dollars). The user's question on the
  check names required at X4 (note 15) should say which `team` it means.
- In `T/lint/`, `docs-user` reads the design through `CK.design_path` loaded by path, as
  `../wave-5/release-tools.md` prescribes there; `proof-team`'s `l` reads it through
  `tests.design.design_path`, the handle release-tools gives `U/` and `TH/`. Both pass `ds::static`;
  one handle in `T/lint/` is the rule.

## 3. What can be built at once, and what in order

Each unit's cut point is the settled one (notes 2, 16, 17, 18); the trees are those of the plans.

**At the same time** (paths disjoint; no code of each other):
- `docs-user` part 1 (now, from the stack's top, once `RS` R1's tool changes stand, landing after
  `co-load-tests` and `co-check-bound`), `proof-team` part 1 (when `team-harness`' fixes are done,
  tree `T0`), `proof-green` and `proof-brown` (each when `proof-drivers`' builder is done, from its
  tree).
- `docs-user` part 2 (when wave 6's builders are done) beside `proof-team` part 2 (on `T3`) and the
  two proofs' units.
- `proof-team` part 3 and `docs-user` part 3 (after `TP`): built at once, the cross test running
  when both are stacked.

**In order:**
1. `docs-user` part 1, then part 2, then part 3 (each extends the earlier part's files).
2. `proof-team` part 1, then part 2 (on `T3`: `team-delivery` part B, `hand-commits`, the builders
   of HC-1 to HC-4), then part 3.
3. PT-3's light round on M6 before `K` (WC7-3); `co-e2e` before `proof-team` part 2;
   `co-skills-control-tests` before part 3.
4. `proof-drivers` with `RP` 3.1's rows (WC7-5) before `proof-green` and `proof-brown`.
5. `K` holds `proof-green`, `proof-brown`, `proof-team` part 2, wave 6 green with the close-out's
   rounds, PT-3; then the runs in `RP` 3.5's order; then `TP`; then `proof-team` part 3 with or
   before `docs-user` part 3.

## 4. For the cutover (note 25), as the groups leave it

Before X0: E3, E4 and M5 passed on `K` (M5's "passes in CI" as the user rules, note 23); `TP`
written; `proof-team` part 3 and the three parts of `docs-user` landed, each R5 passage compared with
its run; every proof's figures and the limits the user rules (the prompt count, the escape rate, the
tier) written where the close-out's limits stand, so that the user sees them first (`../ORDER.md` 7);
the check names of `team` and `git-floor` for X4 (note 15); `CLAUDE_MP_PAT` replaced and checked by
name and date before X5's release (the repository's CLAUDE.md). At X3, `uv run python tools/check.py`
from the root runs `gen_reference --check` (part 1 makes the step fail when it cannot measure), and
the root `next.yml` that carried the job `team` is deleted, so `team` then runs from the promoted
`ci.yml`.
