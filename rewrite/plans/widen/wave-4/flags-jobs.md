# Wave 4 plan: `flags-jobs` (package F6)

Brief `SP/packages/F6.md` (`SP` = `rewrite/spec`). Spec: `SP/tables/flag-release-checks.toml` (`TAB`,
F6's one file), `SP/tables/flag-story-checks.toml` (`TS`), the header of `SP/tables/flag-checks.toml`,
`SP/topics/flag-lifecycle.md`, `SP/commands/gate-{wave,release,sweep}.md`. Base: trunk `5f43473b`;
stack top `plan-base` (`5e0cf9a3`).

**Planned against code** (opened): the trunk for `G/{treejob,gate_wave,fixstories}.py`, `G/checks/`,
`S/{cycles,decisions,store}.py`; the stack top for `flags-core`'s modules, `G/env.py`, `D/newfix.py`,
`S/catalogue.py`. **Against promises** (units not cut): `../wave-3/flags-story.md` 3.1, 3.6, D5,
D6, D8; `flags-plan.md` 3.1, D4, D7; both with the names of `RG4` Q3; `gate-sweep.md` 3.2 to 3.4;
`../wave-3/ORDER.md` 6, 9.6 (`RS`: its P6, P7).
`gate-release`, closed and not on the stack top: its worktree (`b3ea920e`), which holds over its
plan's 3.3, D3, D4, D8. `RG4` = `RESOLUTIONS-gates.md` here; its Q items named below are read
with this plan.

Paths as `../ORDER.md`. `TC` = `V/flags/tree_checks.py`; `SCK`, `PC`, `ST`, `RC` =
`V/flags/{story_checks,plan_checks,settings,records}.py`; `TJ` = `G/treejob.py`; `GW`, `GR`, `GS` =
`G/gate_{wave,release,sweep}.py`; `MEM` = `.factory/local/flags-checks.json`; `<x>::<n>` = `test_<n>`
in `U/test_flags_jobs_<x>.py`. "On": `ST.state(config.data["flags"]) == "on"`.

## 1. Scope

**1.1 Built.** `TC`: the whole-tree forms of F-REGISTERED, F-INTERFACE, F-USED, F-DEFINITION and
F-DEFAULT, with F-RUNBOOK and F-REMOVE, as one `treejob.Check` named `flags`, a row of `gate wave`,
`gate release` and `gate sweep`; F-RUNBOOK also as the row `runbook` of the release gate's `baseline`
check. Its evidence, kept per job in `MEM`, with a reader. The computed `on` and "removal condition
met". The flags a started product was given, in its job record (`D31-9`).

**1.2 Already there.** Nothing of F6: each gate's `DESIGN_CHECKS` names `flags` as `not built yet`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The cleanup story, `flags.removal`'s rule in `story new-fix --maintain`, `merge.flag-<stem>`, the release packet, `report debt` | `flags-lifecycle` (5), with 3.5 | A due flag is never `fixable` (D8): the real `story new-fix --maintain` writes it no story (`m::not_fixable_meanwhile`) |
| F-CHOICE in the sweep | Built: through `gate spec --full` (`../wave-3/RESOLUTIONS.md`, WC3-15) | A finding of `spec`, in no `fixable` (`g::choice_in_spec`); open question 1 |
| A hub: the forms per repository | `hub-run` (5): FJ-7 | The check fails "cannot measure: in a hub", decided as N1 says (`r::hub`) |
| A state-API home for "the cycle that delivered a story has closed" (FC-2) | `close-out` (6) | `TC.story_released` (D6), on `cycles`' public readers (`m::released`) |

**1.4 Ordinary use.** W1, W2 through `P/bin/vsdd`; the rest through `dispatch.main` and a real job.

| # | Row (the file that leads to it) | Test |
|---|---|---|
| W1 | `gate wave --wave W-01 --run R` (`SP/workflows/wave.md`): flags off, the result as at the base; on, a clean tree passes | `g::wave_off`, `::wave_on` |
| W2 | `gate release --only baseline`, then `gate release --run R` (`verify.md`); again: served | `g::release` |
| W3 | `gate sweep --run R` (`maintain.md`) over reads around the interface: findings, `fixable`; `--only flags` on both gates | `g::sweep`, `::only` |
| W4 | `env start --subject W-01`, flags on and off | `v::record`, `::off_same` |
| W5 | The corpus with `flags-jobs-1`, `-2` (the clerk, root): `vsdd gate release --only flags --run r-1 --wait 540 --json`; so `gate sweep` | `TH/test_ordinary_commands.py` |
| R1 | Refused: each refusing clause of 3.3 in each job it names, beside the same tree accepted | `r::clauses`, `b::clauses` |
| R2 | Refused: each row of 5.1 | there |

No shell text is read.

## 2. Files

**New.** `TC`: about 27 KB shipped (`G/checks/mutation.py`: 21,455 bytes; `V/flags/settings.py`:
19,895), about 29 KB with the hunks; no file is shortened to fit. `U/flags_jobs_project.py`;
`U/test_flags_jobs_{r,b,m,e,g,v}.py` (rows, runbook, removal, evidence, gates, env);
`U/fixtures/schemas/job-record/{valid_product-flags,invalid_product-flags-on}.json` with its
`.expect.txt`. No cross test here: `X/test_flags_jobs__hub_gates.py` is `hub-gates`' (N1).

**Extended**, each a named hunk asked for `paths.txt`.
- `GW`: the line `("flags", "vsdd.flags.tree_checks:CHECK"),` directly above `# <<< wave checks`.
- `GR`: `("baseline", "runbook", "vsdd.flags.tree_checks:RUNBOOK"),` after the `docs` row;
`("flags", "flags", "vsdd.flags.tree_checks:CHECK"),` above `# <<< release checks`.
- `GS`: `("flags", "vsdd.flags.tree_checks:CHECK"),` above `# <<< sweep checks`.
- `G/env.py`: new `_flag_record(root, config, subject, worktree) -> dict`, returning
`TC.product_record(...)`, imported inside. **The one story-path statement, added; none is
changed:** in `_launch_locked`, directly after `record = _product_record(...)`:
`record.update(_flag_record(root, config, subject, worktree))`. Held by `U/test_env.py`,
`U/test_cmd_env.py`, `U/test_jobs_rest_{loop,schema}.py`, passing at the base, unchanged.
`hub-gates` (5) changes other statements of the function and is second (`RG4` Q4).
- `P/schemas/job-record.schema.json`, the product branch: `flags`, not required: a closed object
requiring `on` (at most 8 strings of at most 100 characters) and `on_n` (an integer, 0 or more),
"Written by env start while flags are on: the flags the override variable turned on (F-KEY)".
- `TH/cases/ordinary-commands.toml` (additive): W5's two entries.
- **Landed tests that pin a list** (each hunk reads the tree it judges): four files of
`gate-wave` and `wave-checks`, four of `gate-release`, three of `gate-sweep`. The list, by file,
function and assertion, is in `RG4` Q4, beside `hub-gates`' hunks in
three of the same files; `hub-gates` is second and takes this unit's version. Any other test that
pins these, or writes a release record by hand, is found by `grep` at the cut and returned by name.

**Generated.** `tools/build.py` after the schema edit; `--check` clean.

**Spec file.** `TAB`. Header: the module's name; D1, D2 and 3.4's keys as the three jobs' evidence.
F-RUNBOOK: `runs` gains D9's sentence, `refuses` D10's. F-REMOVE: D5's key in place of
`code:<record path>:remove-due`; D6, D7, D8; "a row returns at most 20 findings a sweep, in path
order, and counts the rest". Stale elsewhere: FJ-1 to FJ-7.

**Not touched.** `SCK`, `PC`, `ST`, `RC`, `GR.ROUTES`, `GS.NO_TREE`, `SW/spec.py`, `D/`, `U/`'s
builders; any other statement of `GW`, `GR`, `GS`, `G/env.py`.

**Test support.** `U/flags_jobs_project.py`, on `wave_project`, `flags_project`,
`flags_story_project.product`, `release_project`, `sweep_project`: `tree(tmp_path, *, gate, files, records,
stories, flags)` gives a root with flags on, a delivered wave and a scope for `gate`; one file is
`src/sp ace/é.py`, one key `Legacy Flag é`.

## 3. Interfaces this unit provides

**3.1 `TC`.** Module-level imports: the standard library and `vsdd.gates.treejob`; any other inside
the function that calls it. `CHECK = TJ.Check("flags", …)` and `RUNBOOK = TJ.Check("runbook", …)`,
with no command and no `fix_group`. `NOT_ON = {"off": "flags are off", "requested": "flags requested,
flag system not chosen"}`. `FORMS`: rows `(id, gates, fn)`, the one table `measure` loops over.
`measure(scope, *, today="") -> Measured(failures, findings, fixable, evidence)` writes nothing and
raises for nothing a project holds. `REFUSED_MAX = 8`, `SWEEP_MAX = 20`, `PLACES_MAX = 50`. Both
`due` functions read `scope.config` alone, never the tree: `GR.standing` stamps from them
outside a job, the tree at any commit.

**3.2 The row, in each job.** `_outcome` alone builds the `Outcome`; exit codes and result keys are
each gate's. `RUNBOOK` is F-RUNBOOK alone: no metrics, no `MEM`.

| Path | `due` | `failures` | `findings` | `metrics` |
|---|---|---|---|---|
| Not on | `NOT_ON[state]` | - | - | none (`skipped.flags`) |
| On, every clause held | `""` | `[]` | wave, release: `[]`; sweep: 3.3's last column | 3.4; the sweep adds `fixable: [keys]` |
| A clause refuses | `""` | one line a clause: `flags: <row>: <n> …: <first three>` | one a subject, `REFUSED_MAX` a clause | the same keys |
| A row of 5.1 (`MEM` not written: M4 beside the measured answer) | `""` | `flags: <row>: cannot measure: …` | one | the same keys; `unmeasured` says it |

**3.3 The clauses.** A finding is `TJ.finding(scope, "flags", …)`, `code` and `implementer` unless
said; `severity` by D4, set on the returned dict (`TJ.finding` writes `high`; `TJ` is not
edited); `clause` is `<row>.<code>:<subject>`, for F-REMOVE the code alone.

| Row (jobs) | Refuses; the finding's path | Sweep only, no failure line |
|---|---|---|
| F-REGISTERED (3) | A keyed read whose key has no record, or whose record is `dropped` or `removed`; the read's file | - |
| F-INTERFACE (3) | Nothing | Each unmarked bypass outside the interface (D3); fixable |
| F-USED (3) | A record `active` and `live` that no keyed read names and, if `inherited`, no bypass match with group `key`; the record | - |
| F-DEFINITION (3) | An entry whose key has no record (`story-writer`); the definitions file | - |
| F-DEFAULT (3) | Nothing | Each key that counts by D11; fixable |
| F-RUNBOOK (sweep; `runbook` in release) | `missing`, `kill-switch`, `verify-rollback` (D10): `docs`, `technical-writer`; `flags.runbook` | The same finding is fixable |
| F-REMOVE (sweep) | Nothing | `remove-due`, fixable by D8; `remove-not-on`, `lifetime-unknown`: `traceability`, `story-writer` |

**3.4 The evidence**, built by `evidence()` alone, every key on every path: `rows` (ids that ran);
`files`; `reads: {keyed, unkeyed}`; `unkeyed_at` (`<path>:<line>`, `PLACES_MAX` at most); `bypasses`;
`defaults`; `unknown` (inherited records of `type` or `lifetime` `unknown`); `refused: {registered,
used, definition, runbook}`; `remove: {due, not_on, unknown, held, removing}`; `unmeasured` (8 lines
of 100 characters), `unmeasured_n`. Compact, it stays under `SCK.EVIDENCE_BYTES` (`RS` P7):
`unkeyed_at`, then `unmeasured`, lose entries from the end. `unmeasured` holds `fallback not measured
at <n> reads` (`TS`), `on state not measured` (`TAB`), `removal stories not built yet` (D8).

**3.5 Readers** (for `flags-lifecycle`). `last(project, gate="") -> dict | None`: `MEM`'s entry
`{gate, subject, sha, at, passed, flags}` for the gate, else the newest; `None` with none;
`StoreCorrupt` for a file that is not `{schema: 1, checks: {…}}`. `story_released(project, story)
-> bool` (D6). `on(project, key, *, entries=None) -> tuple[bool, bool]`: on, measured. `removal(project, config,
tree, *, today="") -> list[dict]`: `{key, rel, state, met, on, measured}` a live record not
permanent; `state` is `waiting`, `not-on`, `held`, `removing`, `due` or `unknown`. These raise
`StoreCorrupt`, `ArtifactError`, `SCK.FlagsUnmeasured`. Taken from `flags-lifecycle`:
`vsdd.flags.lifecycle.cleanup_ready(project, key) -> bool` (D8).

**3.6 The job record.** `product_record(root, config, subject, tree) -> dict`, never raising: `{}`
when `config` is `None` or flags are not on; else `{"flags": {"on": [keys], "on_n": n}}`: the keys
set `true` in the override variable `SCK.product_env(root, config, subject, tree)` returns, sorted, 8
names cut at 100 characters, `on_n` their total; no JSON object there gives `[]`, 0. The key joins
the record before `_launch_locked`'s size bar (`RECORD_CAP - RECORD_HEADROOM`), so an oversize record
is the base's refusal; the launch calls `product_env` again for the environment.

**Messages with a remedy**, each applied in its test, after which the check passes. M1 "flags: <row>:
cannot measure: flags.<key> is empty: an approved proposal sets it, or a person writes it under
`[flags]`". M2 "flags: F-RUNBOOK: <path> has no heading containing `Kill switch` with text under it"
(so `Verify a rollback`, and "<path> is missing"). M3 "flags: F-DEFINITION: <file> defines <key>,
which has no record: record and read the key, or a story that withdraws the flag removes the entry".
M4 "flags: the evidence could not be kept (<code>): run the gate again".

**Changed promises.** `GR.required(route)` and `standing(…)`'s `required`, `checks` gain `flags` for
every route but `trivial`, `hotfix`, `bugfix`: an earlier record is not `complete` until `gate
release --run R` measures it (flags off: passed with its reason, `gate-release` D8). Both `--only`
gates take `flags`. An earlier wave record is measured once more (`GW._cached`). Callers at the cut
(`survey-build`'s verify close, `release`, the `verify` script) need no code.

## 4. Interfaces this unit needs

**At the base** (opened): `TJ.{Check, Outcome, Scope, finding}`; `GW.CHECKS` and its markers;
`gatelib.tracked_of_class`; `ST.state`; `RC.{state, rel_of, removes}`;
`catalogue.context` (`.stories`, `.story_done`); `cycles.{cycles_dir, closure_read, cycle_read,
cycle_close}`; `decisions.decisions_list(project, *, kind=)`; `store.{now, locked, read_record,
write_record}`; `env._launch_locked`; `newfix._measured`, which serves only a finding whose key is
in `fixable`.

**Promised; real code in section 7's tests after the cut.** `SCK`: `reads` and `bypasses(tree, config,
*, added=None, repo="", rev="") -> Found(items, problems)`; `entries(tree, config, repo="") ->
Entries(by_key, outside, problems)`; `records(project)`; `marked_lines`; `product_env`; `MARKER`;
`FlagsUnmeasured`. `PC.required_empty(config, keys)`. `artifacts.headings`. `GR.ROWS`; `GS.CHECKS`,
its wrapper reading `Outcome.metrics["fixable"]`, `sweep_data`. **And, by `RG4` Q3** (carried into
both units' launch notes: `ORDER.md` 6.4): `SCK.Item(path, line, key, fallback)`;
`SCK.Entry(path, line, key, value)`; `SCK.normal(value) -> str`; `PC.remove_when(text) ->
tuple[str, str]`; `flags_story_project.product`. One not public at the cut is reported, and the
close sanctions a public alias in its owner's file: no second reader is written.

**Seams.** **N1, a hub** (`RG4` Q1; `ORDER.md` 6.1, row 5). The row tests
`getattr(scope, "repo", "")` before it loads the root's own file,
`config.load(<scope.root>/.factory/factory.toml)`; it never decides from `scope.config`, which
in a member's run is a view that reads `single`. `scope.root` stays the hub's root in a
member's run. `hub-gates` (5), After this unit, adds `TJ.Scope.repo`, sets it to the member's
name, is second, and writes the direct test `X/test_flags_jobs__hub_gates.py`; the
per-repository form is FJ-7's (`hub-run`). Its hunks in `GW`, `GR`, `GS` are other statements
than the row lines; `job-record` has one editor a wave, this unit. `origin-refusals`: these tests write caller markers only
through the closed builders of `RG4` Q7. Provided to `release` and the Workflows group: 3.2 and
the changed promises.

**One home.** Read, never retyped: `RC`'s forms, `SCK`'s marker and caps, the heading reader,
`TJ.finding` with its key cutter, `newfix.kind_of`. New shared names: `TC`'s of 3.1, 3.5, 3.6 and
`headed`; `MEM`; `lifecycle.cleanup_ready`.

**Facts about tools:** two, in `RG4` section 6, moved unchanged.

## 5. Design decisions

- **D1. One check, one table, in the job's process.** `judge` calls `measure`, which loops `FORMS`
for `scope.gate` over `scope.tree`: the integration tree at `scope.head` in all three jobs.
- **D2. The evidence travels with the frame and in `MEM`:** `metrics.checks.flags` in the wave and
sweep results and the wave record; `MEM` for all three, the only place a release measurement's
counts are. No statement of a gate is edited.
- **D3. A marked bypass on a whole tree.** `SCK.bypasses` gives every match (`RS` P6); `TC` leaves
one out when the line of its start, or the line before, holds `SCK.MARKER` and text after it:
`TS` F-INTERFACE counts "unmarked matches". `gate plan`'s count (`flags-plan` D6) holds the marked
ones too: FJ-1.
- **D4. Findings.** Refusals in every job; a finding with no failure line only in the sweep: a wave
puts every finding of a failing check in its fix story, a release routes each to a fix. Order:
path, line, key. Severity, a fix story's criticality: refusals `high`, the sweep's other `code`
findings `medium`, its `traceability` ones `low`.
- **D5. Keys** are `TJ.finding`'s (`code:<record path>:sweep/flags.remove-due`); a reader takes
`spec_ref == "remove-due"` and `location.path`.
- **D6. The removal condition.** The day is UTC, `store.now()[:10]`. `date:<d>`: met from `<d>` on.
`after:<story>`: `story_released(story)`: a cycle directory holds its closure with
`delivery.merged_sha`, and that cycle's record holds `closed` and a `version` that is not empty (a
dropped cycle closes with none: D39). `after:<epic>`: its directory has a story not `dropped`,
and each such story is released.
- **D7. `on`.** A released story names the key with `flag_change: enable`, and the entry's captured
`value`, where there is one, differs from the record's `default`. With none: on by the story alone,
`measured` false.
- **D8. `fixable`** (sweep): the bypass, default and runbook findings; `remove-due` only when
`vsdd.flags.lifecycle.cleanup_ready(project, key)` is true. Until `flags-lifecycle` ships the
module nothing is, and `unmeasured` says so: a fix story without `flag_change` cannot remove an
entry (green's F-DEFINITION), and `removal = "human"` wants a decision first.
- **D9. Routes.** `GR.ROUTES` is not edited: F-RUNBOOK runs where the route keeps the baseline whole
(not `trivial`: D40, answer 3), `flags` where it keeps every check.
- **D10. F-RUNBOOK.** `flags.runbook` is a relative path with no `..`, a regular file of the tree,
read as UTF-8 with `replace`. `headed(body, phrase)` is `flags-plan`'s D4 with "contains": a
heading outside code fences whose text contains the phrase, case ignored, and under it a line
neither blank nor a heading, before the next heading of its level or above.
- **D11. F-DEFAULT.** A key with a captured fallback counts when those, through `SCK.normal`, are
not one value, or that value is not the record's `default`, or the record has none. Reads that
captured none are `unmeasured` (`fallback not measured at <n> reads`), never a finding (`TS`
F-DEFAULT, `runs`).

**5.1 When it cannot measure, and input it does not expect.** Each fails the check, with one finding
(`spec`, `architect` for a configuration cause; else `integration`, `devops`).

| Input | Line after `cannot measure:` | Test |
|---|---|---|
| `read_patterns`, `bypass_patterns`, `interface` or `definitions` empty (`runbook`, for its row); no tracked `source` file | M1; "no file of class source in the tree" | `r::unmeasured` |
| `problems` of `reads`, `bypasses`, `entries` (a file stopped or unreadable, a pattern, the scanner) | the problem, naming the file | same |
| `StoreCorrupt`, `ArtifactError`, `FlagsUnmeasured`, `GitError`, `OSError` from records, stories, closures, decisions; `ConfigError` from N1's read | the exception's text | `r::store_faults` |
| `remove_when` outside D6's forms or naming no story or epic; a rejected `merge.flag-<stem>` whose `until` is no day | the key and the text | `m::unreadable` |
| The runbook path absolute, with `..`, a directory or a link | refused as `missing` | `b::paths` |
| The root's own file says `hub`, or `scope.repo` is set (N1); a gate with no row of `FORMS` | "in a hub"; "no form for gate <x>" | `r::hub`, `::unknown_gate` |
| A key `Legacy Flag é` or `a/b`; a file `sp ace/é.py`; 300 bypasses; 60 unkeyed reads | Measured: keys carried or in digest form, caps, counts | `r::odd_names`, `::caps` |
| `MEM` busy or unwritable; corrupt | M4; replaced | `e::busy`, `::corrupt` |

One `except` in `measure`, for exactly the classes of row three; none broad.

**5.2 Kill points and shared state.** One write: `MEM`, read, changed and written under
`locked(root, "flags-checks.lock", wait=3)` by `store.write_record(MEM, obj, cap=6000)`, after
measuring. A kill before it leaves the earlier entry (`e::kill`); two jobs keep both entries
(`e::two_writers`). The job record: the base's writes.

**5.3 Destructive actions.** None: `MEM` is the tool's own file, at a fixed path; a corrupt one is
overwritten whole (`e::corrupt`).

**5.4 Text the unit reads but does not control.** All closed.
1. The runbook's headings: a grant (the baseline passes). Grammar D10; all else refuses.
`b::differential`: a second reader by regular expression, 300 generated bodies.
2. The marker on a tree's lines: it excuses a count and a sweep finding. Grammar D3; all else counts.
`r::marked_tie`: over 200 generated files, each added whole by one commit, `TC` marks the places
`SCK.marked_lines` gives.
3. `remove_when`, `until`: D6's forms, once `PC.remove_when` took the text; `until` is
`\d{4}-\d{2}-\d{2}` and a real day; else 5.1. Product files are read by `SCK` alone.

## 6. Findings

No triage entry names the unit. By `../wave-3/ORDER.md` 9.6 and section 6 of `flags-story`'s plan:
- **D31-9**, held by `flags-story` until it closes; its parts 1 to 3 (the rule, F-KEY's cell, the
test) are that unit's. (4) The key in the product's job record: `v::record`. (5) Its `job-record`
property: `v::schema`. This unit's outcome file records "Built here: 4, 5".
- **FC-2** (`WB-flags-core-6`, `close-out`'s): `on` and `story_released` are built here (D6, D7);
the home in the state API stays `close-out`'s.
- **GS-4**, **WC3-15**: 1.3's second row.

Written here (`extra-widen-flags-jobs.json`), each with its text in `RG4` section 4. **FJ-1** (F2,
`TS`): the evidence's names; the two bypass counts (D3). **FJ-2** (F5, `flag-checks.toml`): the
three jobs' row; F-CHOICE's form. **FJ-3** (G1, `records/job.md`): `flags` (3.6). **FJ-4** (S1,
`topics/state-layout.md`): `MEM`. **FJ-5** (G6a, G6b, G7): a served pass does not see a flag
record changed since; the command pages. **FJ-6** (F3, `topics/flag-lifecycle.md`): 3.5. **FJ-7**
(G7, a hub unit): the per-repository form of N1.

## 7. Tests

A refusal test first runs the same tree accepted. `r::clauses` and `b::clauses` take one row a clause
of 3.3 and a job; the break is that clause's check removed.

| Test | Proves | Break |
|---|---|---|
| `r::paths` | 3.2 in the three scopes: 3.4's keys and types on every path; findings valid; the real `GW.work` writes a wave record with the evidence at its maxima | drop a key when unmeasured; no cut |
| `r::clauses`, `::examples` | 3.3, M3's remedies. F-USED by hand: live, read keyed: held; new, read only by a bypass: refused; inherited, so read: held; `planned`, `dropped`, `removed`: not expected; permanent: expected. D11: `"False"`, `false`: one value; `true`, `false`: counts; another default; no default; none captured: `unmeasured`, no finding | count a bypass for a new flag; expect a planned flag; compare raw; count a key with no fallback |
| `r::marked`, `::marked_tie` | D3 by hand: on the line; the line before; two before: counted; no reason: counted. 5.4 | read the match's line only |
| `r::caps`, `::odd_names` | 25 bypasses: 20 findings, `bypasses` 25; 9 unrecorded keys: 8 findings, one line, `refused.registered` 9; 60 unkeyed: at most 50 places, under 1,200 bytes. The real `fix_units` serves `Legacy Flag é` | no cap; the key raw |
| `r::unmeasured`, `::store_faults`, `::hub`, `::unknown_gate` | 5.1; M1's remedy written, then measured. A hub in both forms of N1: the root's layout `hub`; a scope whose `config` is a single-layout view, with `repo` set, also with no file at its root | pass on `problems`; read the layout from `scope.config`; load before testing `repo` |
| `b::clauses`, `::examples`, `::paths`, `::differential` | D10 by hand: missing; both with text: held; one without; text under a sub-heading only: held; fenced; lower case: held; `## Kill switch procedure`: held; the heading last. M2's remedy | equality for contains; a blank line as text |
| `m::when_examples`, `::released` | D6 by hand: the day before, the day, after; a story's cycle open, then closed by `cycle_close` with a version; delivered into a cycle then dropped and closed: not released; an epic with one of two released, both, one dropped, all dropped; an unknown id | `>` for `>=`; delivered for released; closed for released; skip the dropped |
| `m::due_examples`, `::on_examples` | `TAB`'s sentence, a state a row: not met; met, not on; due; `until` tomorrow: held; today: due; an open removing story; a delivered one, a permanent flag: not listed; `lifetime: unknown`. D7: an enable story's cycle open, then closed; the value still the default; none captured | drop a condition; on from delivery alone |
| `m::findings`, `::not_fixable_meanwhile`, `::ready`, `::unreadable` | F-REMOVE's row; D8: with no module the real `story new-fix --maintain` over real sweep data writes the bypass's story, none for the due flag; with one set by `monkeypatch.setitem(sys.modules, …)` the key is `fixable` | always fixable |
| `e::last`, `::kill`, `::two_writers`, `::busy`, `::corrupt` | `last`'s three paths; 5.2, a raise before the write, then the next run; 5.1's last row, M4's remedy | write outside the lock; `None` for a corrupt file |
| `g::wave_off`, `::wave_on`, `::wave_fix_unit` | W1; a refusing tree fails the gate and its fix unit's story holds the finding | the row line removed |
| `g::release`, `::routes`, `::only` | W2, W3: a missing runbook fails the baseline, nothing else runs; `hotfix`: `runbook`, not `flags`; `trivial`: neither; `standard`: both; `last("release")` has the counts; `GR.standing`, flags on, gives the same stamps with the integration tree at another commit | the row under another check; a `due` that reads the tree |
| `g::sweep`, `::choice_in_spec` | W3 through the real `GS.work`: `fixable` holds the bypass, default and runbook keys; valid `sweep-data`; 1.3's second row through the real `gate spec` | `fixable` in the wave |
| `v::record`, `::off_same`, `::cap`, `::schema` | 3.6: a real product prints its environment; the record's `on` are the override's true keys; off, the base's keys; an oversize record refused as at the base; the fixtures | another subject; the key after the bar |

Also section 2's landed tests.

**Environment.** The template's and, for W1 and W2, `../wave-3/ORDER.md` 6.4. Jobs are awaited with
`--wait 120`; `v::record` waits 60 s at most. While working: the `pytest` line of `RG4` section 6.

## 8. Order of work, and what the builder returns

**Before the start:** `flags-story`, `flags-plan`, `gate-release`, `gate-sweep` on the trunk; this
plan corrected for `RG4` Q3's names, for `flags-story`'s hunk in `G/env.py`, and for `GR` and `GS` as built.
**Steps:** (1) the schema property, its fixtures, `tools/build.py`; (2) the readers (`b`, `m`); (3)
the rows and the evidence (`r`); (4) `MEM` (`e`); (5) the four row lines and the landed tests' hunks
(`g`); (6) `G/env.py` (`v`); (7) the corpus entries; (8) `TAB`, then `python3 -B
rewrite/tools/spec_lint.py`. Then the whole suite once with `--ignore-glob='tests/cross/*'`,
`tools/check.py static`, `tools/build.py --check`. **Not to be touched:** section 2's list. The unit
adds a statement to story-path code: the orchestrating session makes the real story run from its
worktree before it lands.

**Return** the template's seven items; FJ-1 to FJ-7 in `extra-widen-flags-jobs.json`; each name of
`RG4` Q3 as built; each changed test of another unit, by name.

**Open questions** (for the user; no probe).
1. F-CHOICE in the sweep. The brief says "advisory"; as wave 3 closed it, a refusal fails the sweep's
`spec` check like any finding of the locked set. "Fails nothing" would be one function here and
one statement in `SW/spec.py`.
2. A definition entry no code reads, as an ingest may leave, fails every wave gate (F-DEFINITION),
and the gate's fix story cannot remove it: green refuses a story without `flag_change`. Built as
the table says, with M3; "count it as debt, a sweep finding" would make the row a count.
