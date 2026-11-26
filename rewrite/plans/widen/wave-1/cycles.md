# Unit plan: `cycles` (wave 1)

Packages S3, S2a, S4 (`SP/packages/`). Base `6d2ae47e`; builds on
`rewrite/plans/step-3/{records,survey,state-core}.md`. The checkout's uncommitted
`S/{checkpoint,packets,unit_outcome}.py` are fenced and not called. Paths as in `ORDER.md`; `SP` =
`rewrite/spec`; `X` = `next/tests/cross`; `RS` = `wave-1/RESOLUTIONS-state.md`, the wave's promises
and cross tests; "the lock" = `store.locked(project, "flush.lock")`, re-entrant per path string
and thread, so `flush` runs inside it.

## 1. Scope

**1.1 Built by this unit.** `S/cycles.py`: a cycle opened, closed and pruned, the standing cycle
pruned, `CL-R2`'s predicate. `S/requests.py`: the change-request store and the settlement request
files. `S/toolchain.py`: an approved toolchain applied to `factory.toml`. `S/cmd_cycle.py`: `vsdd
cycle close`.

**1.2 Already there.** The cycle and closure stores and `read_notes` in `S/cycles.py`. Settling
`amend` or `open-spike` refuses `not_built`; `survey._decision_refusal` lets a story run once its
blocking decision is `approved`.

**1.3 Left out, and to whom.**
- `survey-plan` (2), by a named hunk in `S/decisions.py` and in its own files: `built=True` for `amend`
  and `open-spike`, with `settlement_wants` before the record is written and `settlement_sync` after,
  the one settlement interface; a unit held while a request of its decision is `active`; route rows
  4, 10, 11; `requests.requests_queued` in place of `route._request_queued`, which counts any `*.md`
  under `.factory/requests/`, before anything calls `request_new`, `cycle_open` or the settlement;
  the calls of `cycle_open`, `requests_reconcile` (at each survey), `toolchain_*`, `standing_prune`.
  Meanwhile settling refuses `not_built` (T11).
- `survey-build` (3): the `release` checkpoint calls `cycle_close`; `status` (2): run retention, by
  `run_removable`. Meanwhile only the command closes.
- `hub-state` (4): a hub. Meanwhile `vsdd cycle close` exits 2 and `toolchain_*` answer `refused`, both
  "hub layout is not built yet" (T14, T12).

**1.4 Ordinary use.** Rows: the forms of `SP/commands/cycle-close.md` and the calls later units make.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `vsdd cycle close --version 1.0.0`, an open cycle with `release` approved, also after later commits; with `--cycle <id>` when two are open | exit 0, `closed`, that cycle only | T14, X2 |
| 2 | The same again, or after a kill at a gap of 5.2 | exit 0, `finished`, fields unchanged | T14, T6 |
| 3 | Nothing open or half closed; `release` absent, open or `revise` with nothing settled `drop`; a live run | exit 1, nothing written | T14, T16 |
| 4 | With `VSDD_CALLER` set, or no terminal | exit 2, nothing written | T15 |
| 5 | `cycle_open`: a brief; a queued request; a hotfix beside the main cycle | record written, request `active` | T1, T2 |
| 6 | `cycle_open` while a cycle of the same class is open | `cycle_already_open` | T2 |
| 7 | `request_new` twice, then `requests_queued` | `CR-001`, `CR-002`, in order | T8, T9 |
| 8 | `settlement_sync` for `amend`, for `open-spike name=x` | one `active` request each, valid for `validate` and flush | T10, X1 |
| 9 | `toolchain_apply` on the file `init` wrote, spec and toolchain approved | unset keys filled; a person's value and all other lines kept | T13 |
| 10 | `requests_reconcile` once the named spike is closed | its request `done` | T11, X3 |

No corpus: no shell text is read.

## 2. Files

**New.** `S/requests.py`, `S/toolchain.py`, `S/cmd_cycle.py`; `U/test_cycles_{open,close,requests,
settlement,toolchain,cmd}.py`; `X/test_{catalogue,records_locks,registers_spikes}__cycles.py` (X1 to
X3; asked of the close).

**Extended.** `S/cycles.py`: the names of 3.1 below the existing code, and `import re`. No existing line
or test changes.

**Generated.** None.

**Spec files.**
- `SP/commands/cycle-close.md`: 3.4's syntax and table; D5, D6. `SP/topics/cycles.md`: D4, D5, D7, D8.
  `SP/records/cycle.md`: the `id` pattern; `route` is written `standard` by the opening.
- `SP/artifacts/change-request.md`: D2, D3, D7, D10, the queue's order and the two tables of 5.2.
- `SP/commands/survey.md`: a paragraph "Applying the toolchain" (D9, 5.4), and the amendment mark.
  `SP/tables/routes.toml`, row 12; `SP/tables/preconditions.toml`, `plan`. The three sentences are
  those of `CL-R2`'s resolution in the ledger, parts 1 to 3.
- `SP/topics/decisions.md`, `SP/commands/decide.md`, `SP/tables/decision-kinds.toml`: section 6.

**Not touched.** Any file of `records-locks` (`S/decisions.py`, `U/state_fixtures.py`), `catalogue`
(`V/policy/artifacts.toml`), `registers-spikes` or the fence.

**Test support.** `U/state_fixtures.py`, or `U/_repo.py` for a project with no cycle; the real
stores; commands through `dispatch.main`. Three fixtures stand the promises of section 4 in:
`request_row` (the
shipped table with or without D3's keys, through `artifacts.load_policy`, the registry cleared
around it); `approved_release(root, cycle)` (it passes `ref` and its `digests.release_digest` when
`decision_open` takes `ref`); `spikes_stub` (a module `vsdd.state.spikes` in `sys.modules`).
Artifact files the tests write follow `RS`, "Test files".

## 3. Interfaces this unit provides

`project` and `now` as in `step-3/records.md` 3. A refusal raises `store.StoreRefused(code)`.
`StoreBusy("busy")` (the lock not had in 3 s) and `StoreCorrupt("corrupt")` (a file that does not parse
or validate) may leave any function but `toolchain_*`. `__all__ = []` throughout.

**3.1 `S/cycles.py`.**
- `STANDING = "_standing"`, `STANDING_KEEP_DAYS = 90`, `CYCLE_ID_RE = re.compile(r"[a-z0-9][a-z0-9.-]{1,39}")`.
- `cycle_next_id(project, kind) -> str`: `<kind>-<n>`, `n` one above the highest directory so named.
- `cycle_open(project, *, kind, title, request, id=None, baseline="", now=None) -> dict`.
- `cycle_close(project, cycle, *, version="", now=None) -> dict`.
- `cycles_unfinished(project) -> list[str]`: closed cycles with a request neither `done` nor `dropped`
  or, with pruning on, a target of A1 or A2 (5.3).
- `own_spec_status(project, cycle) -> str`: `""` when `cycles/<cycle>/decisions/spec.json` is absent, else
  `decisions.decision_status(project, "spec@<cycle>")`.
- `standing_prune(project, *, now=None) -> list[str]`: the root-relative paths removed.
- `run_removable(project, run) -> dict | None`: the run record when `run.json` validates, names its
  directory and has `ended`: the one proof before a run directory is removed (A2; `status` too).

| `cycle_open` ends | Result |
|---|---|
| Opened | The record, all seven fields; `route` is `standard` for `brief`, else `""`; a `CR` request is `active` with `cycle` set |
| Open already, same `kind` and `request` | The stored record; its request made `active` if `queued` |
| Refused, in this order | `bad_cycle_id`; `bad_request` (D4; a `CR` absent, or neither `queued` nor `active` in this cycle); `cycle_exists`; `cycle_already_open`, naming the open ids; `schema_invalid`; `over_cap` |

`cycle_close` returns `{cycle, state, record, requests, pruned, kept, flush, error}` from one builder:
the request ids changed, the paths removed, a list of `{path, reason}`, the last flush's state and error.

| `cycle_close` ends | Result |
|---|---|
| Closed now | `state: closed`; `record` gains `closed`, `version`, `archive_commit` |
| Was closed | `state: finished`; `record` as stored, byte for byte |
| Refused, nothing written | `bad_cycle_id` (also `_standing`); `unknown_cycle`; `version_required` (open, no version); `flush_failed`, with the flush's message (the opening flush not `ok` with `committed` or `clean`; `HEAD` not 40 hex digits) |

**3.2 `S/requests.py`.** A request is `{id, title, status, received, cycle, amendment, decision, spike,
kind, body, rel}`, every key always (`""` or `False` where the file has none); `kind` is `amendment`,
`spike` or `change`. `kind`, `body` and `rel` are derived and never written as frontmatter.
- `REQUEST_ID_RE = re.compile(r"CR-(\d{3,})")`, the registry's `id` cell, minted `CR-{n:03d}` and
  never full; `request_path(project, id) -> Path` (`unsafe_id`).
- `request_new(project, *, title, body, now=None) -> dict`: `queued`, the next number. `bad_title`
  (empty, over 120 characters, a control character), `empty_request`, `over_cap`, `request_invalid`.
- `request_read(project, id) -> dict | None`; `requests_list(project, *, status=None, cycle=None,
  kind=None)` and `requests_queued(project)`, both `-> list[dict]` by number.
- `request_set(project, id, *, status, cycle="") -> dict`: `unknown`, `bad_transition`, `cycle_required`.
- `settlement_wants(kind, choice, values) -> str`: `amendment`, `spike` or `""`; `bad_name` for a spike
  name that `spikes.NAME_RE` does not fully match (a lazy import; `not_built` without the module).
- `settlement_sync(project, cycle, record) -> dict | None`: this settlement's request, or `None`;
  `request_invalid` for a settled record with no `settled`.
- `requests_reconcile(project, cycle) -> list[str]`: the ids changed or created (5.2, D10).

**3.3 `S/toolchain.py`.** `TOOLCHAIN_REL` (the `glob` of the `[toolchain]` policy row);
`toolchain_plan(project) -> dict`, which writes nothing; `toolchain_apply(project) -> dict`. Neither
raises: `StoreError`, `ConfigError`, `tomllib.TOMLDecodeError` and `OSError` come back as `refused`.
Keys on every path, from one builder: `state`, `lines` (`{table, key, value}` each), `text`, `error`.

| Path | `state` | `lines` |
|---|---|---|
| No toolchain file in `digests.spec_file_set`; `decisions.spec_approved` false; nothing unset | `none`; `not_approved`, `error` its reason; `current` | `[]` |
| Approved, keys unset: plan; apply, placed and measured | `pending`; `applied` | those keys |
| A file that does not parse or validate; a key outside D9; a hub; the lock busy; a placement that does not measure | `refused`; `error` names it and, for a placement, ends "set them by hand:" with `text` | the keys, or `[]` |

**3.4 `vsdd cycle close [--cycle <id>] [--version <v>]`.** `needs="mounted"`; `inv.require_person("cycle
close")` first. Without `--cycle` the candidates are the open cycles and `cycles_unfinished`. Exits 0
and 1 print `cycle`, `state`, `closed`, `version`, `archive_commit`, `requests`, `pruned`, `kept`,
`flush`, `error`.

| Path | `ok` | Exit | `state` |
|---|---|---|---|
| Closed now; a closed cycle finished, or with nothing left | true | 0 | `closed`; `finished` |
| No `--cycle` and no candidate | false | 1 | `none` |
| `release@<cycle>` absent or not stored `approved`; a live lock entry; `flush_failed` | false | 1 | `refused` |
| Not a person; a hub; `--cycle` unknown or no id; several candidates and no `--cycle`; an open cycle and no `--version` | - | 2 | the dispatcher's `{ok: false, error}` |

Messages with a remedy, each run by T16 as the refused caller: "give the released version: vsdd cycle
close --cycle <id> --version <version>"; "a run is live (<workflow> <subject>); wait, or when you know
it is gone: vsdd lock release --force".

**Changed promises.** None.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): `store` (`locked`, `read_record`, `write_record`,
`write_via_tmp`, `safe_segment`, `parse_time`, `git`, the error classes); `commits.flush(root, reason) ->
{ok, state, commit, files, rejected, error}`, which never raises and stages deletions; `decisions`
(`decisions_list`, `decision_read`, `decision_status`, `spec_approved`, `decision_open`,
`settle_decision`, `KINDS`); `digests.spec_file_set`; `runs.runs_list`; `locks.lock_entries`,
`lock_is_stale`; `gate_evidence.evidence_drop`; `artifacts` (`registry`, `kind_of`, `check_text`);
`frontmatter.split`; `config` (`load`, `loads`, `SPECS`); `policy.load`; `dispatch` (`Command`,
`Reply`, `Refuse`, `Invocation.require_person`).

**Seams.** Base code through the real thing: T3, T10, T11 (decisions), T4 (flush), T8 (registry), T13
(loader), T15 (launcher). Same wave, three promises of `RS`, each stood in by a fixture of section
2; their cross tests X1 to X3 first run on a stack over seam 1 and the provider:
- `catalogue`: `[change-request.frontmatter]` gains the optional strings `decision` and `spike`;
  the row's `id` cell is `^CR-(\d{3,})$`.
- `records-locks`: `decision_open(..., accepted=(), ref="")`; kind `release` needs `ref` and `digest =
  digests.release_digest(project, ref)`, else `bad_digest`; `decision_status` reads `stale` once the
  ref moves, the stored `status` staying `approved`.
- `registers-spikes`: `spikes.NAME_RE` (`^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`);
  `spikes.named_entry(project, name) -> dict | None`, the newest of the name, `verdict` `""` while
  open, `recorded` the stamp of its close.

**One home for each fact.** Read, not retyped: the request cap and statuses (the registry's
`change-request` kind), a cycle's kinds (the schema), command and path keys (`config.SPECS`), the
toolchain path (the policy row), the choices (`decisions.KINDS`), a spike's name (`spikes.NAME_RE`).
New shared names: `cycles.{STANDING, STANDING_KEEP_DAYS, CYCLE_ID_RE, cycle_next_id, run_removable}`,
`requests.{REQUEST_ID_RE, request_path}`, `toolchain.TOOLCHAIN_REL`. `cycle close` is person-only in
`SP/tables/callers.toml` already.

**Facts about tools.** Run in a `mktemp -d` clone, the state branch a linked worktree, git 2.50.1:
1. `git status --porcelain=v1 -z --untracked-files=all --ignored -- <dir>` printed nothing for a
   committed, unchanged directory and ` M`, `??`, `!!` for a changed, an untracked and an ignored
   file, the last only with `--ignored`.
2. `git diff --quiet <commit> -- <dir>` exited 0 with the tracked files equal to the commit's, else 1.
3. `tomllib`, 3.11.7: a second `[commands]` is "Cannot declare ('commands',) twice"; a key appended
   after `[commands.env]` parses, into `env`.

## 5. Design decisions

- **D1.** `amend` and `open-spike` stay `not_built` in this wave: turned on before the survey holds the
  unit, they are the defect of `P3OPS-14` (1.2).
- **D2.** One request for each settlement. Identity: `(cycle, decision, received)`, `received` being
  the record's `settled`. The decision record is written first and is the truth; the request is
  derived from it.
- **D3.** A request stores `decision` (the bare id) and, for a spike, `spike`: the decision record is
  replaced when the decision opens again. A settlement body is "Decision <id>@<cycle>, settled <stamp>",
  the note and the packet's text, cut to the cap; a body line over 1,000 characters is folded.
- **D4.** A cycle id fully matches `CYCLE_ID_RE`, holds no `..`, is never reused. `product` opens with
  `brief`; the other kinds with a `CR` id. At most one hotfix and one cycle of another kind are open.
- **D5.** Closing follows 5.2's order under the lock; `archive_commit` is the state branch's `HEAD`
  after the opening flush. With `state.prune_closed_cycles` false nothing is pruned.
- **D6.** The command closes a cycle whose `release` decision is stored `approved`
  (`decision_read(project, "release@<cycle>")["status"]`; one row of a table `_CLOSABLE`) and finishes
  one already closed. Second row (D39): `brief` or `spec` is settled `drop`. The computed status would turn `stale` with the release's own merge or tag
  commit. `cycle_close` has no such condition: the `release` checkpoint is the authority.
- **D7.** At close the request `cycle.json` names becomes `done`, any other `active` one `dropped`.
- **D8.** `standing_prune` removes a decision record and packet of `_standing` when `settled` is more
  than 90 days before `now`, the kind is not `spec`, and both files are committed and unchanged; the
  packet goes first, so a kill leaves a record that still qualifies.
- **D9.** Read from the toolchain file: `[commands]` (the keys of `SPECS["commands"]`, and `env`, a table
  of strings) and `[paths]` (the keys of `SPECS["paths"]`); `[flags]` is `flags-core`'s; any other key
  refuses. Unset in `factory.toml`: absent or `""`; a path class absent or `[]`; an `env` key absent.
- **D10.** A unit blocked on `open-spike` is held while its spike request is `active`.
  `requests_reconcile` makes that request `done` when `spikes.named_entry(project, spike)` holds a
  `verdict` and a `recorded` later than the request's `received`: the ledger is the truth, and an
  older spike of the name releases nothing.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `cycle.json` or a request file does not parse or validate | `StoreCorrupt` with the path; nothing written; a list never skips it | T4, T8 |
| The opening flush is `failed` or `partial`; the state is not mounted | `flush_failed`, no field written | T4 |
| At the prune: `factory.toml` does not load; a corrupt run record; a closure with no subject | none of that kind pruned; `kept` says why | T5 |
| Cycle id `../x`, `_standing`, `A1`, one character, 41, a space, `é`, `*`. Request id `CR-01`, `cr-001`, `CR-001/../x`. Spike name `../x`, `a.b`, with a space, of 49 characters | `bad_cycle_id`. `unsafe_id`. `bad_name` | T1, T8, T10 |
| Title with `:`, `#`, `"`, `é`; body with a 3,000-character line or a leading `---`. A newline in the title; a body over the cap | read back equal, the line folded. `bad_title`; `over_cap` | T8 |
| Toolchain file: no TOML, `commands.tset`, `test = 3`, a top-level `foo`; `factory.toml` missing or invalid. The spec decision stale or open | `refused`, naming it. `not_approved` | T12 |

No broad `except`.

**5.2 Kill points and shared state.** Each writing function holds the lock from first read to last
write; every write goes through `write_record` or `write_via_tmp`.

| Operation | Writes, in order | A kill after write n leaves | The next run |
|---|---|---|---|
| `cycle_open` | 1 `cycle.json`; 2 request `active` | 1: an open cycle, its request `queued` | `cycle_open` again, or `requests_reconcile` |
| `cycle_close` | 1 flush; 2 close fields; 3 requests; 4 tree directories; 5 local runs, evidence; 6 flush | 1: nothing. 2 to 5: a closed cycle in `cycles_unfinished` | `cycle_close` or the command; any later flush commits the deletions |
| Settling (the hunk of 1.3) | 1 decision record; 2 request | 1: a settled decision, no request | `requests_reconcile`: `settlement_sync` for each settled `spec-gap` and `blocked` decision, then D10 |

Request status is one table that `request_set` walks: `queued` to `active` (needs `cycle`, else
`cycle_required`); `queued` or `active` to `dropped`; `active` to `done`. The same status again is a
no-op; any other pair is `bad_transition`.

`settlement_sync` is one table: `(spec-gap, amend)` wants `amendment`, `(blocked, open-spike)` wants
`spike`, every other pair nothing. For a record that is not `open`: an `active` request of `(cycle,
decision)` with another `received` than the record's `settled`, or another kind than wanted, becomes
`dropped`; if something is wanted and no request has that `received`, one is written `active`.

**5.3 Destructive actions.** A failing proof leaves the target and adds a `kept` line.

| | Action | Proof first | Test |
|---|---|---|---|
| A1 | Remove `.factory/demo/<cycle>/`, `.factory/holdout/evaluations/<cycle>/` | The cycle is closed; a real directory, no link; fact 1 prints nothing; fact 2 exits 0 against `archive_commit` | T5 |
| A2 | Remove `local/runs/<run>/` | `run_removable` gives a record, and it names this cycle | T5 |
| A3 | `evidence_drop(subject)` | A closure of this cycle, and of no open one, has that subject | T5 |
| A4 | Unlink a standing decision and packet | D8; "committed and unchanged" by fact 1 | T7 |
| A5 | Rewrite `factory.toml` | Approved (3.3); each key was unset in the bytes read under the lock; 5.4 | T13 |

**5.4 Text the unit reads but does not control.** One surface carries a decision: `factory.toml`, read
to place the values in a file a person owns. Grammar: a header line `[commands]`, `[paths]` or
`[commands.env]`; its region, up to the next line starting with `[`; in it an unset line `<key> =
""` or `<key> = []`. The value replaces that line's value; a key with no line goes after the
region's last non-blank line; a missing table is appended. The guarantee is measured in
`toolchain_apply`: the new text parses, equals the old parse with exactly the planned keys set, passes
`config.loads` and keeps every other old line in order; if not, nothing is written. Second checker:
T13 builds the expected parse from the old parse and the plan, not from the editor, over generated
files (comments, a missing table, `[commands.env]` either side, an inline table, dotted keys, CRLF).
No other text is judged. All closed.

## 6. Findings

All three end `left-for-builder`: "Built here" is each part marked built; the rest is the remainder.

**`P3OPS-14`** (S4). 1, settling writes the request with the packet's questions: `settlement_sync`
built (T10). Its call (the hunk of 1.3), 2 (the unit stays blocked while its decision's request is
`active`) and 3 (the route names `/vsdd-factory:spike open <spike> -- <first body line>`, from
`requests_list(kind="spike", status="active")`): `survey-plan` (S3, S4). 4, `spike close` releases:
built as D10 (T11, X3); S6's `spike close` writes the ledger only. 5, the asking step receives the
finding: `story-rest` (W2).

Spec: the `blocked` note of `tables/decision-kinds.toml` gains "open-spike writes a spike request
([[artifact:change-request]]); the unit waits until that spike is closed"; `topics/decisions.md` and
`commands/decide.md` say "(for `spec-gap amend` and `blocked open-spike`, also the request file; until
the survey holds the waiting unit, both refuse `not_built`)"; in the first, "git is not run" gains
"but for one `git rev-parse` on a `release` decision" (`records-locks` 3.2).

**`AU-S2-04`** (S4).
1. Choices only in the table: `close-out`; `topics/human-stops.md` keeps what follows each choice and
   links to the table, whose wording stands for `reviewer` and `merge reject`.
2. Built: the identifier rule only in `conventions.md`. "Qualified identifiers" in `topics/decisions.md`
   becomes "The identifier and its qualified form are [[doc:conventions]], Identifiers. The store adds: a
   bare id means the one open record of that id, else the one record, among the open cycles and
   `_standing`; more than one is refused `ambiguous` with the qualified ids"; "Ambiguity" in
   `commands/decide.md` links to it.
3. `close-out`: `topics/hotfix-cycle.md` links to [[doc:conventions]] for `<id>@<cycle>`.
4. One copy in code: built at the base.

**`CL-R2`** (S3). 1, one predicate: `own_spec_status`, built (T3). 2 to 4, the `spec` survey's
amendment mark, route row 12, the `plan` precondition: section 2's sentences are written here;
`survey-plan` makes the fenced code call `own_spec_status`. 5, `close-out`: `topics/resume.md` gains
"The amendment mark of a `spec` survey is not opening an amendment".

The unit's own findings: both questions; the base's import of `store._literal_segment` in
`cycles.py` (S2a); D9's toolchain sentences (C2, S1).

## 7. Tests

`U/test_cycles_open.py` T1-T3, `_close.py` T4-T7, `_requests.py` T8-T9, `_settlement.py` T10-T11,
`_toolchain.py` T12-T13, `_cmd.py` T14-T16; T<n> is `test_t<n>_` and words of its row. A refusal
test first shows the same input accepted.

| | Proves | Break |
|---|---|---|
| T1 | `cycle_open`'s table; the ids of 5.1; `cycle_next_id`; 5.2 row 1 finished both ways; a second process opens no second cycle | skip the request write on re-entry |
| T2 | D4 by hand. None open: product opens. Product open: feature refused, hotfix opens. Both open: both refused. Hotfix alone: product opens, hotfix refused. `product` with a `CR`, `feature` with `brief`: refused | drop the class test |
| T3 | `CL-R2` by hand: none `""`; open; approved; approved then a contract edited, `stale`; `revise`; approved only in a closed cycle or `_standing`, `""` | read the latest decision of any cycle |
| T4 | `cycle_close`'s table through the real flush; a second close leaves `cycle.json` byte for byte; `git show <archive_commit>:<file>` prints a pruned file; 5.1 rows 1, 2 | take `HEAD` before the flush |
| T5 | A1 to A3 whole, then failing: an untracked, ignored or changed file; a linked directory; a live run; another cycle's run; a hotfix's subject. 5.1 row 3; pruning off. Under `sp ace é/`: tracked `AC-1.txt`, untracked `AC 1 é.txt`, named exactly in `kept` | drop `--ignored` |
| T6 | a raise after each of writes 2 to 5: listed by `cycles_unfinished`; the next close ends `finished` | make the request step fail when repeated |
| T7 | D8 by hand. Settled 89 days, exactly 90 days: kept. 90 days and 1 second: removed. Open, `spec`, or uncommitted, each 200 days: kept. None: `[]`. No readable `settled`: kept. A kill after the packet | compare with `>=` |
| T8 | 3.2's keys; the status table; the request rows of 5.1; two processes mint two ids; table tie: `kind_of(rel)` is `change-request`, `check_text` silent, cap and statuses the row's | allow `done` to `active` |
| T9 | The queue's order by hand: none, `[]`; one; `CR-002`, `CR-010`, `CR-1000` in that order; no other status is queued | sort the ids as strings |
| T10 | `settlement_wants` for each `(kind, choice)` of `decisions.KINDS`, and the names of 5.1 against the stub. 1.4 row 8 with the row fixture: `decision`, `spike`, `received`, note, packet text, and no key `kind`, `body` or `rel` in the file; a second call writes nothing; an older settlement's request `dropped`, a `done` one left; without the keys, `request_invalid` | key the identity on `decision` alone; accept `a.b` |
| T11 | `requests_reconcile` writes the request a settled record lacks. D10 by hand with the stub: no entry, an open one, a verdict recorded before `received`: `active`; recorded after: `done`; no spikes module: `active`. The real `settle_decision(..., "amend")` refuses `not_built`, no request file | take any verdict of the name |
| T12 | 3.3's rows, nothing written; D9 by hand: absent, `""`, `[]` unset; `"x"`, `["a"]` set; `env` by key; 5.1's toolchain row; a hub | treat `[]` as set |
| T13 | 1.4 row 9 on the real `init` file, then `current`; 5.4 over generated files: `applied` with the expected parse and the old lines, or `refused` with the bytes unchanged; then the values set by hand give `current` | skip the comparison of parses |
| T14 | 3.4's rows; 1.4 rows 1 to 3, the release by `approved_release`; approved, then a commit on the ref: still closes; `spec` settled `drop`: closes; a hub exits 2 where a single layout closes | exit 0 while `release` is open; read `decision_status` |
| T15 | through `bin/vsdd`, standard input closed, and with `VSDD_CALLER` set: exit 2, tree unchanged; with a terminal it closes | call `require_person` after the close |
| T16 | each message of 3.4, then its command, works | name `vsdd lock release` without `--force` |

X1 to X3: as `RS` describes them, not run. The environment is the template's; the two-process tests
wait at most 20 s.

## 8. Order of work, and what the builder returns

The base passes every check first. Steps, each with its tests: `S/requests.py`; `S/cycles.py`; the
settlement functions; `S/toolchain.py`; `S/cmd_cycle.py`; X1 to X3; the spec files, then `python3 -B
rewrite/tools/spec_lint.py`. While working run `tests/unit/test_cycles_*.py` with
`test_state_cycles.py`, `test_state_decisions.py` and `test_route.py`; the whole suite and
`tools/check.py` once before reporting. Not to touch: the list of section 2, `amend` and `open-spike`
in `decisions.KINDS`, any existing line of `S/cycles.py`.

The return is the template's seven items; the findings go into `extra-widen-cycles.json`.

**Open questions.**
1. Answered (D39): a never-released cycle closes once `brief` or `spec` is settled `drop`.
2. The user, once for this unit and `init-detect`: detection always fills `paths.source` and
   `paths.docs`, so an approved toolchain never supplies them. Is a detected value "unset"? Built: no.
