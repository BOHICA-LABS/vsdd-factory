# Wave 3: the review across the planning groups

Written 2026-11-27 for the planning close of wave 3. What I read:
- the five group returns (`rewrite/findings/results/widen-plan-wave3-{state,gates,rules,workflows,skills}.json`, each whole);
- `../ORDER.md` (sections 1 to 4 and 6), `../SHARED-FILES.md`, this directory's `ORDER.md` (`paths.txt` does not exist yet);
- `rewrite/findings/triage/widen-wave3.json`;
- the five `RESOLUTIONS-*.md` files, wherever a return cites them;
- of the 20 plans, the sections that carry an interface crossing groups: sections 2 to 4 and 8 of `survey-build`, `team-sync`, `prelude`, `story-rest`, `rules-bash`, `origin-verdict`, `delivery-governed` and `gate-release`, and the cited lines of the others.

I also read, as code, `next/tests/hooks/runner_helpers.py`, `next/tests/e2e/probe.py`, `next/plugins/vsdd-factory/py/vsdd/state/spikes.py`, `walls.toml` and the agent files. Nothing in this review asks a plan to wait for code.

Paths are abbreviated as in `../ORDER.md`. RS, RG, RW, RES and RK stand for `RESOLUTIONS-{state,gates,workflows,rules,skills}.md` in this directory.

## 0. Verdict

The twenty units fit together. There is no blocker: every interface one group needs is provided by a plan of another group, in the same words. The exceptions are three things no plan of the wave provides (WC3-4, WC3-6, WC3-10), and each is settled below. There are eight majors:

- **Missing After cells.** `../ORDER.md` lacks After cells for the files units edit: worst for `prelude`, the head of the workflows chain (WC3-1), and for nine others (WC3-8).
- **Order inside the wave.** Rule 2 of `ORDER.md` section 1 is broken in five story-path files where two plans edit and no order is written. The State group's "built at the same time, a replay" is one case (WC3-2).
- **Decoding.** `team-sync`'s new decoding moves a crash from reading a record to writing one. The store's half has no unit to come (WC3-3).
- **The step-key admission** that `WR-registers-spikes-14` needs is defined in no plan (WC3-4).
- **`rules-bash` blocks what it cannot read.** It blocks a commit whose message it could not read, and the model's own "Generated with" line is blocked unless the builders' methods change first (WC3-5).
- **The `trivial` route** cannot close `verify` (WC3-6).
- **Cross-test environment.** No cross test names the hook runner's environment, and an inert runner passes a test that expects a pass (WC3-7).

There are eighteen minors.

Decided here:
- **`survey-build` is split.** The part with the hotfix opening, adoption, spike worktrees, the late baseline measurements and the repairs becomes a new unit, `survey-upkeep` (section 3.1).
- **No seam 4.**
- **Order of build.**
  - Ten units start at once.
  - Eight more follow, each after one or two of the first ten: `survey-build` and the five workflow units after `prelude`, `gate-sweep` after `gate-release`, `team-harness` after `team-sync`.
  - Then `survey-upkeep` and `flags-story`.
  - `flags-plan` comes last (section 11).

## 1. The interfaces that cross groups

Each line of `provides_other_groups` and `needs_other_groups`, checked against the plan that provides it. "Same" means both plans state it in the same words; otherwise the finding is named.

| # | Provider -> consumer | Interface | State |
|---|---|---|---|
| 1 | `survey-build` -> `wf-spec`, `wf-plan`, `wf-ingest` | RS P9: stages a gate judges, done with no step record; `review` done by `unit_outcome.verdict_closes(verdict, perimeter)`; `config.frame.items` (perimeters `spec` and `plan`, `ingest` included); `ui` and `scenario_rounds_used` for `spec`; `rounds_used` and `waived` on path A | Same. It meets RW S1a to S1e, but not S1e's packet rows. S1f has no builder (WC3-10). P9's table settles RW's question on a `spec` or `ingest` review at its cap: `blocked` with reason `cap` closes at perimeter `spec`, and holds at `plan`. `wave-3/ORDER.md` 6 must list S1a to S1e, or the `wf-*` cross tests keep only their `unit_tree` part (RW S1, "The cross tests") |
| 2 | `survey-build` -> `wf-*` | `worktrees.unit_tree(root, 'spec' \| 'plan' \| 'ingest', subject)` -> the project root | Same (survey-build 3.5; RW S1) |
| 3 | `survey-build` -> `gate-release` | `WT.target_of(root, config, cycle: dict) -> tuple[str, str]`; `FR.verify.required_checks(route, kind, first_release) -> Required(checks)` | Same (survey-build 3.5, 3.7; RS P2; RG Q2, Q3) |
| 4 | `gate-release` -> `survey-build` | `GR.standing(project, cycle, *, head="")` with its twelve keys; `GR.review_rounds(project, subject)`, P7's keys plus `proven`; `GR.required(route)`; `GR.reviews(route)`; `GR.DESIGN_CHECKS` | Same (RS P2; gates return). The `trivial` route is not covered (WC3-6) |
| 5 | `delivery-governed` -> `survey-build`, `story-rest` | Closure `delivery.{state, needs_person, detail, run, at, head, patch_id, dependencies, pr}`; `governed.close_pull(root, cycle, story) -> {ok, state, pr, error}`; `runs.run_set(..., cycle=None)` as `delivery-governed`'s hunk | Same (RS P3). `survey-build` 3.2 opens `merge.<s>` with `digest = delivery.patch_id`, which closes RG's blocker WG3-gates-2. `descope` calls `close_pull` first (3.3) |
| 6 | `delivery-governed` -> `story-rest` | `awaiting_merge` is `ok: true`, exit 0, `needs_person` one of `protected_path`, `dependency`, `configured`, `pr` the link or `""` (RW S8) | Same (`delivery-governed` section 2: the `..._wait` test, `governed.waiting`) |
| 7 | `gate-sweep` -> `survey-build`, `delivery-governed` | `GS.sweep_data(project, run) -> list[dict]`; `GS.drop_run(project, run) -> None` | Same (RS P9 c; RG Q6) |
| 8 | `flags-story` <-> `story-rest` | RS P10 = RW S4: `u.review_items`; `g.metrics.flags.review_items`; only `checked` covers a flag item; no hunk and no After between them | Same. The cross test's name is reversed (WC3-22) |
| 9 | `story-rest`, `prelude` -> `survey-build` | `spike_findings` in the story unit (RW S2) | Not provided. It is struck for wave 3 (section 3.2) |
| 10 | `team-sync` -> `team-harness` | `vsdd sync`; `sync.sync(root, reason, paths=(), *, run="", budget=60.0, call_seconds=30)`; `commits.flush(root, reason, *, run="", paths=None)` refusing M-NOREC; the `git-floor` job first in `ci.yml` | Same (team-sync 3.2, 3.3; RG Q13, Q14) |
| 11 | `origin-verdict` -> `team-harness`, every caller | `Ctx.origin = None` in `Ctx.__init__`; `write_marker` reads `getattr(ctx, "origin", None)`; `callers.caller()["origin"]` | Same. RG's worry about `U/state_fixtures.py::caller_marker` is met by the `getattr` |
| 12 | `origin-verdict` -> the command units | `RUN_COMMANDS`; a `pipeline` or `measure` command without `--run` is listed there or in `ACCEPTS_NOTHING` | Holds. Every command the wave adds takes `--run`: `gate release`, `gate sweep`, `story new-fix`. `vsdd sync` is in `[callers].author`. `plan schedule` and `gate ingest` carry `--run`, so RW S9's wish for them in the list is met by `GG.carries`, not by the tuple |
| 13 | `prelude` -> `spike-walled` | `runSpike`'s label `spike <n>: <stepKey>` (SW-1) | Same (prelude 3.1, p7). It is also the only carrier of the step key that the platform can see, so it becomes a promise to `spike-bounds` (WC3-4) |
| 14 | `spike-walled` -> `wf-spike-discover` | RW S3: `_attach` sets `entry["agent"]` to the attaching agent, the creator kept in `sessions`; writes in `.worktrees/spike-<n>/` and `spike record --increment` pass | Same (spike-walled D10). Decided: `wf-spike-discover` is cut After `spike-walled` (section 3.2) |
| 15 | `spike-walled` -> `prelude` | u10: a walled entry's reply carries the sealed entry, `finding` null except when cached | Same |
| 16 | `spike-walled` -> `survey-build`, `gate-sweep` | A walk of `.factory/holdout/evaluations/*` takes only names that match `CYCLE_ID_RE` | Neither plan walks the directory: RS P13 reads by path, and `gate-sweep` never names `holdout`. Nothing to build here. The sentence belongs to the walkers of wave 2 (WC3-24) |
| 17 | `rules-bash` <- `delivery-governed` | The hunk in `D/host.py` after `MERGE_ARGV`; `D/__init__.py` free of imports | `delivery-governed`'s plan names neither (WC3-21). `D/__init__.py` is today a docstring, and "the module list" means its text |
| 18 | `rules-bash` <- `flags-story` | Adjacent statements of `R/secrets.py::check`; `flags-story` second | Same (RS 3; RES 3.4) |
| 19 | `rules-bash` <- `skills-control` | RB-4, K1's part: step 11(b) is an offer, and N20 says what a no costs | Same. N20's sentence is incomplete (WC3-5) |
| 20 | `origin-verdict` <- the spec pass | OV-1 rows in `tables/{event-types,events,rules}.toml` | Listed in section 10.4 |
| 21 | `skills-control` <- `survey-build`, `status` | `route.next_step(root) -> {kind, command, args}`; `human` with `args.decisions`; `vsdd status --json` with `decisions[].packet` | Same (survey-build 3.6, row 19) |
| 22 | `skills-control` <- `prelude` | A `Workflow` run of `vsdd-factory:<name>` returns `next` and `progress` | Same: the slice's checkpoint shape (`SL6` D1), kept by every new script (story-rest 132; wf-spec 93) |
| 23 | Skills <- `lint` (wave 2) | ST-4: `AF.subcommand_problems` and `SL.mention_problems` take fenced blocks out | Not in `lint`'s plan; WC3-17 |
| 24 | `flags-plan` <- `wf-spec`, `prelude`, `origin-verdict`, `spike-walled` | Other statements of `G/gate_spec.py`, `V/config.py`, `S/artifacts.py` | Divided, but `G/gate_spec.py::measure` risks one statement with two editors (WC3-16) |
| 25 | `gate-release` -> `flags-story` (not in either return) | Q11's one condition in the green gate's baseline take "if it lies in `G/gatelib.py`", where `flags-story` inserts into `_green` | No plan names the pair (WC3-2) |
| 26 | `survey-build` -> `wf-spike-discover` (not in either return) | `WT.create_spike`, which `spike open --name` needs; without it the base answers with a worktree remedy | No need written, no promise (WC3-14) |

Checked and in order:
- **Shared names.** No new shared name is defined twice. `GR.DESIGN_CHECKS` and `GS.DESIGN_CHECKS` are two constants in two modules for two sets, each read by its own checks.
- **Commands.** No command is registered twice: `gate release`, `gate sweep`, `story new-fix` and `sync`, plus the option `survey --report-only`.
- **Registry rows.** None contradict: `bash-destructive` and `bash-git` sit at the end marker, `script-origin` directly above `step-results`, and the `PostToolUse` row goes in `EVENTS`.
- **Status sections:** `team`, `flags` and `survey_build`.
- **Doctor rows:** `team.*`.
- **Gates registered:** `release` and `sweep`.
- **Survey-table rows:** `team_sync` at `marker`, `flags_fill` at `settle`, `baseline_take` after `settle`, and `stages` at `done`.
- **Corpus entries:** distinct prefixes. None is a git or host call under a caller without a git family.

## 2. Findings

Severity is as the task defines it. "Close" means the integrator of the planning close.

### WC3-1 (major). `prelude` edits the files of five wave 2 units its After cell does not name
- **Plans:** `prelude`; `../ORDER.md`.
- **Problem:** `../ORDER.md` gives `prelude` one After unit, `origin-manifest`. Its hunks change files whose wave 2 owners are not on the trunk:
  - `C/dispatch.py` (H5) and `V/config.py` (H7), both `config-set`'s;
  - `S/survey.py::_empty` (H6), and the `survey-plan` tests that pin `config == {}`, which are `survey-plan`'s;
  - `SC/survey.schema.json` (H8) and `U/test_schemas_widen.py` (H9), which are `schemas`';
  - `T/lint/test_agent_files.py` (H4), which is `lint`'s;
  - `P/agents/clerk.md` (H3), which `agents-support` holds unchanged (its D7).

  Its section 4 also reads `gate-plan`'s code (N3) and `agents-support`'s built parts (N5). Cut by `../ORDER.md` alone, its builder would patch code that is not there. Five units of the Workflows group and `survey-build` wait on `prelude`, so this cell sets the start of most of the wave.
- **Resolution:** the After cell of `prelude` becomes origin-manifest, config-set, survey-plan, schemas, gate-plan, agents-support, lint. `../SHARED-FILES.md`, row "Commands", gains the exception for H5 (section 10.1).

### WC3-2 (major). Rule 2 is broken in five story-path files with two editors and no order
- **Plans:** `survey-build`, `flags-story`, `team-sync`, `flags-plan`, `gate-release`.
- **Problem:** Rule 2 of `ORDER.md` section 1 says that where two units change one story-path file, one is cut After the other. RS 3 says instead that `survey-build`, `team-sync` and `flags-story` "can be built at the same time ... each a replay". No plan names the `G/gatelib.py` pair. The files:

  | File | Editors |
  |---|---|
  | `S/story_unit.py` | `flags-story` (a statement before `_validate`) and `survey-build` (the literal of `build`, `UNIT_DECISION_KINDS`) |
  | `S/verdicts.py` | `flags-story` (the store-reading call of `_rebuild`) and `survey-build` (the public `items`, if `verdicts-rest` built none) |
  | `G/jobs.py` | `team-sync` (`JobSpec.self_collect`, two branches) and `flags-story` (`command_env`) |
  | `G/gatelib.py` | `gate-release` (Q11's condition, if it lies there) and `flags-story` (insertions in `measure`, `_measured`, `_red`, `_refreeze`, `_green`) |
  | `S/gitrun.py` | `team-sync` (`git()`) and `flags-plan` (`cat_file_batch` appended) |
- **Resolution:** `flags-story` is cut After `survey-build`, `team-sync`, `rules-bash` and `gate-release`, and `flags-plan` After `flags-story` and `team-sync`.

  In `S/story_unit.py` this reverses RS 3's order: `survey-build` goes first, because it is on the longest chain (release, hub-state and the three wave 4 workflow units wait on it). Putting it after `flags-story` would make it wait for `rules-bash`, `team-sync` and `gate-release` as well. RS P5's "`vd::close` with flags on" moves to `flags-story`'s `item::other_perimeters`, which already holds it.

  `flags-story` waits for `gate-release` even if Q11's condition proves not to lie in `G/gatelib.py`. The close cannot know where it will land, and `flags-jobs` (wave 4) waits on `gate-release` anyway.

### WC3-3 (major). `team-sync`'s decoding moves a crash from reading a record to writing one
- **Plans:** `team-sync`; `records-locks` (closed); `init-detect` (closed).
- **Problem:** Handed item (a), `WR-init-detect-F1-1`. The `team-sync` plan fixes the read side: in `gitrun.git`, `text=True` becomes `encoding="utf-8", errors="surrogateescape"`.

  But RS 5 shows that `store._encoded` (`S/store.py:202`) then raises `UnicodeEncodeError`, which is no `StoreError`, on any record that lists such a path. RS hands that hunk to S2a, and S2a's unit, `records-locks`, is closed: no unit to come takes it.

  The catches of `UnicodeDecodeError` in `detection.py` die once `team-sync` lands. `init` on a repository with a tracked name that is not UTF-8 then fails at the record write, where today it survives (init-detect 5.1, rows 5 and 8). The landing of `team-sync` alone would turn a handled case into an unhandled crash.
- **Resolution:**
  - `team-sync` takes RS 5's hunk as its fifth story-path statement: in `S/store.py::_encoded`, both `.encode("utf-8")` calls become `.encode("utf-8", "backslashreplace")`.
  - It is held by `U/test_state_store.py`, unchanged, and by RS 5's round-trip test, a closure that lists `b"caf\xe9.txt"` written and read back equal.
  - `team-sync`'s run list gains init-detect's tests of 5.1 rows 5 and 8.
  - The finding's outcome becomes `fixed` in `team-sync`.
  - `paths.txt` gives `team-sync` a `hunk` line for `S/store.py`.

  This settles the State group's question "whether team-sync takes the one-keyword hunk in S/store.py": yes. The size of its plan is met by citing RS 5 for the text.

### WC3-4 (major). No plan defines the step-key admission that `WR-registers-spikes-14` needs
- **Plans:** `prelude`, `spike-walled`; `spike-bounds` (wave 2, not cut).
- **Problem:** Handed item (e). The fix of `WR-registers-spikes-14` and `-F1-1` is "the prelude's dispatch of a spike runner records an admission naming the step key, and spike open refuses a --step that differs (asker_mismatch)". The three plans do not agree on that record, because none of them has one:
  - `../wave-2/spike-bounds.md` 3.3 has the admission `{at, dispatcher_type, agent_id, claimed}`. It has no step field, and the schema refuses an extra key (`invalid_extra_key`).
  - `rewrite/spec/records/spike-admission.md` says "Inside a workflow there is no dispatch". The hook sees no `Agent` call for a step.
  - `prelude` records nothing. It passes `--step <key>` in the runner's prompt, which is the runner's typed text, and puts the step key into the label `spike <n>: <stepKey>`, which the shipped script sets.
  - `spike-walled` leaves S3 open ("the runner types `--run` and `--step`"). With a walled spike this hands a walled finding to a runner that names a holder's step.

  The only fact the platform shows that ties a step to its key is the label. The run record `workflows/wf_<run id>.json` holds, for each started agent, `agentId`, `agentType` and `label` (`topics/platform-proven-3.md`, "In the folder"). `origin-verdict` already reads `workflows/scripts/` in that folder. Whether the entry is on disk by the runner's `SubagentStart` is not shown.
- **Resolution:**
  - **What `spike-bounds` gains at its cut** (it is not cut), written by the orchestrating session:
    - an optional field `step` in `spike-admission`;
    - the hook, at the `SubagentStart` of a workflow step, reads the label of that `agent_id` from the session's run record; a label matching `^spike \d+: (.+)$` records an admission with `step` set to the group;
    - `spike open --run --step` refuses `asker_mismatch` when an admission of the runner names another step;
    - a runner with no such admission keeps today's reading, named in the limit of `SP/rules/spike-bounds.md`.
  - **`prelude`'s label form becomes a promise** to `spike-bounds`: a row of `wave-3/ORDER.md` 6, held by p7.
  - **`spike-walled`'s limit sentence** for S3 says it closes when that record is built.
  - **The user's question** on a walled finding handed to a typed `--step` (`spike-walled` Q2) stands until then.
  - **Probe P10-13** (section 10.3) decides the mechanism before `spike-bounds` is cut. If its answer is no, the other way is a clerk step that the shipped script runs before the runner, recording the admission from the script's own text. That needs a command the design does not have, so it goes to the user as a new capability.

### WC3-5 (major). `rules-bash` blocks a commit whose message it did not read, and the model's own "Generated with" line
- **Plans:** `rules-bash`, `skills-control`; `agents-builders` and `agents-support` (wave 2, not cut); `E/` (fenced).
- **Problem:** The task asks that `rules-bash` block only a trailer it can read, and say what it passes.
  - It says what it passes (5.4: "All else passes without a word", with RB-3's open list).
  - But its code `message_unread` blocks whenever `attribution` is not `off` and the `-F` file is absent, unreadable or named with an expansion. That is a block on what it could not read. A builder that writes its message file earlier in the same command (`printf ... > m && git commit -F m`) is refused, though no trailer was seen. A message given as `-m "$MSG"` passes, so the rule is not even consistent.
  - Platform item 93: with the `attribution` keys empty the trailer goes, but the model still typed a "Generated with Claude Code" line of its own. Under the default `block` every such commit is refused once, until RB-5 ("with no attribution line" in the builders' commit sentence, `P/methods/tdd.md`) is in the methods. RB-5's units, `agents-builders` and `agents-support`, are not cut.
  - `skills-control`'s N20 tells a person that the setting prevents the refusal. It does not say that the model's own line is still refused.
- **Resolution:**
  - (1) `message_unread` becomes an `Advise` at every strength, so the commit passes. `rules/bash-git.md`'s Limit sentence gains: "A message the rule cannot read (a `-F` file absent at the call, unreadable or named with an expansion; an `-m` value that is an expansion) passes, with that advice." `Tg::message_files` expects the pass and the advice.
  - (2) RB-5 goes into `agents-builders`' plan at its cut, and into `agents-support`'s for A5's methods, before `rules-bash` is run through the story.
  - (3) N20 gains: "With it, a line the model writes itself, such as 'Generated with Claude Code', is still refused: the commit is made again without it."
  - (4) The story run's settings, for the orchestrating session, are in section 10.1, item 7.

### WC3-6 (major). The `trivial` route can never close `verify`
- **Plans:** `survey-build`, `gate-release`; `verdicts-rest` (wave 2).
- **Problem:** RG 4.5 left this open, and no group settled it.
  - Route `trivial` launches no review: `VERIFY_REQUIRED["trivial"]` is none, and D40 answer 3 says "the suite and traceability only".
  - But `verdicts-rest`'s R7 asks for a record of the perimeter's first method (`review-system`) on every passed round of `release`.
  - So the verdict is `no_result`, RS P9's release row holds, and the `verify` checkpoint stays `ok` false for good. That is loud, but no `trivial` cycle reaches `release`.
- **Resolution:** In `survey-build`, part 1:
  - the verify close for a route whose `VERIFY_REQUIRED[route]` is empty reads `GR.standing(root, cycle, head=<commit of ref>)` alone, and reads no verdict;
  - it closes when `ok` is true, `complete` is true and `out_of_date` is empty, then opens decision `release` with the packet's lines;
  - one case in `vd::close` and one in `rt::examples`.

  `verdicts-rest`'s R7 is unchanged. If the close prefers to change R7 at `verdicts-rest`'s cut, this goes to the orchestrating session instead, and `survey-build`'s case is then a cross test.

### WC3-7 (major). No cross test names its fixture's environment, and an inert hook runner passes
- **Plans:** `wf-spec`, `wf-plan`, `wf-ingest`, `wf-spike-discover`, `team-sync`, `origin-verdict`, `spike-walled`.
- **Problem:**
  - Every plan says "the environment: the template's", and the template (`UNIT-TEMPLATE.md` 7) names neither `VSDD_FACTORY_ROOT` nor `VSDD_EVENTS_DIR`. No plan of the wave names either variable.
  - `TH/runner_helpers.py::run_hook` copies `os.environ` and adds only what `env=` gives, so a test that leaves them out runs an inert runner, which answers 0 to everything. Three cross tests of wave 1 failed this way.
  - A test that expects a block then fails loudly. A test that expects a pass passes silently. In this wave that is the attach case of RW S3 (writes in `.worktrees/spike-<n>/` pass), now in `rp::second_session` under the After of section 3.2.
- **Resolution:** `wave-3/ORDER.md` section 6 gains a cross-test rule.
  - **The rule:** each test in `X/`, and each unit test, that sends a payload through the hook runner passes `env=` with `VSDD_FACTORY_ROOT` (the plugin root), `VSDD_EVENTS_DIR` (the project's events folder) and `PATH` (the process path, the plugin's `bin/` first). A test that expects a pass first runs the same call's blocked twin, which shows the runner is live.
  - **The tests it names:**
    - `X/test_survey_build__wf_{spec,plan,ingest}.py`, which send one located finding through `run_hook`;
    - `rp::second_session` of `wf-spike-discover`;
    - `spike-walled`'s `s::dispatch_walled` and `w::*`;
    - `X/test_survey_build__team_sync.py`, which runs `bin/vsdd`: it needs `PATH` for `git` and `uv`.

  No plan needs an edit beyond its cut. No plan tells a builder to start the suite and report while it runs: each says "the whole suite once" before it reports.

### WC3-8 (major). After cells that the plans ask for and that are missing from `../ORDER.md`
- **Plans:** `gate-release`, `gate-sweep`, `delivery-governed`, `team-sync`, `team-harness`, `flags-story`, `origin-verdict`, `spike-walled`, `skills-control`, `skills-authoring`, `skills-tools`, `story-rest`, `wf-*`, `rules-bash`, `survey-build`.
- **Problem:** Each of these plans edits a file owned by a wave 2 unit, or calls its code, and that unit is missing from its After cell. Cut by `../ORDER.md`, the builder would code against a promise where its plan says the code is in the base. Examples:
  - `origin-verdict` edits `V/config.py`, which is `config-set`'s;
  - `flags-story` edits `G/env.py` as `jobs-rest` rewrites it;
  - `team-sync` adds rows to `doctor`'s `CHECKS`;
  - `spike-walled` edits `S/artifacts.py` after `flags-core`'s hunks;
  - `skills-control` dispatches `agents-architect`'s method `conventions`.
- **Resolution:** the cells of section 5, units_moved. No wave 1 unit is added: `gate-guard`, `auto-allow`, `walls-read`, `export`, `cycles` and `ci` land long before any wave 3 unit is cut.

### WC3-9 (minor). `survey-build` carries two units' work
- **Plans:** `survey-build`.
- **Problem:** Its section 8 marks a cut after step 3. Every wave 3 consumer needs only steps 1 to 3: `team-sync`, `flags-plan`, `gate-release`, `gate-sweep`, `delivery-governed`, the three `wf-*` and `flags-story`. Steps 4 and 5 need three more wave 2 units (`baseline`, `delivery-pr` for adoption, and `team-core`), which steps 1 to 3 do not.
- **Resolution:** split it (section 3.1).

### WC3-10 (minor). RW S1f and WI-1's packet rows have no builder
- **Plans:** `wf-spike-discover`, `wf-ingest`, `survey-build`.
- **Problem:**
  - A `discover` scan closes on decision `ideas`, though no step record is named `register`, because that step is a clerk's relay.
  - A `spike` run's checkpoint answers `ok` true with only a ledger entry.
  - The ingest packet's rows (WI-1) are missing too.

  Until all three are built, every discover scan ends `partial`. That is a defect on ordinary use, left until wave 6 by RS 4.
- **Resolution:**
  - Give S1f and WI-1's rows to `survey-upkeep` (section 3.1), as two row modules in the form of RS P9 (a).
  - The consumers' cross tests `X/test_survey_upkeep__wf_{spike_discover,ingest}.py` are written by `wf-spike-discover` and `wf-ingest`, for the stage-done part only.
  - Until then their meanwhile stands: `partial`, said loudly, which their plans already give.

### WC3-11 (minor). `WR-export-16` is not in `skills-tools`' plan
- **Plans:** `skills-tools`.
- **Problem:** Handed item (c). The `export-pdf` body (3.5) does not name the Markdown forms the reader prints as literal text, and the finding is not claimed.
- **Resolution:**
  - 3.5 gains a step, held word for word by `s1`: "Write the file in plain Markdown. These are printed as typed, not formatted: inline HTML, underscore emphasis, setext headings, reference links, footnotes, autolinks, indented code, an asterisk with a space on each side, a quoted line without its `>`."
  - The outcome is `left-for-builder`: "Built here: K3b's sentence; remainder: T5's grammar, a stated limit of 1.0 (`close-out`)".

### WC3-12 (minor). `WB-auto-allow-6` is only partly in `skills-control`'s step 3
- **Plans:** `skills-control`.
- **Problem:** Handed item (b). Step 3 says "`core` names the build and test commands; `extended` names the other configured commands". The finding's text adds three things: the `[[component]]` commands; "never `test_report`"; and "the read-only commands inside the caller's own worktree". The plan claims the finding as "`auto-allow` F5", not by its id.
- **Resolution:**
  - Step 3's line becomes: "`core` approves the build and test commands of `[commands]` and of each `[[component]]`; `extended` approves the other configured commands too, never `test_report`, and the read-only commands inside the caller's own worktree".
  - The claim is recorded as `WB-auto-allow-6`.

### WC3-13 (minor). `findings_claimed` against `widen-wave3.json`
- **Plans:** `prelude`, `spike-walled`, `story-rest`, `wf-spec`, `wf-plan`, `team-sync`, `team-harness`, `skills-authoring`, `skills-control`, `skills-tools`, `gate-release`, `gate-sweep`, `wf-ingest`.
- **Problem:** Every entry of the triage file is claimed by its unit, and no assigned id is missing from a claim list. But:
  - **Ids two plans claim:**
    - `P3REQ-09` is triaged to `prelude`. `spike-walled` claims parts 2 to 4, by `../ORDER.md` and D40 answer 11; `prelude` claims part 5.
    - `AU-S2-01` is `story-rest`'s. `wf-spec` and `wf-plan` claim part 5.
    - `d33-fix-2-C2-3` is `team-sync`'s. `team-harness` claims part 4.
  - **A claim the ledger gives to another unit:** `WB-walls-write-4` is triaged to `status`. `skills-authoring` claims K2's part 2.
  - **Claims with no entry in the file:**
    - `WR-init-detect-F1-1` (team-sync; `widen-land-1.json`);
    - `WB-auto-allow-6` ("auto-allow F5", skills-control) and `WB-export-1` ("export XF1", skills-authoring), both triaged in `pending/`;
    - `P9A-3c` (skills-control; ledger K1, open);
    - ids that are no ledger id at all: `RB-4`, doctor F3, `BL-1`, "N4 of agents-builders", `WC-2`, `AA-1`, `AA-3`, `AA-5` and `WSD-1`.
  - **A handed finding not claimed:** `WR-export-16` (WC3-11).
- **Resolution:** In `widen-wave3.json`, one owner per id:
  - `P3REQ-09`: `spike-walled` for parts 2 to 4, `prelude` for part 5, as two entries or parts.
  - `AU-S2-01`: `story-rest`. `wf-spec` and `wf-plan` record "part 5 built for story-rest".
  - `d33-fix-2-C2-3`: `team-sync`, with `team-harness`'s part 4 so recorded.
  - `WB-walls-write-4`: a part for `skills-authoring`, the remedy test of K2, with S2c's part staying `status`'s.

  The orchestrating session adds the entries the handed items need. The builders write the non-ledger ids as their `extra-*.json` records.

### WC3-14 (minor). `wf-spike-discover`'s named spikes need `survey-build`'s `create_spike`, and no need is written
- **Plans:** `wf-spike-discover`, `survey-build`.
- **Problem:** At the base, `spike_open` with `--name` answers with a worktree remedy while `worktrees.create_spike` is absent (`S/spikes.py:1049`). `create_spike` is `survey-build` 3.5 and, under the split, `survey-upkeep`'s. `wf-spike-discover` names neither the need nor the meanwhile.
- **Resolution:** Add an A-row to `wf-spike-discover` 4.2:
  - `survey-upkeep` 3.5: `create_spike(root, name, branch, base) -> Path`;
  - meanwhile, `spike open --name` answers the remedy, which the run relays.
  - `rp::named` holds that relay.

### WC3-15 (minor). `gate-sweep` 1.3 is stale against `flags-plan`
- **Plans:** `gate-sweep`, `flags-plan`.
- **Problem:** `gate-sweep` gives "F-CHOICE in `spec`" to `flags-jobs` (wave 4). But `flags-plan` (wave 3) adds F-CHOICE to `gate_spec.CHECKS`, so `gate sweep`'s `spec` check, which is `gate_spec.measure(full=True)`, carries it once `flags-plan` lands.
- **Resolution:**
  - GS-4 reads: "F-CHOICE reaches the sweep through `gate spec --full` when `flags-plan` lands; `flags-jobs` builds the `flags` check alone".
  - `rows::spec_states` stays on a project without `[flags]`.

### WC3-16 (minor). Two hunks in `G/gate_spec.py::measure` may change one statement
- **Plans:** `wf-spec`, `flags-plan`.
- **Problem:** `wf-spec`'s H1 adds `metrics.items`, and `flags-plan` puts `Outcome.metrics` under `metrics["flags"]`. Both edit the building of the result's `metrics`. The file is not story-path, but with two editors in one statement the second edit is an unplanned rewrite.
- **Resolution:** Each adds a statement of its own after `metrics` is built: `metrics["items"] = ...` and `metrics["flags"] = ...`. Neither edits the dict literal. `paths.txt` names each by that anchor.

### WC3-17 (minor). `lint`'s readers pass what they cannot read
- **Plans:** `skills-control`, `skills-authoring`, `skills-tools`; `lint` (wave 2, not cut).
- **Problem:** `AF.subcommand_problems` and `SL.mention_problems` collect backticked spans over text that still holds fenced blocks. Every inline `vsdd` mention after a block is skipped, in every skill and agent file, reproduced on the base (RK section 2, Facts). That is a check that passes what it did not read. The skills plans protect only their own files (F-i).
- **Resolution:** ST-4 goes into `lint`'s plan at its cut, with T15's case "a misspelt `vsdd` command in backticks after a block is found". If `lint` is cut first, it goes to `lint-close`.

### WC3-18 (minor). No check holds that exactly one job runs `tests/gitfloor`
- **Plans:** `team-sync`, `team-harness`; `ci` (wave 1).
- **Problem:** `ci`'s T7 counts only the `testpaths` directories. `tests/gitfloor` (team-sync) and `tests/team` (team-harness) are outside them. `team-harness` writes its own `tl:job` for `tests/team`; nothing holds `tests/gitfloor`. Neither unit writes the CI rows of `SP/packaging/ci.md` and `tests-python.md` for `tests/gitfloor`.
- **Resolution:** Section 8.

### WC3-19 (minor). Shared-file rules the plans need amended
- **Plans:** `prelude`, `origin-verdict`, `team-sync`, `team-harness`.
- **Problem:**
  - `prelude` H5 edits `C/dispatch.py`, closed after `config-set`.
  - `origin-verdict`'s rule row has a place (above `step-results`) in a file whose rows "stand in landing order".
  - `team-sync` removes the row `team.pending` from `V/doctor/table.py`, an additive file in which units "only add rows".
  - `team-sync` adds a CI job, but the `ci.yml` row of `../SHARED-FILES.md` lists `lint`, `team-harness`, `e2e-story` and `e2e-smoke` only.
- **Resolution:** Section 10.1, items 3 and 4.

### WC3-20 (minor). Changed story-path statements whose holding test is edited by the same unit
- **Plans:** `survey-build`, `delivery-governed`, `origin-verdict`.
- **Problem:** Rule 1 asks for a holding test that passes at the base. Three plans name as a holding test one they themselves edit:
  - `survey-build` edits five tests, among them `test_red_at_earlier_commit_is_unrestorable` and `test_unit_tree_story_and_unbuilt`, which hold its own statements in `S/remeasure.py` and `WT.unit_tree`;
  - `delivery-governed` edits `test_needs_person_three_kinds_refuse` and `tf::refusals`;
  - `origin-verdict` edits `test_shape`'s `expected` and `test_caller`.
- **Resolution:** Beside each edited test, the story-path table (section 6) names one held unchanged that covers the statement: `test_story_ready.py` and `st::same_as_base` for `survey-build`; `U/test_delivery_local.py` for `delivery-governed`; `test_current_and_drift` for `origin-verdict`.

### WC3-21 (minor). `delivery-governed` does not name `rules-bash`'s hunk in `D/host.py`
- **Plans:** `delivery-governed`, `rules-bash`.
- **Problem:** `rules-bash` adds seven tables after `MERGE_ARGV`, granted, it says, by the owner of `D/` this wave. `delivery-governed`'s plan names neither the grant nor that `D/__init__.py` (its "module list") stays a docstring. `families.host()` imports `vsdd.delivery`, so an import there would run in every hook process.
- **Resolution:** `delivery-governed` section 2 gains:
  - "`D/host.py`: `rules-bash`'s seven tables after `MERGE_ARGV` (its hunk); `D/__init__.py`: its docstring's list of modules, no import".
  - The `paths.txt` line `rules-bash hunk .../delivery/host.py`.

### WC3-22 (minor). `flags-story`'s cross test is named the wrong way round
- **Plans:** `flags-story`, `story-rest`.
- **Problem:** `flags-story` writes `X/test_flags_story__story_rest.py` as the consumer of `story-rest`'s statements in `WF/story.js`. The rule is `X/test_<provider>__<consumer>.py`, written by the consumer.
- **Resolution:** It becomes `X/test_story_rest__flags_story.py`, the same content and the same writer.

### WC3-23 (minor). The latency of three Bash rules is measured only one rule at a time
- **Plans:** `rules-bash`, `origin-verdict`.
- **Problem:** On every `PreToolUse` of `Bash` the wave adds `bash-git` and `bash-destructive`. The latter can start a `git ls-files` child bounded at 1.5 s. It also adds `script-origin`, which returns early off a `vsdd` call and waits up to 1.0 s on an acceptance call. `rules-bash` measures `TH/test_latency.py` with and without its two rows; nobody measures the three together.
- **Resolution:** `wave-3/ORDER.md` 6: the second of the two units to land runs `TH/test_latency.py` with every row and reports the median in its return.

### WC3-24 (minor). The walked folder `_spikes` belongs to the walkers of wave 2
- **Plans:** `spike-walled`; `verdicts-rest`, `status` (wave 2); `close-out`.
- **Problem:** `.factory/holdout/evaluations/_spikes/` is a folder that is no cycle. `survey-build` (RS P13) and `gate-sweep` walk no such directory. `verdicts-rest` writes `<cycle>/<stem>-<n>.json`, and `review show` (`close-out`) will read evaluation files.
- **Resolution:** The sentence "a walk of `.factory/holdout/evaluations/*` takes only names that match `CYCLE_ID_RE`; `_spikes` is none" goes into the cut notes of `verdicts-rest` and `status`, and into `close-out`'s list. Nothing changes in wave 3.

### WC3-25 (minor). `flags-story`'s probe is answered by platform items 82 and 95
- **Plans:** `flags-story`.
- **Problem:** Its N1 holds open "whether a step returns the gate's `metrics` whole". Items 82 and 95 say:
  - a 48,500-byte payload passed through a step reached the consumer byte-identical, on the second full emission, plain ASCII;
  - 49,000-byte and 52,000-byte step results reached the script whole.

  `metrics.flags` holds ids and counts in ASCII, within `SCK.EVIDENCE_BYTES`.
- **Resolution:** The plan cites items 82 and 95, and the probe is dropped.

### WC3-26 (minor). RS 3 names `gate-sweep` as an editor of `walls.toml` and `U/test_policy.py`
- **Plans:** `gate-sweep`.
- **Problem:** `gate-sweep`'s plan edits neither: its 1.2 reads `measure = ["gate"]` as already there.
- **Resolution:** No `paths.txt` line for `gate-sweep` there. In `U/test_policy.py`, only `team-sync` changes `expected["author"]`; `rules-bash` changes `[other]` only on a yes to its question 2.

## 3. Settled here

### 3.1 `survey-build` is split; the other units stay whole

Split, by the planner's own cut (its section 8: steps 1 to 3, then 4 and 5), with three rules:
1. Every statement `survey-build` changes in a file of section 2's table belongs to part 1. That includes the whole literal of `story_unit.build`, with the `blocked` cell that reads the closure key `adoption` (RS P4); an absent key means no conflict.
2. Part 2 adds modules and the statements its own steps need.
3. Part 2 is cut After part 1, so rule 2 holds wherever both touch a file.

**`survey-build`, part 1** (keeps the key and the master row):
- **What it holds:**
  - steps 1 to 3: `st`, `un`, `vd`, `mg`, `fr` and `rt`;
  - rows 1 to 8, 12, 15 and 16 of 1.4;
  - the frames `wave`, `verify`, `release` and `maintain`;
  - `merge` and descoping;
  - route rows 5 (hotfix first) and 17 to 19;
  - in `WT`: `target_of`, `hotfix_branch`, `unit_tree` and `remove_story`;
  - RS P2, P3, P9 and P15;
  - WC3-6.
- **Story-path statements:** all of section 2's table but `S/remeasure.py`.
- **Cross tests:** `X/test_{delivery_governed,gate_release,gate_sweep}__survey_build.py`.
- **Findings:** `P3OPS-07`, `P3REQ-07` and `AU-S2-07`.
- **After:** survey-plan, survey-story, verdicts-rest, gate-wave, prelude.

**`survey-upkeep`, part 2** (a new key and a new row of `../ORDER.md`):
- **What it holds:**
  - steps 4 and 5: `hf`, `ad`, `sp`, `bl` and `sr`;
  - the hotfix opening (`FR/feature.py`, D3);
  - adoption (`S/adoption.py`, its call added in `FR/units.py::admit_units`, row 11 of 1.4);
  - `WT.create_spike`;
  - spike retention (`FR/row_spikes.py`, the clause in `status`'s repair);
  - the late baseline measurements (`FR/row_baseline.py`, D5 to D7, the red gate `at` in `S/remeasure.py::_unrestorable_red`);
  - `S/status_survey_build.py` and its repairs, with the `catalogue` row `proven`;
  - WC3-10's two row modules.
- **Findings:** `P3REQ-12`, `P3REQ-04`, `S4B-survey-2-1` and `D33-26`.
- **Questions:** 1 and 2 of section 10.2.
- **After:** survey-build, baseline, delivery-pr, team-core, status.

**Why split.** All six cross-group promises and every wave 3 consumer are in part 1. Part 1 meets fewer units in flight: it does not wait for `baseline`, nor for the adoption and remote work that brings in `delivery-pr` and `team-core`. Its build and review are about two thirds of the whole. The wave 4 units that need only the frames can start a build sooner: `wf-wave`, `wf-verify`, `wf-maintain`, `hub-state` and `origin-refusals`. `release` (wave 4) reads the hotfix cycle, so its After cell names both parts. `team-claims` (wave 4) adds the adoption rows `here` and `elsewhere`, so it comes After `survey-upkeep`. Both plans fit within 28,000 bytes: part 2 is about a third of the present text, and part 1 loses the rest.

Kept whole, and why:
- **`delivery-governed`.** Its cut ("steps 1 to 3 and step 4 share only `D/__init__.py`") would put a second story run and a second review on the one command `story new-fix`. Every unit that waits for that command (wave 4) also waits for the governed half.
- **`wf-spike-discover`.** Two scripts in one pair of harness files and one corpus block. Cut After `spike-walled`, `discover.js` waits one unit longer, which costs less than a second plan.
- **`prelude`.** Two packages, one set of hand-written files, which no second unit may edit.
- **`team-sync`.** M6's status lines are rows over M1's code.

### 3.2 The groups' questions to the close
- **State, the taker for `maintain`'s one batched `merge` decision, and what a reject does.**
  - The taker is `wf-maintain` (wave 4), with a hunk in `FR/maintain.py` and the row in `SP/tables/decision-kinds.toml`.
  - A reject of the batch is recorded, under the run's lock, as a rejected `merge.<s>` for each story it names; an approval likewise approves each one. So `close_pull`'s rule (a story whose own decision is rejected) holds unchanged, and `delivery-governed` changes nothing.
  - In wave 3, each waiting story gets its own `merge.<s>` (RS P3 d).
- **State, `spike_findings` in the story unit.** Struck for wave 3. No table says which agent rows a story dispatches, so `spikes.covers` cannot be proved. `story-rest` strikes S3, D7 and the rows marked N1, as it provides for. `flags-story` stays the one editor of `story-unit.schema.json`, with no second property. The remainder of `P3OPS-14` part 5 goes to `close-out`. Meanwhile the asking step asks again and the ledger's cache answers under `covers`.
- **State, the discover scan, the spike checkpoint and the ingest packet rows.** They go to `survey-upkeep` (WC3-10).
- **State, whether `team-sync` takes the hunk in `S/store.py`.** Yes (WC3-3).
- **Workflows, H1 and H2 in `TW/story_scenario.mjs` and `TW/story.test.mjs`, and H10 in `WF/story.js`.** They go to `prelude`, and `story-rest` is cut After it, as `prelude`'s planner recommends. `prelude`'s typed `survey.config` breaks those canned surveys, so its own suite is green only if it fixes them. `story-rest` needs RW P1 to P5 anyway.
- **Workflows, whether a walled spike's question may stand in the runner's prompt.** Yes. The runner must be given the question. Its products are walled: the entry is sealed (D2), the kept worktree is denied to callers denied `holdout` (D3), and the reply is sealed. The label carries the step key alone (SW-1). Universal test 10's exemption is the runner of a walled spike and nothing else (RW P1; `spike-walled` D2, D3). This follows from `P3REQ-09`'s resolution and D40 answer 11, so it is not the user's question.
- **Workflows, who fixes the attached runner (S3).** `spike-walled` D10, and `wf-spike-discover` is cut After it. The content of `X/test_spike_walled__wf_spike_discover.py` goes into `rp::second_session`, which runs in the unit's own runs, and that file is not written.
- **Workflows, S1 now or in wave 4.** Now: RS P9 takes S1a to S1e, and `survey-upkeep` takes S1f.
- **Skills, the rejection of `P3COV-09` part 2 (`background: false`).** Accepted:
  - three runs (item 32, round 7 and item 89) showed a typed fork returning in the same run;
  - the key is outside the frontmatter set that L-SKILL holds (F-a);
  - a key that nothing shows to be needed would be a new frontmatter field.

  Probe P10-2 also records whether the fork returned in the same turn, so a change of the platform's default is seen.
- **Rules, `origin-verdict` Q2 (D5 adds a state and `SessionStart`).** Not asked again. D39 answer 18 decided the behaviour: refused at the next step, with a message that names the clear. A state and a code are how it is built.
- **Gates, `gate-release` Q2 (coverage floors).** Not asked again. D40 answer 5 fixes `coverage.min` empty, with no floor. A configured floor is refused in words (D10), and `P3COV-04` parts 3 and 7 go to `close-out`.

## 4. The handed findings (a) to (e)

| | Finding | Unit | Does the plan fix it? |
|---|---|---|---|
| a | `WR-init-detect-F1-1` | `team-sync` | Read side, yes: statement 1. The write side was handed to a closed unit; WC3-3 gives it to `team-sync`, and the outcome becomes `fixed` |
| b | `WB-auto-allow-6` | `skills-control` | Partly, under the name "auto-allow F5" (WC3-12) |
| c | `WR-export-16` | `skills-tools` | No (WC3-11) |
| d | `WB-export-1` | `skills-authoring` | Yes, as "export XF1": D8 ("a render goes outside the state directory", D39 answer 13), step 3.4's offer of a target outside `.factory/` (default `docs/diagrams/<name>.svg`), and c6, which shows an output inside `.factory/` refused with nothing written. Claim it by its id |
| e | `WR-registers-spikes-14`, `-F1-1` | `spike-bounds` (wave 2) | `prelude` and `spike-walled` do not contradict `spike-bounds`, but none of the three defines the step-key admission (WC3-4) |

## 5. What changes in `../ORDER.md`: units_moved

The After cells below are the master's, with the additions in bold; a dash means none. Inside wave 3, an After unit is also listed in this file's section 6 as an After row. The master's "Wave 3" table gains the row `survey-upkeep`. Its "Waves 4 to 7" table then changes in three cells: `release` After gains `survey-upkeep`; `team-claims` After gains `survey-upkeep`; `origin-refusals`, `hub-state`, `wf-wave`, `wf-verify` and `wf-maintain` keep `survey-build`.

| Unit | After, as it becomes | Why the additions |
|---|---|---|
| `survey-build` | survey-plan, verdicts-rest, **survey-story, gate-wave, prelude** | `SS` 3.1; `gate_wave.review_rounds`; `prelude` is first in `S/survey.py` |
| `survey-upkeep` (new) | **survey-build, baseline, delivery-pr, team-core, status** | Section 3.1 |
| `gate-release` | gate-wave, wave-checks, baseline, **verdicts-rest, config-set** | RG WG3-gates-1 (the seam test through the real `verdicts.verdict`); `config-set` D8 (the plan's ask) |
| `gate-sweep` | gate-wave, schemas, **gate-plan, wave-checks, config-set, gate-release** | Its section 8 (N2, N3, N5, `config-set`); `gate-release`'s `command_row` keywords and the `bench` grammar |
| `delivery-governed` | delivery-pr, **gate-wave, verdicts-rest, team-core, schemas** | Its section 8: the hunks in `G/fixstories.py`; the verdict; remotes; `sweep-data` |
| `rules-bash` | rules-order, **delivery-pr, rules-secrets, config-set, spike-bounds** | RES 3.4: `host.MERGE_ARGV`; the hunks in `R/secrets.py`; `attribution`'s values; `PA.linked_worktree_of` (`auto-allow` is wave 1: no entry) |
| `prelude` | origin-manifest, **config-set, survey-plan, schemas, gate-plan, agents-support, lint** | WC3-1 |
| `story-rest` | delivery-pr, spike-bounds, **prelude, agents-analysis** | RW 4; its section 8 |
| `wf-spike-discover` | survey-plan, spike-bounds, the agents, **prelude, spike-walled** | RW P1, P2, P5; section 3.2 |
| `spike-walled` | spike-bounds, registers-spikes, catalogue, walls-read, **flags-core** | `flags-core`'s hunks in `S/artifacts.py` (`cycles`: wave 1, none) |
| `wf-spec` | survey-plan, gate-plan, the agents, **prelude, verdicts-rest, rules-order** | RW 4.3; its N6 |
| `wf-plan` | survey-plan, gate-plan, the agents, **prelude, schemas** | RW 4.3; its section 8 |
| `wf-ingest` | survey-plan, baseline, the agents, **prelude, schemas** | RW 4.3; its section 8 |
| `skills-control` | status, doctor, importer, gate-guard, rules-order, **agents-architect, team-core, lint** | Step 11(c)'s method `conventions`; `init --label` and `--remote`; `SL.*` (`auto-allow`: wave 1, none) |
| `skills-authoring` | the agents, registers-ideas, verdicts-rest, **survey-plan, status** | `checkpoint brief`; `status` 3.1's `cycle` (`export`, `gate-guard`, `walls-read`: wave 1, none) |
| `skills-tools` | agents-analysis, observe, export, **lint** | `AF` and `SL` (`gate-guard`, `walls-read`: wave 1, none) |
| `team-sync` | team-core, status, survey-plan, jobs-rest, **doctor** | Its section 8: rows in `doctor`'s `CHECKS` and its tests (`gate-guard`: wave 1, none) |
| `team-harness` | team-core, delivery-pr, **config-set, team-sync** | Its section 8; `vsdd sync`, the flush, the second job below `git-floor` (`ci`: wave 1, none) |
| `flags-plan` | flags-core, gate-plan, survey-plan, status, **flags-story, team-sync** | RS P6; rule 2 in `S/gitrun.py` |
| `flags-story` | flags-core, baseline, rules-secrets, verdicts-rest, **jobs-rest, rules-bash, team-sync, survey-build, gate-release** | Its section 8 (`G/env.py`); rule 2 (WC3-2) |
| `origin-verdict` | origin-manifest, hook-core, rules-order, schemas, **config-set** | Its hunks in `V/config.py` (`gate-guard`, which its plan asks for: wave 1, none) |
| `gate-sweep`, `team-harness` | as above | Their inside-wave After units are rows of section 6 |

Unchanged: `delivery-governed`'s position on the chains, and every wave 1 cell. The new section 6 rows: the After rows above inside the wave, and the promises listed in section 10.1, item 2.

## 6. Story-path statements of the wave, for `wave-3/ORDER.md` section 1

Keep the section's text as it stands. Under rule 1, the table below lists every changed statement, with the test that holds it, passes at the base and is not edited. Additions (new functions, a keyword whose default is today's behaviour, insertions under a new condition) are listed where they share a file with another unit's change, because rule 2 orders by file.

| Unit | File | Statement | Held by, unchanged |
|---|---|---|---|
| `survey-build` | `S/survey.py` | `run_survey`: everything below `survey-plan`'s `FRAMES` branch, `_BUILT_WORKFLOW`, `_decision_refusal`, `_success` | `U/test_story_ready.py`; `survey-story`'s tests; `st::same_as_base` (RS P14) |
| `survey-build` | `S/checkpoint.py` | `run_checkpoint` likewise; `_status` gains the `needs_human` branch | `U/test_story_ready.py`; `TH/test_step_results.py` |
| `survey-build` | `S/preconditions.py` | `check`: the `story` rows come from `ROWS` | `U/test_preconditions*.py` |
| `survey-build` | `S/route.py` | `next_step`: `len(cycles) != 1` and `SS`'s kind test become `routes.second_cycle`; the last `return _guard()` becomes `routes.tail_rows(...)`; a wave's open decision before row 16 | `U/test_route*.py`; `survey-story`'s route tests |
| `survey-build` | `S/admission.py` | `admit`: `target_head(root, config)` becomes `target_of(root, config, cycle_read(root, cycle))` | `U/test_admission*.py` |
| `survey-build` | `S/story_unit.py` | `UNIT_DECISION_KINDS` gains `merge`; the cells `deferred`, `open_pr` and `blocked` of `build`'s literal | `U/test_story_unit*.py`; `SS.unit()` |
| `survey-build` | `S/unit_outcome.py` | `_decision`: the inline `mapped` becomes `VERDICT_ROWS`; a `merge` branch | `U/test_unit_outcome*.py`, from a base that holds seam 3 (its `test_failed_runs_reset_by_progress_and_settlement` is seam 3's) |
| `survey-build` | `S/worktrees.py` | `unit_tree`: `missing` only for a workflow with no frame; `remove_story`: `--force` only with `force=True` | `TH/test_step_results.py`; `U/test_worktrees*.py` (`test_unit_tree_story_and_unbuilt` is edited) |
| `survey-upkeep` | `S/remeasure.py` | `_unrestorable_red`: the red gate's answer measured `at` the entry's commit | `U/test_story_ready.py` (`test_red_at_earlier_commit_is_unrestorable` is edited) |
| `survey-upkeep` | `FR/units.py` (part 1's file) | `admit_units`: the adoption call, added | `un::readmit` |
| `team-sync` | `S/gitrun.py` | `git`: `text=True` becomes `encoding="utf-8", errors="surrogateescape"` | `UC::test_flush` |
| `team-sync` | `S/commits.py` | `flush`: the return passes `paths=paths`; `_push`: the last `refused` ends as M-SOLO; `push`: `TC`'s hunk H, the sync's outcome | `UC::test_flush`; `UP::test_solo_refused`; `UP` |
| `team-sync` | `S/store.py` | `_encoded`: both `.encode("utf-8")` become `.encode("utf-8", "backslashreplace")` (WC3-3) | `U/test_state_store.py` |
| `team-sync` | `G/jobs.py` | Added: `JobSpec.self_collect`, branches in `_spawn_worker` and `worker_main` | `U/test_jobs.py`, from a base that holds seam 3 |
| `flags-story` | `S/verdicts.py` | The store-reading call of `_rebuild` passes `extra=` for the `story` perimeter alone | `U/test_verdicts.py`; `T/conformance/`; `T/lint/test_story_workflow.py` |
| `flags-story` | `G/gatelib.py`, `G/jobs.py`, `G/env.py`, `S/story_unit.py` | Added, under `if flags is not None` or as a statement of its own | Each module's tests; the real story run |
| `gate-release` | `G/gatelib.py` (if there), `G/baseline.py` | One condition in the green gate's baseline take; `PartRow.story_gate` | `baseline`'s green-gate tests |
| `delivery-governed` | `D/deliver.py` | `_after_run`: the five row-11 statements become `governed.measure` and two returns; `_remembered` gains `extra` | `U/test_delivery_local.py`; `U/test_delivery_cmd.py::{test_cli_merges_and_prints_every_field,test_launch_sh_cli_merges,test_every_outcome_is_recorded_in_closure}`; `U/test_e2e_fixture.py::test_story_touches_nothing_delivery_refuses` |
| `delivery-governed` | `D/checks.py` | `needs_person`, `needs_person_refusal`, `_first_match` and `import re` removed | `U/test_delivery_local.py` (`test_needs_person_three_kinds_refuse` is edited) |
| `delivery-governed` | `D/pr.py` | h1, h2, h3 | `delivery-pr`'s `pr` tests but `tf::refusals` |
| `delivery-governed` | `S/runs.py` | `run_set`: the keyword `cycle=None` | `U/test_state_runs.py` |
| `rules-bash` | `R/merge_guard.py` | Six statements: the two ifs of `_segment`, the if of `_is_gh_pr_merge`, three message literals (through `host.MERGE_ARGV`) | `TH/test_merge_guard.py::test_case_table` |
| `origin-verdict` | `H/registry.py` | `EVENTS` gains the `PostToolUse` row; the rule row directly above `step-results` | `T/lint/test_hooks_wiring.py::test_current_and_drift`; `TH/test_runner.py` |
| `origin-verdict` | `H/model.py`, `H/caller.py` | `__all__` gains two names; added `self.origin`; `write_marker` writes `origin` | `TH/test_ctx.py`; `TH/test_caller.py` |
| `prelude` | `workflow-lib/prelude.js` | `emptyOf`'s `out[key]`; `relay`'s last two sentences; `runSpike`'s `First run:` line and label; `gated`'s `gs`, `ok`, the `return r` test, `why`, `note`; `converge`'s `c.arbitrate` and `c.fix` calls and the claim's returns; `CLOSE_RESERVE`, `runStories`, `holdoutFindings` | `ST` and `UT` as its section 2 names them |
| `prelude` | `WF/story.js` (H10) | The declarations of `notOnPath` and `NOT_ON_PATH_SUMMARY` removed | RW P5's three tests of `ST` |
| `prelude` | `S/survey.py` (H6) | `_empty`: `"config": {}` becomes `_empty_config()` | `U/test_survey.py::{test_survey_without_marker_takes_nothing,test_survey_story_ready}` |
| `prelude` | `P/agents/clerk.md` (H3) | One Rules bullet | `AF`'s clerk test, with H4 |
| `story-rest` | `WF/story.js` | S1 (the `awaiting_merge` return), S2 (the repair's `gated` call), S3 (`where`), S4 (`converge` gains `direct`), S5 and S6 (`flagItems` in the prompt and in `coverage_missing`) | `st::` as its section 2 names them |

**No statement is changed by two plans.** The shared files are ordered by section 7. The rule-3 story run from the unit's worktree is owed by:
- every unit above;
- the five `wf-*` units and `spike-walled`, each of which changes a workflow script or a rule.

## 7. Files more than one unit changes, and the order

| File | Units | Division | Order |
|---|---|---|---|
| `S/survey.py` | `prelude`, `survey-build` | `_empty`; `run_survey` | `survey-build` After `prelude` |
| `WF/story.js`, `TW/story_scenario.mjs`, `TW/story.test.mjs` | `prelude` (H10, H1, H2), `story-rest` (owner) | RW P6 | `story-rest` After `prelude` |
| `S/story_unit.py`, `S/verdicts.py` | `survey-build`, `flags-story` | RS 3 | `flags-story` After `survey-build` (WC3-2) |
| `G/jobs.py` | `team-sync`, `flags-story` | Fields and branches; `command_env` | `flags-story` After `team-sync` |
| `G/gatelib.py` | `gate-release` (if there), `flags-story` | One condition; insertions | `flags-story` After `gate-release` |
| `S/gitrun.py` | `team-sync`, `flags-plan` | `git()`; `cat_file_batch` appended | `flags-plan` After `team-sync` |
| `R/secrets.py`, `SP/rules/secrets.md` | `rules-bash`, `flags-story` | The loop and D11's branch; `named_secret_variables`, `_flag_key` | `flags-story` After `rules-bash` |
| `next/.github/workflows/ci.yml` | `team-sync`, `team-harness` | Jobs `git-floor`, then `team`, below the marker | `team-harness` After `team-sync` |
| `S/worktrees.py`, `FR/units.py`, `FR/*` | `survey-build`, `survey-upkeep` | Section 3.1 | `survey-upkeep` After `survey-build` |
| `H/registry.py` | `rules-bash` (rows at the end marker), `origin-verdict` (`EVENTS`; a placed row) | Additive rows; hook-core hunks | None needed (additive rows; the shared-file amendment of 10.1) |
| `V/config.py` | `prelude` (`CLOSE_RESERVE`), `flags-plan` (`leaf`), `origin-verdict` (`_LOCKED_HOOK_RULES`, the loader's branch) | Three named hunks, not rows | None (not story-path) |
| `G/gate_spec.py` | `flags-plan`, `wf-spec` | WC3-16 | None, with WC3-16's anchors |
| `S/catalogue.py` | `survey-upkeep` (`_status_rows`), `flags-plan` (`stamp`'s `tidy`) | Named hunks | None |
| `S/artifacts.py` | `flags-plan` (`headings`), `spike-walled` (`Kind.alternate_rels`, `_check_identity`) | Named hunks | None |
| `V/policy/walls.toml` | `team-sync` (a cell of `[callers]`), `spike-walled` (two comments), `rules-bash` (a cell of `[other]`, only on a yes) | Cells and comments | None. Places in `U/test_policy.py`: `team-sync`'s `expected["author"]`; `rules-bash`'s `[other]` row only on a yes |
| `TH/cases/ordinary-commands.toml`, `S/status_report.py` | Many | Additive, distinct entry names and sections | None |
| `V/doctor/table.py` | `team-sync` | Four rows added, `team.pending` removed | 10.1, item 3 |

## 8. CI for `tests/gitfloor` and `tests/team`

Neither directory is in pytest's `testpaths`, and `next/pyproject.toml` is not edited. Two jobs, kept apart. Folded into one, they would make two units edit one job.

- **Job `git-floor`.** `team-sync`'s hunk in `next/.github/workflows/ci.yml`, the first job below the marker: `container: ubuntu:22.04`, running `uv run pytest -q tests/gitfloor`.
  - `team-sync` also takes a hunk in `ci`'s lint test `next/tests/lint/test_ci_workflow.py`: T7 gains the clause "a directory of `tests/` outside `testpaths` that holds test files is run by exactly one job, the one whose `run` text holds `pytest` and that directory".
  - That test is `ci`'s, with `lint`'s CI-F1 hunk from wave 2 already in it.
- **Job `team`.** `team-harness`'s hunk, below `git-floor`, running `pytest -q tests/team`. Its own `T/lint/test_team_harness_ci.py` (`tl:job`) stands, and the T7 clause covers it too.
- **`lint`'s whole-tree checks** are not touched: both directories hold standard-library tests named for their unit.
- **The root file.** The orchestrating session adds both jobs to `.github/workflows/next.yml` (D39 answer 15) as each unit lands. Its first push with them is probe P10-11.
- **Spec texts** (spec pass, 10.4): the rows of `SP/packaging/ci.md` and `tests-python.md` for both directories.

## 9. Seam 4

None is needed. Every mechanical change more than one unit needs has one owner inside the wave:
- `prelude`: the typed survey config, the harness and the canned surveys;
- `team-sync`: the decoding in `gitrun` and `store`;
- `gate-release`: the `command_row` keywords, which `gate-sweep` takes After it.

The cross-test environment is a rule in section 6 of `wave-3/ORDER.md` (WC3-7), not code below the units.

## 10. For `RESOLUTIONS.md`

### 10.1 For the orchestrating session (not given to a unit)

1. **`../ORDER.md`:** the After cells and the new row `survey-upkeep` of section 5, and the wave 4 cells named there.
2. **`wave-3/ORDER.md` section 6** gains:
   - **Promises, with their cross tests:** RS P1, P2, P3, P9 (S1a to S1e) and P10; RG Q1 to Q14; RW P1 to P5, S4, S5 and S8.
   - The skills-tools promise from `skills-authoring` (the type table holds `conventions` and `review-rules`, agent `architect`; `X/test_skills_authoring__skills_tools.py::test_author_types`).
   - `prelude`'s label `spike <n>: <stepKey>` as a promise to `spike-bounds` (WC3-4).
   - **Rules:** the cross-test environment rule (WC3-7) and the latency rule (WC3-23).
   - **After rows** inside the wave, from section 7.
   - **The frame:** RK section 2, F-a to F-i with its Facts, copied whole as a section of `wave-3/ORDER.md`.
   - **`wave-3/paths.txt`**, from sections 6 and 7. The `hunk` lines that cross groups are:
     - `rules-bash` in `D/host.py`;
     - `team-sync` in `S/store.py`, `ci.yml` and `T/lint/test_ci_workflow.py`;
     - `prelude`'s H1 to H10;
     - `wf-spec` in `G/gate_spec.py`;
     - `wf-spike-discover` in `P/methods/discovery.md`;
     - `flags-story` in `S/story_unit.py` and `S/verdicts.py`;
     - `survey-build` in `S/verdicts.py` (only if `verdicts-rest` built `items` private);
     - `survey-upkeep` in `FR/units.py` and `S/worktrees.py`;
     - each unit's corpus entries;
     - the files of the slice now owned: `workflow-lib/prelude.js` (hand-written part) and `tools/build.py` are `prelude`'s `own` lines; `WF/story.js` and `TW/story*` are `story-rest`'s; `TW/harness.mjs`, `TW/universal.test.mjs` and `TW/toys/` are `prelude`'s. `E/` gets none.
3. **`../SHARED-FILES.md`:**
   - **Row "Commands":** "`prelude` (3) adds one `elif` to `empty_of` in `C/dispatch.py` (its H5)".
   - **Row "Hook rule rows":** RES 3.3's text, word for word: after "rows stand in landing order" add "but `script-origin`, which stands directly above `step-results` (D36-2): the runner runs `PreToolUse` rules in table order, and that rule sets the verdict `step-results` reads in the same call". The paragraph on the additive list gains "order carries no meaning, but for that one row of the hook registry".
   - **The additive list:** a unit that takes a row out of `V/doctor/table.py` names it as a hunk in `paths.txt` (`team-sync`, `team.pending`), and `unit.sync` does not keep a removed row.
   - **Row `ci.yml`:** `team-sync` joins the list.
   - **Row "Schema files":** in wave 3, `flags-story` edits `story-unit`, `evidence-record` and `implement-data`; `prelude` edits `survey`; `team-sync` edits `clone`; `origin-verdict` edits `caller-marker` and adds `workflow-launch`.
4. **`additive-files.txt`:** nothing for this wave. If two wave 4 units add rows to `sync.ROWS` in `S/sync.py`, that table's place is decided at wave 4.
5. **`rewrite/tools/` and `rewrite/workflows/`:** no group asks for a change.
6. **Handed to wave 2 cuts:**
   - RB-5 to `agents-builders` and `agents-support`, before `rules-bash`'s story run (WC3-5).
   - RB-1 to `rules-order`: in `SP/rules/merge-guard.md`, "runs `gh pr merge`" becomes "runs the host tool's merge command (`host.MERGE_ARGV`)".
   - ST-4 to `lint` (WC3-17).
   - The step-key admission and P10-13 to `spike-bounds` (WC3-4).
   - The `_spikes` sentence to `verdicts-rest` and `status` (WC3-24).
   - Seam 3: no wave 3 plan lists a fix of its four tests. `survey-build` (`S/unit_outcome.py`) and `team-sync` (`G/jobs.py`) are held by test files in which seam 3 fixes a test, so both are cut from a base that holds seam 3.
7. **The story run before `rules-bash` lands**, done in a fix round on the trunk before `rules-bash` is cut, because `E/` is fenced in this wave:
   - **The driver.** In `next/tests/e2e/probe.py::_command`, the `--settings` JSON becomes `{"sandbox": {"enabled": false}, "attribution": {"commit": "", "pr": ""}}`. Platform item 93: empty keys remove the trailer, and `--settings` outranks the project's file.
   - **The fixture.** The story-ready project writes no `.claude/settings.local.json` with an `attribution` key, because the local file outranks the project's (item 93). Its `.claude/settings.json` may carry the same two empty keys for a run made without the driver.
   - **User settings.** Without `--user-settings`, the driver already passes `--setting-sources project,local`, so a person's own settings file cannot add a trailer. With it, `--settings` still outranks the project file. Its precedence over the user's file is not shown (item 93, "Not shown"), so a `--user-settings` run is reported, not relied on.
   - **`[hooks.rules.bash-git]`:** no key is set. `attribution` stays at its default, `block`, so the run tests what a person gets.
   - **Reviewer rows needing `commands`:** none.
     - The reviewers the story dispatches have no shell: `adversary`, `code-reviewer`, `security-reviewer` and `scenario-reviewer` (their `## Tools`).
     - `ui-reviewer` has a shell and no `commands`, but runs only in a UI story, and the story-ready project has none.
     - `holdout-evaluator` has `commands = []` by design, and its shell starts the product.
     - The rows that run git in the story already hold `git-commit` and `git-read`: `test-writer`, `implementer` and `verifier`. `spike-runner` also holds `git-other`.
     - The clerk runs only `vsdd`: its git runs inside `vsdd`, which the hook does not see.

     A reviewer's git call in the run is a defect of its method, not a missing grant.
   - **RB-5** must be on the trunk first. Otherwise each builder commit carrying the model's own "Generated with Claude Code" line is refused once (item 93), and `rules-bash`'s return counts it.
8. **The ledger:** the entries of WC3-13. Remove from any unit's list:
   - the preview finding (K3a, H6), which is recorded already;
   - `P3COV-09` part 2, whose rejection is accepted (section 3.2).

### 10.2 For the user

Each question is built on its default, and none holds a unit up. "New capability" marks a question whose other answer the design does not have: nothing of that answer is designed before the user answers.

| # | Unit | Question | Default built |
|---|---|---|---|
| 1 | `survey-upkeep` | Is a closed named spike's branch kept for good, or deleted with `git branch -D` at retention, which can lose a person's commits? | Kept |
| 2 | `survey-upkeep` | Is a hotfix's version the last release's, its last number raised by one, or asked of the person? | Raised by one (D3) |
| 3 | `delivery-governed` | In `pr` mode, may the tool push `hotfix/<version>` to the remote? **New capability** (a push the tool does not make) | No: a person pushes it once (G-T) |
| 4 | `delivery-governed` | Is "beyond" an equality of text, or a version range? | Text |
| 5 | `gate-release` | `perf` against the same benchmarks at the cycle's base, by `perf.regression_pct` (D40 answer 5: 10). Should there be a file of absolute budgets? **New capability** (a new artifact kind) | The percent only |
| 6 | `gate-sweep` | The audit has no report format. Should the gate itself open the `finding` decision through a `commands.audit_report` key (SARIF)? **New capability** (a new key) | The triage step and the checkpoint open it (D4) |
| 7 | `gate-sweep` | Should a sweep with `commands.audit` unset fail? | It passes, and the `maintain` report says "the dependency audit was not measured" |
| 8 | `rules-bash` | May a caller that holds `git-read` run `gh auth status` (the command `secrets`' fix line names)? | Yes |
| 9 | `rules-bash` | May the platform's own agents (`Explore`, `Plan`, `general-purpose`: wall row `[other]`) run git's read commands? **New capability** (a wider grant) | No |
| 10 | `spike-walled` | Until the step-key admission (WC3-4) is built, may a walled finding be returned on a `--step` the runner types? | Yes (D5). The stricter answer returns none, so the walled question runs again |
| 11 | `wf-spec` | `variant` is named by the spec and given no meaning. D10 reads it as a design variant the person already prefers, read by the `ux` step alone | D10 |
| 12 | `wf-ingest` | `source` as the name of a clone a person made, or as a path or URL that the tool fetches? **New capability** (fetching is a new command) | A clone's name |
| 13 | `wf-ingest` | `AA-1`: `ingest-synthesis` as a step, or the method retired? | A step |
| 14 | `wf-spike-discover` | Which research lanes are "configured"? Another answer is a key under `[discover]`. **New capability** (a new key) | D7: `market` and `competitors` always; others by a stored source's name |
| 15 | `wf-spike-discover` | The brief threshold (above 6 of 10), 12 candidates and 600 characters a summary, as constants; three literal shapes with no schema file (WSD-3, as D40 answer 23 treats such fields) | Constants; D11 |
| 16 | `skills-control` | `--repo` in `setup`'s hint has no meaning in the design. **New capability** (a meaning for it) | Dropped |
| 17 | `skills-authoring` | May the technical-writer write documentation outside a story worktree when `author doc` dispatches it? **New capability** (a wider grant) | No (D7) |
| 18 | `skills-tools` | A superseded research report is deleted only on the person's word, because a typed fork gives the main session no turn. The other shape retires it on a subagent's word | The fork |

D39 and D40 already answer these, and they are not asked: `origin-verdict` Q2 (D39 answer 18) and `gate-release` Q2 (D40 answer 5).

### 10.3 Probes owed before a unit is cut (round 10)

A "scratch" probe runs on a scratch plugin in a scratch project outside the platform's temporary tree, before the unit is cut. "Built" means it needs the unit's built files: the unit is built on the documented behaviour, and the probe answers "unmeasured" where it cannot tell. No probe writes under a person's Claude Code configuration directory.

| # | Waits | Probe | Yes | No | Kind |
|---|---|---|---|---|---|
| P10-1 | `skills-control`, `skills-authoring`, `skills-tools` (the first of them) | Is `$ARGUMENTS` replaced (1) in a typed main-session plugin skill, (2) in a model-visible skill called through the Skill tool, (3) in a typed `context: fork` skill's task? (Item 73 shows plugin variables, not `$ARGUMENTS`) | F-b as written | On (1) or (2): F-b's fallback sentence. On (3): both forks of `skills-tools` become main-session skills that dispatch the researcher | Scratch |
| P10-2 | `skills-tools` | A forked researcher calls a listed MCP tool, `WebSearch` and `WebFetch` without `ToolSearch`; its `Write` under `.factory/research/` carries `agent_type` `vsdd-factory:researcher`; the fork returns within the same turn | `P3COV-09` closes | The forks become main-session dispatches (a fix round: 3.1 to 3.3, D1) | Built |
| P10-3 | `skills-control` | One real `/vsdd-factory:drive` session over two workflows, a pause, a typed `decide` and the resume | As planned | The "three human actions" of `SP/skills/drive.md` do not hold, and what replaces the loop goes to the user | Built (with the `wf-*` units) |
| P10-4 | `prelude` | Does a workflow script see `budget` with `total` and `remaining()`? | The token floor works | It never fires, and `prelude-steps.md` says so; no code changes | Scratch, at any time |
| P10-5 | `wf-ingest`, `wf-plan` | How many steps does one `parallel()` run at once, and are twenty writing steps refused? | `WIDTH` may rise | `WIDTH` falls to what holds; batches | Scratch |
| P10-6 | `wf-spec` | Does a step whose schema leaves `data` an open object return the keys its method names? | D13 | Two schemas would join the registry, which reopens D40 answer 23: it then goes to the user | Scratch |
| P10-7 | `flags-plan` | Does a variable set only by the Bash tool's shell start-up reach a hook process? Item 78 covers `env` from settings. Run with `ZDOTDIR` set to a scratch folder, touching no person's file | The briefing's warning is whole | It is a lower bound, `vsdd status` is the full check, and a sentence goes in `SP/config/flags.md` | Scratch |
| P10-8 | `spike-walled` | Does `Grep` from the project root print lines of a file in a kept worktree under `.claude/worktrees/` while no exclude line names it? (Item 14 covers an excluded folder only) | SW-6; the bound blocks a search from above | The limit loses that clause | Scratch |
| P10-9 | `origin-verdict` | Does the `began` line always land before the in-flight step's next call, including for a `/clear` between two steps? (Item 68 shows one case: 0.15 s against 13.5 s) | As planned | That call is told `platform_unrecognised`; nothing is admitted either way | Scratch, not blocking |
| P10-10 | `wf-spike-discover` | Does a typed `spike open x -- a "b"` reach `args` whole? (Item 31 left `--` and quotes untested) | As built | D5's separator changes, the grammar only | Scratch |
| P10-11 | `team-sync`, `team-harness` | The first push with the jobs `git-floor` and `team`: does `ubuntu:22.04` give git 2.34.1 and an sshd the job can start; does the container leg run as root with a checkout that has no git? | Nothing changes | git 2.34.1 is built from its release archive, pinned by digest; the sshd leg stays a stand-in; `team`'s Linux leg runs under `docker run` | Built; the push waits for the user's word |
| P10-12 | `delivery-governed` | `gh pr close` of an open and of a closed pull request: the exit status and state after (with `delivery-pr`'s P-GH), in a scratch repository the person owns | As planned | `host.close` and the double change only | Scratch, before the cut |
| P10-13 | `spike-bounds` (wave 2), then `spike-walled`'s S3 | At a workflow step's `SubagentStart`, and at its first `PreToolUse`: is the step's `workflow_agent` entry (`agentId`, `label`) already in the session's `workflows/wf_<run id>.json`? Does the `SubagentStart` payload itself carry the label? | The hook records the step key from the label (WC3-4) | The fallback, a clerk step recording the admission from the script's text, needs a new command and goes to the user; until then the limit stands | Scratch, before `spike-bounds` is cut |

Answered by platform items, so not probes:
- `flags-story`'s "a step returns the gate's `metrics` whole": items 82 and 95 (WC3-25).
- `P3COV-09` part 3: item 89.

### 10.4 The spec pass

Texts the plans want in spec files that no unit of the wave owns, word for word where a plan gives the words. Applied in one round before the units are cut.

1. **OV-1** (for H1 and B4b, before `origin-verdict` is cut; RES 5), word for word:
   - `tables/event-types.toml`:
     - `workflow.launched` = "a `Workflow` launch was recorded (extra: run, workflow, resume, keys)";
     - `workflow.launch_unread` = "a launch could not be read, or its line not written (extra: reason)";
     - `session.end` gains `launches_pruned`.
   - `tables/events.toml`: a `PostToolUse` row (`^Workflow$`, notify, 5, `["script-origin"]`), eight events, `PostToolUse` out of the unwired list.
   - `tables/rules.toml`: `[rules.script-origin]` before `[rules.step-results]`, as the row of the plan's 3.3 (result "None", relax "Locked", fail "open").
   - 18 rules in `overview.md` and `topics/hook-runner.md`; eight events there and in `topics/hook-wiring.md`.
   - `topics/rule-model.md`: the rule's two writes.
   - `schemas/caller-marker.schema.json`: the property of the plan's 3.4.
2. **SC-6.** `topics/skill-file.md` has no package. It gains RK section 2 (F-a to F-i) as "The frame", and the sentence: "`lint-close` (B6) holds every skill file to it in L-SKILL; `preview` is brought to it or named as the exception."
3. **RB-2** (H6, whose unit is closed). In `SP/rules/auto-allow.md`, after "the `git-read` family": "of git; the host tool's read commands meet the prompt".
4. **GR-8.** `SP/topics/gates.md` gains RG Q4's rule for `--only`:
   - "An `--only <check>` call answers and records under `<subject>.<check>`, and a full call under the gate's subject";
   - "An `--only` on a check that is not due passes, names the reason and writes a record".

   `gate-release`'s builder words the two sentences as its GR-8 record gives them; the pass applies that text.
5. **GS-1.** `SP/workflows/maintain.md` (W11; `wf-maintain` is wave 4, so the pass carries it now): "(when service clones exist)" becomes "(when `commands.fidelity` is set)".
6. **`team-harness` (a) and (d)** (B7 and B0, whose units are closed), word for word:
   - `SP/packaging/ci.md` gains the row "`team` | Ubuntu with git 2.34 in a container, and macOS, on both Pythons | `pytest tests/team` | 2 to 6 min", and the cutover list gains four names.
   - `SP/packaging/tests-python.md` gains "`tests/team/` - the two-clone harness and the team proof's scenarios ([[packaging:proof-team]]); outside `testpaths`, run by the job `team`."
   - The same for `team-sync`, proposed:
     - `ci.md`: "`git-floor` | `ubuntu:22.04` in a container, git 2.34.1 | `uv run pytest -q tests/gitfloor` | under 2 min";
     - `tests-python.md`: "`tests/gitfloor/` - the git facts M1 rests on, at the floor; outside `testpaths`, run by the job `git-floor`."
7. **SB-F2** (S1, closed). `config/spikes.md` and `topics/named-spikes.md`, the sentence of RS P13: "a spike worktree is removed once its entry is recorded and `spikes.retain_days` have passed, or its asking story is delivered; never while the entry is open; one with changes is kept and listed; the branch is kept". `survey-build`, through its own spec file `topics/worktrees.md`, writes the same sentence.
8. **FP-1** (S1, closed). `topics/state-layout.md` lists `local/flags.json`, F-FILL's memory. `flags-plan`'s builder gives the line.
9. **G4B-7.** `SP/tables/decision-kinds.toml`, kind `merge`, gains: "In `maintain`, one decision names every waiting story: an approval approves each, a reject rejects each story's own `merge.<s>` (built with `maintain.js`, wave 4)". This follows section 3.2.
10. **SB-F9** (S2a, closed). `records/run.md` gets the sentence that `survey-build`'s builder records for `P3REQ-07` part 4, applied in this round when that record exists. Otherwise it goes to `close-out`.

## 11. Build order across the wave

At the same time, with no After inside the wave:
- `prelude`, `team-sync`, `rules-bash`, `gate-release`, `delivery-governed`, `origin-verdict` and `spike-walled`;
- `skills-control`, `skills-authoring` and `skills-tools`.

Then, each when its After units have landed:
- After `prelude`: `survey-build`, `story-rest`, `wf-spec`, `wf-plan` and `wf-ingest`.
- After `prelude` and `spike-walled`: `wf-spike-discover`.
- After `gate-release`: `gate-sweep`.
- After `team-sync`: `team-harness`.
- After `survey-build`: `survey-upkeep`.
- After `survey-build`, `team-sync`, `rules-bash` and `gate-release`: `flags-story`.
- After `flags-story` and `team-sync`: `flags-plan`.

The longest chain inside the wave is `prelude` -> `survey-build` -> `flags-story` -> `flags-plan`. Starting from the wave 2 units `prelude` now waits on (WC3-1), `lint` and `survey-plan` are the first to watch.
