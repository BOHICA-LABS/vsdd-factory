# Unit plan: `spike-bounds` (wave 2, rules group)

Packages H8 (all) and C2 (the spike runner's row: tests, no row change); briefs
`rewrite/spec/packages/{H8,C2}.md`. Spec (`SP` = `rewrite/spec`): section 2's files and
`SP/topics/spikes.md`. Base: trunk `f8db295b` with seam 1 (`49c010cb`).
The wave 1 units it comes after are promises: `../wave-1/ORDER.md` 6 and 9 and section 3 of
`../wave-1/{registers-spikes,walls-read,walls-write,gate-guard,session-rules}.md` (`RS`, `WR`, `WW`,
`GG`, `SR`), corrected for what they built. Paths as `../ORDER.md`; `SB` = `R/spike_bounds.py`, `AD` =
`H/admissions.py`, `PA` = `H/paths.py`, `RW` = `R/read_walls.py`; `R` is the caller
`vsdd-factory:spike-runner`. Tests: `ru::x` is `TH/test_spike_bounds_rule.py::test_x`; so `st` (store),
`fi` (finish), `wt` (worktree), `wl` (walls), `co` (corpus), `se` (seam).

## 1. Scope

**1.1 Built.** The rule `spike-bounds`: a spike runner works only with an open ledger entry, inside its
time box, starts no agent and does not finish unrecorded. The admission store and its schema: who
dispatched a runner. Containment: `own-worktree` for the platform's worktree and the one the ledger
entry records; `read-walls` under the asker's walls.

**1.2 Already there.** `Ctx.in_spike`; the runner's row in `walls.toml`; `PA._in_own_worktree`, which
answers only under `.worktrees/`; `[spikes].minutes`; three `spike.*` event types.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile (test) |
|---|---|---|
| The walled spike (`P3REQ-09`, parts 2 to 4), for an asker that may read `holdout` | No unit (question 1): a second place for the kind fails `S/artifacts.py::_check_identity` | `RS` D11 refuses such an asker: `se::dispatch` |
| Universal test 10's marker in a spike question; `runSpike()` without `--step`; `spike.js` | `prelude` (3); `wf-spike-discover` (3) | `RS`: `no_asker` |
| Removing spike worktrees and old session files; probe 35's ordering case | `survey-build` (3), SB-5; `e2e-smoke` (4) | nothing is deleted; `RS`: `no_asker` |

**1.4 Ordinary use.** Closed. Each row runs through `run_hook` in a project of `sup`, with `entries=`
naming the rows the case is about.

| # | Must work (the file that leads there) | Test |
|---|---|---|
| O1 | `R`, no entry: `Read {plugin}/methods/spike.md`; `vsdd -C {root} spike open --run <id> --step story/S-9.01/implement.1 --ref integration --json` (`prelude.js`, `runSpike`) | `ru::table`, `wl::opening` |
| O2 | `R`, entry open: `Bash`, `Read`, `Edit`, `WebFetch`; a `Write` in its worktree `.claude/worktrees/<id>`; `Write {tmp}/f.json`; `vsdd -C {root} spike record --id SP-001 --json-file {tmp}/f.json`; its result call (the same prompt); asker an implementer: `Read {root}/src/lib.rs` | `se::step`, `wt::platform`, `wl::inherits` |
| O3 | `R` whose `open` was refused or answered `cached`: its result call, or its stop | `fi::no_entry` |
| O4 | Main, or an implementer, starts `R` with `Agent`; `R` writes `{tmp}/q.json`, runs `spike open --question-file {tmp}/q.json` (`SP/topics/spikes.md`) | `se::dispatch` |
| O5 | Named (`SP/topics/named-spikes.md`): `spike open --name x --run <id>`, work in `.worktrees/spike-x`, `spike record --increment`, the finish; another runner's `spike close --name x` | `fi::named`, `ru::table`, `X` |
| O6 | Any other caller, any tool atom; a path with a space and `é`; `vsdd hooks selftest` | `ru::no_runner`, `odd_path`, `se::selftest` |

| # | Must be blocked | Test |
|---|---|---|
| B1 | `R`, no entry: `ls`, a project `Read`, a worktree `Write`, `WebFetch`, `spike record`, `vsdd spike open ...; ls`: `no_open_entry`. Past its time box, all but 5.2's passes: `time_box_over` | `ru::table` |
| B2 | `R`, entry unrecorded: the result call, or a dispatched runner's stop, once: `finish_unrecorded`. `Agent` or `Task`: `no_nesting` | `fi::result_once`, `stop_once`, `ru::nesting` |
| B3 | `R` writes into a story worktree or the main checkout: `write-scopes/class_not_granted`. Asker the code-reviewer, `Read` of the architecture overview: `read-walls/class_denied` | `wt::containment`, `wl::inherits` |

**The corpus.** No entry is a block of this rule for its own caller (seam 1's test). As `R` with an
open entry none blocks, with none every one blocks `no_open_entry` (`co::*`). Asked for: the opening
commands of O1, O4 and O5 as corpus entries of `R`, each `name` beginning `spike-bounds-`.

## 2. Files

**New.** `SB` (3.1; top-level imports standard library only). `AD` (3.2). `P/schemas/spike-admission.schema.json` (3.3), with
`U/fixtures/schemas/spike-admission/{valid_fresh,valid_paired,invalid_no_session,invalid_extra_key}.json`.
`TH/test_spike_bounds_{support,store,rule,finish,worktree,walls,corpus,seam}.py`.
`TH/cases/spike-bounds.toml`, two launcher `[[case]]`s: `R` runs `ls` (block), an implementer runs `ls`.
`X/test_hook_core__spike_bounds.py`.

**Extended.**
- `H/registry.py`, one row before `# <<< rules`: `RuleEntry(id="spike-bounds", on=(("PreToolUse", ()),
  ("SubagentStop", ())), kind="gate", fail="closed", tunable=False, summary=<the `checks` cell of
  `SP/tables/rules.toml`>)`.
- `PA`: `own_roots` and `linked_worktree_of` added; in `_classify`, after the built test, one added
  branch: a path under a root of `own_roots(where, root, project)` is `own-worktree`. No built
  statement changes.
- `RW`: `_spike_block` and its call go; where the row's `read_deny` is read, a spike row's is joined
  with `AD.read_deny(ctx)`. `WR`'s T21 becomes `test_spike_row_by_its_row`: a project
  path passes this rule alone, `.factory/holdout/x` blocks; the code `spike_walls_unbuilt` goes.

**Generated.** `P/hooks/hooks.json`, by `tools/build.py`.

**Spec files.**
- `SP/rules/spike-bounds.md`. Runs on: "any tool the hook matcher names called by a spike runner, its
  result call included; `Agent` and `Task` by any caller, to record who dispatched a spike runner;
  `SubagentStop`. A tool the matcher does not name is not seen".
  The sentences quoted in D2 (for the `SubagentStart` paragraph), D3, D5 and D6; D4 for the finish. Bound
  1 and the time box list the passes of 5.2's table, the `Write` as "by the Write tool, every form of the
  path in the temporary directory". Who asked gains: "A third source is the run record of a `spike` run,
  whose asker is the main session." Containment: "A linked worktree is known by git's two pointer files,
  anywhere inside the project but the state directory"; "An asker that may read `holdout` is refused by
  `spike open` until the walled spike is built." 3.1's codes.
- `SP/records/spike-admission.md`: one file a session; D5; "A dispatch that starts no runner leaves its
  admission pending, and the session's next spike runner is given that dispatcher's walls too."
  `SP/schemas/spike-admission.schema.json`: the fields of 3.3.

**Not touched.** The hook core; `H/{caller,policy,shell,writes}.py`; the other rules; `S/spikes.py`;
`V/config.py`; `V/policy/`; `U/test_policy.py`; `TH/{rule_projects,runner_helpers}.py`; `tools/`.

**Test support.** `sup`, on `U/_repo.make_project` and `RS`'s `test_registers_spikes_support`; its
`open_as` runs an opening command through `run_hook`, then the rewritten one through the launcher.

## 3. Interfaces this unit provides

**3.1 The rule.** `vsdd.rules.spike_bounds.check(ctx, cfg) -> Block | None`; one builder, `_block(code,
**facts)`. It returns at once unless `ctx.row.spike` or the tool is `Agent` or `Task`.

| Path | Result | Exit (launcher) |
|---|---|---|
| Not a runner; a dispatch of another agent, or one already blocked (D7) | `None`, nothing written | 0 |
| A dispatch of the spike row's agent; a runner's call or finish that 5.2 passes | `None`; an admission written for the dispatch | 0 |
| A cell of 5.2; `no_nesting`; `finish_unrecorded`; cannot measure on `PreToolUse` (5.1) | `Block`, three texts set | 10 (2) |
| Cannot measure at a stop | `None`; `spike.stop_unrecorded` with `error` | 0 |
| The policy table does not load | raises `PolicyInvalid`: the core's `policy_invalid` | 10 (2) |

Nothing else leaves `check`. Reason; fix (each run by `ru::remedies`):
- `no_open_entry`: "the spike ledger holds no open entry for this runner."; "Run your opening command,
  vsdd spike open as your prompt gives it, as one plain command; if it refused or returned an earlier
  finding, return that as your result."
- `time_box_over`: "time box over: record what you have ({minutes} minutes, ended {stamp})."; "Write the
  finding file in the temporary directory with the Write tool, then run vsdd spike record --id {id}
  --json-file <that file>." (a named entry: with `--increment`).
- `finish_unrecorded`: "ledger entry {id} has no recorded finding."; "Run vsdd spike record --id {id}
  --json-file <file> first; a second finish without it is let through and logged."
- `no_nesting`: "a spike cannot start a spike."; "Do the work yourself, or record what you have."
- `runner_unidentified` ("this call carries no agent id or no session id."), `ledger_unreadable` ("the
  spike ledger cannot be read: {error}."): "Return blocked and report the fault."
- `store_unavailable`: "the spike admission store cannot be used: {error}."; busy: "Make the same call
  again."; corrupt: "A person deletes {path}; then dispatch the runner again."; full: "Start a new session."

Events, constants of `SB`, each with `worktree` (the `cwd`): `EVENT_SPIKE_START = "spike.start"` at
first sight, `EVENT_SPIKE_TIMEOUT = "spike.timeout"` at a time box's first block,
`EVENT_SPIKE_STOP_UNRECORDED = "spike.stop_unrecorded"` (`ledger_id`, or `error`). `SELFTEST_CASES`: one,
`no_open_entry`: `R` (agent `a-selftest`) runs `ls` in `{root}`; `files`: a `factory.toml` of `schema = 1`.
The case holds only with this unit's `RW` hunk: else `read-walls` blocks the `ls` first (`wrong_block`).

**3.2 `vsdd.hooks.admissions`.** One file a session, `<state>/local/hooks/spikes/<name>.json`
(`session_path(project, session_id) -> Path`): `<name>` is the session id when it matches
`[A-Za-z0-9][A-Za-z0-9_-]{0,63}`, else `h-` and 40 hex digits of its SHA-256. `project` is what
`store.root_of` takes; `now` defaults to `store.now()`.

| Function | Returns |
|---|---|
| `spike_admit(project, session_id: str, dispatcher_type: str, *, now="") -> dict` | The admission appended (`""`: the main session) |
| `asker_types(project, *, session_id: str, agent_id: str, now="") -> list[str] \| None` | A paired runner's stored list; else D5's pairing, stored; `None`, nothing written, with no unclaimed admission, no file or an empty id |
| `note_runner(project, *, session_id, agent_id, now="") -> tuple[dict, bool]` | The runner's record; whether this was first sight |
| `mark_runner(project, *, session_id, agent_id, finish_refused=None, timed_out=None) -> dict` | The record, flags set |
| `time_over(first_seen: str, minutes: int, now: str) -> bool` | `parse_time(now) - parse_time(first_seen) > minutes * 60` |
| `runner_entry(ctx) -> dict \| None` | `vsdd.state.spike_entry(ctx.project, ctx.agent_id, ctx.cwd)` when its `agent` equals a non-empty `ctx.agent_id`, else `None`; read once a call |
| `read_deny(ctx) -> tuple[str, ...]` | `runner_entry(ctx)["read_deny"]`; `()` with no entry |

Errors: the three writers raise `StoreBusy`, `StoreCorrupt`, `StoreRefused` (`admissions_full` at 200,
`no_session`) and `OSError`; `asker_types` the same but `StoreRefused`; the two readers `StoreCorrupt`;
`time_over` nothing.

**3.3 The schema** `spike-admission`: `v` (integer, `enum: [1]`), `session_id` (string, `minLength` 1),
`admissions` (array, `maxItems` 200, of `{at, dispatcher_type, agent_id, claimed}`, strings, the last two
`""` while unclaimed), `runners` (object; each value `{first_seen: string, asker_types: array of strings
or null, finish_refused: boolean, timed_out: boolean}`). Every key required, nothing additional, within
the keywords of `vsdd/schema.py`. Written with `cap=64000`.

**3.4 `H/paths.py`.** `linked_worktree_of(path, root) -> Path | None`, the one reader of git's worktree
pointers; never raises. `d` is the nearest ancestor of the resolved `path` with a `.git` entry. It
answers `d` when `d` is below the resolved `root` and not under `root/.factory`, `d/.git` is a file
`gitdir: G`, `G` (resolved against `d`) is a directory in `<root>/.git/worktrees`, and the text of
`G/gitdir` (stripped, resolved against `G`) is `d/.git`; else `None`. `own_roots(where, root, project=None) ->
tuple[Path, ...]`: `()` unless `getattr(project, "own_worktrees", None)` is a tuple (4.2); then
`linked_worktree_of(where, root)` when not `None`, and the tuple's roots.

**Changed promises.** `classes_of`, `forms_of` (callers: `Ctx.classes`, `Ctx.classes_of`,
`tests_first._one_path`; in wave 1 `write_scopes`, `read_walls`) also answer `own-worktree` for these
roots, for the spike row alone: every other caller's answers are as built (`wt::others`).
`read-walls`: section 2.

## 4. Interfaces this unit needs

**4.1 At the base.** `model.Ctx`, `Block`; `policy.tables().row(type).spike`;
`caller.is_vsdd_call(command)`; `registry.wiring` refuses a gate on `SubagentStart`; `store.locked`,
`write_record`, `read_record`, `now`, `parse_time`, `root_of`; `state/steps.py` (fact 3).

**4.2 Seams.** In the base when the unit is cut, each tested through its real code:
- `RS` 3.2: `vsdd.state.spike_entry(project, agent_id, worktree) -> dict | None`, read for `id`, `name`,
  `asker` (`dispatch` for the third entrance), `agent`, `read_deny`, `minutes`, `verdict`, `sessions`
  (`{at, run, agent}`); raises `StoreCorrupt`. It calls `asker_types` as 3.2 gives it. `se::*`.
- `WW` 3.1: `paths.forms_of(path, project, where=None, plugin_root="")`, `Form.region` (`wt::*`). `WR`:
  `RW._spike_block`, T21 (`wl::*`). `GG` 3.2 (P12): `tool_call(segment) -> ToolCall | None`, `.words`,
  `.cut`, `PLUGIN_ROOT`.
- `SR` 3.5, 3.6: `Ctx.blocked`; `RuleEntry(tunable=False)`; a `Block` at `SubagentStop` exits 10;
  `SELFTEST_CASES`.

Built at the same time, as promises:
- **`hook-core`** 3.5, in its words. The object
  `Ctx.project` and `Ctx.project_at(path)` return has `own_worktrees: tuple[Path, ...] | None`: `None`
  unless the caller's wall row has `spike = true`. For that row it is `()`, or, when `ctx.agent_id` is
  set and `e = vsdd.state.spike_entry(project, ctx.agent_id, ctx.cwd)` has `e["agent"] ==
  ctx.agent_id`, `e["verdict"] == ""` and `e["worktree"] != ""`: `(Path(os.path.realpath(root /
  e["worktree"])),)`. A fault gives `()` or `None`, never a root. Read with `getattr`, stood in only
  in `wt::*`. `X`: a named spike opened through hook and launcher; the runner's
  `Write` into `.worktrees/spike-x/` and into `.claude/worktrees/x` (by `git worktree add`) passes
  `write-scopes`; into `.worktrees/S-9.01/` it blocks. Without the promise: `wt::no_carrier`.
- **Seam 2** lists `spike-admission.schema.json` among the schemas with no prelude literal.
  **`agents-analysis`**: `methods/spike.md` has the runner read it first, type the opening command as
  given, and write its question and finding files with the Write tool.

**One home.** Read, never retyped: the spike row; a `vsdd` call's text and words (`caller`,
`gate_guard`); the plugin root (`GG`); regions (`paths.forms_of`); the runner's entry and its `minutes`.
New shared names: `AD`'s of 3.2 (`spike_admit` is `SP/topics/state-api.md`'s name; SB-1),
`PA.own_roots`, `PA.linked_worktree_of`, the event constants. `ru::table_ties`: the
spike row alone grants `own-worktree`; the event names are in `SP/tables/event-types.toml`;
`MAX_ADMISSIONS` is the schema's `maxItems`.

**Facts about tools** (git 2.50.1, in `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`).
1. After `git worktree add -q -b wt-a ".claude/worktrees/agent-a b" HEAD` the worktree's `.git` reads
   `gitdir: <root>/.git/worktrees/agent-a-b`, and that directory's `gitdir` file reads
   `<root>/.claude/worktrees/agent-a b/.git`, also after a `.git` file with the same `gitdir:` is written
   by hand in `<root>/sub`. `containing_worktree(d, root=root)` printed `None`. A root whose `.git`
   is a file has no mounted state (`S/mount.py`), so no spike opens there: the reader answers `None`.
2. The 48 `SubagentStop` payloads under `rewrite/spike/probes-round-*` carry `agent_id` and
   `stop_hook_active: false`; none follows a refused stop (D4).
3. Items 1, 3, 16, 28, 81: a blocked result call is made again (`steps.store_step` takes a second
   write from the same `agent_id`); a refused stop holds an agent that returns text; the platform's
   worktree is `<project>/.claude/worktrees/<name>`; step events carry the main session's id.

## 5. Design decisions

- **D1.** A runner is matched to its entry by `agent_id` alone, never by worktree.
- **D2. No `SubagentStart`.** "The rule does not run on `SubagentStart`: a gate cannot be wired on an
  asynchronous hook, and nothing orders it before the runner's first command." Pairing is made at
  `spike open`: a step's runner carries a dispatched one's session id (fact 3).
- **D3. The clock.** "The clock starts at the runner's first guarded call and runs for the `minutes` of
  its ledger entry." `time_over` is strict. `tunable=False`: only `[spikes].minutes` relaxes the rule.
- **D4. The finish** is one function for the result call and the stop; the stop acts only when the
  entry's `asker` is `dispatch`. Recorded: `verdict != ""`, or a named entry with a `sessions` line of this
  agent. "Refused once" is the record's `finish_refused`, or `stop_hook_active`.
- **D5. Pairing.** "`vsdd spike open --question-file` pairs the runner: it takes the session's oldest
  unclaimed admission and is given the dispatcher type of every admission that was unclaimed while that
  one was." `mine` is the oldest with `agent_id == ""`; the answer is the `dispatcher_type` of `mine` and
  of every `X` with `X.agent_id == ""` or `parse_time(X.claimed) >= parse_time(mine.at)`, in file order,
  each once. A stale admission only adds walls.
- **D6. Nesting.** "The rule blocks `Agent` and `Task` for the spike row", without reading `dispatch`.
- **D7.** Before an entry this rule alone holds the runner to its opening command; `read-walls` judges by
  the row, so `vsdd -C <root> spike open` is no denied read. A dispatch already blocked (`ctx.blocked`)
  records nothing. That only spares a write, whatever the row order: by D5 a dispatch recorded
  though another row blocks it only adds walls.

**5.1 When it cannot measure, and unexpected input.**

| Input | Result | Test |
|---|---|---|
| A policy table missing; an invalid `factory.toml`; a spike row with no `agent_id` or `session_id` | `policy_invalid`; not read; `runner_unidentified` | `ru::policy_invalid`, `invalid_config`, `unidentified` |
| The ledger corrupt; `minutes` no integer of 1 or more | `ledger_unreadable`; `read-walls` crashes closed | `ru::ledger_corrupt`, `bad_minutes`, `wl::corrupt` |
| No session file; one that is no JSON object, fails the schema, is a directory | made at first sight; `store_unavailable` naming it, `asker_types` raises, the file stays | `st::fresh`, `corrupt` |
| The lock held past 1 s; the directory unwritable; 200 admissions. A session id `../x y`, with `é` or `*`, of 300 characters; an agent id with `/` | `store_unavailable`. The `h-` name; a JSON key | `st::busy`, `unwritable`, `full`, `odd_ids` |
| `subagent_type` no string or unknown; a `Write` with no path; a `tmp` symlink to a project file; `Read {plugin}/methods/../py/x` | nothing recorded; kind `other` | `ru::dispatch_inputs`, `exempt` |
| A `.git` pointer unreadable, forged, a submodule's; `where` in `.factory`; `own_worktrees` absent or `None` | not own | `wt::pointers`, `no_carrier` |
| At a stop: any exception (the one broad `except`) | pass, `spike.stop_unrecorded` with `error` | `fi::stop_unmeasured`, `mark_fails` |

**5.2 Kill points and shared state.** One lock, `store.locked(project, "spikes.lock", wait=1.0)`: every
write of a session file reads, decides and writes inside it, through `write_record`; a read on the
pass path takes none. A kill after the claim and
before `RS`'s ledger entry: the next `spike open` gets the stored list (`st::claim_again`,
`se::kill_claim`). After `finish_refused` and before the block: the next finish passes, logged
(`fi::kill_mark`). After first sight: `spike.start` is lost, the clock stands.

A runner's call is one lookup in `_TABLE[(state, kind)]`; `E` is `no_open_entry`, `T` `time_box_over`,
`F` the finish:

| State | `open` | `close` | `record` | `tmp_write` | `method_read` | `result` | `other` |
|---|---|---|---|---|---|---|---|
| No entry | pass | pass | E | pass | pass | pass | E |
| Entry, in time | pass | pass | pass | pass | pass | F | pass |
| Entry, over | T | pass | pass | pass | T | F | T |

**5.3 Destructive actions.** None. A session file is rewritten only under the lock, after it parsed
under its schema; a corrupt one stays (`st::corrupt`).

**5.4 Text the unit reads but does not control.** `call_kind` is S1, S3 and `result` (`StructuredOutput`).

| Text | Grants | Grammar |
|---|---|---|
| S1. A `Bash` command | Passage through bounds 1 and 2 | `caller.is_vsdd_call(ctx.command)`, and `tool_call` of its one segment not `None`, not `cut`, `words[:2]` one of `spike open`, `spike close`, `spike record`; else `other`. Second checker: `ru::differential` |
| S2. `subagent_type` | Walls, later | A string whose row has `spike = true`; else nothing recorded |
| S3. A file tool's path | `tmp_write`, `method_read` | `Write`, every form in region `tmp`; `Read`, the resolved target under `PLUGIN_ROOT/methods` or `/templates`; else `other` |
| S4. Git's pointer files | `own-worktree` | 3.4. Second checker: `git worktree list --porcelain -z`, `wt::pointers` |

Closed. Known forms outside, one ledger entry (SB-4): the opening command spelled with a double quote,
`$`, a joiner or `sh -c` is `other`; a step's runner that types `--question-file` takes a dispatch's
admission.

## 6. Findings

- **`P3COV-08`.** (1) `spike open` claims the admission itself: `asker_types`, `st::pairing`,
  `se::dispatch`. (2) Pairing in the `PreToolUse` rule: rejected, D2. (3) Probe 35's ordering case:
  question 2. `left-for-builder`: "Built here: 1; rejected: 2; remainder for E1: 3."
- **`P3REQ-09`.** (1) The runner under its asker's walls and in its own worktree: `wl::inherits`, `wt::*`.
  (2) to (4) The walled spike: 1.3. (5) Universal test 10: `prelude`. (6) Spec text: section 2.
  `left-for-builder`: "Built here: 1, 6; remainder for S6: 2 to 4, one piece, with the obstacle of
  1.3; for B5: 5."
- **`P3REQ-11`.** (1) `runSpike()` omits `--step` (the base's always passes it): `prelude`. (2)
  `spike.js`: `wf-spike-discover`. (3) The third source: spec text. `left-for-builder`: "Built here: 3;
  remainder for B4a: 1; for W1: 2."
- **`S5P-N7`**, `left-for-builder`: "Built here: H8, the rule; remainder for W2 (`story-rest`), E2."
- Written by the builder, with replacement text: SB-1 `SP/topics/state-api.md` (`spike_admit`,
  `asker_types` in `vsdd.hooks.admissions`; no `spike_attach`). SB-2 (H1; the spec pass)
  `SP/tables/{rules,events}.toml`: no `SubagentStart`; `Task`. SB-3 (H3)
  `SP/rules/{read-walls,write-scopes}.md`: the spike row. SB-4 (H8, S6) 5.4's open list. SB-5 (H9) old
  session files stay.

## 7. Tests

| Test | Proves | Break |
|---|---|---|
| `st::shapes` | 3.2: the file's keys and types on every path, against the shipped schema | Leave `claimed` out |
| `st::pairing` | D5, by hand from its sentence. None pending: `None`. One (`""`): `[""]`. A at 10:00:00 and B at 10:00:05 pending, a claim at 10:00:09: `[A, B]`; the next runner: `[A, B]`. A claimed 10:00:04, B at 10:00:05: `[B]`; A claimed 10:00:05: `[A, B]`. Two of one type: one name. Another session's: never | `>` for `>=`; answer `mine` alone |
| `st::time` | D3. `minutes` 20: 0, 1199 and 1200 s in time, 1201 s over; `minutes` 1: 60 in, 61 over; `now` before `first_seen`: in time; garbage: over | `>=` |
| `st::claim_again`, `two_processes`, `fresh`, `corrupt`, `busy`, `unwritable`, `full`, `odd_ids` | 5.2: two processes claim two admissions, each once (bound 10 s). 5.1: the 200th taken, the 201st refused | Read before the lock; overwrite a corrupt file |
| `ru::table`, `path_table`, `no_runner` | Every cell of 5.2 and path of 3.1 through `run_hook`, by tag and exit; every tool atom for main and an implementer: exit 0, no file | Drop a row of `_TABLE`; note every caller |
| `ru::dispatch_recorded`, `dispatch_inputs`, `dispatch_blocked` | S2, D7: main, an implementer, `Task`; a blocking row before this one: nothing recorded; after it: the next runner gets the union of walls | Record any `subagent_type` |
| `ru::nesting`, `unidentified`, `ledger_corrupt`, `bad_minutes`, `policy_invalid`, `invalid_config`, `store_errors`, `exempt` | B2; 5.1, each beside its accepted case | Remove the branch each names |
| `ru::differential` | S1 against a checker written from its sentence, over commands made of programs, `-C`, words, quotes, `$`, joiners | Drop `is_vsdd_call` |
| `ru::remedies`, `events`, `table_ties`, `odd_path` | Each remedy of 3.1 run as the refused caller; `spike.start`, `spike.timeout` once each; 4's ties; O6 | Log every call |
| `fi::result_once`, `stop_once`, `recorded` | B2: refused, then passed with `spike.stop_unrecorded`; a recorded entry passes at once | Never set the note |
| `fi::no_entry`, `step_stop`, `named`, `hook_active`, `stop_unmeasured`, `mark_fails`, `kill_mark` | O3, O5, D4; 5.1, 5.2 | Refuse with no entry; block at a stop |
| `wt::platform`, `containment`, `others`, `carrier`, `no_carrier` | O2, B3, with the `write-scopes` row; 3.4 with the attribute a tuple, `None` and absent; an implementer in a linked worktree: as built | Answer for the main checkout; ignore `project`; read the pointer for any caller |
| `wt::pointers` | S4 against git: a name with a space and `é`, a relative pointer, a nested directory, fact 1's forgery, a submodule, `.factory` | Skip the back pointer |
| `wl::inherits`, `opening`, `corrupt`; `co::opened`, `unopened` | O2, B3, D7, with `read-walls` and `gate-guard`; the corpus as `R` | Read the row alone; pass with no entry |
| `se::step`, `dispatch`, `kill_claim` | O2, O4 through the real `spike open` and `record`; a product-owner's dispatch refused `walled_not_built`, its runner's finish passed | `asker_types` answers `[""]` for anyone |
| `se::selftest`; the case table; `X` | O6; the two launcher cases; 4.2 | Drop `SELFTEST_CASES`; the carrier `None` |

Environment: the template's list. `now` is passed to `AD`; only `st::two_processes`, `busy` wait.

## 8. Order of work, and what the builder returns

Before starting: the five wave 1 units of 4.2 and seam 2 on the stack; `hook-core` stands below this
unit there. Order: the schema and fixtures; `AD` with `st`; `SB` with `ru` and `fi`; the registry row,
then `tools/build.py`; `PA` with `wt`; `RW` with `wl`; the case table, `co`, `se`; the spec files; `X`.
While working: `uv run --no-sync pytest tests/hooks/test_spike_bounds_*.py -q`; before reporting,
every check of `../ORCHESTRATION.md` 3.

Return the template's seven items: in (3) each difference between the wave 1 code and 4.2; in (4) a
search of `rewrite/spec/` for `spike_walls_unbuilt` and `spike_attach`.

**Open questions.**
1. For the user: no unit builds the walled spike (`P3REQ-09`, 2 to 4); until one does, an asker
   that may read `holdout` is refused a spike. Proposed: a unit in wave 3.
2. Probes, for `e2e-smoke`. (a) A dispatched runner's `spike open --question-file` finds its admission,
   two overlapping dispatches included; if not, the entrance is designed again. (b) A dispatched agent's
   `Agent` call carries its `agent_type`; if not, the rule refuses a dispatch with an `agent_id` and no
   type. (c) Once, before this unit is cut: an Agent-tool dispatch with `isolation: worktree` runs in
   a linked worktree of the project under `<project>/.claude/worktrees/` (item 81: a workflow step
   only); if not, 3.4 needs another proof.

**Amended on 2026-11-29** (the orchestrating session, from the unit's third round, WR-spike-bounds-C2-1): the
error row of 3.2 for `asker_types` reads "`asker_types` the same, but `StoreRefused` `runners_full` where the
pairing must create the runner's record and the file holds 64 already". It is unreachable in ordinary use,
because `note_runner` makes the record at the runner's first sight, before a `spike open` pairs it; the record
spec says so. And the rule compares the step key alone: no run is read from the platform's run directory
(WR-spike-bounds-2); the comparison of runs returns with the label the unit `prelude` writes.

