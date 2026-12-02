# Wave 5: review across the planning groups

Written 2026-12-02, before any code of the wave is cut. It reads the three group returns
(`rewrite/findings/results/plan-wave5-{proof,records,hub}.json`, `result.integrated`, each read
whole), the 31 notes of `rewrite/plans/widen/launch/plan-wave5-close.json` (each taken as settled),
`../ORDER.md` (sections 2, 4, 6), `../SHARED-FILES.md`, `ORDER.md` here, and of the plans only the
sections that carry an interface crossing two groups: `team-records.md` 1 to 4, 6 to 8;
`flags-lifecycle.md` 1 to 5; `hub-run.md` 1 to 4; `release-tools.md` 1 to 4; `wf-release.md` 4;
`../wave-4/hub-gates.md` whole; `RESOLUTIONS-{records,hub}.md` 2 to 4; `RESOLUTIONS-proof.md` 1 and 3.
Checked in the code at `df1669a3` where a crossing rests on it (`S/admission.py`,
`G/fixstories.py::_one`, `S/surveys/packet.py`, `S/decisions.py::settle_decision`,
`S/requests.py`, `V/flags/settings.py`, the five minting call sites). `wave-5/paths.txt` does not
exist yet. Files compared mechanically: every wave-5 unit's `files` and `edits` against each other,
against `../wave-4/paths.txt` (hub-gates' lines and the wave-4 units not closed) and against
`/Users/jmagady/dev2/vsdd-factory-units/.orch/co_batches.json`.

Paths as `../ORDER.md`; `LC` = `V/flags/lifecycle.py`, `RW` = `FR/row_flags_life.py`, `TC` =
`V/flags/tree_checks.py`, `MT` = `S/minting.py`, `ST` (team-records) = `S/stuck.py`, `RR` =
`RESOLUTIONS-records.md`, `RH` = `RESOLUTIONS-hub.md`, `RP` = `RESOLUTIONS-proof.md`.
"team-records (1)" and "(2)" are the two units of note 16 (decisions, order, settlement, rule,
status; hand-off, claim release, mint, counts); "hub-run (1)", "(2)" its two stages as units
(note 18); "flags-lifecycle (1)", "(2)" its two stages (note 22); "the T-MINT unit" is note 17's.

## Verdict

The plans fit together across the groups once the close settles eight majors; there is no
blocker. Every interface named on both sides matches in name, signature, result shape and
refusal. That covers `SETTLE_CHECKS`, `LC.settle_check`, `MT.mint`, `LC.cleanup`, `_other_writer`,
`LC.changelog`, `fix_units(..., repo="")`, `_minted`, `TC`'s readers with `repo`, `_stale` at a hub,
`C tested`, `TESTED_THROUGH` and `release_hub`. The proof group crosses no other group but in
named test statements.

What does not fit:
- Two needs have no owner: the flag rows at a hub (WC5-1), and the `repo` that a cleanup story at
  a hub must carry (WC5-2).
- One exception class leaves `admit` at a hub, and neither catcher names it (WC5-3).
- The cut of hub-run (1) that note 18 settles contradicts the order that both groups wrote for
  `G/fixstories.py` (WC5-4).
- The splits of notes 16 to 18 and 22 move things the plans still describe whole: what flags-lifecycle
  (2) waits for (WC5-5), what the two halves of team-records share (WC5-6), D33-16 and its pinned
  "unwired" test (WC5-7), and what the T-MINT unit must respect (WC5-8).

No command, dispatcher entry or policy row is added twice or contradicts another: `claim release`
(team-records (2); its `[callers].author` cell is `team-claims`'), `gate contracts`,
`gate integration`, `repos split` and `repos scan` (hub-run (1); their wall rows, `RUN_COMMANDS` and
`JOB_COMMANDS` are already there). One file that is not on the additive list takes rows from two
units: `U/test_index_wall_markers.py` gets `ARGUMENTS`, `EXIT_ONE` and perhaps `SKIPPED` from
team-records (2), and `SKIPPED` from hub-run (1). `RR` 4.2 orders it; it is listed again below.
No unit of the wave writes inside the fence beyond what notes 20 and 30 sanction. I found no new
silent pass. One silent wrong answer is inside WC5-1: the member's runbook is read without the
member.

## Findings

### WC5-1 (major): the flag rows at a hub belong to no unit

Plans: `hub-run` 1.3 (row 4), 3.7, Changed promises; `RH` P10, section 4 item 4; `flags-lifecycle`
1.3, 3.3 to 3.5; `RR` P5 (last item), 4.5.

`hub-run` 1.3 gives "`flags-lifecycle`'s rows at a hub" to "The Records group (`RH` P10)". `RR`
P5 answers "not planned here", because the keyword and `ctx.site` are not on `flags-lifecycle`'s
base, and proposes "`hub-run`'s stage 2 as a named hunk of `LC` and `FR/row_flags_life.py`". Neither
return's `edits` holds a hunk of `LC` or `RW`. With FJ-7 built, a hub with `[flags]` on would get
these results:
- Every checkpoint that runs `flag_items` or `flag_removals` answers `ok` false. The rows put
  `SCK.FlagsUnmeasured` into `ctx.errors`, and the base checkpoint fails on any line there
  (`REVIEW-hub.md`, WG5-hub-16, `S/surveys/steps.py:572-574`).
- The `verify` packet's flag section prints "the flags_release row could not be read: ...".
  `packet_release` reads `worktrees.integration_path(root)`, which at a hub raises
  `WorktreeError("hub")` (`hub-state.md` 1.3). `LC`'s text functions do not catch that class
  (`flags-lifecycle` 5.1: `StoreError`, `ArtifactError`, `ConfigError`, `OSError`,
  `FlagsUnmeasured`). The base packet loop catches it and prints that line (`S/surveys/packet.py`,
  the `except Exception` in `open_unit_decision`).
- The pull request a member's story opens names the wrong runbook, and nothing says so.
  `pull_sections` reads `ST.value(config, ...)` with no member, but `V/flags/settings.py` gives a
  member eight keys of its own, `runbook` among them, and D9 prints that runbook in the Rollback
  section.

So flags at a hub do not work in 1.0 until some unit owns this.

Resolution: hub-run (2) takes it. It is After flags-lifecycle (1) already and holds `ctx.site` and
the `repo` keyword. Make it a named hunk of `LC` and `RW`:
- the readers of `TC` and `SCK` and `ST.value` pass the run's member (`ctx.site.name`, or the
  story's `repo` for `pull_sections`, `cleanup` and `due`);
- a hub-level run reads each name of `VH.names(config)` in turn;
- `packet_release` reads the member's integration tree through `WT.integration_path(root, repo=)`;
- no `FlagsUnmeasured` of a hub goes into `ctx.errors`;
- the hub cases of `rel::unmeasured`, `pr::forms` and `it::written`.

flags-lifecycle (2) also changes `LC` (D7's writer, `MT.mint`), so hub-run (2) is After
flags-lifecycle (2) as well. Write the bullet under both keys in `LAUNCH-NOTES.md`, and the line in
`paths.txt`.

### WC5-2 (major): no plan passes `repo` to the cleanup story's writer

Plans: `RR` P5, 4.4; `flags-lifecycle` 2 (H3), 3.3; `hub-run` 2 (the `D/newfix.py::_serve` row),
3.6; `RH` P8, section 3.

`RR` P5 and 4.4 ask: "`hub-run`, in its hunk of `_serve`, passes the result of
`newfix._repo_of(root, record, finding)` to `_other_writer` as it does to `fix_units` ... That
statement is `hub-run`'s to add". `hub-run.md` 2 lists only "its call of `fixstories.fix_units` |
gains `repo=`". `RH` never names `_other_writer`. Built as planned, every cleanup story at a hub has
no `repo`, so `admit` refuses it. By WC5-3 that refusal is a traceback, not `RR` P5's line.

Resolution: hub-run (2)'s hunk of `_serve` also passes `repo=_repo_of(...)` to `_other_writer`,
and serves no `None` (M11), with a hub case (`d::newfix` or `rm::` at a hub). Correct `hub-run`
2's row and `RH` P8's last sentence. Add the statement to the bullet for hub-run (2).

### WC5-3 (major): `HubError` leaves `admission.admit` at a hub, and neither catcher names it

Plans: `RR` 4.4 (left as a question), L2; `flags-lifecycle` 5.1; `hub-run` 3.1, 3.6 (`fix_units`
from `gate contracts` and `gate wave`); `../wave-4/hub-state.md` 2 (row of `S/admission.py::admit`),
3.2, the `HubError` line.

`RR` 4.4 leaves the close to ask "which class leaves `admit` at a hub". `hub-state.md` answers it.
`admit` gains `site = SH.unit_site(root, "story", story)` below `team-claims`' line, and
`unit_site` raises `HubError` in three cases: `story_repo` (M2), `unknown_repo` (M6) and
`member_missing` (M4). `HubError`'s parent is `Exception`. `fixstories._one` catches
`(AdmissionError, WorktreeError, ArtifactError, StoreError)` (`G/fixstories.py:80` at
`df1669a3`), and `LC.cleanup` catches `AdmissionError` and `WorktreeError` (`RR` L2). So when a
member is not cloned, a traceback leaves `gate contracts`, `gate wave --repo` and `story new-fix`
at a hub. It happens in ordinary use, not only before WC5-2's hunk. `RR` P5's "no traceback" does
not hold.

Resolution: hub-run (1)'s hunk of `G/fixstories.py` adds `HubError` (imported inside) to `_one`'s
`except`, with a case "member not cloned". The same class joins `LC.cleanup`'s list in WC5-1's
hunk of hub-run (2). flags-lifecycle cannot import `V/hub.py`: it is not on its base, and
`df1669a3` has no `vsdd/hub.py`. Correct `RR` P5's meanwhile sentence: until hub-run (2), a
cleanup story at a hub fails with the `HubError` text.

### WC5-4 (major): the order in `G/fixstories.py` contradicts the cut of hub-run (1) that note 18 settles

Plans: `RH` P8, section 3 ("Stage 1 After `hub-state`, `hub-gates`, `team-records` (in
`G/fixstories.py`)"); `hub-run` 2 ("stage 1; after `team-records` in `_write_story`") against its
own 4 ("Earliest cut: stage 1 when the builder of `hub-gates` is done"); `RR` P4; `team-records`
2, 3.6; notes 16 and 18.

Both groups write `team-records` first in `_write_story` (`if MT.on(root): return _minted(...)`)
and hub-run second (`repo` through `fix_units`, `_one`, `_write_story`, `_frontmatter`, and into
`_minted`'s call). That hunk is stage 1: `gate contracts` is its first caller. By note 16, `MT`
and `_minted` belong to team-records (2). By note 18, hub-run (1) is cut when hub-gates' builder is
done, which names no team-records unit. Followed literally, the two settle nothing. hub-run (1)
might be cut before team-records (2)'s `_minted` exists, or wait for a unit note 18 does not name.

Resolution: keep note 18. Put hub-run (1) first in `G/fixstories.py`, as `RH` P8 already allows
("cut before `team-records`, the hunk is written on the base and the close hands `team-records`
that argument"). team-records (2) is second in that file: its `_minted` passes `repo` itself (`RR`
P4, last sentence of its second bullet). It is cut from a join of the built trees of
team-records (1) and hub-run (1), or synced onto hub-run (1) at the meeting, with `m:same_text`
skipping until both stand. Write this into:
- `ORDER.md` 1.1's new row for `G/fixstories.py`;
- the order of the cuts;
- both launch notes. Each plan still describes the other order, so each needs one corrected
  sentence.

### WC5-5 (major): flags-lifecycle (2) waits for both units of team-records, not only the first

Plans: `RR` P2 (last two bullets), P3; `flags-lifecycle` 4 ("`team-records` (`RR` P1 to P3: code,
in stage 2)"); `team-records` 3.6; notes 8, 16, 22.

Note 8 (settled before the groups) says flags-lifecycle comes after team-records "for its hunk in
`S/decisions.py` and `S/cmd_decide.py` (F-APPROVE) and for nothing else". The group later added
`MT.mint` for the cleanup story's id (WG5-records-4, `RR` P3), and `RR` P2 says: "If `team-records`
is cut in two after its order 2, stage 2 waits for both halves: 3.1 is in the first, `MT` in the
second". `MT` is imported inside D7's writer. On a tree without `S/minting.py` the import fails
inside `LC.cleanup`, which does not catch `ImportError`, so `new-fix --maintain` crashes.

Resolution: the order of the cuts makes flags-lifecycle (2) After team-records (1) (`SETTLE_CHECKS`,
the two `KINDS` cells) and After team-records (2) (`MT`). The master row of flags-lifecycle gains
both keys (note 26).

### WC5-6 (major): the two units of team-records share more than `FR/row_team_records.py`

Plans: `team-records` 2 (Added), 3.4, 3.7, 6 (D33-7 part 4), 7, 8 (orders 1 to 6); note 16.

What the plan's own text puts across the line of note 16:
- **`ST.travels` (`S/stuck.py`, the counts, second unit)** is called by the new branch of
  `cycles.cycles_open`. That branch is part 4 of `D33-7`, the stored order (first unit). Its test
  `c:cycles` lives in `U/test_team_records_counts.py`, the second unit's file. A first unit given
  D33-7 whole cannot build part 4 on its own tree.
- **`TH/test_team_records_callers.py`** holds `g:typed` (the rule's job: first unit) and
  `g:release` (`claim release`: second unit).
- **`U/team_records_breaks.json`** is one table. Note 25(d) wants one per key.
- **The rows of `FR/row_team_records.py`** (`handoff`, `sync`, `rounds`: 3.4, 3.7) are all the
  second unit's. The first unit, which owns the file, adds none.
- **The probe of note 23 (TR-5)** bears on the first unit. `R/decisions.py::_publish` starts the
  job, and `D33-20` and `PR7-5` are its findings.

Resolution, inside note 16:
- Put `cycles_open`'s branch in the second unit with `S/stuck.py`, and record D33-7's part 4 in
  that unit's outcome file. Or move `travels` into the first unit as a named function. Either way,
  say which.
- Give `g:typed` and `g:release` one test file each, and give each key its own breaks table.
- The first unit ships `FR/row_team_records.py` with an empty `ROWS` (or the second unit writes all
  three rows in its hunk), so the second unit's measured set can find its rows.
- Write TR-5's bullet under the first unit's key.

### WC5-7 (major): D33-16, TR-3 and `m:unwired` still hand the five minting sites to close-out

Plans: `team-records` 1.3 (row 1), 6 (`D33-16`: "`left-for-builder`, S1: five sites (TR-3)"), 7
(`m:unwired`); `RR` P3 (last bullet), 4.6, 4.7; the return's `findings_claimed`; note 17.

Note 17 builds T-MINT at the five other sites in 1.0, as a unit of this wave. Three things in
team-records' plan still say the opposite:
- team-records (2) would record `D33-16` as left for close-out.
- It would write TR-3 to the ledger, handing the five sites to close-out.
- It would pin, in `m:unwired`, that the sites mint in the mount. The T-MINT unit would then have
  to edit team-records (2)'s own test file to make those sites mint inside a sync.

Resolution: in team-records (2)'s plan and launch note:
- `D33-16`'s row reads "Built here: 1 the function, 2 the digest, 3 the lost answer, 4 the stories
  of `E-0`; the five other sites: the T-MINT unit". The T-MINT unit takes the id
  (`widen-wave5.json`) and records `fixed`.
- TR-3 is not written.
- `m:unwired` is dropped. The T-MINT unit's own two-clone test is the proof, and `RR` 4.6 and 4.7
  change with it. If the close keeps a meanwhile test, it belongs to the T-MINT unit's plan, as a
  named hunk of that file.

### WC5-8 (major): what the T-MINT unit's plan must respect, from the code at the base and the other plans

Plans: note 17; `team-records` 3.1, 3.3, D3, 3.6; `flags-lifecycle` 2 (H6); `S/decisions.py`,
`S/requests.py`, `S/registers.py`, `S/catalogue.py`, `S/spikes.py`, `S/cmd_review.py` at `df1669a3`.

The sites, as found at the base:
- `catalogue.stamp` (`S/catalogue.py:991`, called by `vsdd new`);
- `register_ideas` (`S/registers.py:588`);
- `request_new` and `settlement_sync` (`S/requests.py:200`, `:449`);
- `spike open` (`S/spikes.py:1302`);
- `review prepare` (`S/cmd_review.py:186`).

T-MINT's spec row (`tables/work-claim-checks.toml`) lists exactly these kinds. `cycle_next_id`
and `artifact_lock._next_free` are not sites: the row excludes cycle-held and in-file ids.

Three constraints cross units:
- **(a) The settlement request is minted inside `settle_decision`.** Its `try:
  requests_store.settlement_sync(project, cycle, record)` follows `write_record`. The typed path runs
  `settle_decision` inside the decisions rule's hook, with its deadline and no network
  (`team-records` D3: "runs no git" becomes "no network"). A mint by `MT.mint` there needs a sync
  and a push. The base already defers a failed request to `requests_reconcile` ("the next
  `requests_reconcile` writes the request", D3 of that code). So the plan must mint the
  settlement's request outside the hook, at the reconcile or in the settle job team-records (1)'s
  rule starts. It must state its lock order against `flush.lock`, which team-records (1) holds for
  the unpublished list, and against `sync.hold`, which `MT.mint` takes.
- **(b) `S/registers.py` is changed by flags-lifecycle (1)** (H6: `write_checked`, `DEBT_ROWS`,
  `ROOT_ROWS`, `debt_report`'s loop, `_flag_rows`). `register_ideas` is another function of that
  file. Name the T-MINT unit's hunk by function, after flags-lifecycle (1)'s.
- **(c) The unit is After both units of team-records:** (1) for `settle_decision`, `who` and
  `_view`; (2) for `MT`. If it changes a statement of `settle_decision`, `S/decisions.py` has a
  fourth writer, after team-records (1), flags-lifecycle (2) and hub-run (2). That needs a row of
  `ORDER.md` 1.1.

Team use is refused at a hub (T-SWITCH), so the unit meets no `repo`.

### WC5-9 (minor): `RH` P9 promises a `changelog` that `flags-lifecycle` does not describe

Plans: `RH` P9 ("`flags-lifecycle`'s `changelog(root, cycle, *, repo="")` passes it to `TC`'s
readers"); `flags-lifecycle` 3.5 (`changelog`: "one a delivered story of the cycle with
`flag_change`"); `RR` P5.

The provider's plan builds `changelog` from the delivered stories alone, filtered by `repo`; it
calls none of `TC`'s readers. The signature matches. Only the sentence differs.

Resolution: `RH` P9's sentence becomes `RR` P5's: "with `repo` not empty it prints the lines of the
delivered stories whose `repo` is that member". Anything that reads `TC` per member is WC5-1's
hunk.

### WC5-10 (minor): `TC.removal` may have two writers, and `ORDER.md` 1.1 says flags-lifecycle edits it not

Plans: `RR` P6, 4.3, 4.7 (FL-6: "a named hunk of `TC.removal` ... only if `rm::one_answer` fails
at the cut"); `hub-run` 3.7 (`removal` gains `repo=""`, `TC.measure` per member); `ORDER.md` 1.1
(row of `TC`, `SCK`: "`flags-lifecycle` reads `TC`'s readers ... and edits neither").

Resolution: `ORDER.md` 1.1's row names both, by function: flags-lifecycle (1) (FL-6, conditional)
first, then hub-run (2). Note 18 already makes hub-run (2) After flags-lifecycle.

### WC5-11 (minor): close-out batches change files of this wave that the plans do not name

Files of `co_batches.json` that a wave-5 unit also changes. None of these is named in its unit's
return. Under note 27 the batch lands first and `paths.txt` keeps both.
- `co-spec-delivery-team`: `SP/tables/team-checks.toml` (team-records (1): T-WHO, T-ORDER).
- `co-spec-state`: `SP/records/decision.md` (team-records (1): the Team use sentences);
  `SP/tables/decision-kinds.toml` (flags-lifecycle (2): H1's lines, tied by
  `test_kinds_match_the_shipped_table`).
- `co-e2e`: `E/probe.py` (three entries: the holdout wall's readers) and `E/legs.py` (ORCH-65). Both
  hold origin-proof's word-for-word hunks (`RP` 3.2). The entries read as other statements, but
  `RP` 3.2's anchors ("after `env, removed_session_vars` is bound", "after the block `if
  attempt.records:`", `probe_for`'s two returns) are to be read again on the batch's tree at
  origin-proof's cut.

Named already, with their order: `co-state` (`D/local.py`, hub-run (2)) and
`co-skills-control-tests` (hub-run (1)).

Resolution: one `paths.txt` line for each, by statement or heading, the batch first, and a bullet
for origin-proof at its cut.

### WC5-12 (minor): files that a wave-5 unit and a wave-4 unit not closed both change, with no After between them

From `../wave-4/paths.txt`. Note 0 asks `ORDER.md` to give each.

| File | Wave 4 | Wave 5 | Statements |
|---|---|---|---|
| `S/route.py` | `hub-state`: `next_step` | team-records (1): `_latest_status`'s sort (C3) | Disjoint functions |
| `S/status_report.py` | `origin-report`, `team-claims`, `hub-state`: `Section` rows, `_fit`, `_waves` | team-records (1): its `Section` row and the first statement of `_decisions_part`'s loop | Additive rows; other functions |
| `SP/records/closure.md` | `hub-state` | `wf-release` (one bullet after `verify.json`'s), then team-records (1) (`RH` 3, `RR` 4.2) | Three editors |
| `TW/universal.test.mjs` | `origin-report`: u14, u15 and their import, appended at the end | `release-tools`: test `6b.`'s read and the import of `design_path.mjs` (note 30) | Disjoint lines; release-tools is cut at once |
| `SP/commands/release.md` | `release` | hub-run (2): "At a hub" | hub-run is After `release` |
| `TW/ingest.test.mjs` | `hub-gates` (now wave 5): `open::survey` | `release-tools`: `open::usage` | Named by test |

`team-records` is cut from `team-claims`' tree, so its other shared files (`S/{sync,commits,
cycles,runs}.py`) are After by construction.

### WC5-13 (minor): the ledger keys and claims after the splits

From `units[].findings_claimed` against `rewrite/findings/triage/widen-wave5.json`.

- **Every id the triage assigns is claimed by its unit; no finding is claimed by two units except
  as settled.**
- **The triage's keys `team-records` and `hub-run` are each two units now, and the T-MINT unit has
  no entry.** By the plans' own split:
  - team-records (1): `D33-7` (but part 4, WC5-6), `D33-8`, `D33-28`, `D33-20`, `PR7-5`, `D33-31`,
    and `D33-19`'s line.
  - team-records (2): `D33-10`, `D33-11`, `D33-15`, `S4R-verdicts-15`, `D33-16` (its part,
    WC5-7), and the parts of `D33-5`, `D33-6`, `D33-4`, `D33-25`, TC-1 and TS-3.
  - the T-MINT unit: `D33-16`.
  - hub-run (1): `AU-S2-08` (HS-3), `P3COV-04` part 5 (`gate integration`), and
    `WB-skills-control-3`'s part.
  - hub-run (2): HS-6, FJ-7, WV-7, and `P3REQ-05`'s WV-7.
  - flags-lifecycle: `D31-10` (H2, stage 1); `D31-4` across both stages (`approve_refusal` in
    (1), the `KINDS` cells and the table's lines in (2)). The close says which key holds the id.
- **`PR7-2`** is claimed bare by origin-proof. Its ledger unit is `e2e-story` (closed;
  `widen-wave4.json`), where its plan records it `fixed`. origin-proof builds a part (the verdict's
  text), so its outcome file records "Built here" under that id and the claim reads "(part)".
- **`D36-20`** is claimed bare by both proof units. As settled (note 9; `ORDER.md` 1),
  origin-proof holds the id, and release-tools' claim reads "(part 2 to 4)".
- **`D33-25`** is `fixed` in the ledger (the slice's part). team-records (2)'s part, the push of a
  hand-off, is the widening clause of its resolution. It is recorded as "Built here" in the
  unit's outcome file, not by reopening the entry.

### WC5-14 (minor): hub-run (2) writes into files of hub-run (1), and test names follow the old key

Plans: `RH` 3 (stage 2 adds `release_hub` to `U/hub_run_project.py`, stage 1's own file), P11;
`hub-run` 2; `wf-release`'s `X/test_hub_run__wf_release.py`; `../wave-4/paths.txt` header ("New test
files are named for the unit (test_<key>_*.py)").

Resolution:
- `release_hub` is a `hunk` line of hub-run (2) in `U/hub_run_project.py`.
- hub-run (2) gets its own breaks table.
- If the key of either new unit differs from `hub-run`, keep each new test file's name matching
  its key, and make `X/test_hub_run__wf_release.py`'s skip name the unit that adds `release_hub`.
  The cross test's file name follows its provider's key.
- The same holds for team-records (2) and flags-lifecycle (2). If the first unit keeps the old key,
  the existing names (`test_team_records_*`, `X/test_team_records__flags_lifecycle.py`,
  `flags_lifecycle_breaks.json`) stay valid for it.

### WC5-15 (minor): `multi.js` is not named under u14 and u15

`ORDER.md` 2 lists "universal tests u14 and u15 over `release.js` and `multi.js`" as a crossing.
`wf-release` 7 runs them "once on the tree". `hub-run` never names them. Its 3.5 opening is
`wave.js`'s, which meets them, and `../wave-4/ORDER.md` 6.1 row 4 makes a failing script its
owner's fix round.

Resolution: one line in hub-run (1)'s launch note. u14 and u15 run over `multi.js` once
`origin-report` is on its tree, and `MJ`'s refused-survey path ends `blocked` as u15 asks.

### WC5-16 (minor): new tests of the wave that read the design are outside release-tools' list

`release-tools` makes its list "at the base by search" (note 10). The tests that the wave-4 units
not yet landed and this wave's units add are not on it. One of them is `wf-release`'s `p2`, which
reads `tables/step-methods.toml` "through `design_path`". `ds::static` holds every `design_path`
argument to a directory of `MANIFEST.toml`. Note 30's whole run in the X3 and X8 layouts catches a
direct read, but only at the cutover.

Resolution: a bullet of "Every unit". A test that reads a design file reads it through
`CK.design_path` (later `tests.design.design_path`), under a directory that `MANIFEST.toml` lists.
A unit whose test needs another directory adds its name there; the file is additive (note 30).

### WC5-17 (minor): the abbreviation `RR` means two things across the groups' files

In `RESOLUTIONS-hub.md`, `wf-release.md` and `hub-run.md`, `RR` is `FR/row_release.py`. In
`RESOLUTIONS-records.md`, `team-records.md` and `flags-lifecycle.md` it is `RESOLUTIONS-records.md`.
After WC5-1 and WC5-2, hub-run (2)'s builder reads both files.

Resolution: launch notes that carry one group's text to another unit spell file names, never `RR`.

## The interfaces that cross the groups, as checked

| Provider -> consumer | Interface | State |
|---|---|---|
| team-records (1) -> flags-lifecycle (2) | `SETTLE_CHECKS` rows `"module:function"`, `fn(project, cycle, record, choice, values, note, *, now)`; `settle_check_broken` | Matches (`RR` P1; `team-records` 3.1; `flags-lifecycle` 3.2) |
| team-records (2) -> flags-lifecycle (2), the T-MINT unit | `MT.mint(root, kind, group, values, render, *, run="") -> dict` with states `off`, `recovered`, `minted`, `refused`, `busy`, `unpushed` | Matches (`RR` P3; `team-records` 3.6); cut order WC5-5 |
| flags-lifecycle (1) -> hub-run (2) | `newfix._other_writer(root, cycle, run_id, finding, repo="")`; `LC.cleanup(root, *, cycle, run, finding, repo="")`; H3 first in `_serve`, H2 first in `pr.body` | Matches; `repo` not passed (WC5-2); `HubError` (WC5-3) |
| flags-lifecycle (1) -> hub-run (2) | `LC.changelog(root, cycle, *, repo="")`, the row last in `RF.SECTIONS` | Signature matches; wording WC5-9 |
| hub-run (2) -> flags-lifecycle | `TC.last/removal/on(..., repo="")`; `SCK.FlagsUnmeasured` at a hub | Matches; the rows that must pass it have no owner (WC5-1) |
| hub-run (1) <-> team-records (2) | `fix_units(..., repo="")`, `_frontmatter`'s `repo:` line; `_minted` takes `_write_story`'s arguments | Matches; order WC5-4 |
| hub-run (2) -> team-records (1) | `_stale`'s first statement, the hub head; `_stale` untouched by team-records | Matches |
| hub-run (2) -> wf-release | `vsdd release --run` keeps row 11's five keys at a hub; `release_hub(tmp_path, *, broken="")` | Matches (`RH` P4, P11); key naming WC5-14 |
| release-tools -> flags-lifecycle | No copy of `decision-kinds.toml` in `T/design/` before X8 | Matches note 29 |
| hub-gates -> hub-run | `GH.sites(root, run, *, repo="", every=False)`, `GH.joined(results, head)`, `TJ.Scope.repo` | Matches `hub-gates.md` 3.1; corrections by note 19 |

## Which units build at the same time, and which in order

No unit has a wave-5 predecessor among these six. Each waits only for its earlier-wave trees and
its paths are disjoint from the others':
- `wf-release` and `release-tools`, at once (note 21);
- `origin-proof`, when `e2e-smoke`, `origin-report` and `wf-spike-discover` are built;
- `hub-gates`, from the join of note 1;
- team-records (1), when `team-claims` is built;
- flags-lifecycle (1), from the join of `flags-jobs`' and `release`'s built trees.

They meet only in named statements: `closure.md` (`wf-release` before team-records (1));
`TW/ingest.test.mjs` (two tests); `U/test_state_decisions.py` (release-tools' constant, which the
other two hold unedited).

In order:

| Unit | After (inside the wave) | Why |
|---|---|---|
| hub-run (1) | `hub-gates` | `GH`, `TJ.Scope.repo`, `G/gate_wave.py`'s argument (note 18) |
| team-records (2) | team-records (1); hub-run (1) in `G/fixstories.py` (WC5-4) | The shared row module, `S/stuck.py` by WC5-6; `_minted` passes `repo` |
| flags-lifecycle (2) | flags-lifecycle (1), team-records (1), team-records (2) | `KINDS`, `SETTLE_CHECKS`, `MT` (WC5-5) |
| the T-MINT unit | team-records (1), team-records (2); flags-lifecycle (1) in `S/registers.py` | `MT`, `settle_decision`; H6 first (WC5-8) |
| hub-run (2) | hub-run (1), team-records (1), flags-lifecycle (1), flags-lifecycle (2) | `GI.owed` and `release_hub`'s file; `_stale`; H2, H3, H5, FL-6; `LC`'s hunk of WC5-1 |

At the second level, hub-run (1), team-records (2) and flags-lifecycle (1) build at the same time,
apart from `G/fixstories.py`. At the third, the T-MINT unit and flags-lifecycle (2) build at the
same time, given `paths.txt`'s division in `S/registers.py`, and in `S/decisions.py` if the T-MINT
unit has a statement there. hub-run (2) comes last.

## Settled, and not listed as open

Taken as decided from the notes:
- the splits (16, 18, 22) and the T-MINT unit (17);
- release approval at a hub as hub-run's one rule, and the corrections of `hub-gates.md` going into
  its launch notes (19);
- the hunks beyond table 1.1 (20);
- the cut of `wf-release` and `release-tools` (21);
- the probe of TR-5 (23);
- the user's questions (24);
- `release-tools`' D1, the two closed hunks and `MANIFEST.toml` on the additive list (29, 30);
- D36-20's split (9);
- `P3REQ-05`, `D33-4`, `D33-6`, `D33-19`, `D36-17` and `WB-skills-control-3` (4, 5, 28);
- FJ-7 and WV-7 as hub-run's (6);
- the order in `D/newfix.py` (3, 7). The plans give team-records no hunk there (`RR` P5, `RH` P8),
  so its line in `paths.txt` is none.

The group reviews' open items (WG5-proof-3, WG5-proof-9, WG5-hub-11, WG5-hub-16) are each answered
above, or by notes 20 and 30, where they cross a group.
