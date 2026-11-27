# Wave 3: resolutions of the planning close

The integrating step of `rewrite/workflows/widen-plan-close.js` (Fable), 2026-11-27, on trunk
`07ee87cc`; the plans were written against `8e1bbf81`. One line per finding of
`REVIEW-cross-groups.md` (section 1) and one per finding of a group review that its integrator did
not settle (section 2). Then the lists the orchestrating session acts on: what is its own to do (3),
the spec pass (4), the probes owed before a unit is cut (5), the questions for the user (6). Section
7 says what changed in `../ORDER.md`, section 8 what was written.

"Fixed" means the plans, `ORDER.md` and `paths.txt` of this directory now say it. Nothing under
`next/`, `rewrite/spec/`, `rewrite/tools/` or the ledger was written. `ORDER.md` here is this
wave's; `RS`, `RG3`, `RES`, `RW`, `RK` are the five group records.

**What changed in the order of work.**

- `survey-build` is cut in two. It keeps the story as a frame, the four new frames, the units, the
  verdict, the stages the tool judges, `merge` and descoping, the hotfix target and the routes: all
  that another unit of the wave needs of it. A twenty-first unit, `survey-upkeep`, cut After it,
  holds the hotfix opening, adoption, `create_spike` and retention, the late baseline
  measurements, status `proven`, two repairs, and what no plan had built: the stage of a scan and
  of a spike run with no step record, and the ingest packet's rows.
- No seam 4.
- Eleven units wait for another unit of the wave (`ORDER.md` 6.3). `prelude` now waits for seven
  units of wave 2, and heads the wave's longest chain: `prelude`, `survey-build`, `flags-story`,
  `flags-plan`. In `S/story_unit.py` `survey-build` is first and `flags-story` second, the reverse
  of what the State group wrote.
- One rule for the environment of every test that meets the hook runner or `bin/vsdd`
  (`ORDER.md` 6.4), and one for the latency of the three Bash rules (`ORDER.md` 7).
- `rules-bash` no longer blocks a commit whose message it could not read; two conditions are met
  on the trunk before it is run through the story (`ORDER.md` 9.2).
- The step-key admission that `WR-registers-spikes-14` needs is defined (`ORDER.md` 9.3): the label
  is `prelude`'s promise, the record is `spike-bounds`' at its cut, probe P10-13 decides the
  mechanism.
- The `spike_findings` key of the story unit is struck for wave 3 and goes to `close-out`.

## 1. The findings of the cross review

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WC3-1 | major | fixed | The After cell of `prelude` in `../ORDER.md` is `origin-manifest`, `config-set`, `survey-plan`, `schemas`, `gate-plan`, `agents-support`, `lint`; its plan's section 8 names them. `paths.txt` has H1 to H10 as `hunk` lines. The exception for H5 in the "Commands" row of `../SHARED-FILES.md`: section 3, item 2 |
| WC3-2 | major | fixed | Rule 2 holds by file. `flags-story` is cut After `survey-build`, `team-sync`, `rules-bash` and `gate-release`; `flags-plan` After `flags-story` and `team-sync` (`../ORDER.md`; `ORDER.md` 6.3 and 8). `flags-story`'s N3 to N6 and its section 8 say so; `survey-build`'s row for `S/story_unit.py` says it is first; `gate-release` names the pair in `G/gatelib.py`. `RS` 3's "built at the same time, each a replay" no longer holds. `RS` P5's flags-on check is `flags-story`'s `item::other_perimeters`; `survey-build`'s `vd::close` no longer claims it |
| WC3-3 | major | fixed | `team-sync` takes the store's write side as its fifth story-path statement: both `.encode("utf-8")` of `store._encoded` become `.encode("utf-8", "backslashreplace")`, held by `U/test_state_store.py` and proven by `n:store`. `WR-init-detect-F1-1` is `fixed` in its plan. Beyond the review: the reading no longer raises, so `U/test_init_detect_checks.py::test_non_utf8_tracked_path_unmeasures_never_crashes` must change (`path-classes` is measured, `unclassed`, where it was `unmeasured`; `init` still exits 0): an edited test with its `hunk` line, not only a test to run. TS-5 is now a finding for `close-out` (`events._encode` is strict). Text: `ORDER.md` 9.1. To pay for it in the plan, T-HISTORY's and T-PUSH's spec sentences moved, unchanged, to `ORDER.md` 9.1 |
| WC3-4 | major | fixed | `ORDER.md` 9.3 defines the record: an optional `step` in `spike-admission`, read from the label `spike <n>: <stepKey>` at the step's `SubagentStart`, and `asker_mismatch` at `spike open`. The label is promise 12 of `ORDER.md` 6.1, held by `prelude`'s p7. `spike-walled` 5.4 says S3 closes with that record and its limit sentence names the fix. The change to `spike-bounds`' plan is the orchestrating session's at its cut (section 3, item 4); probe P10-13; question 10 |
| WC3-5 | major | fixed | `rules-bash`: `message_unread` is an `Advise` at every strength and the commit passes; an `-m` value that is one variable gets the same advice, so the rule is consistent; `Tg::message_files` expects the pass. The Limit sentence and the advice's text are `ORDER.md` 9.2. `skills-control`'s N20 gains "With it, a line the model writes itself, such as 'Generated with Claude Code', is still refused: the commit is made again without it." RB-5 to the two agent units and the driver's settings: section 3, items 4 and 7 |
| WC3-6 | major | fixed | `survey-build` 3.2, D4, 5.1: on a route whose `VERIFY_REQUIRED` is empty the verify close reads `GR.standing` alone (`ok`, `complete`, `out_of_date` empty) and opens decision `release`; cases in `vd::close` and `rt::examples`. `verdicts-rest`'s R7 is not changed. `ORDER.md` 9.4 |
| WC3-7 | major | fixed | `ORDER.md` 6.4: the three variables, the blocked twin before a test that expects a pass, and the tests it covers by name. Each plan with such a test points at it in its environment line (`prelude` and `team-harness` have none). Checked: no plan tells a builder to start the suite and report while it runs; each says the whole suite once, before it reports |
| WC3-8 | major | fixed | The After cells of twenty units in `../ORDER.md` (section 7). No unit of wave 1 was added |
| WC3-9 | minor | fixed | Split at the planner's own cut. `survey-build.md` is rewritten for steps 1 to 3 (24,189 bytes) and `survey-upkeep.md` is new (20,087 bytes); section and decision numbers are kept, so that what other plans cite still points to the right place. One departure from the review: D5, the precondition `baseline_check` of the `wave` frame, stays in `survey-build`, which needs no code of `baseline` for it. `delivery-governed`, `wf-spike-discover`, `prelude` and `team-sync` stay whole (`ORDER.md` 2) |
| WC3-10 | minor | fixed | `survey-upkeep` 3.8 builds them, with a rule the review left open. A scan's `register` is done when the three `score-*` records are final and every candidate title of the `synthesize` record is in the idea registry by the registry's own key (a new public name, `registers.idea_key`): the registry is read, never the script's word. A spike run's stage is its ledger entry. The ingest packet gains three kinds of line. `wf-spike-discover` and `wf-ingest` write `X/test_survey_upkeep__wf_{spike_discover,ingest}.py`; their `partial` stands until then (`ORDER.md` 6.1, promise 8) |
| WC3-11 | minor | fixed | `skills-tools` 3.5, step 6, held word for word by s2: the forms printed as typed. `WR-export-16` is claimed, `left-for-builder`: K3b's sentence built, T5's grammar a stated limit of 1.0 (`close-out`) |
| WC3-12 | minor | fixed | `skills-control` step 3 takes the finding's words (`[commands]` and each `[[component]]`; never `test_report`; the read-only commands inside the caller's own worktree) and claims `WB-auto-allow-6` by its id, `fixed` |
| WC3-13 | minor | fixed | One owner an id, in `ORDER.md` 5: `P3REQ-09` `spike-walled` (parts 2 to 4), part 5 recorded by `prelude`; `AU-S2-01` `story-rest`, part 5 recorded by `wf-spec` and `wf-plan`; `d33-fix-2-C2-3` `team-sync`, part 4 by `team-harness`; `WB-walls-write-4` stays `status`', K2's part recorded by `skills-authoring`. `WB-export-1` is claimed by its id. The entries the triage file lacks: section 3, item 8 |
| WC3-14 | minor | fixed | `wf-spike-discover` 4.2 gains row A8 (`survey-upkeep` 3.5, `create_spike`); until it lands `spike open --name` answers the worktree remedy, which the run relays; `rp::named` holds both paths |
| WC3-15 | minor | fixed | `gate-sweep` 1.3 and GS-4: F-CHOICE reaches the sweep through `gate spec --full` when `flags-plan` lands; `flags-jobs` builds the `flags` check |
| WC3-16 | minor | fixed | `wf-spec` H1 and `flags-plan` each add a statement of its own after `metrics` is built in `gate_spec.measure`, `metrics["items"]` and `metrics["flags"]`; neither edits the dict literal. Both plans and both `paths.txt` comments say so |
| WC3-17 | minor | fixed | ST-4's text is `ORDER.md` 9.5; it goes into `lint`'s plan at its cut, else to `lint-close` (section 3, item 4). `skills-tools` no longer writes it as a finding of its own |
| WC3-18 | minor | fixed | `ORDER.md` 6.5. `team-sync` takes the job `git-floor` in `ci.yml` and T7's clause in `T/lint/test_ci_workflow.py`; `team-harness` the job `team` below it. Two jobs, not one: folded, two units would edit one job. The spec rows and the root `next.yml`: sections 4 and 3 |
| WC3-19 | minor | fixed | The four amendments of `../SHARED-FILES.md` are written out in section 3, item 2, for the orchestrating session; this step may not edit that file. `ORDER.md` 6.2 and 7 state the same rules for the wave |
| WC3-20 | minor | fixed | `ORDER.md` 1.1 names, beside each statement, a test the unit does not edit: `U/test_story_ready.py` and `TH/test_step_results.py` for `survey-build`, `U/test_delivery_local.py` for `delivery-governed`, `test_current_and_drift` for `origin-verdict`. `survey-build` and `delivery-governed` say so in section 2 |
| WC3-21 | minor | fixed | `delivery-governed` section 2: `D/__init__.py` keeps its docstring's list and no import; `rules-bash`'s seven tables after `MERGE_ARGV` in `D/host.py` are a hunk it grants. `paths.txt` has the line |
| WC3-22 | minor | fixed | `X/test_story_rest__flags_story.py`, the same content and writer (`flags-story`, `paths.txt`, `ORDER.md` 6.1 promise 9). `RS` P10 and `RW` S4 still spell it the other way; `ORDER.md` holds |
| WC3-23 | minor | fixed | `ORDER.md` 7, rule 3: the second of `rules-bash` and `origin-verdict` to land runs `TH/test_latency.py` with every row and returns the median. Both plans cite it |
| WC3-24 | minor | fixed | `ORDER.md` 9.5 has the sentence; `spike-walled` no longer names `survey-build` and `gate-sweep` as walkers. For the cut notes of `verdicts-rest` and `status` and for `close-out`: section 3, item 4 |
| WC3-25 | minor | fixed | `flags-story` N1 cites platform items 82 and 95; the probe is gone |
| WC3-26 | minor | fixed | `gate-sweep` has no line for `walls.toml` or `U/test_policy.py`. In `U/test_policy.py` only `team-sync` changes a value; `rules-bash` gets its lines only on a yes to question 9 |

## 2. The findings the groups left open

What each group's integrator did is in `RESOLUTIONS-<group>.md`; this is what the close added.

| Id | Outcome | What was done |
|---|---|---|
| WG3-state-3 | fixed | (d) The taker of `maintain`'s one batched `merge` decision is `wf-maintain` (wave 4), with a hunk in `FR/maintain.py`. An approval of the batch approves each story's own `merge.<s>`, a reject rejects each, under the run's lock, so `close_pull`'s rule holds unchanged. In wave 3 each waiting story gets its own decision. `ORDER.md` 9.5; the sentence for `decision-kinds.toml` is item 9 of the spec pass |
| WG3-state-10 | fixed | S1a to S1e are `survey-build`'s (`RS` P9; `ORDER.md` 6.1, promise 7), listed, so the `wf-*` cross tests carry their stage-done part. S1f and the ingest packet rows are `survey-upkeep`'s (promise 8). `spike_findings` is struck for wave 3: no table says which agent rows a story dispatches, so `spikes.covers` cannot be proved; `story-rest` builds no S3 and no D7 and hands it to `close-out` as SR-3 (`ORDER.md` 9.5) |
| WG3-gates-2 | fixed | `survey-build` 3.2 opens `merge.<s>` with `digest` the closure's `delivery.patch_id` and its dependencies; `mg::merge` asserts the digest (`ORDER.md` 6.1, promise 5) |
| WG3-gates-3 | fixed | `survey-build` 3.3: `descope` calls `governed.close_pull` first and holds no host code |
| WG3-gates-8 | fixed | `survey-build` 3.2, the `maintain` row: the report takes `sweep_data`, a critical unfixable finding opens `finding.maintain`, then `drop_run` (`RS` P9 c; promise 6) |
| WG3-gates-15 | fixed | `survey-build` D4: the gate's part of what a route requires is `GR.required`, the review part is tied to `GR.reviews` by `gate-release`'s cross test; `baseline_parts` left `config.frame` |
| WG3-gates-5 | needs-a-person | Question 3 of section 6. Built: a person pushes `hotfix/<v>` once; `survey-upkeep`'s hotfix opening notes G-T's remedy |
| WG3-gates-19 | needs-a-person | Question 7 of section 6. Built: a sweep with `commands.audit` unset passes, and the `maintain` report says the audit was not measured |
| WG3-gates-22 | fixed | Two jobs, kept apart, in landing order (`ORDER.md` 6.5); `paths.txt` has both `ci.yml` hunks and `team-sync`'s in `T/lint/test_ci_workflow.py` |
| WG3-gates-25 | fixed | `ORDER.md` 6 and 8, `../ORDER.md` 4 and `paths.txt` carry each gate unit's needs, After and paths |
| WG3-rules-13 | needs-a-person | Question 9 of section 6, a wider grant. Built: the row `other` runs no git command |
| WG3-rules-16 | fixed | The After entries and the hunks of `RES` 3 are in `../ORDER.md`, `ORDER.md` 2 and 8, and `paths.txt`. Not taken as After: `auto-allow`, `gate-guard`, `cycles` (wave 1) |
| WG3-workflows-5 | fixed | The close chose (a): `survey-build` takes S1a to S1e now, `survey-upkeep` S1f; S2 is struck. The conflict over a `spec` review at its cap is settled by `RS` P9's table: `blocked` with `cap` closes at perimeter `spec` and holds at `plan` |
| WG3-workflows-9 | fixed | The fix is `spike-walled` D10; `wf-spike-discover` is cut After it and `rp::second_session` holds the attached runner's write and increment, with their blocked twins. `X/test_spike_walled__wf_spike_discover.py` is not written |
| WG3-skills-1 | fixed | The frame F-a to F-i, with its Facts, is `ORDER.md` 10, kept once: `RK` section 2 now points there, and the three plans' citation follows. The sentence for `topics/skill-file.md` is item 2 of the spec pass |
| WG3-skills-4 | fixed | ST-4 goes to `lint` at its cut (WC3-17); each skills unit gives the two functions a body less its blocks meanwhile |
| WG3-skills-5 | fixed | The reading of `../wave-2/LAUNCH-NOTES.md` row 6 is confirmed (the note forbids the rooted path that a failed substitution would have needed); F-h stands |
| WG3-skills-8 | needs-a-person | Probe P10-1 of section 5, before the first of the three units is cut |
| WG3-skills-11 | fixed | The After cells are in `../ORDER.md` (the wave 1 units asked for need no entry); the promise is `ORDER.md` 6.1, row 11; the lines are in `paths.txt` |

## 3. For the orchestrating session

Not given to a unit.

1. **`../ORDER.md`** is changed (section 7). To follow from it: `../PACKAGES.md` (S3 gains the unit
   `survey-upkeep`), `rewrite/STATE.md`, the launch file and the argument tool for wave 3.
2. **`../SHARED-FILES.md`,** five amendments.
   - Row "Commands", after "`config-set` (2), then nobody": "but `prelude` (3), which adds one
     `elif` to `empty_of` in `C/dispatch.py` (its H5)".
   - Row "Hook rule rows in `H/registry.py`", after "rows stand in landing order", `RES` 3.3's
     words: "but `script-origin`, which stands directly above `step-results` (D36-2): the runner
     runs `PreToolUse` rules in table order, and that rule sets the verdict `step-results` reads in
     the same call". In the paragraph on the additive list: "order carries no meaning, but for that
     one row of the hook registry".
   - The paragraph on the additive list gains: "A unit that takes a row out of a file on the list
     names it as a hunk in `paths.txt` (`team-sync`: `team.pending` of `V/doctor/table.py`); a sync
     does not keep a removed row."
   - Row `ci.yml`: `team-sync` joins the units that add a job; "`team-sync` also adds T7's clause
     for a test directory outside `testpaths` to `T/lint/test_ci_workflow.py`".
   - Row "Schema files": "in wave 3 `flags-story` edits `story-unit`, `evidence-record` and
     `implement-data`; `prelude` `survey`; `team-sync` `clone`; `origin-verdict` `caller-marker`,
     and it adds `workflow-launch`". Row "Story-path code": from wave 3 on the rule is
     `wave-3/ORDER.md` 1.
3. **`../additive-files.txt`:** nothing for this wave. `sync.ROWS` in `S/sync.py` is `team-sync`'s
   own table; whether it joins the list is decided at wave 4, when `team-claims` adds to it. No
   group asks a change of `rewrite/tools/` or of a script under `rewrite/workflows/`.
4. **Corrections of wave 2 plans at their cut.**
   - `spike-bounds`: the step-key admission of `ORDER.md` 9.3 (the optional `step` of
     `spike-admission`; the label read at `SubagentStart`; `asker_mismatch`), after probe P10-13.
   - `agents-builders` (A4) and `agents-support` (A5): RB-5, "with no attribution line" in the
     commit sentence of `P/methods/tdd.md` and of each other method that commits. It must be on the
     trunk before `rules-bash` is run through the story.
   - `rules-order`: RB-1, in `SP/rules/merge-guard.md` "runs `gh pr merge`" becomes "runs the host
     tool's merge command (`host.MERGE_ARGV`)".
   - `lint`: ST-4, with T15's case (`ORDER.md` 9.5); if `lint` is cut first, `lint-close`.
   - `verdicts-rest` and `status`: a walk of `.factory/holdout/evaluations/*` takes only names
     that match `CYCLE_ID_RE`; `_spikes` is none. Also for `close-out`'s list (`review show`).
   - `verdicts-rest`: the join over `ITEM_SOURCES` gets the public name `verdicts.items(root,
     workflow, subject) -> list[str] | None`, so that `survey-build` needs no hunk there.
   - `status`: its `spike_worktrees` repair is one callable in a file `survey-upkeep` can name; the
     example of `SP/topics/status-report.md` reads `"command": "wave"` (SC-2).
5. **Corrections of wave 3 plans at their cut,** beyond what each unit built: whether the reader
   of `PartRow.story_gate` lies in `G/gatelib.py` (if not, `gate-release` has no hunk there and
   `flags-story` need not wait for it); where `check` of `R/secrets.py` takes `flags-story`'s call
   after `rules-bash`'s rewrite; whether `vsdd gate plan` answers `metrics.lacks` in a cycle with
   no story (`wf-plan`, question 2 of its plan); the step names of `discover.js` and `ingest.js` as
   built, for `survey-upkeep` 3.8; `survey-build` and `team-sync` from a base that holds seam 3.
6. **The root `.github/workflows/next.yml`** gains the jobs `git-floor` and `team` as `team-sync`
   and `team-harness` land (D39 answer 15). Its first push with them is probe P10-11.
7. **Before `rules-bash` is run through the story,** in a fix round on the trunk, before the unit
   is cut (`E/` is fenced in this wave).
   - The driver. In `next/tests/e2e/probe.py::_command` the `--settings` JSON becomes
     `{"sandbox": {"enabled": false}, "attribution": {"commit": "", "pr": ""}}`. Platform item 93:
     empty keys remove the platform's trailer, and `--settings` outranks the project's file.
   - The fixture. The story-ready project writes no `.claude/settings.local.json` with an
     `attribution` key, because the local file outranks the project's. Its `.claude/settings.json`
     may carry the same two empty keys for a run made without the driver.
   - User settings. Without `--user-settings` the driver already passes `--setting-sources
     project,local`, so a person's own settings file cannot add a trailer. With it, the order of
     `--settings` against the user's file is not shown (item 93, "Not shown"): such a run is
     reported, not relied on.
   - `[hooks.rules.bash-git]`: no key is set. `attribution` stays `block`, so the run tests what a
     person gets.
   - Reviewer rows that need `commands`: none. The story's reviewers have no shell (`adversary`,
     `code-reviewer`, `security-reviewer`, `scenario-reviewer`); `ui-reviewer` has one and runs only
     in a UI story, which the story-ready project has not; `holdout-evaluator` has `commands = []`
     by design. The rows that run git in the story already hold `git-commit` and `git-read`. A
     reviewer's git call in the run is a defect of its method, not a missing grant.
   - RB-5 on the trunk first (item 4). Otherwise each builder commit that carries the model's own
     "Generated with Claude Code" line is refused once, and `rules-bash`'s return counts it.
8. **The ledger.** The triage entries of `ORDER.md` 5: four ids move to `survey-upkeep`;
   `P3REQ-09` to `spike-walled`; new entries for `WR-init-detect-F1-1` (`team-sync`),
   `WB-auto-allow-6` (`skills-control`), `WR-export-16` (`skills-tools`), `WB-export-1`
   (`skills-authoring`), `P9A-3c` (`skills-control`), `P9A-3b` (`origin-verdict`). The finding about
   the `preview` skill's read of its `guide.md` is recorded against K3a and H6 and belongs to no
   unit of this wave. `S6B-first-run-4` (one table for the record caps) has package S2a, which no
   unit to come builds outside the hub: it needs an owner, `close-out` or `e2e-story`.
   `D36R-F-1` has no package and still needs the user.
9. **OV-1 before `origin-verdict` is cut** (item 1 of the spec pass): `observe`'s scan fails on an
   undocumented event type, and `lint-close` sorts the registry by `tables/rules.toml`.

## 4. The spec pass

Texts the plans want in spec files that no package of theirs implements, or that no unit of the
wave can reach. One round on the trunk before the units are cut. Word for word where a plan gives
the words.

1. **OV-1** (H1, B4b; `RES` 5), before `origin-verdict` is cut.
   - `tables/event-types.toml`: `workflow.launched` = "a `Workflow` launch was recorded (extra: run,
     workflow, resume, keys)"; `workflow.launch_unread` = "a launch could not be read, or its line
     not written (extra: reason)"; `session.end` gains `launches_pruned`.
   - `tables/events.toml`: a `PostToolUse` row (`^Workflow$`, notify, 5, `["script-origin"]`); eight
     events; `PostToolUse` out of the unwired list.
   - `tables/rules.toml`: `[rules.script-origin]` before `[rules.step-results]`, as the row of the
     plan's 3.3 (result "None", relax "Locked", fail "open").
   - 18 rules in `overview.md` and `topics/hook-runner.md`; eight events there and in
     `topics/hook-wiring.md`. `topics/rule-model.md`: the rule's two writes.
     `schemas/caller-marker.schema.json`: the property of the plan's 3.4.
2. **`topics/skill-file.md`** (no package; SC-6) gains `ORDER.md` section 10, F-a to F-i, as "The
   frame", and the sentence: "`lint-close` (B6) holds every skill file to it in L-SKILL; `preview`
   is brought to it or named as the exception."
3. **`SP/rules/auto-allow.md`** (H6, closed; RB-2), after "the `git-read` family": "of git; the
   host tool's read commands meet the prompt".
4. **`SP/topics/gates.md`** (GR-8; `RG3` Q4): "`--only <check>` answers and records under
   `<subject>.<check>`, so the record of one check never stands for the whole gate. `--only` on a
   check that is not due passes, names the reason in `metrics.skipped` and writes that record."
5. **`SP/workflows/maintain.md`** (W11, whose unit is wave 4; GS-1): "(when service clones exist)"
   becomes "(when `commands.fidelity` is set)".
6. **`SP/packaging/ci.md` and `tests-python.md`** (B7, B0, closed).
   - `ci.md` gains the row "`team` | Ubuntu with git 2.34 in a container, and macOS, on both
     Pythons | `pytest tests/team` | 2 to 6 min", and the cutover list gains four names
     (`team-harness`, finding a).
   - `tests-python.md` gains "`tests/team/` - the two-clone harness and the team proof's
     scenarios ([[packaging:proof-team]]); outside `testpaths`, run by the job `team`."
     (`team-harness`, finding d).
   - For `team-sync`, the close's words: `ci.md`, "`git-floor` | `ubuntu:22.04` in a container,
     git 2.34.1 | `uv run pytest -q tests/gitfloor` | under 2 min"; `tests-python.md`,
     "`tests/gitfloor/` - the git facts M1 rests on, at the floor; outside `testpaths`, run by the
     job `git-floor`."
7. **`config/spikes.md` and `topics/named-spikes.md`** (S1, closed; SB-F2), `RS` P13's sentence:
   "a spike worktree is removed once its entry is recorded and `spikes.retain_days` have passed, or
   its asking story is delivered; never while the entry is open; one with changes is kept and
   listed; the branch is kept". `survey-upkeep` writes the same sentence into its own
   `topics/worktrees.md`.
8. **`topics/state-layout.md`** (S1, closed; FP-1) lists `local/flags.json`, F-FILL's memory;
   `flags-plan`'s builder gives the line.
9. **`SP/tables/decision-kinds.toml`,** kind `merge` (G4B-7), the close's words: "In `maintain`,
   one decision names every waiting story: an approval approves each story's own `merge.<s>`, a
   reject rejects each (built with `maintain.js`, wave 4)".
10. **`records/run.md`** (S2a, closed; SB-F9): the sentence `survey-build`'s builder records for
    `P3REQ-07` part 4, applied when that record exists; otherwise `close-out`.
11. **`SP/topics/{spikes,walled-findings,information-walls}.md` and `[rules.spike-bounds]` of
    `SP/tables/rules.toml`** (no package; SW-3): the quoted sentences of `spike-walled.md` section
    5, D1 to D5 and D10, each where its file states the matter.
12. **`SP/commands/retire.md`** (S6, closed; ST-2): "The main session runs it in the `defer` and
    `research` skills" becomes "The main session runs it in the `defer` skill, and for a research
    report when the person asks."
13. **`SP/records/evidence.md`** (S2a, closed). GS-5: "The sweep keeps each command check's output
    beside its record, and each check's sweep data under `data/<run>/`." FS-2: "A record may carry
    `metrics.flags` ([[table:flag-checks]])."
14. **`SP/commands/note.md`,** Syntax (SC-1): "`vsdd note '<text>'`: one single-quoted argument
    that holds no single quote; a double-quoted text gets no caller marker
    ([[topic:caller-identity]])."

## 5. Probes owed before a unit is cut (round 10)

"Scratch": on a scratch plugin in a scratch project outside the platform's temporary tree, before
the unit is cut. "Built": it needs the unit's built files; the unit is built on the documented
behaviour and answers "unmeasured" where it cannot tell, and the probe runs after. No probe copies,
changes or writes under a person's Claude Code configuration directory or installs anything into
it.

Answered by the platform record, so not listed: `flags-story`'s "a step returns the gate's
`metrics` whole" (items 82 and 95); `P3COV-09` part 3 (item 89).

| # | Waits | Probe | A yes | A no | Kind |
|---|---|---|---|---|---|
| P10-1 | `skills-control`, `skills-authoring`, `skills-tools` (the first of them) | Is `$ARGUMENTS` replaced (1) in a typed main-session plugin skill, (2) in a model-visible skill called through the Skill tool, (3) in a typed `context: fork` skill's task? Item 73 shows plugin variables, not `$ARGUMENTS` | F-b as written | On (1) or (2): F-b's fallback sentence. On (3): both forks of `skills-tools` become main-session skills that dispatch the researcher | Scratch |
| P10-2 | `skills-tools` | A forked researcher calls a listed MCP tool, `WebSearch` and `WebFetch` without `ToolSearch`; its `Write` under `.factory/research/` carries `agent_type` `vsdd-factory:researcher`; the fork returns within the same turn | `P3COV-09` closes | The forks become main-session dispatches: a fix round of its 3.1 to 3.3 and D1 | Built |
| P10-3 | `skills-control` | One real `/vsdd-factory:drive` session over two workflows, a pause, a typed `decide` and the resume | As planned | The "three human actions" of `SP/skills/drive.md` do not hold; what replaces the loop goes to the user | Built, with two `wf-*` units |
| P10-4 | `prelude` | Does a workflow script see `budget` with `total` and `remaining()`? | The token floor works; `SL1-22` closes | It never fires, and `prelude-steps.md` says so; no code changes | Scratch, at any time |
| P10-5 | `wf-ingest`, `wf-plan` | How many steps does one `parallel()` call run at once, and are twenty writing steps refused? | `WIDTH` may rise | `WIDTH` falls to what holds; the write stage runs in batches | Scratch |
| P10-6 | `wf-spec` | Does a step whose schema leaves `data` an open object return the keys its method names? | D13 | Two schemas would join the registry, which reopens D40 answer 23: it then goes to the user | Scratch |
| P10-7 | `flags-plan` | Does a variable set only by the Bash tool's shell start-up reach a hook process? Item 78 covers `env` from settings. Run with `ZDOTDIR` set to a scratch folder, so that no file of a person is touched | The briefing's warning is whole | It is a lower bound, `vsdd status` is the full check, and a sentence goes into `SP/config/flags.md` | Scratch |
| P10-8 | `spike-walled` | Does `Grep` from the project root print lines of a file in a kept worktree under `.claude/worktrees/` while no exclude line names it? Item 14 covers an excluded folder only | SW-6; the bound blocks a search from above | The limit loses that clause | Scratch |
| P10-9 | `origin-verdict` | Does the `began` line always land before the in-flight step's next call, also for a `/clear` between two steps? Item 68 shows one case | As planned | That call is told `platform_unrecognised`; nothing is admitted either way | Scratch; it holds no cut |
| P10-10 | `wf-spike-discover` | Does a typed `spike open x -- a "b"` reach `args` whole? Item 31 left `--` and quotes untested | As built | D5's separator changes, the grammar only | Scratch |
| P10-11 | `team-sync`, `team-harness` | The first push with the jobs `git-floor` and `team`: does `ubuntu:22.04` give git 2.34.1 and an sshd the job can start; does the container leg run as root with a checkout that has no git? (the plans' P-TEAM-CI) | Nothing changes | git 2.34.1 is built from its release archive, pinned by digest; the sshd leg stays a stand-in; `team`'s Linux leg runs under `docker run` | Built; the push waits for the user's word |
| P10-12 | `delivery-governed` | `gh pr close` of an open and of a closed pull request: the exit status and the state after, with `delivery-pr`'s P-GH, in a scratch repository the user names | As planned | `host.close` and the double change only | Scratch, before the cut |
| P10-13 | `spike-bounds` (wave 2), then `spike-walled`'s S3 | At a workflow step's `SubagentStart`, and at its first `PreToolUse`: is the step's entry (`agentId`, `label`) already in the session's `workflows/wf_<run id>.json`? Does the `SubagentStart` payload itself carry the label? | The hook records the step key from the label (`ORDER.md` 9.3) | The other way, a clerk step that records the admission from the script's own text, needs a new command and goes to the user; until then the limit stands | Scratch, before `spike-bounds` is cut |

## 6. For the user

Each is built on its default; none holds a unit. None repeats a question that D39 or D40 answers:
`origin-verdict`'s Q2 (D39 answer 18 decides the behaviour) and `gate-release`'s coverage floors
(D40 answer 5 leaves `coverage.min` empty) are not asked again. "New capability" marks a question
whose other answer the design does not have: nothing of that answer is designed before the user
answers.

| # | Question | Default built | Unit |
|---|---|---|---|
| 1 | Is a closed named spike's branch kept for good, or deleted with `git branch -D` at retention, which can lose a person's commits? | Kept | `survey-upkeep` |
| 2 | Is a hotfix's version the last release's with its last number raised by one, or asked of the person? | Raised by one | `survey-upkeep` |
| 3 | In `pr` mode, may the tool push `hotfix/<version>` to the remote? **New capability:** a push of a target branch, which D38 rules out | Decided yes (D41): `delivery-governed` D7 creates the branch by one plain push; a person's push remains only where the repository refuses the tool's (`ORDER.md` 9.7) | `delivery-governed`, `survey-upkeep` |
| 4 | Is a dependency "beyond" what was approved by equality of the constraint's text, or by version range? | Text | `delivery-governed` |
| 5 | `perf` compares with the same benchmarks at the cycle's base, by `perf.regression_pct` (D40 answer 5: 10). Should there be a file of absolute budgets? **New capability:** a new artifact kind | The percent only | `gate-release` |
| 6 | The audit has no report format, so the gate cannot tell which vulnerability is critical or fixable. Should the gate itself open the `finding` decision through a key `commands.audit_report` (SARIF)? **New capability:** a new key | The triage step and the checkpoint open it | `gate-sweep` |
| 7 | Should a sweep with `commands.audit` unset fail? | It passes, and the `maintain` report says "the dependency audit was not measured" | `gate-sweep` |
| 8 | May a caller that holds `git-read` run `gh auth status`, the command `secrets`' fix line names? | Yes | `rules-bash` |
| 9 | May the platform's own agents (`Explore`, `Plan`, `general-purpose`: the wall row `other`) run git's read commands in a factory project? **New capability:** a wider grant | Decided yes (D41): the cell `commands = ["git-read"]` of the row `[other]` (`ORDER.md` 9.7, with the limit RB-6) | `rules-bash` |
| 10 | Until the step key is recorded (`ORDER.md` 9.3), may a walled finding be returned on a `--step` the runner types? | Yes. The stricter answer returns none, so a walled question runs again | `spike-walled` |
| 11 | The `spec` workflow takes an argument `variant` that the spec names and gives no meaning. **New capability,** for any other meaning than the one built | A design variant the person already prefers, read by the `ux` step alone | `wf-spec` |
| 12 | Is `source` of an ingest the name of a clone a person made, or a path or URL that the tool fetches? **New capability:** fetching is a new command | A clone's name | `wf-ingest` |
| 13 | `ingest-synthesis`: a step of the script, or the method retired (AA-1)? | A step | `wf-ingest` |
| 14 | Which research lanes of a scan are "configured"? **New capability** for the other answer, a key under `[discover]` | `market` and `competitors` always; others by a stored source's name | `wf-spike-discover` |
| 15 | The brief threshold (above 6 of 10), 12 candidates and 600 characters a summary as constants; three literal shapes of `spike.js` and `discover.js` with no schema file, as D40 answer 23 treats such fields | Constants; the literals | `wf-spike-discover` |
| 16 | `--repo` in `setup`'s argument hint has no meaning in the design. **New capability:** a meaning for it | Dropped from the hint | `skills-control` |
| 17 | May the technical-writer write documentation outside a story worktree when `author doc` dispatches it? **New capability:** a wider grant | No: `author doc` takes a story id | `skills-authoring` |
| 18 | A research report that a new one replaces is deleted only on the person's word, because a typed fork gives the main session no turn. The other shape retires it on a subagent's word | The fork | `skills-tools` |

If probe P10-13 answers no, one more follows: a command by which a shipped script records a spike
runner's step before it starts (a new capability).

## 7. What changed in `../ORDER.md`

No unit changed its wave. One unit was added to wave 3, and what waits for what changed.

| Unit | Change |
|---|---|
| `survey-upkeep` (new, wave 3) | A row: the part cut out of `survey-build`; After `survey-build`, `baseline`, `delivery-pr`, `team-core`, `status`. The counts follow: 97 units, 21 in wave 3 |
| `survey-build` | Its "Builds" and "Owns" cells lose what moved (`S/remeasure.py` among it). After gains `survey-story`, `gate-wave` and, inside the wave, `prelude` |
| `prelude` | After gains `config-set`, `survey-plan`, `schemas`, `gate-plan`, `agents-support`, `lint` |
| `gate-release` | After gains `verdicts-rest`, `config-set` |
| `gate-sweep` | After gains `gate-plan`, `wave-checks`, `config-set` and, inside the wave, `gate-release` |
| `delivery-governed` | After gains `gate-wave`, `verdicts-rest`, `team-core`, `schemas` |
| `rules-bash` | After gains `delivery-pr`, `rules-secrets`, `config-set`, `spike-bounds` |
| `origin-verdict` | After gains `config-set` |
| `spike-walled` | After gains `flags-core` |
| `story-rest` | After gains `agents-analysis` and, inside the wave, `prelude` |
| `wf-spike-discover` | After gains, inside the wave, `prelude` and `spike-walled` |
| `wf-spec`; `wf-plan`; `wf-ingest` | Each After `prelude`; `wf-spec` also `verdicts-rest`, `rules-order`; `wf-plan` and `wf-ingest` also `schemas` |
| `skills-control`; `skills-authoring`; `skills-tools` | After gains `agents-architect`, `team-core`, `lint`; `survey-plan`, `status`; `lint` |
| `team-sync`; `team-harness` | After gains `doctor`; `config-set` and, inside the wave, `team-sync` |
| `flags-story` | After gains `jobs-rest` and, inside the wave, `survey-build`, `team-sync`, `rules-bash`, `gate-release` |
| `flags-plan` | After gains, inside the wave, `flags-story`, `team-sync` |
| `release` (4); `team-claims` (4) | After gains `survey-upkeep`: the first reads the hotfix cycle, the second adds adoption's rules |
| Section 6, the wave 3 rows | They point at `ORDER.md` 6 of this wave; two rows added for the After needs and for the promises |

Not changed: `hub-state`, `origin-refusals`, `wf-wave`, `wf-verify` and `wf-maintain` (4) keep
`survey-build` alone. No After entry names a unit of wave 1 that the master row did not have.

## 8. What was written

- **Twenty plans corrected, one rewritten, one new.** Every plan is under 28,000 bytes and has its
  eight sections; the largest is `prelude.md`, 27,998. `survey-build.md` is rewritten as the first
  part and `survey-upkeep.md` is new; both were written whole. `story-rest.md` lost S3, D7 and
  the rows of the struck `spike_findings`. One batch of `team-sync.md`'s corrections was applied by
  script and the rest by hand. To pay for late additions, two texts moved out of plans unchanged
  and are cited: T-HISTORY's and T-PUSH's spec sentences of `team-sync` (`ORDER.md` 9.1), and
  ST-4's text of `skills-tools` (`ORDER.md` 9.5).
- **`ORDER.md`,** rewritten: section 1 as the orchestrating session wrote it, with the table of
  story-path statements under it; the twenty-one units; no seam; findings by unit; promises 1 to
  16 with signatures and cross tests, the rows, the After table, the environment rule and CI; the
  rules of the wave; the stages and the files two units change; the texts decided at the close;
  what is handed to wave 4 and later; the frame of a skill file, whole.
- **`paths.txt`,** new: 373 rules for twenty-one units. Checked by script: every line parses as
  `unit_scope.py` reads it; every unit has an `own` rule; no path has two owners; every file the
  group returns name is covered by its unit's lines, but for the two cross tests that were struck
  and the one that was renamed; every spec path exists.
- **`RESOLUTIONS-skills.md`:** its section 2 now points at `ORDER.md` 10, so that the frame is
  kept once.
- **`../ORDER.md`:** section 7.
