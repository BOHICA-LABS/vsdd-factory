# Seam review of wave 5, group Records

Units: `team-records` (package M3) and `flags-lifecycle` (package F3). I read both plans in
`wave-5/` in full. Beside them I read `../SHARED-FILES.md`, `../additive-files.txt`, `../ORDER.md`
sections 1, 4 and 6, and `wave-5/ORDER.md` in full (section 1.1 and the planning-groups row for
Records). `wave-5/paths.txt` is not written yet. So "inside another unit's lines" is judged against
the Owns column of `../ORDER.md` section 4, the fence of `wave-5/ORDER.md` section 1, and
`wave-4/paths.txt`.

For the seams with other groups and with the units these two plan against, I read:
- of wave 4, `team-claims.md` sections 1 to 4, and `flags-jobs.md` 3.3, 3.5 and D4 to D8;
- `release.md` (the `SECTIONS` promise), and `wave-4/ORDER.md` 6.1 row 11 and the `sync.ROWS` rows;
- of wave 5, `hub-run.md` sections 2 to 4 (its `D/newfix.py` hunk and its correction of
  `hub-gates.md`), `hub-gates.md` 1 and 2, and `release-tools.md` (its `T/design/` decision D1 and
  its row for `U/test_state_decisions.py`).

I read the code at the trunk commit `df1669a3` (`git show df1669a3:<path>`). These are the files I
opened, in the abbreviations of `../ORDER.md`:
- `S/decisions.py` in full, `S/cmd_decide.py`, `R/decisions.py`;
- `S/surveys/__init__.py` (the step tables, `_load`, `rows_after`) and `S/surveys/packet.py`;
- `D/newfix.py::_serve` and its helpers, `D/pr.py::body`, `D/remote.py::push`,
  `D/dependencies.py::_note_of_decisions`;
- `G/fixstories.py` in full, `G/gate_sweep.py` (its names), `G/jobs.py::attach`;
- `S/sync.py` (`REASONS`, `ROWS`, `_rows`, `_finished`, `job_spec`, `work`);
- `S/gate_evidence.py::evidence`, `S/registers.py` (`_write_checked`, `retire`, `DEBT_ROWS`,
  `debt_report`), `S/runs.py`, `S/cycles.py` (`cycles_open`, `standing_prune`), and
  `S/admission.py`, `S/worktrees.py` and `S/artifacts.py` for their exception classes;
- the schemas `decision-record`, `closure-record`, `run-record`, `evidence-record`,
  `checkpoint-result` and `clone`;
- the tests `U/test_state_decisions.py::test_kinds_match_the_shipped_table`,
  `U/test_no_abbrev_cli.py` (`RAW_WORDS`), and `U/test_index_wall_markers.py` (`ARGUMENTS`,
  `SKIPPED`, `EXIT_ONE`);
- of the spec, `tables/work-claim-scopes.toml`, the T-MINT row of `tables/work-claim-checks.toml`,
  `commands/claim-release.md` and `commands/story-new-fix.md`.

I also checked that every function both plans name for a changed or added statement exists at the
base, in the form the plan quotes. All of them do: the 15 functions of `team-records`' table C and
its "Added" list, and `flags-lifecycle`'s H1 to H6 anchors.

I read the ledger entries both plans cite in `rewrite/findings/ledger.json`. These are `D33-7`,
`-8`, `-10`, `-11`, `-15`, `-16`, `-20`, `-28` and `-31`, `PR7-5`, `S4R-verdicts-15`, and `D31-4`,
`-9` and `-10`. I also read their rows in `rewrite/findings/triage/widen-wave5.json`.

## Verdict

The two plans fit once the close settles six majors. None is a blocker: each mismatch has a fix in
one place, or an order the close can write down.

Inside the group they write one file in common, `S/decisions.py`. There they disagree on how the
flag check hooks into a settlement, and on whether `flags-lifecycle` waits for `team-records`
(WG5-records-1, -2, -3).

On the seam both plans were asked to look at, the ids minted inside a sync and the cleanup story,
each plan assumes the other covers the cleanup story's id. Neither does (WG5-records-4).

Across the groups there are two problems:
- `G/fixstories.py::_write_story` is changed by `team-records` and by `hub-run`, and neither plan
  names the other (WG5-records-5).
- `lifecycle.cleanup` lets two kinds of admission refusal escape. Each comes from a change another
  unit makes to `admit` (WG5-records-6).

Minors: WG5-records-7 to WG5-records-14.

## Findings

### Majors

**WG5-records-1 (major; `team-records`, `flags-lifecycle`). The two plans build two different
hooks for F-APPROVE, with signatures that do not match.**

`team-records` 3.1 builds a table for F-APPROVE:
- `SETTLE_CHECKS` sits in `S/decisions.py`, between `# >>> settle checks` and `# <<< settle checks`.
- Each row is `"module:function"`, called as `fn(project, cycle, record, choice, values, note)`, and
  raises `StoreRefused`.
- The rows run "after the `not_built` check, before any write".
- It says F-APPROVE is "one row there", with "no statement of `S/cmd_decide.py`".

`flags-lifecycle` H1 builds no row. It adds its own statement "directly before
`requests_store.settlement_wants(...)`":
`_flag_approve(project, record, choice, stored_values, note, (now or now_stamp())[:10])`. A new
`_flag_approve` raises `StoreRefused` for what `LC.approve_refusal(project, record, choice, values,
note, today)` returns, and that function returns a `(code, text)` pair. Its needs row asks of
`team-records` only that "settle_decision keeps a statement after the choice's keys are judged",
where H1's call stands.

At the base the `not_built` check (lines 543 to 546) is directly above that call (line 555). So both
statements would stand side by side, and `SETTLE_CHECKS` would be a table with no row. The two
interfaces differ in three ways:
- **Arguments.** The row gets `cycle` but no `now`, and H1 needs the day. `ap::until` fixes the day
  by hand ("today 2026-12-05"), and `settle_decision`'s `now=` is the store's way of fixing it.
- **The values.** `values` in the row is not said to be `stored_values`, the normalised dict after
  the key checks. H1 needs that dict.
- **The result.** The row raises; `approve_refusal` returns a pair, so a wrapper is needed. No
  wrapper is among `LC`'s provided names in `flags-lifecycle` 3.

*Resolution.* Keep `team-records`' table: it is the owner's file, and the extension point is
designed for this check. The close fixes the row signature as
`fn(project, cycle, record, choice, values, note, *, now)`, where `values` is the normalised
`stored_values` and `now` is `now or now_stamp()`.

`flags-lifecycle` H1 then becomes:
- the two `KINDS` cells, as planned;
- one row `"vsdd.flags.lifecycle:settle_check"` between the markers;
- a new `LC.settle_check(...)` that raises `StoreRefused(code, text)` for what `approve_refusal`
  returns, and is added to `LC`'s names.

No statement of `settle_decision` is `flags-lifecycle`'s, so the story-path rule has nothing more to
order in that function. WG5-records-2 holds the failure rule of the table.

**WG5-records-2 (major; `team-records`). `SETTLE_CHECKS` does not say what happens when a row cannot
be run. Settling is the only point where the flag decision is checked, so a row that is skipped
lets the approval through unchecked.**

`team-records` 3.1 says the rows are resolved from `"module:function"` and "raise `StoreRefused`".
It does not say what the settle does in these cases:
- a pointer that does not import or names no function;
- a row that raises something other than `StoreRefused`, such as an `ImportError` from an import
  inside `LC`, a `tomllib` error, or an `OSError`.

The sync's own row table handles this: `S/sync.py::_rows` turns a broken pointer into `_BrokenRow`,
which fails loudly. A settle-check loop written by analogy with the packet rows would do the
opposite. `open_unit_decision` (`S/surveys/packet.py`, lines 51 to 56) turns a raising row into a
line and goes on. If `_settle_checks` swallows or skips, `spec approve` with no `flags=` settles on
a project whose flag decision record needed it. F-FILL then reads no `values.flags`, and nothing
reports it.

*Resolution.* `team-records` 3.1 adds two things:
- An unresolvable pointer refuses the settle with `StoreRefused("settle_check_broken", "<pointer>:
  <why>")`, and nothing is written.
- Any exception other than `StoreError` raised by a row refuses with the same code, naming the row.
  It is never skipped.

Two tests hold it, each a break in `U/team_records_breaks.json`: a row that does not resolve, and a
row raising `ValueError`. Both must leave the record open. `flags-lifecycle`'s 5.1 already plans
`flags_unreadable` for the faults it foresees, and the table rule covers the rest.

**WG5-records-3 (major; `flags-lifecycle`, `team-records`). `flags-lifecycle` plans to be built
before `team-records` and replayed on it. `wave-5/ORDER.md` 1.1 and the story-path rule put it
After.**

`wave-5/ORDER.md` 1.1, the row for `S/{decisions,cmd_decide}.py`, gives the order "After
`team-records`". Section 1, the story-path rule, says the second unit in a file is "cut After the
first". `flags-lifecycle`'s plan says otherwise:
- section 4, row `team-records`: "The name: H1 is written on the base's `DEC`, replayed on that
  unit's";
- its earliest cut is "when the builders of `flags-jobs` and `release` are done", with no wait for
  `team-records`.

Built that way, H1 is written against a `settle_decision` that `team-records` changes in four
places:
- its signature (C1);
- a first `unpublished` branch;
- `_settle_checks`;
- `_list(...)` before `write_record`.

`flags-lifecycle`'s tests of `vsdd decide` (`ap::paths` "code, keys, exit", `dc::typed`) would then
be written against the base's four reply keys. `team-records` 3.2 adds `published` and `sync` to
every reply, so a test that pins the key set fails when it is replayed.

Also, `../ORDER.md` section 6 has no wave-5 row for this need. That section says a unit "moves a unit
to After only by changing this file".

*Resolution.* The close settles one of two orders and writes it into `../ORDER.md` section 6 and
`wave-5/ORDER.md` 1.1:
- **(a)** `flags-lifecycle` is cut After `team-records`, or After that unit's first half if the
  close takes `team-records`' open question 2 and cuts it after its order 2. That half holds 3.1.
- **(b)** `flags-lifecycle` is built at once without H1. H1 (the two `KINDS` cells, the table row of
  WG5-records-1, the table edit, `ap::*` and `dc::typed`) is then a light round of that unit, cut
  After `team-records`.

I propose (b). Everything else of `flags-lifecycle` touches no file of `team-records`' (see the last
section), and its cut already waits on `flags-jobs` and `release`. Either way, its `decide` tests
assert codes and exits, not the reply's key set.

**WG5-records-4 (major; `flags-lifecycle`, `team-records`; seam with `hub-run`). The cleanup story
takes its id from the local tree on a team clone. Both plans assume the other covers it, and the
spec says it must not.**

`flags-lifecycle` names three things:
- its needs row for `team-records`: "T-MINT encloses `newfix._serve` so the cleanup story is minted
  inside it";
- D7: the cleanup story's "id by `next_id(root, "story", "0")`, file by rename under
  `locked(root)`";
- H3: `_other_writer` runs before `fixstories.fix_units` is called, so the story never passes
  through `fixstories`.

`team-records` does something else:
- it moved T-MINT out of `D/newfix.py`. Section 2: "Not touched. `D/newfix.py`,
  `D/cmd_story_new_fix.py` (the mint is `fixstories`')";
- it wires `MT.mint` only at `G/fixstories.py::_write_story`;
- its 1.3 hands "the five other minting sites" to `close-out` (TR-3): catalogue epics,
  `register_ideas`, `request_new` and the settlement request, `spike open`, and `review prepare`.

The cleanup story is a sixth site, new in this wave, and is on neither list.

The spec is plain. T-MINT `runs` "when `vsdd` gives its id to ... a story of the standing epic
`E-0`". `SP/commands/story-new-fix.md` says "Each fix story gets its id inside a sync", on the same
page that gives `--maintain` the cleanup story. The race is real: `maintain` runs hold the `cycle`
claim one at a time, but `S-0.NN` ids are shared with every clone's `new-fix` and wave fix round,
which `team-records`' own `m:race` exercises.

The cleanup story is also admitted at once. `team-claims`' `admit_claim` then pushes a
`story.S-0.NN` claim, while the story file itself waits for the flush. A clone running `MT.mint`
meanwhile takes `S-0.NN` from a fetched tree that lacks the file. The two files then meet as one
path added twice, which is `D33-16`'s defect.

Two smaller results of the move:
- `flags-lifecycle`'s H3 anchor "after T-MINT" names nothing in `D/newfix.py`.
- `hub-run` 2 still places its `_serve` hunk "third, after `team-records`, `flags-lifecycle`".

*Resolution.* One of two, decided at the close.
- **(a)** With `flags-lifecycle` After `team-records` (WG5-records-3), D7 mints through
  `MT.mint(root, "story", "0", values, render, run=run)` when `MT.on(root)`, and in the local tree
  as planned otherwise. Its `rm::*` tests gain a two-clone case on `U/_team_sync.py::pair`.
- **(b)** `team-records` 1.3 lists the cleanup story as a sixth site of TR-3. The meanwhile
  behaviour is stated as its other sites' is, "minted in the mount; two clones with one id meet
  `diverged`", with a test `m:cleanup_unwired`. `D33-16`'s remainder then names it.

Either way, the close:
- corrects `flags-lifecycle` section 4: T-MINT is in `G/fixstories.py`, not around `_serve`;
- takes `team-records` out of the `D/newfix.py` row of `wave-5/ORDER.md` 1.1;
- corrects `hub-run`'s order in that file to "after `flags-lifecycle`".

**WG5-records-5 (major; `team-records`, `hub-run` across groups; `flags-lifecycle`'s tie test).
`G/fixstories.py::_write_story` is changed by two units of the wave in two groups. Neither plan
names the other, and the file is not in `wave-5/ORDER.md` 1.1.**

- `team-records` 2 adds a first statement to `G/fixstories.py::_write_story`:
  `if MT.on(root): return _minted(...)`. Its `_minted` renders the story through
  `render(id) -> (rel, bytes)`.
- `hub-run` 4 corrects `hub-gates.md`: "`fixstories.fix_units` gains `repo: str = ""`, last,
  written by `_write_story` as the story's `repo` line ... both hunks are this unit's, asked for."

So both units change `_write_story`'s signature and statements, or its frontmatter. `team-records`'
open question 1 lists `G/fixstories.py` among the hunks beyond 1.1, but it does not name `hub-run`.
`hub-run` names only `D/newfix.py`'s order.

Team use is refused at a hub (`team-claims` 3.2 and M-SWITCH), so `_minted` never runs there. The
textual collision still costs a rebuild of whichever unit is second. If `_minted` builds its text
from `_frontmatter(...)`, it must pass the new `repo` argument whatever it is.

`flags-lifecycle`'s D7 ties the cleanup story's frontmatter keys to `fix_units`' by a test
(`rm::tie`). At a hub, `hub-run` writes `repo` on fix stories, and admission refuses a story with
none (its M2). The cleanup story then carries no `repo`, so the flag removal at a hub, measured per
member since `hub-run`'s FJ-7, can never be admitted. WG5-records-6 shows that this refusal then
crashes the command.

*Resolution.* The close enters both hunks of `G/fixstories.py` in `paths.txt` with an order. I
propose `hub-run` first, since its change is a keyword whose default is today's behaviour, and
`team-records` After it in that file; `_minted` then renders with `repo`. `flags-lifecycle`'s D7
gains `repo`, written as `fixstories` writes it: from `hub-run`'s `newfix._repo_of` passed to
`LC.cleanup`, or `""`. Its `rm::tie` is written against the frontmatter as it stands after
`hub-run`.

**WG5-records-6 (major; `flags-lifecycle`; seams with `team-claims` and `hub-run`).
`lifecycle.cleanup` promises to raise nothing, but lets admission refusals escape. `story new-fix
--maintain` then crashes.**

`flags-lifecycle` 3.3 says `cleanup` "raises nothing; `_served` builds every pair". Its 5.1 says:
"One `except` a row and a text function, for `StoreError`, `ArtifactError`, `ConfigError`,
`OSError`, `SCK.FlagsUnmeasured`; none broad." D7 admits the story by `admission.admit(...,
admitted_by=run)`.

At the base, `S/admission.py::AdmissionError` (line 24) and `S/worktrees.py::WorktreeError`
(line 34) are plain `Exception` subclasses, not `StoreError`s. That is why `G/fixstories.py::_one`
catches all four classes by name. Two changes in flight make `admit` raise `AdmissionError` in
ordinary use:
- `team-claims`' changed promise: `admit` "may raise `AdmissionError("claim_held")`" when the story
  claim is held elsewhere;
- `hub-run`'s refusal of a story with no `repo` (WG5-records-5).

H3's branch in `_serve` sits before the `try:` and has no `except` of its own. So the refusal
leaves `_serve`, and `story new-fix --maintain` ends in a traceback, not a line.

*Resolution.* `flags-lifecycle` 5.1 adds `AdmissionError` and `WorktreeError` to `cleanup`'s list,
each becoming a line `finding <key>: <text>`, as `fixstories._one` does. Two new tests hold it:
`rm::claim_held` (team use on, the story claim held on clone B) and `rm::admit_refused`. Each first
runs the same input accepted.

### Minors

**WG5-records-7 (minor; `flags-lifecycle`; `D33-7`). `decision_of` finds the newest removal decision
by comparing `opened` times across cycles, which `D33-7` says nothing does.**

`flags-lifecycle` 3.3 defines `decision_of(project, key)` as "the newest `merge.<unit>` of any
cycle, by `opened`". `cleanup_ready`, `open_removals` and 5.3's replacement rule all read it.
`D33-7`'s resolution, which `team-records` builds, rests on this sentence: a decision with a subject
"stores none: two clones open such decisions at the same moment, and nothing asks for the latest of
them". This reader asks, across cycles whose records two clones' clocks wrote.

Two more readers of the same decision land after the base, so `team-records`' search for sort sites
cannot reach them:
- `flags-jobs` reads "a rejected `merge.flag-<stem>`" and its `until`;
- `flags-plan`'s F-FILL reads `values.flags` of approved `spec` decisions.

*Resolution.* There should be one reader of "the removal decision of a flag", `LC.decision_of`, and
`flags-jobs` should read through it (`flags-lifecycle` D4 already asks for "no second id scheme").
It orders by the cycle order `team-records` gives `cycles_open` on a team clone (kind, then id),
then by `DS.order_key`, never by `opened` alone. Otherwise `team-records`' TR-1 lists it, and TR-1
gains a search at the close for time comparisons of decisions in code not on the base.

**WG5-records-8 (minor; `flags-lifecycle`, against `team-records`' D33 model). Two clones can write
the same deferred item with different bytes.**

`flags-lifecycle` D5 writes `.factory/deferred/flag-<stem>.md` with `decided` today (UTC). Any
checkpoint whose run holds its lock writes the item when it is absent (3.4). No work-claim scope
covers `deferred/` (`SP/tables/work-claim-scopes.toml`). Two clones checkpointing on different days,
before either pushes, add one path with two contents. The sync sets one aside: the same defect
`D33-16` describes for minted ids, here for a path chosen by the flag's stem.

*Resolution.* Make the bytes depend on the record alone: `decided` is the day of the owner story's
delivery, read from its closure's `delivery`, or the field is left out. Two writers then agree. A
test runs two checkpoints on `U/_team_sync.py::pair` one day apart.

**WG5-records-9 (minor; `team-records`; `D33-20`, `PR7-5`). Two findings are marked `fixed` while
resting on a probe that has not been run.**

`team-records` 6 marks `D33-20` and `PR7-5` "`fixed`; TR-5". But 3.3 starts the job through
`jobs.attach(..., wait=0)`, which is the job layer's worker. Open question 3 says so: "a
`UserPromptExpansion` hook starts the job layer's worker (`jobs._spawn_worker`'s shape, not the
shell child PR7-5 showed)". `PR7-5` proved only a single detached `( ... ) &` child, and says the
`setsid` double fork "could not be demonstrated". `wave-5/ORDER.md` 1 says a plan resting on
behaviour nobody has shown says so as a probe, and the plan does. The outcome it records, though,
assumes the probe passes.

*Resolution.* The outcome is "`fixed` once the probe passes; else `fixed` by the fallback (the next
sync publishes, as the rule's context says)". The probe is entered as owed by the orchestrating
session before the unit lands. `p:job` and `g:typed`, whose stand-in shows nothing of the real
platform, are not cited as its proof.

**WG5-records-10 (minor; `team-records`). A hand-off with no worktree answers "nothing to hand
over", so `claim release` can drop a claim whose branch holds commits the remote lacks.**

`team-records` 3.4: `nothing` (`ok` true) means "No worktree, or the head is the base and nothing
was pushed". 5.1 also maps "the worktree gone" to `nothing`. 5.3 allows the claim's unlink when
"the hand-off `ok`".

Suppose a story's worktree has been removed while its branch `story/<id>` still holds commits that
were never pushed. The release unlinks the claim, and the next clone continues from the older
pushed head. That is the loss T-HANDOFF exists to prevent, and nothing reports it.

*Resolution.* With no worktree, `hand_off` reads the branch instead of the worktree's head:
- `nothing` only when the branch is absent, or its head is the base or `delivery.pushed`;
- otherwise the branch head is pushed as from a worktree (`handed`), or `not_pushed`.

`h:paths` gains the case "worktree removed, branch ahead".

**WG5-records-11 (minor; `team-records`, `hub-run`). The marker battery, a landed test both units
edit, has no named places; and `claim release` answers team-use-off differently from `claim take`.**

`team-records` adds `ARGUMENTS[("claim", "release")]` and an `EXIT_ONE` row to
`U/test_index_wall_markers.py`, and `hub-run` adds a `repos` row to `SKIPPED` in the same file.
`../SHARED-FILES.md`, row "Exact paths", says such a file "has its places named in the wave's
`ORDER.md`".

Also, if `team-claims` entered its own command under a family prefix `claim` in `SKIPPED` (the
table is keyed by family prefix), `("claim", "release")` in `ARGUMENTS` meets it. `team-records`
plans against `team-claims`' promise, which does not say which.

Separately, the two commands answer differently with team use off. `team-records` gives
`claim release` exit 1 with state `off`, "so the marker battery can run it with a pinned exit".
`team-claims` 3.5 gives `claim take` exit 2 for team use off. Neither command page states the
choice.

*Resolution.*
- The close names the three places in `wave-5/ORDER.md`.
- `team-records` is corrected at its cut for how `team-claims` entered `claim take` in the battery.
- `SP/commands/claim-release.md`, which `team-records` owns, states the exit 1 with team use off,
  and why it differs from `claim take`.

**WG5-records-12 (minor; `team-records`). The change to M-HELD's words has no held test.**

`team-records` 2 edits `S/claims.py` After `team-claims`: "TC-1's words in M-HELD", a second way
on. `team-claims` builds M-HELD from `claims.WAYS`, and its `t:remedies` and `sv:refused` run and
read that text. `team-records`' table C names no test that holds this change unedited, or that it
edits.

*Resolution.* At its cut, `team-records` 2 names `team-claims`' tests that read M-HELD's text,
either as held (they assert by substring) or as edited hunks in `paths.txt`.

**WG5-records-13 (minor; both). Bookkeeping the close must do before `paths.txt` can hold these
units.**

- **No hunk in `paths.txt` yet.** `wave-5/paths.txt` does not exist. Every hunk both plans ask
  beyond 1.1 is unsanctioned until the close enters it:
  - `team-records`' open question 1: `S/{sync,commits,cycles,route,unit_outcome,verdicts,runs,
    status_report}.py`, `FR/{routes,settle,spec,outcome}.py`, `G/fixstories.py`,
    `D/dependencies.py`, and two landed tests;
  - `flags-lifecycle`'s H4 (`FR/packet.py`), H6 (`S/registers.py`) and H7.
  None of these collides with the other unit of the group.
- **An unnamed test.** H7's "`U/test_flags_jobs_*.py` (by search at the cut)" names no file, and a
  `paths.txt` line needs one. `flags-lifecycle` returns its name at the cut, before the close
  writes the line.
- **A non-row hunk in an additive file.** `S/status_report.py` is on `../additive-files.txt`, where
  `unit.sh sync` keeps both sides' rows. `team-records`' first statement in `_decisions_part`'s
  loop is a statement, not a row, so it is entered as a named hunk, as `hub-state`'s `_waves` and
  `origin-report`'s `_fit` were in wave 4.
- **A moot condition.** `flags-lifecycle`'s "`T/design/`'s copy, if that test reads it at the cut"
  cannot happen this wave. `release-tools` D1 makes no copy until cutover and changes only the read
  statement of `U/test_state_decisions.py`, which then falls back to `SP`. The condition can be
  dropped.

**WG5-records-14 (minor; `flags-lifecycle`). Every `spec` and `merge` packet will show a key that
most decisions refuse.**

H1 changes the `KINDS` lines, and the packet's choice block is built from them
(`packet.open_unit_decision` through `packets.choices`). So every `spec` packet offers
`[flags=<source>]`, and every story `merge.<S>` packet offers `reject [until=<yyyy-mm-dd>]`. Typing
either where it does not apply is refused (`flags_unasked`, `until_unasked`). The plan records this
under "Changed promises". D2 explains why the table line cannot express it: the landed tie test.

*Resolution.* D2 can stand. Two lines fix what the packet says:
- The `flags_spec` packet row says in one line whether this approval needs `flags=`. It already
  computes `confirmation`.
- The removal decision's `decided` text says `until` is for a flag's removal alone.

The story merge packet stays as it is; `until_unasked` names the fix.

## What was checked and holds

- **The checkpoint and survey rows.**
  - Rows run in module-name order after their step (`S/surveys/__init__.py::_load` and
    `rows_after`). The checkpoint steps are `run, stages, assess, decide, closure, notify, flush,
    push, release, answer`.
  - After `closure`: `flag_items` (`row_flags_life`) runs before `handoff` (`row_team_records`).
    The two are independent.
  - `handoff` runs before `team-claims`' `release` row, which comes after `notify`: T-HANDOFF before
    T-RELEASE holds.
  - `team-records`' `sync` key comes after `push` and after the landed `push_record` row.
  - `flag_removals` comes after `decide`. `wf-maintain`'s row takes out only ids that fit
    `STORY_GRAMMAR`, so `merge.flag-*` stays (`flags-lifecycle`'s X 3).
  - After the survey's `answer`, `team-claims`' row runs before `team-records`' `rounds`.
- **The settlement view.** `team-records`' view of an unpublished settlement (D1) is what
  `flags-lifecycle`'s readers want:
  - `confirmation`, `cleanup_ready` and `open_removals` all read through `decisions_list`;
  - so an approval or rejection settled here and not yet published reads as open;
  - so nothing removes a flag, or reopens its decision, before the remote holds the answer. That
    is `D33-28`'s rule.
- **The checks run in time.** F-APPROVE runs before `_list(...)` and `write_record`, so a refusal
  lists nothing and publishes nothing (`flags-lifecycle`'s X 1).
- **Records and schemas.** The `decision-record`, `closure-record`, `run-record`,
  `evidence-record`, `checkpoint-result` and `clone` schemas are all open (no
  `additionalProperties`). `values` takes strings. So `follows`, `spec`, `settled_by_person`,
  `settled_on`, `stuck`, `rounds_given`, `values.flags` and `values.until` need no schema edit, and
  neither unit edits a schema.
- **The red copy.** `cycles/<cycle>/red/<story>.json` is the path the `story.<id>` scope covers in
  `SP/tables/work-claim-scopes.toml`.
- **Claims allow the flag writes.** The `merge.flag-<stem>` record is created by the `maintain`
  run, which holds the `cycle` scope, whose `covers_new` takes `decisions/*.json` but `*.S-*`.
  `deferred/` and `stories/` are covered by no scope.
- **The base fits.**
  - `S/cmd_decide.py` exits 1 for any `StoreError` with its code and text, and
    `R/decisions.py::_settle` blocks with the refusal's text. `flags-lifecycle`'s M1 to M5 reach the
    person unchanged on both paths.
  - `decide` stays in `RAW_WORDS`, and `claim release` is not raw.
  - `test_kinds_match_the_shipped_table` reads `[flags=<source>]` and `reject [until=<yyyy-mm-dd>]`
    as optional keys with no value list, which is what H1's `_c(...)` gives.
  - `D/dependencies.py::_note_of_decisions` (C4) reads only `merge` decisions that carry
    `dependencies`, so the `spec` link `team-records` writes into `merge.flag-*` records changes
    nothing there.
- **Command and test names.** `claim release` is a new `S/cmd_claim_release.py`, beside
  `team-claims`' `S/cmd_claim.py`, as `../SHARED-FILES.md` "Commands" asks. The test files, breaks
  files and row modules of the two units are disjoint by name.
- **Across groups.**
  - `hub-run`'s FJ-7 gives `TC.last`, `removal` and `on` a last keyword `repo=""`, so
    `flags-lifecycle`'s calls stand.
  - `release`'s `RF.SECTIONS` promise (`wave-4/ORDER.md` 6.1, row 11) is the form H5 adds a row to.
  - `hub-gates` does not change `S/gate_evidence.py`, so `team-records`' one statement there
    collides with nothing.
  - `release-tools` changes only the read of `DECISION_KINDS` in `U/test_state_decisions.py`. Both
    units hold that file unedited.
- **Size.** `team-records` ships about 50 KB, `flags-lifecycle` about 39 KB, and no file goes near
  256 KB (`S/sync.py`, the largest touched, is 72 KB).

## Which units can be built at once, and which in order

The only file both units change is `S/decisions.py`. There `flags-lifecycle`'s H1 (the two `KINDS`
cells, the F-APPROVE row, `SP/tables/decision-kinds.toml`, `ap::*`, `dc::typed`) needs
`team-records`' 3.1 (`SETTLE_CHECKS`, C1 and C2). The rest of each unit is disjoint:

| `team-records` only | `flags-lifecycle` only |
|---|---|
| `S/cmd_decide.py` | `D/newfix.py` |
| `S/claims.py` | `D/pr.py` |
| `S/sync.py` | `G/release_files.py` |
| `S/commits.py` | `FR/packet.py` |
| `S/cycles.py` | `S/registers.py` |
| `S/runs.py` | `V/flags/lifecycle.py` |
| `S/verdicts.py` | |
| `S/route.py` | |
| `S/unit_outcome.py` | |
| `S/status_report.py` | |
| `S/gate_evidence.py` | |
| `FR/{routes,settle,spec,outcome}.py` | |
| `G/fixstories.py` | |
| `D/dependencies.py` | |
| `R/decisions.py` | |

Each unit also has its own row module (`FR/row_team_records.py`, `FR/row_flags_life.py`), and its
own tests and spec pages.

**At once:**
- `team-records` and `flags-lifecycle` without H1. Their cuts wait on different units:
  `team-claims` built for the first; `flags-jobs` and `release` built for the second.

**In order:**
- `team-records` (at least its order 1, 3.1) before `flags-lifecycle`'s H1, as a light round cut
  After it (WG5-records-3, option b). Alternatively, the whole of `flags-lifecycle` is cut After
  `team-records`' first half (option a).
- If the close takes WG5-records-4 option (a), the cleanup story's mint also needs `MT`, so all of
  step 3 of `flags-lifecycle` (H3, `cleanup`) moves into the same After round.
- Across groups: `hub-run` before `team-records` in `G/fixstories.py` (WG5-records-5), and
  `flags-lifecycle` before `hub-run` in `D/newfix.py`, with `team-records` out of that file
  (WG5-records-4).
