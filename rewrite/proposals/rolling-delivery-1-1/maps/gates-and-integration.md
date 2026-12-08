# Map: gates and integration

A reader's map for the designer of rolling delivery (release 1.1). Area: what the wave gate and the
other gates measure and when, the delivery at the reviewed head, and the integration risk between them.

Nothing here proposes a change to 1.0. Where a page or a function of 1.0 would have to change, it is
written as a change of 1.1.

## 0. How to read this file

- `R/` is the repository root of the 1.0 rewrite. Product paths are under `R/next/plugins/vsdd-factory/`;
  the Python package is `R/next/plugins/vsdd-factory/py/vsdd/`, written below as `vsdd/`. Specification
  pages are under `R/rewrite/spec/`, written as `spec/`. The first design is `R/rewrite/history/design-v1/`.
- What I read stood at the repository head `d66579128a91`. For `R/next` and `R/rewrite/spec` that head is
  byte for byte the landed trunk `5ea4ac367c9a` the owner's row names (I compared the two with a git
  diff: no difference, and no uncommitted change in either folder). Line numbers are of that state.
- I read code; I ran none of it. Every sentence marked **(inferred)** is a conclusion I drew from the
  code or a page and did not see run.
- "Target" is the branch a story is delivered to: `[branches].integration` (default `develop`), or
  `hotfix/<version>` in a hotfix cycle (`vsdd/state/worktrees.py::target_of`, line 607). "Integration
  head" is that branch's commit at the moment a gate reads it.
- The word "integration" needs care. In 1.0 `vsdd gate integration` is a **hub-only** gate (section
  1.8), and it is not what the owner's text means. The owner's "integration check on develop"
  corresponds, in a single project, to what 1.0 calls the **wave gate** (section 1.4), whose clerk step
  is named `integration-r<k>`. I write "integration measure" for the thing 1.1 must have, and use the
  gates' own names for what 1.0 has.

What I read whole: `vsdd/gates/gate_wave.py`, `gate_integration.py`, `fixstories.py`, `gate_red.py`,
`gate_green.py`, `cmd_gate_wave.py`, `delivered.py`, `treejob_lanes.py`; `vsdd/delivery/deliver.py`,
`checks.py`, `local.py`; `vsdd/state/admission.py`. What I read in the parts named in section 4:
`gatelib.py`, `gate_release.py`, `gate_sweep.py`, `treejob.py`, `hubgate.py`, `schedule.py`, `jobs.py`,
`delivery/pr.py`, and several state modules. The pages I read are listed in section 4 too.

---

## 1. What 1.0 does

### 1.1 What a gate is

- A gate is one measurement the tool makes and records (`spec/topics/gates.md`). There are eleven gate
  names: `red`, `green`, `demo`, `spec`, `plan`, `wave`, `release`, `ingest`, `contracts`, `integration`,
  `sweep`. The page states the count as a fact (it says "are eleven" once and "stay eleven" three
  times); I did not look for a test that holds the count **(inferred: one does)**.
- Every command a gate runs comes from project configuration (`[commands]`): no gate names a toolchain.
- A gate never measures in the caller's process. The command attaches to a detached job keyed by
  command words, subject and commit (`vsdd/gates/jobs.py::job_key`, line 525: the first 16 hex of the
  SHA-256 of the three, newline-joined). One job a key: a second call with the same key joins the job
  that runs. A result made for another run is not served: `gatelib.serve_own_run` (line 536) attaches
  once more and strips the private `run` key.
- At most `limits.parallel_gates` job workers run at once in a clone (default 4; `jobs.py::_take_slot`,
  line 696, slot files under the job store). A job may run `limits.gate_minutes` (default 60 minutes;
  `jobs.py::_resolve_limit`, line 618). Time spent waiting for a slot is outside that limit.
- Every gate writes an evidence record, one per gate and commit:
  `.factory/local/evidence/<subject>/<gate>.<sha12>.json`, with a log and the JUnit report beside it
  (`vsdd/state/gate_evidence.py::evidence_write`, line 103; cap 8,000 bytes). Evidence is **not
  tracked**: it stays on the clone, and it is removed when its unit closes
  (`gate_evidence.py::evidence_drop`, line 75; called for a story by
  `vsdd/state/checkpoint.py::apply_assessment`, lines 147-148, and for a wave by
  `vsdd/state/surveys/wave.py::checkpoint_closure`, line 231). What survives, and what travels to
  another clone, is the tracked closure record (`spec/records/closure.md`).

### 1.2 The story's gates measure the story's own head against its recorded base

- **Where a story starts.** `vsdd/state/admission.py::admit` (line 88) cuts the story branch "from the
  target head read at that moment": `worktrees.target_of(...)` (admission.py lines 141-142) answers the
  branch and its commit; `record_base` (line 211) writes them as `delivery.branch` and `delivery.base`
  in the story's closure. `spec/topics/worktrees.md` says what follows from it, in these words: "The
  descent check every gate and delivery make, the red gate's comparison report and the green gate's diff
  all use the recorded commit, never a branch name, so stories delivered meanwhile do not change what a
  story is measured against."
- **The one path.** `gatelib.measure` (line 384) resolves the story (`resolve_story`, line 251, which
  calls `admission.require_story`, line 227: the story is in the live run given, its worktree is on its
  branch and descends from the recorded base), refuses a dirty worktree with no record written
  (`_dirty_result`, line 475), serves a passing record at exactly this head (`_cached`, line 489), else
  attaches the job. The worker (`work_context`, line 569) measures under the lock
  `gate-<story>.lock`; a head that moved while the gate ran is a failure with no record
  (`_measured`, lines 622-628).
- **Red** (`gatelib._red`, line 843; `spec/commands/gate-red.md`): the new tests, which are the test
  identities missing from the report at the story's **base**, fail on assertions, and at least half of
  the non-exempt ones are red. The base report is measured once per base commit in a detached tree and
  kept as `.factory/local/evidence/_base/<base12>.xml` (`gatelib._base_cases`, line 770). A passing red
  record freezes the new tests (file and SHA-256).
- **Green** (`gatelib._green`, line 1247; `_green_commands`, line 1628; `spec/commands/gate-green.md`):
  static checks first (a red record exists; every frozen file has its recorded hash; no `VSDD-STUB`
  marker in a source file; the checks the story's kind requires are configured). Then every configured
  command of `GREEN_COMMANDS` (line 1624: `build`, `test`, `lint`, `format_check`, `ui_check`,
  `docs_check`) runs **in the story's worktree at the story's head**. The suite passes on exit 0 and a
  report with no failed case; every frozen test must have run and passed. With a cycle baseline, only
  what the baseline does not list fails (`_with_baseline`, line 1376; `spec/records/baseline.md`,
  "Judgement"). The record carries the `git patch-id` of the diff base..head and the diff patch.
- **Demo** (`vsdd/gates/gate_demo.py`, not read): delivery asks its registered function at row 10.
- **What the three do not see.** They never read the target branch. Anything delivered to the target
  after the story's base was read is outside every story gate of that story.

### 1.3 Delivery: the merge at the reviewed head, and what refuses

`vsdd story deliver` is "the only merge onto the integration branch" (`spec/commands/story-deliver.md`).
The whole delivery runs in the job's worker (`vsdd/delivery/deliver.py::work`, line 77), so a killed
call loses nothing.

**The rows, in order** (`deliver.py::_deliver`, line 148, and `_after_run`, line 169; every text is built
in `vsdd/delivery/checks.py` and nowhere else). The first row that fails is the answer; from row 2 on
every outcome is recorded in the story's closure (`_remembered`, line 482).

| Row | What must hold | Where |
|---|---|---|
| 1 | a story closure exists in an open cycle | `checks.closure_in_open_cycle` |
| 2 | the story is in the live run given | `checks.story_in_run` |
| team | the opening sync, the mode, this clone holds the claim | `delivery/team.py::refusal` (not read) |
| 3 | the worktree is at the recorded path, the branch descends from the recorded base | `checks.admission` -> `admission.require_story` |
| 4, 5 | the delivery mode; the merge strategy is `squash` or `merge` | `checks.mode`, `checks.strategy` |
| 6 | the story worktree is clean, by the gates' one rule | `checks.clean_worktree` |
| 7 | a passing red or re-freeze record between the base and the head (kinds with a red gate) | `checks.red_record` |
| 8 | green evidence covers the head: a passing record at the head, or one whose patch id equals the head's | `checks.green_record` -> `gate_evidence.evidence`, line 345 |
| 9 | a converged verdict covers the head; one at an ancestor is `review_stale` (a state, not a refusal) | `checks.review_state`, line 228 |
| 10 | the demo gate holds | `checks.demo_holds` |
| 11 | governed delivery: the files can be listed, no `merge.<story>` decision rejected, a person's approval where owed | `delivery/governed.py::measure` (not read) |
| 12 | the target branch exists | `checks.target_exists` |
| 13 | git and the project's hooks take the merge commit | `local.merge_story`, `local.commit_staged` |
| 14 | the target did not move five times; the story branch did not move twice | `deliver.TARGET_ATTEMPTS`, `checks.target_moved_refusal`, `checks.story_moved_refusal` |
| 15 | the delivery lock was had | `checks.lock_refusal` |

**Local mode: the merge** (`deliver.py::_under_lock`, line 299). Under the file lock
`.factory/local/deliver.lock` (`local.LOCK`, line 36), waiting at most what the job has left and never
more than 900 seconds (`local.lock_wait`, line 480):

1. read the target's head `old`;
2. prove `.worktrees/_integration` is the tool's own worktree (`gate_wave.integration_is_ours`) before
   anything resets it, then force it, detached, to `old` (`worktrees.set_integration`, line 552);
3. bring the story commit in **by its id** (`local.merge_story`, line 235: `git merge --squash <head>`,
   or `--no-ff --no-commit`), then commit with the message `<id>: <title>` and the trailer
   `Factory-Story: <id>` (`local.commit_staged`, line 246). The project's `pre-commit` and `commit-msg`
   hooks run; `pre-merge-commit` never does;
4. write the intent file `.factory/local/delivery/<story>.json` (`local.write_intent`), so that a kill
   after the merge commit is adopted by the next call and never merged twice (`deliver.py::_adopt`,
   line 718);
5. read the story branch again: if it is no longer the head that passed the rows, reset and run the rows
   once more, and refuse on a second move (lines 397-408);
6. move the target from `old` to the new commit and from no other head (`local.move_branch`, line 347:
   `git update-ref refs/heads/<branch> <new> <old>`, or `git merge --ff-only` in the checkout that holds
   the branch). A target that moved meanwhile sends the loop back to step 1, five times at most;
7. record `delivery.merged_sha`, `delivery.head` (the reviewed head) and `delivery.patch_id` in the
   story's closure (`_remember_merged`, line 541); write the `pr.merged` event; flush; remove the
   worktree and delete the branch while it still sits at the delivered commit (`_cleanup`, line 773).

A **textual** conflict resets the integration worktree, merges the target's head into the story branch
(`local.merge_in`, line 258) and answers `conflict`; the story script's repair step and a scoped review
follow. A merge that is textually clean is committed as it is.

**Pull-request mode** (`vsdd/delivery/pr.py`; the default mode). The same built rows, then: push the
story branch; open or adopt the pull request; where `delivery.ci` is `required`, wait for the host's
checks (`pr.py::_ci_wait`, line 651; `fail` answers `ci_failed`); merge at the host with the reviewed
head matched, under the delivery lock from the last read of the pull request to the merged record, not
across the CI wait (`_waited_and_merged`, line 546). The story branch is brought up to date **only when
the host says the pull request conflicts** (`_updated`, lines 787-789). Its rebase form is kept only when
every commit keeps its patch id and every frozen file is the same blob (`_rebase_kept`, line 950); after
a kept rebase the tool runs **`commands.build` only** (`_run_build`, line 1051), and the green evidence
and the verdict stand by patch id. The page says so in its own words (`story-deliver.md`, "Verdict
binding"): "After a clean rebase the patch id is unchanged, so both still hold and the tool runs the
build command only".

**What delivery does not do, in either mode.** No configured command — not the build, not the suite, not
lint — is run by the tool on the commit the merge produces. In local mode the merge commit is made and
the target moved. In `pr` mode the tool reads the host's check states and does not know what the host's
CI ran, or against which state of the target **(inferred: a host's checks are started for the pull
request as it stood when they were triggered; the tool starts no new check when the target moves)**.

### 1.4 The wave gate (`vsdd gate wave`)

Syntax: `vsdd gate wave --wave <id> [--settle] [--repo <name>] --run <id>`; no `--only`
(`vsdd/gates/cmd_gate_wave.py`). Called by a clerk, in the step `integration-r<k>` of the wave workflow.
Exit 0 on `pending` or `passed`, 1 otherwise, 2 for what the caller caused.

**The command's path** — `gate_wave.measure` (line 157) and `_measure` (lines 183-272), in this order:

1. `_configuration`; `_site_of` (at a hub, the member; section 1.4.9); `_part_subject` (`W-NN`, or
   `W-NN.<repo>` at a member).
2. `_run_cycle`: the run must be live; its cycle is the gate's cycle.
3. `_check_wave` (line 564): the wave is a key of the plan closure's `waves` map; it is not closed; and
   **it is the open wave** — `admission.open_wave` (line 72), the first wave in id order whose closure is
   not `closed`. Any other wave is refused: `the wave <W> is not open (the open wave is <X>)`.
4. `_require_commands`: `commands.test` and a `junit:` report path are configured.
5. `_settle` (line 637), only with `--settle`: every undelivered member whose blocking decision is open
   moves to the following wave together with its undelivered dependents inside the wave, unless a
   delivered member (or one another clone holds) depends on it. The move is `schedule.move_stories`
   (`vsdd/gates/schedule.py`, line 375), which rewrites the plan closure's `waves` map, creates a trailing
   wave after the last one, and notes each mover in the closure's `moved` map. The moved ids ride in
   `metrics.moved`.
6. `_pending` (line 705): every member (`_members_of`, line 541, the plan closure's `waves[<W>]`) whose
   position is not `delivered` and whose closure is not `descoped`. `delivered` means the story closure
   holds `delivery.merged_sha` (`vsdd/state/story_unit.py::ladder`, lines 174-189). **While this list is
   not empty the gate measures nothing**: it answers `ok: true, passed: false`,
   `error: "stories not yet delivered: <ids>"`, `pending: [<ids>]`, and names the holder of a story
   another clone holds (`_elsewhere`, line 685; team use only). No job is started, no record is written.
7. `_target` (line 742): the target branch and its head now — `worktrees.target_head` (line 262): the
   local branch in local mode, the fetched remote-tracking head in `pr` mode.
8. `_wave_base` (line 760): the base of the measurement. The wave closure's stored `delivery.base` when
   there is one; else the `delivery.base` among the wave's stories that is an ancestor of all the others
   (two diverged bases are refused); with no story, the head. The head must descend from it.
9. `hand_of` (line 289): the hand commits of the range (section 1.4.7). A range that is `rewritten` or
   `unmeasured` refuses the gate for the run.
10. `_table()`: the check rows load now, so a broken row is a loud gate failure and never an import error.
11. `_cached` (line 836): a **passing** record at this head whose check table is today's is served
    without measuring again; a round is still written for this run. A failing record is never served.
12. Otherwise the job: `JobSpec(command="gate wave", subject=<part>, commit=<head>, work=gate_wave:work)`.
13. `_finish` (line 392), in the command and with the calling run: on a pass, draw the rotation
    (section 1.4.6) and store it in the round; on a failure, write and admit the fix stories
    (section 1.4.5).

**The worker** — `gate_wave.work` (line 901) and `_measured` (line 924):

- `gatelib.integration_under_lock` (gatelib.py line 1746) takes `deliver.lock`, waiting at most 120
  seconds (`gate_wave.LOCK_WAIT`); a busy lock is answered, not raised: `a delivery holds
  .worktrees/_integration; run the same command again`. Under the lock it proves the integration
  worktree is the tool's (`integration_is_ours`, line 1089: absent, or a registered worktree of this
  repository on a detached head; anything else is refused with the remedy a person runs), drops this
  job key's stale `_tmp-*` trees, and forces the worktree to the head.
- **The lock is held for the whole measurement and through the last write** (the `with` block encloses
  `_measured`). The page says why: "so a delivery cannot interleave with a measurement"
  (`spec/commands/gate-wave.md`).
- `stories` = the wave's delivered members as story units (`_delivered_units`, line 1140).
- `_prime_baseline` (line 1891): when the cycle has a baseline, the reference is the suite's report at
  the wave's **base** (`_reference_of` -> `gatelib.base_cases`), and `own` is the union of the wave's
  stories' red-record tests (`_own_of`, line 1941; see section 4, observation B).
- `treejob.run_checks` (`vsdd/gates/treejob.py`, line 197) runs the due checks: commands in different
  trees at once, one tree's commands in table order. A check whose commands ask their own tree get a
  detached worktree `.worktrees/_tmp-<check>-<job key>` at the measured head (`treejob.OWN`,
  `_plan_of`, line 263).
- Then, still under the lock: the diff patch base..head, the evidence record, the round.

#### 1.4.1 The check table

`gate_wave.CHECKS` (lines 87-97), in report order:

| Check | Due when | Runs | Passes when | Fix group |
|---|---|---|---|---|
| `suite` | always (`_suite_due`) | `commands.test` in the integration worktree; the old report is deleted first | exit 0 and no failed case in the JUnit report; with a baseline, no failure the baseline does not list (`_suite_judge`, line 1835; `_suite_baseline`, line 1963, which reruns the suite once to tell a flaky test from a new one) | `integration` |
| `lint` | `commands.lint` is set | `commands.lint` | exit 0; with a baseline, no new finding (`_lint_judge`, `_lint_baseline`) | `integration` |
| `build` | `commands.build` is set | `commands.build` | exit 0 (`_build_judge`) | `integration` |
| `mutation` | `commands.mutation` is set **and** the range base..head changed a file of a module of the module map (`vsdd/gates/checks/mutation.py::_due`, line 86) | the command, in a worktree of its own at the measured commit | every module the range touched reaches `mutation.kill_rate` for its criticality; an untouched module is not judged; a changed source file in no module fails | its own |
| `fidelity` | `commands.fidelity` is set, or the wave holds a `facade` story or a `clone-fidelity` harness story (`checks/fidelity.py::_due`, line 20) | `commands.fidelity` | exit 0 | its own |
| `ui` | a delivered story of the wave has `ui` (`checks/ui.py::_due`, line 16) | `commands.ui_check` | exit 0 | its own |
| `flags` | per `vsdd/flags/tree_checks.py` (not read) | — | — | its own |

A due check that cannot measure fails with a finding. A failing check is reported with the others.

#### 1.4.2 The evidence record

`_measured` (lines 977-995) writes `.factory/local/evidence/<part>/wave.<sha12>.json`: `gate`, `subject`,
`sha` (the head), `passed`, `patch_id` (of base..head in the tree), `flaky`, `diff_patch`, `base`,
`table` (the check names), `checks` (what each judge wrote), `skipped` (each check not run, with its
reason), `failed` (the capped failure lines); the log and a copy of the JUnit report beside it. A store
that refuses the record is answered as a gate not attempted, and no round follows.

#### 1.4.3 The round in the wave's closure

`_round_write` (line 1294): one `closure_update` of `cycles/<cycle>/units/wave.<part>.json` a
measurement. The entry `stages.gate-r<k>` holds `state` (`done` or `failed`), `sha`, `at`, `run`,
`round` (counted **per run**: one more than the run's entries), `stories` (the delivered ids), `failed`,
`needs` (`security`, `ui`), `findings` (of a failed round, cut: at most 8, each with key, severity,
category, scope, owner, the location path, 80 characters of title, the `spec_ref`, the repro kept to 512
characters, and `grounded` where carried — `_cut_findings`, line 1487), and, stored by the command, the
`holdout` seed and contracts and the batch count. An entry of the same run at the same head is replaced
under its number. The closure's `delivery.base` and `delivery.branch` are set once (`setdefault`).
`flaky` is the union. Past rounds shrink oldest first so the record stays under the closure cap of
16,000 bytes (`_trim_rounds`, line 1383; the page says about 36 rounds fit); a round the store refuses
even trimmed is a failed gate, `the wave round was refused: <code>`, never a crash.

**Who reads the rounds.** `gate_wave.review_rounds` (line 1516) hands them, in order, to:
(a) the tool's verdict at the `wave` perimeter — a pass there takes the round with its run and number
(`spec/topics/verdicts.md`, "What the tool rebuilds"; code in `vsdd/state/verdicts.py`, not read);
(b) the wave's close rule (section 1.5);
(c) the hand-commit range's start (`vsdd/state/handcommits.py::_round_sha`, line 914).

#### 1.4.4 The baseline measure

The measured gates "fail only on what is new against" the cycle's baseline (`spec/records/baseline.md`).
At the wave gate the reference is the suite's report at the wave's base; a baseline that cannot be
applied fails the suite loud (`metrics.baseline_error`), never silently. The wave gate measures no part
of the baseline again; a story's green gate does ("a named limit of 1.0" on that page).
`metrics.baseline` is `""`, `not applied` or `applied`.

#### 1.4.5 Findings and fix stories

- Every failing check that carries no finding of its own gains a default one
  (`default_findings`, line 1217): title `<check> failed on the integration head`, the check's own
  failure lines as `observed`, the repro naming the gate's command, the location a file that exists (the
  first failing test's file for the suite, else `.factory/factory.toml`). Which check a finding belongs
  to rides in a private map (`check_of`), never parsed out of the key.
- `_fix_groups_of` (line 456) groups the findings by the checks' `fix_group`: suite, lint and build share
  the group `integration`, so one fix story answers all three.
- `vsdd/gates/fixstories.py::fix_units`: one story of kind `fix` a group, written in epic `E-0` with
  `priority: P0`, `criticality` the wave's highest, `source` the first finding's key **verbatim** (a key
  the flat frontmatter line cannot carry is refused as a line, never rewritten — `treejob.carried`), one
  acceptance criterion a failing check (`commands.<x> passes on the integration head of <origin>`) and a
  regression-test criterion for a kind with a red gate. An undelivered story of the cycle that already
  carries the source is admitted again, never written twice. Admission is
  `admission.admit(..., admitted_by=<run>)`: the story is cut from the target head of that moment and
  needs no wave (`admission.admissible`, line 45: a closure with `admitted_by` is admitted). The units
  come back as `fix_units`, each with `fixes`, so no separate `new-fix` clerk is needed after a failed
  measurement. Fix stories of review findings come through `vsdd story new-fix --wave`
  (`spec/commands/story-new-fix.md`; `vsdd/delivery/newfix.py`, not read).
- A fix story is not a member of the plan's wave map. The wave's survey lists it as the wave's own
  (`config.frame.fix_stories`; `vsdd/state/surveys/wave.py::_own_fix_stories`), and
  `surveys/units.py::cycle_units` (line 21) counts an open fix story as an open unit of the wave that
  runs again.

#### 1.4.6 The hidden scenarios (the rotation)

- Which scenarios belong to a wave: `schedule.scenario_assignment` (line 321) gives each `active`
  scenario to "the first wave by which every contract it cites is built"; a wave builds a contract when
  one of its stories cites it (`build_by_wave`, line 309). `schedule.wave_scenarios` (line 362) reads the
  stored `waves` map.
- The sample of one measurement (`gate_wave.sample`, line 1592): every `must_pass` scenario of the wave,
  plus the first `holdout.rotation` (0.8) share of the others ordered by SHA-256 of seed and id. The seed
  is the first 16 hex of SHA-256 of the wave id, a newline and the head (`seed_of`, line 1572): "one seed
  and one sample belong to" one wave and head.
- `_rotation` (line 1636) cuts the sample into batches of `holdout.batch` (12). It answers no batch only
  when an earlier `done` round of this wave at another head scored every scenario of the sample and no
  source-class file changed since (`_covered_by_scores`, line 1659).
- The wave script starts one holdout-evaluator a batch; the scores become findings by
  `spec/topics/holdout-findings.md` (read for its two rotation lines only).

#### 1.4.7 Hand commits

`gate_wave.hand_of` (line 289) lists the commits on the target in the gate's range that no delivery
record holds (`vsdd/state/handcommits.py::listing`, line 165). The range starts
(`handcommits._start`, line 858) at **the highest-numbered `done` round of the last closed wave before
this one**, else the baseline's head, else the cycle's stories' base, else the head. Each listed commit's
patch is written beside the evidence; each is an item a wave reviewer must account for
(`spec/topics/verdicts.md`, "Team use"). A range whose history was rewritten or cannot be measured
refuses the gate (`history_rewritten`, `history_unmeasured`). The listing is `off` where the target
branch has no remote.

#### 1.4.8 What the answer carries

The `wave-gate-data` shape, 23 required keys on every path
(`R/next/plugins/vsdd-factory/schemas/wave-gate-data.schema.json`): `ok`, `gate`, `subject`, `passed`,
`sha`, `evidence`, `diff_patch`, `test_output`, `worktree`, `base`, `stories`, `needs`, `pending`,
`holdout_batches`, `holdout`, `findings`, `fix_units`, `flaky`, `failures`, `error`, `metrics`
(`checks`, `skipped`, `round`, `seconds`, `baseline`, `moved`, `cached`, `hand_commits`, `hand_start`,
`hand_more`, and `elsewhere` on the pending path, are the keys I saw written), and `unit`,
`changed_files` (empty here).

#### 1.4.9 At a hub

`hubgate.site_or_refusal` (`vsdd/gates/hubgate.py`, line 72) resolves the member: `--repo`, else the
run's repository; with neither the gate is refused. Then everything is the member's: the configuration
is the member's view; the subject is `W-NN.<repo>` (`vsdd/hub.py::unit_subject`; `split_subject`, line
229, recognises that form **only when the head is a wave id**); the tree is
`.worktrees/_integration/<repo>/`; the head is read in the member's repository; pending, delivered
stories and the base count the member's stories alone (`_member_filter`, line 722); the closure is
`wave.<W-NN>.<repo>.json`. The lock is the hub's one delivery lock. A wave is closed when every member
with a story in it has closed its part (`vsdd/state/hub.py::wave_closed`).

### 1.5 What stands around the wave gate

The measurement is the first step of a larger stage. `spec/workflows/wave.md`, stage "gate":

- `integration-r<k>`: the clerk runs `vsdd gate wave` (with `--settle` in round 1 only).
- **Then, in parallel, at the gate's `sha`:** the adversary (`review-wave`); the security-reviewer when
  the wave has a critical, high or security story (`needs.security`, `_needs_of`, line 1152); one
  holdout-evaluator a batch; the ui-reviewer for a UI wave. They are given the integration worktree, the
  wave's commit range, the story ids, the gate's `diff_patch`, the claims, and **the findings the story
  reviews deferred**. A reviewer whose `reviewed_sha` is not the gate's `sha` measured nothing
  (`spec/topics/wave-script.md`).
- `converge()` at the `wave` perimeter: three rounds (`convergence.rounds`), one more after arbitration.
  A wave reaches findings of scope `unit` and `integration`; a story review reaches `unit` only, and
  defers the rest "to the perimeter that can judge it" (`spec/topics/convergence.md`, "Blocking
  finding"). A claim on a finding a measured check raised is resolved by the next passed round that does
  not raise the key again.
- The fix round: fix stories delivered through `story` children; the fix is "implicit" at this
  perimeter (the script claims every open finding fixed with the delivered story's `merged_sha`).
- At the cap a `finding.<wave>` decision opens. **A wave whose own gate waits on a decision is not
  closed, and no later wave starts**, "because nothing more should be built on an integration head that
  has failed its gate" (`wave.md`, "Waves and open decisions"; the same sentence in the first design,
  `design-v1/pipeline.md` section 2.9.2 and `design-v1/BLUEPRINT.md`).
- **The close** (`vsdd/state/surveys/wave.py::close_rule`, line 184): no open unit of the wave is left
  (every listed story delivered or descoped, the wave's own fix stories included); the **last** round of
  `review_rounds` passed; its `sha` equals the head the integration worktree stands at; and the tool's
  verdict for the wave is `converged` at that same head. Then the closure is `closed`, the verdict is
  stored, and the wave's evidence is dropped.

**What a closed wave unlocks.**
- The next wave: the precondition `earlier_waves_closed` of the wave frame (`surveys/wave.py`, lines
  299-300) and `admission.admissible` (line 36).
- `verify`: `vsdd/state/preconditions.py::_row_verify_ready` — for a `standard` product or feature cycle,
  the plan closed and **no wave open** (`open_wave` empty).
- At a hub, the due rule of the `integrate` stage reads "a wave of the cycle is closed or the
  verification readiness holds" (`spec/workflows/multi.md`).

The design's reason for the perimeter, in its own words (`spec/topics/convergence.md`, "Why one clean
pass is enough"): "The design gets at least three independent fresh looks at every change before
release, one at each perimeter, each with a wider view: the story review against its contracts, the wave
review of how stories fit together, and the system review in `verify`."

### 1.6 The release gate (`vsdd gate release`)

- **It reads no wave.** Its subject is the run's cycle. Its head is the cycle's delivery target's head
  (`gate_release._target`, line 446). Its stories are every story of the cycle whose closure holds
  `delivery.merged_sha` (`_delivered_closures`, line 533, over `planlib.stories_of`: every story artifact
  whose frontmatter `cycle` is the cycle, fix stories included). Its base is the `delivery.base` among
  those closures that is an ancestor of all the others, else the head (`_base_of`, line 478).
- The one place a wave reaches it is the hand-commit range: with `before=""`, `handcommits._start`
  starts at the last closed wave's highest `done` round.
- **When it is asked** is where waves hold it: the `verify` workflow's precondition is that every wave is
  closed (section 1.5).
- **What it runs** (`gate_release.ROWS`, lines 60-78), in the integration worktree at the target's head,
  under the delivery lock, through the same `integration_under_lock` (`work`, line 895):
  the check `baseline` first and alone — `build`, `suite`, `lint` (**the wave gate's own three Check
  objects**, imported from `gate_wave.CHECKS`, line 58), `traceability`, `mutation`, `coverage` (never
  measured: a configured floor fails), `scan`, `docs`, `runbook`; then, only when the baseline passed,
  `formal` (`harness`, `proofs`, `fuzz`), `perf`, `ui`, `flags`. Routes narrow the table (`ROUTES`, line
  103: `trivial`, `hotfix`, `bugfix`).
- A check **stands** at the head when the record there holds it passed with today's stamp
  (`_stands_of`, line 654); a pass is served while the commit and what is due are unchanged, a failure
  never. `standing` (line 1428) is the one reader for a grant; `complete` waits for every required check.
- Its rounds go into the cycle's `verify` closure (`record_round`, line 1626), the wave gate's shape
  plus `proven`, trimmed by the wave gate's own `trim_rounds`.
- Around it, `spec/workflows/verify.md`: `converge()` at the `release` perimeter, three rounds; the
  adversary (`review-system`: the whole tree in full scope, the delta otherwise), the security-reviewer,
  the holdout-evaluators and the ui-reviewer; fix stories through `vsdd story new-fix --verify`; and "a
  round starts only when the cycle's open fix stories are all delivered and no unit is left blocked".
  The end is the `release` decision, a person's.
- **Not in its table: `fidelity`.** Clone fidelity is a row of the wave gate and of the sweep only.
- Its hidden-scenario sample: see section 4, observation A.

### 1.7 The sweep gate (`vsdd gate sweep`)

It reads neither waves nor delivered stories. Its scope has no cycle and `base == head`
(`gate_sweep._scope_of`, line 338: "a sweep answers for a moment, not for a commit"); its head is the
integration head (`_measure`, line 197). Checks: `audit`, `bench`, `fidelity`, `spec`, `debt`, `collect`,
`flags`. With a command check due it runs in the integration worktree at the integration head under the
delivery lock, through the same `integration_under_lock`; with only `spec`, `debt` or `collect` due it
takes neither (`NO_TREE`, line 90). No stored record is served. It belongs to `maintain`, which runs
report-only while a product cycle is open (`spec/commands/gate-sweep.md`).

### 1.8 The hub's integration gate (`vsdd gate integration`)

Hub only (`gate_integration._measure`: `this project is not a hub` otherwise). It forces every member's
integration tree to that member's integration head, one after another, each under the hub's one delivery
lock (waiting 30 seconds), and runs `commands.integration` once at the parent directory. Its `sha` is the
hub head: SHA-1 of the sorted `<name> <head>` lines. One finding, owner `devops`, that names no member:
"the finding grounds no fix story and no review unit in a member's tree, and placing the fix from the log
is a person's work: a named limit of 1.0" (`spec/commands/gate-integration.md`). `owed` is what a release
at a hub owes it: the release gate at the hub level answers not attempted until this gate holds `passed`
at the hub head (`gate_release._measure_joined`, line 262).

### 1.9 The shared machinery, in one place

- **One integration worktree a repository**: `.worktrees/_integration` (`_integration/<repo>` at a hub),
  always detached. Five users force it to the commit they need: local delivery, the wave gate, the
  release gate, the sweep, the hub's integration gate. "Nothing but local delivery ever moves a branch
  from it" (`spec/topics/worktrees.md`).
- **One lock for all five**: `.factory/local/deliver.lock`. It is a file lock of the clone: it orders
  the users of one clone's integration worktree and nothing between clones. Delivery waits for it up to
  900 seconds and then refuses (row 15); a gate waits 120 seconds (the hub's integration gate 30) and
  then answers `a delivery holds .worktrees/_integration; run the same command again`.
- **The reviewed tree is that same worktree**: `worktrees.unit_tree` answers the integration worktree
  for `wave`, `verify` and `release` (worktrees.py, near line 668), and a wave's finding paths are
  grounded there.
- **The job layer**: one job a key; the worker measures and records; the command only attaches; a
  result is served to its own run alone; four slots.

### 1.10 The integration risk, stated precisely

**The risk.** Two or more stories, each measured alone, are merged onto one branch, and the branch is
wrong although every story was right. The first design names it as risk R8
(`design-v1/pipeline.md`, section 7): "Parallel stories merging into one branch — A change that passed
alone breaks the branch after another merge", and names the answer: "The wave gate runs the full suite
on the integration head, and breakage found there is fixed forward as stories." The blueprint's row
OPS-13 calls the wave gate "the batch check on the integration head".

**Why the story gates cannot see it** (section 1.2 and 1.3, as facts of the code): a story is measured
against the base recorded at its admission; delivery merges its head onto whatever the target has become
and runs no command on the result; the story branch is brought up to date only on a textual conflict,
and then a clean rebase is followed by the build alone. So for stories A and B in flight together, the
tree that holds both is built, tested and linted by the tool **for the first time at the wave gate**.

**What that first measurement catches**, by kind:

1. A merge that is clean as text and wrong as a program: A changes what B calls; both add the same
   name, the same test identity or the same numbered file; a build that breaks only with both.
2. Suite failures that need both changes: shared fixtures, global state, order.
3. Lint findings of the merged tree.
4. A module's mutation kill rate at the merged head, for every module the wave's range touched.
5. Clone fidelity, where a wave touched a service clone; the UI check at the merged head.
6. Commits a person put on the target inside the range.
7. With the reviews that follow the measurement: findings of scope `integration`, the findings the
   story reviews deferred, the security and UI look at the stories together, and the hidden scenarios
   whose contracts the waves so far have built.

**The second thing the wave gives: a bound.** In 1.0 a planned story is admitted only while its wave is
the open one (`admission.admissible`), so every story of wave N+1 is cut from a target head at which
wave N's gate passed and converged — that head, or a later one that adds only deliveries of wave N+1
itself (and a person's own commits, which the next gate lists). So the unmeasured mixture a story can
start from is at most its own wave's deliveries so far (a wave run that returns `partial` and is run
again admits its remaining stories from a head that already holds the wave's earlier deliveries), and a
head that failed its gate is never the start of new planned work — only of that wave's fix stories.

**What would no longer be measured if stories were delivered rolling with no wave gate at all:**

- Items 1 to 5 above, between the plan and `verify`: nothing in the tool would build, test or lint the
  target between two deliveries.
- The breakage would then surface in the wrong place **(inferred from `_green_commands` and the
  Judgement rules)**: the next story admitted is cut from the broken head; its green gate runs the whole
  suite at its own head and fails on cases that are not its own; with no cycle baseline every failed
  case fails green, and with one a case fails unless the record lists it. The story's fixer does not own
  the defect, and no fix story is written, because nothing measured the head and raised a finding.
- Item 6 would be listed once, by the release gate, over the whole cycle.
- Item 7 would have no perimeter before the release: no review of "how stories fit together", no place
  where a story review's deferred finding is handed on, and (observation A) possibly no evaluation of a
  hidden scenario at all.
- The bound would be gone: the unmeasured mixture grows with every landing until `verify`.

**What the release gate would still catch.** At `verify`, on the target's head, over the whole cycle's
range: the build, the whole suite and lint (the same three checks), traceability, mutation over the
modules the cycle touched, the scan, docs, the formal checks, performance, the UI check; the system
review, the security review, the UI review; and the hand commits of the cycle. So a broken build or a
red suite does not reach a release. What changes is **when and at what cost**: once, after every story
is delivered, with every later story built on the defect; three rounds for the whole cycle's
integration debt where 1.0 has three for each wave; findings that name the whole range and not the few
stories that met. What it would **not** catch: clone fidelity (no row); and whatever only the per-wave
looks give (the increment's own review; the hidden scenarios, if observation A holds).

---

## 2. Hard constraints a rolling design must keep

Each is something 1.0 has that would be weaker if lost, with where it lives.

**HC-1. The merged head is measured by the tool before more work is stacked on it without bound.**
Build, suite and lint on the target's head, judged only-new against the cycle's baseline.
`gate_wave.CHECKS`, `_suite_judge`, `_lint_judge`, `_build_judge`; `spec/commands/gate-wave.md`. The
bound in 1.0 is one wave, whose size the schedule limits (`spec/topics/waves.md`: "the stories-per-wave
limit"; the owner's row names `limits.stories_per_wave_run`, default 24; I did not read
`schedule.layer`).

**HC-2. A measurement is of one named commit, and its round names the stories it covered.** The gate
reads the head once, keys its job by that commit, and writes `sha` and `stories` into the round
(`_measure` step 7 and 12; `_round_write`). A measurement of "the branch" does not exist in 1.0. In 1.0
the set is complete by rule (nothing is measured while a member is pending); a rolling measure has no
such rule, so the set it covered must be said by the record.

**HC-3. The story gates stay bound to the story's head and recorded base.** `gatelib.measure`,
`admission.require_story`; a dirty worktree and a head that moved write no record; green covers a head
by its commit or its patch id and by nothing else (`gate_evidence.evidence`, line 345).

**HC-4. The delivery's refusal list, whole and in order** (section 1.3, rows 1 to 15), and the three
bindings at the merge: the commit that passed the rows is merged by its id; the story branch is read
again before the target moves; the target moves from the head that was read and from no other.
`deliver.py::_under_lock`, `local.move_branch`; in `pr` mode the host's head match.

**HC-5. One merge route, one integration worktree, one lock, and a proof before any reset.**
`local.LOCK`; `integration_is_ours` called by `gatelib.integration_under_lock` and by
`deliver.py::_under_lock` (lines 320-334). A person's checkout is never switched; the fast-forward in
the checkout that holds the target is the only write there.

**HC-6. A delivery survives a kill and never merges twice.** The intent file, the adoption by trailer,
the event repaired when missing: `local.write_intent`, `deliver.py::_adopt`, `local.trailer_commit`,
`_merged_event_fired`.

**HC-7. A delivery never interleaves with a measurement of the tree it writes.** In 1.0 by holding
`deliver.lock` for the whole measurement (section 1.4, the worker). Several batches landing side by side
make this the constraint most easily lost: see seam S-6.

**HC-8. The reviewed tree stands still at the measured commit for the whole round.** Reviewers and
evaluators are given the integration worktree and must report the gate's `sha`
(`spec/topics/wave-script.md`); findings are grounded in that tree (`worktrees.unit_tree`). In 1.0 no
delivery happens while a wave's reviews read it, because every member is delivered and the fix stories
run after the round. With landings going on beside the reviews, local delivery forces that same
worktree to a new head (`_under_lock`, line 341).

**HC-9. One evidence record a gate and commit; a pass is served, a failure never; a pass is served
only while the check table is today's.** `_cached` (line 836); `spec/topics/gates.md`. The record's
fields of section 1.4.2 are what a later reader and the debt report rely on.

**HC-10. The rounds are a record a judge reads.** `stages.gate-r<k>` with `run`, `round`, `sha`,
`state`, `stories`, `needs`, `findings` (cut as in 1.4.3, so that "a failed round replays" as it was
raised and never "as a pass" — the comment at `REPRO_KEPT`, gate_wave.py line 1465), `holdout`,
`batches`. Read by `review_rounds` for the tool's verdict, by the close rule, and by the hand-commit
start. The closure cap of 16,000 bytes and the trim are part of it: a record that would hold every
measurement of a cycle does not fit (about 36 rounds).

**HC-11. An integration perimeter with reviews, to convergence.** Reach `unit` and `integration`; the
adversary, the security-reviewer where a story asks it, the ui-reviewer where a story has `ui`, the
hidden scenarios; the deferred findings of the story reviews handed in; the cap of
`convergence.rounds`; the arbiter; the `finding.<subject>` decision at the cap.
`spec/workflows/wave.md`, `spec/topics/convergence.md`, the `wave` row of the perimeter table in
`spec/topics/verdicts.md`. The owner's list of what stays names "the review to convergence"; read with
"the stages of a story", that is the story's review. The wave's review is not named in the owner's text
either way: see question Q1.

**HC-12. Nothing new is built on a head that failed its measure and waits on a person.**
`spec/workflows/wave.md`, "Waves and open decisions"; `earlier_waves_closed`; `admission.admissible`.
This is the owner's open decision (3). What the code adds to it is in question Q3.

**HC-13. Every finding of the measure becomes a fix story, once.** One story a fix group; the source
is the finding's key verbatim; found again by its source; admitted by the tool under the calling run,
never by a script; `priority: P0`. `fixstories.fix_units`, `_undelivered_with_source`. A worker that
outlives its run admits nothing (`_finish` runs in the command).

**HC-14. The hidden scenarios keep their rules and their wall.** The seed drawn from the subject and
the head; `must_pass` never rotated out; the sample at `holdout.rotation`; batches of `holdout.batch`;
no batch only when an earlier passed round scored the sample and no source file changed since. The
results of planning carry counts and never an id (`schedule.scenario_counts`); a holdout finding has no
location and is exempt from grounding. I did not read where the evaluator's text is checked for a
quoted scenario before a fix story is written from it (the first design's section 2.9.2 promises it).

**HC-15. Only what is new against the baseline fails, and a baseline that cannot be applied fails
loud.** `_prime_baseline`, `_suite_baseline`, `_lint_baseline`; `spec/records/baseline.md`.

**HC-16. Hand commits are measured in every range and a rewritten history refuses.** `hand_of`,
`handcommits.listing`. The range's start is a round's `sha`: a rolling measure needs a start that is as
exact.

**HC-17. The release gate stays the last wall and stays independent.** It reads the cycle's delivered
stories and the target's head, not the path by which they got there. What must be kept is its
precondition's meaning: `verify` starts when everything planned is delivered or descoped **and no
integration measure is open or failed** — today "the plan is closed and no wave is open"
(`_row_verify_ready`).

**HC-18. At a hub, everything is per member, and the hub's own gate is owed by the release.** The
member's view, tree, head, closure and stories; the hub's one lock, two members' trees never held at
once; `GI.owed`. Team use cannot be on at a hub (`spec/topics/multi-repo.md`).

**HC-19. The job layer's guarantees.** The worker measures, the command attaches; one job a key; a
result for its own run only; `limits.parallel_gates`; `limits.gate_minutes`. Several batches side by
side share the four slots with every story gate and every delivery of the clone.

**HC-20. Who may ask.** `vsdd gate wave` is a clerk's command; the callers table and the gate-guard
rule decide who may call which gate (`spec/rules/gate-guard.md`, first 80 lines read;
`spec/tables/callers.toml` not read). A relayed gate result is checked against the stored record by the
`step-results` rule (named in `spec/topics/gates.md`; the rule's page not read).

**HC-21. No gate names a toolchain; nothing in a gate opens a network connection.** `[commands]`;
`R/next/CLAUDE.md`, "Rules the checks enforce".

---

## 3. The seams

The smallest places where rolling delivery would have to change this area, each with what could stand
in its place. All of it is change of 1.1.

**S-1. What a measurement is of.** Today: a wave — `_check_wave` (must be the open wave),
`_members_of` (the plan closure's `waves[<W>]`), `_pending` (nothing measured while a member is
undelivered), `_delivered_units`. In its place: an **increment** — the stories whose
`delivery.merged_sha` lies in the range from the last passed measure's `sha` to the head read now. The
set is computed from the story closures of the cycle (as `gate_release._delivered_closures` already
lists delivered stories) and written into the round. `pending` loses its meaning as a stop; it could
stay as information (stories in flight).

**S-2. The base of a measurement.** Today: `_wave_base` — the stored base, else the earliest
`delivery.base` of the wave's stories. In its place: the `sha` of the last `done` round. The precedent
is in the code: `handcommits._start` already measures "from the highest-numbered `done` round of the
last closed wave". The baseline's reference (`_reference_of`) and the mutation check's range
(`checks/mutation.py::_due`) both read `scope.base` and follow without change.

**S-3. The record.** Today: one closure a wave, `wave.<W-NN>.json`, rounds counted per run, about 36
rounds. In its place: one closure an increment, in the same shape, so that `review_rounds`, the trim
and the verdict's measured row read it unchanged; the subject needs an identifier of its own
(`spec/tables/identifiers.toml`, not read). One closure for the whole cycle would not fit the cap.

**S-4. The subject grammar at a hub.** `vsdd/hub.py::split_subject` (line 229) splits `<head>.<repo>`
only when the head matches the wave id pattern; `handcommits._part_of`, `hub.wave_closed` and
`owes_part` build on it. An increment's subject at a member must be taught to that one function, or be
given the wave id's form.

**S-5. The lock and the tree of the measure** (HC-7, HC-8). Today the measure holds `deliver.lock`
from before the worktree is forced to its last write, and reviewers read that same worktree afterwards.
With batches landing side by side: a measure of the whole suite holds every delivery of the clone out
for its length, and a delivery that waits more than 900 seconds is refused (row 15), while
`limits.gate_minutes` allows a gate 60 minutes. Two ways:
 (a) keep the lock as it is and accept that landings queue behind a measure (the design then needs the
 delivery's wait and the gate's length reconciled, and the reviewed tree is still moved by the next
 landing);
 (b) measure and review in a detached worktree of the increment's own at the fixed commit. The code
 has the pattern: `worktrees.detached` and `treejob.OWN` (`.worktrees/_tmp-<check>-<job key>`), which
 the mutation check and the base report already use. The lock is then needed only to read the head.
 Its cost is outside my area: a new worktree name must be known to the worktree classifier, to
 `worktrees.unit_tree`, to the grounding check and to the hooks that judge a path by its place
 (`spec/topics/worktrees.md`, "How a call's place is read").

**S-6. Who asks, and under which run.** Today the wave run asks; rounds count per run; fix stories
are admitted under the calling run; `serve_own_run` gives a result to its own run only. With several
batch runs side by side, either one run owns the measure (the lead's loop), or the design says what two
runs asking for the same head get. The job layer already joins two calls of one key; what is not
designed is the round count and the admission of fix stories for two askers.

**S-7. The close and what it unlocks.** Today `surveys/wave.py::close_rule`, the precondition
`earlier_waves_closed`, `admission.admissible`, `_row_verify_ready`. In their place: an increment
closes when its last round passed at a head, the verdict converged there, and its fix stories are
delivered; `verify` is ready when every planned story is delivered or descoped and no increment is
open. What an open or capped increment holds back is decision (3).

**S-8. Which scenarios a measurement evaluates.** Today `schedule.scenario_assignment` keys them by
wave, through the plan closure's `waves` map, and `seed_of` takes the wave id. In its place: a scenario
is due at the first measurement at which every contract it cites is built by delivered stories — the
same rule with "delivered" for "of this or an earlier wave" (`build_by_wave` becomes a read of the
delivered stories' `contracts`); the seed takes the increment's subject. Whether an increment also
evaluates scenarios that became due earlier is open (in 1.0 a wave evaluates its own only).

**S-9. The hand-commit start.** `handcommits._start(before=<wave>)` walks the `waves` map for closed
waves. In its place: the last `done` round among the increments' closures.

**S-10. `--settle` and `move_stories`.** They exist so that a wave can gate without a story that waits
on a person. With no wave to hold, a waiting story is simply not delivered and its dependents are not
ready; the option and the `moved` map have no work left. The plan gate compares the stored `waves` map
with a fresh layering (`spec/records/closure.md`); if the map stays as a view (decision (2)), that
comparison is the plan's reader's to map.

**S-11. The command, the schema and the name.** `vsdd gate wave --wave <id>`; the 23 keys of
`wave-gate-data` (`pending`, `stories`, `base`, `fix_units`, `holdout_batches` among them); the list
`JOB_COMMANDS` stamped into every workflow; the caller's row; the survey's `config.frame.wave`. Either
the gate keeps its name and takes an increment where it took a wave (the eleven names stand), or a
twelfth name is added and the pinned count changes on the pages and in whatever test holds it.

**S-12. The perimeter table.** `spec/topics/verdicts.md` lists `wave | wave | review-wave ...`: the
workflows of a perimeter are named there and in `vsdd/state/verdicts.py` (not read). A new workflow that
runs the increment's reviews must be a workflow of that row, or the row renamed.

**S-13. The hub's `integrate` due rule.** "A wave of the cycle is closed or the verification readiness
holds" (`spec/workflows/multi.md`) becomes "an increment of the cycle is closed or ...".

**S-14. The fix story's words.** `fixstories._write_story` titles the story `Fix <origin> integration
findings (<group>)` and writes criteria on "the integration head of <origin>"; `origin` is the wave's
part subject. They follow the subject of S-3 without other change.

---

## 4. What I could not find, did not read, or only infer

**Two observations about 1.0 as built, both inferred from reading and not run.** I record them
because a design of 1.1 must not assume the opposite. Whether either matters to 1.0 is not this map's
to say, and nothing here asks for a change to 1.0.

- **Observation A: the release gate's hidden-scenario sample looks empty.** `gate_release._rotation`
  (line 834) calls `gate_wave.rotation(root, cycle, cycle, head, 0)`: the cycle's id stands where the
  wave's id stands. `_rotation` passes it to `sample`, which asks `schedule.wave_scenarios(root, cycle,
  <cycle id>)` (schedule.py line 362), which returns `assigned.get(<cycle id>, [])` from a map keyed by
  wave ids. Unless a wave is named as the cycle is, that is `[]`, and `_rotation` then answers no batch.
  `spec/workflows/verify.md` says the opposite of the outcome: "every passed round of the release gate
  ... evaluates the whole rotation sample again". The one test I found that touches the key
  (`R/next/tests/unit/test_wf_verify_seam.py`, line 144) asserts only that `holdout_batches` is a list.
  If the reading holds, the wave gates are the only place 1.0 evaluates a hidden scenario, and a rolling
  design with no per-increment evaluation would evaluate none.
- **Observation B: `own` at the wave gate looks empty for delivered stories.** `gate_wave._own_of`
  (line 1941) reads each delivered story's red record through `gate_evidence.evidence`, which answers
  `None` without the story's worktree (`_head_of`, line 224) — and delivery removes the worktree
  (`deliver.py::_cleanup`) and the story's checkpoint drops its evidence. `gate_release`'s
  `_prime_cycle_baseline` reads the same way. The effect I can see is small: with a baseline, a failing
  test of the increment's own stories is rerun once as a possible flaky test and not taken as the
  stories' own at once. A rolling measure that wants the delivered stories' red tests cannot take them
  from the evidence store; with team use on, a tracked copy exists at `cycles/<cycle>/red/<story>.json`
  (`spec/records/evidence.md`).

**Inferred, not seen run:** that a story cut from a head whose suite is red fails its own green gate on
failures not its own (section 1.10); what a host's CI ran for a pull request (section 1.3).

**Code not read, or read in part.**
- `vsdd/gates/gatelib.py`: read lines 225-691, 743-850, 1240-1390, 1620-1824; not the red rule's body,
  `_refreeze`, `_with_baseline`'s body, the flags part.
- `vsdd/gates/gate_release.py`: read lines 1-160, 200-1165, 1424-1733; not `_merge`, `_phase`,
  `_complete`, `_restore_exit_line`.
- `vsdd/gates/gate_sweep.py`: read lines 84-453; not the cutting of replies and records.
- `vsdd/gates/treejob.py`: read lines 30-344; not `_judge_all`, `finding`, `carried`.
- `vsdd/gates/hubgate.py`: read lines 1-220 and the outline; not `member_head`, `exit_code`, `plan_rows`.
- `vsdd/gates/schedule.py`: read lines 290-424; not `layer`, `layer_now`, the job.
- `vsdd/gates/jobs.py`: read `job_key`, `JobSpec`, `_resolve_limit`, `_take_slot`; not `attach`,
  `worker_main`.
- `vsdd/delivery/pr.py`: read lines 46-295 and 540-1100; not the push, the opening, the adoption.
- `vsdd/gates/baseline.py` (1,805 lines), `gate_demo.py`, `gate_plan.py`, `gate_spec.py`,
  `gate_ingest.py`, `gate_contracts.py`, `planlib.py` (but `stories_of`), `checks/*` (but the three due
  rules), `sweeps/*`, `vsdd/flags/*`: not read.
- `vsdd/delivery/governed.py`, `host.py`, `remote.py`, `adopt.py`, `team.py`, `branch.py`,
  `dependencies.py`, `newfix.py`: not read.
- `vsdd/state/`: read `admission.py` whole; of `worktrees.py` lines 200-309 and 520-669; of
  `story_unit.py` lines 150-289; of `gate_evidence.py` lines 60-369; of `handcommits.py` lines 160-275
  and 855-993; of `checkpoint.py` lines 1-260; of `surveys/wave.py` lines 1-22 and 180-304; of
  `preconditions.py` lines 255-345. Not read: `verdicts.py`, `claims.py`, `runs.py`, `locks.py`,
  `cycles.py`, `hub.py` (but `wave_closed`), the other survey frames, `surveys/units.py` (but the head of
  `cycle_units`).
- The workflow scripts: I read `spec/topics/wave-script.md`, not `workflows/wave.js` or the prelude;
  what `runStories()` and `converge()` do is taken from the pages.
- The tests: searched by name for three questions, none read.

**Pages read.** Whole: `commands/gate-wave.md`, `gate-integration.md`, `gate-release.md`,
`gate-sweep.md`, `gate-green.md`, `story-deliver.md`, `story-new-fix.md`; `topics/gates.md`, `waves.md`,
`wave-script.md`, `convergence.md`, `verdicts.md`, `worktrees.md`, `evidence-lookup.md`,
`multi-repo.md`; `workflows/wave.md`, `verify.md`; `records/closure.md`, `evidence.md`;
`tables/limits.toml`. In part: `commands/gate-red.md` (lines 1-60), `rules/gate-guard.md` (lines 1-80),
`records/baseline.md` (lines 57-90), `workflows/multi.md` (lines 52-104), `tables/preconditions.toml`
(lines 56-87), `tables/config-keys.toml` (the nine keys named here), `topics/holdout-findings.md` (two
lines). Of the first design: `pipeline.md` section 2.9.2 and risk R8; four passages of `BLUEPRINT.md`.
Not read: `topics/long-commands.md`, `story-admission.md`, `story-script.md`, `governed-delivery.md`,
`team-delivery.md`, `run-lock.md`, `human-stops.md`, `walled-findings.md`, `rules/step-results.md`,
`rules/merge-guard.md`, the team and flag tables.

**Not found.** A statement, in a page or in code, of how long a wave gate is expected to hold the
delivery lock, or of what a delivery should do when a gate holds it past 900 seconds: in 1.0 the two
do not meet in the normal flow, so the case is not written. A place where a story review's deferred
findings are stored for a later run: the page says the wave script reads them from the children's
results (`wave-script.md`, "A child result carries ... deferred"); whether they survive a run that ends
`partial` I did not trace.

---

## 5. Questions for the designer

**Q1. Is the increment a measurement, or a perimeter?** The owner's text says "the integration check
... runs after each batch of landings; what it finds becomes fix tasks". 1.0's wave gate stage is the
measurement **and** the reviews at the measured head (adversary, security, UI, hidden scenarios) **and**
convergence with a cap and a decision. If 1.1 keeps only the measurement, HC-11 is lost and the design
must say where findings of scope `integration`, the story reviews' deferred findings and the hidden
scenarios go. If it keeps the perimeter, each increment costs review agents: the page's figure from the
simulation is 13 agents for a two-story wave with a clean gate, where a story as a child uses 4 — five
for the wave's own stage (`spec/topics/wave-script.md`). How large is an increment allowed to grow to
make that cost fit, and who decides when one is cut?

**Q2. When is a story "ready": when its dependencies are delivered, or when they are delivered and
measured?** The owner's words are "the moment everything it depends on is merged". A story is cut from
the target's head at admission. If that head holds an unmeasured or a failed mixture, the story's own
green gate runs the whole suite on it (section 1.10, inferred). The alternatives I can see in the code's
terms: cut from the current head and accept it; cut from the last head that passed a measure (then a
story whose dependency landed after that head must wait for the next pass, or be cut from the current
head as an exception); or keep the current head and let the green gate compare against the report at the
story's base as a baseline does. Each changes what "ready" means.

**Q3. What does a red or capped increment stop?** (The owner's open decision (3).) The session's
recommendation is that it stops admissions that depend on what is red and lets independent stories go
on. From this area: "depends on what is red" is not something the gate knows — a failed suite names
tests, not stories; the fix group `integration` names no story; and every story admitted meanwhile is
cut from the red head whatever it depends on (Q2). 1.0's rule is cruder and holds without that
knowledge: nothing new starts. Which stories does the design let on, by what test, and from which base?

**Q4. May a measure hold the delivery lock for its whole length?** (Seam S-5.) If yes: what happens to
the deliveries that wait, given 900 seconds against 60 minutes. If no: which tree the measure and its
reviewers read, and who owns the change to the worktree layout.

**Q5. Who asks for the measure, and how do two askers share it?** (Seam S-6.) One run of the lead's
loop, or each batch's run? Rounds, the cap and the fix stories' admission are per run today.

**Q6. Which scenarios does an increment evaluate, and does anything evaluate them all before a
release?** (Seam S-8, observation A.)

**Q7. Does the gate keep its name?** (Seam S-11.) `wave` with a wider subject keeps the eleven names
and the caller's row; a new name is clearer and moves a pinned count.

**Q8. If the plan keeps `waves` as a view** (the owner's open decision (2)), the readers in this area
that take the map as a rule today must stop: `_check_wave`, `_members_of`, `_pending`, `_settle`,
`wave_scenarios`, `handcommits._start`, and outside this area `admissible`, `open_wave`,
`earlier_waves_closed`, `_row_verify_ready`. Is the view stored (and by whom kept true as stories land
out of its order), or computed when asked?

**Q9. What bounds the unmeasured mixture?** In 1.0 one wave. In rolling delivery: a count of landings,
a time, the lead's loop turn, or "every landing"? HC-1 needs a number, and Q1's cost decides how small
it can be.

**Q10. In `pr` mode with CI required, does the host's check count for anything in the increment?**
Today it is a row of the delivery and no evidence of the merged head. The design should say that it
stays so, or say what the tool must read from the host to make it more.

**Q11. At a hub**, is an increment per member (as a wave's part is), and what makes the hub's own
integration gate due when no wave closes (seam S-13)?

**Q12. Across sessions and clones**, the evidence of a measure is local and its round is tracked. A
second clone sees that an increment passed at a head only through the closure; `_cached` on that clone
finds no record and would measure again. Is the tracked round enough for a clone to admit on, or must
each clone measure for itself?
