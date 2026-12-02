# Unit plan: `team-records` (wave 5; package M3, the first of its three units)

Brief `SP/packages/M3.md` (`SP` = `rewrite/spec`); its page `topics/team-records.md`; its rows T-WHO
and T-ORDER (`tables/team-checks.toml`) and T-SETTLE (`tables/work-claim-checks.toml`). M3 is built
by three units (the planning close of wave 5: `ORDER.md` 9.1). **This one:** who settled; the stored
order of decisions; a settlement that counts once the remote holds it, with its job; the table of
settle checks; the status lines. **`team-handoff`** (`team-handoff.md`): the hand-off, `vsdd claim
release`, `mint` with the stories of `E-0`, the counts and run ids, `cycles_open`. **`team-mint`**
(`team-mint.md`): T-MINT at the five other minting sites. Base: the trunk, `df1669a3`: **planned
against its code**. **Against promises**: `TC` = `../wave-4/team-claims.md` (2, 3, N2); `SB` =
`../wave-3/survey-build.md` (3.2, 3.3). `RR` = `RESOLUTIONS-records.md`: its P1, P2, P6 and T4 are
normative, as `ORDER.md` 9 corrects them. Paths as `../ORDER.md`; `FR` = `S/surveys`; `DS` =
`vsdd.state.decisions`; `R0` = the clone record's `sync.remote_head`. Tests: `d`, `p`, `rp` =
`U/test_team_records_{decisions,publish,report}.py`; `g` = `TH/test_team_records_callers.py`; `d:x`
is `test_x`.

## 1. Scope

**1.1 Built by this unit.** Who settled a decision (the person and the clone); the stored order of
decisions, by links and never by times; a settlement that counts once the remote holds it, the
list of those it does not hold yet, the sweep that takes one out, and the job a typed settlement
starts; `SETTLE_CHECKS`, shipped empty; the lines of `vsdd status`.

**1.2 Already there** (base). `sync.job_spec(..., settle=)`, with no caller; `sync.unpublished`,
with no writer.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The hand-off, `vsdd claim release`, `mint`, the counts, the clone in a run id, the order of `cycles_open` (`D33-7`, part 4) | `team-handoff` | As built: no file of this unit holds any of it |
| T-MINT at the five other minting sites | `team-mint` | As built |
| F-APPROVE | `flags-approve` (`RR` P1, P2) | The table empty: as built |
| Times compared where no link is defined (`FR/steps.py::_revise`, `FR/plan.py::_approved_after_newest`, `FR/feature.py`'s closed cycles); the route's `human` row for `decision_order` | `close-out`: TR-1, TR-2 | As built; `spec_approved` false, the problem listed (`d:two_heads`) |

**1.4 Ordinary use.** No shell text is read and no command is registered: the corpus is
unchanged. Through `P/bin/vsdd` and the hook runner, on clones A and B of one bare repository.

| # | Must work | Test |
|---|---|---|
| 1 | B: `vsdd decide spec approve` in a terminal: on the remote at its return, with person and clone; A reads it approved after a sync | `p:terminal` |
| 2 | `/vsdd-factory:decide ...` typed on a team clone: settled, listed, the job started and told; it ends: counted | `g:typed`, `p:job` |
| 3 | Offline: settled here, every reader says open, `vsdd status` says so; `vsdd sync` when back: counted | `p:offline`, `rp:lines` |
| 4 | A and B settle one decision: the first pushed stands; the other is told who, where, both choices | `p:two` |
| 5 | Team use off: `U/test_story_ready.py` and section 2's held tests, unedited | `p:off` |
| 6 | Refused, first accepted: no git identity; a decision the remote holds settled; one listed as unpublished settled again | `p:refused` |

## 2. Files

**New** (about 22 KB shipped; no stamped script changes; the largest file touched, `S/sync.py`, is
72 KB). `S/status_records.py`. `FR/row_team_records.py`: the row module of M3, shipped with `ROWS =
()` between the lines `# >>> rows` and `# <<< rows` and nothing else; `team-handoff` adds its
three rows there, a named hunk (`ORDER.md` 6.2). The four test files; `U/team_records_breaks.json`;
`U/fixtures/schemas/decision-record/valid_team-fields.json`.

**Extended, own** (`../ORDER.md` 4): `S/decisions.py`, `S/cmd_decide.py`.

**Story-path statements that change.** Each is held by the test named, passing at the base,
unedited. `Sort`: the `sort(key=lambda ...)` over `opened` or `settled` becomes
`X.sort(key=DS.order_key(X))`.

| # | File: statement | Held by |
|---|---|---|
| C1 | `DS.settle_decision`: the signature gains `person=None, clone=None`. `DS.latest_decision`: Sort | `U/test_state_decisions.py`, `U/test_records_locks_pred.py` |
| C2 | `DS.decisions_list`: the `found.append(...)`; `DS.decision_read`: `return record`: both through `_view` (3.1) | the same |
| C3 | Sort in `S/route.py::_latest_status`; `FR/routes.py::{_brief_status,_ingest_decision_open,_stale_spec}`; `FR/settle.py::_latest_spec` and the `approved.sort` of the ideas step; `FR/spec.py::_latest_spec_stored_approved` | `U/test_route.py`, `U/test_survey_plan_{routes,frame,close}.py` |
| C4 | `D/dependencies.py::_note_of_decisions`: `if newest_spec and settled <= newest_spec:` becomes the `elif` of a new `if "spec" in record:` (unequal to `DS.spec_in_force(root)`: `continue`) | the file's tests of that function |
| C7 | `R/decisions.py::check`: `_context(ctx, root, settled)` gains `note`; `_context`'s return holds it after the recorded sentence | `TH/test_rules_order_decisions.py` |

(C5 and C6 are `team-handoff`'s.) Others change other statements of two of these files, and
none of the above: `hub-state` (4) `next_step` of `S/route.py`; `flags-approve` two cells of
`KINDS` and one row of `SETTLE_CHECKS`; `hub-deliver` the first statement of `_stale`'s `release`
branch (`ORDER.md` 1.1).

**Added, nothing else changed.**
`DS.decision_open`, before `directory = ...`: `_place(project, kind, subject, record)`.
`DS.settle_decision`: a first branch `unpublished`; `_settle_checks(...)` after the `not_built`
check; the two fields after `settled_by_session`; `_list(project, cycle, bare)` directly before
`write_record`. `DS.spec_approved`: a first branch (D4). `S/sync.py`: `_run_finished_rows(root,
result)`, last in `_finished` before its `return`, when `root` is given;
`Row("finished", "vsdd.state.decisions:published_row")` after `TC`'s rows.
`S/status_report.py`: the row `Section("records", "vsdd.state.status_records")`; first in
`_decisions_part`'s loop, `if record.get("unpublished"): continue`: a named hunk, not a row.
`R/decisions.py`: `_where`, `_publish`, a row of `_fix_line`.

**Generated.** None: no schema is edited.

**Spec files.** Own: `topics/team-records.md`, its passages on decisions (D1, D4); the passage
"Ids" is `team-handoff`'s and `team-mint`'s. M3's rows: T-ORDER (D4, D5) and T-WHO (D3) in
`tables/team-checks.toml`, after the batch `co-spec-delivery-team`; T-SETTLE (D1, D2) in
`tables/work-claim-checks.toml`. By findings, the Team use sentences of `records/decision.md`
(after the batch `co-spec-state`), `commands/decide.md`, `rules/decisions.md`,
`topics/decisions.md`.

**Not touched.** `D/` but C4; `S/survey.py`; `C/dispatch.py`; `S/{claims,cmd_claim}.py`; the
builders of `U/`; `S/{cycles,runs,verdicts,commits,gate_evidence,unit_outcome}.py`,
`FR/outcome.py`, `G/fixstories.py` and `SP/records/closure.md` (`team-handoff`'s hunks).

**Test support.** `U/_team_sync.py::{pair,hook}` (base).

## 3. Interfaces this unit provides

**3.1 The decision store** (`__all__` unchanged; no new exception class: `StoreRefused` codes
`no_identity`, `unpublished`, `settle_check_broken`; `StoreCorrupt` for the clone record may
leave the doors).
- `who(root) -> tuple[str, str]`: the `identity` line of `preflight.run(..., network=False)`
  and the clone record's `id`; `("", "")` unless `claims.team_on(root)`.
- `settle_decision(..., person=None, clone=None)`: `None` asks `who`. With team use on it
  refuses `no_identity` (M-WHO) before any write, writes `settled_by_person` and `settled_on`,
  and lists `<bare>@<cycle>` in `sync.unpublished` by `clone_update`, under `flush.lock`, before
  the record. A listed id settled again: `unpublished` (M-UNPUB).
- `_view`: with team use on, a record whose id is listed comes back as it was open (`status`
  `open`, `choice` `""`, `values` `{}`, `note` `""`, no `settled*`) with `unpublished: true`.
  `decisions_list` and `decision_read` are the two doors; `settle_decision` reads the file. To
  `flags-lifecycle` (`RR` P6), `team-mint` and every reader: a settlement this clone has not
  published reads `open` through both doors.
- `published(root, *, head="") -> list[str]`, never raising: a listed id leaves when `git
  rev-parse --verify --quiet <head or R0>:<path>` in the mount equals `git hash-object --
  <path>` (F1). `published_row(root, result)` calls it.
- Order. `decision_open` writes `follows`, an integer, into a record with no subject: 1 + the
  greatest `follows` of its kind in any cycle, its own earlier record included; 0 with none.
  Into a `merge` record, `spec = spec_in_force(project)`: `"<id>@<cycle>:<follows>"` (`-`
  without the key) of the latest `spec` decision when stored `approved`, else `""`.
  `order_key(pairs)`: `(0, opened, id)` for a record without the key (older, of one clone),
  `(1, follows, id)` with it. `order_problem(project, kind) -> list[str]`: the ids sharing
  the greatest `follows`, when more than one.
- `SETTLE_CHECKS` (`RR` P1; empty here), a module-level tuple between `# >>> settle checks` and
  `# <<< settle checks`: rows `"module:function"`, called `fn(project, cycle, record, choice,
  values, note, *, now)` in table order after the `not_built` check, before any write, inside
  the lock. A row refuses by raising a `StoreError`; one that does not resolve or raises anything
  else refuses `settle_check_broken`, nothing written. **F-APPROVE** is `flags-approve`'s row
  there, `"vsdd.flags.lifecycle:settle_check"`, and the only one.
- `_stale` is not changed here: `hub-deliver` adds the first statement of its `release` branch.

**3.2 `vsdd decide`.** `_answer` builds every reply: `decision`, `error`, `message`, `choices`,
`published` (bool), `sync` (the closing sync's state, `""` with team use off).

| Path | Exit | Keys |
|---|---|---|
| Opening `sync.sync(root, "decide")` not `synced` | 1 | `error` `sync_<state>`, `sync.remedy`; nothing written |
| The record is not open after it | 1 | `not_open`, M-SETTLED |
| Settled; `sync(root, "decide", paths=(<record>,))` `synced`; the id left the list | 0 | `published` true |
| Settled, still listed | 1 | `decision` the record, `error` `unpublished`, M-UNPUB |
| Team use off; a store refusal; grammar, no person | as built | `published` true where settled |

**3.3 The rule.** `_where` resolves the id before the settle. After a settle with team use
on, `_publish` calls `jobs.attach(root, sync.job_spec(root, session=<the session>, label="",
settle=<bare>@<cycle>), wait=0, retry="vsdd sync")` and returns the note: "It is being
published; nothing acts on it until the remote holds it. If status still lists it: vsdd sync."
A start that raises says why instead. Nothing refuses after the record. The rule's hook keeps
its deadline and starts no network call of its own (D3).

**3.4 `status_records`.** `collect`: `settlements`, `{unpublished, set_aside, order}`, each cut
to five, under 1,000 bytes. `problems`, `brief` (slot `problems`): `decision_unpublished` (fix
`vsdd sync`); `decision_settled_first`, from an aside entry of that reason: the id, who, the
clone, both choices (this clone's from the kept file); `decision_order` (fix:
`/vsdd-factory:status`, whose next opens the kind again).

**Messages;** `p:remedies` runs each as the refused caller. M-UNPUB: "<id> is settled here and
not yet published (<state>): nothing acts on it until the remote holds it. vsdd sync".
M-SETTLED names the choice, the person, the clone and the time. M-WHO names the two `git config`
lines that give an identity.

**Changed promises** (callers by `grep` at the base): the readers answer the view to all 60
call sites, none edited.

## 4. Interfaces this unit needs

**At the base** (opened): `clone.{clone_read, clone_update}`; `sync.{sync, job_spec, remedy,
ROWS, _finished}`; `jobs.attach(root, spec, *, wait, retry)`; `preflight.run`; `FR.Row`.

**EARLY CUT.**

| Unit | Needed, by name | Fixed in; at the base | Code or name | Redo if changed |
|---|---|---|---|---|
| `team-claims` (building) | `claims.team_on`; its rows of `sync.ROWS`, after which this unit's row stands; `S/status_report.py` as it leaves it | `TC` 2, 3; none at the base | Code | 3.1's `who`; the row's place |
| `survey-build` (in rounds; in `team-claims`' base) | The frames that read a decision through the two doors | `SB` 3.1 to 3.3 | Code | C3's tests |
| `team-handoff`, `flags-approve`, `team-mint`, `hub-deliver` (this wave) | Nothing. They take 3.1's doors, the table and the row module | `ORDER.md` 6 | - | Their hunks |
| `wf-release` (this wave; cut at once) | Nothing: it reads `decisions_list(root, cycle=)` for a count by kind | `wf-release.md` 3.5 | - | - |

**The earliest cut: when `team-claims` is `built`, from its tree,** with the batches
`co-spec-delivery-team` and `co-spec-state` on it (`ORDER.md` 8).

**One home.** Read, not retyped: the identity (`preflight`); `sync.remedy`. New shared names:
`SETTLE_CHECKS`, `settle_check_broken`, `who`, `order_key`, `order_problem`, `spec_in_force`,
`published`, `published_row` (`S/decisions.py`); the decision fields `follows`, `spec`,
`settled_by_person`, `settled_on`; the status problems of 3.4.

**Facts about tools.** F1 (run in `mktemp -d`, git 2.50.1): `git rev-parse <commit>:"c d/é.json"`
printed the id `git hash-object` gives the committed file, another for the file changed;
`--verify --quiet` on an absent path: nothing, exit 1. A hook's child: `PR7-5`.

## 5. Design decisions

- **D1. Open until published is a view.** Sixty call sites read `status`, `choice` and `values`
  from what the store returns: it returns the record as the remote holds it.
- **D2. The sync takes an id out** in a row of a new kind, run by `_finished`, where every sync
  ends: a survey's opening sync has swept before its preconditions read. The proof: F1.
- **D3.** On a team clone the settle reads the identity from git: `rules/decisions.md`'s "runs
  no git" becomes "no network".
- **D4. `follows` is a place, not an id.** A decision reopened replaces its file, so an id
  cannot name the version that was latest, and "in the same cycle" names one file. The place
  is project-wide, as `latest_decision` reads. Two at the greatest place: `spec_approved` is
  false, `decision_order` listed.
- **D5.** Links are written always, with team use on or off: one clone has one clock, and its
  order by links is its order by times.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| The clone record corrupt at a decision read | `StoreCorrupt` naming it | `p:blind` |
| `published`: git fails, no `R0`, the file gone; a finished row raises | Stays listed: open; `failed`, by `sync.sync`'s handler | `p:blind`, `p:row` |
| No identity; `clone_update` refuses; a settle check unresolved or raising `ValueError` | `no_identity`; the refusal; `settle_check_broken`: nothing settled | `p:refused`, `d:checks` |
| `follows` not an integer, `spec` malformed, in a fetched record | No key: ordered as written before | `d:odd` |
| A decision id `../x`, a kind with a space, in a typed settle | The base's refusal, before `_where` reads anything | `g:typed` |

No broad `except` but in `published` and `_settle_checks` (`RR` P1): the state above, the fault
in `error`.

**5.2 Kill points and shared state.** Settle: the list, then the record: a kill between leaves
an id whose file is the remote's, which the next sweep takes out. The list is written under
`flush.lock`, with the read and the decision. The job is the job layer's: killed, the next sync
of any command publishes.

**5.3 Destructive actions.** An entry leaving the list: only by F1's proof, object equality
(`p:spec_reader`).

**5.4 Text the unit reads but does not control.** All closed. (1) A decision record from
another clone, a grant (a settlement counts): the schema; the proof is object equality, never a
field. Second checker `p:spec_reader`, from T-SETTLE's sentences, against `decision_status`
over generated records, lists and heads. (2) `follows`: an integer; `spec`: `<id>@<cycle>:<n>`.
(3) The identity line: shown and stored.

## 6. Findings

| Id | Built here | Outcome |
|---|---|---|
| `D33-7` | 1 `follows`, 2 `spec`, 3 latest and the problem, 5 a test for each of C1, C3, C4: `d:*` | `left-for-builder`: "Built here: 1 to 3 and 5 (D4, D5); remainder for M3, the unit `team-handoff`: 4, `cycles_open`", whole when that unit lands |
| `D33-8` | Fields, identity, both callers: `p:terminal`, `g:typed` | `fixed` |
| `D33-28` | List, view, sweep; both tests: `p:*` | `fixed` |
| `D33-20`, `PR7-5` | The job from the rule, the fallback told: `g:typed`, `p:job` | As `RR` T4 words it; TR-5 |
| `D33-31` | 3 the caller: `p:job` | `fixed` |

Part taken by name, recorded in the outcome file as "Built here": `D33-19` (the line of a
decision settled and not published: `rp:lines`). `D33-10`, `D33-11`, `D33-15`,
`S4R-verdicts-15` and the parts of `D33-4`, `D33-5`, `D33-6`, `D33-25` are `team-handoff`'s;
`D33-16` is `team-mint`'s.

Written here. TR-1, TR-2 (S3): 1.3's last row. TR-5 (B8): 8's probe.

## 7. Tests

By hand, from T-ORDER (`d:table`; each time contradicts its place): `spec@a` (no key, 10:00),
`spec@b` (`follows` 0, 09:00): latest `b`. `b` (0), `c` (1, 08:00): `c`. `b` reopened: 2,
latest `b`. `c` and `d` both 3: problem, not approved. None: `None`. A `merge` with `spec`
`spec@c:1` while `spec@c` holds 1 and is approved: counted; after `spec@c` is reopened: not.

| Test | Proves | Break |
|---|---|---|
| `d:table`, `:two_heads`, `:odd`, `:sites`, `:checks` | The table; C1, C3 and C4 each with times against places; `RR` P1's four cases (a passing row called once with the seven arguments; a `StoreRefused` leaves; an unresolved pointer and a `ValueError` are `settle_check_broken`, each first settled with the passing row) | Sort by `opened`; skip the `spec` link; skip an unresolved row; catch and go on |
| `p:terminal`, `:offline`, `:job`, `:two`, `:live_run`, `:off` | Rows 1 to 5; a settlement during a live run publishes its record alone | Write the record before the list; a door returns the stored record |
| `p:spec_reader`, `:blind`, `:row`, `:refused`, `:remedies` | 5.4 (1); 5.1; 3.2 by key and exit on every path; row 6 | Sweep on the status field; no identity check |
| `rp:lines`, `rp:bytes`; `g:typed` | 3.4; `run_hook` with the rule's row, the blocked twin first: settled, listed, the job's spec carries `settle=`, the note told | List it under Waiting; no job |

The breaks are data: `U/team_records_breaks.json` (`rewrite/tools/run_breaks.py`), its first
entries the last column, one at least for each new module and each hunk. The environment: the
template's and `../wave-3/ORDER.md` 6.4; one project at `pro j é/`; waits end at 20 s; no count
is pinned; children run with `-B`.

## 8. Order of work, and what the builder returns

**Before the start:** `team-claims` `built`; this plan corrected for its names. **Owed before
the unit lands:** question 1's probe; the real story run. Order, each with its tests: (1) 3.1,
C1 to C4: `d`; (2) the list, the view, the finished row, 3.2: `p`; (3) the rule, C7: `g`; (4)
`status_records`, the row module: `rp`; (5) the spec files, `rewrite/tools/spec_lint.py`. Once,
through the queue: this unit's files, section 2's held tests, the unit set of `ORDER.md` 1; then
`team-sync`'s and `TC`'s breaks. Return: the template's seven items; each hunk; the bytes.

**Open questions.**
1. A probe, the orchestrating session's (TR-5; `RR` T4): a `UserPromptExpansion` hook starts the
   job layer's worker (`jobs.attach(..., wait=0)`) and returns. Yes: as built, `D33-20` and
   `PR7-5` `fixed`. No: a light round takes the job's start out of the rule and its note becomes
   the fallback's (the next sync publishes; `vsdd sync` does it at once).
