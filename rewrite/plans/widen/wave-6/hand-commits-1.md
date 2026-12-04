# Unit plan: `hand-commits-1` (wave 6; package M4; the first of the two cuts of `hand-commits`)

Brief `SP/packages/M4.md` (`SP` = `rewrite/spec`); `TDC` = `SP/tables/team-delivery-checks.toml`,
rows T-NOTICE and T-GAP (edited here). `hand-commits` was cut in two at the planning close of
wave 6 (`O6` = `ORDER.md` here, section 4 and THE ORDER OF THE CUTS; its 9.1 has the map).
**This part** builds the library that lists the commits the factory did not make, its report, its
checkpoint and packet rows, the schema keys and the method section; `hand-commits.md` (`HC2`)
builds the gates' use of it, the verdict's items and the green gate's line, After
`team-delivery`. Subsections 3.1 to 3.8, decisions D1 to D10 and the hunks H1 to H9 keep one
numbering over the two files. **Base:** the top of the stack of closed units once `survey-build`
stands on it. **Against code** there: `FR` = `S/surveys`, `M` = `P/methods`,
`S/status_report.py`, `WT` = `S/worktrees.py`, `GR` = `G/gate_release.py`. **Against promises** (no code on the base): `TDA`, `TDB` =
`team-delivery-a.md`, `team-delivery.md` here; `REL`, `TC` = `../wave-4/{release,team-claims}.md`;
`FL` = `../wave-5/flags-lifecycle.md`. `RT` = `RESOLUTIONS-team.md` here, whose P1 to P7 and T5 to
T8 are part of this plan; `O6` holds over it. Paths as `../ORDER.md`. New: `HC` =
`S/handcommits.py`; `RH` = `FR/row_hand_commits.py`; `SH` = `S/status_hand.py`; `HP` =
`U/hand_commits_project.py`; tests `hl`, `hr` = `U/test_hand_commits_{list,rows}.py`, `hm` =
`T/lint/test_hand_commits_methods.py`; `hl::x` is `test_x`. `<12>`: an id's first 12 hex.

## 1. Scope

**1.1 Built by this unit.** One library, `HC`, that lists the hand commits of a range of a target
branch and says when it cannot. With it: a survey row (a report; `vsdd status`, the briefing); a
checkpoint row that makes a gate's noted refusal `blocked`, `environment`; the packet row and
the change log's function; the keys of three schemas; a section of three method files.

**1.2 Already there.** `story.js` names `u.review_items` in each review prompt, covered only on
`checked`; a blocked step of kind `spec_gap` opens `spec-gap` (`unit_outcome`). The gates list
nothing.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The gates' call of the listing (H1, H2), the verdict's items (H3), the story unit's (H4), the row of `RF.SECTIONS` (H5), the green gate's line (H9) | `hand-commits` (part 2) | No caller: the library is tested as functions (`hl`); the checkpoint row on a made record (`hr::history`) |
| The scripts' side: `story.js`, `wave.js`, `verify.js` show each item and return those not `checked` | `team-delivery` (B5, B6; `RT` P2) | `PRESENTED` is the tuple of three from the start; no verdict asks an item before part 2 |
| A hub: the joined answer, the `multi` verdict | Not designed: the user's question (`O6` 9) | The packet's one line says that no perimeter reviews the members' hand commits (`hr::packet`) |

**1.4 Ordinary use.** No shell text is read: no corpus.

| # | Row (the file that leads to it) | Must | Test |
|---|---|---|---|
| 1 | `vsdd survey <w>`, a teammate's commit on the target (`commands/survey.md`); `vsdd status`; the briefing | exit 0, `hand_commits` lists it; the count with the authors | `hr::survey`, `::status` |
| 3 | Row 1 with no remote; with no hand commit | `off`; `listed`, empty; the base's answer | `hl::paths`, `hr::survey` |
| 5 | The adversary Reads `hand.<12>.patch`; it returns `blocked`, `spec_gap` | the real hook runner allows; the real checkpoint opens `spec-gap.<unit>` | `hr::readable`, `::gap` |
| 6 | The `release` packet; the change log's function | both list the cycle's hand commits | `hr::packet`, `::changelog` |
| No | A gate's noted refusal (`refused.json`) at the run's checkpoint | the checkpoint opens `blocked.<unit>`, `environment` | `hr::history` |

Rows 2 and 4 of the unit's table (the gates, the scripts) are part 2's.

## 2. Files

**New.** Shipped: `HC` (about 18 KB), `RH` (3 KB), `SH` (3 KB); with H7 and H8 about 27 KB,
and 0.4 KB in each stamped script. Tests: `HP` (on `U/wave_project.py`, `release_project.py`:
a bare remote, a teammate's clone, a path with a space and `é`), `U/hand_commits_oracle.py`,
`hl`, `hr`, `hm`, `U/hand_commits_breaks.json`; in
`U/fixtures/schemas/{gate-result,wave-gate-data,status}/` one valid and one invalid fixture.

**Extended**, each a named hunk of `paths.txt`; nothing else in the file is touched.
- **H6 `S/status_report.py`** (additive): `Section("hand", "vsdd.state.status_hand"),`.
- **H7 `P/schemas/`**, with the spec copies, as `RT` P6: in `gate-result` and
  `wave-gate-data`, `metrics.properties` (`hand_commits`, `hand_start`, `hand_more`; in the
  second also `elsewhere`, at `team-delivery`'s word); in `status`, `hand_commits`. No
  `required` changes.
- **H8 `M/{review-story-diff,review-wave,review-system}.md`:** 3.6's section directly before
  `## Do not`; in `review-story-diff` after `flags-duties-a`'s `## Feature flags` where that
  stands (the unit that lands second syncs and keeps both). No line of the six agent lints
  changes: the files hold 28, 26 and 30 lines and gain three.

No story-path statement changes in this part; H8 changes agent files, so the real story run is
owed before it lands.

**Generated,** by `tools/build.py`: the prelude's `S_GATE`, `S_WAVE_GATE`; every stamped script.

**Spec files,** below the batch `co-spec-delivery-team`: `TDC`: T-NOTICE (D1, D2, D4, D9), T-GAP
(D8). The D33 passage of `SP/commands/survey.md`: the condition becomes "where T-NOTICE's
`runs` cell has it act ([[table:team-delivery-checks]])". `SP/schemas/` as H7.

**Not touched.** `G/`, `S/verdicts.py`, `S/story_unit.py` (part 2's); `WF/`, `S/survey.py`,
`D/`, `T/team/`, the six agent lints, `tools/check.py`, the survey schema.

## 3. Interfaces this unit provides

**3.1 `HC`.** Only `entry` raises; git's, the store's and the baseline's errors are 5.1's rows.
- `ITEM = re.compile(r"hand:[0-9a-f]{12}")`; `item(commit) -> str`; `MORE = "hand:more"`;
  `LISTED = 50`; `PRESENTED = ("story", "wave", "verify")`, the workflows whose shipped script
  shows the items once `team-delivery` has landed (`RT` P2).
- `ancestry(root, older, younger) -> str`: `yes` (exit 0), `no` (1), else `unknown`.
- `target_branch(root, config, cycle_record) -> str`: a hotfix cycle's `WT.hotfix_branch(id)`,
  else `branches.integration`.
- `listing(root, cycle, *, branch, head, before="", evidence="") -> Listing(state, error, branch,
  start, head, commits, more)`: 3.2. `before`: the wave whose range is asked, `""` for a release
  and a survey. `evidence`: the subject whose evidence folder takes each patch.
- `entry(root, commit, *, evidence="") -> dict`: `{commit, author, subject, files, patch}`;
  `author` `Name <email>`; `subject` cut at 120; `files` maps a class of `project.path_class`
  (`other` for none) to at most 20 paths; `patch` `""` without `evidence`. Raises `GitError`.
- `review_items(project, workflow, subject, head) -> tuple[list[str] | None, str]`: 3.4.
- `unit_items(root, cycle, story, head, *, write=False) -> list[str]`: the items of the
  `delivery.hand_commits` entries `head` holds (all, with `head` `""`); with `write`, each patch
  goes into the story's evidence folder (H4; `team-delivery`'s delivery). An unreadable entry is left out
  and fails the verdict (3.4).
- `refuse(root, run, workflow, subject, error)`, `refused(root, run) -> str`: 3.3.
- `noticed(root)`, `changelog(root, cycle, *, repo="")`, `packet(root, cycle, detail)`: 3.5.
- `failure_line(root, cycle, story, head) -> str`, for the green gate (H9, part 2): `""` when
  the story's closure holds no `delivery.hand_commits` entry that `head` holds; else `hand
  commits on this branch: <12> (<author>), ...`, cut at 400; a closure or an entry it cannot
  read: `hand commits: not measurable: <why>`. It never raises.

**3.2 The listing,** built by `_listing_of` on every path. A hand commit, by `TDC`'s head: a
commit of `git log --first-parent <start>..<head>` that is in no record.

| Path | `state` | `commits` | `error` |
|---|---|---|---|
| `remotes.branch_remote(root, branch).ok` false; no cycle | `off` | `()` | `""` |
| Measured | `listed` | entries, oldest first, at most `LISTED`; `more` counts the rest | `""` |
| `ancestry(start, head)` is `no` | `rewritten` | `()` | M-REWRITTEN |
| Any row of 5.1 | `unmeasured` | `()` | M-SHALLOW, or `history_unmeasured: <what>` |

**The start:** the `sha` of the highest-numbered `done` round of the last
wave, in sorted key order of the plan closure's `waves` and before `before`, whose closure is
`closed`. With none: `BL.load(root, cycle).head`; with `None` or `BaselineError` `no_record`,
the `delivery.base` among the cycle's story closures that lies under all the others; with no
story, `head`. **The records,** over every directory of `cycles.cycles_dir(root)`, each id by
`RT` P1: a story closure's `delivery.merged_sha` and each id of `delivery.landed` (`TDA` 3.2),
unless `delivery.merged_by.how` is `unreviewed`; a release closure's `release.commit` and each
`release.landed[i].commit` (`REL` 3.4; `RT` P7).

**3.3 The noted refusal** (`RT` P3). `refuse(root, run, workflow, subject, error)` writes
`evidence_dir(root, "_hand")/refused.json` (`{schema, at, run, workflow, subject, error}`, one
rename); `refused(root, run) -> str` gives the error of a record whose `run` is that run, else
`""`. `RH`'s `Row("checkpoint", "assess", "hand_history", _history)`, in a `wave` or `verify`
run for which `HC.refused(root, ctx.run_id)` is not empty and whose `ctx.assessed["decision"]`
is `None`, sets the decision `blocked.<unit>`, reason `environment`; the checkpoint answers
`blocked`, and no script changes. The gates that call `refuse` are part 2's.

**3.4 `review_items`** (for part 2's verdict): `(items | None, why)` by workflow: `story`: the
closure's `hand_commits` that `head` holds; `wave`: `listing(cycle, before=subject)` at
`head`, cycle and branch from `closure_find(project, "wave", subject)`; `verify`:
`listing(cycle)` at `head`; a workflow outside `PRESENTED`: `[]`. A listing with `more` over 0
adds the one item `MORE`. `None`: the listing is neither `listed` nor `off`, or an entry has no
commit id.

**3.5 Report, packet, change log** (each line's words: `RT` T6).
- `RH`: `ROWS` holds `Row("survey", "answer", "hand_commits", _notice)`. Never a `Stop`, and no
  network call (`RT` P4). The head is the branch's in `local` mode. In `pr` mode it is the
  tracking ref's, and only when `ctx.output["head"]` is that commit, which the `answer` step's
  fetch wrote; else (that fetch failed, was cut, or fetched another branch, as in a hotfix
  cycle: HC-7) `state` is `unreachable`: a ref this survey did not fetch is never `listed`. It
  writes `evidence_dir(root, "_hand")/noticed.json` (`{schema, at, cycle, branch, start, head,
  state, error, count, authors, commits}`) and, for `listed` alone, sets
  `ctx.output["hand_commits"]`.
- `SH`: `collect` gives `hand_commits`: `None` with no record, else the record less `commits`,
  five authors; `brief`: one `notes` line for a count over 0; `problems`: `hand_unmeasured`,
  the record's `error`, for any state but `listed` and `off`.
- `packet`, in `RH`'s `ROWS` as `Row("packet", "review", "hand_commits", HC.packet)`: `[]` unless
  `detail["_kind"]` is `release` or `detail["_unit"]` is a wave of the plan (`FL` H4). A line a
  hand commit of the cycle, or of that wave, twelve and a count; else `no hand commit`, or the
  `error`. At a hub (`hub.is_hub`, imported inside; absent: no hub) one line: no perimeter
  reviews the members' hand commits.
- `changelog`: a line for each hand commit of the cycle up to `release.approved`; unmeasured:
  one line saying so; with `repo` (a hub: `hub-deliver`'s caller), `[]`.

**3.6 Messages and the method section,** word for word in `RT` T6: M-SHALLOW
(`history_unmeasured: ...`, its remedy `git fetch --unshallow`) and M-REWRITTEN
(`history_rewritten: ...`, its remedy `git merge <start>`), built here as the listing's
`error` and run as remedies by part 2's `hg::remedies`; the section `## Commits made by hand`,
the same words in the three files.

**3.7 Changed promises.** None: every name is new. **To `team-delivery`** (`O6` 6.3; code on
its base): `unit_items`, and H7's keys, `elsewhere` among them. **To `lint-close`:** the three
sections and `hm`, which it reads as left.

## 4. Interfaces this unit needs

**At the base** (each opened). `gitrun.{git, GitError}`; `remotes.branch_remote`;
`sync_combine.changed_between`; `project.path_class`; `gate_evidence.evidence_dir`;
`store.{root_of, write_via_tmp}`; `cycles.{cycles_dir, cycle_read, closure_read, closures_list,
closure_find}`; `baseline.{load, BaselineError}`; `decisions.decisions_list`; `FR.{Row, Ctx}`,
`FR/steps.py::{checkpoint_decide, checkpoint_answer}`, `FR/outcome.py::assess`;
`status_report.Section` and its verbs; `checks.delivery_mode`; `WT.{target_of,
hotfix_branch}`; `TH/runner_helpers.py`.

**One home.** Read, never retyped: the path listing, the path classes, the remote's choice, the
evidence folder. `HC.target_branch` restates `WT.target_of`'s choice without its fetch, and the
start's last clause `GR._base_of`: `hl::ties` holds both to the real functions. New shared
names: 3.1; `hand.<12>.patch`; `metrics.hand_*`; `evidence/_hand/{noticed,refused}.json`.

**Facts about tools** (git 2.50.1, `mktemp -d`): `RT` T5.

**EARLY CUT**

| Unit (state) | Needed, by name | Fixed in | Code or name | Redo if changed |
|---|---|---|---|---|
| `survey-build` (3) | The story as a frame; rows after `answer` and `assess`; `WT.{target_of, hotfix_branch}` | `SB` = `../wave-3/survey-build.md` 3.1, 3.2, 3.5 | Code: the base | `RH`, `hl::ties` |
| `team-delivery-a` (6) | `delivery.merged_by.how` (`unreviewed`); `delivery.landed` (absent reads `[merged_sha]`); `delivery.hand_commits` (`[{commit, author}]`); ids by `RT` P1 | `TDA` 3.2 | The name: `HP` writes the keys into a closure; the cross test is part 2's | 3.2's, 3.4's readers |
| `release` (4) | `closure(C, "release")["release"]`: `commit`, `landed: [{branch, commit, pr}]`, `approved`; a row of `RF.SECTIONS` is `fn(root, cycle, *, repo="") -> list[str]` | `REL` 3.4, 3.5; `RT` P7 | The name: `HP` writes a release closure | 3.2's reader; `changelog` |
| `team-claims` (4) | `survey.schema.json`'s `hand_commits` (array) | `TC` 2 | The name: the schema at the base refuses no added key | `RH` |
| `flags-lifecycle` (5); `hub-state` (4) | `detail["_kind"]`, `detail["_unit"]`; `hub.is_hub` | `FL` 2, H4; its plan | The name: with no `_kind` the row prints nothing; `hub` imported inside, absent: no hub | `HC.packet` |
| `flags-duties-a` (6) | `## Feature flags` before this section | `O6` 1.2 | `hm` asks only that this section is last | H8 |

**The cut:** when `survey-build` has closed and stands on the stack, from the stack's top, with
the batch `co-spec-delivery-team` on it. Part 2 is cut After `team-delivery`.

**WAVE 5 AS READ:** `RT` T8, as the close corrected it (`RF.SECTIONS`' keyword is
`hub-deliver`'s hunk).

## 5. Design decisions

- **D1. `metrics.hand_commits`,** not a top-level key: `wave-gate-data` is relayed with
  `required` equal to its properties, so a 24th key breaks the canned gate answers of other
  units' harness tests; `GR`'s `needs` and `TDB`'s `elsewhere` are under `metrics` too. H7
  declares the keys. `TDC`, the page.
- **D2.** T-NOTICE acts where `branch_remote(...).ok`: an upstream, or the one remote git
  records (T-REMOTE's answer). `TDC`.
- **D3.** A perimeter covered a head when its wave is closed. A hotfix on another line
  (`no_record`) starts, like a cycle with no baseline, at the stories' base. The records span
  every cycle: a hotfix closed beside an open cycle put its merge into that cycle's range.
- **D4.** Either code is an `ok` false answer before a job starts. The gate notes it and the
  checkpoint opens `blocked`, `environment` (`RT` P3): a script cannot open a decision.
- **D6.** The survey fetches nothing and blocks nothing. `status` reads its record, never git.
- **D7.** The patch is `HC`'s own: `diffpatch.write_patch` names a file by a range's head, and
  `TDA` D7 leaves a story's patches to `unit_items`.
- **D8.** A blocked result names no commit, so the packet ties a `spec-gap` decision to a hand
  commit by its unit (`TDC`).
- **D9.** A pull request the host or a person merged is in no record until the story's next
  delivery adopts it: the survey counts it meanwhile, and no gate is reached (the story is
  pending). T-NOTICE's `unmeasured` says so; no trailer hides a commit.

D5 is part 2's.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A shallow clone; `ancestry` `unknown`; git missing or timed out | `unmeasured`: M-SHALLOW, or git's line | `hl::faults` |
| `BaselineError` but `no_record`; story bases with none under all others; `waves` no mapping; a closure of any cycle that does not load; `landed` no list; an id not of `RT` P1 | `unmeasured`, naming the file and the key | `hl::faults` |
| No remote; no cycle; no story yet | `off`; `listed`, empty | `hl::paths`, `::start` |
| More than `LISTED` commits. An author or a subject with `é`, a path with a space, a 300-character subject | 50 listed, the rest `more`. Whole; cut at 120 | `hl::many`, `::odd` |
| `RH`: anything raises; in `pr` mode the survey's `head` is `""` or another branch's; the record cannot be written | the survey's answer as the base's: the base's own answer for the key (a seed stays the seed, an absent key stays absent); the record says why | `hr::faults`, `::survey`, `hr::notice_keeps_the_base_s_answer` |
| `noticed.json` absent; not JSON. `packet`, `changelog` cannot list | `None`; `problems` `hand_unmeasured`, fix "run a survey". The `error` as their one line | `hr::status`, `::packet` |
| `refused.json` absent, not JSON, or another run's | No decision | `hr::history` |

The one broad `except` is `RH._notice`'s: it returns nothing and writes the reason into the record.

**5.2 Kill points and shared state.** Each patch is written by rename. `noticed.json` and
`refused.json` are one rename each; a noted refusal is read by its own run's checkpoint alone.
The status only reads.

**5.3 Destructive actions.** None: nothing is deleted, no ref moves; only `hand.<12>.patch`
and the two records, the unit's own names, are overwritten.

**5.4 Text the unit reads but does not control.** Closed.
1. **The records** (a grant: a recorded commit is not reviewed). Grammar: `merged_sha`,
   `release.commit`, the ids of `landed` and each `commit`: `RT` P1; anything else is
   `unmeasured`. `hl::differential`: `U/hand_commits_oracle.py` notes, as it makes each commit
   of 40 seeded histories (`RT` T7), whether a record holds it; `listing` must name exactly
   the others.
2. **git's output:** NUL between commits, a line a field; another shape is `unmeasured`. A
   reviewer's `coverage` and `detail`'s `_kind`, `_unit`: by equality. Outside: nothing known.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `d33-fix-2-C2-2` | Spec text: the passage of `commands/survey.md` here; the two gate pages in part 2 | In this unit's outcome file: "Built here: the survey's passage"; `fixed` by `hand-commits` |
| `D33-23` (held by `hand-commits`) | 6 team use on or off: `hl::team_off`; the listing, the patch's writer and the two codes as functions | "Built here: the library" |
| `D33-17`, `D33-34` (`team-delivery`'s); `D33-27` part 5 (`release`'s); `D33-5` (`team-claims`') | The readers of `hand_commits` and `landed` (`hl::examples`); T-NOTICE with no network call, the survey key (`hr::survey`); the release's records as `HP` writes them | this unit's outcome file: built |

Written here: **HC-5** (G7, `commands/release.md`, Team use): "The change log gets one line
for each hand commit of the cycle."; `REL` 3.4 says what `landed[i].commit` holds. **HC-6** (G7,
W12): the hub. **HC-7** (S3): `FR/steps.py::_head` reads no cycle, so in a hotfix cycle in
`pr` mode the survey reports the target `unreachable`; it should read `WT.target_of`. HC-1 to
HC-4 are not written: they are built (`O6` 9).

## 7. Tests

A refusal test first shows the input accepted. By hand, each example a case of its test
(`RT` T7): what is a hand commit, from `TDC`'s head and T-NOTICE (`hl::examples`); the start
(`hl::start`).

| Test | Proves | Break |
|---|---|---|
| `hl::paths`, `::examples`, `::start`, `::ties`, `::team_off` | 3.2's table and keys; the examples; the ties; `team.enabled` unread | Drop `--first-parent`; count `unreviewed` as recorded; start at an open wave |
| `hl::faults`, `::many`, `::odd`, `::differential` | 5.1; 5.4 (1) | Read exit 128 as `no`; accept a short id |
| `hl::items`, `::failure_line`, `::patch` | `unit_items` with and without `write`, an entry `head` does not hold left out; `review_items` for each workflow of `PRESENTED` and one outside; `failure_line`: none, one, three authors, cut at 400, a closure that does not load; the patch's bytes | Accept an entry with no `commit`; name a commit the head lacks |
| `hr::survey`, `::faults`, `::status`, `::packet`, `::changelog`, `::history` | Rows 1, 6; no remote call (a git wrapper counts); `unreachable` for a head not fetched; the hub's line (it skips until `vsdd.hub` imports); 5.1; a made `refused.json` through the real checkpoint | Fetch; list an old ref as `listed`; raise from the row; open on another run's record |
| `hr::readable`, `::gap`; `hm` | Row 5; 3.6's words in the three files, the section last before `## Do not` | Cut the section from one |

`U/hand_commits_breaks.json`, run by `rewrite/tools/run_breaks.py`: first the breaks above, one
at least for `HC`, `RH`, `SH`, H7 and H8. The environment is the template's; 1.4's rows go
through `bin/vsdd`, the hook runner and the real checkpoint; no test rests on the temporary
folder's place or pins a table another unit adds to.

## 8. Order of work, and what the builder returns

(1) H7, `tools/build.py`, the fixtures; (2) `HC`, `HP`, the oracle: `hl`; (3) `RH`, `SH`, H6:
`hr`; (4) H8, `hm`; the spec files; the breaks table. Measured on: the new test files,
`U/test_status_report.py`, `U/test_status_cmd.py`, `U/test_doctor_table.py`,
`U/test_survey_plan_*.py`, `U/test_survey_build_*.py`, the unit set of `O6` 1, `tests/lint`.
Return: the template's seven items; `HC`'s names as built, for the launches of `team-delivery`
and part 2; by name, each test of another unit that refuses the kind `spec_gap` in a
reviewer's method.

**Open questions.** For the user: hand commits at a hub (HC-6; `O6` 9): built at the default,
the packet's line.
