# Unit plan: `team-mint` (wave 5; package M3, the third of its three units)

Brief `SP/packages/M3.md` (`SP` = `rewrite/spec`); its row T-MINT
(`tables/work-claim-checks.toml`); `records/clone.md` (`unknown`, `settled`, `request`). Made a unit
at the planning close of wave 5 (`ORDER.md` 9.1, 9.4): T-MINT at the five minting sites that
`team-handoff` leaves in the mount. **Base:** `team-handoff`'s built tree, which holds
`team-records`' and `team-claims`'. The plan was written against the stack's top `df1669a3`, **read
as code** for the five sites, and **against promises** for what is not on it: `HF` =
`team-handoff.md` (3.3: `MT`), `TR` = `team-records.md` (3.1: the two doors). Paths as
`../ORDER.md`; `MT` = `vsdd.state.minting`; `MS` = `S/mint_sites.py`; `CAT`, `REG`, `REQ`, `SPK`,
`RV` = `S/{catalogue,registers,requests,spikes,cmd_review}.py`; `DS` = `vsdd.state.decisions`.
Tests: `s`, `q`, `k` = `U/test_team_mint_{sites,requests,spike}.py`; `g` =
`TH/test_team_mint_callers.py`; `s:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** On a clone with team use on, the id of a new epic, of a story of `E-0`
stamped by `vsdd new`, of an idea, of a change request (typed, and the one a settlement owes), of
a spike's ledger entry and of an on-demand review report is taken inside a sync, through
`MT.mint`: the command returns it only once the remote holds the file. With team use off every
site runs the statements it runs today.

**1.2 Already there** (base). Each site mints in the mount under `flush.lock`: `CAT.stamp` (`ident
= artifacts.next_id(root, kind, name)`), `REG.register_ideas` (`_next_idea_number`),
`REQ.request_new` and `REQ.settlement_sync` (`_next_id`), `SPK.spike_open` (`_next_id`),
`RV._report_path` (`next_id(root, "review-report", f"{date}-{lens}")`, which writes no file). Each
kind has a `mint` cell in `V/policy/artifacts.toml`. On the unit's base: `MT.{on, mint}`, wired at
`G/fixstories.py` alone; `store.holds`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A number an agent picks for itself in its own mount | Nobody: T-MINT's `unmeasured` cell | The sync ends `diverged`, as built |
| A request worded differently after a lost answer | Nobody: the same cell | Minted again |
| Ids of contracts, properties, decision records, subsystems, screens, flows and hidden scenarios; a story of an epic a run minted | No rule (T-MINT's last paragraph): `stamp` mints them in the mount | `s:kinds_tie` holds the six kinds and no other |
| The cleanup story's id | `flags-approve` (its own call of `MT.mint`) | - |

**1.4 Ordinary use.** No shell text is read and no command or option is added: the corpus is
unchanged. Through `P/bin/vsdd` and the hook runner, on clones A and B of one bare repository
(`U/_team_sync.py::pair`), B's mint held by `hook` until A's push.

| # | Must work | Test |
|---|---|---|
| 1 | `vsdd new epic` on A and B at once; `vsdd new story 0`: two ids, both files on the remote, no path added twice | `s:stamp_race` |
| 2 | `vsdd idea register` with three candidates on A while B registers one of the same titles: B's is a duplicate on A, the others get ids no clone holds | `s:ideas` |
| 3 | `survey feature` with a new request text on A and B; the maintenance request of `story new-fix --maintain` | `q:request_race`, `q:callers` |
| 4 | A typed `/vsdd-factory:decide spec-gap.S-1.01 amend` on A: settled, no request yet; once published, the next survey on A, and one on B at the same moment: one amendment request, the same file on both | `g:settle_hook`, `q:settlement` |
| 5 | `vsdd spike open`, quick and named, on A and B: two ledger ids; the same agent's same question again: its own entry, no second mint | `k:race`, `k:twice` |
| 6 | `vsdd review prepare security` on A and B on one day: two report paths, each holding the skeleton; the reviewer's Write of its report at the path passes the artifacts rule | `s:review`, `g:review_write` |
| 7 | At each site the push's answer is lost; the command again: the same id | `s:lost`, `q:lost`, `k:lost` |
| 8 | Team use off: every site as built, `MT.mint` never called; the landed tests of each site unedited | `s:off` |
| R | Refused, each first accepted: offline, or a sync that is not `synced`: each command's own refusal form with M-MINT, nothing in the mount; then `vsdd sync` and the command again | `s:refused`, `q:refused`, `k:refused` |

## 2. Files

**New** (about 14 KB shipped; no stamped script changes): `MS`; the four test files;
`U/team_mint_breaks.json`.

**Extended**, each a named hunk in its owner's file, by function. With team use off no statement
below runs differently.

- **H1 `CAT.stamp`.** Added before `with locked(root, "flush.lock")`: `if row.mint and
  MS.minted(kind, name) and MT.on(root): return _stamp_minted(root, row, kind, name, values,
  skeleton, config)`. New `_stamp_minted`. Added at module level: `skeleton = _skeleton` (H5
  reads it).
- **H2 `REG.register_ideas`.** Added after the loop of `_check_candidate`: `if MT.on(root):
  return _register_minted(root, candidates, config=config, wait=wait)`. New `_register_minted`.
  Other functions of the file are `flags-lifecycle`'s H6 (`write_checked`, `DEBT_ROWS`,
  `ROOT_ROWS`, `debt_report`, `_flag_rows`): no statement is shared, and a sync keeps both.
- **H3 `REQ`.** `request_new`, added after its four refusals: `if MT.on(project): return
  _request_minted(project, title=title, body=body, now=now)`. `_write`: its statements before
  the write (the fold, the render, the cap, the read-back) move, unchanged, into the new
  `_bytes(path, meta, body) -> bytes`, which it calls. `settlement_sync`, added directly before
  `ident = _next_id(project)`: `if MT.on(project): return None`. `requests_reconcile`, added
  after its `with locked` block, before its `return`: `changed.extend(_mint_owed(project,
  cycle))`. New `_request_minted`, `owed`, `_mint_owed`.
- **H4 `SPK.spike_open`** (story-path code). The statements from `identifier =
  _next_id(project)` to `_write_entry(root, entry, config)` move, unchanged, into the new
  `_take_entry(project, root, config, fields) -> dict`, called at the same place under the lock
  when `MT.on(root)` is false. When it is true the locked block ends with the fields kept and
  `_open_minted(project, root, config, fields)` gives the entry after it. `_write_entry`: its
  statements before the write move into the new `_entry_bytes(entry, config) -> bytes`, which it
  calls. `hub-state` (4) changes other statements of the file (the member of a named spike).
- **H5 `RV._report_path`.** The signature gains `target=""`; added first: `if MT.on(root):
  return _report_minted(root, lens, target)`; its two callers pass the target. In `_run`: a
  `StoreRefused` from it answers `Reply(ok=False, data=_prepare_data(lens, agent, method,
  error=<its text>), code=1)`.

**Story-path statements that change:** H3's `_write` and H4's two moves; each moved statement
is unchanged. Held, passing at the base and unedited, by `U/test_story_ready.py`,
`U/test_cycles_settlement.py` and the landed tests of `spike_open` and of the request store
(`grep -l` for each function name under `U/` at the cut; named in the return).

**Generated.** None: no schema is edited.

**Spec files,** M3's sentences in the section "Team use" of each: `commands/new.md` (the two
kinds, the refusal); `commands/idea-register.md` (the code `not_minted`, what a second run
does); `commands/spike-open.md`; `commands/review-prepare.md` ("the path is minted with the
report's skeleton, which the reviewer replaces"); `workflows/feature.md`. `topics/team-records.md`,
the passage "Ids": D1 to D5, with "a settlement's request is written by the next survey or
checkpoint that reconciles the cycle's requests, never by the settlement itself". The row T-MINT
stands as it is.

**Not touched.** `S/{minting,decisions,sync}.py`, `G/fixstories.py`, `D/newfix.py`,
`FR/feature.py`, `S/imports/`, `V/policy/artifacts.toml`; any other statement of the five files.

**Test support.** `U/_team_sync.py::{pair,hook}`; `TC`'s `U/_team_claims.py`; the builders the
landed tests of each site use. No record JSON by hand.

## 3. Interfaces this unit provides

**3.1 `MS`** (standard library at module level; `MT` imported inside).
- `KINDS`: the kinds T-MINT's `runs` cell names, each with the group it holds for: `epic`,
  `change-request`, `idea`, `spike-ledger-entry` (no group); `review-report` (any group);
  `story` (the group `0` alone). `minted(kind, group="") -> bool`.
- `through(root, kind, group, values, render, *, found=None, run="") -> dict`, never raising;
  `_answer` builds `ok`, `state`, `id`, `path`, `error`, `remedy` on every path:

| Path | `ok`, `state` |
|---|---|
| `MT.mint` answers `minted` or `recovered` | true, that state; `id`, `path` |
| `mint` is not `ok`, `found` is given and `found()` returns a pair `(id, path)` | true, `found`: another clone, or an earlier call, made what was asked for |
| `mint` is not `ok` otherwise (`refused`, `busy`, `unpushed`, a sync state, `off`) | false, `mint`'s state; its `error` and `remedy` |
| `mint` or `found` raises | false, `failed`; the exception's text |

- `line(result) -> str`, M-MINT: "no id was taken (<state>): <error> <remedy>".
- `render`, at every site: called by `mint` after its sync (`HF` 3.3). It takes `flush.lock` for
  its own reads, looks again for what would make the mint needless and raises
  `StoreRefused("exists", ...)` when it finds it, then returns the file's path and bytes for the
  id it is given. So a site decides twice, before the mint and inside it, and writes nothing
  itself: the file reaches the mount with the mint's commit.

**3.2 The five sites.** Each site's request, in the order of the file's fields, is what
`MT.request_digest` hashes.

| Site | Kind, group | Request | `found` | Not minted |
|---|---|---|---|---|
| `_stamp_minted` | `kind`, `name` | `group` and each `key=value` given | none | `ArtifactError(M-MINT)`: `vsdd new` refuses, as for a busy state |
| `_register_minted` | `idea` | `title` (trimmed), `score` (`f"{score:.2f}"`), `summary` (trimmed) | the idea whose key is this title's | `_idea_result(code="not_minted", ideas=<the rows so far>, registered=<n>, error=M-MINT)`: exit 1 |
| `_request_minted` | `change-request` | `title`, `body` | none | `StoreRefused("not_minted", M-MINT)` |
| `_mint_owed` | `change-request` | `title`, `received` (the decision's `settled` stamp, part of the request's key), `cycle`, `amendment`, `decision`, `spike` | the request of that decision and stamp | `StoreRefused("not_minted", M-MINT)` leaves `requests_reconcile`, whose two callers answer it as a reconcile that cannot complete; the request stays owed |
| `_open_minted` | `spike-ledger-entry` | `question`, `name`, `ref`, `asker_type`, as given | the entry `_quick_row` gives this agent | `SpikeRefused("not_minted", M-MINT)` |
| `_report_minted` | `review-report`, `<date>-<lens>` | `lens`, `target` | none | `StoreRefused("not_minted", M-MINT)` |

- **`_stamp_minted`** returns `stamp`'s dict, `created` true. Its `render` applies the lock rule
  (`artifact_lock.write_lock`), composes the text as `stamp` does and checks it with
  `check_text`: each refusal is `stamp`'s own `ArtifactError`.
- **`_register_minted`** plans under `flush.lock` as today (the index, the duplicates, the
  cool-down, `check_text` of each planned text), leaves the lock, then mints one idea after
  another in candidate order (`HF` D5). A candidate that another clone registered meanwhile is
  `found`: its row is `duplicate` or `cooldown`. A mint that fails ends the call with the rows so
  far; the command again finds those as duplicates and registers the rest.
- **`_request_minted`** returns `request_read(project, id)`. Its four callers (`FR/feature.py`
  twice, `D/newfix.py`, `S/imports/apply.py`) are not edited: each answers a `StoreRefused` of
  `request_new` as it answers `over_cap` today.
- **`owed(project, cycle) -> list[dict]`**: the settled `spec-gap` and `blocked` decisions of the
  cycle, read through `DS.decisions_list` (so one this clone has not published is not owed:
  `TR` 3.1), for which `settlement_wants` names a request and none of that decision and stamp
  stands. **`_mint_owed(project, cycle) -> list[str]`**: with team use off, `[]`; else one mint
  an owed decision, outside `flush.lock`; the ids made. `settle_decision` therefore mints nothing
  on a team clone: its hook keeps its deadline and makes no network call.
- **`_open_minted`** runs after the locked block. Its `render` applies `_apply_limits` again, on
  the fetched ledger, and gives the entry's path and `_entry_bytes`. The named worktree and the
  two files follow as today, after the entry is in the mount.
- **`_report_minted`** returns `.factory/reviews/<id>.md`, a file that holds the kind's shipped
  skeleton (`CAT.skeleton`).

**Messages with a remedy.** M-MINT carries `mint`'s own remedy (`sync.remedy`'s text; for
`unpushed`, "run the same command again"). `s:refused`, `q:refused` and `k:refused` run each
remedy as the refused caller and then the command, which passes.

**Changed promises** (callers by `grep` at the base). `REG.register_ideas` gains the code
`not_minted`, with `ideas` not empty on that path. `RV._report_path(root, lens, target="")`.
On a team clone `settlement_sync` returns `None` where it minted, and `requests_reconcile`
mints; `survey story`'s hold and the checkpoint's close call it as today.

## 4. Interfaces this unit needs

**At the base** (opened at `df1669a3`): the statements of 1.2; `artifacts.{next_id, check_text,
registry}`; `REG.{ideas, _idea_key, _idea_text, _idea_result}`; `REQ.{requests_list,
request_read, request_path, settlement_wants, _render, _fold, _settlement_body}`;
`SPK.{_quick_row, _apply_limits, _blank_entry, _entry_rel, SpikeRefused}`; `store.locked`.
`requests_reconcile` has two callers, `FR/steps.py::_reconcile_requests` and
`FR/settle.py::hold`; neither holds `flush.lock` (`grep` for the lock under `S/surveys/` names
no holder).

**EARLY CUT.**

| Unit | Needed, by name | Fixed in | Code or name | Redo if changed |
|---|---|---|---|---|
| `team-handoff` | `MT.on(root)`; `MT.mint(root, kind, group, values, render, *, run="") -> dict` with `ok`, `state`, `id`, `path`, `commit`, `error`, `remedy` and the states `off`, `recovered`, `minted`, `refused`, `busy`, `unpushed`; `render` called once a round after the sync, an exception from it `refused`; the six pairs of kind and group; no `flush.lock` held by the caller; `store.holds` | `HF` 3.3; `ORDER.md` 9.4 | Code: cut from its built tree | `MS.through` |
| `team-records` (in that tree) | The two doors answer an unpublished settlement as `open` | `TR` 3.1 | Code | `owed` |
| `flags-lifecycle` (this wave) | Nothing: H6 stands in other functions of `REG` | `flags-lifecycle.md` 2 | The name | A sync keeps both |
| `hub-state` (4) | Nothing: its hunk of `SPK` is in other statements; team use is refused at a hub (T-SWITCH), so no site meets a `repo` | `../wave-4/hub-state.md` 2 | The name | - |

**The earliest cut: when `team-handoff` is `built`, from its tree** (`ORDER.md` 8).

**One home.** The mint: `MT`. The next number: `artifacts.next_id`, which `mint` calls;
`s:same_id` ties each site's own allocator to it. The request's digest: `MT.request_digest`.
The kinds: `MS.KINDS`, tied to T-MINT's `runs` sentence (`s:kinds_tie`, through `design_path`).
New shared names: `MS.{KINDS, minted, through, line}`; `REQ.owed`; `CAT.skeleton`; the code
`not_minted`.

**Facts about tools.** At `df1669a3`, read: `S/sync.py`'s head states the lock order, "the
whole sync under `sync.lock`, the local steps under `flush.lock`, no file lock across a network
call"; `store.locked` is re-entrant in a thread, so a site that called `mint` inside its own
`flush.lock` would hold a file lock across the push. `settle_decision` calls `settlement_sync`
inside `flush.lock`, in the hook of a typed settlement. `RV._report_path` writes nothing: the
reviewer writes the report later; `review-report` is no frozen kind (`DS.FROZEN_KINDS`), and its
skeleton is `P/templates/review.md`.

## 5. Design decisions

- **D1. The mint is a first branch, outside the site's lock.** Each site holds `flush.lock`
  around its number and its write; `mint` syncs and pushes. So the branch stands before the
  lock (H1, H2, H3, H5) or after it (H4, `_mint_owed`), and `render` repeats, inside the mint,
  the test that made the mint needed.
- **D2. One file a mint.** T-MINT's commit "adds the new file and nothing else": three ideas
  are three mints, each a sync and a push. A limit, in `commands/idea-register.md`.
- **D3. The settlement's request is minted at the reconcile.** The settle runs in a hook with a
  deadline and no network, inside `flush.lock`, and on a team clone a settlement counts only once
  the remote holds it. `requests_reconcile` already writes a request the settle could not ("the
  next `requests_reconcile` writes the request": the base's D3), and it runs in every story
  survey and at every close, after that command's opening sync.
- **D4. A review report's path is minted with its skeleton.** T-MINT pushes a file; the report
  does not exist when the path is handed out. The skeleton is a valid file of the kind; the
  reviewer replaces it. A review that never ends leaves the skeleton: a limit, in
  `commands/review-prepare.md`.
- **D5. `stamp` mints two kinds of T-MINT's six:** `epic`, and `story` with the group `0`. The
  others it stamps are the `spec` claim's or one run's (the row's last paragraph).

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| Offline; the sync `diverged`, `refused` or `busy`; the push `unknown` | The site's "Not minted" form; nothing in the mount; after `unknown` the command again is `recovered` or mints | `s:refused`, `q:refused`, `k:refused`, `*:lost` |
| `render` meets a lock, a text `check_text` refuses, a limit reached on the fetched ledger | `refused`: the site's own refusal text in `error` | `s:paths`, `k:limits` |
| The decision record of an owed request corrupt; the request store unreadable | `StoreCorrupt` leaves `requests_reconcile`, as today | `q:blind` |
| An idea title with `é`, a tab, 500 characters; a request body at the cap; a question of 4,000 characters | As the site answers them today, before any mint | `s:odd`, `q:odd` |
| A kind or group outside `KINDS` | `minted` false: the site's own statements | `s:kinds_tie` |

One broad `except`, in `MS.through`: `failed`, the fault in `error`.

**5.2 Kill points and shared state.** A kill inside `mint` is `HF` 5.2's. After an accepted push
and before the site's return: the file is on the remote, the next sync brings it in, and the
command again finds it (`found`: an idea by its title, a settlement's request by decision and
stamp, a spike by `_quick_row`) or recovers it by its digest. `_register_minted` killed between
two mints: the first are registered. `_open_minted` killed after the mint: the entry stands, and
the next open of a named spike adopts its worktree as today. No record gains a second writer.

**5.3 Destructive actions.** None: no site deletes or overwrites; `mint` refuses a path that
exists.

**5.4 Text the unit reads but does not control.** All closed. A `settled` entry's `request`:
equality with the digest (`MT`'s). A request's `decision` and `received`: equality with the
decision record's id and stamp. Nothing else is read from another clone.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D33-16` | 1 the function, 2 the digest, 3 the lost answer, 4 the stories of `E-0`: built by `team-handoff`, confirmed on the base (`m:*` of `U/test_team_handoff_mint.py` pass). 5 the five other sites: H1 to H5, `s`, `q`, `k`, `g` | `fixed` |

Written here (`extra-widen-team-mint.json`). **TM-1** (S6, S5, S1; minor): the kind lines of
`review-report`, `idea` and `change-request` in `V/policy/artifacts.toml` and their pages say who
writes the file; with team use on the first bytes arrive with the mint's commit. **TM-2**
(`close-out`; minor): `mint` adds one file a call (D2); a batch for `idea register` would need a
commit of several files, which T-MINT's sentence excludes.

## 7. Tests

By hand, for `s:same_id` (each site's own allocator and `artifacts.next_id` over one tree, team
use off and on): none of the kind: `ID-001`, `CR-001`, `SP-001`, `E-1`, `S-0.01`,
`2026-12-02-security-1`. `ID-001` and `ID-003`: `ID-004` (a gap is never filled). A spike entry
at `.factory/spikes/SP-002.md` and one at `.factory/holdout/evaluations/_spikes/SP-005.md`:
`SP-006`. A report `2026-12-01-security-4` and today's `-1`: `-2`.

| Test | Proves | Break |
|---|---|---|
| `s:kinds_tie`, `:through`, `:same_id` | `KINDS` against the row's sentence; 3.1's table with a stand-in `mint` (each path, keys and types); the table above | A seventh kind; `found` asked before the mint; a site's own counter |
| `s:stamp_race`, `:ideas`, `:review`, `:lost`, `:refused`, `:paths`, `:odd`, `:off` | Rows 1, 2, 6, 7, 8, R for H1, H2, H5; 5.1 | Write in the mount first; mint a duplicate title; no skeleton |
| `s:lock_order`, `q:lock_order`, `k:lock_order` | At every site `store.holds(root)` is false when `mint` is called (a stand-in `mint` asserts it); with the real `mint`, no `refused` "under flush.lock" | The branch moved inside the lock |
| `q:request_race`, `:callers`, `:settlement`, `:lost`, `:refused`, `:blind`, `:odd` | Rows 3, 4, 7, R; each of the four callers through its command: the refusal with M-MINT, no traceback; `owed` by hand: settled and published, wanted, none standing: owed; unpublished: not; a request of that stamp standing: not; a choice that wants none: not | Mint inside `settlement_sync`; owe an unpublished settlement; a second request for one stamp |
| `k:race`, `:twice`, `:lost`, `:refused`, `:limits`, `:kill` | Row 5; the limit counted again on the fetched ledger (B's entry makes A's the one too many: refused, nothing pushed); 5.2 | The limits applied once; the worktree made before the entry |
| `g:settle_hook`, `:review_write` | Row 4 through `run_hook` with the decisions rule's row: settled, `mint` not called, no request file; row 6: the reviewer's Write over the skeleton passes the artifacts rule | `_mint_owed` called from the settle |

The breaks are data: `U/team_mint_breaks.json` (`rewrite/tools/run_breaks.py`), its first
entries the last column, one at least for `MS` and for each of H1 to H5. The environment: the
template's and `../wave-3/ORDER.md` 6.4; one project at `pro j é/`; waits end at 20 s; no count
is pinned; children run with `-B`; a refusal test first runs its input accepted.

## 8. Order of work, and what the builder returns

**Before the start:** `team-handoff` `built`; this plan corrected for `MT` as built and for the
five sites as its base holds them. Order, each with its tests: (1) `MS`: `s:through`,
`:kinds_tie`; (2) H3's `request_new`, then H2, H1, H5: `s`, `q:request_race`, `:callers`; (3)
H3's settlement: `q:settlement`, `g:settle_hook`; (4) H4: `k`; (5) the spec files,
`rewrite/tools/spec_lint.py`; the breaks table. Once, through the queue: this unit's files, the
landed tests of the five sites, the unit set of `ORDER.md` 1; then `team-handoff`'s and
`team-sync`'s breaks. The unit changes story-path code: the orchestrating session makes the real
story run before it lands. Return: the template's seven items; each hunk as built; the landed
test files found for H3 and H4; the bytes; TM-1, TM-2.

**Open questions.** None for the user. To the orchestrating session: no probe; two limits are
written into the pages (D2, D4).
