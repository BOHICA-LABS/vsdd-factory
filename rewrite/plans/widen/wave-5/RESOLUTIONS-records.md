# Resolutions: wave 5, the Records group

**What the planning close changed** (2026-12-02; `RESOLUTIONS.md`, `ORDER.md` 9; where this file
and `ORDER.md` differ, `ORDER.md` holds). `team-records` is three units: `team-records`
(decisions, order, settlement, the rule, status: P1, T4), `team-handoff` (the hand-off, `claim
release`, `MT` with `G/fixstories.py`, the counts, `cycles_open`: P3's `mint`, P4, T1 to T3) and
`team-mint` (T-MINT at the five other sites: TR-3 is not written and `m:unwired` is dropped).
`flags-lifecycle` is two units: stage 1 keeps the key, stage 2 is `flags-approve`, with its own
test files (`fa`, `fm`, `ft` for the `ap::`, `rm::` and `dc::` tests P2 gives stage 2). `hub-run`
is two: `hub-deliver` is the one that changes `D/`, `S/decisions.py`, `TC`, `LC` and `RW`.
Corrected in place: P3's last bullet, P4's order (`hub-run` is first in `G/fixstories.py`), P5's
`_other_writer` and its meanwhile sentence. Section 4 is answered by `RESOLUTIONS.md`.

What was decided on `REVIEW-records.md` and written into the two plans (`team-records`,
`flags-lifecycle`). The plans cite this file as `RR`: section 2 holds the promises between units
(P1 to P6), section 3 the corrections that belong to one plan (T1 to T4 for `team-records`, L1 to
L4 for `flags-lifecycle`); both are normative for the builder whose plan cites them, and are read
with that plan. Section 4 is what the planning close and the orchestrating session must carry:
only the two plans and this file could be written here, so `ORDER.md`, `paths.txt` and the plans
of other groups are corrected by the close from it. Paths as `../ORDER.md`; `SP` = `rewrite/spec`;
`FR` = `S/surveys`; `DEC` = `S/decisions.py`; `LC` = `V/flags/lifecycle.py`; `MT` =
`vsdd.state.minting`; `TC` = `V/flags/tree_checks.py`; `RH` = `RESOLUTIONS-hub.md`, written beside
this file by the Hub group and read here (its P8 to P10 and its sections 3 and 4). Both plans are
under 28,000 bytes and keep their eight sections. Planned against the trunk `df1669a3`; what is
said of a unit that is not on it is that unit's promise. Checked in the code at that commit
before deciding: `S/decisions.py` (`settle_decision`, `decision_open`, `decisions_list`, `KINDS`,
`Choice`); `G/fixstories.py`; `D/newfix.py::_serve`; `S/admission.py` and `S/worktrees.py` (their
exception classes, `branch_name`, `branch_exists`); `S/store.py::git`; `S/cycles.py`;
`V/flags/records.py::rel_of`; `V/policy/artifacts.toml` (`deferred-item`, `flag`); and in the spec
T-ORDER, T-MINT, F-REMOVE, `commands/story-new-fix.md`, `topics/flag-lifecycle.md`.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG5-records-1 | fixed | One hook, `team-records`' table: P1 fixes the row's call as `fn(project, cycle, record, choice, values, note, *, now)`. `flags-lifecycle` H1 is now two `KINDS` cells and the row `"vsdd.flags.lifecycle:settle_check"`; `LC.settle_check` is a provided name; no statement of `settle_decision` is `flags-lifecycle`'s |
| WG5-records-2 | fixed | P1: a row that does not resolve, or raises anything but a `StoreError`, refuses the settle with `settle_check_broken`; nothing is written. `team-records` 3.1, 5.1 and `d:checks` (four cases, two breaks) |
| WG5-records-3 | fixed | By the review's option (b), widened: P2 cuts `flags-lifecycle` in two stages, the second After `team-records`. Its `decide` tests assert code and exit. Carried: the rows of `../ORDER.md` 6 and `ORDER.md` 1.1 (section 4, items 1 and 2) |
| WG5-records-4 | fixed | By option (a): the cleanup story's id comes from `MT.mint` on a team clone (P3, in stage 2), with a two-clone test. `flags-lifecycle` no longer says T-MINT encloses `_serve`; `team-records` stays out of `D/newfix.py`; the order there is `flags-lifecycle`, then `hub-run` (P5, as `RH` P8 says too) |
| WG5-records-5 | fixed | P4, with the order `RH` P8 had already written and not the review's: `team-records` first in `G/fixstories.py`, then `hub-run`, whose hunk adds `repo` to `_minted`; a tie test holds the two writers together. The cleanup story takes `repo` (P5). Carried: both hunks in `paths.txt` |
| WG5-records-6 | fixed | L2: `cleanup`'s `except` names `AdmissionError` and `WorktreeError`; `rm::admit_refused` (stage 1) and `rm::claim_held` (stage 2), each first accepted |
| WG5-records-7 | fixed | P6: `LC.decision_of` picks by a rule over the set of a flag's removal decisions, taken from F-REMOVE's own sentences, and compares no time. `TC.removal` is not rewired; `rm::one_answer` holds the two readers together, and FL-6 carries the hunk if `flags-jobs` built otherwise |
| WG5-records-8 | fixed | L1: the item's `decided` is the day of the commit that added the flag's record, the same on every clone (the field is required, so it cannot be left out; an inherited record has no owner story). `it::two_clones` |
| WG5-records-9 | fixed | T4: the outcome of `D33-20` and `PR7-5` waits for the probe; `g:typed` and `p:job` are not its proof. Carried: the probe, owed by the orchestrating session before the unit lands |
| WG5-records-10 | fixed | T1: with no worktree `hand_off` reads the story's branch; a branch ahead is pushed or answers `not_pushed`; `h:paths` gains the case |
| WG5-records-11 | fixed | T2: the page states the exit 1 with team use off and why `claim take` differs; the battery's `SKIPPED` row is corrected at the cut. Carried: the three places named in `ORDER.md` (section 4, item 2) |
| WG5-records-12 | fixed | T3: `team-claims`' two tests that read M-HELD are held or become named hunks by one rule, applied at the cut |
| WG5-records-13 | fixed | In the plans: H7's fourth test is named (L4); the `T/design/` condition is dropped (L4); the statement in `_decisions_part` is called a named hunk. Carried: every hunk into `paths.txt` (section 4, item 3) |
| WG5-records-14 | fixed | L3: D2 stands; the `spec` packet's flag lines end with one line saying whether this approval needs `flags=`, and the removal packet says what `until` is for |

None is rejected and none needs a person. What is carried to the close is in section 4.

## 2. Promises between units

**P1. The settle checks** (`team-records` builds all of it; `flags-lifecycle` adds one row).
- `DEC.SETTLE_CHECKS` is a module-level tuple between the marker lines `# >>> settle checks` and
  `# <<< settle checks`, one row a line, each row a string `"<module>:<function>"`.
  `team-records` ships it empty.
- `settle_decision` runs the rows in table order, through one private function, after the
  `not_built` check and before `requests_store.settlement_wants(...)`: before anything is
  written (the record, the list of unpublished ids, the request), inside the lock it holds.
- A row is called as `fn(project, cycle, record, choice, values, note, *, now)`: `project` as
  `settle_decision` received it; `cycle`, the cycle the id resolved to; `record`, the record as
  read under the lock, still `open` (a row reads it and changes nothing); `choice`, the verb;
  `values`, the normalised dict (`stored_values`), after the key checks; `note` as given; `now`,
  the stamp `now or now_stamp()`, taken once before the first row.
- A row passes by returning. It refuses by raising a `StoreError` (a `StoreRefused` with its own
  code and text, or a store read's `StoreCorrupt`), which leaves `settle_decision` as raised.
- A row that cannot be run refuses the settle and is never skipped: a pointer that is not
  `module:function`, whose module does not import or which names no callable gives
  `StoreRefused("settle_check_broken", "<pointer>: <why>")`; a row raising anything that is not
  a `StoreError` gives the same code with `"<pointer>: <class>: <text>"`. Nothing is written and
  the record stays open. This is the function's one broad `except`, a row of `team-records` 5.1.
- The callers need no statement: `S/cmd_decide.py`'s `except StoreError` prints the code and the
  text and exits 1; `R/decisions.py::_settle` blocks with the text.
- Tests, `team-records`' `d:checks`, with the table patched (`monkeypatch.setattr`): (1) a row
  that passes is called once with the seven arguments, `values` the normalised dict; the record
  settles. (2) A row raising `StoreRefused("x", "y")`: that refusal leaves; the record's file is
  unchanged. (3) A pointer that does not resolve and (4) a row raising `ValueError`:
  `settle_check_broken` naming the pointer; the record is open. (3) and (4) first settle the same
  input with the passing row. Breaks in `U/team_records_breaks.json`: skip a row that does not
  resolve; catch the row's exception and go on.
- F-APPROVE is the row `"vsdd.flags.lifecycle:settle_check"`. `LC.settle_check(project, cycle,
  record, choice, values, note, *, now) -> None` raises `StoreRefused(code, text)` for the pair
  `LC.approve_refusal(project, record, choice, values, note, now[:10])` returns, and returns
  otherwise; it does not use `cycle`. Its codes: `flags_needed`, `note_required`,
  `flags_unasked`, `flags_unreadable`, `until_needed`, `until_unasked`.

**P2. The order in `S/decisions.py`, and the two stages of `flags-lifecycle`.**
- The file is `team-records`'. `flags-lifecycle` changes two `KINDS` cells and adds one row of
  `SETTLE_CHECKS`, After `team-records`; no statement is changed by both. `hub-run` changes one
  statement of `_stale` after both (`RH`, section 3).
- **Stage 1** is the whole plan but stage 2's list: `LC` with `confirmation`, `approve_refusal`
  and `settle_check`; the rows; H2 to H7; `SP/topics/flag-lifecycle.md`; every test not named
  below. It touches no file of `team-records` and is cut as the plan's section 4 says.
- In stage 1 a test that needs a decision settled with `flags=` or `until=` gets it through one
  helper, `U/flags_lifecycle_project.py::settle(project, id, choice, values, note="", now=None)`:
  it calls `LC.settle_check` and then `settle_decision` with the two `KINDS` cells set to H1's
  for that call (built with `dataclasses.replace` from the base's cells, the mode of the new key
  read from a key the cell has; saved and restored in a `try`/`finally`). No record is written
  by hand. The F-APPROVE tests of stage 1 (`ap::examples`, `::until`, `::unreadable`,
  `::differential`) call `settle_check` directly and settle through the helper.
- **Stage 2**, cut After `team-records` from its built tree with stage 1 on it: H1 (the two
  cells, the row); `SP/tables/decision-kinds.toml` (the landed
  `test_kinds_match_the_shipped_table` holds the table and the cells together); the helper
  reduced to the plain `settle_decision` call, the tests that use it unchanged; D7's `MT.mint`
  (P3); the tests through the real `vsdd decide`, in a terminal and typed: `ap::paths`,
  `::confirm`, `::decline`, `::plain`, `::refused`, `::remedies`, `dc::typed`, and the leg
  through `decide` of `ap::until` and `rm::until`; `rm::two_clones`, `rm::claim_held`. Rows 1,
  2, R1 and R2 of the plan's 1.4, and the `reject until=` of its row 7, are accepted on stage 2.
  The cross tests 1 and 2 stop skipping where both units are on the tree. Then the unit's set
  again, and the real story run (H1 is story-path code).
- The `decide` tests assert the code, the exit and the message; of the reply they assert only
  that the base's four keys (`decision`, `error`, `message`, `choices`) are present, never the
  whole key set: `team-records` 3.2 adds `published` and `sync`.
- If `team-records` is cut in two after its order 2, stage 2 waits for both halves: 3.1 is in the
  first, `MT` in the second.
- Stage 1 may land before stage 2. Until stage 2 the `spec` packet's line M1 names a key that
  `decide` refuses (`bad_key`), as at the base, where no approval can carry `flags`.

**P3. The id of the cleanup story** (T-MINT; `commands/story-new-fix.md`: "Each fix story gets
its id inside a sync").
- `MT` is wired by `team-records` at `G/fixstories.py::_write_story` and nowhere in
  `D/newfix.py`. The cleanup story is written by `LC` (its D7) and never passes through
  `fixstories`, so it is `LC`'s call.
- Stage 1 mints as D7 says, in the mount under `locked(root)`: what every minting site did
  before `MT`.
- Stage 2: D7's writer first calls `MT.mint(root, "story", "0", values, render, run=run)`, the
  import inside the function. `values` is `{"source": <the finding's key>, "flag": <the flag's
  key>, "cycle": <the cycle>}`, in that order; `render(id) -> (rel, bytes)` gives
  `artifacts.path_for(id)`'s path and the story's text for that id, from the one text builder
  stage 1 has. The result's `state` decides: `off` (team use off): stage 1's mint runs; `ok`
  true (`minted`, `recovered`): `id` is the story, its file is in the mount, and admission
  follows as in stage 1; anything else: the line `finding <key>: <error> <remedy>`, no story
  and nothing admitted.
- A kill after an accepted push leaves a file that the next sync brings in; the next `new-fix
  --maintain` finds the draft by `flag` and `flag_change` and admits it. A lost answer is
  `recovered` by the digest of `values`.
- `team-records` 3.6 states what this call rests on: the state `refused`, and that `minted` means
  the file is in the mount.
- Test, stage 2, on `U/_team_sync.py::pair`: `rm::two_clones`: a cleanup story on clone A and a
  fix story minted on clone B from the same fetched tree (`hook` holds B's mint until A's push)
  get two ids; both files are on the remote and no path is added twice. Break: mint in the
  mount.
- `D33-16`'s five other sites are built by the unit `team-mint` (the planning close); TR-3 is
  not written.

**P4. `G/fixstories.py`** (`gate-wave`'s file; two units of this wave change it).
- The order is the planning close's (`ORDER.md` 9.2): `hub-run` first (`repo` through
  `fix_units`, `_one`, `_write_story` and `_frontmatter`, the line `repo: <name>` after `kind:`
  when it is not empty; `HubError` in `_one`'s `except`), then `team-handoff` (the first
  statement of `_write_story`, `if MT.on(root): return _minted(...)`, and the new `_minted`). The
  unit that is synced second onto the other adds `repo` to the `_minted(...)` call, to
  `_minted`'s signature and to its render.
- `_minted` takes what `_write_story` takes and renders the story by the two calls
  `_write_story`'s locked block makes, `_frontmatter(...)` and `_body(...)`, argument for
  argument. If `team-records` is cut from a tree that already holds `hub-run`'s hunk, `_minted`
  passes `repo` itself (`RH`, section 4, item 5).
- The tie, `team-records`' `m:same_text`: `fix_units` serves one group in a project with team
  use off and in one with it on; the two story files have one id and the same bytes. Break: the
  render drops an argument.
- Team use is refused at a hub (T-SWITCH), so `_minted` meets no `repo` that is not empty today;
  the tie is what keeps the two writers from drifting.

**P5. The cleanup story at a hub, and the order in `D/newfix.py`.**
- `D/newfix.py::_serve`: `flags-lifecycle`'s H3 first, then `hub-run`'s `repo=`; `team-records`
  has no hunk in the file (`RH` P8 says the same).
- `flags-lifecycle` provides `newfix._other_writer(root, cycle, run_id, finding, repo="")` and
  `LC.cleanup(root, *, cycle, run, finding, repo="")`. H3's own call passes no `repo`.
  `hub-deliver`, in its hunk of `_serve`, passes the result of `newfix._repo_of(root, record,
  finding)` to `_other_writer` as it does to `fix_units`, and does not serve a `None` (its M11):
  `hub-deliver.md` 2 and 3.1 state it.
- With `repo` not empty, D7 writes the line `repo: <repo>` directly after `kind:`, where `RH` P8
  puts it in a fix story; with `""`, no line. `rm::tie` compares the keys of the cleanup story,
  without `flag` and `flag_change`, with those of a story `fix_units` wrote in the same project,
  in order.
- Until `hub-deliver`, no sweep at a hub measures flags (`flags-jobs`' row fails "cannot
  measure: in a hub"), so no `remove-due` finding exists there and `cleanup` is not reached. The
  class that leaves `admit` at a hub is `HubError` (`../wave-4/hub-state.md` 3.1, 3.2; its parent
  is `Exception`), which L2's list does not name: `hub-deliver` adds it to `cleanup`'s `except`
  with the per-member measurement, and passes `repo` (the planning close: `ORDER.md` 9.2, 9.3).
- `LC.changelog(root, cycle, *, repo="")` takes the keyword `RH` P9 calls a row of `RF.SECTIONS`
  with at a hub: with `repo` not empty it prints the lines of the delivered stories whose
  `repo` is that member; with `""`, every delivered story of the cycle, as planned. H5's row is
  unchanged.
- `RH` P10: at a hub `TC.last`, `TC.removal` and `TC.on` raise `SCK.FlagsUnmeasured` when given
  no `repo`. As planned, `LC`'s text functions then print `- not measured: <text>` and its two
  checkpoint rows put the line into `ctx.errors`, so a hub with flags on gets a checkpoint that
  answers `ok` false with the line, never a pass. What P10 asks beyond that (the rows passing
  the run's member, a hub-level run reading each member) is not planned here: the keyword and
  `ctx.site` are not on `flags-lifecycle`'s base, and its 1.3 gives a hub's readings to
  `hub-run`. Carried: section 4, item 5.

**P6. The removal decision of a flag** (T-ORDER; F-REMOVE).
- There is one reader, `LC.decision_of(project, key) -> dict | None`. It takes every record
  `merge.<unit_of(key)>` of every cycle from `DEC.decisions_list(project, kind="merge")`, the
  door, so that a settlement this clone has not published reads as `open` (`team-records` D1),
  and picks: a record stored `approved`, if there is one; else a record `open`; else, of the
  `rejected` records, the one whose `values.until` is the greatest day (one with no readable
  `until` counts as the earliest); else `None`. Two records equal under the rule: the first in
  `decisions_list`'s order, which is cycle name and id. No `opened`, `settled` or other time of
  a record is compared.
- This is F-REMOVE's rule, which speaks of the set and of no order: "no rejected removal of it
  carries an `until` that is still ahead", and "no cleanup story for a flag without an approved
  `merge` decision about its removal". An approval ends the questions: after it `open_removals`
  opens none, and a removed flag's key is never used again. `until` is a day a person typed, and
  each later rejection's day is later than the one before, because a new decision is opened only
  when the old day has passed: the greatest day is the last answer.
- Its readers: `cleanup_ready` (the pick is stored `approved`); `open_removals` (it opens a
  decision when the pick is `None`, or `rejected` with `until` not after today); 5.3's
  replacement of a record of the run's own cycle.
- `TC.removal` (`flags-jobs`) reads a rejected removal and its `until` for the state `held`, and
  is closed to this unit. The two must agree: `rm::one_answer` asserts, over the examples below,
  that `held` is given exactly when the pick is `rejected` with `until` ahead. If `flags-jobs`
  built its reader on a comparison of times the test fails at the cut: FL-6 then carries the
  replacement (the set rule above) as a named hunk of `TC.removal`, asked of the close.
- Worked examples, `rm::ready_examples`, each with `opened` times that say the opposite: (a) a
  rejection until 2027-01-10 in cycle `m-2`, opened before a rejection until 2026-12-20 in
  `m-1`: the pick is `m-2`'s, and the flag is held. (b) An approval in `m-1` and a rejection in
  `m-2` opened later: the approval; ready. (c) A rejection whose day has passed in `m-1` and an
  open record in `m-2`: the open one; not ready, and none is opened. (d) With team use on, an
  approval settled here and not yet published: it reads `open`; not ready. Break: order by
  `opened`.

## 3. Corrections of one plan

**T1 (`team-records`). A hand-off with no worktree.** When `worktrees.story_path(root, story)`
is no worktree, `hand_off` reads the story's branch, `worktrees.branch_name(config, story)`, in
the project's repository. The branch is absent (`worktrees.branch_exists`), or its head is the
story's `delivery.base` or `delivery.pushed`: `nothing`, `ok` true. Otherwise the branch head is
handed over as from a worktree: the red copy, the push of the branch under its own name,
`delivery.pushed`; the answer is `handed`, or `not_pushed` on each cause 3.4 names. `strict` has
nothing to look at. So `claim release` keeps a claim whose branch holds commits the remote
lacks. `h:paths` gains the case "the worktree removed, the branch one commit ahead of
`delivery.pushed`": `handed` and the commit on the remote; with the remote refusing,
`not_pushed`, and `r:refused` keeps the claim. Break: `nothing` for any missing worktree. At the
base: `worktrees.{branch_name, branch_exists, is_ancestor}`.

**T2 (`team-records`). `claim release` with team use off, and the marker battery.**
- The command answers the state `off` with exit 1. It is a state of the claim, as `free` is:
  nothing is held, so nothing can be released, and the reply's keys say so to the script or the
  remedy that ran the command. The marker battery runs every registered command in a project
  without team use and pins that exit (`EXIT_ONE`). `claim take` exits 2 with team use off
  (`team-claims` 3.5): it is a person's act on another clone's claim, and without team use the
  call itself is wrong. `SP/commands/claim-release.md`, M3's page, states both.
- `U/test_index_wall_markers.py`: `team-records` adds `ARGUMENTS[("claim", "release")] =
  ("cycle",)` and a row of `EXIT_ONE`. At the cut the plan is corrected for how `team-claims`
  entered `claim take`: if it added a family row `claim` to `SKIPPED`, which is keyed by family
  prefix, that row would skip `claim release` too and meet the new key of `ARGUMENTS`; the row
  becomes `claim take`'s alone, a named hunk of `team-records` in that test. Otherwise nothing
  changes. `hub-run`'s row `repos` of `SKIPPED` is another key of the same file.

**T3 (`team-records`). M-HELD's readers.** `team-records` adds the second way to `claims.WAYS`
(TC-1). `team-claims`' `t:remedies` (`U/test_team_claims_take.py`) and `sv:refused`
(`U/test_team_claims_survey.py`) run and read M-HELD. At the cut each is read on the built tree:
where it asserts a part of the text (the holder, the first way), it is held unedited and joins
section 2's held tests; where it pins the whole text or the number of ways, that assertion is a
named hunk of `team-records` (it gains the second way), returned by name for `paths.txt`.
`r:remedies` runs the new way as the refused caller.

**T4 (`team-records`). `D33-20` and `PR7-5`.** Built: the rule starts the job through
`jobs.attach(..., wait=0)`, the job layer's worker, and tells the fallback. Shown: `PR7-5`
showed one detached `( ... ) &` child of a `UserPromptExpansion` hook outliving its session; it
did not show the job layer's worker started from that hook. `g:typed` and `p:job` run a
stand-in: they prove the code path and nothing of the platform, and are not cited as the proof.
The builder records both ids as `fixed` with the note "pending the probe of section 8". The
orchestrating session runs the probe (the plan's open question 1) before the unit lands. It
passes: `fixed`. It fails: a light round takes the job's start out of the rule and makes its
note the fallback's (the next sync publishes; `vsdd sync` does it at once); then `fixed`, with
the probe's record cited.

**L1 (`flags-lifecycle`). The day in a flag's deferred item.**
- `decided` is required by the kind's row (`decided = "date"` in `V/policy/artifacts.toml`), so
  it cannot be left out; the owner story's delivery day does not exist for an inherited record.
  It is the committer day of the commit that added the flag's record to the state branch: the
  last line that `git log --diff-filter=A --format=%cs -- <the record's path in the mount>`
  prints, run in the mount through `store.git`. Every clone that holds that commit reads the
  same day, so two clones that write the item write the same bytes and the sync meets one file.
- A record that no commit holds yet prints nothing: this checkpoint writes no item and reports
  no line; its flush commits the record and the next checkpoint writes the item (the rule is
  stateless). A git failure is `StoreRefused("git_failed")`: a line of `problems`, as 5.1's row
  for a write refused.
- The fact (run in `mktemp -d`, git 2.50.1): a file `st ories/flags/Legacy%20Flag é.md`,
  committed with `GIT_COMMITTER_DATE=2026-11-30T23:30:00-05:00` and changed by a later commit:
  the command printed `2026-11-30`, and the same under `TZ=UTC` (the day is the commit's own).
  For a path no commit holds it printed nothing and exited 0.
- `SP/topics/flag-lifecycle.md`: "`decided` the day it is written" becomes "`decided` the day
  the flag's record was committed, which every clone reads alike".
- Tests: `it::two_clones`, on `U/_team_sync.py::pair`: the record is committed and on both
  clones; A checkpoints with its clock on one day and does not push, B on the next day: the two
  items are byte-equal, and after the sync nothing is set aside. Break: `decided` today.
  `it::written` commits the record first, as a plan checkpoint's flush does.

**L2 (`flags-lifecycle`). What `cleanup` catches.** `admission.AdmissionError` and
`worktrees.WorktreeError` are plain `Exception` subclasses at the base, which is why
`fixstories._one` names them. `admit` raises the first in ordinary use once `team-claims`
(`claim_held`) and `hub-state` (M2) are on the tree. `LC.cleanup`'s one `except` names both
beside its five, imported inside the function; each becomes the line `finding <key>: <the
exception's text>`, nothing is admitted, and the draft is found again by `flag` and
`flag_change`. H3's branch needs no `except` of its own. Tests: `rm::admit_refused` (stage 1):
`admission.admit` patched to raise `AdmissionError("claim_held", ...)`, then `WorktreeError`:
`newfix.new_fix` answers the line and no traceback; the same input is accepted first.
`rm::claim_held` (stage 2, `team-claims`' code on the tree): the cleanup story is written and
admitted; clone B then holds its claim (`U/_team_claims.py`); A's next `new-fix --maintain`
finds the draft and answers the line with M-HELD. Break: catch `StoreError` alone.

**L3 (`flags-lifecycle`). What the packets say of the two keys.** D2 stands: the tie test fixes
the lines, so every `spec` packet shows `[flags=<source>]` and every `merge` packet `reject
[until=<yyyy-mm-dd>]`. `packet_spec` therefore ends with one line from `confirmation`: needed:
M1's text; not needed: "This approval confirms no flag system: a plain approve; flags= is
refused." With no `[flags]` table the row prints nothing, as planned. The removal decision's
`decided` text ends: "until is for rejecting a flag's removal: the flag is not asked about again
before that day." A story's `merge.<S>` packet is not this unit's; `until` typed there is
refused `until_unasked`, whose M3 names the plain `reject`. Held by `pk::spec` (both lines) and
`rm::human` (the packet's text).

**L4 (`flags-lifecycle`). Two pieces of bookkeeping.** H7's fourth test is
`U/test_flags_jobs_m.py::test_not_fixable_meanwhile` (`flags-jobs` section 7): its leg "with no
module" patches `LC.cleanup_ready` to answer false and keeps its assertion. The name is corrected
at the cut if `flags-jobs` built it under another, and any other test of another unit that
fails on this unit is returned by name before its line of `paths.txt` is written. There is no
copy of `SP/tables/decision-kinds.toml` in `T/design/` before cutover (`release-tools` D1 changes
only how `U/test_state_decisions.py` finds the table): H1 edits the `SP` file alone.

## 4. For the planning close and the orchestrating session

1. **`../ORDER.md`, section 6**, rows for wave 5: `flags-lifecycle` stage 2 After `team-records`
   (`S/decisions.py`: two cells and a row in the owner's file; `MT.mint`); `hub-run` After
   `team-records` in `G/fixstories.py` and in `S/decisions.py`, After `flags-lifecycle` in
   `D/newfix.py`, `D/pr.py` and `G/release_files.py` (`RH`, section 3, says the same).
2. **`ORDER.md` 1.1.** The row of `D/newfix.py`: `team-records` leaves it; `flags-lifecycle`,
   then `hub-run`. The row of `S/{decisions,cmd_decide}.py`: `flags-lifecycle`'s hunk is two
   `KINDS` cells and one row of `SETTLE_CHECKS`, stage 2. New rows: `G/fixstories.py` (P4);
   `U/test_index_wall_markers.py`, three places: `team-records`' `ARGUMENTS` key and `EXIT_ONE`
   row (and T2's `SKIPPED` row if `team-claims` wrote one), `hub-run`'s `SKIPPED` row;
   `S/status_report.py`: `team-records`' `Section` row, additive, and its first statement in
   `_decisions_part`'s loop, a named hunk as wave 4's `_waves` and `_fit` were;
   `SP/records/closure.md`: `wf-release`'s bullet, then `team-records`' Team use sentences.
3. **`paths.txt`.** `team-records`, the hunks beyond 1.1, each in its section 2:
   `S/{sync,commits,cycles,route,unit_outcome,verdicts,runs,status_report,gate_evidence,
   claims}.py`, `FR/{routes,settle,spec,outcome}.py`, `G/fixstories.py`, `D/dependencies.py`,
   `R/decisions.py`; the landed tests `U/test_index_wall_markers.py` and
   `TH/test_team_claims_callers.py` (`g:release`'s exit-2 leg), `TH/cases/ordinary-commands.toml`,
   and by T3 perhaps `U/test_team_claims_{take,survey}.py`. Without the hunk of `S/sync.py`,
   `published` is called after the syncs the unit starts and by a survey row, and `vsdd sync` by
   hand takes two runs. `flags-lifecycle`: H1 (`S/decisions.py`, `SP/tables/decision-kinds.toml`),
   H2 (`D/pr.py`), H3 (`D/newfix.py`), H4 (`FR/packet.py`), H5 (`G/release_files.py`), H6
   (`S/registers.py`), H7 (`U/test_gate_sweep_rows.py`, `U/test_registers_ideas_debt.py`,
   `U/test_flags_jobs_m.py`); and FL-6's hunk of `V/flags/tree_checks.py` only if
   `rm::one_answer` fails at the cut. No hunk of one unit of the group meets a hunk of the other
   but in `S/decisions.py` (P2).
4. **`hub-run` and `hub-state` (the Hub group's plans).** In its hunk of `D/newfix.py::_serve`
   `hub-run` passes `repo=` to `_other_writer` as to `fix_units` (P5). Its other statements
   about this group already agree with this file: second in `G/fixstories.py`, second in
   `D/newfix.py`. `hub-state`'s `HubError` has the parent `Exception`: if `admit` lets it leave
   for a story that names no member (M2), neither `fixstories._one` nor `LC.cleanup` (L2)
   catches it. The close asks which class leaves `admit` at a hub; if it is `HubError`, both
   lists gain it in `hub-run`'s hunks.
5. **`RH` P10, the flag rows at a hub.** Not settled here (P5, last item). One unit takes it
   after `hub-run`'s FJ-7 gives `TC`'s readers their keyword: proposed, `hub-run`'s stage 2 as a
   named hunk of `LC` and `FR/row_flags_life.py` (the calls gain `repo=`, a hub-level run reads
   each member, no hub `FlagsUnmeasured` in `ctx.errors`), with the hub case of
   `rel::unmeasured`; else a light round of `flags-lifecycle` After it.
6. **The orchestrating session.** The probe of T4 before `team-records` lands. The real story
   run for `team-records` and for both stages of `flags-lifecycle`. `team-records`' two
   questions: whether the unit is cut in two after its order 2 (the halves share
   `FR/row_team_records.py` alone; P2 then makes stage 2 wait for both); whether T-MINT's five
   other sites are hunks of that unit or `close-out`'s (its 1.3 and this file assume
   `close-out`: TR-3).
7. **The ledger.** FL-6 is new and conditional: `flags-lifecycle` writes it for F6 only if
   `rm::one_answer` fails at its cut (P6). TR-3 keeps five sites. `D33-7`'s outcome is
   unchanged: P6 adds no ordering of records.
8. **The user.** Nothing new. `flags-lifecycle`'s question 1 (a flag whose key gives no safe
   decision id is never asked about) stood before the review and stands.
