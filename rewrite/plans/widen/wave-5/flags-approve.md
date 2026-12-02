# Unit plan: `flags-approve` (wave 5; package F3, the second of its two units)

Brief `SP/packages/F3.md` (`SP` = `rewrite/spec`). Spec: `SP/topics/flag-lifecycle.md` (`TOP`),
`SP/tables/{flag-checks,decision-kinds}.toml`. The Records group planned `flags-lifecycle` in two
stages (`RR` = `RESOLUTIONS-records.md`, P2); the planning close made them two units (`ORDER.md`
9.1). **This unit is stage 2:** F-APPROVE entered in `vsdd decide` (H1), the table's lines, the
cleanup story's id inside a sync, and every test through the real `vsdd decide`. **Stage 1** is
`flags-lifecycle` (`FL` = `flags-lifecycle.md`): `LC` with F-APPROVE's functions, and everything
else of F3. Base: a join of built trees (section 4); the plan was written against `df1669a3` and,
for what is not on it, **against promises**: `FL` 3.2, 3.3, D7; `TR` = `team-records.md` (3.1,
3.2); `HF` = `team-handoff.md` (3.3). `RR`'s P1 to P3 and L2, L3 are normative, as `ORDER.md` 9
corrects them. Paths as `../ORDER.md`; `LC` = `V/flags/lifecycle.py`; `DEC` = `S/decisions.py`;
`MT` = `vsdd.state.minting`; `fa`, `fm` = `U/test_flags_approve_{decide,mint}.py`; `ft` =
`TH/test_flags_approve_typed.py`; `fa::n` is `test_n`.

## 1. Scope

**1.1 Built by this unit.** `vsdd decide spec approve` takes `flags=<source>` and `decide
merge.flag-<stem> reject` takes `until=<day>`, each judged by `LC.settle_check` as a row of
`DEC.SETTLE_CHECKS`; the lines and notes of the rows `spec` and `merge` of
`SP/tables/decision-kinds.toml`; on a team clone the cleanup story's id is minted inside a sync.

**1.2 Already there** (on the base). `LC.{confirmation, approve_refusal, settle_check}`, tested
as functions, with the helper `U/flags_lifecycle_project.py::settle`; `LC._write_cleanup`, which
mints in the mount; `DEC.SETTLE_CHECKS`, empty; `MT.mint`.

**1.3 Left out, and to whom.** Flags at a hub: `hub-deliver` (team use is refused at a hub, so
`MT.mint` answers `off` there and the mount's mint stands). Nothing else.

**1.4 Ordinary use.** Through `bin/vsdd` (a person's command on a pty, as
`U/test_config_set_cmd.py::_run_bin`) and, typed, through `run_hook`. No command, option or shell
text is new: the corpus gains nothing.

| # | Row | Test |
|---|---|---|
| 1 | `decide spec approve flags=named`, in a terminal and typed: settled, `values.flags`; the real F-FILL turns flags on | `fa::confirm`, `ft::typed` |
| 2 | `approve flags=decline -- <words>` on `existing`; a plain `approve` with nothing to confirm | `fa::decline`, `::plain` |
| 3 | `decide merge.flag-<stem> reject until=<day>`: settled, no question before that day; `approve`: the next run's `new-fix --maintain` writes the story | `fa::removal` |
| 4 | Team use on: A's `new-fix --maintain` writes a cleanup story while B mints a fix story from the same fetched tree: two ids, both files on the remote | `fm::two_clones` |
| R1 | Refused, exit 1 and `error: <code>`: `approve` lacking a needed `flags`, or naming another source; `decline` elsewhere, or wordless; `flags` with nothing to confirm | `fa::refused`, `::remedies` |
| R2 | Refused: `reject` of a removal with no `until`, today, a past or impossible day; `until` on `merge.S-1.01` | `fa::until` |
| R3 | Team use on: a refused approval publishes nothing and lists nothing; a cleanup story whose claim another clone holds; a mint that is not `ok` | `fa::publishes_nothing`, `fm::claim_held`, `fm::refused` |

## 2. Files

**New.** The three test files; `U/flags_approve_breaks.json`. About 1 KB shipped, in hunks.

**Story-path statements that change** (H1, in `DEC`, `team-records`' file; after it, `ORDER.md`
1.1). The `_c(...)` of `KINDS["spec"]["approved"]`: the line `approve [variant=<id>]
[topology=single or split] [flags=<source>]`, `keys` with `"flags": _OPTIONAL`, `values` as it
is (`FL` D2). That of `KINDS["merge"]["rejected"]`: `_c("reject [until=<yyyy-mm-dd>]",
status="rejected", keys={"until": _OPTIONAL})`. Added between the markers of `SETTLE_CHECKS`:
the row `"vsdd.flags.lifecycle:settle_check",`. No statement of `settle_decision` or of its two
callers is this unit's; `hub-deliver` changes `_stale`, another statement. Held, unedited and
passing at the base, by `U/test_{state_decisions,cycles_settlement,delivery_governed_need,
story_ready}.py` and `TH/test_rules_order_decisions.py`.

**Extended, in `flags-lifecycle`'s files,** each a named hunk.
- `LC._write_cleanup`: its first statement, the call of `MT.mint` (3.2). `hub-deliver` changes
  `LC.cleanup` and the readers, no line of this function.
- `U/flags_lifecycle_project.py::settle`: reduced to the plain `settle_decision` call; the tests
  that use it are unchanged and pass.

**Generated.** None: no schema is edited.

**Spec files.** `SP/tables/decision-kinds.toml`, after the batch `co-spec-state`: the lines and
notes of section 6, which the landed `test_kinds_match_the_shipped_table` ties to the cells.
There is no copy of the table under `T/design/` before cutover (`RR` L4). `TOP`: under the
cleanup story, "on a team clone its id is taken inside a sync".

**Not touched.** `S/cmd_decide.py`, `R/decisions.py`, `S/minting.py`, `G/fixstories.py`; any other
line of `DEC` or `LC`; `FL`'s tests.

**Test support.** `U/flags_lifecycle_project.py`; `U/_team_sync.py::{pair,hook}`;
`U/_team_claims.py`. No record JSON by hand; no fixture file.

## 3. Interfaces this unit provides

**3.1 What `vsdd decide` answers.** `FL` 3.2's paths, now through the command. In a terminal a
refusal is exit 1 with `error: <code>` and the message; typed, `R/decisions.py`'s block with the
text; nothing is written and, with team use on, nothing is listed or published. Either key on
another choice is the base's `bad_key`. The tests assert the code, the exit and the message, and
of the reply only that the base's four keys (`decision`, `error`, `message`, `choices`) are
present (`TR` 3.2 adds two).

| Typed | Result |
|---|---|
| `spec approve flags=<the source>`, needed; `flags=decline -- <words>` on `existing`; a plain `approve`, nothing to confirm | settled, exit 0; `values.flags` as typed |
| Needed and absent, another value, `decline` on another source; `decline` without words | `flags_needed`; `note_required`: M1 |
| `flags` given, nothing to confirm | `flags_unasked`, M2 |
| The proposal unreadable | `flags_unreadable`, M5 |
| `merge.flag-<stem> reject until=<a day after today>` | settled, `values.until` |
| The same with no `until`, no day, today or earlier; `until` on another `merge` | `until_needed`; `until_unasked`: M3 |

**3.2 The cleanup story's id** (`RR` P3; T-MINT). `_write_cleanup` first calls `MT.mint(root,
"story", "0", values, render, run=run)`, the import inside the function. `values` is `{"source":
<the finding's key>, "flag": <the flag's key>, "cycle": <the cycle>}`, in that order; `render(id)
-> (rel, bytes)` gives `artifacts.path_for(id)`'s path and the story's text for that id, from
the one text builder `FL` has. The result's `state` decides:

| `mint` answers | Then |
|---|---|
| `off` (team use off; a hub) | The statements of stage 1 run: the mint in the mount under `locked(root)` |
| `ok` true (`minted`, `recovered`) | `id` is the story, its file is in the mount; admission follows as in stage 1 |
| Anything else | `cleanup`'s line `finding <key>: <error> <remedy>`; no story, nothing admitted |

**Messages with a remedy.** M1 to M3 are `FL`'s texts; `fa::remedies` types each remedy as the
refused caller, and the refused act then passes. The mint's remedy is `MT`'s (`fm::refused` runs
it).

**Changed promises.** `decide` takes the two keys; the choice lines of every `spec` and `merge`
packet show them (`FL`'s `pk::spec` and `rm::human` hold the lines that say when each applies:
`RR` L3).

## 4. Interfaces this unit needs

**At the base** (opened at `df1669a3`): `DEC.KINDS` and its `_c`, `_OPTIONAL`; `settle_decision`;
the landed `test_kinds_match_the_shipped_table`.

**EARLY CUT.** Each unit below is code on the tree this unit is cut from.

| Unit | Needed, by name | Fixed in | Redo if changed |
|---|---|---|---|
| `flags-lifecycle` | `LC.settle_check(project, cycle, record, choice, values, note, *, now) -> None`, raising `StoreRefused(code, text)` with the codes `flags_needed`, `note_required`, `flags_unasked`, `flags_unreadable`, `until_needed`, `until_unasked` and M1 to M3, M5; `_write_cleanup(root, *, cycle, run, key, finding, repo) -> str`, called by `cleanup` with no `flush.lock` held; the story's one text builder; the helper `settle(project, id, choice, values, note="", now=None)` | `FL` 3.2, 3.3, D7 | 3.1; 3.2 |
| `team-records` | `DEC.SETTLE_CHECKS`, a tuple between `# >>> settle checks` and `# <<< settle checks`, rows `"module:function"` called `fn(project, cycle, record, choice, values, note, *, now)` after the `not_built` check and before any write; a row refuses by raising a `StoreError`; `settle_check_broken`; `vsdd decide`'s reply with the base's four keys | `TR` 3.1, 3.2; `RR` P1 | H1's row |
| `team-handoff` | `MT.mint(root, kind, group, values, render, *, run="") -> dict` with `ok`, `state`, `id`, `path`, `commit`, `error`, `remedy`; the states `off`, `recovered`, `minted`, `refused`, `busy`, `unpushed`; `render` called after the sync, an exception from it `refused`; `minted` means the file is in the mount; the caller holds no `flush.lock` | `HF` 3.3; `ORDER.md` 9.4 | 3.2 |
| `team-claims` (in `team-handoff`'s tree) | `U/_team_claims.py`; `claim_held`, M-HELD | `../wave-4/team-claims.md` 3 | `fm::claim_held` |
| `flags-plan` | The real `fill` after an approval with `flags` | `FL` 4 | `fa::confirm`'s last leg, which skips, naming `flags-plan`, while `V/flags/plan_checks.py` holds no `fill` |

`hub-deliver` and `team-mint` need nothing of this unit.

**Earliest cut: when the builders of `flags-lifecycle`, `team-records` and `team-handoff`
are done, from a join of the built trees of `flags-lifecycle` and `team-handoff`** (the second
holds `team-records`' and `team-claims'`), the batch `co-spec-state` on it (`ORDER.md` 8).

**One home.** The refusal's rule and texts: `LC`. The row's call: `DEC`. The mint: `MT`. No new
shared name.

**Facts about tools.** None new: `FL`'s.

## 5. Design decisions

- **D1. One hook.** F-APPROVE is one row of `team-records`' table; this unit adds no statement
  to `settle_decision`, to `vsdd decide` or to the rule (`RR` P1).
- **D2. The cells follow `FL` D2:** the line shows `[flags=<source>]`, `decline` goes to the
  row's `note`, `values` gains nothing; every `merge` packet shows `reject [until=<yyyy-mm-dd>]`
  and `settle_check` refuses `until` where no flag's removal is asked.
- **D3. The mint is the writer's first statement,** before `locked(root)`: `mint` syncs and
  pushes, and no file lock is held across a network call.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| The row does not resolve (a renamed function); it raises something that is no `StoreError` | `settle_check_broken`: nothing settled (`team-records`' rule) | `fa::broken` |
| The toolchain file not TOML, `[flags]` failing its check, a `spec` record corrupt, at a typed or terminal settle | `flags_unreadable`, M5; the store's `store_corrupt` | `fa::unreadable` |
| `until=2027-02-30`, `until=tomorrow`, `flags=` empty, `flags=a b` | `until_needed`; the base's grammar refusal; `flags_needed` | `fa::until`, `fa::refused` |
| The mint offline, `busy`, `unpushed`; `render` refused (the text fails `check_text`) | The line, no story, nothing admitted; the next run finds no draft and tries again | `fm::refused` |

No `except` is added.

**5.2 Kill points and shared state.** F-APPROVE reads inside `settle_decision`'s lock and
writes nothing. A kill after the mint's accepted push leaves a file that the next sync brings
in; the next `new-fix --maintain` finds the draft by `flag` and `flag_change` and admits it. A
lost answer is `recovered` by the digest of `values` (`fm::lost`).

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** None new: `FL` 5.4's two grammars, now
reached through `decide`.

## 6. Findings

- **D31-4** (`fixed`; `flags-lifecycle` records its own parts). (1) Row `spec`: H1's line; note
  "`flags` is the proposal's `source`, or `decline` with words after `--` where the source is
  `existing`; required exactly when the approval confirms the flag decision record, and refused
  on any other": `fa::confirm`, `::refused`. (2) Row `merge`, `opened_when`: "; or, where
  `flags.removal` is `human`, the `maintain` checkpoint for a flag due for removal
  (`merge.flag-<stem>`), before a cleanup story is written": `FL`'s `rm::human`. (3) Its line and
  note: "for a removal, approve lets the next maintain run write the cleanup story; reject needs
  `until` and keeps the flag: nothing is merged, closed or descoped": `fa::until`,
  `fa::removal`. (4) Built by `flags-lifecycle` (`rm::removing`), confirmed on the base.
- T-MINT for the cleanup story (`RR` P3) has no ledger id of its own: `fm::two_clones`.

None is written here.

## 7. Tests

A refusal test first runs its input accepted. The breaks are data, `U/flags_approve_breaks.json`
(for `rewrite/tools/run_breaks.py`): those below first, one at least for each cell, the row and
the mint's call.

| Test | Proves | Break |
|---|---|---|
| `fa::paths`, `ft::typed` | 3.1's table, in a terminal and typed: code, exit, message (`RR` P2); a refusal writes nothing | H1's row removed |
| `fa::confirm`, `::decline`, `::plain`, `::refused`, `::remedies`, `::unreadable`, `::broken` | Rows 1, 2, R1; M1, M2, M5, each remedy typed; 5.1 | `flags` required on every approval; the row's name misspelled |
| `fa::until`, `::removal` | By hand, today 2026-12-05: `until=2026-12-04` and `-05` refused, `-06` settled; `2027-02-30`; none; on `merge.S-1.01`; M3. Row 3 through a real sweep, checkpoint, `decide` and `new-fix` | `>=` for `>`; `until` taken on any `merge` |
| `fa::publishes_nothing`, `::unpublished_not_ready` | On `pair`, team use on: a refused approval leaves `sync.unpublished` empty, the record open and the remote unchanged; the accepted twin is listed and published. `RR` P6's example (d), which `FL`'s base cannot run: a removal approved here and not yet published reads `open` through `LC.decision_of`, so `cleanup_ready` is false; published, it is true | The row run after the list is written; `decision_of` reading the record's file |
| `fm::two_clones`, `::lost`, `::refused`, `::claim_held`, `::off` | Row 4 with `hook` holding B's mint until A's push: two ids, no path added twice; 5.2; 3.2's third row, its remedy run; the story written and admitted, B then holds its claim, A's next `new-fix --maintain` answers the line with M-HELD (`RR` L2); team use off: the mount's mint, `MT.mint` answering `off` | Mint in the mount on a team clone; admit after a refused mint |

**Environment.** The template's and `../wave-3/ORDER.md` 6.4; a job is awaited with `--wait 120`;
no test has a bound in seconds of its own; a child Python starts with `-B`.

## 8. Order of work, and what the builder returns

**Before the start:** section 4's cut; this plan corrected for `LC`, `DEC` and `MT` as built.
**Steps,** each with its tests: (1) H1's row and cells, the table's lines: `fa`, `ft`; (2) the
helper reduced: `FL`'s tests again; (3) the mint in `_write_cleanup`: `fm`; (4) `TOP`'s
sentence, `python3 -B rewrite/tools/spec_lint.py`; the breaks table. Then the measured set once,
through the queue (this unit's files, `FL`'s test files, section 2's held tests, the unit set of
`ORDER.md` 1), and `tools/check.py static`. H1 is story-path code: the orchestrating session
makes the real story run before the unit lands.

**Return** the template's seven items; each hunk as built; `FL`'s cross test 2 as it runs on
this tree; the bytes added.

**Open questions.** None: `FL`'s question 1 (D4) is the user's and stands with that unit.
