# Unit plan: `session-rules` (wave 1)

Packages **H9** (all but `session-briefing`: `status`, wave 2) and **H1** (what the wave's rule
units need of the hook core). Briefs `rewrite/spec/packages/{H9,H1}.md`. Base:
`widen/seam-1` above trunk `6d2ae47e`, the commit planned against. Builds on `rewrite/plans/step-3/hook-runner{,-b}.md`, `step-4/rules.md`.
Paths as in `../ORDER.md`. Tests: `tc`, `tl`, `tp`, `tk` =
`TH/test_session_rules_{compaction,lifecycle,purity,core}.py`; `te`, `tr`, `ts` =
`U/test_session_rules_{explain,rules,selftest}.py`; `tv` = `TH/test_liveness.py`.

## 1. Scope

**1.1 Built.** The rules `compaction`, `lifecycle-log`, `purity-advice`; the commands `vsdd explain`,
`vsdd rules`, `vsdd hooks selftest`; the hook-core additions of 3.5 and 3.6; the launcher helper's
project argument; one liveness test made load-proof.

**1.2 Already there.** The runner (`H/main.py`: loop, `_rule_cfg`, `_notices` with four notices); `Ctx`;
`emit`; seven `EVENTS`, three rows; the lock duties of `H/liveness.py`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| `session-briefing`; `session.start`, `compaction.done`; the report of a failed flush; a run that survives `/clear` (`PR7-3`, item 68: the user's question) | `status` (2) | Logged, and in the summariser text: `tc::test_flush_failure`; `SessionEnd` releases the lock, as built |
| `Ctx.new_content`; the fingerprint; `H/{caller,gitfs,policy}.py` | `artifacts-rule`, `hook-core` (2) | `new_content` still raises; `purity-advice` does not read it (D4) |
| Another unit's gate's selftest case; the person-only list | That unit (3.6); `gate-guard` | `NONE <rule>`, exit 1: `ts::test_uncovered` |

**1.4 Ordinary use.** No rule of this unit reads shell text and no corpus entry is blocked:
`TH/test_ordinary_commands.py` (seam 1) passes with the unit's rows registered.

| # | Must work (source), or be refused | Test |
|---|---|---|
| 1 | `vsdd explain <id>`, a block's last line, run by the blocked agent | `te::test_remedy` |
| 2 | `vsdd explain --last`; `vsdd rules [--json]` | `te::test_last`; `tr::test_paths` |
| 3 | `vsdd hooks selftest`, in or outside a project (`doctor`, CI) | `ts::test_shipped_cases` |
| 4 | Compaction, manual or automatic, main session or step, state pending or clean | `tc::test_instructions`, `::test_flush_commits`, `::test_launcher` |
| 5 | An agent or step starts and stops; a session ends; a product is left running | `tl::test_events`, `::test_product_stop`, `::test_launcher` |
| 6 | An edit on a pure-core path; in a spike; rule off | `tp::test_advice`, `::test_spike_and_off`, the case table |
| 7 | `main_session_wall = false` | `tk::test_main_wall`, `::test_wall_notice` |
| 8 | Refused. `explain`: unknown id or no block (exit 1); neither or both arguments (exit 2) | `te::test_paths` |
| 9 | Refused. A rule's `Rewrite` of a `vsdd` call the runner marks | `tk::test_rewrite_refused` |
| 10 | Refused. `hooks selftest`: a case that does not block, a gate with no case (exit 1) | `ts::test_not_blocked`, `::test_uncovered` |
| 11 | Refused. A `strength` for `compaction` or `lifecycle-log`: ignored, announced | `tk::test_untunable` |

## 2. Files

**New.** `R/{compaction,lifecycle_log,purity_advice}.py`; `C/cmd_{explain,rules,hooks}.py`; the seven
`test_session_rules_*` files; `TH/cases/purity-advice.toml` (two allowing cases, one `launcher = true`);
`TH/payloads/{SubagentStart,SessionEnd,PreCompact,PreToolUse}/session-rules-*.json`.

**Extended** (additions only; no existing line changes).

| File | Added |
|---|---|
| `H/model.py` | `Block.looked: str = ""`; `RuleEntry.tunable: bool = True` (last field); `SelfCase`; an `EVENT_*` name for each event of 3.1 (a rule imports it by name: `wave-1/ORDER.md` 7); the `MAIN_WALL_*` names and the three `Ctx` members of 3.5; one branch in `Ctx.row` |
| `H/main.py` | In `_rule_cfg`, after the `locked` test, the same forcing for `not entry.tunable`; in `_notices`, two notices and a `continue` for untunable ids in the relaxed loop; `_refuse_rule_rewrites(ctx, selected, outcomes)` before the marker step; `events_dir_of = _events_dir_of`, in `__all__`; after `selected`: on a notify event a stable sort, gates first; the selection stored on `ctx`; `ctx.blocked` set before each rule |
| `H/emit.py` | `_log_block` passes `looked=outcome.looked or None` |
| `H/registry.py` | Three rows after `step-results`, in the base's row form; after `RULES`, `SELFTEST` (3.6) |
| `TH/runner_helpers.py` | `launch(..., project=None)`; `rule_module(name, check)`: a throw-away module in `sys.modules` for a fixture rule |
| `tv` | WSR-1, on seam 1's version (N1: its calls about no rule pass `entries=()`). No other existing test changes |

**Generated.** `P/hooks/hooks.json` by `tools/build.py` (three more events).

**Spec files** (sections headed "decision D36" are left alone). `rules/compaction.md`: D2, D3, the
failure sentence. `rules/lifecycle-log.md`: D1, D2, D10, 5.3's proofs, `prune_skipped`.
`rules/purity-advice.md`: D4, D5, section 7's examples, the seventeen default patterns (`PATTERNS` of
the old `plugins/vsdd-factory/hooks/purity-check.sh`). `commands/{explain,rules,hooks-selftest}.md`:
3.2 to 3.4; "the recorded payloads replayed" becomes "each gate's shipped case".
`topics/rule-model.md`: 3.5 (six session-start notices where it says four), D8; in "Path classes",
word for word, the sentence under WW-4 in `walls-write.md`. `topics/caller-identity.md`: "The marker
rewrite is the only rewrite of a `vsdd` call: a rule that returns one for a marked call has crashed,
and a call that crash blocks gets no marker." `topics/hook-failure.md` item 6: "runs the shipped
blocking case of each gate"; the timeout row, on a gate event: "A hook that outlives Claude Code's
timeout is cancelled and the call runs, unlogged (item 71; a plugin hook: probe P8-2)". `topics/event-log.md`: SL1-21, the explain example.
`tables/event-types.toml`: 3.1's fields.

**Not touched.** The other modules of `H/`, `V/{events,config}.py`,
`C/dispatch.py`, `TH/{_helpers,rule_projects}.py`, `TH/fixture_*/`, every other existing test file,
`T/lint/`. **Test support.** `runner_helpers`; `U/_repo.py::make_project` where flush or the lock
must be real; for a product, the recipe of `U/test_env.py::make_project`.

## 3. Interfaces provided

No schema is added; section 7 holds the key sets.

**3.1 Rows.** `compaction`: `on=(("PreCompact", ()),)`, recorder, open, `tunable=False`. `lifecycle-log`:
`on=(("SubagentStart", ()), ("SubagentStop", ()), ("SessionEnd", ()))`, recorder, open, `tunable=False`.
`purity-advice`: `on=(("PreToolUse", ("Edit", "Write", "MultiEdit")),)`, advisor, open,
`spike_exempt=True`. Summaries: the briefs' one-liners.

| `check` of | Returns | Logs |
|---|---|---|
| `compaction` | `Context(MAIN)` for an empty `agent_type`, else `Context(STEP)`; with `FLUSH_FAILED` appended for the main session when `flush(root, "precompact")` is not `ok`, raises or passes `FLUSH_LIMIT = 20.0` | `compaction.start` (`trigger`); then `compaction.flush_failed`, `error` (`trigger`; `state`: the flush's, `raised` or `limit`; `error`) |
| `lifecycle-log` | `None`. Stops with `stop_products(root, agent_id=, session_id=, grace=PRODUCT_GRACE)` (0.5 s); prunes with `prune(hooks.log_retention_days)`. At a stop with `ctx.blocked`: nothing done or logged | `agent.start` (`cwd`); `agent.stop` (`cwd`; `stopped`, a count), before the stop; `session.end` (`reason`, `pruned`; `prune_skipped` when skipped), after the prune |
| `purity-advice` | `None`, or for a pattern in the written text of a file on a pure path `Advise("side_effect_in_pure_core", "<relative path> is on a pure-core path and this <tool> writes <patterns, in list order>; move the side effect behind an interface.")` | - |

`MAIN`: "vsdd-factory: in the summary keep the project root ({root}), the current phase, the item in
flight and the exact next command. A fresh briefing follows." `STEP`: "vsdd-factory: in the summary keep
word for word the step identity block, the worktree path, the story id, the closing gate command and the
findings or claims this step was given." `FLUSH_FAILED`: " The state flush before this compaction failed
({error}); tell the person."

**3.2 `vsdd explain <id>` | `--last`** (`needs="initialised"`). One builder, `_answer(event, wanted)`.
Keys, all strings: `id, at, tool, target, command, agent_type, rule, kind, relax, code, reason, fix,
looked, error`.

| Path | `ok` | Exit | Values |
|---|---|---|---|
| Found | true | 0 | The newest `rule.block` line with that id (`--last`: the newest of all); `relax`: `locked`, `fixed`, `tunable`, `runner` or `unknown` |
| Unknown id | false | 1 | `error`: "no block <id> is recorded for this project; vsdd explain --last shows the most recent block" |
| `--last` with none; no event directory | false | 1 | `error`: "no block is recorded for this project" |
| Neither or both; no project; the log unreadable | - | 2 | `Refuse`; the last: "cannot read the event log at <dir>: <error>" |

Text, as the example in `commands/explain.md`: `Blocked: <tool> of <target relative to the root, or
the command> by <agent_type or "the main session"> at <YYYY-MM-DD HH:MM:SS> UTC`; `Rule:    <id>
(<kind>, <locked | cannot be relaxed | can be relaxed in [hooks.rules.<id>]>)`, `runner (the hook
runner itself)` or `<id> (not a rule of this plugin version)`; `Why:`; `Fix:` and `Looked at:` when
present; a missing field prints `(not recorded)`. It reads `main.events_dir_of(inv.environ,
inv.root)`, newest line first, skipping every line that is not a `rule.block` object.

**3.3 `vsdd rules [--json]`** (`needs="initialised"`). Exit 0: `rules`, one object per row in row order
(`id`, `events`, `tools`, `kind`, `fail`, `summary`, `strength`), and `problems`, a list of strings.
Exit 2: an invalid configuration or no project. `strength`: `locked`; `fixed` (not tunable);
`scope:<off|core|extended>` for the id `auto-allow` (no table: `off`); else `block`, `advise` or
`off`. `problems`: the loader's `hook_problems` as `[<rule>] <text>`, `unknown rule <id>`, `[<id>]
takes no strength`. Text: one line a rule, then the problems.

**3.4 `vsdd hooks selftest`** (`needs="none"`); one builder, `cmd_hooks.selftest(plugin_root, environ) ->
(dict, int)`. Keys: `launcher`, `cases` (`{rule, code, status, detail}`), `uncovered` (ids of `gate`
rows with no case). Cases are found as 3.6 says; a rule module that does not import is one case
`launch_failed` with the error.

Exit 0, `ok`: every case `blocked`, none uncovered. Exit 1: a case `not_blocked` (exit 0; `detail`
names `VSDD_FACTORY_HOOKS=off` when set), `wrong_block` (exit 2, another tag), `launch_failed` (another
exit, or 2 with no block line) or `timeout` (`CASE_TIMEOUT = 60`), or a gate uncovered. Exit 2
(`Refuse`): the launcher unreadable, no `sh`, no temporary directory.

Each case: a `tempfile.TemporaryDirectory(prefix="vsdd-selftest-")` holding `.factory/factory.toml`
(`schema = 1\n` unless given) and the case's files; then `sh <plugin_root>/py/launch.sh hook gate`
with the payload on standard input and the caller's environment plus `CLAUDE_PROJECT_DIR=<root>`,
`VSDD_EVENTS_DIR=<root>/.factory/local/events`, `CLAUDE_PLUGIN_ROOT`. `blocked`: exit 2 and a stderr
line that is exactly `vsdd-factory blocked this <tool> call. [<rule>/<code> b-<six hex>]`. Text: a
`PASS`, `FAIL` (status, detail) or `NONE` line a gate, then `selftest: <n> of <m> gates confirmed`.

**3.5 The hook core, for the rule units** (the promises of `wave-1/ORDER.md` 6).

- `Ctx.main_session_wall -> bool`: `[hooks] main_session_wall` of the call's governing project
  (`ctx.project`); `True` with no project or an invalid configuration. `Ctx.row`: when the wall is off,
  the row named `main` whose `relaxed_by` is `MAIN_WALL_KEY = "hooks.main_session_wall"` is returned as
  a `PolicyRow` copy with `MAIN_WALL_RELAXED_READ = ("holdout",)` dropped from `read_deny` and
  `MAIN_WALL_RELAXED_WRITE = ("spec-product", "spec-arch", "spec-ux")` added to `write`. No other row
  changes.
- `Ctx.judges(rule_id: str) -> bool`: true only when the rows selected for this call (the runner's
  selection, or the `entries=` given to `run`) hold a row with that id, of kind `gate` and fail
  `closed`, with `_applies(entry, ctx)` true and `_rule_cfg(entry, ctx).strength == "block"`. False
  for any other id and on any exception. The runner stores the selection on `ctx` before the loop.
- On a notify event `gate` rows run first, each group in row order. `Ctx.blocked -> bool`: a `Block`
  already stands among the call's outcomes. As built: a `Block` on `SubagentStop` exits 10 in notify
  mode, and a crash or a deadline on a notify event only logs.
- `Block(code, reason, fix="", looked="")`: `looked`, what the rule examined, is logged in `rule.block`.
  `RuleEntry(..., tunable=True)`: `False` is the rule table's "Relax: No".
- A rule's `Rewrite` for a `vsdd` Bash call the runner marks (`caller.is_vsdd_call`, not `forged`) is
  its crash: a fail-closed gate blocks `rule_error` and no marker is written; a fail-open rule's
  rewrite is dropped.
- New notices, each a `Context` with `system`: "vsdd-factory: the main session's wall is relaxed
  ([hooks] main_session_wall = false)." and "vsdd-factory: a strength is set for <ids>, which cannot
  be relaxed; it is ignored." (also logged `config.invalid`).

**3.6 Selftest cases.** A gate's cases are `SELFTEST_CASES: tuple[dict, ...]` of its rule module when
the module defines it, each `{"code": str, "payload": dict, "files": {path: text}}` (`files` may be
absent; `{root}` replaced in every string): the new gates ship `read-walls/class_denied`,
`write-scopes/shell_state_write`, `gate-guard/person_only`. Otherwise they are its rows of
`registry.SELFTEST: tuple[SelfCase, ...]`, `model.SelfCase(rule, code, payload, files)` (frozen),
which holds only the fenced slice rules' three (`session_id` `selftest`, `cwd` `{root}`):

- `merge-guard` / `commit_on_guarded`: `Bash` `git commit -m x`; `.git/HEAD` =
  `ref: refs/heads/develop\n`.
- `tests-first` / `no_red_evidence`: `Edit` of `{root}/.worktrees/S-0.01/src/lib.rs` by the
  implementer; that `.git/HEAD`, `.factory/factory.toml` = `schema = 1\n[paths]\nsource =
  ["src/**"]\n`, `.git/worktrees/S-0.01/HEAD` = `ref: refs/heads/story/S-0.01\n`,
  `.worktrees/S-0.01/.git` = `gitdir: {root}/.git/worktrees/S-0.01\n`, and the edited file.
- `step-results` / `run_not_live`: `StructuredOutput` by `workflow-subagent`, `tool_input` `{"step":
  {"run": "r-selftest", "workflow": "story", "subject": "S-0.01", "name": "selftest", "attempt": 1},
  "status": "done", "summary": "selftest", "head": "", "data": {}}`.

**3.7** `runner_helpers.launch(..., env=None, project=None)` sets `CLAUDE_PROJECT_DIR` to `project or
cwd` and defaults `VSDD_EVENTS_DIR` to that project's `.factory/local/events`; `env` still wins.

**Changed promises** (callers by `git grep`); none changes for a caller. `Ctx.row`:
`model.in_spike`, `merge_guard.py:1515`, `tests_first.py:163`. `Block`, `RuleEntry`: built by
keyword or the first three positions. `launch`: 19 calls, each with the project as `cwd`. No base
row runs on a notify event.

## 4. Interfaces needed

**At the base.** `vsdd.state.commits.flush(root, reason, *, run="") -> dict` (`ok`, `state`, `error`;
never raises). `vsdd.gates.jobs.stop_products(root, *, agent_id, session_id, grace) -> list[dict]`.
`EventLog(dir, session).prune(retention_days)`. `Config.hook_rules()`, `.hook_problems`.
`vsdd.project.containing_worktree(path, root)`. `vsdd.globs.glob_regex`. `caller.is_vsdd_call`.
`cli.dispatch.{Command, Reply, Refuse}`.

**Seams.** Base units, through their real code: flush (`tc::test_flush_commits`), jobs
(`tl::test_product_stop`), the lock store (`tv`), the three built rules (`ts::test_shipped_cases`).
Same wave: the rule units code against 3.5. Three write `X/test_session_rules__<unit>.py`; `walls-read`, cut After this unit,
tests through it. `observe` codes against 3.1's `agent.start` and
`agent.stop`, under `model.EVENT_AGENT_START` and `EVENT_AGENT_STOP` (`wave-1/ORDER.md` 6).

**One home.** Read, never retyped: `registry.RULES`, `liveness.RELEASE_WAIT`, the loader's defaults.
New shared names: those of 3.5 and 3.6, `model.EVENT_AGENT_START`, `_AGENT_STOP`, `_SESSION_END`,
`_COMPACTION_START`, `_COMPACTION_FLUSH_FAILED`, `main.events_dir_of`, `cmd_hooks.selftest`. Table
ties: `tk::test_tables_agree` (the relaxed write classes are exactly the
`spec-*` classes of `classes.toml`; the main row names `MAIN_WALL_KEY`; the three rows agree with
`rewrite/spec/tables/rules.toml`; each new event name is in `tables/event-types.toml`);
`tr::test_agree` (the session-start notice and `vsdd rules` name the same faulty rule ids).

**Facts about tools** (each run in a `mktemp -d` copy of the base commit). A daemon thread inside
`subprocess.run(["sleep", "5"])` does not hold the interpreter: after `t.join(0.2)` the script ended
in 0.24 s; with `store.locked(root, "flush.lock")` held in one thread, a second's `locked(...,
wait=0.5)` raised `StoreBusy` after 0.51 s. The three slice cases of 3.6 exit 2 through `sh
py/launch.sh hook gate`, each with its tag on the first stderr line.

## 5. Design decisions

- **D1.** The lock duties stay the core's (`main._liveness`).
- **D2.** "Relax: No" is `tunable=False`: the runner forces `block` and announces the ignored key.
- **D3.** The flush runs in a daemon thread joined for `FLUSH_LIMIT`, not under a second alarm; an
  abandoned flush dies with the process.
- **D4.** `purity-advice` judges the text the call writes (`content`; `new_string`; each of a
  `MultiEdit`), not the file after the call, which is H4's `Ctx.new_content`. Finding WSR-2.
- **D5.** A file is on a pure path when a glob matches its path relative to its worktree
  (`containing_worktree`, else the project root) or a trailing part of that path after a `/`; never
  under `.factory/` or outside the project. Patterns are literal substrings.
- **D6.** `Looked at:` needs a fact the log lacks, so `Block` gains `looked`. `explain` prints UTC. `vsdd rules` leaves out the quarantine.
- **D7.** A new gate ships its selftest case in its own module, as plain data: its unit's base has
  neither `SelfCase` nor the table.
- **D8.** The marker rewrite is the only rewrite of a `vsdd` call: two composed would send text no rule
  judged.
- **D10.** At `SubagentStop`, a notify event, `read-walls` can refuse the stop: gates run first (a
  slow recorder cannot starve one), and a refused stop is not logged as one and stops no product. A
  gate's crash before `check`, or its deadline, still only logs there (`P3OPS-18`): the user's
  question, with the stop check.

**5.1 Cannot measure; unexpected input.**

| Where | Input | Result | Test |
|---|---|---|---|
| `compaction` | flush not `ok`, raises, passes the limit | exit 0, the text, `compaction.flush_failed` | `tc::test_flush_failure`, `::test_flush_raises`, `::test_flush_limit` |
| prune | invalid configuration; event directory outside `.factory/local/` | nothing deleted, `prune_skipped` | `tl::test_prune_skipped` |
| product stop | no `agent_id`; `stop_products` raises | nothing stopped; `agent.stop` logged, `rule.error`, exit 0 | `tl::test_empty_agent`, `::test_stop_crash` |
| `purity-advice` | no `file_path`; text not a string; a path outside the project or in `.factory/`; a name with a space, a non-ASCII letter or `*`; empty lists | no advice, no `rule.error`; the odd name on a pure path still advises | `tp::test_unexpected_input`, `::test_configured` |
| `Ctx.row`, `judges`; `rules` | no project, invalid configuration, another `relaxed_by`; a fault in `_applies`; invalid configuration, unknown rule, faulty rule table | the wall stands; false; exit 2, or in `problems` | `tk::test_main_wall`, `::test_judges`; `tr::test_paths`, `::test_agree` |
| `explain` | no directory; a torn line; a JSON list; a trimmed block line; the id `../x *`; the directory is a file | exit 1 or `(not recorded)`; the last exit 2 | `te::test_paths`, `::test_unreadable` |
| `selftest` | the switch off; no launcher; a case over time | exit 1 naming it; exit 2; `timeout` | `ts::test_environment` |

One broad `except` is added, around the flush thread's body (`state: raised`).

**5.2 Kill points and shared state.** `SubagentStop`: the event, then the stop; killed between, the
checkpoint stops the product (`tl::test_stop_crash`). `SessionEnd`: the prune, the event, the
release; the next session end prunes the rest. `compaction`: the event, the flush, the text; the
next flush finishes an abandoned one. No record here has two writers or three states.

**5.3 Destructive actions.**

| Action | Proof first | Test with the proof failing |
|---|---|---|
| Deleting old event files | The resolved event directory is inside the governing project's `.factory/local/`; the configuration loaded | `tl::test_prune_skipped`: both old files stay |
| Killing a product | A non-empty `agent_id`; the record carries this session and agent; jobs kills only under its lock | `tl::test_product_stop` (another agent's stop first), `::test_empty_agent` |
| Removing the selftest's project | The `TemporaryDirectory` this call made | `ts::test_clean` |

**5.4 Text read but not controlled.** No open surface. `purity-advice`: advice only, by literal
substrings and `glob_regex`. `explain`: a view of event lines. `selftest`: one exact stderr line
(3.4). `_refuse_rule_rewrites`: `caller`'s grammar.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| SL1-21 | 1 the order in code: confirmed built (`U/test_events.py`). 2 `topics/event-log.md`, "Hygiene": "Every string field passes through a redactor that masks `NAME=value` pairs with secret-shaped names and common token formats; a command is then cut to 200 characters." | `fixed` |
| S3B-hook-runner-1 | 1, 2 the payload helper and its three call sites: confirmed built. 3 the same in the fenced `_helpers.launch`: rejected, a second definition | `fixed` |
| S3B-hook-runner-4 | 1 the pairing: D8, `tk::test_rewrite_refused`. 2 the probe table cannot inject a row: `tk::test_rewrite_launcher`. 3 spec: `rule-model.md`, `caller-identity.md` | `fixed` |
| S4B-rules-3 | 1 3.7, `tk::test_launch_project`. 2 `tk::test_launch_worktree`. 3 the spec file it names does not exist: no sentence | `fixed` |
| WSR-1 (new, H1) | `tv::test_flush_lock_held_never_blocks_session_end` times a launcher start and fails under load. 1 new `tv::test_release_wait_bounded`: `flush.lock` held by a thread, `run_hook` of the session end takes between `RELEASE_WAIT` and `RELEASE_WAIT + 1.5` s. 2 the launcher test loses its clock | `fixed` |
| WSR-2 (new, H9; `status`) | When `Ctx.new_content` exists, decide whether `purity-advice` reads it | `left-for-builder` |
| WSR-3 (new, H5; `rules-order`) | The case tables run in gate mode, so `compaction` and `lifecycle-log` have none; see `tc`, `tl` | `left-for-builder` |

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `tc::test_instructions` | 3.1 text by caller, plain stdout, `compaction.start` | `STEP` for the main session |
| `tc::test_flush_commits`, `::test_flush_failure` | A pending state file, valid under `catalogue` (`wave-1/ORDER.md` 7), is committed. Unmounted: event and sentence; mounted first: neither | Skip the flush; drop the log call |
| `tc::test_flush_limit`, `::test_flush_raises` | A patched flush, limit 0.2 s: back within 2 s | `join()` with no timeout; no `try` |
| `tc::test_launcher`, `tl::test_launcher` | `hook notify`, three shells; the lock is still released | Remove the row |
| `tl::test_events` | 3.1 events and fields | Swap two type names |
| `tl::test_product_stop`, `::test_empty_agent`, `::test_stop_crash` | 5.3, 5.1, 5.2 | Drop the agent filter; the guard; log after the stop |
| `tl::test_prune_examples` | "Files older than `log_retention_days` are deleted": at 30, ages 29 and 30 kept, 31 deleted; at 1, age 1 kept, 2 deleted; `notes.txt`, `<date>.jsonl.bak` kept | `<=` for `<` |
| `tl::test_prune_skipped` | 5.3 | Remove either proof |
| `tp::test_examples` | D5 at the defaults. Yes: `src/pure/m.rs`, `crates/a/src/pure/t.rs`, `src/core/x.rs`, `src/t_pure.rs`, `web/a.pure.ts`. No: `pure/m.rs`, `src/purely/x.rs`, `core.rs`, `src/t_pure.rs.bak`, `.factory/specs/core/x.md`; an empty list | Match the whole path only |
| `tp::test_advice`, `::test_written_text` | The message and event, clean text first; an `Edit` whose old text alone has a pattern: none; a `MultiEdit`'s second edit: advice | Read `old_string` |
| `tp::test_configured`, `::test_spike_and_off`, `::test_unexpected_input` | 1.4 row 6; 5.1 | Ignore `cfg.options`; drop `spike_exempt` |
| `tk::test_main_wall`, `::test_wall_notice`, `::test_tables_agree` | 3.5; an agent row never relaxes | Ignore the key; relax every row |
| `tk::test_untunable` | `off` for `compaction`: it runs and is named; a tunable rule first: skipped | Remove the forcing |
| `tk::test_rewrite_refused`, `::test_rewrite_launcher` | `echo hi` first: the rewrite is sent. `vsdd survey`: closed, exit 10, no marker; open, `VSDD_CALLER=` sent, `rule.error` | Remove the call |
| `tk::test_block_looked`, `::test_stop_block` | 3.5 | Drop the field; return 0 in notify |
| `tk::test_judges` | True for a fixture `gate`, `closed` row at `block`. False: quarantined, `advise`, `off`, spike-exempt in a spike, fail open, an advisor, not selected, `_applies` raising | Answer from `registry.RULES` |
| `tk::test_notify_order` | At a stop, a slow fixture recorder listed before a fixture gate: the gate still blocks | Keep row order |
| `tl::test_refused_stop` | A fixture gate blocks the stop: no `agent.stop`, the product runs on; without it, both | Ignore `ctx.blocked` |
| `tk::test_launch_project`, `::test_launch_worktree` | An inherited `CLAUDE_PROJECT_DIR` does not win; from a worktree the event is in the main project's log | Remove the assignment; default the events to `cwd` |
| `tv::test_release_wait_bounded` | WSR-1 | `wait=3.0` in `_release` |
| `te::test_paths`, `::test_unreadable`, `::test_last` | 3.2: one key set, exit codes, each line form; two daily files, two blocks in the newer | Read `rule.would_block`; drop a key; oldest first |
| `te::test_remedy` | A `tests-first` block through the launcher, then `bin/vsdd -C <worktree> explain <id>`: exit 0, the reason; then `--last` | Read the log under the start directory |
| `tr::test_paths`, `::test_agree` | 3.3; `scope:` with a fixture `auto-allow` row, its default the loader's | The configured strength for a locked row |
| `ts::test_shipped_cases` | `bin/vsdd` outside a project: every case `blocked`; `uncovered` is the gate rows with no case | Change a case's code |
| `ts::test_not_blocked`, `::test_uncovered`, `::test_environment`, `::test_clean`, `::test_module_cases` | 3.4, 3.6, on a `launch_copy` with fixture rows: a module's `SELFTEST_CASES` is run; a row with neither is uncovered | Count exit 0 as blocked; skip uncovered rows; read `SELFTEST` only |

**On the stack.** A rule test passes `entries=` naming this unit's row and its fixture rows, and
asserts a block by its `<rule>/<code>` tag. The full registry runs only for 1.4 and the case table,
whose `purity-advice` cases are main-session edits in the bare project, which every wave 1 gate passes.

Environment: the template's list; `tp` and `te` use a project path with a space and a non-ASCII
letter.

## 8. Order of work, and the return

Steps: `H/model.py`, `H/emit.py`; `H/main.py` with `tk`; `runner_helpers.py`, `tv`; the three rules
and rows, then `tools/build.py`; `SELFTEST`, `cmd_hooks.py`; `cmd_explain.py`, `cmd_rules.py`; the
spec files. While working, run the unit's test files, `TH/` and `T/lint/`; before reporting, every
check of `../ORCHESTRATION.md` 3 once. Not to touch: another rule's row, any existing line of the
hook core.

Return: the template's seven items; in the spec read-back, a search of `rewrite/spec/` for "four
things" and "recorded payloads replayed".
