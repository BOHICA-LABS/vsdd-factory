# Seam review: wave 1, state group

Units: `records-locks`, `cycles`, `catalogue`, `init-detect`, `registers-spikes`, `registers-ideas`.
Read: the six plans in full; `../SHARED-FILES.md`; `../ORDER.md` sections 4 to 6; `ORDER.md` and
`paths.txt` of this wave; the code at trunk `6d2ae47e` where a seam was in doubt (`S/artifacts.py`,
`S/decisions.py`, `S/commits.py`, `S/store.py`, `S/runs.py`, `S/locks.py`, `S/mount.py`,
`S/detection.py`, `S/route.py`, `S/__init__.py`, `C/dispatch.py`, `V/config.py`, `V/frontmatter.py`,
the three policy tables, the schemas, `U/_repo.py`, `U/state_fixtures.py`, `U/story_ready.py`,
`U/test_state_cmds.py`, `U/test_state_facade.py`, `tools/check.py`), and the spec as the checkout
holds it. Paths are abbreviated as in `../ORDER.md`; `X/` is `next/tests/cross/`.

**Verdict.** Not ready to build as written: one blocker, ten majors. The six units own disjoint
files and can all be built at once, but only after the planning close turns the cross-unit needs
below into Promises in this wave's `ORDER.md` section 6, with the cross tests and `paths.txt` lines
they need. Without WG1-state-1's resolution `cycles` must come after `records-locks`.

What holds (checked, no finding): the facade needs no edit of `S/__init__.py` (it scans each module's
literal `__all__`); the new names `spec_locked`, `guidance_locked`, `artifact_locked`, `spike_entry`
are in `topics/state-api.md`, so `test_flat_names_are_state_api_names` passes; no new module is named
after an exported name; the new command families (`cycle`, `spike`, `defer`, `retire`, `idea`,
`report`, `discover`, `new`, `list`, `refs`, `coverage`) do not collide in `_family_modules`; every
writer takes `flush.lock` through `store.locked`, which is re-entrant per path and thread, so
`cycle_close` may flush inside it; no schema carries `additionalProperties: false`, so the new record
fields `ref`, `accepted` and the closure key `proven` validate; `[[item]]` and `_outside` do not break
the other readers of `artifacts.toml` (`V/config.py::_artifact_caps`, `tools/check.py`,
`U/test_policy.py` all filter on dict rows); `flush` checks artifacts with `references=False`, so
catalogue's D12 does not reach flush; `init-detect`'s rendered `factory.toml` (one `key = value` line
per key, unset `""` or `[]`) is the form `cycles`' toolchain grammar (5.4) reads.

## Findings

### Blocker

**WG1-state-1 (blocker; records-locks, cycles).** `records-locks` 3.2 makes `decision_open(kind=
"release")` refuse `bad_digest` without a `ref` and a 40- or 64-hex digest, and makes a release
record with no `ref` read `stale`. Its "Changed promises" says no caller at the base meets this. Two
do: `U/test_state_cmds.py::test_cmd_decide` and `::test_cmd_decide_log_failure_after_settle` call
`decision_open(root, cycle="product-1", kind="release", packet="# Release\n")` and then
`vsdd decide release approve`. That file has no line in `paths.txt`, and `records-locks` says it
leaves it alone, so its own "whole suite once" cannot pass. Second, `cycles` approves
`release@<cycle>` through the real base `decision_open`/`settle_decision` for 1.4 rows 1 to 3, T14 and
T16. Cut from the trunk, it cannot pass `ref=` (a `TypeError` at the base). Stacked over
`records-locks`, every one of those tests fails at `bad_digest`.
*Resolution.* (a) `paths.txt`: `records-locks hunk next/tests/unit/test_state_cmds.py`. The two
tests open the decision with `ref` and `digest=digests.release_digest(root, ref)`. Correct
"Changed promises" in the plan. (b) Add a Promise to this wave's `ORDER.md` section 6, from
`records-locks` to `cycles`: `decision_open(..., accepted=(), ref="")`; `release` needs `ref` and a
whole commit id; `decision_status("release@<c>")` reads `stale` when the ref names another commit.
`cycles` puts its release reading behind one helper in `S/cmd_cycle.py` (see WG1-state-2), and its
unit tests stand that helper in. `cycles` also writes `X/test_records_locks__cycles.py`, which opens
and approves the decision through the real `ref` and digest and closes the cycle. Add the line
`cycles own next/tests/cross/test_records_locks__cycles*.py`. If the close prefers ordering, `cycles`
is After `records-locks`.

### Major

**WG1-state-2 (major; cycles, records-locks).** `cycles` D6 lets `vsdd cycle close` close a cycle
only when `release@<cycle>` "reads approved", through `decision_status`. Under `records-locks` D4,
that status turns `stale` as soon as the measured ref moves. Any commit on it after approval does
this: the release's own merge or tag commit, the next story. So after a real release the command
exits 1 and the cycle cannot be closed by the command at all. Staleness guards the time between
approval and the release, not after it.
*Resolution.* `_CLOSABLE` reads the stored status (`decision_read(...)["status"] == "approved"`), as
`records-locks` D1 does for `spec_locked`. T14 gains a case: approved, then one commit on the ref,
and the cycle still closes. Write the sentence into `commands/cycle-close.md`.

**WG1-state-3 (major; catalogue, cycles, registers-spikes, registers-ideas).** The id width
disagrees. `catalogue` 3.1 gives the registers exactly three digits (`^SP-(\d{3})$`, `^ID-(\d{3})$`,
`^CR-(\d{3})$`, and likewise ADR, VP, HS, SCR, FLOW), and its `next_id` refuses "the group is full".
The three register units go past 999: `cycles` `REQUEST_ID_RE = CR-(\d{3,})` with T9's `CR-1000`;
`registers-spikes` D3 "more past 999", with `ID_RE ^SP-\d{3,6}$`; `registers-ideas`
`g::rule_examples` `ID-999` gives `ID-1000`. On the stack the thousandth entry fails `check_text`
(`id_mismatch`), so the tools refuse `entry_invalid` or `artifact_invalid`. A listing that raises
`StoreCorrupt` on an invalid file (cycles' `requests_list`) then makes the whole queue unreadable.
Each unit passes alone. `tables/identifiers.toml` says only `NNN`.
*Resolution.* Fix one rule in this wave's `ORDER.md`: the `id` cells of the open-ended kinds are
`^<P>-(\d{3,})$`, with mint `<P>-{n:03d}`. "Group full" stays only where the pattern itself caps: the
contract number within a group, the story number, `SS-NN`. Each register's own regex equals its cell,
held by a table-tie test in that unit. Add the sentence to `conventions.md`, Identifiers.

**WG1-state-4 (major; cycles, catalogue).** `cycles` writes `decision` and `spike` into a
change-request's frontmatter (D3). At the base, `_check_frontmatter_keys` refuses any key the row
lacks, and `catalogue`'s 3.1 does not add these two: "every other cell stays as shipped". On the
stack, `settlement_sync` refuses `request_invalid`, and X1
(`X/test_catalogue__cycles.py::test_settlement_requests_validate_and_flush`) fails. The request dict
also carries the derived `kind`, `body` and `rel`. If the builder writes any of them as frontmatter,
the same refusal follows.
*Resolution.* `catalogue` 3.1 adds `decision = "str?"` and `spike = "str?"` to
`[change-request.frontmatter]`. Record it as a Promise from `catalogue` to `cycles` in section 6.
`cycles` 3.2 states that `kind`, `body` and `rel` are derived and never written. Add the line
`cycles own next/tests/cross/test_catalogue__cycles*.py`.

**WG1-state-5 (major; registers-ideas, catalogue; cross-group walls-read).** The two units solve
research inputs in opposite ways. `catalogue` D3 puts `.factory/research/inputs/**` in a top-level
`_outside` array: no kind, `kind_of` gives `None`, `check_paths` skips the file, flush commits it.
`registers-ideas` RI-1 asks for a new kind `[research-input]` with `max_bytes = 256000`, and for a
`walls.toml [reveals]` row `"list research-input"` from `walls-read`. It writes
`c::flush_commits_inputs` as a strict expected failure. On a stack holding `catalogue`, that test
passes, and a strict xfail that passes is a failure. Worse, if `walls-read` adds the row and no kind
exists, `tools/check.py::policy_tables_are_consistent` fails ("reveals key matches no artifact kind").
The spec sides with `catalogue`: `artifacts/research-report.md` says collected inputs "are not
reports", and no artifact file exists for them.
*Resolution.* Keep `catalogue`'s `_outside`. `registers-ideas` drops RI-1 (both parts), the
`input_kind` stand-in and the strict xfail. `inputs_are_committed` in
`X/test_catalogue__registers_ideas.py` expects `committed`, and `walls-read` is asked for nothing.
`INPUT_MAX_BYTES` is then the only cap. State that limit in `discover-collect.md`, since flush no
longer bounds these files. The write proof stays `classes_of` = `("research-inputs", "research")`,
because `check_text` returns `[]` for an `_outside` path.

**WG1-state-6 (major; records-locks, catalogue).** Three facts each get two definitions (K8).
(1) Story done. `records-locks` `story_done`: a `story` closure in any cycle holds
`delivery.merged_sha`. `catalogue` D10 row 1: the closure of the story's own frontmatter `cycle`.
(2) ADR accepted. `records-locks` `accepted_records`: the `accepted` lists of `spec` decisions stored
`approved`, any cycle, frozen for good. `catalogue` row 5: "an approved spec decision lists it", with
stored or computed status left open. (3) The lock. `catalogue`'s meanwhile rule refuses spec paths in
`vsdd new` while `spec_approved` holds (digest-based). `records-locks`' `spec_locked` reads the stored
status and opens under a live amendment. So in an amendment run, `new` refuses the very files the run
exists to write. And after an edit behind the hook (digest stale), `new` writes into a set
`spec_locked` calls locked. `artifact_locked` (the hook, from `artifacts-rule` in wave 2) and
`vsdd list` would then disagree about the same file. `catalogue`'s finding (d) also proposes a third
home, "one predicate in `S/cycles.py`".
*Resolution.* One home: `decisions.story_done`, `accepted_records` and `spec_locked` of
`records-locks`, with signatures fixed as a Promise from `records-locks` to `catalogue`. `catalogue`'s
STATUS_ROWS 1 and 5, and the lock rule of `new`, call them through a lazy import, stood in by its unit
tests. `catalogue` writes `X/test_records_locks__catalogue.py`. Add the line
`catalogue own next/tests/cross/test_records_locks__catalogue*.py`. Finding (d) names
`decisions.story_done` as the home that the five S3 readers move to at close-out.

**WG1-state-7 (major; cycles, registers-spikes).** A unit blocked on `open-spike name=<n>`
(P3OPS-14) is released by one of two mechanisms, and `survey-plan` is promised both. In `cycles`, the
spike request becomes `done` through `requests.spike_request_close(project, name)`. The plan names its
caller twice, inconsistently: `survey-build`'s `spike close` (1.3) and "S6's `spike close`"
(section 6, part 4). In `registers-spikes`, `spike close` writes the ledger only, and the release is
read from `spikes.named_entry(project, n)["verdict"]`. Nothing in wave 1 calls `spike_request_close`,
so a spike request stays `active` for good.
*Resolution.* One release condition, written into this wave's `ORDER.md`: the survey holds the unit
while its decision's spike request is `active`. The ledger is the truth. `requests_reconcile`
(`cycles`) sets a spike request `done` when `spikes.named_entry(project, spike)` holds a verdict. This
is kill-safe, as D2 is, and needs no call from `spike close`. Make it a Promise from
`registers-spikes` to `cycles`, with `X/test_registers_spikes__cycles.py` and a `paths.txt` line for
`cycles`. Correct `cycles` 1.3 and section 6 part 4, and `registers-spikes` section 4, to say so.

**WG1-state-8 (major; cycles, registers-spikes).** The two units use different grammars for a spike
name. `cycles`' `settlement_wants` accepts any `store.safe_segment`
(`^[A-Za-z0-9][A-Za-z0-9._-]*$`, no length bound). `registers-spikes` `NAME_RE` is
`^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`. A settlement `open-spike name=a.b`, or a 49-character name, writes
an `active` spike request that the runner can never open (`bad_name`). The unit then waits for good,
and nothing reports it.
*Resolution.* One grammar, `spikes.NAME_RE`, fixed in section 6. `settlement_wants` uses it through a
lazy import, or a pinned copy held equal by the cross test of WG1-state-7. The settle refuses
`bad_name` before the decision record is written (`survey-plan`'s hunk).

**WG1-state-9 (major; records-locks, cycles; wave 2 survey-plan).** The hook in `settle_decision`
that writes the request files is proposed twice. `records-locks` (open question 2) proposes
`requests.settle_request(project, *, cycle, decision, choice, values, note, now) -> str`, before the
record is written. `cycles` proposes `settlement_wants(kind, choice, values)` before and
`settlement_sync(project, cycle, record)` after, under `flush.lock`, with the record first as the
kill rule (D2). The two differ in names, shapes and order. And nobody owns `S/decisions.py` in wave
2: `survey-plan` owns "the survey and checkpoint modules", and `team-records` (wave 5) owns
`decisions.py`.
*Resolution.* `cycles`' pair is the only interface; `records-locks` withdraws its proposal. The
wave-2 `paths.txt` gives `survey-plan` a named hunk in `S/decisions.py`: the call pair, and
`built=True` for `amend` and `open-spike`. The 1.3 table of `records-locks` says so.

**WG1-state-10 (major; records-locks, init-detect).** After `vsdd init --fresh`, the local state
branch is an orphan while the remote still holds the old history. `records-locks`' push rightly
answers `refused`. But its remedy M1 tells the person to run
`git -C .factory merge refs/remotes/<remote>/factory-artifacts`. Git refuses that ("refusing to merge
unrelated histories"), and with `--allow-unrelated-histories` it would bring back the pre-1.0 state
that `--fresh` set aside (K13). The working remedy is `init-detect`'s `next` line (3.1), which pushes
the old head to `factory-artifacts-rc` and deletes `factory-artifacts` on the remote. That line is
itself unprobed (F7).
*Resolution.* `push` treats "no merge base between the mount's head and the listed head"
(`git merge-base` exit 1) as its own `refused` message, naming that command. The text has one home:
`init-detect` exposes the argument list it already builds as `mount.rc_push_command(remote) ->
list[str]` (Promise from `init-detect` to `records-locks`), and `records-locks` imports it lazily. Add
`X/test_init_detect__records_locks.py`: `--fresh` over a remote copy, the push refused, the printed
command run, then `synced`. Add a `paths.txt` line for `records-locks`. If F7 fails, both messages
change together.

**WG1-state-11 (major; catalogue; the fence).** `step-6/first-run.md` 3.2's contract names
`subsystem: SS-01` and `capability: CAP-001`, and its epic `capabilities: [CAP-001]`. The overlay
holds neither file. Post-check 6 runs `artifacts.check_paths` with the default `references=True`, so
on any stack that holds `catalogue` (D12, and the typed epic `capabilities`), the loader fails at
`dangling_reference`. Then the story run made from the stack's top fails at load (`../ORDER.md`
section 5). `catalogue` raises this itself; this review confirms the cause and adds the epic.
*Resolution.* The orchestrating session corrects `step-6/first-run.md` 3.2 now, before the
first-run unit is built. It adds `factory/specs/architecture/SS-01.md` (`id`, `title`,
`status: active`) and `factory/specs/product/domain/capabilities.md` (`title`; `## CAP-001: ...`).
Both are valid at the base. Otherwise `catalogue` cannot go on a stack with that unit until a fix
round.

### Minor

**WG1-state-12 (minor; all six).** `paths.txt` lacks lines the plans need, and section 6 of this
wave's `ORDER.md` has no row for any state need.
- Missing `own` lines: `catalogue` for `S/catalogue.py`; the cross tests
  `X/test_catalogue__{cycles,registers_spikes,registers_ideas}*.py`; those added by WG1-state-1, 6,
  7 and 10.
- The hunk of WG1-state-1.
- Each unit's spec files: `records-locks` seven, `cycles` ten, `catalogue` seven, `init-detect`
  two, `registers-spikes` four, `registers-ideas` eight. None overlap except as WG1-state-13 says.
- The state units are cut from the trunk, not from seam 1. A cross test runs only on a stack with
  seam 1 below the state units. Otherwise it is never collected, and nothing says so.
*Resolution.* Add the lines and the Promise rows (provider, consumer, signature, cross test). Stack
seam 1 below the state units.

**WG1-state-13 (minor; records-locks, cycles).** `records-locks` hands the "runs no git" sentence of
`topics/decisions.md` on as a finding for S4. `cycles` edits that file in this wave (Qualified
identifiers; P3OPS-14). *Resolution.* Give the sentence to `cycles`, which owns
`topics/decisions.md` this wave. `records-locks`' D2 on `guidance_locked` contradicts
`topics/state-api.md`, and its plan leaves that as finding text only. The spec pass must land it
before `artifacts-rule` (wave 2) reads that file.

**WG1-state-14 (minor; records-locks; cross-group walls-read).** Nobody writes P3SEAM-24 part 3, the
test that a Read or Grep in the run's story worktree refreshes the lock. `records-locks` hands it to
`walls-read`. `walls-read`'s plan calls it `records-locks`' and only wires Read, Grep and Glob.
`S4B-delivery-1` has no unit either. *Resolution.* In `widen-wave1.json` and `walls-read`'s plan,
give part 3 to `walls-read` (`TH/test_walls_read_*.py`). Name an owner for `S4B-delivery-1`: the
fence's delivery owner, or `close-out`.

**WG1-state-15 (minor; cycles, records-locks).** Run pruning has two proposed homes. `cycles` A2
deletes `local/runs/<run>/` from `S/cycles.py` at close. `records-locks` proposes `runs.runs_prune`
in `runs.py` for the 30-day retention of `status` (wave 2). *Resolution.* `cycles`' proof (the record
validates, names the cycle, has `ended`) is the one predicate. Make it a named function, and have
`status` call it rather than write a second. Record the home.

**WG1-state-16 (minor; cycles; fenced S/route.py).** `route._request_queued` counts any `*.md`
under `.factory/requests/` as queued. Once a `done`, `dropped` or `active` request exists (D7,
settlement), the route answers the guard for good. No shipped flow writes a request in wave 1, so the
fault is latent. *Resolution.* `cycles` 1.3 names this guard explicitly for `survey-plan`: it is
replaced by `requests.requests_queued` before anything calls `request_new`, `cycle_open` or the
settlement.

**WG1-state-17 (minor; records-locks, init-detect).** When `init` creates the state branch, it sets
no `branch.factory-artifacts.remote`. `init` treats `origin` as the state's remote (D8;
`mount_state`), yet with two remotes (origin and a fork) `records-locks`' push refuses M2 at every
checkpoint. *Resolution.* Decide in one place. Either `init-detect` records
`branch.factory-artifacts.remote=origin` when it creates with an origin present, or M2 is the
intended first-run experience and `commands/init.md` says so. One test covers it: a project with two
remotes, created, then pushed.

**WG1-state-18 (minor; records-locks).** `amendment_live` counts any run record whose `ended` is
empty. A killed amendment run therefore leaves `spec_locked` and `guidance_locked` false until a
takeover or `lock release` ends it: an "unlocked" answer about a run nobody is running (K4). The spec's
"live" supports the reading. *Resolution.* Count an amendment run only while it, or its parent, holds
a lock entry that is not stale (`lock_holder`, `lock_is_stale`), and test with a stale entry. Or state
the window as a limit in `topics/spec-lock.md`.

**WG1-state-19 (minor; cycles, registers-spikes, registers-ideas, catalogue).** There are four
private frontmatter emitters (`cycles`; `registers-spikes` `render_entry`; `registers-ideas`
`render_frontmatter`; `catalogue`'s stamp) and five next-number allocators (`cycle_next_id`, the CR
number, SP, ID, `artifacts.next_id`). They disagree on control characters: replaced by a space in
spikes, refused in ideas and cycles. Code built at the same time cannot be shared.
*Resolution.* Keep the private copies in wave 1; each is already tested round trip through
`frontmatter.split` and `check_text`. Fix the future homes now, so wave 2 adds no fifth:
`artifacts.next_id` for ids, and a `render` beside `split` in `V/frontmatter.py`, a file no unit owns
today. Name its owner (`close-out`, or a wave-2 unit), and record one finding for folding the copies.
T-MINT (`team-records`) replaces the allocators.

**WG1-state-20 (minor; catalogue, registers-ideas).** A deferred item has two writers with different
rules. `vsdd new deferred-item` (`catalogue`: path-segment name, and `decided` must be given) and
`vsdd defer add` (`registers-ideas`: NFKD slug, `decided` set to the UTC date). `skills/defer.md`
uses `defer add`. *Resolution.* `new deferred-item` exits 2 naming `vsdd defer add` (add it to #30).

**WG1-state-21 (minor; records-locks, init-detect).** `mount.state_remotes` (the remotes holding the
state branch) and `commits.state_remote` (the remote to push to) are near-identical names for two
facts, both of which `team-core` replaces with T-REMOTE's one reading. *Resolution.* Rename the
second `push_remote`, and record both for `team-core`.

**WG1-state-22 (minor; records-locks, cycles, registers-*).** These units' tests run on a stack
whose registry is `catalogue`'s. Any artifact file they write (spec files, requests, ledger entries,
ideas, deferred items) must already meet 3.1: `id` and `title` written, as strings; three-digit ids or
WG1-state-3's rule; flat lines of 200 characters at most for the template kinds. Such files are valid
at the base too. Otherwise a test passes alone and fails stacked. *Resolution.* One sentence in each
builder's brief, and the reviewer checks it.

**WG1-state-23 (minor; catalogue).** On the story path, `catalogue` changes three built lines:
`check_paths` reads bytes, `kind_of` gives `None` for `_outside`, and `expected_rel` drops an empty
`dir` segment. The story-path rule allows added branches only. *Resolution.* The reviewer holds the
text path to its built behaviour: UTF-8 errors still `unreadable`, `_unknown` unchanged for every
other path. A test pins both.

**WG1-state-24 (minor; cycles, init-detect).** Detection always writes `paths.source` and
`paths.docs`, so an approved toolchain can never supply them under "still unset". Both plans read the
rule literally and agree, so this is not a mismatch. *Resolution.* Ask the user once (one ledger
entry), not twice.

## Building together

All six own disjoint files and can be built at the same time, once the close records these Promises:
- `records-locks` to `cycles`: the release decision (1).
- `records-locks` to `catalogue`: the three facts (6).
- `catalogue` to `cycles`: the change-request keys (4).
- `catalogue` to `registers-spikes`: the verdict optional, as `catalogue` 3.1 already plans.
- `catalogue` to `registers-ideas`: `_outside`, plus the `idea` and `deferred-item` rows (5).
- `registers-spikes` to `cycles`: `NAME_RE`, `named_entry` (7, 8).
- `init-detect` to `records-locks`: the rc push line (10).
- The id rule (3).

Must be in order:
- **`cycles` after `records-locks`**, if WG1-state-1's stand-in and cross test are not adopted.
  `cycles`' tests approve a release decision in the form `records-locks` changes.
- **Stack order for the cross tests:** seam 1, then `records-locks`, `catalogue` and `init-detect`
  (providers), then `registers-spikes` (it provides to `cycles`), then `cycles` and
  `registers-ideas`. Put `init-detect` low: every test builder runs the real `init`, so the others'
  suites exercise its new paths.
- Before `catalogue` goes on a stack holding the first-run unit: WG1-state-11's overlay correction.
