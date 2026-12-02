# Wave 7, group Team proof: seam review

One plan: `proof-team.md` (package M5), in three parts (part 1 on `T0`, the tree with `team-harness`;
part 2 on `T3`, with `team-claims`, `team-records`, `team-delivery` and `hand-commits`; part 3, the
passage of `SU`, after M5 has passed). Read with it: `../SHARED-FILES.md`, `../ORDER.md` 6 and 7,
`ORDER.md` here (sections 1 to 3; the row "Team proof"), the spec pages `SP/packaging/proof-team.md`
(`PT`), `SP/config/team.md`, `SP/skills/setup.md`, `SP/topics/team-use.md`, the T-JOIN row of
`SP/tables/team-checks.toml`, the M5 page of the ledger, and the plans the unit takes promises from:
`../wave-3/team-harness.md` with its launch notes, `../wave-4/{team-claims,origin-refusals}.md`,
`../wave-5/{team-records,origin-proof,hub-run,release-tools}.md`, and
`../wave-6/{team-delivery,hand-commits}.md`, which now stand (both written at 00:48, two minutes after
this plan) though the plan says "no plan yet" of both. The plans this group meets in the other two
groups were read where they touch it: `docs-user.md` (the team page), `proof-brown.md` (E4's typed
`setup`), and the two other reviews of this wave, `REVIEW-docs.md` and `REVIEW-proofs.md`, so that
the same seam is not given two answers. `paths.txt` of this wave does not exist yet. The code is the
trunk commit `df1669a32b9c`, read with `git show`.

**Verdict.** Part 1 fits the base once the run directory layout (WG7-teamproof-2), the reader of git
calls (7) and the run record the driver writes (3) are fixed in the plan. Part 2 cannot pass as
planned: three of its scenarios rest on script and gate changes that `hand-commits` leaves out and no
plan builds (1). The leg `team` changes the story tier's default run and its CI timing in ways the
plan does not handle (4, 5), and its hunks in `E/` go beyond what the fence names (6). Part 3 rests on
a claim about the base that the base contradicts: `init`'s notice, which `setup` shows word for word,
already names `[team]` and the line (9). Two seams are the same as findings of the other groups'
reviews and are given the same resolution here (10 = WG7-docs-1, 11 = WG7-proofs-7).

## What was checked against the base and the promises, and holds

- `E/tier.py::_run_leg` builds `["story", "--dir", <dir>, *legs.FLAGS[leg]]` and adds `--timeout`,
  `--tier`, `--claude`, `--claude-home`; `_measures` reads `<dir>/run.json` (`cost_usd`,
  `attempts[].agent_starts`) and the last `<dir>/attempt-*/report.json` (`failed`,
  `attempts[-1].cause`), not recursively. The record and report 3.5 gives `RN` satisfy that reader,
  and the per-clone directories `<dir>/a`, `<dir>/b` are not matched by its glob.
- `U/test_e2e_story_tier.py::test_flags_and_leg_of_round_trip` does iterate `legs.LEGS` and would
  fail on a leg whose `FLAGS` row is empty (`leg_of` of the defaults is `""`); the plan's change to
  its loop is the change that is needed. `test_list_legs_matches_the_built_legs` and
  `T/lint/test_e2e_story_workflow.py` (the matrix equals `--list-legs`) hold with `team` last in both.
  No other file at the base iterates `LEGS` or indexes `FLAGS`.
- `PB.run_attempt` calls `signal.signal`, so it can only run in a main thread: D3's child processes
  are needed. It uses `run_dir / "project"`, makes the plugin copy at `run_dir / "plugin"`, numbers
  attempts in the run directory, and appends to `run_dir / "run.json"`.
- `E/fixtures/load.py::load` takes a path as the overlay, refuses a directory that is not empty or
  lies in a work tree, builds the project in `directory` itself, and returns a summary dict.
  `REMOTE_ADDRESS` equals `team-harness`'s `ADDRESS`.
- `gitrun.subcommand` skips `-c`/`-C` pairs and every option, as 3.1 assumes.
- `S/cmd_init.py::_Team` gives `notice`, `remotes` and `team` with `use` in `on`, `off`,
  `unmeasured`, and `""` when no remote file was read. `vsdd config set` is person-only and
  `team-harness` holds `vsdd config set team.enabled true` working as a person (`tr:who`).
- `test_no_repo_hint_no_team_passage_no_rewrite` asserts `team.enabled`, `[team]` and
  `config set team` absent from every skill; the passage's line trips all but `[team]`, so the
  plan's change of that clause is needed. `skill_file_lines = 150` and D42's per-file cap leave room
  for 0.9 KB in a 7,009-byte, 50-line file.
- `hub-run` changes steps 4 and 7 and the `sh` block of `SU`; step 5 and the place after it are
  untouched by it.
- Of the promises: `CM.write(root, *, session_id, agent_id="", agent_type="", cwd=None,
  origin=<shipped>)` (`origin-refusals` 3.5); `claims.take`'s states, `elsewhere`
  `[{story, holder, at}]`, `claim_not_held`, M-HELD, M-SWITCH and `vsdd claim take <scope> [--cycle
  <id>] [-- note]` (`team-claims` 3.1 to 3.7); `vsdd claim release <scope> [--cycle <id>]`,
  `decide`'s `published` and `sync`, `sync.unpublished`, M-UNPUB, `cycles/<cycle>/red/<story>.json`,
  the checkpoint's `sync`, `not_pushed`, `uncommitted`, the mint (`team-records` 3.1 to 3.6, as
  rewritten at 00:48); `delivery.merged_by` as `{person, clone, how}`, `delivery.pushed`, `queued`,
  `metrics.elsewhere` of `gate wave`, `next` `{kind: "human", ...}` of a wave run
  (`team-delivery` 3.1 to 3.6); `metrics.hand_commits`, `hand.<12>.patch`, `hand:<12 hex>`,
  `delivery.hand_commits`, the packet's row (`hand-commits` 3.1 to 3.3). Every name the plan takes
  of them by name is spelled as they give it.
- No other plan of waves 4 to 7 writes under `T/team/`: `team-delivery` and `hand-commits` list it
  as not touched. No plan of this wave writes `E/legs.py`, `E/tier.py`, `SU` or
  `T/lint/test_skills_control_files.py` but this one.

## Findings

### WG7-teamproof-1 (blocker): scenarios 34, 35 and 38 rest on work `hand-commits` leaves out and no plan builds

`hand-commits` 1.3 leaves out, as HC-1 to HC-4: `wave.js` and `verify.js` naming each `hand:<12>` of
`g.metrics.hand_commits` with its `patch` in the review and ending `blocked` on `history_*` (HC-1,
HC-2); `story.js::takeGreen` keeping the unit's items (HC-3); and the green gate naming a hand commit
beside an inherited failure (HC-4). Its open question 2 says it outright: "Without them a wave or a
release with a hand commit ends at the cap with a person, and `proof-team`'s scenario 34 cannot
pass." `team-delivery` "plans no prompt" for `wave.js` (its 1.3). `PT` 34 asks that "the verdict
stays open until `hand:<sha>` is checked, and the reviewer was given its patch"; `PT` 35 that "green
fails naming the test and the commit"; `PT` 38 runs 34 and 35 again with team use off.
`proof-team.md` plans all three on `T3` ("with `team-delivery` and `hand-commits`") and does not
mention HC-1 to HC-4: built from this plan, s34, s35 and s38 fail on the tree they are planned for,
and M5 cannot pass.

Resolution. Before part 2 is cut, the orchestrating session rules who builds HC-1 (and HC-4; HC-2
for the release half of 34 and 39) and puts that unit in `T3`'s definition in section 1.1 and in the
EARLY CUT table; or it rules that s34 and s35 measure these clauses at the tool level only (the
verdict's open item, the patch file in the evidence folder, the gate's `failures` line) and `PT` 34
and 35 are reworded, which changes what the proof promises and is the user's to approve. Either way
the plan's fifth EARLY CUT row gains HC-1 and HC-4 by name, with the redo "s34, s35, s38".

### WG7-teamproof-2 (major): the run directories `<dir>/a/project` cannot be made from the signatures given

`RN` calls `make_team(<dir>, project=W.two_stories, team=True, root_name="project")` "so `<dir>/a`
and `<dir>/b` are run directories of `PB`", which needs A's root at `<dir>/a/project` and B's at
`<dir>/b/project`. But `team-harness` 3.1 has A's root come from the builder ("`project(directory /
"a")` gives A's root"; `_repo.make_project(d)` returns `d / "proj"`), and `root_name` is "read by the
one statement that names a clone's root", which is B's. `W.two_stories(directory) -> Path` is
`load(str(TWO_STORIES), directory, local=True)`, and `load` builds the project in `directory`
itself. So A's root would be `<dir>/a`, which is also A's `HOME` (`<directory>/<name>`): `PB` would
look for `<dir>/a/project`, which does not exist, and `find_project_root`, which stops below `HOME`,
would not find the root in a harness child that relies on it. In the scenarios that call
`make_team(project=W.two_stories)` with the default `root_name`, A and B would also sit at different
depths.

Resolution. Give the builder the name: `two_stories(directory, *, root_name="proj") -> Path` loads
into `directory / root_name`, and `make_team` passes its `root_name` to the project builder when the
builder takes it (or `RN` passes `project=functools.partial(W.two_stories, root_name="project")`),
and `make_team` refuses (`bad_root`) a builder whose root is not `directory / "a" / root_name`. Add a
case to `k:overlay` and `n:paths` that asserts `<dir>/a/project` and `<dir>/b/project` both exist and
neither equals its clone's `HOME`.

### WG7-teamproof-3 (major): the driver writes no run record per clone, so the roster run is silently a cheap run and the release's version check fails on the leg's artifact

`RN` goes to `PB.run_attempt` directly, past `E/run.py`, and 3.5 says nothing of what it writes
into each clone's run directory before an attempt. At the base `PB` reads all of these from
`run_dir / "run.json"`, and `run.py::_save_run_record` is what writes them:

- `tier`: `PB._environment` sets `VSDD_TEST_TIER` from `evidence_tier_of(run_dir)`, which is
  `"cheap"` when the file is absent; `_budget` takes `budget_usd` from the file, else the cheap
  row. `RN --tier roster` would therefore start three sessions at the cheap tier with a 6-dollar
  cap, and nothing in 3.5's check list (`tier_applied` is not there) would notice: M5-b's roster
  run, which open question 2 may make the proof, would pass without having run at the roster tier.
- `workflow`: `check_named_workflow_ran` judges the last attempt against `<plugin>/workflows/<the
  run.json key, else story>.js`. B's run directory holds two sessions, `story` then `wave`, under
  one key, so either B's wave session is judged against `story.js` and fails, or B's story session
  is never judged against `story.js` ("for each session `named_workflow_ran`" does not hold).
- `claude_version`: `PB._run_record`'s default writes `"claude_version": ""` with the first
  attempt. With `team` in the story matrix (part 2), `e2e.yml` uploads `~/vsdd-e2e` as
  `e2e-story-team`, which holds `team-1/a/run.json` and `team-1/b/run.json`; `origin-proof` 3.4
  `C tested --artifacts` reads every `run.json` below with that key and exits 1 on a value that is
  no `d.d.d`, and `release-tools` makes `release.yml` depend on it. The leg would fail every release.

Resolution. Before each attempt `RN` writes the clone's `run.json` as `run.py` does (tier,
`budget_usd`, `timeout_minutes`, `claude_version` from `RN.claude_version`, `workflow`), and its own
`<dir>/run.json` carries `claude_version` too. Run B's wave session in a run directory of its own
whose `project` is B's root (a symbolic link `<dir>/b-wave/project -> <dir>/b/project` keeps
`PB`'s layout; or `run_attempt` gains a `project=` option, which is `e2e-story`'s file and a named
hunk), so each session is judged by itself. Add `check_tier_applied` to the per-session checks.
`n:paths` asserts the keys of each clone's record; `n:checks` gains a roster case whose stand-in
reads `VSDD_TEST_TIER`.

### WG7-teamproof-4 (major): the leg's time limit and the tier's retry window are not sized for a 40-minute run

`RN` lists `--timeout MIN` but not what it limits (one session, the story pair, or the whole run).
`tier.py` passes `--timeout 12` (`ATTEMPT_MINUTES`) to every leg but `gate11` whenever `--within` is
given, and the `story` job of `e2e.yml` always runs `--within 50` under `timeout-minutes: 60`; the
retry starts only when twice the attempt minutes are left. The plan books the run at about 40
minutes over three sessions, and the story probe's own limit is 45 minutes cheap and 120 roster.
As planned the CI run either kills the whole run at 12 minutes (if `--timeout` limits the run) or
caps each session at 12 in place of the probe's 45 or 120 (if it limits a session), and `--within`
would start a second try with 24 minutes left for a run that needs 40.

Resolution. Say in 3.5 that `--timeout` limits each session, and give the leg its own attempt
minutes in the tier (the named statement `attempt_minutes = ...` of `_run_leg` reading a per-leg
table in `LG`, for example `MINUTES = {"gate11": 24, "team": <n>}`), sized from R3's measured
session times; state what the `story` job's `--within 50` and 60-minute timeout give the leg, or
give `team` a larger `--within` in its matrix row. Both are hunks in closed files, for WG7-teamproof-6's
ruling. `n:tier` gains the `--within` case for `team`.

### WG7-teamproof-5 (major): a leg in `LEGS` joins the story tier's default run, which section 7 of `ORDER.md` requires before any proof

`tier.py::_legs_requested` returns every leg of `LEGS` when no `--legs` is given. With `team` in
`LEGS`, the story run (the tier with no `--legs`, booked at 22 dollars cheap and 98 roster for six
legs) now includes M5's own run. `../ORDER.md` 7 asks, before any proof, that "the story run passed at
the roster tier and in pull-request mode": read with the new leg, M5's run must pass before M5 may
run. The weekly schedule and every `release.yml` call of `e2e.yml` would also run it (the spec allows
"before a release"; the booking does not count it). Two smaller effects: `legs.refusals` at the base
lists every leg of `LEGS` as a built leg of `run.py` with its flags, so `run.py`'s refusal would offer
"team ()" as a remedy it cannot run; and `e2e.yml`'s header still says "six legs over the one
driver", which PT-1 corrects only in the spec.

Resolution. Either keep `team` out of the default set (a statement of `_legs_requested`: the legs of
`RUNNERS` run only when named), with `ORDER.md` 7's "story run" read as the six driver legs and the
booking unchanged; or state that the story run includes `team` and move M5-b into it, which the close
rules. `legs.refusals`' message names only the legs without a runner. The `e2e.yml` header line
changes with the matrix row (same hunk).

### WG7-teamproof-6 (major): the leg's hunks go beyond the ones the fence names

The fence (`ORDER.md` 1, "Closed but for a named hunk") gives `proof-team` `E/legs.py::LEGS`, "the
line of `test_tier_refusals`" and the matrix of `story`. The plan instead changes `LEGS`, adds a
`FLAGS` row, `RUNNERS` and `runner()` to `LG`, changes `TI::_run_leg`'s `code = run_main(argv)`
(`E/tier.py` is closed: "`E/` outside the places named"), and changes the loop of
`test_flags_and_leg_of_round_trip`, not `test_tier_refusals` (which the plan does not need). Part 3
also adds two rows to `PINNED["setup"]` and needs words in `VALUE_WORDS` of
`U/test_skills_control_commands.py` (WG7-teamproof-14), neither named. The plan asks for the ruling
(open question 1), and its fallback (no leg; a job of its own below the marker) changes `n:tier`,
1.4 row 3 and the M5-b command line. A builder cannot build part 2 until one of the two is chosen.

Resolution. The planning close rules before part 2 is cut and writes the sanctioned hunks in
`paths.txt` by file and statement, including WG7-teamproof-4's and -5's statements if those are
taken; the plan drops the fallback it does not use. If the leg is refused, the job below the marker
takes `--within`/timeout values of its own and `origin-proof`'s `C tested` still reads its
artifacts (WG7-teamproof-3).

### WG7-teamproof-7 (major): the reader of git calls ignores every network command but three, so 23 and 40 can pass without measuring

3.1 makes a `Net` only when `gitrun.subcommand(argv)` is in `gitrun.NETWORK_COMMANDS`, which at the
base is `("ls-remote", "fetch", "push")`. `pull` is not there, so `bare_fetches(nets)`'s "every
`pull`" can never fire, and `unread(calls)` ("a network call outside 5.4's grammar") never sees a
`pull`, a `clone`, a `remote update`, a `remote show <name>` or a `fetch-pack`, because none is a
network call by that table. `PT` 40 ("no fetch with a destination under `refs/heads/`, none without a
refspec") and `PT` 23 ("no fetch, no listing of the remote") would then pass on a product that runs
`git pull` or `git remote update`, exactly the calls that move a local branch or contact the remote.
D4 ("the reader fails what it cannot read") does not cover a call it does not recognise. The table is
the right home for what the product passes through its network form, not for what a reader must
catch.

Resolution. `GR` keeps its own set of git subcommands that may contact a remote: `gitrun`'s three,
plus `pull`, `clone`, `remote` with `update`, `show`, `prune` or `set-head --auto`, `submodule`,
`fetch-pack`, `send-pack`, `archive --remote`, `ls-remote`. A call of the three is read by the
grammar; any other of that set is returned by `unread` and fails the scenario. Tie the set to
`gitrun.NETWORK_COMMANDS` by a test that the table is a subset of it. `k:reader` gains a `pull` and a
`remote update`, each failing, with the break "drop `pull` from the set".

### WG7-teamproof-8 (major): `no_refused_write` reads one code, and the product refuses such a write under others

D8 reads the literal `claim_not_held` in event lines and tool results. The units that build the
refusal spell a write to a unit another clone holds in more ways: `team-claims` 3.4 sets such a path
aside at the sync (`claim_held_elsewhere`); `team-delivery` D8 (TC-2) asks the claim before any
write at the checkpoint, so the store's `claim_not_held` is not reached there and `TC`'s `claim_lost`
line reports it; `claims.admit_claim` raises `claim_held` (M-HELD). With TC-2 built, a session that
tried to write the other's unit at its checkpoint leaves `claim_lost`, not `claim_not_held`, and the
check passes. `nothing_aside` covers the first case; the second is not covered by any check of 3.5.
The plan hands this on as a ledger entry (5.4 2) instead of measuring it, which is a check that passes
when it could not measure.

Resolution. Read the codes from one home: the claim refusal codes `team-claims` defines (`claims` or
its message table: `claim_not_held`, `claim_held`, `claim_lost`, `claim_held_elsewhere`), and fail
`no_refused_write` on any of them in a clone's event log, in a tool result of its transcripts, or in
the `problems` of `vsdd status --json` run on each clone after the run. `n:checks` gains a case for
each code. Keep the question to `team-claims`' planner (open question 4) for whether a store refusal
writes an event line, but the check no longer depends on its answer.

### WG7-teamproof-9 (major): `init`'s notice, which `setup` shows word for word, already names `[team]` and the line

At the base `S/cmd_init.py::_NOTICE_OFF` reads: "This state was written on another clone. If both
will run the factory, first turn team use on there: set enabled = true under [team] in its
.factory/factory.toml (vsdd config set team.enabled true, in your own terminal there)." Step 5 of
`SU` says "Show `notice` word for word". So the skill already shows a person the TOML line and the
command before M5 has passed. The plan's section 6 records `D33-30` part 1 ("K1 ships no passage")
as "confirmed at the base"; that holds for the skill's text but not for what it shows, which is what
`D33-30` is about ("If its text showed the line that turns team use on, people would be offered a
capability that has not been proved"). The T-JOIN row words the notice without the line. It also
breaks two of 3.6's premises: the passage shows the command "so `[team]` stays out of every skill",
yet the notice shown just before it carries `[team]`; and it tells the person to act "on the clone
the notice names", but the notice names no clone. Leg S would show both. The lint of part 3 cannot
see it, since it reads the skill's file.

Resolution. A finding for M6 (`cmd_init.py` is `team-core`'s and `team-sync`'s): until M5 has
passed, `_NOTICE_OFF` ends after "first turn team use on there." as T-JOIN words it, and the line
comes from the passage alone; a test of the notice holds it to T-JOIN's sentence. `proof-team`
records `D33-30` part 1 as not confirmed, with that finding, and rewords "on the clone the notice
names" as "on the clone that has the project" (`SP/config/team.md`'s words). If the orchestrating
session rules instead that the notice may carry the line, the passage reuses it (no second form) and
D33's "nothing a person reads names `[team]`" is amended by the user.

### WG7-teamproof-10 (major): the team page and the passage give the line in two forms (WG7-docs-1)

`docs-user` takes "the fenced `toml` block" of `SU`'s passage and its cross test
`X/test_proof_team__docs_user.py` "skips ... until `SU` has it"; `proof-team` 3.6 gives a `text`
fence holding `vsdd config set team.enabled true` and says "Same wave: no need by code, no cross
test". The cross test would skip for ever, and the page and the skill would show a person two
different instructions, which `ORDER.md` 2 forbids. The same seam is WG7-docs-1 of `REVIEW-docs.md`.

Resolution, as WG7-docs-1 gives it: 3.6's form stands. `proof-team` section 4 "Seams" names
`docs-user` P3 as the consumer of 3.6, with the cross test `X/test_proof_team__docs_user.py`, and
drops "no cross test"; the close writes the promise in `ORDER.md` 6. The PASSED file of WG7-docs-11's
resolution (`docs-user`'s `dp::team_withheld` reading `tests/team/PASSED`) is the same fact as
`l:not_yet`'s, so the two turn on one file.

### WG7-teamproof-11 (major): which E4 runs type `setup`, and whether the passage reruns them (WG7-proofs-7)

3.6 says "E4's runs 1 and 3 answer `none`, `legacy` and `ready`" and "E4's `setup` step is not run
again". `proof-brown`'s table types `setup` in runs 1, 2 and 4 (run 3 is the person's `vsdd import`),
and its rerun map reruns 1, 2 and 4 on any change to `skills/setup`. The substance of `proof-team`'s
claim holds for all four runs: none of them reaches `unmounted`, the only condition that runs step 5.
But the two plans give opposite answers to the question `ORDER.md` 2 asks them to settle, and the one
that reruns costs three runs and hours. Same seam as WG7-proofs-7.

Resolution. Correct 3.6 to "runs 1, 2 and 4, which answer `none`, `legacy` and `ready`, none
`unmounted`", and keep the reason. The close rules once that the passage's change of step 5 and the
fence after it reruns no E4 run, and `proof-brown`'s map gains that exception by name. Leg S stays the
real typing of the passage.

### WG7-teamproof-12 (minor): AS READ is stale; the promises of wave 6 now stand and answer part of question 4

The plan reads `team-delivery` and `hand-commits` as "no plan yet" and `team-records` at 00:05; all
three stand at 00:48. What they settle for this plan: `merged_by` is `{person, clone, how}`, `clone`
the clone record's `id` (so the run's `merged_by` check holds as written); `gate wave`'s
`metrics.elsewhere` is `[{story, holder, at}]` and a wave run's `next` is `{kind: "human", command:
"", args: {reason, stories}}`; `PT` 23 gains "a local delivery that rebases" (`d33-fix-2-C2-1`) and
`PT` 44 "a first push whose answer and fetch were both lost is measured at the branch's next push"
(`d33-fix-2-C2-4`), so s23 and s44 gain those cases. Also `PT` 23 asks for two cases, "with
`team.enabled` false, and again with no remote"; `U/test_story_ready.py`'s projects have no remote,
so running it under the wrapper gives the second case only.

Resolution. Correct AS READ and the fifth EARLY CUT row against those plans now rather than at part
2's cut; s23 names how the first case gets a remote (a `make_team` team with team use off running the
same story-ready walk, or an environment variable the builder reads), and s44 gains the first-push
case.

### WG7-teamproof-13 (minor): the driver skips `run.py`'s refusal rows

`run.py` refuses, before any session: a `claude` under the roster's floor, build drift
(`tools/build.py --check`), a sandboxed process (item 41) or a settings file that turns the sandbox
on, a plugin that does not validate the loaded project, and a cost over the total. `RN`'s refusals
(1.4 row 5) hold none of these, so a run in a sandboxed shell or on a drifted build starts three
sessions, fails as exit 1, and the tier runs it again.

Resolution. `RN` calls `run.py`'s rows 1, 2, 4 to 6 and 8 (the public names `origin-proof` already
uses: `RN.claude_version`, `build_drift`, `plugin_source`, `MIN_CLAUDE_CODE`; the sandbox and
validate rows by the same functions) once before the team is made and once per clone after, each an
exit 2; `n:refusals` gains a row each.

### WG7-teamproof-14 (minor): the passage fails the closed word list of the setup test

`U/test_skills_control_commands.py::test_setup_keys_are_the_replies` requires every backticked
snake-case word of step 5 to be a key of `init`'s replies or a word of the closed `VALUE_WORDS`. 3.6
adds `` `off` ``, `` `on` ``, `` `unmeasured` ``, `` `pr` `` and `` `required` ``: none is a key and
none is in the list, so the test fails. Section 8's "given what they ask" does not name the hunk, and
the file is closed.

Resolution. Name the hunk in section 2 and in the close's list: `VALUE_WORDS` gains the three values
of `team.use` and the two values of `delivery.mode` and `delivery.ci`, under a comment naming step 5;
or the passage writes those values without backticks. Either is checked by that test unedited
otherwise.

### WG7-teamproof-15 (minor): the measured skip of s16 can turn the CI job green without the scenario

s16 skips "on a bind that fails, for no other reason". In the job `team` the Linux leg runs in a
container where a bind can also fail for reasons that are not the sandbox; a skip there passes the
job, and "passes in CI" (D7) would hold with scenario 16 not run.

Resolution. The skip applies only outside CI: with `CI` set in the environment a failed bind fails
s16 with the daemon's output. `k:skip_reason` gains that case.

### WG7-teamproof-16 (minor): `l:brackets` reads the spec by path

`l:brackets` and `l:complete` read `PT` and the four check tables. `release-tools` 3.5 provides
`tests.design.design_path(rel)` for "a later test that reads a design file", and the rule of
`../wave-5/ORDER.md` (its row of tests that read `rewrite/spec`) moves every such read to it so the
tests hold after cutover step X3; its manifest lists `packaging` and `tables`. WG7-docs-8 is the
same point for `docs-user`.

Resolution. Read both through `tests.design.design_path`, as `release-tools` builds it; if that unit
has not landed when part 1 is cut, through `CK.design_path` at the base.

### WG7-teamproof-17 (minor): the rewording of 15 and 42 is a change to what the proof promises

D5 drops seconds from 15 and 16: 15's "the sync's time is measured, reported, and inside the
survey's budget" becomes "the survey that follows starts the run", which loses "measured,
reported". 42 keeps "answers `busy` inside its 60 seconds", which D5 says no scenario asserts.

Resolution. Keep 15's "reported" clause as an assertion on the sync's answer (the duration key it
returns), and say in D5 how 42 is held without asserting seconds (the product's `busy` answer, the
wait bounded by the harness). The rewording of a proof page goes to the close as a spec change of
M5, listed for the user with question 2.

### WG7-teamproof-18 (minor): `sessions_overlapped` measures processes, not runs; the overlay's oracle is read by no check

Two `claude` processes can overlap while the two story runs do not (one session's run ends before
the other's workflow starts). `PT`'s run asks for two deliveries "at the same time". And 3.4 gives
the overlay "one oracle", which no check of 3.5 runs, so a merged pull request that does not
implement its contract passes.

Resolution. Measure the overlap on what the product recorded: both `story.<id>` claims held at once
(the claims' `at` against the claim releases in the state branch's history), or the two run
records' start and end. Either add an `oracle` check per story, as the story probe has, or drop the
oracle from the overlay.

### WG7-teamproof-19 (minor): the early cut of part 1, and what makes M5 "passed"

`ORDER.md` 1.1 says a cut of `proof-team` before its After point "changes an After cell of
`../ORDER.md` 4 ... and no plan assumes it"; the plan's earliest cut of part 1 assumes it. D7 makes
"passes in CI" the job `team` on the first push (P10-11), which waits for the user's word, and lets
two local runs "stand in" until then, without saying whether the orchestrating session may write
`tests/team/PASSED` on the stand-ins. If not, part 3 and `docs-user` P3, and so cutover, wait on that
push.

Resolution. State part 1's cut as subject to the close's ruling, with part 1 and 2 cut as one on
`T3` if refused. Put the question to the user beside question 2: whether M5 passes on the two local
runs, with P10-11 confirming, or only after P10-11.

### WG7-teamproof-20 (minor): the session environment is not named exactly

3.5 gives the sessions "the double's variables of `Clone.env()`". That environment is closed and
holds `HOME=<dir>/<name>`, `PATH` with `TT/bin` first, `PYTHONPATH` (the clock) and
`GIT_CONFIG_GLOBAL=/dev/null`: passed whole, the session signs in from the wrong home and every git
call goes to the wrapper. Taken in part, the sessions run under the person's own global git
configuration (signing, hooks path), which the harness's clones never met; A's sample sets signing
off locally, B's clone does not.

Resolution. Name the keys: `GH_DOUBLE_STATE`, `GH_DOUBLE_PYTHON`, and the double's directory put
before the caller's `PATH`; add `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1` to each
session (or set `commit.gpgsign false` in B as the sample does in A). `n:paths` asserts the session
environment's keys from `command.json`.

### WG7-teamproof-21 (minor): smaller gaps in the scenario support

- The job `team` (`team-harness` 3.6) stops at 30 minutes; the plan measures the suite's time but
  gives no budget against that limit and no owner of the job's timeout if it is passed.
- s33 needs four free stories, s34 and s39 a release and a hotfix cycle; "Test support" names only
  `W.two_stories` and `_repo.make_project`. Name the builders (`U/wave_project.py`,
  `U/release_project.py`, `team-claims`' `U/_team_claims.py`), called on a clone's root.
- s32 runs `W.to(delivered)` "on A and B at once"; `W.to` is a sequence of steps, some of them
  in-process calls of `U/delivery_fixtures.store_pass`, which also write with the test's clock, not
  B's. Say how two are run at once (one thread a clone, each step that runs a command through
  `start_vsdd`), and that in-process writes are not held to B's clock.

## What can be built at the same time, and what must wait

The group has one unit. Against the other groups, `proof-team`'s part 1 and part 2 touch no file of
`docs-user`, `proof-green` or `proof-brown` and can be built beside them. Inside the unit the three
parts are in order: part 1 on `T0` (after `team-harness`'s fixes, and only on the close's ruling,
WG7-teamproof-19); part 2 on `T3`, which must also hold the builder of HC-1 and HC-4
(WG7-teamproof-1) and the leg ruling (WG7-teamproof-6) before it is cut; part 3 only after M5 has
passed, with `tests/team/PASSED`. `docs-user` P3 waits for part 3 (WG7-teamproof-10). The M6 notice
change of WG7-teamproof-9 lands before part 3. Leg S and the E4 ruling of WG7-teamproof-11 are on
part 3's commit.
