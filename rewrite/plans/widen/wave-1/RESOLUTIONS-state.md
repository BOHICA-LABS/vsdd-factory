# Resolutions: wave 1, state group

What was decided on `REVIEW-state.md` and written into the six plans (`records-locks`, `cycles`,
`catalogue`, `init-detect`, `registers-spikes`, `registers-ideas`). The plans cite this file as `RS`
for the promises between units of the wave (section 2), their cross tests (section 3) and the rules
that hold across the group (section 4). The planning close copies section 2 into `ORDER.md` section 6
of this wave and applies section 5; it could not be done here, where only the six plans and this
file may be written. Paths are abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG1-state-1 | fixed | `records-locks` takes a hunk in `U/test_state_cmds.py` (the three `test_cmd_decide*`) and changes `U/test_state_commits.py`: each opens its `release` decision through the new fixture `open_release`; "Changed promises" corrected. Promise P1 to `cycles`, which opens the decision through a fixture `approved_release` that passes `ref` and its digest when `decision_open` takes `ref`, so its unit tests pass at the base and on the stack; cross test X2. No order between the two units is needed |
| WG1-state-2 | fixed | `cycles` D6: `_CLOSABLE` reads the stored status, `decision_read(project, "release@<cycle>")["status"] == "approved"`; T14 and X2 close a cycle after a later commit on the ref; the sentence goes into `commands/cycle-close.md` |
| WG1-state-3 | fixed | One id rule (section 4), stated in `catalogue` 3.1 and followed by `cycles` (`CR`), `registers-spikes` (`SP`) and `registers-ideas` (`ID`); each register's regex is tied to its registry cell in its cross test, since the base rows have no `id` cell. `catalogue` writes the rule into `tables/identifiers.toml` (S1); the sentence for `conventions.md` is a finding for the spec pass (section 5) |
| WG1-state-4 | fixed | `catalogue` 3.1 adds `decision` and `spike`, both `"str?"`, to `[change-request.frontmatter]` (P3); `cycles` 3.2 states that `kind`, `body` and `rel` are derived and never written; T10 and X1 hold it |
| WG1-state-5 | fixed | `catalogue`'s `_outside` stands (P5). `registers-ideas` drops RI-1 (both parts), the `input_kind` stand-ins and the strict expected failure; its stand-in is `outside_inputs` (`kind_of` gives `None`); `INPUT_MAX_BYTES` is the only cap and `discover-collect.md` says so; X `inputs_are_committed` expects committed. Nothing is asked of `walls-read` |
| WG1-state-6 | fixed | One home: `decisions.story_done`, `accepted_records`, `spec_locked` of `records-locks` (P2). `catalogue`'s status rows 1 and 5 and the lock rule of `new` call them by an import inside the function, stood in by the fixture `locks`; cross test `X/test_records_locks__catalogue.py`; its finding (d) names `story_done` as the home the S3 readers move to |
| WG1-state-7 | fixed | One release: the survey holds a unit while its spike request is `active`; `cycles`' `requests_reconcile` makes the request `done` when `spikes.named_entry` holds a verdict recorded after the request was received (`cycles` D10, P6, X3). `spike_request_close` is gone; `spike close` writes the ledger only; `cycles` 1.3 and section 6 and `registers-spikes` section 4 say the same |
| WG1-state-8 | fixed | One grammar, `spikes.NAME_RE` (P6). `cycles`' `settlement_wants` imports it inside the function and refuses `bad_name`; X3 holds the two units to the same names |
| WG1-state-9 | fixed | `cycles`' pair (`settlement_wants` before the record, `settlement_sync` after) is the one interface; `records-locks` withdrew its proposal and names the pair in 1.3. The named hunk for `survey-plan` in `S/decisions.py` is for wave 2's `paths.txt` (section 5) |
| WG1-state-10 | fixed | `records-locks`' push answers `refused` with its own message M4 when the mount's head and the listed head share no commit; M4 prints `shlex.join(mount.rc_push_command(remote))`, the one home of that command in `init-detect` (P7), which now carries `-c core.hooksPath=/dev/null`. Probe F7 was run at this close (section 4); cross test `X/test_init_detect__records_locks.py` |
| WG1-state-11 | needs-a-person | The orchestrating session must correct `step-6/first-run.md` 3.2 (a file this close may not write) before the first-run unit is built or stacked with `catalogue`: add `factory/specs/architecture/SS-01.md` (`id`, `title`, `status: active`) and `factory/specs/product/domain/capabilities.md` (`title`; a heading `## CAP-001: ...`). `catalogue` section 4 states the need |
| WG1-state-12 | fixed | Every plan now names the paths and promises it needs; the `paths.txt` lines, the Promise rows and the stack order are in sections 2 and 5 for the close to apply |
| WG1-state-13 | fixed | The "runs no git" sentence of `topics/decisions.md` is `cycles`' (its section 6). The texts for `topics/state-api.md` (`guidance_locked`) and `topics/spec-lock.md` stay findings of `records-locks`, because no package implements those files: the spec pass lands them before wave 2 plans `artifacts-rule` (section 5) |
| WG1-state-14 | needs-a-person | Another group's plan and the triage file: the close gives P3SEAM-24 part 3 to `walls-read` (`widen-wave1.json`, its plan, `TH/test_walls_read_*.py`) and names an owner for `S4B-delivery-1`. `records-locks` section 6 hands both on |
| WG1-state-15 | fixed | `cycles.run_removable(project, run) -> dict \| None` is the one proof before a run directory is removed (A2); `status` (wave 2) calls it for its retention; `records-locks` 1.3 names it and proposes no `runs_prune` |
| WG1-state-16 | fixed | `cycles` 1.3 names the guard: `survey-plan` replaces `route._request_queued` by `requests.requests_queued` before anything calls `request_new`, `cycle_open` or the settlement |
| WG1-state-17 | fixed | Decided by the spec (T-REMOTE): `init` records no remote; with several remotes the first push is refused and names the `git config` command (M2). `init-detect` D8 writes it into `commands/init.md`; the cross test of P7 has the two-remote project |
| WG1-state-18 | fixed | `records-locks` D8: an amendment run counts only while its lock entry, or its parent's, is not stale; worked examples in `pred::spec_locked_examples`; the sentence for `topics/spec-lock.md` is a finding |
| WG1-state-19 | fixed | The private copies stay in wave 1. Future homes: `artifacts.next_id` for numbers, a `render` beside `split` in `V/frontmatter.py` for frontmatter; `catalogue` records the one finding (e), for `close-out`, the proposed owner of `V/frontmatter.py`, which the close confirms (section 4 has the detail) |
| WG1-state-20 | fixed | `vsdd new deferred-item` exits 2 naming `vsdd defer add` (`catalogue` 1.4, #30); the remedy is run in `X/test_catalogue__registers_ideas.py` |
| WG1-state-21 | fixed | `commits.state_remote` is renamed `commits.push_remote`; both plans say that it and `mount.state_remotes` are two facts and that `team-core` replaces both |
| WG1-state-22 | fixed | The rule "Test files" (section 4), cited by `records-locks`, `cycles`, `registers-spikes` and `registers-ideas` |
| WG1-state-23 | fixed | `catalogue` test #40 pins the built text path: a text artifact that is no UTF-8 is still `unreadable`, and every `_unknown` case of `U/test_artifacts.py` still is |
| WG1-state-24 | needs-a-person | One question to the user, carried by `cycles` (question 2) and cited by `init-detect` D2: detection always fills `paths.source` and `paths.docs`; is a detected value "unset" for an approved toolchain? Built: no |

## 2. Promises (for this wave's `ORDER.md`, section 6)

Both units are built at once. The consumer codes against the signature, stands it in in its unit
tests, and writes the cross test.

| | Provider | Consumer | Signature | Cross test |
|---|---|---|---|---|
| P1 | `records-locks` | `cycles` | `decisions.decision_open(..., accepted=(), ref="")`. Kind `release` needs `ref` (`^refs/[A-Za-z0-9][A-Za-z0-9._/-]*$`, no `..`) and `digest = digests.release_digest(project, ref)`, 40 or 64 hex digits, else `StoreRefused("bad_digest")`. `decision_status(project, "release@<c>")` reads `stale` when the ref names another commit, cannot be read, or the record has no `ref`; the stored `status` stays `approved` | `X/test_records_locks__cycles.py` |
| P2 | `records-locks` | `catalogue` | `decisions.story_done(project, story) -> bool` (a `story` closure in any cycle holds `delivery.merged_sha`); `decisions.accepted_records(project) -> frozenset[str]` (the `accepted` of every `spec` decision stored `approved`, in any cycle); `decisions.spec_locked(project) -> bool` (the latest `spec` decision is stored `approved` and no amendment run is live). Each raises only `StoreCorrupt` | `X/test_records_locks__catalogue.py` |
| P3 | `catalogue` | `cycles` | `[change-request.frontmatter]` keeps `id`, `title`, `status`, `received`, `cycle`, `amendment` and gains the optional strings `decision` and `spike`; the row's `id` cell is `^CR-(\d{3,})$` | `X/test_catalogue__cycles.py` |
| P4 | `catalogue` | `registers-spikes` | `[spike-ledger-entry.frontmatter].verdict` gains a last value `""`, which makes the key optional; the row's `id` cell is `^SP-(\d{3,})$` | `X/test_catalogue__registers_spikes.py` |
| P5 | `catalogue` | `registers-ideas` | `_outside = [".factory/research/inputs/**"]`: for such a path `kind_of` gives `None`, `check_text` gives `[]`, and flush commits the file. The `[idea]` and `[deferred-item]` rows keep accepting the files of `registers-ideas` section 4 (a); the `[idea]` `id` cell is `^ID-(\d{3,})$`. `vsdd new deferred-item` exits 2 naming `vsdd defer add` | `X/test_catalogue__registers_ideas.py` |
| P6 | `registers-spikes` | `cycles` | `spikes.NAME_RE`, compiled `^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`; `spikes.named_entry(project, name) -> dict \| None`, the newest entry of that name, its `verdict` and `recorded` `""` until `spike close` sets both (`recorded` a UTC stamp of `store.now`) | `X/test_registers_spikes__cycles.py` |
| P7 | `init-detect` | `records-locks` | `mount.rc_push_command(remote: str) -> list[str]`: `["git", "-c", "core.hooksPath=/dev/null", "push", remote, "refs/remotes/<remote>/factory-artifacts:refs/heads/factory-artifacts-rc", ":refs/heads/factory-artifacts"]` | `X/test_init_detect__records_locks.py` |

## 3. The cross tests

Each goes through both units' real entry points, is written by the consumer, is left out of a unit's
own runs, and first runs on a stack that holds seam 1 (which makes `X/` a collected test path), the
provider and the consumer.

- **X1, `X/test_catalogue__cycles.py`** (`cycles`). The two settlement requests (`amend`; `open-spike
  name=x`) that `settlement_sync` writes pass the real registry, `vsdd validate` and `flush`; the
  file holds no key `kind`, `body` or `rel`; `REQUEST_ID_RE` equals the row's `id` cell; `CR-1000`
  validates and is listed.
- **X2, `X/test_records_locks__cycles.py`** (`cycles`). `release@<cycle>` opened with the real `ref`
  and `digests.release_digest`, then approved by `vsdd decide`; one commit on the ref;
  `decision_status` reads `stale` and the stored status `approved`; `vsdd cycle close --version`
  closes the cycle. Break: read `decision_status` in `_CLOSABLE`.
- **X3, `X/test_registers_spikes__cycles.py`** (`cycles`). An `active` spike request for a name, made
  as `cycles` T10 makes it; the worktree made as `registers-spikes` fact 5; the real `vsdd spike open
  --name` and `vsdd spike close --name`; `requests_reconcile` makes the request `done`, and a closed
  entry of the same name recorded before the request does not. `settlement_wants` refuses `bad_name`
  for the names `vsdd spike open --name` refuses (`a.b`, a space, 49 characters) and accepts the rest.
- **`X/test_records_locks__catalogue.py`** (`catalogue`, its #39). A story with a delivery closure
  written through the real stores lists `done`, also when its frontmatter names another cycle; an
  ADR in the `accepted` of an approved `spec` decision lists `accepted`; `vsdd new contract` refuses
  while the specification is locked and stamps inside a live amendment run.
- **`X/test_catalogue__registers_spikes.py`** (`registers-spikes`). `vsdd spike open`, then
  `commits.flush` commits the open entry on the real table; `ID_RE` equals the row's `id` cell;
  `SP-1000` validates.
- **`X/test_catalogue__registers_ideas.py`** (`registers-ideas`). `validate_and_list_read_the_registers`;
  `inputs_are_committed` (through `bin/vsdd`, one source, then a flush); `id_cell_tie` (`ID-1000`
  validates); `new_names_defer_add` (`vsdd new deferred-item` exits 2, and the `vsdd defer add` it
  names then writes the item).
- **`X/test_init_detect__records_locks.py`** (`records-locks`). `fresh_then_push`: the real `vsdd
  init --fresh` over a remote that holds the old branch, the push `refused` with M4, the printed
  command run, then `synced`. `two_remotes`: a project the real `init` created with the remotes
  `origin` and `fork`: `refused` with M2, its command run, then `synced`.

## 4. Rules that hold across the group

- **The id rule.** A sequence whose width the base does not pin is open-ended: `id =
  '^<P>-(\d{3,})$'`, `mint = "<P>-{n:03d}"`; it grows a fourth digit past 999 and is never "full".
  That is ADR, VP, FLOW, HS, ID, SP, CR, and the items but capability (`<P>-\d{3,}`). A number is
  capped only where the base pins its width: the contract number in its group and the story number
  (pinned rows), and `SS-\d{2}`, `CAP-\d{3}`, `SCR-\d{3}` (`artifacts._CONSTANT_REF_PATTERNS`, story-path
  code that `catalogue` ties to its rows and does not rewrite). Widening those three is a finding for
  `close-out`, not built.
- **Test files.** An artifact file a test of any state unit writes is valid under `catalogue` 3.1 as
  well as at the base, because the stack runs every unit's tests under `catalogue`'s registry: `id`
  and `title`, where the kind has them, present as quoted strings; an id by the id rule; frontmatter
  lines flat (no nested map, no multi-line value) and at most 200 characters. The reviewer checks it.
- **Stand-ins.** A promise is stood in only in the consumer's unit tests, by the fixture its plan
  names (`approved_release`, `request_row`, `spikes_stub`, `locks`, `outside_inputs`,
  `support.promised_registry`, a stood-in `rc_push_command`). No product code holds a copy of
  another unit's rule: `cycles` and `records-locks` reach `spikes` and `mount.rc_push_command` at
  call time.
- **Frontmatter emitters and number allocators** (WG1-state-19). Private in wave 1: the emitters of
  `cycles` (`S/requests.py`), `spikes.render_entry`, `registers.render_frontmatter` and
  `catalogue.stamp`; the allocators `cycles.cycle_next_id`, the CR number, the SP number,
  `registers._next_idea_number` and `artifacts.next_id`. Their homes when folded: `artifacts.next_id`,
  and a `render` beside `split` in `V/frontmatter.py`, which refuses control characters (the spike
  ledger replaces them with spaces before it calls). `close-out` folds them; T-MINT (`team-records`)
  then replaces one allocator.
- **Probe F7** (run here, git 2.50.1, `mktemp -d`, a bare remote holding the old state branch and a
  local orphan one). `git merge-base <local> <remote head>` printed nothing and exited 1; `git
  merge` of the remote head was `fatal: refusing to merge unrelated histories`; the command of P7
  printed ` - [deleted] factory-artifacts` and ` * [new branch] origin/factory-artifacts ->
  factory-artifacts-rc` and removed the tracking ref of `factory-artifacts`, so the next push creates
  the branch; without `-c core.hooksPath=/dev/null` a failing `pre-push` hook stopped it.

## 5. For the planning close

**`paths.txt`, lines to add.**

```
records-locks     hunk next/tests/unit/test_state_cmds.py
records-locks     own  next/tests/cross/test_init_detect__records_locks*.py
cycles            own  next/tests/cross/test_catalogue__cycles*.py
cycles            own  next/tests/cross/test_records_locks__cycles*.py
cycles            own  next/tests/cross/test_registers_spikes__cycles*.py
catalogue         own  next/plugins/vsdd-factory/py/vsdd/state/catalogue.py
catalogue         own  next/tests/cross/test_records_locks__catalogue*.py
registers-spikes  own  next/tests/cross/test_catalogue__registers_spikes*.py
registers-ideas   own  next/tests/cross/test_catalogue__registers_ideas*.py
```

**Spec files, one owner each** (under `rewrite/spec/`; none is named by two plans).
`records-locks`: `topics/{digests,run-lock,state-commits}.md`, `records/{decision,run,lock}.md`,
`commands/lock-release.md`. `cycles`: `commands/{cycle-close,survey,decide}.md`,
`topics/{cycles,decisions}.md`, `records/cycle.md`, `artifacts/change-request.md`,
`tables/{routes,preconditions,decision-kinds}.toml`. `catalogue`:
`commands/{new,list,refs,coverage,validate}.md`, `topics/{templates,artifact-rules}.md`,
`tables/identifiers.toml`. `init-detect`: `commands/init.md`, `topics/state-directory.md`.
`registers-spikes`: `commands/spike-{open,record,close}.md`, `artifacts/spike-ledger-entry.md`.
`registers-ideas`: `commands/{defer-add,defer-list,retire,idea-register,report-debt,discover-collect}.md`,
`artifacts/{idea,deferred-item}.md`. One to settle: `topics/artifact-rules.md` is under no package's
Implements, so the close either gives it to `catalogue` or makes its edit a finding.

**Stack order for the cross tests** (corrected at the close, WC1-19: `ORDER.md` 8). Seam 1; then
`init-detect`; then `records-locks`; then `catalogue`; then `registers-spikes`; then `cycles` and
`registers-ideas`. A state unit is cut from the trunk, so on
any stack without seam 1 below it its cross test is not collected, and nothing says so. `catalogue`
goes on a stack with the first-run unit only after WG1-state-11.

**The spec pass** (files no package implements; the orchestrating session's).
- `conventions.md`, Identifiers: "`NNN` is three digits at least: a sequence grows a fourth digit
  past 999 and is never full, except where the pattern caps it: the contract number in its group,
  the story number in its epic, `SS-NN`, `CAP-NNN`, `SCR-NNN`."
- `topics/state-api.md` (`guidance_locked` is `spec_locked` and an open cycle) and
  `topics/spec-lock.md` (`spec_locked` takes no path; an amendment run counts only while its lock
  entry is not stale), from `records-locks`' findings, before wave 2 plans `artifacts-rule`.
- `AU-P2-11`, parts 2 and 3 (`retired.toml`, `decisions.md`).

**Wave 2.** `survey-plan`: a named hunk in `S/decisions.py` (`built=True` for `amend` and
`open-spike`; `requests.settlement_wants` before the record is written, `settlement_sync` after);
`requests.requests_queued` in place of `route._request_queued`; `commits.push(root)` in place of
`checkpoint._push_gap(root)`; the calls of `cycle_open`, `requests_reconcile`, `toolchain_*`,
`standing_prune`, `own_spec_status` and `registers.apply_selection`. `status`: retention through
`cycles.run_removable`. `team-core`: one reading of the remote in place of `commits.push_remote` and
`mount.state_remotes`. `artifacts-rule`: the lock check of `validate` and `new` through
`artifact_locked`.

**Other groups.** `walls-read`: P3SEAM-24 part 3 (WG1-state-14); no `[reveals]` row for research
inputs (WG1-state-5). The fence: the overlay of WG1-state-11; an owner for `S4B-delivery-1`.

**For the user.** WG1-state-24 (above). Carried by the plans, unchanged by this close: may `vsdd
cycle close` close a cycle that was never released (`cycles`, question 1); is a child run wanted in
1.0 (`records-locks`); who builds the detection of `[release]`, and for which keys (`init-detect`
D10).
