# Seam review of wave 1, group Rules

Units: `walls-read`, `walls-write`, `gate-guard`, `auto-allow`, `session-rules`. Plans read in full:
`wave-1/{walls-read,walls-write,gate-guard,auto-allow,session-rules}.md`, with `SHARED-FILES.md`,
`ORDER.md` sections 1, 2 and 6, `ORCHESTRATION.md` 6.1 and 6.2, `wave-1/ORDER.md` and `wave-1/paths.txt`.
The code is the trunk commit `6d2ae47e`, read with `git show 6d2ae47e:<path>`. Nothing uncommitted in the
checkout was used as base. Paths are abbreviated as in `ORDER.md`.

## Verdict

The five plans do not fit together as they stand. There are three blockers:

1. `Ctx.judges` is needed and no plan provides it.
2. The hook-core tests that `gate-guard` and `auto-allow` break have no owner, and the replacement call
   `gate-guard` proposes breaks the same tests for `auto-allow`.
3. A case in the fenced file `tests-first.toml` turns red once `write-scopes` is registered.

There are ten majors. Each needs one decision at the planning close. Once those are written into
`wave-1/ORDER.md` section 6 and `paths.txt`, the five units can be built at the same time. Their own files
do not overlap. What they share is additive rows in `H/registry.py`, which need the row format of
WG1-rules-10, the generated `hooks.json`, two hunks in `U/test_policy.py`, and `walls.toml`, which is
`walls-read`'s. The stack order is fixed by the cross tests. It is given at the end.

## Findings

### WG1-rules-1 (blocker): `Ctx.judges` is needed and nobody builds it
*Plans: auto-allow, session-rules.*

`auto-allow` rests five rows on `Ctx.judges(rule_id) -> bool`. They are `edit`, `commit` (through
`merge-guard`), `read-only`, `web`, and `edit`'s need of `write-scopes` and `gate-guard`. Its section 8
says the planning close must fix that promise before the unit is cut. The 3.5 of `session-rules`, which
lists what the rule units get from the hook core, does not have it. At the base, `Ctx` has no view of the
runner's selection: `_run_guarded` holds `selected` locally (`H/main.py` lines 103 to 133). So a builder
cannot add `judges` from the rule side. Because `auto-allow` reads it through
`getattr(ctx, "judges", None)`, its absence fails quietly: those rows would never permit, and nothing
would say so.

**Resolution.** Add to the 3.5 of `session-rules`, and to `wave-1/ORDER.md` section 6 as a promise:
`Ctx.judges(rule_id: str) -> bool`.
- It is true only when the runner's selection for this call (or the `entries=` given to `run`) holds a
  row with that id, of kind `gate` and fail `closed`, for which `_applies(entry, ctx)` is true and
  `_rule_cfg(entry, ctx).strength == "block"`.
- It is false for any other id. Any exception is false.
- The runner stores the selection on `ctx` before the loop.
- Cross test: `X/test_session_rules__auto_allow.py`, already in `paths.txt`.

### WG1-rules-2 (blocker): the hook-core tests that `gate-guard` breaks have no owner, and the proposed fix breaks them again for `auto-allow`
*Plans: gate-guard, auto-allow, session-rules.*

At the base these tests run `vsdd survey` and `vsdd gate --run` through the registered rules:
- `TH/test_caller.py`: `run_gate` and `test_decision_pairing`, lines 107 to 134.
- `TH/fixture_cases/probe.toml` with `payloads/PreToolUse/bash-vsdd.json` (`workflow-subagent`,
  `vsdd survey`), run by `TH/test_rule_cases.py`.
- `TH/test_liveness.py`: `_fire` with `entries=None`.

`walls.toml` grants `survey` (`pipeline`) and `gate` (`measure`) only to the clerk. So with the
`gate-guard` row registered, every one of these exits 10.

Who could fix them:
- Seam 1's lines in `paths.txt` do not cover these files, and seam 1's task in `wave-1/ORDER.md` section 3
  does not mention them.
- `test_liveness.py` belongs to `session-rules`, which edits it for WSR-1.
- The other three files have no owner in wave 1.

The replacement `gate-guard` proposes is wrong for `auto-allow`. It changes launcher cases to
`vsdd status`. But `test_decision_pairing` asserts `"ask"` for the main session's call in default mode
(line 117). `vsdd status` is in the `read` group, and `auto-allow`'s `vsdd` row permits it at scope `off`
("for the main session below core, only through the group `read`"). So the decision becomes `allow` and
the test fails again.

**Resolution.** Write N1 into seam 1's task (`wave-1/ORDER.md` section 3, item 3), and give seam 1 hunks
in `paths.txt` for `TH/test_caller.py`, `TH/fixture_cases/probe.toml`,
`TH/payloads/PreToolUse/bash-vsdd.json` and `TH/test_liveness.py`. Seam 1 is below `session-rules`, which
then builds on its version. The changes:
- In-process calls that are not about a rule pass `entries=()`. The marker and the liveness duties still
  run, as `_run_guarded` shows.
- Launcher cases for agents and untyped steps use `vsdd status`.
- A main-session case that asserts `ask` uses `vsdd note x` (granted by `author`, and outside `read`,
  so `auto-allow` gives no permit at `off`) or `entries=()`.
- The liveness cases that carry `--run` use `vsdd status --run <id>`, which `gate-guard` grants because
  no entry restricts `--run`.

### WG1-rules-3 (blocker): a fenced slice case turns red once `write-scopes` is registered
*Plan: walls-write.*

The case "an unfrozen test file passes after red" in `TH/cases/tests-first.toml` uses `edit-agent.json`,
whose caller is the implementer, on `{worktree}/tests/test_other.py`. It expects exit 0. The implementer's
row writes `source` and `manifests` only, so `write-scopes` blocks it with `class_not_granted`.
`test_rule_tables.py` runs every case table with the full registry (`run_hook` with no `entries`). So the
unit's full check, and every stack above it, goes red.

The file is inside the fence ("`R/{tests_first,...}.py` and their tests"). Its owner, the slice's step 4
`rules` unit, is finished, so neither of the plan's two routes has anyone to take it.

**Resolution.** The orchestrating session lifts the fence for one hunk:
`walls-write hunk next/tests/hooks/cases/tests-first.toml`, which adds
`"agent_type" = "vsdd-factory:verifier"` to that case's `set`. The verifier's row writes `tests`, and the
case still proves the unfrozen path of `tests-first`. Record it in `wave-1/ORDER.md` section 1 as the one
sanctioned edit inside the fence.

### WG1-rules-4 (major): the main-session switch has three homes
*Plans: walls-read, walls-write, session-rules.*

`ORDER.md` section 6 makes the switch a promise of `session-rules`. Each plan handles it differently:
- **`session-rules`** builds it in `Ctx.row` (3.5). It uses `MAIN_WALL_RELAXED_READ = ("holdout",)` and
  `MAIN_WALL_RELAXED_WRITE = ("spec-product", "spec-arch", "spec-ux")`, tied to the `spec-*` classes.
- **`walls-read`** declines the promise and reads the key itself in `_main_wall_on`.
- **`walls-write`** copies it as `_main_relaxed`, deriving five classes ("every glob starts
  `.factory/specs/`": brief, spec-product, spec-arch, guidance, spec-ux) and pinning them with its own
  test.

The two write sets agree today only through nesting. They read the key of different projects:
`ctx.project` in `session-rules`, the path's project in `walls-write`, and the project of `cwd` at a stop
in `walls-read`. `ORCHESTRATION.md` 6.1 forbids "a copy in product code" of a promised interface. With all
three on the stack the main row is relaxed two or three times, by rules that can disagree for a nested
project or a later spec class.

**Resolution.**
- One home: `Ctx.row` and `Ctx.main_session_wall` as `session-rules` 3.5 has them, for the call's
  governing project (`ctx.project`).
- `walls-read` and `walls-write` read only `ctx.row`, and `ctx.main_session_wall` for the stop check of
  D10. They drop `_main_wall_on` and `_main_relaxed`, and stand the promise in for their own tests by
  patching `Ctx.row`.
- `session-rules` derives `MAIN_WALL_RELAXED_WRITE` from `classes.toml`, or ties it there by its test.
  `walls-write`'s `test_spec_classes` goes.
- Cross tests: `X/test_session_rules__walls_read.py` (the line exists; `walls-read` said none was owed)
  and `X/test_session_rules__walls_write.py`.

### WG1-rules-5 (major): two readers of a `vsdd` call's words, and an abbreviated flag gets past the read wall
*Plans: walls-read, gate-guard, auto-allow; across groups: catalogue.*

Each plan offers to be "the one reader":
- `walls-read` offers `reads.vsdd_call(seg) -> VsddCall(words, flags)`. Its flags are every later word
  that starts with `-`.
- `gate-guard` offers `gate_guard.tool_call(seg) -> ToolCall(words, flags, option)`. Its flags start with
  `--` and are cut at `=`. A word with `$` or a glob character makes the call unreadable.

The basename test of the program is now in four places: `caller.is_vsdd_call`, `liveness`, `gate-guard`
and `walls-read`.

The bypass: `walls-read` D7 matches `--include-walled` exactly. But the dispatcher's `_Parser`
(`C/dispatch.py` line 356) is a plain `argparse.ArgumentParser`, which accepts abbreviations by default.
`gate-guard` records the same fact and its D2 handles it. `catalogue` builds `refs` and `coverage` with
`--include-walled` (its D8). So an implementer's `vsdd refs X --include-w` passes `read-walls` and prints
walled holdout references. A locked wall is bypassed, and nothing reports it.

**Resolution.**
- One reader: `gate_guard.tool_call`, which `auto-allow` already consumes, plus a published
  `carries(call, flag) -> bool`. It is true when a flag of the call of three or more characters is a
  prefix of `flag`, as in D2.
- `walls-read` D7 uses it under a promise in `wave-1/ORDER.md` section 6, with cross test
  `X/test_gate_guard__walls_read.py` (a new line in `paths.txt`). `reads.vsdd_call` is dropped.
- Its T17 adds `--include-w` and `--inc` for `refs`, `coverage` and `review show`.
- GG-5 is widened to the four basename tests.

### WG1-rules-6 (major): the selftest cases of the new gates have no builder, and `gate-guard` expects a different selftest
*Plans: session-rules, walls-read, walls-write, gate-guard.*

`session-rules` (3.6, D7) asks `walls-read`, `walls-write` and `gate-guard` for one `SelfCase` row each,
between new `# >>> selftest` markers in `H/registry.py`. None of the three plans has the row. None can
write it in its own build: `model.SelfCase` and the markers do not exist at `widen/seam-1`, so the row
would break the registry's import.

On the stack `vsdd hooks selftest` prints `NONE` for `read-walls`, `write-scopes` and `gate-guard` and
exits 1.

`gate-guard`'s cross test x3 expects "`vsdd hooks selftest` exits 0 over the case tables". The selftest
`session-rules` builds runs `registry.SELFTEST`, not `TH/cases/*.toml`, which the plugin does not ship. So
x3 fails too.

The cross test `session-rules` asks for, `X/test_gate_rules__session_rules.py`, breaks the
`test_<provider>__<consumer>` rule and has no line in `paths.txt`.

**Resolution.** Each new gate module exports its own case as plain data:
`SELFTEST_CASES: tuple[dict, ...]`, with keys `code`, `payload` and `files`, and `{root}` substituted.
`cmd_hooks.selftest` takes a gate's cases from its module when the module defines them. Otherwise it takes
the rows of `registry.SELFTEST` naming the gate; those stay only for the three fenced slice rules.

This leaves no shared-file edit and no import of `SelfCase` in the rule units. Each unit's case is proven
in its own build by one launcher run. The planning close fixes each case's code:
- `read-walls/class_denied`: an implementer `Read` of `.factory/holdout/x.md`.
- `write-scopes/shell_state_write`: `echo x > .factory/demo/a.txt`.
- `gate-guard/person_only`: `vsdd decide D-1 yes`.

"Every gate has a case" moves into each gate's existing `X/test_session_rules__<unit>.py`. `gate-guard` x3
is corrected to this mechanism.

### WG1-rules-7 (major): the `SubagentStop` seam between the stop check of `read-walls` and `lifecycle-log`
*Plans: walls-read, session-rules.*

Both rows run on `SubagentStop`, which runs in notify mode. Four problems meet there:

1. **A refused stop is recorded as a stop.** When `read-walls` refuses a stop (exit 2, so the agent goes
   on), `lifecycle-log` has already logged `agent.stop` and run `stop_products` for that agent. The
   holdout-evaluator is one of the rows the stop check covers. It holds `env`, starts the product, and
   will quote scenarios, so it loses its product mid-work.
2. **A slow row ahead silently skips the stop check.** In notify mode a deadline only logs (`H/main.py`
   line 143: the `runner_timeout` block is appended `if mode == "gate"`) and stops the rules after it.
   Rows stand in landing order, and `session-rules` is lowest on the stack. So a slow `stop_products`
   (0.5 s of grace for each product, plus the kill) ahead of `read-walls` makes the stop check not run at
   all. `SHARED-FILES.md`'s "the order of rows carries no meaning" does not hold for a notify event.
3. **A crash before `check` only logs.** An import error, or `PolicyInvalid` in `_applies`, is only
   logged at a stop (`_rule_crashed` blocks in gate mode only). `walls-read` covers this only inside
   `check`.
4. **A missing message traps the agent.** With `last_assistant_message` absent (fact 4 of `walls-read`:
   present on 5 of 15 stops), the planned `final_message_unreadable` refuses every attempt. The agent
   can then never stop.

**Resolution.** These are promises of `session-rules`, as the core's owner, written into section 6:
- On a notify event, gate rows run before recorder and advisor rows.
- A gate row that crashes or times out at `SubagentStop` blocks there, as `P3OPS-18`'s resolution leans.
- `lifecycle-log`'s stop work (the event and `stop_products`) runs only when no `Block` stands for the
  call. The core passes that through `Ctx`, or runs the stop after the decision.

`walls-read` reads the transcript at `agent_transcript_path` before it refuses as "cannot measure". The
probe `P3COV-09` still decides the primary source. Cross test `X/test_session_rules__walls_read.py`: a
quoting stop is refused and leaves no `agent.stop` event and no stopped product; a slow stub recorder does
not starve the gate.

### WG1-rules-8 (major): tests through the full registry, built on the base, meet the other rules on the stack
*Plans: auto-allow, gate-guard, walls-read, walls-write, session-rules.*

Every plan drives its rows through `run_hook` with the registered rules. Each is built where the other
four do not exist.

**`auto-allow`.** Its `edit` and `commit` rows use `runner_helpers.make_project`, which writes only
`schema = 1` and whose mount is `partial` (`walls-write` F6). On the stack:
- `write-scopes` blocks the implementer's `Edit W/src/lib.rs` as `unclassified`, because there is no
  `[paths]`.
- It blocks the product-owner's `Write .factory/specs/product/prd.md` as `state_unmounted`.
- With `[paths]` set, `tests-first` wants red evidence.

**`gate-guard`.** Its settings and plugin cases also meet `write-scopes` `outside_project`.

**`session-rules`.** `purity-advice` cases by agents outside a story meet `story_only`.

**Resolution.** Write the rule into each plan's section 7:
- A rule's own tests pass `entries=` naming its row and the rows the case is about.
- Full-registry runs are kept for 1.4 ordinary use and the case tables, and their fixtures satisfy every
  wave 1 gate. For an edit, that is `rule_projects.story_project` with `[paths]` and `red()`, or
  `_repo.make_project` for a mounted state directory.
- A block is asserted by the unit's own tag `<rule>/<code>`, never by "exactly one block line".
- What a row means with the others present is the job of the cross tests.

### WG1-rules-9 (major): the corpus interface of seam 1 is not fixed
*Plans: walls-read, walls-write, gate-guard, auto-allow, session-rules.*

All five rely on `TH/cases/ordinary-commands.toml` and the loader of `TH/test_ordinary_commands.py`:
`walls-read` T22, `gate-guard` b5, `auto-allow` `corpus`, `walls-write` N3, and `session-rules` 1.4. Seam 1
is being built now.

`wave-1/ORDER.md` section 3 gives neither the entry keys nor the loader's name. It also does not say how a
rule's plan "lists" an expected block. Only `walls-write` proposes a form: `[[corpus_block]]` in its own
case table. `walls-read` expects blocks too, for the holdout-evaluator and spike rows.

**Resolution.** Fix three things in seam 1's task:
- The entry keys: `name`, `command`, `where` (`root` or `worktree`), and `caller` (the payload's
  `agent_type`, `""` for main).
- One loader: `tests.hooks.test_ordinary_commands.corpus() -> list[dict]`.
- The exception form: `[[corpus_block]]` with `name`, `code` and `reason`, read from every
  `TH/cases/<rule>.toml`. `test_rule_tables.py` reads only `case`, so the key does not disturb it.

### WG1-rules-10 (major): the additive merge of `H/registry.py` corrupts rows added at the same place
*Plans: all five; the rule of `SHARED-FILES.md`.*

`H/registry.py` is on the additive list and is merged with `git merge-file --union`. The base rows begin
with `    RuleEntry(` and end with `    ),`. Five units of this wave add a row at the same anchor (after the
last row), and `session-rules` adds three.

Tried in a `mktemp -d` directory: two such rows added after the same row merge into one `RuleEntry` that
holds both bodies, `id` included. `compile()` then raised `SyntaxError: keyword argument repeated: id`.
The same two rows written with a unique first line (`RuleEntry(id="compaction",`) and a unique last line
(`summary="..."),`) merged whole and compiled.

**Resolution.** Add a row-format rule to `SHARED-FILES.md` and to each plan's section 2. A new row's first
line carries its id, and its closing `),` ends the line of its last field, so no two rows share a first or
last line. The same rule holds for `SELFTEST` rows. `lint-close` can keep it.

### WG1-rules-11 (major): recursive shell reads pass the read wall, and `auto-allow` would approve them
*Plans: walls-read, auto-allow; spec file `agents/holdout-evaluator.md`.*

The limit sentence `walls-read` writes for S1 says a recursive search passes and that "a wall holds only
for a caller with no general shell". But the shipped holdout-evaluator has a shell (`SHELL` in its tools;
"no `Grep` or `Glob`, so it cannot trawl the source tree"), and its row denies `source`, `tests`,
`harness` and more. So `grep -rn x .` from the root reads the product. `D5` already blocks every ancestor
search with `Grep` for a row that denies a product class; the same search by shell passes.

`auto-allow`'s `read` form approves `grep -r`, `rg`, `find` and `ls -R` "needing `read-walls`". So once
`secrets` exists (wave 2), such a trawl in a story or spike worktree is approved without a prompt,
resting on a rule that says it cannot judge it.

**Resolution.**
- `walls-read`, within the default of `ORDER.md` 9.6 ("a stricter answer tightens grammars"): for a row
  that denies a product class, judge a recursive reader like `Grep` from its root, as D5 does. That
  covers `grep` or `rg` with `-r` or `-R`, or `rg` without a file operand, `find`, `ls -R`, `du` and
  `tree`.
- `auto-allow`: the `read` form permits a recursive reader only for a row whose denied classes all lie
  under `.factory/`.

### WG1-rules-12 (major): `walls-write` changes `classes_of`, which `walls-read` consumes, with no promise or cross test
*Plans: walls-write, walls-read.*

`walls-write` 3.1 changes four results of `classes_of`: `.reference/**`, `/tmp`, the on-disk spelling,
and alias-spelled symlinks. It adds `forms_of`, which can raise `OSError` on a folding filesystem. So
`classes_of` can raise too, a changed failure case its "changed promises" do not list. `walls-read` is
planned against the base `classes_of`.

The effects on the read walls:
- **`.reference/**`.** These paths stop carrying product classes, so the holdout-evaluator and the
  scenario-reviewer may read a reference repository's source. Nobody decided this for reads.
- **`/tmp`.** It becomes readable to rows that deny `outside`.
- **Case variants.** On macOS, `Read .FACTORY/holdout/HS-001.md` passes `walls-read` at the base: it
  classes as `unclassified, project` (`walls-write` F2). The fix arrives only with `walls-write`, and no
  test in either unit holds it for reads.
- **`OSError`.** An `OSError` from `classes_of` must not become a pass in `walls-read`, whose plan says
  only `PolicyInvalid` leaves `check`.

**Resolution.**
- Add a promise `walls-write` → `walls-read` to section 6, with cross test
  `X/test_walls_write__walls_read.py` (a new line in `paths.txt`). It covers:
  - a case-variant `Read`, `Grep` and `Bash` `cat` blocked on a folding filesystem;
  - a `.reference/` read by the holdout-evaluator, with the decision stated in `rules/read-walls.md`;
  - `/tmp`;
  - an `OSError` that leaves `check` as `rule_error`.
- `walls-read`'s "outside" fixtures lie outside both temporary directories, as `walls-write` does with
  `/opt/...`.
- On a folding filesystem, D5's `.factory` text test is case-insensitive.

### WG1-rules-13 (major): `write-scopes` blocks the main session's platform writes outside the project
*Plan: walls-write; the user.*

As `rules/write-scopes.md` stands and the plan builds it, every file-tool write outside the project and
the temporary directories is `outside_project`, the main session's included. That covers Claude Code's
auto-memory under `~/.claude/projects/<slug>/memory/` and plan files under `~/.claude/plans/`, both
written with `Write` or `Edit`, in every factory project. It is on the path of ordinary use for this user,
who keeps memory there. `walls-write` raised it as an open question.

**Resolution.** Ask the user before the unit is cut. The default to offer: the main row's file-tool writes
outside the project pass, except into the plugin directory and Claude Code settings files, which
`gate-guard` judges. Agent rows stay blocked. The probe in `probes-7` confirms that these writes reach
`PreToolUse`.

### WG1-rules-14 (minor): two homes for the check-5 predicate
*Plans: walls-read, walls-write.*

`reads.stray_state_path` (`walls-read`) and check 5 of `write_scopes` (`walls-write`, "region `project`,
a `.factory` segment below the root") state the same fact in different words. Both rules use the code
`stray_state_path`.

**Resolution.** One home: `paths.stray_state_path(path, project) -> Path | None` in `H/paths.py`, which
`walls-write` owns, returning the correct path. `walls-read` imports it under the promise of
WG1-rules-12, held by the same cross test.

### WG1-rules-15 (minor): `U/test_policy.py` has three hunks and no owner
*Plans: walls-read, walls-write; catalogue.*

The hunks are `walls-read`'s new class `TestReadWalls`, `walls-write`'s tests inside `TestPathClasses`,
and `catalogue`'s new class `TestEveryKindRow`. The file is not additive. Two new classes at the end of
the file conflict at every sync.

**Resolution.** `walls-read` puts T1 to T3 in `TH/test_walls_read_policy.py`, importing the helpers of
`test_policy.py` (its glob covers the file). Or `paths.txt` names a distinct place for each hunk.

### WG1-rules-16 (minor): gaps in `paths.txt`
*Plans: all five.*

These lines are missing:
- `walls-read`: `V/scenario_text.py`.
- New cross tests: `X/test_gate_guard__auto_allow.py` and `X/test_walls_write__auto_allow.py`
  (`auto-allow`), and `X/test_walls_write__walls_read.py` and `X/test_gate_guard__walls_read.py`
  (`walls-read`, from WG1-rules-5 and -12).
- `session-rules`' cross test, replaced by WG1-rules-6.
- Seam 1's N1 hunks (WG1-rules-2) and `walls-write`'s fence hunk (WG1-rules-3).
- The spec files:
  - `rules/read-walls.md` (`walls-read`), `rules/write-scopes.md` (`walls-write`),
    `rules/gate-guard.md` (`gate-guard`), `rules/auto-allow.md` (`auto-allow`);
  - for `session-rules`: `rules/{compaction,lifecycle-log,purity-advice}.md`,
    `commands/{explain,rules,hooks-selftest}.md`, `topics/{rule-model,caller-identity,hook-failure,event-log}.md`
    and `tables/event-types.toml`.

`session-rules` edits `topics/rule-model.md` in this wave, so it can also take `walls-write`'s WW-4 (the
"Path classes" sentences) instead of `hook-core` in wave 2.

### WG1-rules-17 (minor): requests on `walls.toml`, and cross-group asks, that no plan takes
*Plans: walls-read, gate-guard; across groups: observe, registers-ideas.*

`walls-read` owns `walls.toml` in wave 1, but its plan does not take these requests:
- **`--help`.** `gate-guard` refuses `vsdd --help` and `vsdd -h` as `not_granted` for every caller,
  the main session included, until `[callers].read` has an entry for each. The resolution is to add
  `"--help"` and `"-h"` there, since they reveal nothing.
- **GG-2.** The closing note of `walls.toml` points `HUMAN_ONLY` at `vsdd/hooks/model.py`. It should
  point at `vsdd/rules/gate_guard.py`, and only the note should change: `test_policy.py` and
  `gate-guard` s4 still read the list from `tables/callers.toml`.

To route at the close:
- `observe` Q2: is `vsdd obs reset` person-only? The default is no, so `HUMAN_ONLY` is unchanged.
- `registers-ideas` RI-1: a `list research-input` entry in `[reveals]`, if `catalogue` adds the kind.
- `observe` retypes `agent.start` and `agent.stop`. It should import `model.EVENT_AGENT_START` and
  `EVENT_AGENT_STOP` from `session-rules` under a promise.

### WG1-rules-18 (minor): details of the `gate-guard` → `auto-allow` interface
*Plans: gate-guard, auto-allow.*

This need is in no row of section 6. Two details are wrong as written:
- **A `None` from `tool_call` crashes `auto-allow`.** `caller.is_vsdd_call` admits single-quoted words
  holding `$`, `*`, `?`, `[` or `~`. For those, `tool_call` returns `None`, and `auto-allow`'s
  `_groups` would call `decide_tool_call(None, ...)`. The result is `rule.error` on every such call,
  against its own "nothing else leaves `check`".
- **A quoted `$` anywhere hides a call.** `gate-guard` 3.2 makes the call unreadable for such a word
  anywhere among `words`. Its returned interface says "in subcommand position". Under the 3.2 reading,
  an implementer's `vsdd survey 'a$'` passes `not_granted` without a sound.

**Resolution.**
- Write the promise into section 6 with the 3.2 signatures.
- `None` from `tool_call` means no permit.
- Only the words up to the longest matching entry decide readability. `gate-guard` s5 and b6 test it.
- Cross test: `X/test_gate_guard__auto_allow.py`.

### WG1-rules-19 (minor): several homes for the plugin's root and name
*Plans: gate-guard, auto-allow, walls-read, walls-write.*

The plugin's root is found four ways:
- `dispatch._PLUGIN_ROOT`, private, at the base;
- a private root in `gate_guard`;
- a public `auto_allow.PLUGIN_ROOT`;
- `CLAUDE_PLUGIN_ROOT` only, through `classes_of`, in both wall rules.

The name is in two places: `gate_guard.PLUGIN_NAME`, and the literal `vsdd-factory:` prefix in
`auto-allow`.

**Resolution.** `gate_guard` holds both names, `PLUGIN_ROOT` and `PLUGIN_NAME`. `auto-allow` imports them
through its existing `importlib` seam, with a fallback to its own module location. The note for
`hook-core` (wave 2), filed with GG-5, is to move them into the core.

### WG1-rules-20 (minor): `auto-allow`'s git tables are a second git reader
*Plan: auto-allow; the rule of `SHARED-FILES.md`.*

`AA.GIT` and its reading of `git [-C <dir>] <sub>` read git commands. `SHARED-FILES.md` says "nobody
writes a second reader" before `rules-order`.

**Resolution.** Record in `SHARED-FILES.md` that an allow-list over `auto-allow`'s own token grammar is
not a reader of git's meaning, since `merge-guard` still judges every call. `rules-bash` then extends the
table as its plan says.

### WG1-rules-21 (minor): the shared latency budget
*Plans: all five.*

Four new rows run on every `Bash` call, `echo hi` included, and each imports its module. `Read`, `Grep`,
`Glob`, `Agent`, `Workflow`, `WebFetch`, `WebSearch` and the research and browser atoms start the runner
for the first time. `walls-write` lists each path component on macOS. `test_latency.py` (a 120 ms median)
runs only on the stack, and no plan budgets its own share.

**Resolution.**
- Each `Bash` rule returns before its heavy work when a cheap test of the text fails.
- `auto-allow` leaves the web and research atoms out of its row until `rules-secrets` (wave 2), since
  its `web` row cannot permit before then.
- The stack check reports the median.

### WG1-rules-22 (minor): the dispatch wall misses `Task`
*Plan: walls-read.*

The row names `Agent` only. `TOOL_ATOMS` and the design matcher (`tables/events.toml`) also carry `Task`.
A platform version that names the tool `Task` would skip the dispatch wall without a sound.

**Resolution.** Name both atoms in the row, with the same reading of `subagent_type`.

### WG1-rules-23 (minor): remedies that fail for some callers
*Plans: walls-read, gate-guard, session-rules.*

- **F1.** `walls-read`'s F1 for `runs` points every caller at `vsdd review show`. `[reveals]` gives that
  command `reviews`, so it is refused to the rows that deny `reviews`: the adversary, verifier,
  spike-runner, clerk and `other`. T20 runs it as the refused caller.
- **`More:`.** Every block ends `More: vsdd explain <id>`. `gate-guard` refuses `explain` to the
  holdout-evaluator, whose `vsdd` is `["env"]`.

**Resolution.** F1 gives the F2 text to rows that deny `reviews`. `emit.block_lines` (`session-rules`)
leaves the `More:` line out for a caller whose row does not grant `explain`, or `gate-guard` treats
`explain` as granted to every row.

### WG1-rules-24 (minor): spike runners cannot work between `walls-read` and `spike-bounds`
*Plan: walls-read.*

From `walls-read`'s landing until `spike-bounds` (wave 2), a dispatched spike runner may read only the
temporary directory and the plugin (D11). That excludes its own worktree, while W7 still lets every agent
start one.

**Resolution.** Record it in `wave-1/ORDER.md` as an accepted limit of wave 1, so that `registers-spikes`
and the first real run do not expect working spikes.

## Building order

All five can be built at the same time. Their owned files are disjoint. The shared files are:
- `H/registry.py`: additive rows, in the format of WG1-rules-10;
- `hooks.json`: generated;
- `U/test_policy.py`: hunks at distinct places, or WG1-rules-15;
- `walls.toml`: `walls-read`'s, which takes the rows the seam review gives.

Order still matters in three places:
- **Seam 1 first.** It must carry N1 (WG1-rules-2) and the corpus form (WG1-rules-9) before any of the
  five is cut from `widen/seam-1`.
- **Stack order.** `session-rules` goes lowest, as the provider of `Ctx.judges`, the main switch and the
  selftest table. `walls-write` and `gate-guard` come next, as providers to `walls-read` and
  `auto-allow`. Then `walls-read`, then `auto-allow`. Each cross test runs at the consumer's level with
  its providers below.
- **The selftest row route.** If the close keeps `session-rules` 3.6 instead of WG1-rules-6, the three
  gates' selftest rows can only be added once `session-rules` is on the stack, as a continuation of each
  gate unit.
