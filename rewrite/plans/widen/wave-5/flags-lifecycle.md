# Wave 5 plan: `flags-lifecycle` (package F3)

Brief `SP/packages/F3.md` (`SP` = `rewrite/spec`). Spec: `SP/topics/flag-lifecycle.md` (`TOP`, F3's one
file), `SP/tables/{flag-checks,flag-release-checks,decision-kinds}.toml`,
`SP/topics/flag-system-choice.md`. Base: the trunk, `df1669a3`. **Planned against its code**
for what section 4 lists "at the base"; **against promises**, with no code there, for the plans of
section 4's table EARLY CUT and `../wave-4/ORDER.md` (`O4`) 9.3. `RR` =
`RESOLUTIONS-records.md`: its P and L items are normative, as `ORDER.md` 9 corrects them. P2's two
stages are two units (`ORDER.md` 9.1): **this is stage 1**; stage 2 is `flags-approve`
(`flags-approve.md`): H1, the story's `MT.mint`, every test through the real `vsdd decide`.

Paths as `../ORDER.md`. `LC` = `V/flags/lifecycle.py`; `FR` = `S/surveys`; `RW` =
`FR/row_flags_life.py`; `TC`, `SCK`, `PC`, `ST`, `RC` =
`V/flags/{tree_checks,story_checks,plan_checks,settings,records}.py`; `DEC`, `REG` =
`S/{decisions,registers}.py`; `RF` = `G/release_files.py`; `GS` = `G/gate_sweep.py`; `x::n` = `test_n`
in `U/test_flags_lifecycle_<x>.py`. "On":
`ST.state(config.data["flags"]) == "on"`. A removal decision: kind `merge`, id `merge.flag-...`.

## 1. Scope

**1.1 Built by this unit.** F-APPROVE, as the function of a settle check. The flag lines of the `spec`,
`plan` and `release` packets, of the change log and of `vsdd report debt`. A pull request's
Rollback and Feature flags sections. The deferred item of each live temporary flag. The decision
`merge.flag-<stem>`, `cleanup_ready` and the cleanup story. `TOP`, with FS-1 and FJ-6.

**1.2 Already there.** Nothing of F3; `REG.DEBT_ROWS` and `debt.figure` await a row `flags`.

**1.3 Left out, and to whom.** H1 and the cleanup story's id inside a sync: `flags-approve`;
meanwhile `decide` answers `flags=` and `until=` with the base's `bad_key`, and the story is
minted in the mount. A hub's readings per repository:
`hub-deliver` (FJ-7; `ORDER.md` 9.3); meanwhile what `TC` does not measure prints `not measured`
(`rel::unmeasured`), and a cleanup story has no `repo` (`RR` P5). What a flag duty asks of an
agent: `flags-duties` (6); the cleanup story carries its criteria (`rm::story`). A flag whose stem
gives no decision id (D4): a limit, in `TOP`; its item names the ways out (`it::unaskable`).

**1.4 Ordinary use.** Through `bin/vsdd` (a person's command on a pty, as
`U/test_config_set_cmd.py::_run_bin`) and, typed, through `run_hook`. No command, option or shell
text is new: the corpus gains nothing.

| # | Row | Test |
|---|---|---|
| 1 | A `spec` approval with `flags=named`, settled through the helper `settle` (`RR` P2): `values.flags`; the real F-FILL turns flags on. Through `vsdd decide`: `flags-approve` | `ap::paths`, `X` 2 |
| 2 | The same with `flags=decline` and words on `existing`; a plain approval with nothing to confirm | `ap::paths` |
| 3 | `checkpoint spec`, `plan`: the flag lines; no `[flags]`: the base's packet | `pk::spec`, `::plan`, `::off_same` |
| 4 | `checkpoint story` after the owner's delivery: the item, committed; again: no write; after the removal: retired | `it::written`, `::retired` |
| 5 | `story deliver`, `pr` mode: both sections; flags off: Rollback alone | `pr::forms`, `::off` |
| 6 | `checkpoint verify`: the section; `vsdd release`: the change log's lines; `vsdd report debt` | `rel::section`, `::changelog`, `db::rows` |
| 7 | `checkpoint maintain`, a due flag, `human`: one `merge.flag-<stem>`; `approve`: the next run's `new-fix --maintain` writes the story; `reject until=<day>` (the helper): no question before it; `auto`: the story at once | `rm::human`, `::until`, `::auto` |
| R1 | Refused by `settle_check`: `approve` lacking a needed `flags`, or naming another source; `decline` elsewhere, or wordless; `flags` with nothing to confirm | `ap::paths` |
| R2 | Refused by it: `reject` of a removal with no `until`, today, a past or impossible day; `until` on `merge.S-1.01` | `ap::until` |
| R3 | Refused: a cleanup story for a flag not ready, or due by an agent's finding alone; each row of 5.1 | `rm::not_ready`, `::unmeasured_due`; there |

## 2. Files

**New.** `LC` (about 34 KB). `RW` (about 3 KB): `ROWS`, five
`FR.Row`s whose `fn` imports `LC` inside: `flag_items` (checkpoint, after `closure`),
`flag_removals` (checkpoint, after `decide`), `flags_spec`, `flags_plan`, `flags_release` (packet,
after `toolchain`, `estimate`, `assessment`). About 39 KB shipped in all; no file is shortened.
Tests: `U/flags_lifecycle_project.py`, `U/test_flags_lifecycle_{ap,it,rm,pk,pr,rel,db}.py`,
`U/flags_lifecycle_breaks.json`, two files of `X/` (section 4).

**Extended**, each a named hunk for `paths.txt`. Story-path statements: none changed, all
added.
- **H1 `DEC`** is `flags-approve`'s (D2's two `KINDS` cells, the row of `SETTLE_CHECKS`): no
line of `S/decisions.py` or `SP/tables/decision-kinds.toml` is touched here.
- **H2 `D/pr.py::body`** (story path). Added before `lines.append(checks.trailer_line(story))`:
`lines.extend(_more(root, story))`; new `_more` returns `LC.pull_sections(root, story)`. Held by
`U/test_delivery_pr_{cmd,flow,host}.py`.
- **H3 `D/newfix.py::_serve`** (story path; before `hub-deliver`: `RR` P5). A branch added in the
loop, directly before the `try:` that calls `fixstories.fix_units`: `other = _other_writer(root,
cycle, run_id, finding)`; if not `None`: `served_keys.add(key)`, `units.extend(other[0])`,
`lines.extend(other[1])`, `continue`. New `_other_writer(root, cycle, run_id, finding, repo="")`
returns `LC.cleanup(...)`; the file holds no flag word. Held by
`U/test_delivery_governed_newfix.py`.
- **H4 `FR/packet.py::open_unit_decision`.** Added directly before `lines: list[str] = []`:
`detail = {**detail, "_kind": kind, "_unit": unit}` (D10).
- **H5 `RF.SECTIONS`:** the row `("flags", "vsdd.flags.lifecycle:changelog"),`, last.
- **H6 `REG`.** `write_checked = _write_checked`. `DEBT_ROWS` gains `("flags",
_flag_rows)`; new `ROOT_ROWS = frozenset({"flags"})`; in `debt_report` the loop's statement becomes
`result[key] = function(root) if key in ROOT_ROWS else function(closures)`; new `_flag_rows(root)`
returns `LC.debt(root)`.
- **H7 landed tests holding a closed list**, made to read `REG.DEBT_ROWS`:
`U/test_gate_sweep_rows.py::test_debt_examples`; `U/test_registers_ideas_debt.py::test_examples`,
`::test_paths`. `U/test_flags_jobs_m.py::test_not_fixable_meanwhile` patches `cleanup_ready`
where it rests on the module's absence. Others are returned by name.

**Generated.** None: no schema is edited.

**Spec files.** `TOP`: FS-1 (section 6); FJ-6 (`TC.removal`'s states; `flags-jobs` D6, D7); D4 to
D9 and 3.5's debt rows, under their headings; `hub-deliver` adds its passage "At a hub" after.
`SP/tables/decision-kinds.toml` is `flags-approve`'s. Stale elsewhere: FL-1 to FL-6.

**Not touched.** `TC`, `SCK`, `PC`, `G/fixstories.py`, `S/checkpoint.py`, `FR`'s frames, `U/`'s
builders; any other statement of the files above.

**Test support.** `U/flags_lifecycle_project.py`, on `flags_project`, `flags_{story,jobs}_project`,
`survey_build_project`, `sweep_project`, `release_cmd_project`, `delivery_pr_fixtures`; a key
`Legacy Flag é`, a story path with a space. No record JSON by hand; no fixture file.

## 3. Interfaces this unit provides

**3.1 `LC`.** Module level: the standard library only (the hook imports it); any other import
inside its function. `ITEM_ROWS = 8`, `TEXT_MAX = 100`.

**3.2 F-APPROVE.** `confirmation(project, record) -> Confirm(needed, source, decision, error)` (D1),
shared by the refusal and the `spec` packet. `approve_refusal(project, record, choice, values, note,
today) -> tuple[str, str] | None` never raises; `_refusal` builds every pair.
`settle_check(project, cycle, record, choice, values, note, *, now) -> None`, the row of `RR`
P1, raises `StoreRefused(code, text)` for `approve_refusal(..., now[:10])`'s pair.

| Path | Result |
|---|---|
| Any choice but `spec` `approve` and `merge` `reject` | `None`; nothing read |
| `approve`: nothing to confirm and no `flags`; or needed, and `flags` is the source, or `decline` with words on `existing` | `None`: settled as at the base, `values.flags` as typed |
| Needed: no `flags`, another value, `decline` on another source; `decline` without words | `flags_needed`; `note_required`: M1 |
| Not needed, `flags` given | `flags_unasked`, M2 |
| The proposal unreadable (5.1) | `flags_unreadable`, M5 |
| `reject` of a removal, `until` a day after `today` | `None`; `values.until` |
| The same with no `until`, no day, today or earlier; another `merge` with `until` | `until_needed`; `until_unasked`: M3 |

Once `flags-approve` has entered the row, a refusal leaves `settle_decision` as `StoreRefused`,
nothing written: exit 1 and `error: <code>` in a terminal, `R/decisions.py`'s block typed; either
key on another choice is the base's `bad_key`. **To `flags-approve`:** these three signatures,
the six codes, and `U/flags_lifecycle_project.py::settle(project, id, choice, values, note="",
now=None)`: `settle_check`, then `settle_decision` with the two cells set for that call (`RR`
P2); that unit reduces it to the plain call.

**3.3 Removal.** `unit_of(key) -> str | None` (D4). `decision_of(project, key) -> dict | None`:
of the `merge.<unit>` records of every cycle, the one `RR` P6 picks, comparing no time.
`cleanup_ready(project, key) -> bool`: on, and `removal` is `auto` or `decision_of(key)` is
stored `approved`; only `StoreCorrupt` and `ConfigError` leave it. `due(project, run) -> list[dict]`, rows `{key, rel, finding}` (D6); it
raises what `GS.sweep_data` raises.

`open_removals(ctx)`, the row, raises nothing. In a `maintain` run that a lock entry names, while
on and `removal` is `human`, each due flag whose decision is absent, or `rejected` with
`until` passed, gets `packet.open_unit_decision(root, cycle=ctx.cycle, kind="merge", unit=<unit>,
detail=, run=)`, appended to `ctx.opened`; an `open` or `approved` one, or no unit, gets none.
`detail`: `summary` "remove flag <key>: is it on for everyone?"; `decided`: what `TOP` says the
packet gives (and `RR` L3); `recommended`: its three answers as commands.

`cleanup(root, *, cycle, run, finding, repo="") -> tuple[list, list] | None` (`repo`: `RR` P5)
raises nothing; `_served` builds every pair. `None` (the base's writer serves it): `spec_ref` is
not `remove-due`, or `location.path` is no flag record's. `([unit], [])`: in `due(root, run)`
and ready: D7's story written and admitted, or a draft cleanup story of the cycle, neither delivered nor descoped,
admitted again; `unit["fixes"]` is the finding's key. `([], [line])`: not in `due` ("finding
<key>: no measured sweep of this run found flag <k> due"); not ready (M4); a row of 5.1 ("finding
<key>: <text>").

**3.4 The item.** `keep_items(ctx)`, the row; `items(root, config) -> dict` raises nothing, `_kept`
building `{written, retired, problems}` on every path. Nothing while not on, or when no lock entry
names the run. Written (D5): for a record `active`, `live`, `temporary` with no
`deferred/flag-<stem>.md`. Retired by `REG.retire`: an item whose record is `removed`, `dropped` or
`permanent`, by 5.3's proof; any other `flag-*.md` is left. A row of 5.1: a line of `problems`, and
of `ctx.errors`.

**3.5 Text.** Each returns a list and raises nothing: a source that raises is the line `- not
measured: <text>`. `pull_sections(root, story)` (D9). `packet_spec`, `packet_plan`,
`packet_release(root, cycle, detail)`: `[]` unless `detail["_kind"]` is `spec`, `plan`, `release`
(D10); the last is "### Feature flags" and `RELEASE_ROWS` (D8). `changelog(root, cycle, *,
repo="")` (`repo`: `RR` P5): `- Flag <key> turned on (<story>)` or `removed`, one a delivered
story of the cycle with `flag_change`; with `repo` not empty, of the stories whose `repo` is that
member alone. It calls no reader of `TC`.
`debt(root)`, rows `{what, ...}`: a figure of `TC.last` (`bypasses`, `unkeyed`, `defaults`,
`unknown`, with `count`, when not 0); `past-removal` (`flag`, `on`, `decision`); `not-measured`
(`why`). These two give `[]` unless on.

**Messages with a remedy** (`rm::remedies` types M4 and `ap::unreadable` M5, and the refused act
then passes; `ap::paths` holds M1 to M3, which `flags-approve`'s `fa::remedies` types).
M1 "<id> confirms the flag system of <ADR>: `<id> approve flags=<source>`"; on `existing`, "or
`<id> approve flags=decline -- <why>`". M2 "this approval confirms no flag system: `<id> approve`".
M3 "rejecting a flag's removal needs a day after <today>: `<id> reject until=<yyyy-mm-dd>`";
"`until` is for a flag's removal: `<id> reject`". M4 "finding <key>: removing flag <k> waits for a
person: vsdd decide merge.<unit> approve, then /vsdd-factory:maintain". M5 "the flag proposal in
<file> cannot be read (<why>): vsdd gate spec --only flags names the fault".

**Changed promises.** A pull request's body gains a section; `debt_report` a key (H7); the choice
lines of `spec` and `merge` packets the new keys.

## 4. Interfaces this unit needs

**At the base** (opened): `DEC.{decisions_list, decision_open}`; `store.{locked, now,
safe_segment}` (`locked` is re-entrant); `REG.{render_frontmatter, retire}`; `FR.Row`;
`packet.open_unit_decision`; `locks.lock_holder`; `GS.sweep_data`; `artifacts.{next_id, path_for,
check_text, key_of_stem, load_artifact}`; `admission.admit`; `catalogue.context`;
`cycles.{closures_list, cycle_read}`; `gate_evidence.evidence`; `toolchain.TOOLCHAIN_REL`;
`ST.{state, value, overrides, check}`; `RC.{rel_of, state}`; `worktrees.integration_path`.

**EARLY CUT.** `built`: the code must import and run on the tree the unit is cut from.

| Unit (where fixed) | Needed, by name | Cut at; owed at the meeting | Redone if changed |
|---|---|---|---|
| `flags-story` (its 3.1, 3.4) | `SCK.records(project)`; the green record's `metrics.flags`: `key`, `change`, `states`, `moved`, `moved_n`, `on_suite`; `U/flags_story_project.py` | `built`. A `states` value's type is not fixed: an integer prints as it is, a list by its length | `pull_sections` |
| `flags-jobs` (its 3.1, 3.5, D5, D8) | `TC.last(project, gate) -> dict \| None`; `TC.removal(project, config, tree, *, today="")`, rows `{key, rel, state, met, on, measured}`; `TC.NOT_ON`; a due flag's finding: `spec_ref == "remove-due"`, the record as `location.path`, `fixable` only when `LC.cleanup_ready`; `flags_jobs_project.tree` | `built` | `due`; D8 |
| `release` (its 3.5; `O4` 6.1, row 11) | `RF.SECTIONS`, rows `("<name>", "<module>:<function>")`, `fn(root, cycle) -> list[str]`; `release_cmd_project.make` | `built` | H5 |
| `survey-build` (its 3.1, 3.2) | The frames `story`, `verify`, `maintain` run `FR`'s rows; `verify` opens `release` by `open_unit_decision`; `GS.drop_run` not before the step `closure`; `O4` 9.3's clauses | `built`: it is in both trees above | `RW`'s steps |
| `flags-plan` (its 3.1, D11) | `PC.choice(project).metrics["counts"]`; `PC.departures(project, cycle)`, rows `{story, departs, flag, reason}`; F-FILL reading `values.flags`; `flags_plan_project.{proposal, approve}` | The name: `LC._plan_checks()` imports `PC` inside; `pk::*` patch it (`monkeypatch.setattr`). Owed: `X` 2 | two packet rows |
| `wf-maintain` (its 3.6) | Its row after `decide` takes only `merge.<S>` rows out of `ctx.opened` | The name. Owed: `X` 3 | nothing |

This wave's units: `flags-approve` takes 3.2 and D7's writer; `hub-deliver` takes 3.3 to 3.5,
H2, H3 and H5 and changes `LC` and `RW` for a hub (`ORDER.md` 9.3); `team-mint` changes
`REG.register_ideas`, no function of H6; `release-tools` (`RR` L4).

**Earliest cut:** when the builders of `flags-jobs` and `release` are done, from a join of
their two built trees (`ORDER.md` 8).

**Seams.** Real code in this unit's tests: the four units cut at `built`, `gate-sweep` and
`delivery-governed`. Cross tests, written here as `X/test_<unit>__flags_lifecycle.py`, each
skipping with the unit and the promise named: 2
`flags_plan` (the real `fill` after `flags=<source>` and after `decline`, settled through the
helper; both packets); 3
`wf_maintain` (one checkpoint opens `merge.maintain` and a removal decision, each listed once).
F-APPROVE through `team-records`' settle path: `flags-approve`'s test.

**One home.** Read, never retyped: `ST.check`, `TC.NOT_ON`, `TOOLCHAIN_REL`, the stem scheme,
`REG`'s checked write. New shared names: section 3's; `REG.{write_checked, ROOT_ROWS}`; `_kind`,
`_unit`.

**Facts about tools** (Python 3.11.7, outside the repository, on the base's code).
`safe_segment` takes `merge.flag-checkout_v2`; it refuses `merge.flag-Legacy%20Flag` ("is not a
safe path segment") and `merge.flag-a..b`. `check_text` of
`.factory/deferred/flag-a%2Fb.md` printed no problem; `REG.defer_add`'s slug takes neither `_` nor
`%`: hence `write_checked`.

## 5. Design decisions

- **D1. What needs the value.** The toolchain file is among the record's `files`, its `[flags]`
says `enabled = true`, its `decision` is in the record's `accepted`, and no `spec` decision stored
`approved` holds that id in `accepted` with a `flags` value (`flags-plan` D11's set). A later
approval of that record needs none and is refused one.
- **D2. The table's lines.** The landed tie reads a key shown twice as repeating and `-- ` as a
required note: the line shows `[flags=<source>]`, `decline` goes to the row's `note`, `values`
gains nothing. A departure from `D31-4`'s line.
- **D3.** `flags=decline` needs words; the record's `note` keeps them.
- **D4. The unit** is `flag-<stem>` when `safe_segment` takes `merge.flag-<stem>`, else `None`: no
decision, and no second id scheme beside `TC`'s reader. That flag's item says: "No decision can ask
about this flag: remove it with a change request, or make it permanent with /vsdd-factory:author
flag."
- **D5. The item.** Its path is its identity. `title: Remove flag <key>`, `source: flag:<key>` (the
key without control characters, cut at `TEXT_MAX`), `target: unscheduled`, `decided` as `RR` L1
gives it, the same on every clone; no body but D4's line. Kept as 3.4 says (F-FILL's rule):
the flush commits it.
- **D6. Due** is what the run's own measured sweep found: the `remove-due` findings of
`GS.sweep_data(root, run)` whose path is the record of the key `key_of_stem` gives. Decision and
story read it; an agent's step record alone does nothing.
- **D7. The cleanup story** is `LC`'s to write (`fixstories` writes no `flag` key and is closed):
id by `next_id(root, "story", "0")`, file by rename under `locked(root)`, checked by `check_text`,
admitted by `admission.admit(..., admitted_by=run)`; a fix story's frontmatter keys in their order
(`rm::tie`), then `flag`, `flag_change: remove`; kind `fix`; title `Remove flag <key>`; `source`
the finding's key; `TOP`'s four criteria; `repo` as `RR` P5 says. The writer is one function,
`_write_cleanup(root, *, cycle, run, key, finding, repo) -> str` (the id): `flags-approve` adds
its first statement (`MT.mint`: `RR` P3), `hub-deliver` changes `cleanup` and no line of it.
- **D8. The release section:** `RELEASE_ROWS`, nine `(name, fn(view))` in `TOP`'s order, one loop,
`ITEM_ROWS` lines each, then `(and <n> more)`. `requested`: `TC.NOT_ON`'s line alone; off:
nothing. Sources: the cycle's delivered stories (the definitions to apply are their entries, since
F-DEFINITION lets no other story change one: no diff); `TC.removal` over the integration worktree;
`TC.last(root, "release")`, then `"wave"`. A closed story's gates left no lines: a limit, in `TOP`.
- **D9. The body.** Rollback, always: "Revert the commit this pull request merges as." Before it,
for a story behind a flag or enabling one: "Turn the flag <key> off as <runbook> describes under
"Kill switch" (within <n> seconds), then check as "Verify a rollback" describes."; with
`flag_irreversible`, that line. A removal: the revert, and "<key> is removed: turning it off is no
way back". Feature flags, while on, for a story with `flag` or `flag_exempt`: `TOP`'s list, from
the record and the green record; without one, "not recorded".
- **D10.** A packet row sees `(root, cycle, detail)` and four frames open a `spec` decision: the
kind travels in the detail (H4). `spec`: source, the record's id and title, `standard`, `removal`,
`declined`, `PC.choice`'s counts, `ST.overrides`, and M1 or its opposite (`RR` L3). `plan`: a
line a departure.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| Settling: the toolchain file not TOML; `[flags]` failing `ST.check`; `enabled = true` with no `decision` or `source`; a `spec` record corrupt | `flags_unreadable`, M5; the store's `store_corrupt` | `ap::unreadable` |
| `factory.toml` invalid; a record or a story unreadable; `StoreBusy`; a write refused; `GS.sweep_data` raises | Rows: a line of `ctx.errors`. `cleanup`: a line, no story. Text: `not measured` | `it::faults`, `rm::faults`, `rel::unmeasured` |
| A key `Legacy Flag é`, `a/b`, `a..b`, of 240 bytes, with a tab; 30 due flags; 12 flags a release row | The item at its stem, texts cut, no decision (D4); 30 decisions; 8 lines, "(and 4 more)" | `it::odd`, `::unaskable`, `rm::many`, `rel::caps` |
| No green record; `TC.last` is `None`; no integration worktree | "not recorded"; `not measured` | `pr::no_record`, `rel::unmeasured` |

One `except` a row and a text function, for `StoreError`, `ArtifactError`, `ConfigError`, `OSError`,
`SCK.FlagsUnmeasured`; `cleanup`'s also `AdmissionError` and `WorktreeError` (`RR` L2); none
broad.

**5.2 Kill points and shared state.** `items` and `open_removals` read, decide and write under
`locked(root, "flush.lock", 3)`, a rename or a `decision_open` a write; both are stateless, so
after a kill the next checkpoint does the rest (`it::killed`, `rm::killed`). `cleanup` writes the
story, then admits: a kill between leaves a draft the next `new-fix` finds by `flag` and
`flag_change`, and admits. F-APPROVE reads inside `settle_decision`'s lock.

**5.3 Destructive actions.** Retiring an item: its record exists and is `removed`, `dropped` or
`permanent`, and its `source` is D5's for that record; a person's `flag-day.md` stays
(`it::not_ours`). Replacing a decision record: only one read under the lock as `rejected` with
`until` passed (`rm::no_replace`).

**5.4 Text the unit reads but does not control.** All closed. (1) `[flags]` at a settlement, a
grant: `tomllib`, then `ST.check(table, "approved")`, and with `enabled = true` a `decision` and a
`source`; all else refuses; `ap::differential`: a second reader from D1's sentence, 300 seeded
tables. (2) `until`: `\d{4}-\d{2}-\d{2}` that `date.fromisoformat` takes, after today. (3) A
finding: D6. (4) An item: 5.3.

## 6. Findings

- **D31-4** is `flags-approve`'s in the triage: it records `fixed` with the table's lines and
notes (parts 1 to 3). In this unit's outcome file, "Built here": `settle_check` with every
refusal (`ap::*`); the removal decision the `maintain` checkpoint opens (`rm::human`,
`::until`); part 4, no wait at `story deliver`, no decision after a change request
(`rm::removing`).
- **D31-10** (`fixed`). (1) A removal's Rollback is the revert alone: `pr::forms`. (2) `TOP`.
- **D31-9**, held by `flags-story`; its remainder for F3, FS-1, is built here as section 6 of
`../wave-3/flags-story.md` words it: in "The product under review", that plan's D8 in place of
"turns every live temporary flag on", then "The others keep their defaults, and the product's log
names both." Outcome here: "Built here: FS-1".
- **FP-3**, **FJ-6**, `flags-jobs` D8: built (`pk::*`; `TOP`; `rm::human`).

Written here (`extra-widen-flags-lifecycle.json`): **FL-1** (S4, `commands/decide.md`): 3.2's
codes. **FL-2** (F5, `flag-checks.toml`, `flag-system-choice.md`): D1, D3. **FL-3** (S6,
`commands/report-debt.md`): 3.5's rows. **FL-4** (F6, `flag-release-checks.toml`): D6 under
F-REMOVE. **FL-5** (S3, `commands/checkpoint.md`): the `plan` packet's lines; D5's lock rule and
day. **FL-6** (F6, `TC.removal`): `RR` P6.

## 7. Tests

A refusal test first runs its input accepted. The breaks are data,
`U/flags_lifecycle_breaks.json` (for `rewrite/tools/run_breaks.py`): those below first, one at least for each of H2 to H6.

| Test | Proves | Break |
|---|---|---|
| `ap::examples` | D1 by hand: the file not in `files`; no `[flags]`; `enabled = false`; the id not in `accepted`; unconfirmed: needed; confirmed by an approved decision: not; by a `revise`d one, or approved without `flags`: needed | count any approved decision |
| `ap::paths`, `::unreadable`, `::differential` | 3.2's paths by `settle_check` and through the helper (`RR` P2), each code with its text; rows 1, 2, R1; M1, M2, M5; a refusal writes nothing; 5.1; 5.4 | accept any source; an invalid table read as nothing to confirm |
| `ap::until` | By hand, today 2026-12-05: the 4th and 5th refused, the 6th settled; `2027-02-30`; none; on `merge.S-1.01`; M3 | `>=` for `>`; any `merge` |
| `it::written`, `::retired`, `::examples` | 3.4 by hand: planned: none; live temporary: written; permanent, removed, dropped: retired; inherited `unknown`: none; off, or no lock: nothing | write for a planned flag |
| `it::odd`, `::unaskable`, `::not_ours`, `::faults`, `::killed`, `::two_clones`; `rm::faults`, `::killed`, `::no_replace`, `::many`, `::admit_refused` | 5.1; D4's line and its way out; 5.2; 5.3; `RR` L1, L2 | retire by name alone; replace an approved record; `decided` today; catch `StoreError` alone |
| `rm::human`, `::until`, `::auto`, `::removing` | Row 7 through a real sweep, checkpoint, `decide` (a plain `approve`; `reject until=` by the helper), `new-fix`; `O4` 9.3's clauses; an open removal story: no question | open while one is open; H3's branch removed |
| `rm::ready_examples`, `::one_answer`, `::not_ready`, `::unmeasured_due`, `::remedies`, `::story`, `::tie`, `::paths` | `cleanup_ready` by hand: `auto`; `human` with none, open, approved, rejected, and `RR` P6's examples. R3; M4; D7; 3.3's paths | order by `opened`; skip `due`; drop `flag_change` |
| `pk::spec`, `::plan`, `::off_same`, `::kinds` | D10's lines; any other packet is byte for byte the base's | H4 removed |
| `pr::forms`, `::off`, `::no_record`, `::trailer` | D9's four Rollback forms; the counts of a real green record; the trailer last | the flag step for a removal |
| `rel::section`, `::rows`, `::caps`, `::unmeasured`, `::changelog` | D8 by hand, a story a row; `requested`: one line; off: none; H5 through the real `vsdd release` | a turned-on flag listed as new |
| `db::rows`, `::off`, `::figure` | 3.5's rows; H6, H7: `report debt` and the sweep's figure count them | `function(closures)` for `flags` |

**Environment.** The template's and `../wave-3/ORDER.md` 6.4; a job is awaited with `--wait 120`;
no test has a bound in seconds of its own; a child Python starts with `-B`.

## 8. Order of work, and what the builder returns

**Before the start:** section 4's cut; this plan corrected for what the four units cut at `built`
built, for `RF.SECTIONS`' markers and H7's search. **Steps,** each
with its tests: (1) F-APPROVE in `LC`, its tests on `settle_check`; (2) the item, `RW`; (3)
removal, H3; (4) H4, the packets; (5) H2; (6) H5, the release rows; (7) H6, H7; (8) the cross
tests, the breaks table; (9) `TOP`, then `python3 -B rewrite/tools/spec_lint.py`. Then the
measured set once, through the queue, and `tools/check.py static`. Stage 2 of `RR` P2 is
`flags-approve`'s. Story-path code changes: the orchestrating session makes the real
story run before the unit lands.

**Return** the template's seven items; FL-1 to FL-6; section 4's names as built; each changed test
of another unit; the plugin's size and the bytes added.

**Open questions.** 1 (the user). D4: under `removal = "human"` a flag whose key gives no safe
decision id (a space, `%` or `..` in an inherited key) is never asked about: a change request
removes it, or it is made permanent. "Ask anyway": one id rule, a digest of the key, shared
with `TC`'s reader.
