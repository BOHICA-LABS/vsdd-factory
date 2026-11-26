# Unit plan: `status` (wave 2)

Packages **S2c** (all), **S2a** (notes, `vsdd note`), **S2b** (the driver flag, `vsdd driver`), **H9**
(`session-briefing`). Briefs `SP/packages/{S2c,S2a,S2b,H9}.md` (`SP` = `rewrite/spec`). Base: trunk
`f8db295b` with `widen/seam-1` (`49c010cb`). Wave 1 is planned against as promises (section 3 of
`wave-1/<key>.md`); it, `team-core` and `survey-plan` stand below this unit at the cut (`RS` =
`RESOLUTIONS-state.md`, section 5). Paths as `../ORDER.md`; `SR`, `SC`, `SF` =
`S/status_{report,checks,fix}.py`; `FR` = `S/surveys`. Tests: `tr`, `tc`, `tf`, `tm`,
`tn` = `U/test_status_{report,checks,fix,cmd,notes_driver}.py`; `tb`, `tl`, `tx` =
`TH/test_status_{briefing,launcher,clear}.py`.

## 1. Scope

**1.1 Built.** The status object and the briefing from one function; `vsdd status` with its checks,
`--fix` with its repairs and a flush; the section table later units add rows to; the rule
`session-briefing`; `vsdd note`; `vsdd driver on|pause|off`; three schemas; the launcher's line
for an unmounted clone; the refusal that names a `/clear` (D39, answer 18).

**1.2 Already there** (read at the base). What section 4 lists; `notes.json` as init writes it,
`{"notes": []}`; the core's session-start notices and fallback briefing; the launcher's legacy
line. No status, briefing, note or driver code.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| Team, flag and D36 lines; the sync in `--fix` | `team-sync`, `flags-plan` (3), `origin-report` (4): a module and a row each (3.3) | Absent |
| Member repositories: check, clone, a lock each | `hub-state` (4) | Layout `hub`: problem `hub_unchecked` (`tc::hub`) |
| A spike's branch; evidence of other subjects | `survey-build` (3); `close-out` | Kept (`tf::spikes`) |

**1.4 Ordinary use.** The unit reads no shell text; the corpus test passes with its row.

| # | Must work (the shipped file that leads there), or be refused | Test |
|---|---|---|
| 1 | `vsdd status`, `--json`, twice, by the main session and a `read` row (the `status` skill) | `tm::plain` |
| 2 | `vsdd status` in a legacy project (the migration line names it), an unmounted clone | `tm::conditions` |
| 3 | `status --fix` on a broken mount (named by the dispatcher, `cmd_init`, `write-scopes`) | `tf::mount` |
| 4 | `--fix`: a dead lock, a delivered story's leftover worktree, an old run, pending state | `tf::repairs` |
| 5 | `vsdd status --wave W-01` | `tm::wave` |
| 6 | `vsdd note "<text>"`, six times; a project path with a space and `é` | `tn::note` |
| 7 | `vsdd driver on`, `pause <id>`, `off`, `off` again, with a marker (the `drive` skill) | `tn::driver` |
| 8 | Session start: startup, resume, clear, compact | `tb::sources` |
| 9 | Session start in an unmounted clone; in an unrelated repository (silent) | `tl::line` |
| 10 | Refused: `driver on` with no marker; `pause` of an unknown decision; a note too long, empty or with a credential; `vsdd status` outside any project | `tn::driver`, `::note`, `tm::usage` |
| 11 | Refused: a step result or a `--run` call after `/clear`, the clear named | `tx::refusal` |
| 12 | Kept: a dirty or foreign worktree, a live run's directory | `tf::proofs` |

## 2. Files

**New.** `SR`, `SC`, `SF`, `S/{notes,driver}.py`, `S/cmd_{status,note,driver}.py`,
`FR/row_push_record.py` (3.8), `R/session_briefing.py`;
`P/schemas/{status,notes,driver-flag}.schema.json`, each with fixtures in
`U/fixtures/schemas/<name>/`; the eight test files;
`TH/payloads/SessionStart/status-*.json`. `S/status.py` of `../ORDER.md` is not created (D1).
New `S/` modules but `SR`: `__all__ = []`.

**Extended** (additions only; no existing test changes).

| File | Added |
|---|---|
| `H/registry.py` | One row before `# <<< rules` (3.6) |
| `H/liveness.py` | In `_release`: `reason=reason if reason == "clear" else ""` given to `lock_release` |
| `S/locks.py` | `lock_release(..., reason="")`, handed to `run_end` |
| `S/runs.py` | `run_end(..., reason="")`; `run_set(..., push=None)`; `ended_message(record)`; in `run_require`, a branch before the `run_ended` raise |
| `S/steps.py` (`verdicts-rest`'s; sanctioned) | In `store_step`, the same branch before the second `run_not_live` raise |
| `P/schemas/run-record.schema.json` | Optional `ended_by` and `push` (3.8); a valid fixture |
| `P/py/find-root.sh`, `launch.sh` | `find_unmounted`; `print_unmounted_line` and one `elif` in the `-z "$FACTORY_ROOT"` block (3.7) |

**Generated.** `P/hooks/hooks.json` by `tools/build.py` (`--check` clean). The three schema names
belong in `NON_PRELUDE_SCHEMAS` (seam 2).

**Spec files** (D33 and D36 sections left alone; a schema file follows its shipped twin).
`topics/briefing.md`: D5, D7 (the example's Running line ends "Do not start it again."; the driver
line follows); the push source is "the `push` the checkpoint stored in the newest run record".
`topics/status-report.md`: 3.1. `commands/status.md`: 3.2, D11, "exits 2 only outside any project".
`records/notes.md`, `commands/note.md`: D8. `records/driver-flag.md`, `commands/driver-*.md`: D9.
`rules/session-briefing.md`: D6. `topics/run-lock.md`, `records/run.md`: D10. Findings with the
text, not edits: `topics/hooks-inert.md` and `state-directory.md` (S1), whose `unmounted` rows end
"On `SessionStart` the launcher prints one fixed line naming `/vsdd-factory:setup`; `vsdd status`
answers with it"; `topics/rule-model.md`: "until H9's briefing exists" becomes "beside it".

**Not touched.** `H/{main,model,emit}.py`; `C/dispatch.py`; `S/{route,cycles,commits}.py` (flush's
`notes` row keeps `schema: None`: a finding); `R/purity_advice.py`. **Test
support.** `U/_repo.py::make_project`, `U/state_fixtures.py`, `U/_fresh_repo.py`,
`TH/runner_helpers.py` (`entries=()` where no rule is tested, else this rule's row).

## 3. Interfaces this unit provides

**3.1 `SR`.** `status(root, *, events_dir=None, now=None) -> dict`; `briefing(root, session_id,
source, *, events_dir=None, now=None) -> str`; `__all__ = ["status", "briefing"]`. Neither raises,
writes or starts a process. `_object` builds every answer with every key:

`schema` 1; `updated`, `project`; `condition` (the five of `detect`); `cycle` (the oldest open one)
null or `{id, kind, title, opened, units: {workflow: state}, waves: {id: open|gating|passed|failed},
wave: null | {id, stories, delivered, blocked}}`; `decisions` (12) of `{id, kind, question, packet,
blocked}`; `spikes` (8) and `others` (3; a line for each further open cycle) of str;
`requests_queued`; `driver` `{state: on|paused|off, at, session}`; `running` null or `{run,
workflow, subject, started, session}` (the first lock entry not stale); `locks` of `{scope, run,
workflow, subject, session, taken, seen, stale}`; `stories` (30) of `{id, position}`; `next` `{kind,
command, args}`; `notes` (5) of `{at, text}`; `problems` of `{code, text, fix}`; the counts
`decisions_more`, `stories_more`, `problems_more`. `_fit` shortens `stories`, then `problems`, then
`decisions` until the compact JSON is under 8,192 bytes.

| Path | Result |
|---|---|
| `ready`; `partial` | The object; with problem `mount_broken`, fix `/vsdd-factory:status --fix` |
| `none`, `legacy`, `unmounted` | Lists empty, `cycle` null, `next` human naming `/vsdd-factory:setup`, one problem: the condition's line |
| A record, the configuration or the event log does not read; a section raises | That part empty and problem `unreadable` with path and error; problem `section_failed` |

`briefing` fills the slots `BRIEF_SLOTS = ("compact", "project", "position", "waiting", "running",
"driver", "next", "spikes", "notes", "problems", "full")` with the texts of `topics/briefing.md`.
`running` says "in this session" when `running.session == session_id`. `driver`, only when
`driver.session == session_id`: the spec's sentences (with no live run the first begins "Start
the command in `next`"). `BRIEF_CHARS = 1200`, `BRIEF_LINES = 12` (D5).

**3.2 `vsdd status [--json] [--wave W]`, `vsdd status --fix`** (`needs="none"`). `_answer` builds
every reply: the object, with `ok`, `error` (str) and `repairs` (of `{id, state, detail, removed}`,
`state` one of `done nothing kept failed skipped`; `[]` without `--fix`).

| Path | `ok`, exit | |
|---|---|---|
| `ready` or `partial`, reported | true, 0 | The checks of 3.3 join `problems`; one that cannot measure is `check_failed` |
| `--wave W` not in the plan | false, 1 | `error` lists the plan's waves |
| `legacy`, `unmounted`, `--fix` or not; nothing written | false, 1 | `error` is the line |
| `--fix`, no repair `failed` | true, 0 | |
| `--fix`, a repair `failed`; the mount not repaired (the rest `skipped`) | false, 1 | `error` |
| `none`; `--fix` with `--wave`; a bad option | -, 2 | `Refuse` |

The condition is `detect` of `inv.root`, else of the nearest ancestor of `inv.start` holding `.git`.
Text: the briefing (session from the caller marker), then `Lock:`, `Stories:`, `Problems:` each
with `Fix:`, `Repairs:`. A mount `--fix` cannot repair: "nothing was changed. In
your own terminal: mv .factory .factory.old && git worktree prune && vsdd init — then copy
.factory.old/local to .factory/local to keep this machine's run records". A repair git refused:
git's line, and "if the Bash sandbox refused the write, run vsdd status --fix in your own
terminal".

**3.3 The section table.** `SR.SECTIONS: tuple[Section, ...]` between
`# >>> sections` and `# <<< sections`; `Section(id: str, module: str)`; the first row is
`Section("core", "vsdd.state.status_checks")`. A later unit adds a module and one row. A module
defines any of: `collect(root, obj) -> dict` (new keys; an existing key is `section_failed`);
`problems(root, obj) -> list[dict]` (file reads only); `brief(obj, session_id) -> list[tuple[slot,
line]]`; `report(obj) -> list[str]`; `checks(root, obj, inv) -> list[dict]` (the command only; may
start git); `REPAIRS`, a tuple of `Repair(id: str, run: Callable[[root, obj], dict])`. One loop
per verb runs the rows in order, each in a `try`; `--fix` then flushes. Core checks:
`mount`, `records`, `validate`, `uncommitted`, `unpushed`, `lock`, `jobs`, `spikes`, `caps`,
`unclassed`, `counts`, `commands`, `hub`. Core repairs: those of 5.3, `mount` first.

**3.4 Notes** (`S/notes.py`). `NOTE_MAX = 200`, `NOTES_KEEP = 5`, `NOTES_CAP = 6000`.
`notes_list(project) -> list[dict]`: `cycles.read_notes`, each entry as `{at, text}` (a stored
string has `at: ""`), the newest five, a longer text cut to 199 characters and `…`; raises
`StoreCorrupt`. `note_add(project, text, *, now=None) -> dict`. `vsdd note <text...>`
(`needs="mounted"`; white space runs made one space); keys `note`, `kept`, `dropped`, `error`:

| Path | `ok`, exit | Values |
|---|---|---|
| Stored | true, 0 | `{at, text}`, 1 to 5, 0 or 1, `""` |
| `too_long`; `secret` (`events.redact(text) != text`) | false, 1 | null, as before, 0, "shorten the note to 200 characters (it has n) and run the same command again" |
| No text; `notes.json` corrupt; `flush.lock` busy | -, 2 | `Refuse` |

**3.5 The driver flag** (`S/driver.py`). `driver_read(project) -> dict` (`{state, at, session}`;
absent: `off`, `""`, `""`; raises `StoreCorrupt`); `driver_set(project, state, *, session, at="",
now=None) -> dict`; `driver_clear(project) -> bool`. The file: `{state: on|paused, at, session,
since}`, cap 500. `vsdd driver on | pause <decision> | off` (`needs="initialised"`); keys
`driver`, `changed`, `error`:

| Path | `ok`, exit | Values |
|---|---|---|
| `on`, `pause`: written; the same again | true, 0 | the flag; true, then false |
| `off`: removed; absent; a corrupt file removed | true, 0 | `off`; true, false, true |
| `pause`: `resolve_decision` refuses | false, 1 | "no open decision <id>; vsdd status lists them" |
| `on`, `pause` with no marker or no `session_id` in it | -, 2 | `Refuse` |

**3.6 The rule.** Row: `RuleEntry(id="session-briefing", on=(("SessionStart", ()),),
kind="recorder", fail="open", locked=True, summary=<the brief's line>)`. `check(ctx, cfg)` returns
`None` for a non-empty `agent_id`, else one `Context(text)`: `briefing(ctx.root, ctx.session_id,
source, events_dir=main.events_dir_of(ctx.env, ctx.root))`, then the rule's lines (D6), cut at
`RULE_CEILING = 2000` on a line boundary. It logs `EVENT_SESSION_START = "session.start"`
(`source`) and, for source `compact`, `EVENT_COMPACTION_DONE = "compaction.done"` (`trigger` of
the session's newest `compaction.start`, else `""`): module constants of the rule.

**3.7 The launcher.** `find_unmounted` sets `FACTORY_UNMOUNTED=1` when `$d/.git` is a directory
(`d` the start directory) and `refs/heads/factory-artifacts`, or
`refs/remotes/<name>/factory-artifacts` for a `[remote "<name>"]` header of `$d/.git/config`
(`team-core`'s S1; a name with `\` is skipped), is a file under it or ends a line of its
`packed-refs`: `while read` loops of built-ins, each given up silently after 20,000 lines.
`launch.sh` calls it only with no root, no legacy state and mode `brief`, then prints:
"vsdd-factory: this clone has factory state that is not mounted, so the factory gates are off
here. Run /vsdd-factory:setup in this session to mount it." Exit 0; no process, no file.

**3.8 A cleared run** (D10). `run_end(reason="clear")` stores `ended_by: "clear"` with `ended`.
`ended_message(record) -> str`: "run <id> ended <stamp>: the session was cleared (/clear)
while it ran, and a clear ends the session's runs. Run vsdd status for the command that starts the
work again." `run_set(push={"state": str, "error": str})` stores `push`. Its caller is
`FR/row_push_record.py`: `ROWS = (FR.Row("checkpoint", "push", "push_record", fn),)`, `fn(ctx)`
storing those keys of `ctx.push`. The briefing's push line needs a stored `error`.

**Changed promises.** Three keywords with defaults; the callers (`grep`: `survey.py`,
`checkpoint.py`, `locks.py`, `cmd_lock.py`, `liveness.py`) pass none.

## 4. Interfaces this unit needs

**At the base** (each opened). `dispatch.{Command, Reply, Refuse, Invocation}`; `store.{read_record,
write_record, locked, now, parse_time}`, its three errors; `route.next_step`; `mount.{detect,
mount_state}`; `locks.{lock_entries, lock_is_stale, lock_release}`; `commits.flush`;
`cycles.{cycles_open, closure_read, closures_list, read_notes}`; `decisions.{decisions_list,
decision_status, resolve_decision}`; `admission.open_wave`; `story_unit.position`;
`runs.runs_list`; `callers.caller`; `artifacts.{changed_paths, check_paths, registry}`;
`worktrees.{story_path, branch_name, head}`; `project.{main_checkout, read_branch}`;
`gate_evidence.evidence_drop`; `jobs.{list_jobs, prune}`; `events.{EventLog, redact}`;
`config.load`; `Ctx`, `Context`, `RuleEntry`.

**Promises of wave 1** (code at the cut).
`session-rules` 3.1, 3.5, 3.7: `main.events_dir_of(env, root)`, `model.EVENT_SESSION_END`,
`EVENT_COMPACTION_START`, `EVENT_COMPACTION_FLUSH_FAILED`, `runner_helpers.launch(..., project=)`.
`records-locks` P2: `decisions.story_done(project, story)`. `cycles` 3.1, 3.2: `run_removable(project,
run)`, `requests.requests_queued(project)`. `registers-spikes` 3.2: `spikes.spikes_list(project, *,
open_only, named_only)`, entries with `worktree`, `branch`, `recorded`. `init-detect` 3.2:
`detection.unclassed_files(root, config)`. `catalogue` 3.2, D13: `catalogue.index(root)`, the cache
`.factory/local/index.json`, the `max_files` cell. Tests through that code: `tf::repairs`,
`tc::rows`, `tb::lines`.

**Inside the wave** (`RS` 5). Below this unit, met through real code: `survey-plan`
(`FR.Row`, `FR.Ctx`: `tr::push`) and `team-core` (`mount.remote_holders`, its S1:
`tl::agrees`). Hunks: `verdicts-rest`'s `S/steps.py`; in `launch.sh` `lint`'s watchdog and this
unit's `elif` are separate.

**One home.** Read, never retyped: the route; `lock_is_stale`; `story_done`;
`state.retain_runs_days`, `spikes.retain_days`, `jobs.RETAIN_DAYS`; `max_files` from the registry
row; `mount.STATE_BRANCH`. New shared names: those of 3.1 to 3.6 and 3.8, and
`SR.recent_events(events_dir) -> list[dict]` (the two newest daily files). Ties: `tl::agrees` (the
launcher and `detect` answer alike over eight fixture repositories); `tc::commands` (problem
`commands_unset` exactly when route row 13 answers); `tb::table` (the row against
`SP/tables/rules.toml`, the events against `event-types.toml`).

**Facts about tools** (`mktemp -d`, git 2.50.1). The worktree at `.factory` has the admin
directory `.git/worktrees/-factory`. `git worktree remove <path>` with an untracked or changed
file: "fatal: '<path>' contains modified or untracked files, use --force to delete it", 128.
`git worktree repair .factory`: with `.factory/.git` deleted it writes the pointer back and
exits 1; after the repository is moved, 0, and the mount works; with the admin entry gone, 0
and nothing repaired, and `git worktree add .factory factory-artifacts` then fails, 128. So a
repair is judged by `detect`, never by an exit code. The Bash sandbox refuses writes under
`.git/worktrees/` (`topics/state-commits.md`).

## 5. Design decisions

- **D1.** `U/test_state_facade.py` forbids a module named after a flat name: hence `status_report.py`.
- **D2.** One table for every extension (3.3).
- **D3.** `vsdd status` answers in all five conditions (`P3REQ-13`).
- **D4.** `status()` reads files only; what needs git is a check of the command, 10 s each.
- **D5.** Lines drop from the bottom, but never the project, driver and Next lines.
- **D6.** The rule adds four lines, each only when true: the `auto-allow` scope when not `off`;
  another session whose `session.start` is under 30 minutes old with no `session.end`; a
  `compaction.flush_failed` after this session's last `compaction.start`, with the fix; "the event
  log is not writable" when `ctx.log` returns false. The rest of the spec's list stays the core's
  notices.
- **D7.** `P3OPS-19`: the driver line follows the flag naming this session, not a live run.
- **D8.** A note over 200 characters is refused, not cut; one `redact` would change is refused,
  since notes are pushed. `vsdd note` does not flush (`topics/state-commits.md`).
- **D9.** `off` removes the file. `on` and `pause` overwrite another session's flag. No read
  precedes a write, so no lock: each write is whole.
- **D10.** `PR7-3` by D39, answer 18: the lock is released at every session end, as built; the run
  record says why it ended and both refusals say so.
- **D11.** `--fix` never forces and mounts nothing in an `unmounted` clone (`init` does); a mount
  on another branch is `failed`, with the terminal remedy.
- **D12.** `question` is the packet's third line (`packets.render`: `# <id>`, blank, summary), cut
  at 120; else "see the packet".
- **D13.** The unmounted line is `P3OPS-23`'s (question 1).

**5.1 Cannot measure, unexpected input.**

| Case | Result | Test |
|---|---|---|
| `factory.toml` invalid; a closure, decision, lock, run, driver or notes file corrupt; the event directory unreadable | `unreadable` with the path (fix `vsdd driver off` for the flag); never a clean report. An event line that is no JSON object is skipped | `tr::corrupt` |
| A check raises or times out; git is missing | `check_failed` naming the check | `tc::blind` |
| A repair raises; git refuses | `failed` with git's line; nothing removed another way | `tf::failed` |
| An id unsafe as a path segment; a lock entry with no `seen` | Shown as text, never joined into a path; `stale` false | `tr::corrupt` |
| The object over 8,192 bytes; the briefing over its limits; a note of 200, 201 characters | `_fit`; D5; stored, refused | `tr::limits`, `tn::note` |
| The route raises; `briefing` raises inside the rule | `next` human "the route could not be computed: <error>"; the core's fallback | `tr::corrupt`, `tb::crash` |
| `packed-refs` or `config` over 20,000 lines; `.git` a file; a remote name with `\` | Silent | `tl::line` |

A broad `except Exception` stands only in the section loops and `_object`'s part readers, each
returning the problem above.

**5.2 Kill points and shared state.** Every repair observes, then acts; the same command finishes
it. `mount`, one loop: `ready`: `nothing`; else `git worktree repair`, then `mount.mount_state`,
with `detect` after each; still not `ready`: `failed`, the rest `skipped`. `runs`: the directory
is renamed to `local/tmp/run-<id>.<pid>.rm`, then removed; a kill between leaves a `.rm`
directory, which `tmp` removes. A worktree removal killed halfway: `git worktree prune` opens that
repair. `note_add` reads, decides and writes under `flush.lock`.

**5.3 Destructive actions**: the repairs after `mount`, in order. A proof that fails gives `kept`
with the reason (`tf::proofs`).

| Repair | Proof, all of it |
|---|---|
| `lock` | `lock_release(stale=True)`: the store's rule; a live entry stays |
| `story_worktrees` | `story_done`; `project.main_checkout(path)` is the root; `read_branch(path)` is `branch_name(config, story)`; `git worktree remove`, no `--force`. The branch goes (`git branch -D`) only when its head is the closure's `delivery.head` |
| `spike_worktrees` | A recorded ledger entry names it; `recorded` plus `spikes.retain_days` is past; `main_checkout`; no `--force` |
| `runs` | `run_removable`; `ended` older than `retain_runs_days`; no lock entry names it; a real directory directly under `local/runs/` |
| `jobs`, `evidence` | `jobs.prune` as built; `story_done(subject)`, never `_base` |
| `tmp`, `catalogue` | A regular `local/tmp/*.tmp` or a `*.rm` directory, a day old; exactly `.factory/local/index.json`, then `catalogue.index` |

**5.4 Text the unit reads but does not control.** (a) A packet's third line: display only; D12.
(b) Event lines: JSON objects with `type`, `session_id`, `ts`; anything else is skipped; they feed
notices, no grant. (c) `packed-refs` lines `<hex> <ref>` and `config` headers in the launcher
(3.7): an early notice; `detect` measures (`tl::agrees`). (d) The removals parse no git
output: the proofs read pointers
through `main_checkout` and `read_branch`, and git refuses a dirty tree. All closed.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3COV-11` | Spec text only; the four rows exist only in `rewrite/design/`. `SP` has each fact: no `vsdd stale` (`topics/seams-state.md`); ingest ends at decision `spec` (`workflows/ingest.md`); no lessons register (`artifacts/research-report.md`) | `fixed` |
| `P3OPS-19` | The driver line whenever the flag names this session: D7, `tr::driver` | `fixed` |
| `P3OPS-20` | 1, refresh on a step result and on `--run`: built (`liveness.run_of`), `tx::refresh`. 2, the probe: item 68. 3, the lock at a clear: D10, `tx::refusal` | `fixed` |
| `P3OPS-23` | The line on `SessionStart` only, by built-ins: 3.7, `tl::line` | `fixed` |
| `P3REQ-13` | 1, the launcher's line: 3.7. 2, `vsdd status` reports it: D3, `tm::conditions`. 3, the sentences of `hooks-inert.md` and `state-directory.md`: section 2's finding for S1 | `left-for-builder`: "Built here: 1, 2; remainder for S1: 3" |
| `PR7-3` | 1, the lock: D10, 3.8, `tx::refusal`. 2, `topics/run-lock.md`, `records/run.md`. 3, the verdict, `records/workflow-launch.md`: `origin-verdict` (3) | `left-for-builder`: "Built here: 1, 2; remainder for P4: 3" |

Handed by wave 1: retention through `run_removable` (5.3); the remedy `status
--fix` (1.4 row 3); the 40-item warning (`counts`). Not taken, each a row of 3.3 for a later
unit (`RS` 6): `P3OPS-10` part 3, SP-F1. WSR-2 is not built: `artifacts-rule` builds
`Ctx.new_content` at the same time. `left-for-builder`, for H9 in `close-out`: "`purity-advice`
reads `ctx.new_content` for `Edit` and `MultiEdit`".

## 7. Tests

The break follows the last semicolon. The environment is the template's; one project is at
`pro j é`.

| Test | Proves; break |
|---|---|
| `tm::schema` | Every path of 3.1 and 3.2 has every key and validates against `status`; drop `repairs` without `--fix` |
| `tm::plain`, `::conditions`, `::wave`, `::usage` | 1.4 rows 1, 2, 5, 10 through `bin/vsdd`; twice changes no file; `needs="initialised"` |
| `tr::examples` | The position line by hand from `topics/briefing.md`: no cycle; spec open; plan open; a wave at 0, 3 (1 blocked) and 5 of 5; all waves passed; 1 request queued; count a blocked story as delivered |
| `tr::limits` | D5 by hand: 0, 3, 4 decisions (the fourth a count); 2, 3 notes; the worst case (compact, 3 decisions and a count, running, driver on) keeps project, driver and Next in 12 lines; 1,200, 1,201 characters; 12, 13 decisions; 8, 9 spikes; drop Next first |
| `tr::driver`, `::push`, `::corrupt` | D7 (flag on, no lock: the line; another session's flag: none); the push line after a real `checkpoint spec --run` whose push failed, not after `synced` or `team`; 5.1; print the driver line only under a lock |
| `tr::same` | The text of `vsdd status` begins with `briefing()`'s lines; render it a second way |
| `tc::rows`, `::commands` | Each core check silent when clean and, on a seeded fault, its problem and fix; 40, 41 deferred items; the tie; warn at 40 |
| `tc::blind`, `::hub` | 5.1; 1.3; return `[]` from a check that raised |
| `tf::mount` | Pointer deleted, repository moved, interrupted mount: `ready`; another branch: `failed`; both remedies of 3.2 work as printed; trust `repair`'s exit code |
| `tf::repairs` | Each repair of 5.3 done, then `nothing`; the flush commits; `runs` by hand: ended 29, 30, 31 days ago, live, named by a lock entry; add `--force` |
| `tf::proofs`, `::spikes` | 5.3 with each proof failing in turn, nothing touched; skip `main_checkout` |
| `tf::killed`, `::failed` | A kill after a run directory's rename, or with a worktree's directory gone: the next `--fix` finishes. A repair that raises is `failed`, exit 1; later repairs and the flush still run; drop the `.rm` sweep |
| `tn::note` | 3.4's paths and keys; six notes keep five; 200 stored, 201 refused; two processes add a note each and both stay; write without the lock |
| `tn::driver` | 3.5's paths and keys; `vsdd driver off` clears a corrupt flag; write a file on `off` |
| `tb::sources` | Four sources through `run_hook` with the row, and through `launch`: one `additionalContext` with the briefing; `compact` adds its line and `compaction.done`; a subagent gets nothing; brief a subagent |
| `tb::lines` | Each line of D6 present when true, absent when not: 29, 31 minutes, an ended session; a failed flush through the real `compaction` rule; the ceiling; always print |
| `tb::crash`, `::table` | The fallback; the ties; `fail="closed"` |
| `tl::line`, `::agrees` | 3.7 under `sh` and `dash`: loose and packed, local, `origin` and a remote `shared`; no ref, modes `gate` and `notify`, 5.1's row: nothing; the tie; call it in every mode |
| `tx::refusal`, `::refresh` | `SessionEnd` with `clear` through the runner, then a `StructuredOutput` through `step-results` and `vsdd gate red --run`: both name the clear, and `vsdd status` answers; reason `other`: the old text; store every reason |

## 8. Order of work, and what the builder returns

Before: wave 1, `team-core` and `survey-plan` on the stack; seam 2 below. Order: the schemas
and fixtures, `tools/build.py`;
`notes`, `driver`, their commands; `SR`; `SC`, `SF`, `cmd_status`; the rule and its row,
`tools/build.py --check`; 3.8's hunks; the launcher; the spec files. While working: `uv run
--no-sync pytest tests/unit/test_status_*.py tests/hooks/test_status_*.py
tests/unit/test_schema_fixtures.py tests/unit/test_state_facade.py tests/hooks/test_liveness.py
--ignore-glob='tests/cross/*'`. Not touched: section 2's list, the fence, any existing line of a
story-path file. The return: the template's seven items.

**Open questions.** 1 (the user): D24 said silent "except one migration line"; `P3OPS-23` adds a
second, for an unmounted clone. Default: built; a no removes 3.7 and `tl`. 2 (probe): plain
standard output at `SessionStart` reaches the model from a plugin hook; a no makes
both lines the JSON form of `print_down_briefing`. Paths beyond `../ORDER.md`'s
row: asked in the return.
