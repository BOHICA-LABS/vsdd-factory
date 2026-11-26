# Wave 1: review across the three planning groups

Opus reviewer, 2026-11-25. Read whole: the three group returns
(`rewrite/findings/results/widen-plan-wave1-{state,rules,tools}.json`, `result.integrated` and
`result.review`), `RESOLUTIONS-{state,rules,tools}.md`, `wave-1/ORDER.md`, `wave-1/paths.txt`,
`../SHARED-FILES.md`, `../ORDER.md` (sections 1 to 9), `rewrite/findings/triage/widen-wave1.json`,
`rewrite/spec/topics/platform-proven-5.md` (items 67 to 72). Read in part: the sections 3 to 6 of the
plans that the crossing entries cite (`gate-guard`, `session-rules`, `walls-read`, `walls-write`,
`catalogue`, `observe`, `preview`, `export`, `records-locks`, `registers-spikes`, `cycles`,
`init-detect`, `auto-allow`, `ci`). Code read at trunk `6d2ae47e`: `cli/dispatch.py`, `hooks/{main,
liveness,model,registry}.py`, `state/{locks,runs,artifacts,__init__}.py`, `policy/walls.toml`,
`hooks/hooks.json`, `tests/unit/test_policy.py`, `tests/hooks/runner_helpers.py`, `tools/check.py`
(`policy_tables_are_consistent`), `rewrite/spec/tables/{callers,event-types}.toml`,
`rewrite/spec/topics/hook-failure.md`, the ledger entries named below. Nothing was run but reads.

Paths are abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`.

## Verdict

The three groups fit together. No unit needs an interface that no plan provides, and no two plans
define the same command, table row or helper with different shapes. The dispatcher picks up every
new command with no edit, and none collides. Each new command's words are already in the right
`[callers]` group of `walls.toml` at the base (checked word by word, section 1). No new artifact kind
is added. So the `[reveals]` vocabulary and the two-sided one-entry-per-kind test still hold. That
test does not see `_outside` or `[[item]]`, and neither does `tools/check.py`.

**0 blockers, 4 majors, 15 minors.** The four majors:

- Seam 1's task carries neither group's needs (WC1-1).
- `obs up --adopt` contradicts gate-guard's six-entry list and has no owner in `tables/callers.toml` (WC1-2).
- The state units' hook tests run the full registry, and on the stack the wave's gates block them (WC1-3).
- A hook that runs past the platform's timeout fails open, and nothing logs it. That is item 71, and the rules group still counts it as covered (WC1-4).

Each needs only text written at the close. With those written, 14 units are built at once from
their bases. Only `walls-read` waits: it is After `session-rules`, `walls-write` and `gate-guard`.
`preview` is cut once probe round 8 has answered its skill-body question (section 6).

## 1. The interfaces that cross the groups

| Provider → consumer | Interface | Stated by the provider in the same words? | Cross test, form |
|---|---|---|---|
| `session-rules` → `observe` | `agent.start`, `agent.stop` through `Ctx.log`; `model.EVENT_AGENT_START`, `EVENT_AGENT_STOP` | Names: yes (3.1, section 4). Fields: `Ctx.log` adds `agent_type`, `agent_id` and the session (base `model.py` 414). Not stated by observe: no `agent.stop` while a `Block` stands (WC1-6) | `X/test_session_rules__observe.py`, Promise |
| `walls-write` → `preview` | file-tool writes in `tmp` pass | In other words (WC1-8) | `X/test_walls_write__preview.py`, Promise |
| `gate-guard` → `observe` | `"obs up --adopt"` in `HUMAN_ONLY` | No: six entries, and s4 breaks on a seventh (WC1-2) | none; `gate-guard` s7 on the stack, Row |
| seam 1 → rules and tools | N1; the corpus form; the tools' entries | Not in seam 1's task (WC1-1) | seam 1's `TH/test_ordinary_commands.py` |
| `walls-read` → `records-locks` | P3SEAM-24 part 3 | No taker (WC1-5) | none |
| `walls-read` → `catalogue` | `[reveals]` `"refs --include-walled"`, `"coverage --include-walled"` | At the base (`walls.toml` 278-281) and unchanged by `walls-read` | none needed |
| `walls-read`, `gate-guard` → `catalogue`'s `refs`, `coverage` | `--include-walled` and its abbreviations judged by `gate_guard.carries` | Yes. The dispatcher's `_Parser` takes abbreviations, and `carries` catches every prefix of three characters or more, `--i` included. `list` takes no flag (catalogue D8; walls-read D7) | `walls-read` T17 |
| `session-rules` → `records-locks`, `registers-spikes` | `TH/runner_helpers.run_hook`, read only | Yes: 3.7 changes `launch`, not `run_hook` | none needed |
| `init-detect` → `walls-write` | `vsdd.state.mount.detect(root)` | Base function; `init-detect` adds `is_state_mount` and keeps `__all__ = ["detect"]` and every existing line | none needed |
| `catalogue` → `observe`, `export`, `session-rules` | the dispatcher at the base: `cmd_<family>*.py` in `COMMAND_PACKAGES`, `Invocation`, `main(argv, environ=, stdin_tty=)` | Yes ("owned, no edit planned") | none needed |
| `catalogue` → all | `artifacts.next_id`; `kind_of` gives `None` for `_outside` | Yes. `kind_of` already gives `None` outside the artifact directories at the base (`artifacts.py` 304), so no caller meets a new value | none needed |
| `records-locks` → `session-rules` | `commits.flush(root, reason, *, run="")` | Unchanged: `records-locks` adds `push` and makes no call to it from `flush` in wave 1 | none needed |

**Commands and groups** (all are found by file name; none is registered twice; each word stands in
the group its spec's "Who may call it" names): `new`, `defer`, `retire` in `author`; `list`, `refs`,
`coverage`, `explain`, `rules` in `read`; `spike` in `spike`; `idea`, `report`, `discover` in
`pipeline`; `events`, `obs`, `export`, `render`, `hooks` in `operator`. `cycle close` and `init
--fresh` are in `HUMAN_ONLY` already, and each calls `inv.require_person` first (`cycles` 3.4, T15;
`init-detect` 2, `f:person`). `obs up --adopt` is the exception (WC1-2).

**Shared files across the groups:**

- `U/test_policy.py`: three hunks, from `catalogue`, `walls-read` and `walls-write` (WC1-10).
- `TH/cases/ordinary-commands.toml`: seam 1's, with entries asked by rules and tools (WC1-1).
- `SP/tables/callers.toml`: no owner (WC1-2).
- `P/hooks/hooks.json`: generated.

Every other file has one owner.

## 2. Findings

### WC1-1 (major) Seam 1's task carries none of what the rule and tool units need of it

Plans: `gate-guard`, `walls-read`, `walls-write`, `auto-allow`, `session-rules`, `observe`, `export`,
`preview`.

`wave-1/ORDER.md` 3 gives seam 1 items 0 to 2 only. The two groups need three further things of it.

- **The rules group: N1.** `gate-guard` section 4 lists the four files: `TH/test_caller.py`,
  `TH/fixture_cases/probe.toml` with `TH/payloads/PreToolUse/bash-vsdd.json`, and
  `TH/test_liveness.py`. They send `vsdd survey` and `vsdd gate --run` through the registered rules.
  Without N1, no rule unit's own check can be green.
- **The rules group: the corpus form.** The keys are `name`, `command`, `where`, `caller`. The
  loader is `tests.hooks.test_ordinary_commands.corpus() -> list[dict]`. An expected block is
  `[[corpus_block]]` (`name`, `code`, `reason`) in `TH/cases/<rule>.toml`. Without the loader, four
  plans' corpus tests have nothing to import.
- **The tools group: entries.** Nine are asked for, written "caller main, project root". Preview's
  three name `<plugin>`. The rules' form spells the main session `""`, has no placeholder for the
  plugin root, and has no rule for a person-only form. Observe O6 ("each `obs` command of 3.3")
  includes `up --adopt`, which `gate-guard` blocks once WC1-2 lands.

Resolution, for the close to write into `wave-1/ORDER.md` 3:

- **Item 3, N1.** Use `gate-guard` section 4's text word for word.
- **Item 4, the form.** As the rules group gives it, plus:
  - `caller = ""` for the main session;
  - `where = "root"` or `"worktree"`;
  - in `command`, the placeholders `{root}`, `{wt}`, `{plugin}` and `{tmp}`, which `corpus()`
    replaces;
  - no entry carries a form that is in `HUMAN_ONLY`.
- **Item 5, the entries.** `observe` O1, O2 and O6 without `--adopt`; `export` W1, W4 and W6;
  preview's three `node "{plugin}/skills/preview/app/preview.mjs" start|stop|status ...` lines. All
  have caller `""` and `where = "root"`.

In `paths.txt`, add `seam-1 hunk` lines for the four N1 files. The `test_liveness.py` line is a hunk
in a file `session-rules` owns, and `session-rules` builds on seam 1's version of it.

### WC1-2 (major) `obs up --adopt`: the person-only list and its spec table disagree with observe

Plans: `observe`, `gate-guard`.

The two plans disagree:

- `observe` D13 calls `inv.require_person("obs up --adopt")` and says "the close lists it in
  `gate-guard`'s `HUMAN_ONLY`".
- `gate-guard` 3.2 fixes `HUMAN_ONLY` at "six entries". Its s4 ties the tuple to
  `SP/tables/callers.toml`, and the break s4 names is "A seventh entry".

The spec table cannot be changed in time:

- `callers.toml` is implemented by C2. Neither C2 unit of the wave (`catalogue`, `walls-read`) plans
  an edit to it.
- `walls-read` is After `gate-guard`, so it cannot land the line before s4 runs.
- `U/test_policy.py` (line 30) and `tools/check.py` (line 1244) read the same table. Both only
  assert that no `[callers]` group holds a person-only entry. `"obs up --adopt"` is in no group, so
  both stay green with the seventh line.

Resolution:

1. The spec pass (section 8) adds `"obs up --adopt"` to `HUMAN_ONLY` in `tables/callers.toml`, with
   GG-2's pointer sentence, before `gate-guard` is cut.
2. `gate-guard` 3.2 reads "seven entries". The break of s4 becomes "an entry the table lacks".
3. `wave-1/ORDER.md` 6 gains the Row: `observe` ← `gate-guard`, `"obs up --adopt"` in
   `GG.HUMAN_ONLY`.
4. On the stack, s7 then holds `observe` D13. s7 runs in a mounted project, because `decide` needs
   one, so `cycle close` passes its `needs` there too.

### WC1-3 (major) The state units' tests through the hook runner meet the wave's gates on the stack

Plans: `registers-spikes`, `records-locks`, `observe`, `preview`.

WG1-rules-8 says a rule test passes `entries=` naming the rows it is about, and N1 fixes the base's
tests. Both were given to the rules group only. `run_hook(..., entries=None)` runs the full registry.
Two state tests are affected:

- **`registers-spikes` `seam::hook_marker`** feeds a `vsdd-factory:spike-runner` Bash `vsdd spike
  ...` call through the runner and expects the marker. The runner writes the marker only when no
  `Block` stands (`main.py` 161).
  - `walls-read` R1 reads every word of the segment as a path, joined to `where`.
  - Its spike row lets a spike runner read only `tmp` and the plugin (`spike_walls_unbuilt`,
    WG1-rules-24).
  - A project under `tmp_path` is region `project` before `tmp` (`walls-write` 3.1, `REGIONS`).
  - So on a stack holding `walls-read` the call is blocked and the test is red.
- **`records-locks` `child::hook_refresh`** (row 5: a subagent's `vsdd ... --run <child>`) is at the
  same risk wherever its words are not granted to its caller. Its refresh still runs after a block
  (`_liveness` runs after the rules, `main.py` 168), but any exit-code assertion fails.

The cross tests of other groups meet the same gates. `observe` T13 sends a `SubagentStop`. For an
agent whose row does not deny `holdout`, `walls-read` D10 checks its final message and, finding
none, blocks. Then no `agent.stop` is logged.

Resolution:

- `seam::hook_marker` and `child::hook_refresh` pass `entries=()`. The marker and the liveness duty
  are the core's and run with no row.
- `observe` T13 uses a `vsdd-factory:implementer` payload with `last_assistant_message` set.
- `preview` test 29 stays as planned: it passes every wave 1 gate (checked against the four plans).
- `wave-1/ORDER.md` gains one rule for every unit: "A test of a unit that is not a rule unit, or of a
  rule unit's neighbour, which goes through the hook runner passes `entries=()` unless a rule is what
  it tests; a cross test names a caller every wave 1 gate passes."

### WC1-4 (major) A hook past the platform's timeout fails open, and the wave counts it as covered

Plans: `session-rules`, `walls-read`, `walls-write`, `gate-guard`; `RESOLUTIONS-rules.md`.

**What item 71 proves.** A `PreToolUse` hook past its timeout is cancelled and the tool call runs.
Item 71 does not show a plugin's `hooks.json` hook, nor one declared with `onFailure`.

**What the wave still assumes.**

- `RESOLUTIONS-rules.md` WG1-rules-7 still reads "`P3OPS-18`'s recorded resolution is the 4 s
  deadline (built)". The ledger's outcome for `P3OPS-18` after round 7 says the opposite: "The
  watchdog of the finding's resolution is therefore needed: B8 records the fact, B2 builds the
  watchdog".
- `topics/hook-failure.md` (`session-rules` edits it this wave) states "Claude Code's own timeout
  passes ... Blocked by `onFailure: "block"`". That is unproven for a plugin hook.

**Why the wave makes it worse.** The `PreToolUse` wire has a 10 s timeout. Wave 1 puts `Read`,
`Grep`, `Glob`, `Agent`, `Task`, the browser atom and `Workflow` on it, so many more calls go through
the launcher. A launcher start of over 10 s under load (the `ci` plan could not run the suite at a
load average of 480) lets the call through unjudged. Nothing logs it, because the runner never
finishes. That is a silent pass of every fail-closed gate of the wave: `read-walls`, `write-scopes`,
`gate-guard`.

Resolution:

- Probe P8-2 (section 6) settles it.
- On a yes, the spec row stands and `P3OPS-18` closes without a watchdog.
- On a no:
  - B2's watchdog (`lint`, wave 2) is due before the stack lands. The close can give it to
    `session-rules`, which owns the hook core in this wave.
  - `session-rules`' edit of `topics/hook-failure.md` states the limit until then: "A hook process
    that outlives Claude Code's timeout is cancelled and the call runs; nothing is logged".
- Either way, the close corrects WG1-rules-7's sentence about `P3OPS-18`.

### WC1-5 (minor) `P3SEAM-24` part 3 has no taker

Plans: `records-locks`, `walls-read`.

The two plans each leave it to the other:

- `records-locks` section 6 gives part 3 to `walls-read`: a `Read` or `Grep` in the run's story
  worktree, from a second session with an agent id, refreshes the lock.
- `walls-read` section 6 says only that its row wires the tools.

The code needs nothing new. At the base the refresh runs on every `PreToolUse` the runner receives
(`main._liveness`, after the rules). The story comes from `Ctx.where`, the target's directory. So
only the test is missing.

Resolution:

- `walls-read` adds one case to `TH/test_walls_read_rule.py`: a `Read` of a file in the locked run's
  story worktree, with another `session_id` and an `agent_id`, moves the entry's `seen`.
- `walls-read`'s claimed findings gain "P3SEAM-24 (part 3)".
- The triage records the split: parts 1 and 2 are `records-locks`', part 3 is `walls-read`'s.

### WC1-6 (minor) Observe's promise from `session-rules` leaves out the blocked stop

Plans: `observe`, `session-rules`.

`session-rules` 3.1 writes nothing at a stop while `ctx.blocked` holds: no `agent.stop`, no product
stopped (`tl::test_refused_stop`). The promise observe returned does not say so, and `events
durations` pairs starts with stops.

Resolution: the promise in `wave-1/ORDER.md` 6 adds, in `session-rules`' words: "at a
`SubagentStop` that a gate blocks, no `agent.stop` is written; the agent's next stop writes it".
`observe` D4 notes that a row's stop is the last `agent.stop`.

### WC1-7 (minor) Observe's event-type scan binds every unit of the wave, and only the tools group knows it

Plans: `observe`, `session-rules`, every unit that emits an event.

`observe` T14 scans `P/py/vsdd/**/*.py` with `ast`. Every first argument of a call to an attribute
named `log` must be a string literal or a module-level name. "Anything else fails the test with file
and line." Two forms would fail it:

- `ctx.log(model.EVENT_AGENT_START, ...)` in `session-rules`' new rules;
- a `math.log(x)` anywhere in the wave.

So on a stack with `observe` above them, other units' code breaks T14. The rule is written only in
`RESOLUTIONS-tools.md` item 7, "for every wave's planners".

Resolution:

- `wave-1/ORDER.md` states it as a rule for every builder of the wave.
- `session-rules` imports the `EVENT_*` names by name, as the base's `main.py` does.
- T14 also resolves `module.NAME` to a module-level constant. It counts only a call whose receiver
  is a `Ctx`, an `EventLog(...)` or a wrapper it has found.

### WC1-8 (minor) Preview's `tmp` promise is not in `walls-write`'s words

Plans: `preview`, `walls-write`.

The two texts differ:

- `preview` N3: "no caller's file-tool write in `tmp` is blocked".
- `walls-write` 3.2: a form passes at once in region `tmp` only after `no_target`,
  `stray_state_path`, `shell_state_write`, `state_unmounted` and `class_*_only`. A region is the
  first of `state, project, plugin, tmp, outside`, so a temporary path inside the project or the
  plugin is not `tmp`.

Resolution: the promise in `wave-1/ORDER.md` 6 reads: "a file-tool write each of whose forms lies in
region `tmp` (the resolved `gettempdir()` or the resolved `/tmp`, not inside the project or the
plugin directory) and has no `.factory` component passes for every caller". `preview` D3's
`screen_dir` meets it, and test 29 holds it.

### WC1-9 (minor) Two event-directory functions and two readers of the log across days

Plans: `session-rules`, `observe`.

The directory has two functions:

- `session-rules` makes `H/main.events_dir_of(environ, root)` public. It honours `VSDD_EVENTS_DIR`,
  and `vsdd explain` uses it.
- `observe` uses `V/events.events_dir_for(root)`, which does not.

The log across days has two readers: `observe`'s `OV.log.days`/`read`, and `explain`, which walks the
log newest first in its own loop.

`OBS-2` (H1, wave 2) also proposes "a public `events_dir_of(environ, root)`" in `V/events.py`. That
would be a second public home under the same name.

Resolution: no change in wave 1, because the variable is a test override that no tool call can set.
`OBS-2`'s text says that H1 moves `session-rules`' `main.events_dir_of` into `V/events.py`, keeping
its name and signature, and that `explain` then reads through `OV.log`.

### WC1-10 (minor) `U/test_policy.py`: three hunks from two groups, one with no stated place

Plans: `catalogue`, `walls-read`, `walls-write`.

The file is in neither `additive-files.txt` nor the hands of one owner. `catalogue` adds the class
`TestEveryKindRow` and names no place for it. `walls-write` adds three tests at the end of
`TestPathClasses` (line 438). `walls-read` changes one line of the pinned `read` list. A class placed
right after `TestPathClasses` would conflict with `walls-write`'s insertion.

The content holds: no new kind, so `test_one_reveal_entry_per_artifact_kind` (two-sided:
`listkeys == kinds`) stays green. `_outside` and `[[item]]` are not tables, so the kind sets of this
file and of `check.py` do not see them.

Resolution: `wave-1/ORDER.md` names the places.

- `catalogue`'s class goes at the end of the file.
- `walls-write`'s three tests go after `test_product_classes_come_from_the_project_configuration`.
- `walls-read`'s change is the one list.

### WC1-11 (minor) CI-F2's list of tests that read `rewrite/spec` misses the rules group's new ones

Plans: `ci`, `gate-guard`, `session-rules`, `auto-allow`.

`ci`'s CI-F2 names the base's tests and `observe`'s two. Three tests of the rules group also read the
spec:

- `gate-guard` s4 reads `tables/callers.toml`;
- `session-rules` `tk::test_tables_agree` reads `tables/rules.toml` and `tables/event-types.toml`;
- `auto-allow` `inputs::test_ties` reads `tables/command-families.toml` and `tables/rules.toml`.

All break after cutover step X3 in the same way.

Resolution: CI-F2 names them. The reviewer checks every wave 1 test file for `rewrite/spec`.

### WC1-12 (minor) Read commands whose output names files of a denied class pass `read-walls`

Plans: `catalogue`, `walls-read`.

`catalogue` 3.3 prints `path`, `title` and `status` of every target, and `path` and `via` of every
link, for `refs` and `coverage` without the flag. It leaves out only the classes their `[reveals]`
entry names: `holdout`, `reviews`. Plain `refs`, `coverage` and `path` have no `[reveals]` entry, so
`walls-read` D7 reads them as revealing nothing. The code-reviewer denies `stories`, the three `spec-*`
classes and more, yet `vsdd refs BC-...` shows it story paths and contract titles. `catalogue`
finding (c) records the `path` case for H3, and no unit takes it.

`walls-read`'s own S1 finding ("`[reveals]` has no entry for `list <kind> --include-walled`") is
answered by `catalogue` D8: `list` takes no such flag, and `list.md` loses it.

Resolution:

- `walls-read` takes (c) and withdraws its S1 finding.
- Its 5.4 limit sentence for `rules/read-walls.md` gains: "`refs`, `coverage` and `path` print the
  paths and titles of files in the caller's denied classes other than `holdout` and `reviews`". The
  stricter answer is three `[reveals]` rows, which would deny the code-reviewer those commands.

### WC1-13 (minor) `vsdd new` and the main session's wall: a question dropped between the groups

Plans: `catalogue`, `session-rules`, `walls-write`.

The two groups' rules disagree:

- `catalogue` D5 lets the main session stamp a skeleton of any kind. That includes `contract`,
  `subsystem` and `screen`, in `spec-product`, `spec-arch` and `spec-ux`.
- `session-rules` 3.5 gives the main row those classes only when the wall is off, and `walls-write`
  blocks main's `Write` there while it is on.

The question is in `catalogue`'s plan, but neither in the state return's `open_questions` nor in
`RESOLUTIONS-state.md` 5.

Resolution: on the list "For the user" (section 7), with D5 as the default and `catalogue` as the
unit.

### WC1-14 (minor) Findings the triage file does not hold

Plans: `auto-allow`, `walls-write`, `session-rules`, `records-locks`.

- **`D36-15` (H6).** `auto-allow` claims it ("reported in parts"). `widen-wave1.json` gives it to no
  unit. Round 7's inline scripts named after the requested workflow confirm its rule.
- **`D36-19` (H3).** It needs one fix line for a `workflows/scripts/*.js` target under a session
  directory. `walls-write` keeps `_outside_fix` for it and already blocks the path (b13), but takes
  no finding.
- **`PR7-3` (open, major; packages B8, H9, P4, S2b).** The run that survives `/clear` (item 68). At
  the base, `SessionEnd` with `reason: clear` releases the session's entries and ends their runs
  (`liveness._release`, `locks.lock_release` 395). The surviving run's next step result is then
  refused `run_not_live` (`steps.py` 129), loudly but with no word of the clear. H9 and S2b are
  `session-rules`' and `records-locks`' packages this wave, and no plan names it.
- **`S4B-delivery-1` (WG1-state-14).** It has no owner.

Resolution, in the triage:

- `D36-15` goes to `auto-allow`.
- `D36-19` goes to `walls-write` (one case: main's `Edit` of such a path is blocked with that line).
- `PR7-3`: on the list "For the user", with today's behaviour as the default. Wave 2 builds the
  answer: the lock half in `status` (H9, S2b; a named hunk in `H/liveness.py`), the verdict half in
  `origin-verdict` (P4, wave 3).
- `S4B-delivery-1` goes to `verdicts-rest` (wave 2), which owns `S/gate_evidence.py`.

### WC1-15 (minor) The "Test files" rule binds the state group only

Plans: `session-rules` and every unit whose tests flush or validate.

`RESOLUTIONS-state.md` 4 requires every artifact file that a state unit's test writes to be valid
under `catalogue`'s registry, because the stack runs every test under it. The same holds for any unit
of the wave, for example `session-rules`' `tc::test_flush_commits`, which flushes a pending state.

Resolution: `wave-1/ORDER.md` makes it a rule for the wave.

### WC1-16 (minor) Three homes of "the temporary directory"

Plans: `walls-write`, `export`, `preview`.

`walls-write` D6 (private in `H/paths.py`), `export` D5 (its own copy, with XF6 asking `hook-core`
for a public `tmp_roots()`) and `preview` `lib/paths.mjs` (`os.tmpdir()`) each define it. They agree
only while the hook, the CLI and the Node server see one `TMPDIR`. Under the Bash sandbox that is
open: probe P8-8 asks it.

Resolution: no change in wave 1. XF6 names all three, and test 29 stays the tie for the screen
directory.

### WC1-17 (minor) Corrections the round-7 items make to the plans

Plans: `walls-read`, `preview`, `session-rules`, `gate-guard`, `auto-allow`, `walls-write`.

- **`walls-read`**, section 8, probe question 2 (P3COV-09). It is answered in part: `SubagentStop`
  carried `last_assistant_message` for an Agent-tool dispatch ("Agent bodies and a forked skill";
  seen in one session). D10 already reads it first and falls back to the transcript, so the question
  becomes the count only (P8-4).
- **`preview`** Q1. It is narrowed: `${CLAUDE_PLUGIN_ROOT}` is substituted in an agent body. A skill
  body is still unprobed, and so is `${CLAUDE_PLUGIN_DATA}` (P8-1).
- **`session-rules`.** Item 68 says `SessionEnd` fires with `reason: clear` while a workflow runs on.
  Its spec edits of `topics/event-log.md` and `topics/hook-failure.md` say nothing of it. The plan
  names `PR7-3` as open, with today's behaviour (WC1-14).
- **`gate-guard`** D7 and 5.4 row 7.
  - Item 70: the platform itself refuses a step's file-tool `Write` into the plugin folder
    (`safetyCheck`). So `plugin_write` is a second layer for file tools and the only one for Bash.
  - Item 67: `${CLAUDE_PLUGIN_ROOT}` names the folder the hooks ran from, which is what
    `PLUGIN_ROOT` (`Path(__file__)`) gives. `auto-allow`'s use of it stands.
- **`walls-write`.** Item 70: a step's `Write` outside the project is admitted by the platform, so
  `outside_project` is the only wall there. D11's question about the memory and plan files stays open
  (P8-5).
- **`RESOLUTIONS-rules.md` WG1-rules-7.** The `P3OPS-18` sentence (WC1-4).

### WC1-18 (minor) `artifact_locked` answers "not locked" for a path it cannot place

Plans: `records-locks` (provider to `artifacts-rule`, wave 2).

`records-locks` 5.4 surface 2: "the path relative to the resolved root, then `kind_of`; else
`False`". A gate that consumes the predicate would allow an edit whose path the predicate could not
place, for example one through a symlink that does not resolve.

Resolution: the promise to `artifacts-rule`, in `../ORDER.md` 6 for wave 2, states it. `artifacts-rule`
classifies the path itself first and refuses what it cannot place, or the predicate raises on such a
path. No change in wave 1: nothing calls it as a gate here.

### WC1-19 (minor) The state group's stack order does not run `records-locks`' cross test at its own level

Plans: `records-locks`, `init-detect`.

`RESOLUTIONS-state.md` 5 lists "`records-locks`, `catalogue`, `init-detect`" as one level. But
`X/test_init_detect__records_locks.py` has `records-locks` as its consumer, and a cross test first
runs when the consumer is stacked above the provider.

Resolution: `init-detect` goes below `records-locks` (section 9).

## 3. Findings claimed against the triage

`widen-wave1.json` exists, so it is the reference. Each unit's `findings_claimed` matches its rows,
with these exceptions:

| Finding | Triage | Claimed by | Note |
|---|---|---|---|
| `D36-15` | no unit | `auto-allow` | WC1-14: add the row |
| `SL1-29` | `walls-write` | `walls-write`, part 1 | The remainder is E1's; `left-for-builder` |
| `P3SEAM-24` | `records-locks` | `records-locks`, parts 1 and 2 | Part 3 has no taker (WC1-5) |
| `D36-19`, `PR7-3`, `S4B-delivery-1` | no unit | nobody | WC1-14 |
| `P3COV-09`, `P3OPS-18`, `P3OPS-20`, `D33-20`, `PR4C-15`, `PR4C-17`, `PR4-3`, `S5P-N12` | `probes-7` | no plan | Round 7 ran. The remainders are P8-4, WC1-4 (the B2 watchdog), `PR7-3`, the E2 driver check and the E2 demo probe |

No finding is claimed by two plans. `registers-ideas`, `gate-guard`, `export` and `preview` take none,
as the triage has it. `D36-5` and `D36-16` (P1) are claimed by no wave 1 plan, and none touches what
they concern: they stay with `origin-manifest` (wave 2).

## 4. Failures that would be silent

Two are findings: WC1-4 (a hook past the platform's timeout) and, in part, WC1-12 (names and titles
past a wall). WC1-18 is the same class, handed to wave 2.

Each of the following passes without a measurement. Each is stated in its plan and asked of the user
or written as a limit, so none is new:

- `read-walls`' stop check passes at a deadline or a crash before `check` (WG1-rules-7, section 7
  item 8).
- `gate-guard` and `write-scopes` on Bash pass what they cannot read (`../ORDER.md` 9.6).
- `auto-allow` is not built at `Ctx.judges`' absence: a crash there gives no permit, so it fails
  safe.

Checked and loud, not silent:

- `refs` and `coverage` with an unreadable file: `ok` false, exit 1.
- `catalogue`'s late imports of `records-locks`: an `ImportError` is a refused command.
- `cycles`' `not_built` refusals.
- `gate-guard` s7. It asserts the person-only message, not just the exit code. Its fixture is
  mounted because `decide` needs it, so a `needs` refusal cannot pass for the person check.

## 5. Probes settled by round 7

- **Item 67.** The plugin root of a local-marketplace install is the source folder. The hooks and
  `${CLAUDE_PLUGIN_ROOT}` agree: `gate-guard`'s `PLUGIN_ROOT` stands.
- **Item 68.** `/clear` keeps the workflow running under a new session: `PR7-3` (WC1-14). A SIGTERM
  leaves no record.
- **Item 70.** The platform admits a step's `Write` outside the project and refuses one into the
  plugin folder (WC1-17).
- **Item 71.** A settings hook past its timeout fails open (WC1-4; P8-2 for the plugin case).
- **Agent bodies.** Substituted; `last_assistant_message` was seen at `SubagentStop` (P3COV-09 in
  part).
- **The inline script.** Passed unprompted with `meta.name` set to the requested workflow, which
  confirms `D36-15`'s Workflow row in `auto-allow`.
- **A hook's detached child** outlives the session (`D33-20`'s probe half).

## 6. For `RESOLUTIONS.md`: Probes owed before a unit is cut (round 8)

The Linux legs are recorded as open, and no unit waits for them.

| # | Probe | Unit that waits | A yes | A no |
|---|---|---|---|---|
| P8-1 | Are `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` substituted in a plugin skill's body (a typed skill of a scratch plugin; the expanded text read from the transcript)? | `preview` (cut after the answer) | Built as planned | A plan change: the close names how `SKILL.md` reaches the plugin and the data directory before `preview` is cut |
| P8-2 | A `PreToolUse` hook in a plugin's `hooks.json` with `onFailure: "block"` whose command sleeps past its `timeout`: is the call refused? | None at the cut; due before the stack lands. Affects `read-walls`, `write-scopes`, `gate-guard`, and `session-rules` (`topics/hook-failure.md`) | The spec row stands; `P3OPS-18` closes without a watchdog | The watchdog of `P3OPS-18` is built before the stack lands; the limit is written meanwhile (WC1-4) |
| P8-3 | Does the platform's `Glob`, run from a directory above `.factory/` that `.git/info/exclude` lists, list the state directory's files? (Item 14 covers `Grep` only; item 44 covers a pattern that names `.factory`.) | `walls-read`, cut last in any case | One branch in D5 and D6: such a `Glob` is `ancestor_search` for a row with a state denial | As planned |
| P8-4 | Over 20 or more `SubagentStop`s of Agent-tool dispatches, including a reply that ends after a tool call: is `last_assistant_message` always present? | None (D10 falls back to the transcript) | The fallback is rarely used | Kept as built; when both sources are empty, the stop is refused `final_message_unreadable` and the agent replies again |
| P8-5 | Do Claude Code's auto-memory and plan-mode writes reach `PreToolUse` as `Write`/`Edit` calls, and under which paths? | None (`walls-write` D11 default) | D11 stays | `_platform_path` is removed: the outside-project hole is narrower |
| P8-6 | Which settings files the tested version reads (project `settings.json` and `settings.local.json`, user, `$CLAUDE_CONFIG_DIR`, managed), and whether `disableAllHooks`, `enabledPlugins` set to false or absent, and `env` `VSDD_*` take effect | None (`gate-guard` D6 default) | D6 as planned | D6's file list or keys change, in one function |
| P8-7 | In the default mode, is a hook's `permissionDecision: allow` honoured for `Edit`, `Write`, a `Read` outside the project, `WebFetch`, an MCP tool, and a Bash call of parts joined by `&&` and `\|`? | None (`auto-allow`) | Rows as planned | The rows that cannot work are dropped and the limit is written in `rules/auto-allow.md` |
| P8-8 | With the Bash sandbox on: may a Bash call listen on loopback, leave a detached child alive, and write the plugin's data directory? Is its `TMPDIR` the hook runner's? Do `npx` with the npm cache and the two browser caches work? | None (`preview`, `export`: built for sessions with the sandbox off) | `doctor` (T1, wave 2) gets `sandbox-needs` rows | The limit "sandbox off" stays |
| P8-9 | The payload `cwd` of a workflow step that passes `isolation: 'worktree'` itself (items 11, 15) | None (`registers-spikes`) | A step-asked spike records its worktree | D15 records `""`, which is stricter |
| P8-10 | Does a clerk step relay a `vsdd idea register` command of tens of KB intact? | None (`registers-ideas`) | As planned | `wf-spike-discover` (wave 3) sends batches |
| P8-11 | Platform items 12 and 16: `PreCompact` inside a step; git in the state worktree within the limit at a real compaction | None (`session-rules`) | As planned | The fallbacks in `platform.md` |
| P8-12 | The ported stack live beside the legacy volumes, with every `factory-*` panel returning rows (`observe` Q1) | None at the cut; after the build, before landing | As planned | A fix round in `observe` |
| P8-13 | Is Claude Code 2.1.331 installable with the pinned command, and does its `plugin validate --strict --json` carry `provides.agents`, `.skills`, `.workflows`? One full suite on 3.11 and on 3.15 with no global git configuration | None (`ci`) | The validate floor leg runs | The floor leg exits 2 by design; the comparison needs another source |
| P8-14 | Item 24 on Linux (`export` Q2); the Linux legs of any item | None: recorded as open, waiting for a Linux machine | - | - |

## 7. For `RESOLUTIONS.md`: For the user

Every unit is built on its default; none waits. Settled and not listed: `vsdd obs reset` is not
restricted to a person.

| # | Question | Default built | Unit |
|---|---|---|---|
| 1 | May `vsdd cycle close` close a cycle that was never released (one whose brief or spec decision was settled `drop`)? | No (exit 1) | `cycles` |
| 2 | Is a `[paths]` value that detection filled "unset" for an approved toolchain? (WG1-state-24) | No | `cycles` (cited by `init-detect` D2) |
| 3 | Is a child run (a run under its parent's lock entry) wanted in 1.0, and who calls it first? | Built in the store only; nothing calls it | `records-locks` |
| 4 | Who detects `[release]`, and for which keys? | Not detected | `init-detect` (D10) |
| 5 | May `vsdd new` stamp a skeleton into a class its caller may not `Write`, for example the main session with the wall on into `spec-*`? (WC1-13) | Yes: any kind (D5) | `catalogue` |
| 6 | What may the main session write outside the project? (WG1-rules-13) | Claude Code's memory (`<config>/projects/<name>/memory/`) and plan (`<config>/plans/`) files only | `walls-write` (D11) |
| 7 | Until `rules-order` builds `@<method>`, devops cannot create source or test files in a repo-setup chore story (`method_grant_unread`). Acceptable? | Yes | `walls-write` |
| 8 | The stop check: is a quote 8 consecutive words of a holdout file, so that a paraphrase passes? Is a stop whose check crashes or times out refused, or only logged? | 8 words; only logged | `walls-read` |
| 9 | Does `../ORDER.md` 9.6's default for shell-text rules also hold for `gate-guard`'s Bash checks? | Yes | `gate-guard` |
| 10 | Should `auto-allow` approve any Bash call of a spike runner inside its own worktree? | Not built | `auto-allow` |
| 11 | Should core also approve `commands.lint` and `commands.format_check`? | No (they are extended) | `auto-allow` |
| 12 | `vsdd obs up --port <service>=<n>`, so that a session can move a busy port? | No option | `observe` |
| 13 | May the main session add a derived render to `.factory/specs/*/assets/` after the specification is approved? | No | `export` |
| 14 | Engines are never downloaded by a command: the person runs a printed set-up command once (about 220 MB for PDF, about 700 MB for Mermaid). | As planned | `export` |
| 15 | A root `.github/workflows/next.yml` now? It spends Actions minutes on every push. | Not added (outside `next/`) | none (the orchestrating session) |
| 16 | At cutover X4: eight required check names, or one aggregate job? | Eight | `ci` |
| 17 | A cool-down period for rejected ideas? | None: rejected and deferred are permanent | `registers-ideas` |
| 18 | A workflow that survives `/clear` (`PR7-3`): keep its lock and launch entries across the clear, or refuse it at its next step with a message that names the clear? | As built: the lock is released at every `SessionEnd`, and the next step result is refused `run_not_live` | `session-rules` (no code in wave 1); built in wave 2 |

## 8. For `RESOLUTIONS.md`: The spec pass

These are files no package implements, or no unit of this wave can reach in time. All land in one
round before the units are cut.

1. **`conventions.md`, Identifiers** (`RESOLUTIONS-state.md` 5; `catalogue` (f); `cycles` AU-S2-04
   part 2), word for word: "`NNN` is three digits at least: a sequence grows a fourth digit past 999
   and is never full, except where the pattern caps it: the contract number in its group, the story
   number in its epic, `SS-NN`, `CAP-NNN`, `SCR-NNN`."
2. **`tables/callers.toml`.** C2's file, but neither C2 unit can land it before `gate-guard` (WC1-2).
   - `HUMAN_ONLY = ["decide", "config set", "cycle close", "lock release --force", "init --fresh",
     "import", "obs up --adopt"]`.
   - The comment's pointer becomes GG-2's words: "constants of the tool's code: `HUMAN_ONLY` in
     `vsdd/rules/gate_guard.py`, `GOVERNED` in `vsdd/rules/merge_guard.py`".
3. **`topics/state-api.md`** (`records-locks` D2): `guidance_locked(project)` is
   `spec_locked(project)` and an open cycle. The approval clause of the present text goes.
4. **`topics/spec-lock.md`** (`records-locks` D1, D8; WG1-state-18): `spec_locked` takes no path;
   an amendment run counts only while its lock entry, or its parent's, is not stale.
5. **`retired.toml`, `decisions.md`** (`AU-P2-11` parts 2 and 3; `AU-S2-15`): stop retiring
   `BLUEPRINT.md#11.2`; record its three open offers once in `decisions.md`.
6. **`topics/artifact-rules.md`** (`catalogue` 3.1 and D6). It is under no package's Implements, yet
   `catalogue` lists it among its own spec files. It takes the cell grammar of 3.1 and, for a row
   with a `template`: "a line of the frontmatter block over 200 characters, or starting with a space
   or `-`, is `frontmatter_invalid`". Otherwise the close gives the file to `catalogue`.
7. **`platform.md` item 24** (`export` XF3): proven on macOS (`npx` runs the PDF and Mermaid
   engines); Linux open.

The texts in items 3 and 4 are the plans' decisions, not yet worded. The close writes their
sentences from D1, D2 and D8.

## 9. What can be built at once, and in what order

**First.** Seam 1, with WC1-1's items 3 to 5, before any rule unit is cut. The spec pass (section 8)
also comes before the cuts, item 2 at least before `gate-guard` is cut. Probe P8-1 must answer before
`preview` is cut.

**Built at the same time.** Fourteen units, each from its base.

- From the trunk: `records-locks`, `cycles`, `catalogue`, `init-detect`, `registers-spikes`,
  `registers-ideas`, `observe`, `export`, `preview` (after P8-1) and `ci`.
- From `widen/seam-1`: `session-rules`, `walls-write`, `gate-guard` and `auto-allow`.

None calls code another of them must first write. Each need between them is a Promise with a cross
test, or a Row.

**In order.** `walls-read` comes After `session-rules`, `walls-write` and `gate-guard`. It is cut from
the stack's top once all three are on it (`RESOLUTIONS-rules.md`; the close writes the row into
`../ORDER.md` 6).

**Stack order**, so that each cross test first runs at its consumer's level:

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

The constraints behind it:

- `init-detect` < `records-locks` < `catalogue` < `registers-spikes` < `cycles`, and `catalogue` <
  `registers-ideas`;
- `session-rules` < `walls-write`, `gate-guard` < `walls-read` < `auto-allow`;
- `session-rules` < `observe`; `walls-write`, `export` < `preview`.

`ci` may stand anywhere above seam 1. With WC1-3's rule written, putting the state units below the
rule units changes nothing in their checks. A red state test after a rule unit lands is then that
rule unit's to report.

## 10. For wave 2's triage

- `S4B-delivery-1` goes to `verdicts-rest`.
- `PR7-3`: the lock half to `status` (a named hunk in `H/liveness.py`); the verdict half to
  `origin-verdict` (wave 3).
- `P3OPS-18`'s watchdog goes to `lint` (B2), unless P8-2 says yes or the close gives it to
  `session-rules` now.
- To `hook-core` (H1):
  - `OBS-1`, `OBS-2` (as WC1-9 words it), `OBS-3`;
  - GG-5;
  - XF6, naming the three homes of WC1-16;
  - WG1-rules-23 (the `More:` line);
  - WG1-rules-7's "which gates are closed at a stop" row field.
- GG-3 goes to `lint`.
- The `artifact_locked` sentence of WC1-18 goes into `artifacts-rule`'s promise.
- `D36-5` and `D36-16` stay with `origin-manifest` (P1). No wave 1 plan claims or touches them.
