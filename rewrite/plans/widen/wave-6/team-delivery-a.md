# Unit plan: `team-delivery-a` (wave 6; package M4; the first of the two cuts of `team-delivery`)

Brief `SP/packages/M4.md` (`SP` = `rewrite/spec`); `TDC` = `SP/tables/team-delivery-checks.toml`.
`team-delivery` was cut in two at the planning close of wave 6 (`O6` = `ORDER.md` here, section 4
and THE ORDER OF THE CUTS; its 9.1 has the map). **This part** builds the
delivery on a team; `team-delivery.md` (`TDB`) builds the survey's step, the wave, the `hand:`
items and the release, on this part's tree. Subsections 3.1 to 3.7, decisions D1 to D9 and the
statements A1 to A5, B1 to B7 keep one numbering over the two files. **Base:** `hub-deliver`'s
built tree: on it the `home=` statements of `D/` and `S/claims.py` are **code**, read there; the
plan was written against `df1669a3` (`D/`, `S/{commits,sync}.py`, `SJ`, the `gh` double) and
against the promises of `TC` = `../wave-4/team-claims.md`, `HD` = `../wave-5/hub-deliver.md` (with
`../wave-5/RESOLUTIONS-hub.md`, T1) and `FL` = `../wave-5/flags-lifecycle.md`. `HC1` =
`hand-commits-1.md` here. `RT` = `RESOLUTIONS-team.md` here: its P1, P4, P6 and T2 to T4 are part of
this plan, and `O6` holds over it. Paths as `../ORDER.md`; `PR`, `DV`, `BR`, `AD`, `TM` =
`D/{pr,deliver,branch,adopt,team}.py`; `HC` = `S/handcommits.py`; `SJ` = `WF/story.js`. Of a
story branch: `P` the closure's `delivery.pushed`, `L` the local head, `R` the remote head; "X
holds Y": `commits.contains(git, root, Y, X)`. Tests: `dl`, `br` =
`U/test_team_delivery_{deliver,branch}.py`; `tw` = `TW/team_delivery.test.mjs`; `dl:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** T-DELIVERY: the refusals of a delivery on a team; who merged and what
landed; `queued`; a pull request merged at the host or outside the tool. T-BRANCH's table as one
function, `BR.bring_in`, used where a push is judged; the writer of `delivery.hand_commits`;
`queued` in `SJ`. With `BR`: the remote budget's reader `left`, `asked`, `remote.heads` and
`remote.fetch_many`, which part B's survey rows call; `TM.lost`, which its checkpoint rows call.
The tests hold T-NEVER for every bring-in.

**1.2 Already there** (base). `PR`: the push table, the lease, no rebase while the closure
holds `hand_commits`, `remote._judged`, adoption at the pushed head.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| T-BRANCH's step in the survey, adoption's rule `here`, TC-2, T-WAVE, `hand_items` in the answer and the `hand:` items in the scripts, REL-5 | `team-delivery` (part B), on this part's tree | `bring_in` is reached from a delivery's push alone; no answer holds `hand_items` (`dl:path_table`) |
| T-NOTICE, T-GAP, what the verdict asks of T-ITEMS, a hand commit's patch, the survey's `hand_commits` | `hand-commits-1`, `hand-commits` | The closure holds the ids and no item is asked (`br:ff`) |
| A host merge that lands several commits | `close-out`: TD-1, a limit in T-DELIVERY's `unmeasured` | `unreviewed` (`dl:outside`) |

**1.4 Ordinary use.** No shell text is read: no corpus; no command is registered. Through
`P/bin/vsdd`, a real job and the `gh` double, on clones A and B and a pusher C of one bare
repository; `tw` through the harness. In brackets: `proof-team.md`'s scenario.

| # | Must work | Test |
|---|---|---|
| 1 | `merged_by`, `landed`: team off, no clone (38); team on (32); `merge.S` once approved | `dl:own`, `:team`, `:approved` |
| 2 | The host merges later: `queued`; the run `partial`, no decision; then `merged`, `host` (37) | `dl:queued`, `tw:queued` |
| 3 | Merged outside: `outside` at the reviewed head or with the covered patch, else `unreviewed` (37) | `dl:outside` |
| 4 | C's push to A's story branch, met at A's next push: brought in under its id, forward or by a merge (35, 38) | `br:ff`, `:merge`, `dl:arrived` |
| 5 | A's unpushed rebase records nothing; C's push before A's lease push: refused, put back, C's commit in, A's once (36, 44) | `br:own_rebase`, `:put_back`, `dl:arrived` |
| 6 | A lost answer: `pushed` recorded, no hand commit; a first push with its fetch lost: judged at the next push (44) | `br:lost`, `dl:first_push` |
| 13 | Refused, first accepted: on a team `local` mode, `ci = "none"`, a claim not held, a sync not `synced`; 3.3's blocks; a merge the target lacks | `dl:refused`, `br:blocked` |

Rows 7 to 12 and 14 to 16 of the unit's table are part B's.

## 2. Files

**New** (shipped: `BR`, `AD`, `TM`, most of the unit's 38 KB; the builder returns the bytes; the
largest files touched: `SJ` 150 KB, `PR` 52 KB). `BR`, `AD`, `TM`; `dl`, `br`, `tw`;
`U/team_delivery_breaks.json`; a valid fixture for each schema edited. Part B extends `dl`, `tw`
and the breaks table.

**Story-path statements that change.** Each is held, unedited, by `U/test_story_ready.py` and
the test named, passing at the base (`tu`, `tf` = `U/test_delivery_pr_{update,flow}.py`). A1 to
A5 are written onto `hub-deliver`'s statements as the base holds them and pass `home`. All else
is added.

| # | File: statement | Becomes | Held by |
|---|---|---|---|
| A1 | `PR._pushed`: the `return` of `if row == "none":` | `BR.unmoved(...)` | `tu::test_push_table` |
| A2 | `PR._push_answer`: the body of `if state == remote.ARRIVED:` | `BR.arrived(...)` | `tu::test_update_push_states` |
| A3 | `PR._opened`: `if first.head == head:`, the P16 `return` | every merged one to `_adopted` | `tf::test_path_table` |
| A4 | `PR._adopted`: its last `return` | `AD.landed(...)` | the same |
| A5 | `PR._waited_and_merged`: P19b's `else:`; the last `return` | `checks.queued(...)`, recorded; `extra=AD.by_tool(...)` | `tf::test_kill_points`, `::test_lock_span` |

**Added.** `DV._after_run`, after the configuration is loaded: `refusal = TM.refusal(ctx, root,
story, run, config)`, answered through `_remembered`. `DV._merged_answer`, `merged_answer`,
`_remember_merged`, `PR._merged_answer_of`: the keyword `extra=None`; `mutate` ends
`delivery.update(extra or {})`. `D/checks.py`: `RT` T2's texts; those of P13b, P16 and P19b go.
`D/remote.py`: `fetch(..., *, timeout=60)`, `heads`, `fetch_many`, `upstream_of`.
`D/governed.py`: `approved_by(root, story, cycle, patch_id) -> str`, `merge.<story>` or `""`.
`SJ`, under the `awaiting_merge` line: `if (d.state === 'queued') return end('partial',
queued(d))`. `P/schemas`, with `SP/schemas`, as `RT` P6: `delivery-data` (`state` gains
`queued`; `hand_items` is part B's), `closure-record` (3.2's keys, `pushed`, `release.page`, all
optional, in this one edit).

**Landed tests that change:** `tf::test_host_queues` (`queued`, then `merged`);
`tu::{test_arrived_refuses, test_arrived_push_state_answers_p13b}` (`conflict`).

**Generated,** by `tools/build.py`: the prelude's tables, every stamped script and toy,
`H/workflow-scripts.toml`.

**Spec files,** by sentence, below the batch `co-spec-delivery-team`: `TDC`, the rows T-DELIVERY
(D5, D6, TD-1) and T-BRANCH (the table; D2, D7; its last sentence, `RT` T2); the delivery's
passages of `SP/topics/team-delivery.md`; `SP/packaging/proof-team.md` (44); the Team use
passages of `SP/commands/story-deliver.md`, `SP/records/closure.md` (after `wf-release`'s bullet
and `team-handoff`'s sentence) and, for `queued`, `SP/workflows/story.md`. Part B edits the other
rows and passages.

**Not touched.** `D/{local,newfix,dependencies}.py`; `PR.body`; `S/`; `G/`; `WF/wave.js`;
`T/team/`; the prelude. **Test support.** `U/delivery_pr_fixtures.py`, `doubles/gh/control.py`,
`U/_team_sync.py` (base); `TC`'s `U/_team_claims.py`; `U/hub_run_project.py` (`dl:hub`).

## 3. Interfaces this unit provides

**3.1 `vsdd story deliver`.** `deliver.EMPTY`'s keys and `run` on every path, built as today.

| Path | `ok`, exit | `state` | Says |
|---|---|---|---|
| Team on: the sync not `synced`; `local` mode or `ci = "none"`; `state_of` not `here` | false, 1 | `refused` | M-SYNC; M-MODE; M-CLAIM |
| The host accepted the merge and has not made it | true, 0 | `queued` | `pr`, `reviewed_sha`, `detail` |
| The pull request is merged at `M`, in the fetched target (D5) | true, 0 | `merged` | `merged_sha` `M`; `detail` when `unreviewed` |
| `M` is not in the fetched target; the fetch fails | false, 1 | `refused` | M-LANDED; P20 |
| A push `arrived`, or `R` moved under a pushed head: brought in | true, 0 | `conflict` | `reviewed_sha`, `changed_files`, `detail` |
| The same, blocked (3.3) | false, 1 | `refused` | M-BLOCKED |

`hand_items` is no key of the answer in this part: part B adds it to every answer (its 3.1).

**3.2 The closure's keys** (new shared names; written in `pr` mode, by `closure_update`).
- `delivery.merged_by`: `{person, clone, how}`. `how`: `gates`; `merge.<story>`, the approved
  decision; `host` (the stored state was `queued`); `outside`; `unreviewed`. `person`: the
  `identity` line of `preflight.run(root, config, network=False)`; `clone`: the clone record's
  `id`; each `""` where there is none, and both unless the tool merged.
- `delivery.landed`: the commit ids (40 or 64 lowercase hex: `RT` P1) the delivery put on the
  target's first-parent line: `[merged_sha]`; `[]` when `unreviewed`.
- `delivery.hand_commits`: `[{commit, author}]`, `author` `Name <email>`, in the order
  brought in, each id once, never cut.
- Absent keys read as the tool's merge and `[merged_sha]`; a reader leaves out `unreviewed`.

**3.3 `BR`.** `bring_in(root, cycle, story, *, remote, fetched, target, home=None) ->
Arrival(state, commits, detail, head)`: never raises; `fetched` is `R`, `""` when the branch is
not on the remote. One loop over this table, first match; "arrived": `git rev-list R --not P L`.

| # | When | `state`; what it does |
|---|---|---|
| 1, 2 | No `R` | `P` empty or held (`git cat-file -e`): `nothing`; else `unheld`: blocked |
| 3 | No local branch, or `P` holds `L` and is not `L` | the branch is made at `P` (`git branch`, no upstream) or moved forward to it; then the rows below |
| 4 | Nothing arrived, `R` is `P` | `same` |
| 5 | Nothing arrived; `R` is `L`, or `R` holds `P` and `L` holds `R` | `recorded`: `pushed` becomes `R` |
| 6 | Nothing arrived, else | `replaced`: blocked |
| 7 | Arrived, `R` holds `L` | `brought_in`: recorded, `merge --ff-only R`, `pushed` `R` |
| 8 | Arrived, `R` and `L` hold `P` | the same by `git merge --no-ff -m "<story>: bring in <n> commits" R`; refused by git: aborted, `diverged`, blocked |
| 9 | Arrived, `R` holds `P`, `L` does not | 5.3's proof, `reset --hard P`, row 7: `put_back`; no proof: `drop`, blocked |
| 10 | Arrived, `R` holds neither | `replaced`: blocked |
| 11 | `contains` raises | `unmeasured`: blocked |

`arrived(ctx, root, story, run, branch, remote_name, head, pushed, log=None)` and `unmoved`,
the same after one `remote.fetch` (`R` is `L`: `(ACCEPTED, head)`), call it and answer 3.1's
rows through `deliver.record`. `REMOTE_BUDGET = 20.0`; `left(ctx) -> float`: what is left of
a deadline kept in the attribute `ctx.remote_deadline`, never in `ctx.measured` (`RT` P4).
`asked(root, closure, branch) -> bool`: T-BRANCH's `runs` cell. `remote.heads(root, remote,
branches, *, timeout) -> dict[str, str]`: one `ls-remote`, `""` for no line;
`remote.fetch_many(root, remote, branches, *, timeout)`; both raise `RemoteError`.

**3.5 `TM`, `AD`.** `TM.refusal(ctx, root, story, run, config) -> dict | None`: `None` unless
`claims.team_on(root)`; then `sync.sync(root, "deliver", run=run)`, the mode, the claim.
`TM.lost(root, cycle, story) -> bool`: team on and `state_of` not `here`. `claims` is imported
inside both. `AD.landed(ctx, root, story, run, cycle, target, tree, head, pull) -> dict` (D5);
`AD.by_tool(root, story, cycle, patch_id, new) -> dict`: `{merged_by, landed}`.

**3.6 The script.** `SJ`: a delivery that answers `queued` ends the run `partial`, no decision
opened: "Story <id>'s pull request merges by itself at the host: <pr>. Run the story again to
adopt the merge." The next run's delivery adopts the merge: `merged`, `merged_by.how` `host`.
**To `proof-drivers`** (`O6` 6.1): after such a run `vsdd status --json` holds no open decision
of the story and a `next` of kind `workflow`; `tw:queued` holds the script's end, and that
unit's `dr::loop_examples` the driver's next act, `drive` typed again.

**3.7 Messages:** M-SYNC, M-MODE, M-CLAIM, M-LANDED, M-BLOCKED and a bring-in's last sentence:
`RT` T2; `dl:remedies`, `br:remedies` run each as the refused caller (`config set` on a pty).

**Changed promises** (callers by `grep`): `story deliver` may answer `queued` (`SJ`); the
closure's `delivery` gains 3.2's keys.

**To `hand-commits-1`** (`O6` 6.1; it is cut without this code): 3.2, word for word, with `RT` P1.

## 4. Interfaces this unit needs

**At the base** (opened): `cycles.{closure_update, closure_find}`; `admission.record_base`;
`gate_evidence.patch_id`; `checks.review_state_pr`; `commits.{contains, remote_head}`;
`worktrees.branch_name`; `preflight.run`; `clone.clone_read`; `sync.{sync, remedy}`;
`host.{find, read, merge}`; `deliver.{record, merged_answer}`.

**EARLY CUT.**

| Unit (state) | Needed, by name | Fixed in; at the base | Code or name | Redo if changed |
|---|---|---|---|---|
| `hub-deliver`, on `flags-lifecycle` (5) | Its statements of `D/{deliver,pr,remote,governed,checks}.py`; `home=None`, `deliver.home_of(root, story) -> Site`; `hub.unit_site(root, "story", story).git` | `HD` 2, 3.1; T1 of `../wave-5/RESOLUTIONS-hub.md`; `FL` H2 in `PR.body` | Code: this part's base. `BR`, `AD` take `home` (`dl:hub`) | A1 to A5 |
| `team-claims` (4), under `team-records` and `team-handoff`'s hunk of `S/claims.py` (5) | `claims.{team_on(root), state_of(root, cycle, story), read(root, cycle, scope)}`; `U/_team_claims.py` | `TC` 3.1, 3.3 | Code, on the base (`hub-deliver`'s tree holds `team-records`') | `TM` |
| `hand-commits-1` (6) | Nothing in code: `HC.unit_items` is part B's call | `HC1` 3.1 | - | - |

**The cut:** when the builder of `hub-deliver` is done, from its built tree, which holds the
batches `co-state` (`D/local.py`) and `co-spec-delivery-team` (`TDC`, `story-deliver.md`).
`team-handoff` is not needed here: the code that makes a branch at `P` (3.3, row 3) is tested on
a closure written by the test; the real `vsdd claim release` is part B's `sv:taken`.

**One home.** Read, not retyped: the patch id, `contains`, the trailer test, the identity
line, `sync.remedy`. `remote.heads` is tied to `commits.remote_head` by `br:listing`.

**Facts about tools.** `SP/topics/team-git-facts.md`: 12, 13, 17 (`git cherry <P> <L> <merge
base of L and the target>` marks a rebased copy `-`), 19, 21. F1 (`git patch-id` of what a
host lands) and F2 (one `ls-remote`, one `fetch` of several refs): `RT` T3.

**WAVE 5 AS READ:** `RT` T4, as the close corrected it: the `home=` statements are
`hub-deliver`'s; `hand_off` and `vsdd claim release` are `team-handoff`'s (its 3.1, 3.2).

## 5. Design decisions

- **D1.** Commits that arrive during a delivery answer `conflict`: the repair measures green,
  the test-writer takes a changed frozen test; part B has the scoped loop review them.
- **D2.** T-BRANCH's step of `story deliver` is the judgement of its push (A1, A2).
- **D5.** A merged pull request is the story's by its branch and trailer (`host.find`, P14).
  It is adopted when its head is the reviewed head, as the tool's own merge trusts
  `--match-head-commit`, or when `patch_id(root, M^1, M)` is the `covered` verdict's
  (`review_state_pr`); else `unreviewed`: by F1 also for several landed commits and a target
  moved inside a hunk's context, the safe side. A branch holding commits that did not land
  is kept, as `_cleanup` keeps one that moved.
- **D6.** The delivery asks the host again, not the survey ("the next delivery" in
  T-DELIVERY). `stuck` is unchanged: runs ending `queued` reach a person there.
- **D7.** A story hand commit stays on the branch under its id: its patch is written by the
  one writer, `HC.unit_items` (`hand-commits-1`), which part B calls; T-BRANCH's "writes the
  patch of each" goes.

D3, D4, D8 and D9 are part B's.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| `remote.heads`: the listing fails, times out, prints a line that is no `<id>\t<ref>` | `RemoteError`, never an empty listing | `br:listing` |
| `contains` raises; `git cherry` prints another line | `unmeasured`; `drop` | `br:blocked` |
| The closure corrupt, busy, or over its cap with the commits | Blocked before any git write, the store's line | `br:store` |
| `claims` unreadable, `factory.toml` invalid at `TM` | `refused`, its text | `dl:refused` |
| A branch with `é`, an author with a tab | Read with `-z`, shown only | `br:names` |
| No covered verdict | `unreviewed` | `dl:outside` |

No broad `except` but in `bring_in` (`unmeasured`, the fault in `detail`) and `TM.lost` (true).

**5.2 Kill points and shared state.** `bring_in` writes in this order: `hand_commits`; for a
put-back `record_base(<rebased.base>)`, the reset, `rebased` removed; the merge; `pushed`.
After a kill the table reads the state again: the commits are recorded once, a reset made
leaves `L` at `P` (row 7), a merge made leaves nothing arrived (row 5). The closure has one
writer, `closure_update`; the worktree is under the run's lock or the delivery's job.

**5.3 Destructive actions.** `reset --hard P` in the story worktree: the worktree clean,
`rebased.from` is `P`, `rebased.to` is `L` or in it, fact 17's `git cherry` marks every commit
`-` (`br:proofs`). No forced push is added.

**5.4 Text the unit reads but does not control.** All closed. `ls-remote` lines (`<40 or 64
hex>\t<a ref asked for>`): an early bring-in, measured at the push (`remote._judged`,
`dl:arrived`). `git cherry`: `- <id>`, `+ <id>`. A merged pull request, a grant: the host
module's tables, the trailer line, D5; second checker `dl:spec_reader`, from T-DELIVERY's
sentences, over generated cases.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `d33-fix-2-C2-4` | T-BRANCH's last sentence (`RT` T2); 44 (`dl:first_push`) | `fixed` |
| `WB-delivery-pr-3` | D5 (`dl:outside`, `:spec_reader`) | `fixed` |
| `D33-17` (held by `team-delivery`) | 1 the refusals (`dl:refused`); 2 `merged_by`, `landed` (`dl:own`); 3 `hand_commits` (`br:ff`); 4 `queued` (`dl:queued`, `tw:queued`); of 5, T-BRANCH's table (`br`) | In this unit's outcome file: "Built here: 1 to 4, and the table of 5" |

Written here: TD-1 (M4's open list): a host merge that lands several commits is `unreviewed`.

## 7. Tests

By hand, each example a case of its test: T-BRANCH's table (`br:table`) and T-DELIVERY's
adoption (`dl:outside`), `RT` T3.

| Test | Proves | Break |
|---|---|---|
| `dl:own`, `:team`, `:approved`, `:queued`, `:path_table`, `tw:queued` | Rows 1, 2; 3.1 by key, type and exit on every path, against the schema | Drop `extra`; answer `refused`; drop `SJ`'s branch |
| `dl:outside`, `:spec_reader`, `:landed`, `:arrived`, `:first_push`, `:refused`, `:remedies`, `:hub` | Rows 3, 5, 6, 13, each cause first absent; D5; 3.7; a bring-in in a hub's member | Adopt any merged one; refuse arrivals; skip the claim |
| `br:table`, `:ff`, `:merge`, `:own_rebase`, `:put_back`, `:lost` | 3.3 on real clones; each hand commit's id stays on the branch (T-NEVER), once with a fetch between the two pushes | Merge into the rebased branch; record the holder's commits |
| `br:blocked`, `:proofs`, `:store`, `:kill`, `:listing`, `:names`, `:remedies`, `:budget` | The blocks; 5.1 to 5.3, a kill after each write, then the next run; fact 19's decoy; `left` on a plain object: the deadline is set once and never in `measured` | Reset without `cherry`; `pushed` before the merge; a new deadline each call |

The breaks are data: `U/team_delivery_breaks.json`, first the last column, one at least for
each of A1 to A5 and each new module. The environment: the template's and `../wave-3/ORDER.md`
6.4; one project at `pro j é/`; waits end at 20 s; no count or listing is pinned; children run
with `-B`; no path depends on `tmp_path`'s place.

## 8. Order of work, and what the builder returns

(1) The schemas, `tools/build.py`; (2) `BR`, `remote`: `br`; (3) `AD`, `TM`, `checks`, A1 to
A5, the three landed tests: `dl`; (4) `SJ`, `tw:queued`; (5) the spec files, `spec_lint.py`; the
breaks table. Once, through the queue: this unit's files, section 2's held tests
(`tu`, `tf`, `U/test_story_ready.py`), the unit set of `O6` 1, `node --test` over `tw`,
`TW/story*.test.mjs` and every other `TW/*.test.mjs` of the base that runs `story.js`;
`delivery-pr`'s and `hub-deliver`'s tables of breaks. The real story run is owed before the
part lands. Return: the template's seven items; each hunk; the bytes; `BR`'s and `TM`'s names
as built, for part B's launch.

**Open questions.** For the user, nothing waits; D6's last sentence is a judgement a person
may overrule. The probe of REL-5 is part B's.
