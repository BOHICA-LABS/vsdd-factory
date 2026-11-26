# Wave 1: units, the fence, seam 1, the needs and the findings

The first wave of `../ORDER.md`, in the detail its builders and its landings need. Written
2026-11-25 against commit `0f52e854`; corrected at the planning close of wave 1 (the same day, trunk
`6d2ae47e`) from the fifteen plans, the three group reviews and `REVIEW-cross-groups.md`. One line
per finding is in `RESOLUTIONS.md`, with the three lists the orchestrating session acts on: the
spec pass, the probes owed (round 8) and the questions for the user. Paths are abbreviated as in
`../ORDER.md` (`SP` = `rewrite/spec`); `paths.txt` has them in full and is the one home of who owns
what.

## 1. The fence

The slice's work still to come owns these, and no wave 1 unit writes them: step 4's `delivery` and
the `survey-2` follow-up, step 5's `agents`, step 6's `story-workflow` and `first-run`, and the
fixes of the first real run.

`tools/`; `workflow-lib/`; `TW/`; `E/`; `P/agents/`, `P/methods/`, `WF/`; `D/`; `G/`; `P/schemas/`;
`V/config.py`, `V/grounding.py`, `V/events.py`; in `S/` the modules `survey`, `checkpoint`,
`story_unit`, `unit_outcome`, `route`, `preconditions`, `worktrees`, `admission`, `packets`,
`remeasure`, `verdicts`, `convergence`, `gate_evidence`, `gitrun` and the commands `cmd_survey`,
`cmd_checkpoint`, `cmd_decide`, `cmd_config`, `cmd_path`; `H/{shell,writes,caller,gitfs,policy}.py`;
`R/{tests_first,merge_guard,step_results}.py` and their tests; `T/lint/` but a unit's own new lint
file and the wiring test; `T/conformance/`; `U/{story_ready,story_progress,gate_project}.py` and
`TH/{rule_projects,_helpers}.py`; `T/lint/roster.toml`.

So no wave 1 unit adds a schema, a prelude literal or an agent file. A unit that needs a fenced file
changed stops and reports; the file's owner makes the change (`../ORCHESTRATION.md` 6.2). Inside
the files it owns that the story run executes (the stores, `init`, `validate`, the dispatcher, the
hook core, `H/paths.py`), a unit adds functions, branches and rows; it does not rename, move,
rewrite or reformat what is there (`../SHARED-FILES.md`, story-path code).

**Sanctioned edits inside the fence.** The slice's rules unit is closed and committed, and no slice
unit still to come writes under `TH/` or `R/`. Five test files there must change for the wave's gates
to be green, and each change is a named hunk in `paths.txt`:

| File | Unit | The change, and why |
|---|---|---|
| `TH/test_caller.py`, `TH/fixture_cases/probe.toml`, `TH/payloads/PreToolUse/bash-vsdd.json`, `TH/test_liveness.py` | seam 1 | Item 3 of section 3 (N1). They send `vsdd survey` and `vsdd gate --run <id>` through the registered rules as callers the wall table does not grant those words: with `gate-guard`'s row every one fails, in every rule unit's own check |
| `TH/cases/tests-first.toml` | `walls-write` | In the case "an unfrozen test file passes after red", the `set` gains `"agent_type" = "vsdd-factory:verifier"`: the implementer's row does not write `tests`, so `write-scopes` blocks the case as it stands. Nothing else in the file changes |

The production files of the three built rules stay fenced.

## 2. The units

"Must not touch" is beyond the fence. A unit is cut from the trunk unless the table says otherwise;
the trunk it is cut from holds the spec pass (section 8).

| Key | Packages | Builds | Owns (in full: `paths.txt`) | Must not touch | Cut |
|---|---|---|---|---|---|
| `records-locks` | S2a, S2b | `spec_locked`, `artifact_locked`, `guidance_locked`; the `release` digest; a child run under its parent's lock; the hotfix scope; the state push at flush | `S/{store,runs,steps,digests,decisions,locks,commits,callers,cmd_lock}.py`, `U/state_fixtures.py`; a hunk in `U/test_state_cmds.py` | `S/cycles.py` (`cycles`); `S/gate_evidence.py`, `S/cmd_decide.py`; the heartbeat (lock liveness by process is the user's open offer) | Trunk |
| `cycles` | S3, S2a, S4 | Cycles opened, closed, pruned; the standing cycle; `cycle close`; an approved toolchain applied; change requests, their queue, the `spec-gap amend` and `open-spike` request files | `S/{cycles,requests,toolchain,cmd_cycle}.py` | The stores (`records-locks`); the survey and its route | Trunk |
| `catalogue` | S1, C2 | `new` with every skeleton, `list`, `refs`, `coverage`; every artifact kind; `validate` but for the lock | `S/{artifacts,catalogue}.py`, `S/__init__.py`, `S/cmd_{validate,new,list,refs,coverage}.py`, `P/templates/`, `V/policy/artifacts.toml`, `C/dispatch.py`, `P/py/cli.py` | `S/cmd_init.py`, `S/detection.py` (`init-detect`); the other two policy tables; the lock check of `validate` (`artifacts-rule`, wave 2) | Trunk |
| `init-detect` | S1 | `init --fresh`; command detection with trial runs and its checks; the `{port}` check of `init` | `S/{cmd_init,detection,mount}.py`, `U/_fresh_repo.py`; functions added to `U/_repo.py` | Anything that exists in `U/_repo.py`; `S/artifacts.py`; the hub (`init --hub` is `hub-state`, wave 4); the team hunk of `cmd_init.py` (`team-core`, wave 2) | Trunk |
| `registers-spikes` | S6 | The three `spike` commands and the ledger | `S/{spikes,cmd_spike}.py` | Spike worktrees and admission (`survey-build`, `spike-bounds`); `S/registers.py` | Trunk |
| `registers-ideas` | S6 | `idea register`, `defer`, `retire`, `report debt`, `discover collect` | `S/registers.py`, `S/cmd_{idea,defer,retire,report,discover}.py` | `S/spikes.py`; the `discover` survey (`survey-plan`, wave 2) | Trunk |
| `session-rules` | H9, H1 | `compaction`, `lifecycle-log`, `purity-advice`; `explain`, `rules`, `hooks selftest`; what the four rule units need of the hook core | `R/{compaction,lifecycle_log,purity_advice}.py`, `C/cmd_{explain,rules,hooks}.py`, `H/liveness.py`, the hook core | `H/{caller,gitfs,policy}.py` and the fingerprint (`hook-core`, wave 2); the rows of other rules; the `session-briefing` rule (`status`, wave 2); the launcher `P/py/launch.sh` | `widen/seam-1` |
| `walls-write` | H3 | `write-scopes`; the reference class | `R/write_scopes.py`, `H/paths.py`, `V/policy/classes.toml`; its row; the fence hunk of section 1 | The hook core; `H/writes.py` (read, never edited); `V/policy/walls.toml` | `widen/seam-1` |
| `gate-guard` | H6 | `gate-guard`; the person-only list, seven entries; the wave's one reader of a `vsdd` call | `R/gate_guard.py`; its row | The hook core; `C/dispatch.py` (its `require_person` stays as it is); the policy tables | `widen/seam-1` |
| `auto-allow` | H6 | `auto-allow`, by allow-list (`ORCH-3`) | `R/auto_allow.py`; its row | The hook core, and in it the approval of a `vsdd` call (`ORCH-2`); a parser that approves by finding nothing dangerous | `widen/seam-1` |
| `walls-read` | H3, C2 | `read-walls`, with the one reader of what a command reads; the scenario-text check at a stop | `R/read_walls.py`, `H/reads.py`, `V/scenario_text.py`, `V/policy/walls.toml`; its row | The hook core; `H/shell.py` (read, never edited); `H/paths.py`; `R/gate_guard.py`; a second reader of shell text or of a `vsdd` call | **After** `session-rules`, `walls-write` and `gate-guard`: from the stack's top once all three are on it |
| `observe` | T3 | All of T3 | `C/cmd_{events,obs}.py`, `V/observe/`, `P/observability/` | `V/events.py`, the event writer and its schema | Trunk |
| `export` | T5 | All of T5; first the engines (item 24) | `C/cmd_{export,render}.py`, `V/export/`, `P/assets/` | `P/templates/` (`catalogue`); installing anything on the machine without a recorded trial | Trunk |
| `preview` | K3a | All of K3a | `P/skills/preview/`; its tests in `T/lint/` (no Node) and `U/` | Any other skill folder; `T/lint/roster.toml` | Trunk, after probe P8-1 has answered |
| `ci` | B7 | `ci.yml` with the static, unit, workflows and validate jobs | `next/.github/workflows/ci.yml` | The repository's own `.github/` outside `next/`; `e2e.yml` and `release.yml` (waves 4, 5) | Trunk |

Run from the main checkout, not in a worktree (`../SCRIPTS.md` 4). Both have run:

- **`probes-7`** (B8): round 7, platform items 67 to 72 in `SP/topics/platform-proven-5.md`;
  `rewrite/spike/probes-round-7/CHECK.md` holds over `RESULTS.md`. What it left open is round 8, the
  list "Probes owed before a unit is cut" in `RESOLUTIONS.md`.
- **`install-check`** (R0): its record is `rewrite/findings/results/widen-install-check*.json`; it
  opened no pull request.

## 3. Seam 1

One `widen-fix-open` run in the worktree `seam-1`, cut from the trunk, before any rule unit is cut;
`session-rules`, `walls-write`, `gate-guard` and `auto-allow` are cut from `widen/seam-1`. Its six
findings, items 0 to 5; its own check must be green with the three built rules registered.

0. **A home for cross tests.** `next/tests/cross/__init__.py`, and `tests/cross` added to
   `testpaths` in `next/pyproject.toml`, so that a plain `pytest` run collects the cross tests and a
   unit's own run leaves them out with `--ignore-glob='tests/cross/*'`. Nothing else in that file changes.

1. **The wiring test computes what it expects.** `T/lint/test_hooks_wiring.py::test_shape`, and any
   other test there that writes out the wired events or the matcher of the three built rules,
   computes them from `registry.RULES` and `registry.EVENTS`, so that a new rule row needs no edit
   of the test. `DESIGN_MATCHER` stays as the bound: the wired matcher is its atoms, in
   `TOOL_ATOMS` order, that some row names. Break: a row naming a tool no atom covers fails the test.

2. **The corpus of ordinary commands.** `TH/cases/ordinary-commands.toml`, in the form of item 4.
   Sources: the lists of ordinary commands written out in `TH/test_merge_guard.py` and
   `TH/test_tests_first.py` (copied; those files are not edited); every Bash command in
   `rewrite/spike/probes-round-5/step-transcripts/` and `probes-round-6/step-transcripts/`, an
   absolute path of the probe's project or worktree written as a placeholder; the entries of item
   5. A test, `TH/test_ordinary_commands.py`, runs each entry as a `PreToolUse` `Bash` call of its
   own caller through the real hook runner with the full registry, in one test project (a surveyed
   story with red evidence, built with `TH/rule_projects.py`, read and not edited), and expects no
   block, except for an entry a `[[corpus_block]]` names, which must block with exactly that
   `<rule>/<code>`. The commands the agents of the first real run ran are added when that run is
   closed.

3. **N1: the base's tests that send ungranted `vsdd` calls through the registered rules.** At the
   base `TH/test_caller.py`, `TH/fixture_cases/probe.toml` with
   `TH/payloads/PreToolUse/bash-vsdd.json`, and `TH/test_liveness.py` send `vsdd survey` and
   `vsdd gate --run <id>` through the registered rules: calls the wall table refuses, so with
   `gate-guard`'s row they fail. Needed below every rule unit: in-process calls that are about no
   rule pass `entries=()`; launcher cases name `vsdd status`, liveness cases
   `vsdd status --run <id>`; a main-session case that asserts `ask` passes `entries=()` or names
   `vsdd note x`, which `author` grants and `auto-allow` does not permit at scope `off`. The lists
   `ALLOWED_CALLS`, `REFUSED_CALLS` and `LEDGER_BYPASS_FORMS` of `TH/test_caller.py` keep their
   texts: `gate-guard` and `auto-allow` import them. No assertion is weakened: each changed test
   still fails on its own break. `session-rules` builds its own change of `TH/test_liveness.py`
   (WSR-1) on this version.

4. **The corpus form.** The file is an array `[[entry]]` (never `case`, which the fenced table tests
   read). Keys, all required: `name` (unique), `command`, `where` (`"root"` or `"worktree"`: the
   call's `cwd` is the project root or the story worktree), `caller` (an `agent_type`; `""` is the
   main session, whose payload carries no `agent_type` and no `agent_id`). In `command` four
   placeholders may stand: `{root}`, `{wt}`, `{plugin}`, `{tmp}`. The one loader is
   `tests.hooks.test_ordinary_commands.corpus(*, root=None, wt=None, plugin=None, tmp=None) ->
   list[dict]`: the entries in file order, each a new dict of the four keys, every placeholder for
   which an argument is given replaced by it; `plugin` defaults to the repository's plugin directory
   (`runner_helpers.PLUGIN`) and `tmp` to the resolved `tempfile.gettempdir()`; `{root}` and `{wt}`
   are left as written when not given. `corpus()` with no argument is a valid call. An expected
   block is a table `[[corpus_block]]` with `name` (an entry's), `code` and `reason`, in
   `TH/cases/<rule>.toml` of the rule that blocks; those of the three built rules, whose tables are
   fenced, stand in the corpus file itself under `rule`, `name`, `code`, `reason`. The test reads
   them from every `TH/cases/*.toml`; one that names no entry fails it. No entry carries a
   person-only form (`decide`, `config set`, `cycle close`, `lock release --force`, `init --fresh`,
   `import` without `--dry-run`, `obs up --adopt`). A rule unit's runs of an entry as other callers
   keep their expectations in its own test.

5. **The tools' entries**, each `caller = ""`, `where = "root"`:
   - `observe` O1: `vsdd events top`, `vsdd events recent --limit 5`, `vsdd events grep
     no_red_evidence`, `vsdd events rules --json`, `vsdd events stats --days 2`, `vsdd events
     reasons`, `vsdd events replay`, `vsdd events replay --list`, `vsdd events durations`, `vsdd
     events summary`, `vsdd events open`, `vsdd events schema`.
   - `observe` O2: `vsdd events report daily`, `vsdd events report weekly`, `vsdd events report
     range --from 2026-11-20 --to 2026-11-25`.
   - `observe` O6, without `--adopt`: `vsdd obs up`, `vsdd obs status`, `vsdd obs logs --tail 50`,
     `vsdd obs dashboard`, `vsdd obs register {root}`, `vsdd obs list`, `vsdd obs unregister
     {root}`, `vsdd obs telemetry`, `vsdd obs down`, `vsdd obs reset`.
   - `export` W1, W4, W6: `vsdd export pdf docs/report.md`, `vsdd export pdf docs/report.md --out
     build/r.pdf`, `vsdd export pdf docs/report.md --out build/r.pdf --replace`, `vsdd render
     diagram a.mmd`, `vsdd render diagram a.mmd --format png`.
   - `preview`: `node "{plugin}/skills/preview/app/preview.mjs" start --project {root} --data
     "{tmp}/plugin-data"`, the same with `stop --project {root}` and with `status --project
     {root}`.

## 4. Planning groups

One planning workflow a group (`../ORDER.md` 9.4); the close read across them.

| Group | Units | Its record |
|---|---|---|
| State | `records-locks`, `cycles`, `catalogue`, `init-detect`, `registers-spikes`, `registers-ideas` | `REVIEW-state.md`, `RESOLUTIONS-state.md` (the plans cite it as `RS`) |
| Rules | `walls-read`, `walls-write`, `gate-guard`, `auto-allow`, `session-rules` | `REVIEW-rules.md`, `RESOLUTIONS-rules.md` |
| Tools | `observe`, `export`, `preview`, `ci` | `REVIEW-tools.md`, `RESOLUTIONS-tools.md` |

Across the groups: `REVIEW-cross-groups.md`, `RESOLUTIONS.md`. Where a group's record and this file
differ, this file holds.

## 5. Findings: one unit each

A package built by several units has each of its open and `left-for-builder` findings assigned to
exactly one. The orchestrating session keeps this table as
`rewrite/findings/triage/widen-wave1.json`; a plan's section 6 takes the unit's ids from there. A
package with one unit gives it all of its findings: T5 and K3a have none.

| Unit | Findings |
|---|---|
| `records-locks` | `P3SEAM-24` (parts 1 and 2), `AU-P2-11`, `AU-S2-15` |
| `cycles` | `P3OPS-14`, `AU-S2-04`, `CL-R2` |
| `catalogue` | `S3B-state-core-2` |
| `init-detect` | `S3B-state-core-4`, `AU-P2-16` |
| `registers-spikes` | `P3SEAM-18`, `AU-P2-15`, `AU-S2-14` |
| `walls-read` | `L2-c2-2`; `P3SEAM-24` (part 3: its T32) |
| `walls-write` | `P3SEAM-23`, `SL1-29` (part 1; the remainder is E1's), `S3R-hook-runner-b-6`, `D36-19` |
| `auto-allow` | `P3SEAM-09`, `P3OPS-15`, `P3BLD-25`, `ORCH-3`, `D36-15` |
| `session-rules` | `SL1-21`, `S3B-hook-runner-1`, `S3B-hook-runner-4`, `S4B-rules-3` |
| `observe` | `L2-catchup-fix-3` (T3) |
| `ci` | `ORCH-9` |

Changed at the close, for the triage file: `D36-15` goes to `auto-allow` and `D36-19` to
`walls-write` (neither had a unit); `P3SEAM-24` is split, and since the file holds one unit an id,
it keeps `records-locks`, while `walls-read` records the outcome of part 3 in its own file.

`probes-7` took `P3COV-09`, `P3OPS-18`, `P3OPS-20`, `D33-20`, `PR4C-15`, `PR4C-17`, `PR4-3` and
`S5P-N12`. Round 7 ran; what each still needs is in the ledger's outcome, and its remainder is one
of: a probe of round 8 (`P3COV-09`: P8-4; `P3OPS-18`: P8-2), a question for the user (`PR7-3`, which
round 7 wrote), or a finding of a later package (section 9).

Of the same packages, for units of later waves: wave 2's assignments are the triage file
`rewrite/findings/triage/widen-wave2.json`, which the orchestrating session writes from this
close's return. Those below are confirmed when that wave's plans are written:

| Unit (wave) | Findings |
|---|---|
| `survey-build` (3) | `P3REQ-12`, `P3OPS-07`, `P3REQ-07` |
| `story-rest` (3) | `S5P-N7` |
| `prelude` (3) | `SL1-22` |
| `team-sync` (3) | `D33-29`, `D33-3` |
| `origin-verdict` (3) | The verdict half of `PR7-3` |
| `team-claims` (4) | `D33-4` |
| `team-records` (5) | `D33-16`, `D33-7`, `D33-10`, `D33-8`, `D33-28` |

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's in these words. The consumer codes against the
signature, stands it in only in its own tests, and writes the cross test, which first runs when
the consumer is stacked above the provider.

### 6.1 Promises

| # | Provider | Consumer | The promise | Cross test (the consumer writes it) |
|---|---|---|---|---|
| P1 | `records-locks` | `cycles` | `decisions.decision_open(..., accepted=(), ref="")`. Kind `release` needs `ref` (`^refs/[A-Za-z0-9][A-Za-z0-9._/-]*$`, no `..`) and `digest = digests.release_digest(project, ref)`, 40 or 64 hex digits, else `StoreRefused("bad_digest")`. `decision_status(project, "release@<c>")` reads `stale` when the ref names another commit, cannot be read, or the record has no `ref`; the stored `status` stays `approved` | `X/test_records_locks__cycles.py` |
| P2 | `records-locks` | `catalogue` | `decisions.story_done(project, story) -> bool` (a `story` closure in any cycle holds `delivery.merged_sha`); `decisions.accepted_records(project) -> frozenset[str]` (the `accepted` of every `spec` decision stored `approved`, in any cycle); `decisions.spec_locked(project) -> bool` (the latest `spec` decision is stored `approved` and no amendment run is live). Each raises only `StoreCorrupt` | `X/test_records_locks__catalogue.py` |
| P3 | `catalogue` | `cycles` | `[change-request.frontmatter]` keeps `id`, `title`, `status`, `received`, `cycle`, `amendment` and gains the optional strings `decision` and `spike`; the row's `id` cell is `^CR-(\d{3,})$` | `X/test_catalogue__cycles.py` |
| P4 | `catalogue` | `registers-spikes` | `[spike-ledger-entry.frontmatter].verdict` gains a last value `""`, which makes the key optional; the row's `id` cell is `^SP-(\d{3,})$` | `X/test_catalogue__registers_spikes.py` |
| P5 | `catalogue` | `registers-ideas` | `_outside = [".factory/research/inputs/**"]`: for such a path `kind_of` gives `None`, `check_text` gives `[]`, and flush commits the file. The `[idea]` and `[deferred-item]` rows keep accepting the files of `registers-ideas` section 4 (a); the `[idea]` `id` cell is `^ID-(\d{3,})$`. `vsdd new deferred-item` exits 2 naming `vsdd defer add` | `X/test_catalogue__registers_ideas.py` |
| P6 | `registers-spikes` | `cycles` | `spikes.NAME_RE`, compiled `^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`; `spikes.named_entry(project, name) -> dict \| None`, the newest entry of that name, its `verdict` and `recorded` `""` until `spike close` sets both (`recorded` a UTC stamp of `store.now`) | `X/test_registers_spikes__cycles.py` |
| P7 | `init-detect` | `records-locks` | `mount.rc_push_command(remote: str) -> list[str]`: `["git", "-c", "core.hooksPath=/dev/null", "push", remote, "refs/remotes/<remote>/factory-artifacts:refs/heads/factory-artifacts-rc", ":refs/heads/factory-artifacts"]` | `X/test_init_detect__records_locks.py` |
| P8 | `session-rules` | `walls-write` | `Ctx.main_session_wall -> bool`: `[hooks] main_session_wall` of the call's governing project (`ctx.project`); `True` with no project or an invalid configuration. `Ctx.row`: when the wall is off, the row named `main` whose `relaxed_by` is `MAIN_WALL_KEY = "hooks.main_session_wall"` is returned as a `PolicyRow` copy with `MAIN_WALL_RELAXED_READ = ("holdout",)` dropped from `read_deny` and `MAIN_WALL_RELAXED_WRITE = ("spec-product", "spec-arch", "spec-ux")` added to `write`. No other row changes. The rule reads `ctx.row` and no configuration key | `X/test_session_rules__walls_write.py` |
| P9 | `session-rules` | `auto-allow` | `Ctx.judges(rule_id: str) -> bool`: true only when the rows selected for this call (the runner's selection, or the `entries=` given to `run`) hold a row with that id, of kind `gate` and fail `closed`, with `_applies(entry, ctx)` true and `_rule_cfg(entry, ctx).strength == "block"`. False for any other id and on any exception. On a base without it the call is the rule's crash (`rule.error`, fail open), never a quiet "no" | `X/test_session_rules__auto_allow.py` |
| P10 | `session-rules` | `gate-guard`, `walls-write` | `vsdd hooks selftest` runs each gate module's `SELFTEST_CASES` (row R2) and reports the case `blocked`; `vsdd explain <id>` and `--last` answer for a block of the rule (keys `rule`, `code`, `reason`, `fix`); `vsdd rules` lists the rule with `strength` `locked`. A block's `More: vsdd explain <id>` line works for a caller whose row holds the group `read` | `X/test_session_rules__gate_guard.py` (x1 to x3); in `X/test_session_rules__walls_write.py` |
| P11 | `session-rules` | `observe` | `lifecycle-log` writes `agent.start` and `agent.stop` through `Ctx.log`, with `session_id`, `agent_type`, `agent_id` (non-empty for a subagent) and `cwd`; the names are `H/model.py::EVENT_AGENT_START` and `EVENT_AGENT_STOP`. At a `SubagentStop` that a gate blocks, no `agent.stop` is written; the agent's next stop writes it | `X/test_session_rules__observe.py` |
| P12 | `gate-guard` | `auto-allow` | In `vsdd.rules.gate_guard`: `PLUGIN_ROOT: Path` (`Path(__file__).resolve().parents[3]`), `PLUGIN_NAME = "vsdd-factory"`; `ToolCall(words: tuple[str, ...], flags: tuple[str, ...], option: str, cut: bool)`; `tool_call(segment: shell.Segment) -> ToolCall \| None`, `None` only when the program's basename is not `vsdd`; `decide_tool_call(call: ToolCall, row: policy.PolicyRow, walls: Mapping) -> Decision(verdict: str, entry: str, groups: tuple[str, ...])`, `verdict` one of `none`, `unreadable`, `person_only`, `granted`, `not_granted`, `groups` the row's granting groups in row order and `()` unless `granted`; it raises `PolicyInvalid` and nothing else. `auto-allow` permits only on `granted` | `X/test_gate_guard__auto_allow.py` |
| P13 | `walls-write` | `auto-allow` | The registry row's id is `write-scopes`, kind `gate`, fail `closed`, locked: `ctx.judges("write-scopes")` is true where the rule judges the call | `X/test_walls_write__auto_allow.py` |
| P14 | `walls-write` | `preview` | A file-tool write each of whose forms lies in region `tmp` (the resolved `gettempdir()` or the resolved `/tmp`, not inside the project or the plugin directory) and has no `.factory` component passes for every caller | `X/test_walls_write__preview.py`, in a factory project, beside the same write outside `tmp` blocked `write-scopes/outside_project` |
| P15 | `export` | `preview` | `vsdd.export.engine.NODE_FLOOR: tuple[int, int, int]`; the test holds `NODE_MIN <= NODE_FLOOR[0]` | `X/test_export__preview.py` |

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here. No cross test.

| # | Table, and whose | Line | Whose line; what holds it |
|---|---|---|---|
| R1 | `HUMAN_ONLY` in `R/gate_guard.py` (`gate-guard`) | `"obs up --adopt"`, its seventh entry; the spec pass puts the same entry into `SP/tables/callers.toml` before the unit is cut | `observe` (D13: `inv.require_person("obs up --adopt")` first, before `docker` is looked for). `gate-guard` s4 ties the tuple to the table; on the stack its s7 holds `observe`'s check by the person-only message |
| R2 | Selftest cases (`session-rules` 3.6: a gate module's `SELFTEST_CASES: tuple[dict, ...]`, each `{"code": str, "payload": dict, "files": {path: text}}`, `files` optional, `{root}` replaced in every string) | `read-walls/class_denied`, `write-scopes/shell_state_write`, `gate-guard/person_only` | Each gate unit, in its own module. P10's cross tests; `walls-read` T30 |
| R3 | `[callers].read` in `V/policy/walls.toml` (`walls-read`) | `"--help"`, `"-h"` | `gate-guard` (D2 covers an entry with no words; until `walls-read` lands, such a call is `not_granted`). `walls-read` T17 |
| R4 | `SP/topics/rule-model.md`, "Path classes" (`session-rules`) | Word for word: "A path under `.reference/` is in the `reference` class and no product class; `tmp` is the system temporary directory and `/tmp`; where the filesystem folds case a path is classed by its spelling on disk; `paths.forms_of` gives the classes of each form apart." | `walls-write` (WW-4) |
| R5 | The corpus (`seam 1`) | The entries of section 3, item 5; a rule unit's `[[corpus_block]]` tables in its own `TH/cases/<rule>.toml` | The tools units; each rule unit. Seam 1's test |
| R6 | Rule rows in `H/registry.py` (`session-rules`; on the additive list) | One whole row in the base's row form, before `# <<< rules` | Each rule unit. The wiring test of seam 1 |

### 6.3 After

| Consumer | Waits for | Calls |
|---|---|---|
| `walls-read` | `session-rules`, `walls-write`, `gate-guard` on the stack | `Ctx.row`, `Ctx.main_session_wall`, `Ctx.blocked`; on a notify event gate rows run first, and `lifecycle-log` does no stop work while a `Block` stands. `gate_guard.tool_call(segment) -> ToolCall \| None`, `carries(call, flag) -> bool` (a flag of three characters or more that is a prefix). `paths.classes_of(path, project, where=None, plugin_root="")` with its five changed answers; `paths.stray_state_path(path, project) -> Path \| None`. A fail-closed gate cannot stand in a missing import, so it owes no cross test and tests through the real code |

Nothing else of the wave is called across units. Read as built and unchanged: the dispatcher
(`catalogue` plans no edit of it), `TH/runner_helpers.run_hook` (`session-rules` changes `launch`
only), `commits.flush`, `mount.detect`, `artifacts.kind_of` for a path that is an artifact.

## 7. Rules for every unit of the wave

1. **A test through the hook runner.** A test of a unit that is not a rule unit, or of a rule unit
   about something no rule decides (the marker, liveness, an event), passes `entries=()` to
   `run_hook`, unless a rule is what it tests. `run_hook` with `entries=None` runs the whole
   registry, and on the stack the wave's gates block calls the base let through. So
   `registers-spikes` `seam::hook_marker` and `records-locks` `child::hook_refresh` pass
   `entries=()`. A cross test that needs the registry names a caller every wave 1 gate passes
   (`observe` T13: a `vsdd-factory:implementer` with `last_assistant_message` set) and runs in a
   factory project, since outside one the runner is inert and the test could not fail.
2. **A rule unit's own tests** pass `entries=` naming the unit's row and the rows the case is about,
   and assert a block by its `<rule>/<code>` tag. The full registry runs only for the corpus and
   the case tables, on fixtures every wave 1 gate passes.
3. **An event type at its emit site** is a string literal or a module-level constant, imported by
   name (`from vsdd.hooks.model import EVENT_AGENT_START`). `observe`'s
   `U/test_observe_event_types.py` scans `P/py/vsdd/**/*.py`: it resolves a name and a
   `module.NAME` to a module-level string, and counts only a `.log` call on `ctx`, on an
   `EventLog(...)` or a name bound to one, or a wrapper of such a call; anything else it cannot
   resolve there fails it with file and line.
4. **Test files.** An artifact file any unit's test writes is valid under `catalogue` 3.1 as well as
   at the base, because the stack runs every unit's tests under `catalogue`'s registry: `id` and
   `title`, where the kind has them, present as quoted strings; an id by the id rule
   (`RESOLUTIONS-state.md` 4); frontmatter lines flat and at most 200 characters. So for
   `session-rules`' `tc::test_flush_commits`. The reviewer checks it.
5. **`U/test_policy.py`** takes three hunks. `catalogue`'s class `TestEveryKindRow` goes at the end
   of the file; `walls-write`'s three tests go in `TestPathClasses`, after
   `test_product_classes_come_from_the_project_configuration`; `walls-read` changes one list, the
   pinned `read` group of `test_the_callers_groups_are_pinned_member_for_member`. No kind is added
   in the wave, so `[reveals]` gains no row and the two-sided one-entry-per-kind test holds.
6. **A test that reads `rewrite/spec`** breaks at cutover step X3. Each is named in `ci`'s finding
   CI-F2; the reviewer of every unit searches its test files for `rewrite/spec` and reports one that
   is not on that list.
7. **Stand-ins** for a promise live only in the consumer's tests. No product code holds a copy of
   another unit's rule.
8. **Findings a unit writes** go into its `extra-widen-<key>.json` with the ids the build gives
   them; the labels in the plans (`GG-2`, `OBS-1`, `XF6`, `F1`, `(c)`) are the plans' own.
9. **The cost of a gate.** The stack's check reports the median of `TH/test_latency.py`, read
   alone, each time a rule unit goes on. The bounds the rule plans build to: `walls-read`
   classifies a word once a call; `walls-write` runs `forms_of` only for a target its reader
   returned and lists a directory once; `gate-guard` tests a file tool's path first and walks the
   core's cached parse once; `auto-allow` returns before it reads the call when no row of the
   configured scope names the tool.

Limits of wave 1 that stand until a later unit, each accepted:

- From `walls-read` until `spike-bounds` (wave 2) a dispatched spike runner may read only the
  temporary directory and the plugin: no spike works, and `registers-spikes` and the first real run
  expect none.
- Until `rules-secrets` (wave 2) registers `secrets`, `auto-allow`'s `read` form permits nothing on
  the stack (`ctx.judges("secrets")` is false): read-only commands at scope `extended` still meet
  the prompt.
- Until `rules-order` (wave 2) builds `@<method>` grants, `write-scopes` answers
  `method_grant_unread` where only such a grant could allow the write.
- `vsdd refs`, `coverage` and `path` print the paths and titles of files in the caller's denied
  classes other than `holdout` and `reviews` (`walls-read` writes the limit into
  `SP/rules/read-walls.md`; three `[reveals]` rows are the stricter answer).
- A hook that outlives Claude Code's timeout is cancelled and the call runs, unlogged (item 71;
  probe P8-2). `session-rules` writes the limit into `SP/topics/hook-failure.md`.

For `../SHARED-FILES.md`, the row of `H/shell.py` (the orchestrating session adds it; `auto-allow`
D8 states it): "An allow-list over `auto-allow`'s own token grammar (`AA.GIT`) is not a reader of
what a git command means: `merge-guard` still judges every call. `rules-bash` extends that table."

## 8. The order of building, and the stack

**Before any unit is cut.**

1. The spec pass (`RESOLUTIONS.md`), one round on the trunk. `gate-guard` needs its item 2
   (`SP/tables/callers.toml`); the others correct files no unit owns.
2. Seam 1, cut from that trunk, with items 0 to 5.
3. Probe P8-1, before `preview` alone.

**Built at the same time**, fourteen units: from the trunk `records-locks`, `cycles`, `catalogue`,
`init-detect`, `registers-spikes`, `registers-ideas`, `observe`, `export`, `ci` and, after P8-1,
`preview`; from `widen/seam-1` `session-rules`, `walls-write`, `gate-guard` and `auto-allow`. None
calls code another of them must first write.

**In order.** `walls-read`, cut from the stack's top once `session-rules`, `walls-write` and
`gate-guard` are on it.

**The stack**, so that each cross test first runs at its consumer's level. A unit goes on when it
is closed; where two orders are possible, this one:

1. seam 1
2. `init-detect`
3. `records-locks`
4. `catalogue`
5. `registers-spikes`
6. `cycles`
7. `registers-ideas`
8. `session-rules`
9. `walls-write`
10. `gate-guard`
11. `walls-read`
12. `auto-allow`
13. `observe`
14. `export`
15. `preview`
16. `ci`

What must hold (consumer above provider): `init-detect` below `records-locks` below `catalogue`
below `registers-spikes` below `cycles`; `catalogue` below `registers-ideas`; `session-rules` below
`walls-write` and `gate-guard`, those below `walls-read` and `auto-allow`; `session-rules` below
`observe`; `walls-write` and `export` below `preview`. `ci` may stand anywhere above seam 1. A state
unit is cut from the trunk, so a stack without seam 1 below it does not collect its cross test,
and nothing says so: seam 1 is always the first level. `catalogue` stands on a stack with the
slice's first-run unit, whose overlay holds `SS-01.md` and `capabilities.md` since 2026-11-25. With
rule 1 of section 7 a state unit's checks do not change when a rule unit is stacked above it; a
state test that turns red there is that rule unit's to report.

**Before the stack lands.** Probe P8-2. On a no, `P3OPS-18`'s watchdog is built first: one
`widen-fix-open` run in the worktree `fix-watchdog`, cut from the stack's top, in the launcher
`P/py/launch.sh` (package B2; no unit of the wave owns it) with its test
`TH/test_fix_watchdog_*.py`: a hook process that would outlive Claude Code's timeout for its mode
exits 2 with a reason before it. `paths.txt` holds the two lines. It is not `session-rules`': the
launcher is not the hook core. The story run from the stack's top (`../ORCHESTRATION.md` 5.3) is
where the wave's rules first meet a real story.

## 9. Handed to wave 2 and later

What the wave's plans leave for a later unit and no ledger entry yet carries. The wave 2 planners
read it with their triage file; a builder of wave 1 writes each as a finding when it builds.

| To | What |
|---|---|
| `hook-core` (2) | `observe` OBS-1 (seven rows of `SP/tables/event-types.toml`: `env.started`, `env.stopped`, `job.started`, `job.done`, `job.lost`, `notify.failed`, `decision.opened`), then a hunk in `U/test_observe_event_types.py`, in wave 2's `paths.txt`, that drops the exemptions and the expected-failure mark. OBS-2: `EventLog.days()`, a `read` that keeps objects and never raises, and `session-rules`' `main.events_dir_of(environ, root)` moved into `V/events.py`, name and signature kept; `explain` then reads through `OV.log`. OBS-3: rows for the five `VSDD_OBS_*_PORT` variables in `SP/tables/environment.toml`. `gate-guard` GG-5: one home in the core for "the program is the tool", the reader of a `vsdd` call and the plugin's root and name. `export` XF6: a public `tmp_roots()` in `H/paths.py`, the one home of the temporary directory, which `walls-write` D6, `export` D5 and `preview`'s `lib/paths.mjs` each define today. `auto-allow` F2, F3: `caller.MARKER_SCHEMA` names a path that does not exist; `ORCH-2`'s argument pattern made public in `H/caller.py`. From the rules review: a block's `More: vsdd explain <id>` line is left out for a caller whose row grants no `explain`; if the user wants a stop refused when a gate crashes or times out there, a row field says which gates are closed at a stop |
| `artifacts-rule` (2) | Its use of `artifact_locked(project, path)`: the predicate answers `False` for a path it cannot place, which means "not locked" and never "writable". The rule classifies the path itself first and refuses what it cannot place. The lock check of `validate` and `new` through it. `gate-guard` GG-4: with `Ctx.new_content` built, an `Edit` of a settings file is judged by its result |
| `survey-plan` (2) | A named hunk in `S/decisions.py` (`built=True` for `amend` and `open-spike`; `requests.settlement_wants` before the record is written, `settlement_sync` after); `requests.requests_queued` in place of `route._request_queued`; `commits.push(root)` in place of `checkpoint._push_gap(root)`; the calls of `cycle_open`, `requests_reconcile`, `toolchain_*`, `standing_prune`, `own_spec_status` and `registers.apply_selection` |
| `status` (2) | Retention through `cycles.run_removable`. The lock half of `PR7-3`, a named hunk in `H/liveness.py`, once the user has answered. `session-rules` WSR-2: whether `purity-advice` reads `Ctx.new_content` |
| `rules-order` (2) | `session-rules` WSR-3 (the case tables run in gate mode); `walls-write` WW-3 (`story_unit` publishes `stage_method(root, story, agent) -> str`, and the three `@repo-setup` cases flip); `auto-allow` F1 (a `cd` in a pipeline changes no later segment in `shell.parse`) |
| `lint` (2) | `gate-guard` GG-3: `U/test_policy.py` and `tools/check.py` read `GG.HUMAN_ONLY` in place of the spec table. `observe` OBS-5: L-OBS is `U/test_observe_stack_files.py`. `ci` CI-F1 and its hunk in `T/lint/test_ci_workflow.py`; CI-F2. `P3OPS-18`'s watchdog, unless P8-2 says yes or `fix-watchdog` built it |
| `team-core` (2) | One reading of the remote in place of `commits.push_remote` and `mount.state_remotes` |
| `spike-bounds` (2) | It builds to `registers-spikes`' `spike_entry`, and builds `vsdd.hooks.admissions.asker_types(project, *, session_id: str, agent_id: str) -> list[str] \| None`, which `registers-spikes` calls (its absence is `no_asker`); its rule lets a runner with no entry run `spike close`; it replaces `read_walls._spike_block` |
| `survey-build` (3) | `worktrees.create_spike(root, name: str, branch: str, base: str) -> Path`, which `registers-spikes` reaches through `getattr`; the `release` checkpoint calls `cycles.cycle_close`; status `proven` appended to `catalogue.STATUS_ROWS`, a row `(kinds, name, predicate)` with `predicate(root, entry, ctx) -> bool` and `ctx` the call's `catalogue.Context` (`story_done(id)`, `accepted()`, `spec_files()`, `spec_approved()`) |
| `rules-secrets` (2) | `auto-allow`'s web and research atoms and its loopback form |
| `doctor` (2) | `export` XF2: its one Node line calls `vsdd.export.engine.node_status` and names the `npx` servers, the export engines and the preview server |
| `verdicts-rest` (2) | `S4B-delivery-1`, proposed: its ledger entry names no package, so the orchestrating session assigns it |
| `close-out` (6) | `catalogue` (b), (d), (e): one reader of acceptance criteria; `decisions.story_done` as the home of "delivered"; the wave's private frontmatter emitters and number allocators folded |
