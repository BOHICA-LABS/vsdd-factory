# Map: the wave workflow script (area `wave-workflow-script`)

For the design of rolling delivery, release 1.1. This file describes release 1.0 as it stands and
names where 1.1 would have to change it. Nothing here proposes a change to 1.0 before it ships:
every change named below is a change of 1.1.

Paths are written from three roots, so that no home folder appears in this file:

- `R` is the repository of the 1.0 rewrite (the tree the task names).
- `P` is `R/next/plugins/vsdd-factory` (the plugin).
- `S` is `R/rewrite/spec` (1.0's specification).

A line number is the line in the file as I read it. The product tree I read is `R/next` at the
repository head `d66579128a91`; `git diff --stat` between the landed trunk `5ea4ac367c9a` (the commit
row 114 names) and that head is empty for `next/`, so what is described is the landed trunk's
product. Last commits of the main files: `wave.js` `268b03eb9c92`, `story.js` `7d5737c60c66`,
`prelude.js` `0bd06ad46a0f`, `state/locks.py` `ae2d5228971c`.

## 0. What I read, and how

Read whole: both files of the owner's words as relayed (row 114 and the relayed answer);
`P/workflows/wave.js` lines 1 to 120 and 4600 to 5144 (its own code: everything outside the stamped
prelude); `P/workflows/story.js` lines 4606 to 5069 (its own code);
`R/next/workflow-lib/prelude.js` lines 4200 to 4595 (every hand-written line; the generated tables
at lines 12 to 61 I read in `wave.js`'s copy; the generated schema literals I did not read line by
line); `P/py/vsdd/state/locks.py`, `state/runs.py`, `state/survey.py`, `state/steps.py`,
`state/admission.py`, `state/checkpoint.py`, `state/remeasure.py`, `state/driver.py`,
`state/cmd_lock.py`, `state/surveys/__init__.py`, `state/surveys/steps.py`,
`state/surveys/wave.py`, `state/surveys/units.py`, `state/surveys/row_units.py`,
`state/surveys/row_team_claims.py`, `state/surveys/outcome.py`, `hooks/liveness.py`,
`gates/cmd_gate_wave.py`, `P/skills/drive/SKILL.md`; the specification pages `S/workflows/wave.md`,
`S/workflows/story.md`, `S/topics/wave-script.md`, `S/topics/run-lock.md`, `S/topics/resume.md`,
`S/topics/prelude-run-stories.md`, `S/topics/prelude.md`, `S/topics/waves.md`,
`S/topics/workflow-shape.md`, `S/topics/long-commands.md`, `S/topics/story-admission.md`,
`S/topics/survey-leftovers.md`, `S/commands/gate-wave.md`, `S/tables/limits.toml`.

Read in part (the lines that meet this area): `state/preconditions.py` (lines 160 to 511),
`state/route.py` (lines 47 to 356), `state/story_unit.py` (lines 1 to 455), `state/unit_outcome.py`
(lines 1 to 60 and 167 to 232), `state/surveys/row_stages.py` (lines 470 to 530),
`state/surveys/settle.py` (lines 1 to 60 and its function list), `state/surveys/row_leftovers.py`
(lines 1 to 80), `state/claims.py` (`state_of`, `admit_claim`, the function list), `state/hub.py`
(`scopes`), `gates/gate_wave.py` (lines 1 to 275, 586 to 925), `gates/gatelib.py`
(`integration_under_lock`), `gates/jobs.py` (the module head, `clamp_wait`, `_take_slot`),
`gates/schedule.py` (`layer`, `layer_now`, `move_stories`), `delivery/local.py` and
`delivery/deliver.py` (the delivery lock only), `config.py` (the `limits` section,
`prelude_limits`, `CLOSE_RESERVE`), `hooks/launches.py`, `hooks/workflow_manifest.py` and
`rules/script_origin.py` (their module texts), `R/next/tools/check.py` (the prelude checks),
`R/next/tests/lint/roster.toml` (the workflow rows), the platform probes `S/topics/platform-proven-4.md`
(item 59), `-5.md` (item 56), `-8.md` (item 102), `S/topics/risks-pipeline.md` (R6, R8).

Titles only (no body read): the tests `R/next/tests/workflows/wave.test.mjs`, `prelude.test.mjs`,
`universal.test.mjs`, `story_resume.test.mjs`, `team_claims_batch.test.mjs`,
`R/next/tests/lint/test_wave_workflow.py`.

I ran no test, no check and no product command. I ran three read-only snippets: one printed the keys
of two schema files, two counted the hand-written lines of `prelude.js` the way
`tools/check.py::_strip_region` strips the generated regions. I also read the platform's own
reference text for workflow scripts as this session's platform gives it (the Workflow tool's
description of `agent()`, `parallel()`, `pipeline()`, `workflow()` and the caps); where I quote it I
say "the platform's text", because it is the platform's word of today and not one of 1.0's probes.

## 1. What 1.0 does in this area

### 1.1 The files, and how they are built

- Every workflow script is `P/workflows/<name>.js`: line 1 opens `export const meta = {`, then the
  stamped prelude between `// >>> stamped:prelude` and `// <<< stamped:prelude`, then the script's
  own code. `R/next/tools/build.py` copies `R/next/workflow-lib/prelude.js` into every script and
  `tools/build.py --check` fails when a copy differs (`S/topics/prelude.md`). In `wave.js` the
  prelude is lines 7 to 4603; its own code is lines 4605 to 5144 (540 lines). In `story.js` the
  prelude ends at line 4606; its own code is lines 4608 to 5069.
- The prelude's hand-written part is held to 400 lines with the two generated regions stripped
  (`tools/check.py::prelude_respects_platform_constraints`, line 957). Counted with the check's own
  strip rule the file stands at exactly 400 lines today: no line can be added to the prelude
  without removing one or raising the cap. (My count, by the check's arithmetic; I did not run the
  check.)
- A script cannot import, read files, run commands, or call `Date.now()` or `Math.random()`
  (`R/next/CLAUDE.md`; the platform's text says the same). Everything a script knows comes from its
  arguments and from what a step (an agent) returns.
- Each shipped script's SHA-256 and size stand in the manifest
  `P/py/vsdd/hooks/workflow-scripts.toml` (generated by `tools/build.py`). The rule `script-origin`
  (`P/py/vsdd/rules/script_origin.py`) records each `Workflow` launch and computes an origin verdict;
  a survey refuses a run that is not a shipped script's (row `shipped_script`, through
  `state/preconditions.check`, `origin=`), and the step store refuses a step record whose verdict is
  not `shipped` (`state/steps.py::store_step`, code `not_shipped_run`).
- `R/next/tests/lint/roster.toml`, table `[workflows]`: twelve workflows; `wave`, `feature`,
  `verify`, `maintain` and `multi` call `story`; `story` calls none. The lint holds every script to
  its row, and "a workflow another workflow calls may hold no `workflow()` call of its own".
  The platform's text agrees: "Nesting is one level only: workflow() inside a child throws."

### 1.2 A wave run, in the order `wave.js` plays it

`meta` (lines 1 to 6): phases `Survey`, `Stories`, `Gate`, `Fix`, `Close`.

1. **Arguments** (lines 4609 to 4610, 4718 to 4724). `parseArgs(args, 'wave', ['repo'])` gives
   `a.wave` and `a.repo`. A wave id or repo that fails `safe()` ends the run `failed` before any
   step, with no run opened.
2. **Survey** (lines 4728 to 4791). One clerk step, `relay('survey', …)`, runs
   `vsdd survey wave [--subject <wave>] [--repo <repo>] --wait 540 --json`. It is asked once more
   when the answer names no workflow (unless the tool was missing). Then, before anything of the
   answer is adopted:
   - `ok` false or an unmet precondition, and no `run_id`: the run returns `blocked` with the
     survey's error or the unmet rows as its summary and the survey's `next`. No lock is held, no
     checkpoint runs (lines 4740 to 4746). This is the path a second run on a held lock takes
     (section 1.9).
   - otherwise `RUN.id`, `RUN.dir`, `RUN.root` are set from the answer; a refusal that still holds
     a run id is closed as `failed` through the checkpoint.
   - a yes answer must carry `config.frame.fix_stories` (an array) and, when the subject is a hub
     part `W-NN.<repo>`, `config.frame.wave`; a lost key is asked for once more, then the run fails
     naming it (`lostFrameKeys`, lines 4758 to 4772).
   - `RUN.tier = s.config.tier_override || null`; `applyLimits(s.limits)` (an unknown limit key
     throws, and the catch closes the run `failed`); `W` is the survey's subject; `GW`, the wave id
     the gate is asked for, is `config.frame.wave` or `W` (lines 4775 to 4786).
   - `reviseNote` is `config.revise.note` (a person's direction on the wave's finding decision);
     `holdoutCfg` is `config.holdout`.
3. **Stories** (lines 4795 to 4806). `starts(u)` is `u.position !== 'delivered' && !(u.blocked &&
   u.blocked.open)`. `todo` is the survey's units that start, in the survey's order. One call:
   `runChildren(todo)`, which is `runStories(units, a.repo ? {repo: a.repo} : {})` with the
   children's agent charge summed apart (`childSpent`, lines 4631 to 4638). The script runs no step
   of its own while the children hold the turn. If `runStories` skipped any unit (the batch did not
   fit), the run ends `partial`: "`<d>` of `<n>` open stories delivered; `<n - d>` are left. Run
   /vsdd-factory:wave `<W>` again." No gate is asked on that path.
   The script does not look at a child's status here. A child that ended `blocked`, `failed`,
   `needs_human` or `partial` changes nothing in the script's next step: the gate is asked, and the
   gate names what is not delivered.
4. **A fix story that waits** (lines 4815 to 4836). If a story the wave's own earlier rounds
   admitted (`config.frame.fix_stories`) has a unit whose `blocked.open` is true, no gate is asked
   and no round is recorded: the run ends `blocked` (standing over the checkpoint's `partial`),
   "Wave `<W>` measured nothing: the fix story `<id>` waits on `<decision>`", the decisions joined
   to the result, eight at most.
5. **The gate, first call** (lines 4867 to 4878). One clerk step `integration-r1` runs
   `vsdd gate wave --wave <GW> --run <run> --settle --wait 540 --json`. `--settle` rides on the
   first call of a run alone; later passes never carry it (line 4910, `gateCmd(false)`).
   - `ok` false: the run ends `failed` with the gate's error.
   - `pending` not empty: the run ends `partial`, "Stories not yet delivered: `<ids>`" (each with
     its holder when the gate's `metrics.elsewhere` names one); when the stories held elsewhere
     cover the whole pending list the result's `next` is a person's (`pendingNext`).
6. **The gate loop** (lines 4880 to 5125): `converge({perimeter: 'wave', subject: W, cap:
   RUN.limits.rounds, used: s.rounds_used, waived: s.waived, holder: true, direct: <a revise note
   stands>, review, fix, arbitrate})`.
   - `review(k, claims)`: from pass 2 the gate is asked again as `integration-r<k>` (no `--settle`);
     `ok` false is an unmeasured pass with the cause named; `pending` not empty sets the stop. A
     gate that did not pass gives the pass the gate's own findings (none: the pass fails, named). A
     gate that passed needs a usable `sha`; then in one `parallel()`: `review-adversary-l1-p<k>`,
     `review-security-reviewer-l1-p<k>` when `g.needs.security`, `review-ui-reviewer-l1-p<k>` when
     `g.needs.ui`, and one `review-holdout-b<i>-l1-p<k>` per entry of `g.holdout_batches`. A reviewer
     whose `data.reviewed_sha` is not the gate's `sha`, or an evaluator whose `head` is neither empty
     nor that `sha`, "measured nothing" and the pass fails with that cause. From pass 2 the reviews
     are told to review "the fix commits only, `<reviewedSha>...<g.sha>`, of the fix stories
     `<ids>`" (line 4975). Holdout scores become findings through `holdoutFindings()` with the
     survey's three thresholds named one by one.
   - `fix(open, advisory, k)`: the units are `g.fix_units` when the measured gate failed, else one
     clerk `new-fix-r<k>` runs `vsdd story new-fix --wave <W> --round <k> --run <run> --json`. The
     fix stories run as children through `runChildren(units)` (the same `runStories`, the same
     reserve check). A round that did not fit, or one in which no fix story was delivered, is a stop
     (`partial`). Else every open finding is claimed `fixed` with the delivered fix story's
     `merged_sha`, or with an empty commit when its fix story was not delivered.
   - `arbitrate(open, k, notes)`: one `architect` step `arbitrate-l1`, never shown a walled finding.
   - After `converge()`: a stop wins (`partial`, the stop's own summary); an unmeasured pass ends
     `failed` with its cause; else `converged` is `done`, `failed` is `failed`, anything else is
     `needs_human`.
7. **The close** (`end(word, why)`, lines 4667 to 4712): the one way out once a run id is known.
   One clerk step `close` runs `vsdd checkpoint wave --run <id> [--outcome failed] --json`. The
   answer is classified once (`closeClass`, line 4655): answered; the missing tool; silence; a
   refusal. Only a silent close is asked once more (`close-2`); silent twice ends `failed` with "the
   run lock may still be held"; a refusal ends `failed` with its reason kept whole. An answered
   close gives the run its status: `out.status = c.status || word` — the checkpoint's word is the
   run's. A loop that converged while the checkpoint answers another status adds "The gate loop
   converged, but the checkpoint answered `<status>`: the wave is not closed." `progress`,
   `decisions` (eight at most) and `next` are the checkpoint's.
8. **Errors** (lines 4714 and 5143): everything after the arguments is inside one `try`; the catch
   calls `end('failed', …)`, so the checkpoint runs on every path that opened a run.
9. **The result** (lines 4612 to 4615): `workflow`, `subject`, `status`, `summary` (600 characters
   at most), `progress`, `decisions`, `next`, `counts`, `agents` (the script's own steps), `spent`
   (the whole run's), `spikes`, `verdicts`. A test holds it under 2,000 bytes on every path
   (`wave.test.mjs`, "res::keys").

### 1.3 `runStories()` (prelude, `prelude.js` lines 4417 to 4436; in `wave.js` lines 4424 to 4443)

```js
const per = RUN.limits.story_agents
const fit = Math.max(0, Math.floor((RUN.limits.agents - RUN.agents - CLOSE_RESERVE) / per))
const batch = units.slice(0, Math.min(fit, RUN.limits.stories_per_run))
```

- **The batch** is the first `min(fit, stories_per_run)` units, in the order given. The rest come
  back as `skipped`; `runStories` never starts a second batch by itself.
- **The numbers with 1.0's defaults** (`P/py/vsdd/config.py` lines 196 to 208 and `prelude_limits`,
  line 895): `agents` 900 (`limits.agents_per_run`), `story_agents` 40 (`limits.agents_per_story`),
  `stories_per_run` 24 (`limits.stories_per_wave_run`), `CLOSE_RESERVE` 30 (`config.py` line 867).
  At a wave's first call `RUN.agents` is 1 (one survey clerk; a few more when the survey was asked
  again), so `fit = floor((900 - 1 - 30) / 40) = 21`, and the first batch is `min(21, 24) = 21`
  stories. So 1.0, as shipped, can start 21 child stories in one call: more than sixteen.
- **The parallel call**: `parallel(batch.map((u) => async () => { try { return await
  workflow('vsdd-factory:story', {...}) } catch (e) { return lost(u, …) } }))`. One thunk a story;
  every child is its own asynchronous chain, so a slow story never delays another story's stages.
  `parallel()` is a barrier (the platform's text: it "awaits all thunks before returning"): the
  call returns when the slowest child has returned, and until then the script reaches neither its
  gate nor its checkpoint.
- **What a child is given**: `story: u.id`, `position: u` (the unit the survey returned),
  `run_id: RUN.id`, `project_dir`, `plugin_root`, `tier`, and `limits: {...RUN.limits, agents: per,
  spikes_per_run: share}`, where `share` is 0 when the run takes no spikes, else at least 1 over
  the batch. A child therefore works in the parent's run: its steps carry the parent's run id.
- **The charge**: after the barrier each child is charged `r.counts.agents`, else `r.agents`, else
  the full `per`; a child that threw or returned nothing is a `failed` result charged `per`.
- **Who else calls it**: `verify.js`, `feature.js`, `maintain.js` and `multi.js`; all treat
  `skipped` as `partial` (`S/topics/prelude-run-stories.md`). A change to `runStories` is a change
  to five workflows and, through the stamp, to the bytes of all twelve scripts.
- With team use on, the survey overwrites `limits.stories_per_run` in its answer with the number
  of stories at the head of the batch that this clone holds (`state/surveys/row_team_claims.py`,
  `survey_answer`, line 226; `batch()`, line 39, repeats the formula tool-side). So the limit the
  script's first call reads is already an answer of the tool, not a constant of the script.

### 1.4 The child story (`story.js`)

- A child is recognised by `a.position` (line 4622). It runs no survey and no checkpoint: `end()`
  returns the result at once (line 4668). `applyLimits(a.limits)` sets its agent budget to
  `story_agents` (line 4706). It counts its own agents from 0 and reports them in `counts`.
- Stages run by position; `ORDER` is `ready`, `red`, `green`, `reviewed`, `evidenced`, `delivered`
  (line 4646), and a stage runs when the unit's position is before it:
  1. `tests` (before `red`, when the kind has a tests agent): one `gated()` step ending with
     `vsdd gate red`.
  2. `implement` (before `green`): one `gated()` step ending with `vsdd gate green`; a wrong frozen
     test brings one `test-defects` step by the test-writer and `implement-2`.
  3. `review` (before `reviewed`): `converge({perimeter: 'story', cap: RUN.limits.passes, …})`.
     Each pass is one `parallel()` over the lenses: the adversary, and the security reviewer when
     the unit's criticality is critical or high or the story is flagged security (lines 4861 to
     4862, 4871). Fixes run one after the other: the test-writer first, then the kind's implement
     agent. The arbiter is one architect step.
  4. `evidence` (before `evidenced`, only when `u.demo_required`): one `gated()` step.
  5. `deliver` (before `delivered`): a loop of rounds; each round is one clerk running
     `vsdd story deliver --story <id> --run <run> --wait 540 --json`. `merged` ends the loop;
     `awaiting_merge` ends the run `needs_human`; `queued` ends it `partial`; `ci_failed`,
     `conflict` and `review_stale` bring a repair step, a scoped review loop (cap 2) and, for a demo
     story, the evidence again, up to `RUN.limits.delivery_rounds` (3).
- **Agents at once, at its widest**: two — one review pass with both lenses. Every other stage is
  one agent at a time: `gated()` runs attempts one after another, a spike is run after the asking
  step has returned and before it is started again, the fixers run in a row, and delivery is one
  clerk per round. A story of criticality medium or low that is not flagged security never uses
  more than one agent at once.
- **A slot is held while a tool job runs**: the builder's closing gate command runs inside the
  builder's step, and the delivery clerk waits for the whole delivery job, the CI wait included
  ("One clerk covers the whole delivery", `story.js` line 4972; `delivery.ci_wait_minutes` is 30).
- **Agent starts per story**: the floor is 4 as a child (tests, implement, review, deliver); the
  planning figure is 8 to 12; the budget is 40 (`S/topics/wave-script.md`, last paragraph).
- **How a child ends**: `done` with `merged_sha` (and `pr`); `needs_human` (`awaiting_merge`);
  `partial` (`queued`); `blocked` (a gate that still fails after `attempts`, a fixer or reviewer
  that stopped, a review that did not converge, a delivery that stopped, the agent budget);
  `failed` (no usable result, a thrown error). The result also carries `deferred` (findings beyond
  the story's reach), `verdicts`, `passes`, `advisory`, `counts`.

### 1.5 What happens to a story that blocks inside a wave run

1. The child returns its result to `runStories`; nothing is written by the script.
2. The wave script goes on to `integration-r1` with `--settle`. `--settle`
   (`gates/gate_wave.py::_settle`, line 637) moves only stories that already wait on a person — an
   open decision (`_waiting_on_a_person`, line 586) — and the decision of a story that blocked in
   this very run does not exist yet: a story's decision is opened in two places, both rows of a
   checkpoint (`state/checkpoint.py` line 96 and `state/surveys/row_units.py` line 108; I searched
   every call of `open_decision` and `open_unit_decision`). So the gate answers `pending` with that
   story, and the run ends `partial`, "Stories not yet delivered: …".
3. At the run's checkpoint the row `child_stories` (`state/surveys/row_units.py`, line 45) walks
   the run record's `stories` and calls `state/checkpoint.py::apply_assessment` for each: it reads
   the run's step records of the story, the evidence and the tool's verdict
   (`state/unit_outcome.py::assess`), opens at most one decision for the story (`spec-gap`,
   `blocked`, `finding`; a `merge.<story>` decision for a delivery that awaits a merge), and writes
   the story closure: `position`, the stage entries with their commits, the verdict, and for a
   delivered story `state: closed`. A failure with no reason a person can decide opens nothing the
   first time: the next run retries, and the second failure opens `blocked` with the reason `stuck`
   (`limits.failed_runs_before_stuck`, 2).
4. The checkpoint's answer (`state/surveys/steps.py::checkpoint_answer`, line 692): closed is
   `done` (or `needs_human`); a decision opened is `blocked`; `--outcome failed` is `failed`; else
   `partial`. That word becomes the run's.
5. In the next run of the wave the survey lists the story with `blocked.open` true, the script does
   not start it, and `--settle` moves it, with its undelivered dependents, to the following wave
   unless a delivered story of the wave depends on it (`gates/schedule.py::move_stories`, line 375:
   the waiting story and its dependents go to the same following wave). The wave then gates and
   closes without it (`S/workflows/wave.md`, "Waves and open decisions").

So in 1.0 a blocked story is made known to a person, and its closure is written, only when the
whole batch has returned and the run has reached its checkpoint.

### 1.6 The shared helpers of the prelude

- `RUN` (line 4207): `id`, `dir`, `root`, `wf`, `tier`, `agents`, `spikes`, `limits` (the defaults
  until the survey's limits are applied). One `RUN` a script: a child has its own.
- `applyLimits(from)` (line 4214): takes the survey's limits; an unknown key throws.
- `safe()`, `shellWord()`, `enc()` (lines 4220 to 4222): identifiers only, one shell word,
  percent-encoded free text.
- `step(type, name, subject, task, o)` (line 4302): one agent step. Before each start it refuses
  with `blocked`, kind `agent_budget`, when `RUN.agents >= RUN.limits.agents` or when a token
  budget is set and under `TOKEN_FLOOR` (20,000). It retries an unusable result up to
  `limits.attempts`, serves spike requests within `spikes_per_step` and `spikes_per_run`, and holds
  the returned identity (name, subject, method, loop and pass) to the one its brief gave.
- `gated(type, name, subject, task, gate, o)` (line 4337): runs a step until the named gate's
  entry passes at the step's own head, `limits.attempts` times at most; then `blocked`, kind
  `gate`.
- `relay(name, subject, command, schema, phase)` (line 4390): one clerk runs one `vsdd` command and
  returns its JSON whole. The clerk is told to run the same command again while the JSON says
  `state: "pending"`, and, for a command of `JOB_COMMANDS` (line 4376: the gates, `story deliver`,
  `release`, `plan schedule`, `sync`), to run it again when the call is moved to the background.
  So the waiting for a long command — the gate's job, the delivery, the survey's own pending answer
  — happens inside one clerk step, which holds one agent slot for as long as it waits; the script
  sees the final answer alone. One retry on nothing or on a lost required key (`lostKey`), then an
  empty object with `ok` false. `relay` has no budget check: "the checkpoint releases the lock and
  must always be attempted; runStories reserves the close".
- `runSpike()` (line 4258), `converge()` (line 4477), `judge()` (line 4462), `walled()` (line
  4440), `holdoutFindings()` (line 4554): unchanged by anything in this map, but `converge()` holds
  two rules a rolling design meets: the cap counts across runs (`used + pass < cap + extra`), and a
  failed `review` or `fix` ends the loop at once.
- The budget a script sees: `budget` is the platform's token target; 1.0's probe (item 101,
  `S/topics/platform-proven-8.md`) found `total` null and `remaining()` Infinity, so in practice
  the agent counter is the budget.

### 1.7 What the wave's survey does for the script (`state/surveys/`)

The frame machine plays the steps `usage, marker, request, preconditions, waits, flush, begin,
settle, done, answer` (`state/surveys/__init__.py`, line 42); the wave frame is
`state/surveys/wave.py` (`FRAME`, line 295: `lock=True`, preconditions `spec_approved`,
`plan_ready`, `baseline_check`, `earlier_waves_closed`, `commands_configured`).

- **Subject**: `--subject`, else `admission.open_wave()` — the first wave of the plan closure, in
  id order, whose closure is not closed (`state/admission.py`, line 72).
- **Preconditions**: `earlier_waves_closed` (`state/preconditions.py`, line 234) holds a wave run
  until every wave sorting before it is closed. The script holds no dependency rule of its own:
  which stories may run together comes from wave membership and this one row. (The standalone story
  survey has its own row `dependencies_delivered`, `_dependencies`, line 469: every `depends_on`
  story holds `delivery.merged_sha`, read through `decisions.story_done`.)
- **Begin**: `survey_begin` (`state/surveys/steps.py`, line 197) calls `locks.run_begin` with the
  scope, the workflow, the subject, the session and the cycle. A refusal is the survey's error "the
  lock is held by a live run: workflow …, subject …, run …, session …, seen … (stale at …)".
- **Units**: `wave.py::units` (line 156) calls `admit_units` (`state/surveys/units.py`, line 109)
  over `cycle_units(…, "wave", subject)` — the plan's members of the wave that are neither delivered
  nor descoped, then every open story a run admitted (the fix stories). For each story, in order:
  the claim's state (a story another clone holds is left out; a free one is listed and not
  admitted); a story whose blocking decision is `rejected` is descoped; the adoption of a remote
  branch; `admission.admit()`; the hand-commit note; `remeasure.settle()`; `story_unit.build()`.
  - `admit()` (`state/admission.py`, line 88) requires a live run that holds a lock entry
    (`not_holder`, line 113), takes the story's claim when team use is on, writes the closure
    (`position: ready`, `admitted_by`, `delivery.run`), reads the target head **at that moment** as
    the story's base, cuts the branch and makes the worktree, and records the story in the run
    (`runs.run_admit`). "Run again it changes nothing, except that it adds the story to a new run."
  - So every open story of the wave is admitted, and its branch cut from the integration head of
    that moment, at the survey — all of them, not only the batch that fits.
  - `remeasure.settle()` may answer `pending` (a gate being measured again); then the survey prints
    the pending object, keeps the run and the lock, and the clerk asks again.
- **Limits**: `config.prelude_limits()` under the prelude's names. **Counters**: `rounds_used` and
  `waived` from the stored verdict of the wave (`state/surveys/row_stages.py::_counters_row`).
  **Frame**: `config.frame = {wave, repo, fix_stories}` (`wave.py::frame_config`).

### 1.8 What the wave's checkpoint does (`vsdd checkpoint wave --run <id>`)

Steps `run, stages, assess, decide, closure, notify, flush, push, release, answer`
(`state/surveys/__init__.py`, line 46).

- `run`: reads the run record; an ended run answers from the closures and writes nothing. The row
  `child_stories` then assesses every story of the run (section 1.5, item 3) and stops each story's
  product.
- `decide`: the frame's close rule, `wave.py::close_rule` (line 184): no open unit of the wave is
  left; the last gate round passed; that round's `sha` **is the integration head**; the tool's
  verdict for the wave is `converged` at that same head. Only then is the wave closure closed.
- `closure`: the stage entries; for the wave the verdict (`checkpoint_closure`, line 217), and the
  wave's evidence is dropped. The row `evaluation` writes the wave's holdout evaluation.
- `flush`, `push`: the state directory is committed and pushed.
- `release` (`steps.py::checkpoint_release`, line 668): the lock entry is removed and the run is
  ended "whatever happened".
- The checkpoint "decides from disk and takes no status from the script"
  (`S/topics/workflow-shape.md`).

### 1.9 The run lock and the run record: how many runs at once, and what refuses a second

**Where.** The lock is `.factory/local/lock.json`, guarded by the file lock
`.factory/local/lock.flock` (`state/locks.py`). A run record is
`.factory/local/runs/<run-id>/run.json` (`state/runs.py`); step records are under
`.factory/local/runs/<run-id>/steps/<workflow>/<subject>/<name>.<attempt>.json`
(`state/steps.py`). `.factory/local/` is not tracked: all three are per clone.

**One entry a scope.** An entry is `{scope, run, workflow, subject, session, taken, seen}`. The
scope is `<repository or project name>:<branch>` (`lock_scope`, line 48): the integration branch
for every ordinary run, the hotfix branch for a hotfix cycle, and at a hub one scope a member
(`state/hub.py::scopes`, line 202: a member's run takes that member's scope; a hub-level run takes
the hub's and every member's). Every locking frame takes the same scope in a single project: the
frames with `lock=True` are `story`, `wave`, `verify`, `feature`, `maintain`, `multi`, `plan`,
`spec`, `ingest` and `release` (each frame's `FRAME` in `state/surveys/`). Lock-free: `spike`,
`discover`, and a report-only `maintain` (it opens its run with `runs.run_open` directly).

**So, today**: one clone holds one locking run per scope — in a single project one run that can
write the integration branch (and, beside it, one hotfix run on its own scope, and any number of
lock-free runs). One session can hold entries on several scopes (a hub-level run does), but never
two runs on one scope. Inside that one run, up to `min(fit, stories_per_run)` child stories play
at once.

**What refuses a second run** (`locks.run_begin`, lines 210 to 326, all under `lock.flock`):

| The scope's holder | Answer |
|---|---|
| none | a new run, a new entry (`entered: "new"`) |
| stale (`seen` older than `state.lock_stale_minutes`, default 20) | the held run and its live children are ended, a new run takes the entry (`took_over`) |
| same session, same workflow, same subject, live, **no step record** | the same run comes back (`reentered`) — a clerk's retry after a lost answer |
| same session, same workflow, same subject, otherwise | the held run is **ended** and a new run takes the entry (`took_over`) |
| anything else | `{ok: false, holder, stale_at}`, nothing written |

The survey turns the last row into its error (section 1.7), no run id is returned, and the script
returns `blocked` at its first step. The route refuses earlier still: while a live entry stands,
`state/route.py::next_step` answers `human` with "a run lock is held by a live run: wait until
`<stale_at>` …" (`_live_lock_answer`, line 317), so `vsdd status` names no workflow and the
`drive` skill starts nothing.

Note the fourth row: a second survey from the same session for the same workflow and subject is
read as "the first run was interrupted", and ends it. From then on the step store refuses the first
run's records (`run_not_live`) and every `--run` command refuses it (`run_ended`).

**Children.** `run_begin(parent=…)` opens a child run: a run record and no lock entry; it is live
while the parent's entry stands, needs the parent's session, and is ended with the parent
(`_begin_child`, line 329; `lock_holder`, line 381; `runs.run_children`). I found no caller that
passes `parent`: the one call of `run_begin` (`state/surveys/steps.py`, line 213) passes none. A
wave's child stories are not child runs: they work in the parent's run id.

**Liveness.** `hooks/liveness.py::refresh` passes every guarded tool call to `locks.lock_seen`
(line 443), which refreshes `seen`, once a minute at most, on the entry the call belongs to
(`_belongs`, line 504): a `vsdd … --run <run>` call or a `StructuredOutput` whose `step.run` is the
run (or a live child of it), a call inside a worktree of a story of the run, **or any call by a
subagent of the entry's session**. A call by the main session never refreshes. `release`
(line 132) runs on `SessionEnd` and removes the session's entries, ending their runs (the reason
`clear` is stored). `vsdd lock release` releases the caller's own session's entries and the stale
ones; `--force` is a person's.

**The run's stories.** Every command given `--run` calls `runs.run_require` (line 120):
`run_unknown`, `run_ended`, and with a story `story_not_in_run`. `admission.require_story`
(line 227) adds: the story has a closure and a recorded base, and its worktree is on its branch and
descends from that base.

### 1.10 How a run is resumed after a kill

There is one way: the same command again. The script never reads state; the survey answers from
disk (`S/topics/resume.md`).

- **The platform's own resume is refused.** A `Workflow` call that resumes a shipped workflow by
  `resumeFromRunId` is blocked before its first agent starts, with the remedy "Start it again by
  its name" (`rules/script_origin.py`, code `platform_resume`).
- **The session ended** (closed, cleared): the `SessionEnd` duty released the lock and ended the
  run. The next survey finds the scope free and opens a new run.
- **A hard crash**: no session end; the entry stands until it is stale (20 minutes after the last
  `seen`), then the next survey takes it over. Until then the route answers `human` and names
  `vsdd lock release --force`.
- **The run stopped inside a session that stays open**: the same command in that session re-enters
  (the same run when it holds no step record, else a new run after the old one is ended).
- **What the new run finds.** For each open story of the wave the survey admits the story into the
  new run, measures again any gate whose evidence is missing while its stage entry says done at the
  worktree's head (`remeasure.settle`), and builds the unit. The unit's position is computed, never
  remembered: `story_unit.position` (line 238) walks the ladder of evidence — red, green, the tool's
  review verdict, the demo — at the worktree's head, and `delivered` is read from the closure's
  `delivery.merged_sha` alone. `dirty` says that uncommitted work stands in the worktree, and the
  first builder step is told so. A delivered story is no unit of the new run (`cycle_units` leaves
  it out). The gate loop starts with `rounds_used` from the stored rounds.
- **What is lost**: the steps of the killed run that left no commit and no evidence. What a run
  that never reached its checkpoint did not write: the story closures' stage entries and `state:
  closed` (section 1.5, item 3). `apply_assessment` has one caller, the checkpoint's row over the
  run record's `stories`. I did not find what closes the closure of a story that was delivered in a
  run that never reached its checkpoint and is in no later run's `stories`; `story.js` has a path
  for a standalone run that starts on a delivered story (lines 5053 to 5058), so I infer a
  standalone story run of that id is the way, and I did not verify it.

### 1.11 The platform's limits as 1.0 knows them

- **Sixteen at once, per run, children included.** The platform's text: "agent() calls that run on
  this machine are capped at 16 at a time per workflow — excess calls queue and run as slots free
  up. You can pass more items than that to parallel()/pipeline() and they all complete." And of
  `workflow()`: "The child shares this run's concurrency cap, agent counter, abort signal, and
  token budget … Nesting is one level only: workflow() inside a child throws." 1.0's own probe
  (item 102, `S/topics/platform-proven-8.md`) saw twenty thunks in one `parallel()`: 14 at once on a
  16-CPU machine, the rest started as slots freed, all twenty `done`; it records the cap as
  `min(16, available CPUs - 2)` and says "Not shown: … two workflows at once; what a nested child's
  calls count against". So the statement "children included" rests on the platform's text, not on a
  probe of 1.0.
- **The cap counts agents, not stories and not thunks.** A clerk relay, a spike runner and a review
  lens each take a slot.
- **1,000 agents in a run's lifetime**, shared with the children (the platform's text;
  `R/next/tests/workflows/harness.mjs`, `PLATFORM_AGENT_CAP = 1000`). 1.0's own budget is 900 with a
  close reserve of 30.
- **Two runs at once in one session** work on the platform (item 56,
  `S/topics/platform-proven-5.md`: two workflows launched seconds apart ran interleaved and
  completed, every step event tied to its own run; "Not shown: two launches at the same instant").
- **A child's steps are recorded under the parent's run** (item 59, `S/topics/platform-proven-4.md`).
- 1.0's node test harness models `parallel()` with `Promise.all` and no cap
  (`R/next/tests/workflows/harness.mjs`, line 370); no shipped script uses `pipeline()`.

### 1.12 What the cap of sixteen means for the stories of one batch

- A story takes one slot at a time, and two during a review pass with both lenses (section 1.4).
- A batch of 16 stories fills the 16 slots exactly while every story is at a one-agent stage. With
  `k` of them in a two-lens review pass at the same moment, `k` agent calls queue until a slot
  frees. The largest batch that can never queue, whatever its stories, is 8; a batch of 16 stories
  of criticality medium or low, none flagged security, never queues.
- Queueing costs wall-clock time and nothing else: queued calls start as slots free and all
  complete. No script of 1.0 holds a clock, so nothing times out in the script while a call waits.
- The script's own steps do not compete with the children in a run that only delivers stories: the
  survey clerk runs before them and the close clerk after. A run that also measures (the wave gate:
  one clerk, then up to three lenses and one evaluator a holdout batch) does so after the barrier,
  when no child is running.
- The budget fits: 16 stories reserve `16 x 40 = 640` agents beside the reserve of 30, under 900.
  At the planning figure of 8 to 12 starts a story, a batch of 16 spends 130 to 190.
- 1.0's default first batch is 21 (section 1.3), so a wave of 17 to 21 stories already queues at
  the platform's cap today, silently and harmlessly.

### 1.13 Other bounds a batch of stories meets (outside the script, named because the script waits on them)

- `limits.parallel_gates`, default 4 (`config.py` line 203; `gates/jobs.py::_take_slot`, line 696):
  at most four gate or delivery jobs work at once in a clone; the others wait for a slot, and the
  wait is outside the job's run-time limit (line 845). Sixteen stories in flight share four slots.
- The delivery lock `deliver.lock` (`delivery/local.py`, line 36): a merge into the integration
  branch holds it (`delivery/deliver.py`, line 311, waiting up to 900 s of what the job has left),
  and the wave gate's worker holds it for the whole measurement
  (`gates/gate_wave.py::work`, line 901, through `gatelib.integration_under_lock`), "so a delivery
  cannot interleave with a measurement" (`S/commands/gate-wave.md`). In 1.0 the two never meet
  inside one run: the children have all returned before the gate is asked.
- `gate-<story>.lock` a story (`gates/gatelib.py`, lines 368 and 580), `flush.lock` for the state
  records.
- `limits.gate_minutes` 60, `delivery.ci_wait_minutes` 30, `state.lock_stale_minutes` 20.

## 2. Hard constraints: what a rolling design must keep

Each is something that would be weaker than 1.0 if lost.

1. **One way out, through the checkpoint.** Once a run id is known every path ends in
   `vsdd checkpoint` (`wave.js::end`, the one `try`/`catch`), so the lock is released, the closures
   are written from disk, and the state is flushed and pushed. A rolling script keeps this.
2. **The checkpoint's word is the run's.** `out.status = c.status || word` (`wave.js` line 4701);
   the tool decides from disk and takes no status from the script (`S/topics/workflow-shape.md`).
   The one exception is the fix story's stop.
3. **The script never reads state; the survey answers.** Resume is the same command again; the
   platform's resume stays refused (`rules/script_origin.py`).
4. **A parent passes only a unit the tool returned to this run.** Every gate and the delivery check
   `runs.run_require(…, story=)` and `admission.require_story` (the worktree on its branch,
   descending from the recorded base). A story is admitted by the tool, under a live run
   (`admission.admit`), never by the script.
5. **A run that is not live stores nothing and measures nothing.** `steps.store_step` refuses
   `run_not_live`; `run_require` refuses `run_ended`. A takeover or a release ends the run and its
   children first (`locks._take_over`, `lock_release`).
6. **What the single lock guards today**, each of which needs a guard of its own if several runs
   may write one integration branch:
   - the integration head is quiet during a wave's gate loop: the only merges are the run's own fix
     stories, so the range `<reviewedSha>...<g.sha>` the reviewers are given from pass 2 is exactly
     "the fix commits" (`wave.js` line 4975), and a reviewer's `reviewed_sha` can equal the gate's
     `sha`;
   - the close rule's equality: last passed round's `sha` = the integration head = the verdict's
     head (`state/surveys/wave.py::close_rule`);
   - one admission at a time: `admit()` does not refuse a story that another run of the same clone
     already holds — it "adds the story to a new run" — because today no second run can exist; with
     team use on the claim's holder is the clone, so a story held by one run reads `here` to another
     run of the same clone (`state/claims.py::state_of`, line 478);
   - one checkpoint at a time writing the closures, flushing and pushing the state.
7. **The reserve for the close.** `runStories` starts a batch only beside `CLOSE_RESERVE`; `relay`
   has no budget check so that the checkpoint is always attempted; a child that threw or returned
   nothing is charged its whole budget. The platform's 1,000 is hard.
8. **The child's own budget and spike share**: `agents = story_agents`, `spikes_per_run = share`;
   the tool also counts spikes per run id.
9. **The story's playbook is not touched** (the owner's word: the stages, the red and the green
   gate, the review to convergence, the evidence, the delivery at the reviewed head). `story.js` as
   a child needs only a unit, a run id and limits; nothing in it knows of waves.
10. **A measured pass, or no pass.** A review counts only when its `reviewed_sha` (an evaluator's
    `head`) is the gate's `sha`; a pass that could not be measured names its cause and fails; a gate
    that failed with no finding fails the pass (`wave.js` lines 4925, 4931, 5005 to 5016).
11. **Convergence as the tool recomputes it.** The cap counts across runs (`used: s.rounds_used`);
    a person's `direct` buys exactly one pass with no arbiter; the arbiter dismisses only a disputed
    finding that is neither critical nor security; a walled finding is never dismissed and never
    shown to an agent denied holdout (`converge()`, `walled()`, `holder: true`). The step identity
    carries method, loop and pass so that the tool rebuilds the verdict from the stored records
    (`test_wave_workflow.py::test_records_rebuild_to_the_script_verdict`).
12. **Nothing is built on a head that failed its gate.** `S/workflows/wave.md`: "A wave whose own
    gate waits on a decision … is not closed, and no later wave starts, because nothing more should
    be built on an integration head that has failed its gate." In 1.0 the survey's row
    `earlier_waves_closed` and the route enforce it. Rolling delivery removes the row; the owner's
    open decision on whether a red integration measure stops admissions is exactly this wall.
13. **A story that waits on a person holds only what depends on it.** `--settle` never moves a
    delivered story or one another clone holds, and moves a waiting story's undelivered dependents
    with it (`gate_wave.py::_settle`).
14. **No gate while a fix story of the measure's own rounds waits on a person**
    (`wave.js` lines 4815 to 4836).
15. **A person's stop is a decision opened by the tool from the records**
    (`row_units.py::child_stories`, `unit_outcome.assess`), never by the script; the `stuck` rule
    counts runs in which the story failed with no decidable reason.
16. **Shipped scripts only, one level of nesting.** A script that calls `story` cannot be called by
    another script (the platform, and the roster lint). A new or changed script changes the
    manifest, the roster row and the build's check.
17. **The prelude's limits**: declarations only, no clocks, 400 hand-written lines (it stands at
    400), every top-level name in the header comment.
18. **The result's shape and size**: the keys of `P/schemas/workflow-result.schema.json` (required:
    `workflow`, `subject`, `status`, `summary`), the summary 600 characters at most, eight decisions
    at most, under 2,000 bytes.
19. **Liveness and release**: a lock goes stale after 20 minutes without a call of its run; a
    session's end releases its entries; the main session never refreshes.
20. **Records a judge may read, and when they are written**: the step records under the run; the
    story closure's stage entries, verdict and `state: closed` (written at the run's checkpoint by
    `apply_assessment`); the wave closure's rounds `gate-r<k>` with their run, its verdict, and the
    holdout evaluation (written by the gate's worker and the checkpoint). I did not read which of
    these the three proofs' judges read.

## 3. The seams: the smallest places where rolling delivery changes this area

Each seam names the place and what could stand there in 1.1. Where I offer an option I say that I
infer; none was tried.

**A. What a run is opened for.** Today the survey's subject is a wave id (`wave.py::survey_request`)
and its units are that wave's open stories (`units.py::cycle_units(…, "wave", subject)`). For
rolling the units of a batch are "the stories whose dependencies are delivered, not yet taken, at
most N". The predicate exists: `preconditions._dependencies` (`depends_on` all `story_done`). The
script reads only the shape of the answer (`units`, `limits`, `config.frame`, `rounds_used`,
`waived`), so the stories stage of the script needs no change for another source of units.
Options: a new frame and script (a batch of stories, no gate stage), or the wave frame answering
by frontier. A new script name costs a roster row, a manifest entry, a survey frame module, a row
of the route, and a perimeter row if it reviews (`state/verdicts.py::WORKFLOW_PERIMETER`).

**B. The stories stage and the gate stage are one script today.** `wave.js` plays the batch, then
the gate loop, then the close. The owner's design separates them: batches deliver, and the
integration measure runs "after each batch of landings". The smallest cut: a batch script that is
`wave.js` lines 4609 to 4806 and its `end()` (arguments, survey, stories, close), and a measure
script that is lines 4838 to 5141 (gate, converge, fix, close). The fix-story stop (lines 4808 to
4836) belongs with the measure.

**C. The batch size.** `Math.min(fit, RUN.limits.stories_per_run)` in `runStories`. For "at most
sixteen" nothing in the prelude need change: the survey already answers `limits.stories_per_run`
and already overwrites it for team use (`row_team_claims.survey_answer`). 1.1 can have the survey
answer 16 (or the number it admitted). Note that `limits.stories_per_wave_run` has three readers —
the schedule's layer size (`gates/schedule.py::layer_now`, line 191), the plan gate
(`gates/gate_plan.py`, line 1278) and the prelude's batch — so changing its default changes the
plan's waves too; a key of its own for the batch is the cleaner seam.

**D. The barrier.** `parallel()` returns when the slowest child returns. That is harmless for the
other stories' stages and is what delays three things: the batch's checkpoint (so the closures and
the decisions of its stories), the run's end as the lead sees it (the `Workflow` call returns at
the end), and any refill of a freed slot. Ways, all inferred:
- keep batches short-lived and several: the lead starts a new batch whenever enough stories are
  ready, and reads what has landed from the tool, not from a returned batch (`delivery.merged_sha`
  is written by `vsdd story deliver` at the merge, so the frontier can be computed while batches
  still run);
- or refill inside one run: the script keeps a pool of child promises and, as each returns, asks a
  clerk for newly ready stories and starts them. This needs an admission command usable mid-run
  (`admission.admit` is already called mid-run by `vsdd story new-fix` and `vsdd gate plan
  --story`), spends the run's 900 agents over a longer life, dies with its session, and needs
  script code outside the prelude (the prelude is full). Whether a script may hold its own promise
  pool (`Promise.race`) on the platform is not shown by any probe of 1.0.

**E. When a story's closure is written and its decision opened.** Today at the batch's checkpoint
(`row_units.child_stories`). With long-lived or many batches a per-story close at the story's own
end would keep 1.0's latency: for example the batch script running one clerk per returned child
(`vsdd checkpoint`-like, for one story of the run), or the delivery command assessing at the
merge. Either is a tool change with one new command line in the script.

**F. Several runs on one integration branch.** The places that hold "one run a scope":
`locks.run_begin` (the holder test, and the same-session re-entry that ends the held run);
`admission.admit` (`not_holder`: a lock entry must name the run); `locks.lock_seen::_belongs` (any
subagent call of the session refreshes every entry of the session, so one batch's agents would keep
a dead sibling batch's entry alive); `hooks/liveness.release` (a session's end releases all its
entries); `route._live_lock_answer` (any live entry makes the route answer `human`);
`row_leftovers` (its contest rule); the status report's `running`. Options, inferred:
- child runs under one lock entry: `run_begin(parent=…)` is built and unused. A lead run holds the
  entry; each batch is a child run with its own run record, live while the parent's entry stands,
  ended with it; a child's `--run` call already refreshes the parent's entry. It serves one session
  only (`_begin_child` refuses another session), `admit()` would have to accept a live child
  (`lock_holder()` follows the parent chain), and something must open the parent run — today only a
  survey opens a run;
- or a scope a batch (the scope string gains a batch part), with the short exclusive sections left
  to the locks that already exist (`deliver.lock`, `flush.lock`, `gate-<story>.lock`) and a new one
  for the measure;
- in both, the batch's subject must be unique per batch, or the second survey of a session ends the
  first run (`run_begin`, lines 296 to 321).

**G. The claim of a story inside one clone.** Admission into a run is today idempotent and joins
the story to a second run without refusal (`admit`, `runs.run_admit`). The atomic claim the owner's
text asks for needs a holder finer than the clone — the run or the batch — written under a file
lock (`flush.lock` already guards `run_admit` and `closure_update`) and checked by `admit()` and by
`run_require(story=)`. The closure already records `delivery.run`, the run that first admitted the
story; it is written once and not checked.

**H. The base of a story's branch.** `admit()` cuts the branch from the target head at admission.
In 1.0 that is the survey of the wave, for the whole wave at once. In rolling the admission is the
claim, at the moment the dependencies are delivered, so the base holds their merges; the seam is
only when `admit()` is called, not what it does.

**I. The integration measure's subject and range.** The script-side places: `gateCmd` (`--wave
<GW>`), the `pending` stop (the gate measures nothing while a member is undelivered), the review
range from pass 2, `vsdd story new-fix --wave <W> --round <k>`, and `converge({subject: W, used:
s.rounds_used})`. A measure "after each batch of landings" needs a subject that is not a plan wave
(what the rounds, the `finding.<subject>` decision, the cap of rounds, the holdout rotation seed and
the scenario assignment hang on), a range ("what landed since the last passed measure"), and an
answer to what else may land while it runs: the gate's worker holds `deliver.lock` for the whole
measurement, so every landing of every batch waits behind it, and a delivery waits at most 900 s
for that lock while a gate may run 60 minutes.

**J. Fix stories of the measure.** In 1.0 they are children of the measuring run, delivered inside
its loop, and the next pass re-measures. In the owner's text "what it finds becomes fix tasks":
they join the frontier. Then the loop's `fix` callback no longer delivers; a pass ends with fix
stories admitted, and the next measure — another run — must find the claims of the pass before.
`converge()` cannot span runs; what spans runs today is the count (`rounds_used`) and the stored
rounds. The claim check "every open finding is claimed fixed with the delivered story's commit"
(`claimOf`, line 5107) would have to be rebuilt from stored state by the tool.

**K. The lead's loop.** `P/skills/drive/SKILL.md` runs one workflow, waits for its result, takes
`next`, and "starts nothing that `next` did not name"; `state/route.py::next_step` names one
workflow or a person. The loop of the owner's text (land, refresh ready, admit, launch) needs the
route to name a batch while others run, and the skill to hold several `Workflow` calls at once.
The main session cannot be the measuring or reviewing party: every reviewing step must be a step of
a shipped script's live run to be stored.

**L. Capacity.** With several batches of sixteen, the agents at once are 16 a batch (the cap is per
run), but the gate and delivery jobs share `limits.parallel_gates` (4) across the clone, each
waiting job holds an agent slot of its batch, and each delivery holds `deliver.lock` in turn.

**M. The tests and pages pinned to the wave script** (1.1 changes them with the script):
`R/next/tests/workflows/wave.test.mjs` (41 tests, among them "pt::limit and rm::again", "pt::pending",
"pt::resume", "fx::short", "res::keys", "cmd::forms"), `wave_scenario.mjs`,
`team_claims_batch.test.mjs`, `prelude.test.mjs` ("p8. runStories"), `universal.test.mjs` (tests 7,
13, u14, u15), `R/next/tests/lint/test_wave_workflow.py`, `test_wave_prompt_words.py`, the roster and
the manifest; the pages `S/workflows/wave.md`, `S/topics/wave-script.md`,
`S/topics/prelude-run-stories.md`, `S/topics/run-lock.md`, `S/topics/workflow-shape.md` (its
"Concurrency" section and "Nesting is one level"), `S/topics/resume.md`, `S/topics/waves.md`,
`S/tables/limits.toml`, `S/commands/gate-wave.md`.

## 4. What I could not find, or did not read

- **Not found**: a caller of `run_begin(parent=…)`; a second caller of `apply_assessment`; any
  dependency check in `wave.js`, `runStories`, `admit_units` or `admit()`. From the last I infer
  that after `--settle` has moved a waiting story and its dependents into the same following wave,
  that wave's run can start a story beside the story it depends on; I did not trace whether
  something else stops it.
- **Not found**: a probe of 1.0 that shows what a nested child's agent calls count against, two
  workflows at the same instant, a script-held promise pool, or the cap on a machine with another
  CPU count. The platform's text of today says 16 per workflow and that a child shares the cap;
  item 102 measured `min(16, CPUs - 2)`.
- **Not read**: the bodies of `verify.js`, `feature.js`, `maintain.js`, `multi.js` (only that they
  call `runStories`); `state/claims.py` beyond `state_of` and `admit_claim` (the take, the leased
  push); `state/claims_sync.py`; the wave gate's worker beyond its head, `_settle`, `_pending`,
  `_wave_base`, `_cached` and `work` (the check table, the rounds, the holdout rotation);
  `delivery/` beyond the lock; `state/verdicts.py` beyond the perimeter table;
  `state/unit_outcome.py` beyond its head and the delivered stages; the hook rules (`gate_guard`,
  `write_scopes`, `tests_first`, `step_results`, `merge_guard`) and whether any of them assumes one
  run; `state/status_*.py`; the hub rows and `multi`'s survey (so I infer, from `hub.scopes` alone,
  that two members' wave parts can run side by side in one clone); the methods files; the three
  proofs' scripts and judges under `R/next/tests/e2e`; `R/next/docs`; `R/rewrite/BLUEPRINT.md` and
  `R/rewrite/history/design-v1` (one search for the concurrency words, no reading).
- **Not run**: any test, `tools/check.py`, `tools/build.py`, any `vsdd` command, any workflow.

## 5. Questions for the designer

1. **One long-lived rolling run, or many short batch runs?** The owner's text says batches, one
   workflow run each, several side by side. A long-lived run keeps one lock and one checkpoint but
   meets the 900-agent budget, the barrier (unless the script holds its own pool) and the death of
   its session; short batches need seam F. Which is designed, and is the other excluded?
2. **How do several batch runs share one integration branch?** Child runs under one lead entry
   (built, unused, one session only), or a scope a batch? What opens the lead's run, and what
   guards each thing the single lock guards today (constraint 6)?
3. **What is a batch's subject**, so that two batches of one session never read as a re-entry of
   one another, and so that a killed batch can be told from a live one and resumed by "the same
   command again"? What is "the same command" for a batch whose stories were chosen by the tool?
4. **Where does a story's closure get written and its decision opened** — at the story's own end,
   or at its batch's checkpoint as today? If at the batch's end, how long may a blocked story wait
   unseen behind the slowest story of its batch?
5. **Is the integration measure a run of its own?** It needs a live shipped run for its reviewers.
   What is its subject, what range does it review, and what may land while it holds `deliver.lock`?
6. **Do the measure's fix stories run inside the measuring run (as in 1.0) or roll with the
   frontier?** If they roll, how does the next measure verify the claims of the last one, and what
   does the cap of rounds count?
7. **While a measure is red, what does the survey of a batch answer** for a story that depends on
   what is red, and for one that does not? (The owner's open decision; constraint 12.)
8. **The limit for a batch**: a new key (16), or `limits.stories_per_wave_run`, which also sizes
   the plan's waves? Does a plan still compute waves at all (the owner's other open decision), and
   if it does, does anything in a run still read them?
9. **Is sixteen stories the right width when a story can take two slots**, each waiting job holds a
   slot, and four gate jobs run at once in the clone? Should `limits.parallel_gates` grow with the
   number of batches, and is queueing at the cap accepted (it is harmless) or to be avoided?
10. **Where does new script code live?** The prelude is at its cap of 400 lines. Raise the cap, or
    keep rolling logic in the scripts' own bodies and in the tool?
11. **The lead's loop**: does `vsdd status` name several workflows to start, and does the `drive`
    skill hold several `Workflow` calls at once? What does the loop do when a batch returns
    `partial`, `blocked` or `failed` while other batches still run — today two results in a row
    without progress stop the driver.
12. **Liveness with several runs in one session**: a subagent call of the session refreshes every
    entry of the session. Is liveness to be kept per run (by `--run` and by worktree alone)?
13. **Across sessions and clones** the owner's text asks for the same atomic claim. Is the claim
    inside one clone the team claim with a finer holder, or a second mechanism beside it?
