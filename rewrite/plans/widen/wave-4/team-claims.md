# Unit plan: `team-claims` (wave 4; package M2)

Brief `SP/packages/M2.md` (`SP` = `rewrite/spec`) and the six files it implements. Base: trunk
`5f43473b`. **Planned against code** there and at the stack's top (`plan-base`, `5e0cf9a3`):
`gate-plan`, `team-core`, `status`, `survey-plan`, `gate-guard`, `delivery-governed`, `prelude`.
**Against promises,** on neither, corrected at the cut: `TS`, `SB`, `SU` = section 3 of
`../wave-3/{team-sync,survey-build,survey-upkeep}.md`; `../wave-3/ORDER.md` 6, 9.6; `RS` =
`RESOLUTIONS-state.md`, section 2 (normative). Paths as `../ORDER.md`; `FR` = `S/surveys`; `F`
the state branch. Tests: `s`, `p`, `sv`, `b`, `r`, `h`,
`t`, `rp` = `U/test_team_claims_{store,publish,survey,batch,release,hold,take,report}.py`; `g` =
`TH/test_team_claims_callers.py`; `tb` = `TW/team_claims_batch.test.mjs`; `s:x` is `test_x`.

## 1. Scope

**1.1 Built by this unit.** The work-claim record, schema and flush row; the scope table as code;
one function that takes or changes claims by a push (T-PUBLISH); claims in every survey, in
`admit` and `feature route`; the batch a run will start; `elsewhere`; T-RELEASE; T-HOLD;
T-SWITCH; the `open` claims; `claim_not_held`; `vsdd claim take`; the claim lines of `status`.

**1.2 Already there.** `sync.claims_built()` (`TS` D5), true once `S/claims.py` exists;
`config.CLOSE_RESERVE`; `RULES["none"]` (`SU`).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `vsdd claim release`, T-HANDOFF, T-MINT, T-SETTLE; the checkpoint's `sync`, `not_pushed`, `uncommitted` | `team-records` (5) | `vsdd claim release x` exits 2 (`g:release`); M-HELD names two ways on (TC-1) |
| T-BRANCH, T-DELIVERY, `gate wave`'s `pending`; `hand_commits`' writer | `team-delivery`, `hand-commits` (6) | `here` decides as `none` (`sv:adopt`); a checkpoint meeting `claim_not_held` ends `ok` false, the lock released (`h:lost`); the key is absent |
| A hub with team use | Not designed (T-SWITCH) | Refused (`h:refusals`, `sv:hub`) |

**1.4 Ordinary use.** No shell text is read: no corpus. Through `P/bin/vsdd` on clones A and B of
one bare repository, each survey with a caller marker.

| # | Must work | Test |
|---|---|---|
| 1 | A: `survey story --subject S-1`: the claim is on the remote; B sees it after `vsdd sync` | `sv:story` |
| 2 | A: `survey wave`, five stories, limits fitting two: `cycle`, two story claims, `limits.stories_per_run` 2; B takes a free one; one B holds is in `elsewhere` | `sv:wave`, `sv:elsewhere` |
| 3 | `checkpoint wave`: `cycle` gone, a begun story's claim kept, an unbegun one's gone; the survey again enters with the new run | `r:checkpoint`, `sv:reenter` |
| 4 | `gate plan --story`, `story new-fix`: the story; `feature route` (standard): `spec` | `sv:admit`, `sv:route` |
| 5 | A person on B: `vsdd claim take story.S-1 -- Ada is away`; A's next sync lists it lost | `t:take`, `h:lost` |
| 6 | `[team] enabled = true`, `vsdd status --fix`: a begun story claimed in the push that turns team use on; a clone that joins; a dead run; a cycle opened | `h:switch`, `h:join`, `r:dead_run`, `r:open` |
| 7 | `vsdd status`, `--json`, the briefing; team use off: `SB`'s `st::same_as_base` | `rp:*`, `sv:off` |
| 8 | Refused, first accepted: a survey whose scope B holds or whose claim is not `held`; `claim take` by an agent, without a terminal, of a free, own or changed claim; a write to a unit not held; T-SWITCH's refusals | `sv:refused`, `sv:not_held`, `g:take`, `t:paths`, `s:guard`, `h:refusals` |

## 2. Files

**New** (about 62 KB shipped, as `commits.py` and `locks.py` together; 0.25 KB in each stamped
script). `S/{claims,claims_sync,cmd_claim,status_claims}.py`,
`FR/row_team_claims.py`, `P/schemas/work-claim.schema.json` (the spec's file). Tests:
`U/_team_claims.py`, the eight `U/` files, `g`, `tb`, `U/fixtures/team_claims/batch.json`, schema
fixtures for `work-claim` and the two edited schemas;
`X/test_{origin_refusals,origin_report}__team_claims.py`.

**Extended: story-path code.** One statement changes (in 6); the rest is added. Each is held,
unedited, by the test named, passing at the base.

1. `S/store.py::write_via_tmp`: after `path = Path(path)`, `_claim_guard(path)` (new; it calls
   `claims.guard`). `U/test_state_store.py`.
2. `S/runs.py::run_require`: before `return record`, `_bind_claims(project, record)` (new; it
   never raises). `U/test_state_runs.py`.
3. `S/admission.py::admit`: after the `not_holder` check, `claims.admit_claim(root, cycle, story,
   run)`. `U/test_admission.py`.
4. `S/commits.py::record_kinds`: the row `work-claim` (`/claims/`, `.json`; its schema;
   `CLAIM_CAP`). `U/test_state_commits.py`.
5. `S/cycles.py`: `@_claimed_opening` above `def cycle_open` (3.4). `U/test_cycles_open.py`.
6. `FR/units.py::admit_units` (`SB`'s; `SU`'s call): before the adoption call, `state =
   claims.state_of(root, cycle, story)`; `elsewhere`: `continue`; `free`: `story_unit.build`'s
   unit is listed, nothing admitted; `SU`'s literal `"none"` becomes `state`. `SB`'s
   `un::readmit`.
7. `S/adoption.py::RULES` (`SU`'s): `here`, the tuple of `none` itself; `elsewhere`, one rule,
   always `none`. `SU`'s `ad::claims` takes a key that is none of the three.

**Extended: other.** `G/feature_route.py::_measure`, before the comment "5.2's order": `if route ==
"standard"`, `claims.take` of `spec`; not `ok` raises `PL.PlanRefused("claim_held", M-HELD)`.
`R/gate_guard.py`: `"claim take"` ends `HUMAN_ONLY`. `V/policy/walls.toml`: `"claim release"`
ends `[callers].author` (and `expected["author"]` of `U/test_policy.py`). `S/status_report.py`:
`Section("claims", "vsdd.state.status_claims")`. `S/sync.py` (`TS`'s): four rows, a named hunk.
`P/schemas/`, all optional, this unit their one editor in the wave: `survey`: `elsewhere`,
`hand_commits` (arrays); `checkpoint-result`: `sync` (object), `not_pushed`, `uncommitted`
(arrays). `status`'s three go to `origin-report`, that file's one editor (`RS` P6). `TS`'s
`sv:claims` patches `sync.claims_built` for its M-CLAIMS half (`RS` 3).

**Generated,** by `tools/build.py`: the prelude's tables block, every stamped script and toy.

**Spec files.** `tables/work-claim-checks.toml`: D4, D5, D6. `tables/work-claim-scopes.toml`,
`topics/team-claims.md`: D2. `records/work-claim.md`: `local/claims.json`, the flush row.
`commands/claim-take.md`: 3.5. By findings: `SP/schemas/{survey,checkpoint-result}` and its own
sentences of `commands/{survey,checkpoint,status}.md` (`D33-5`); `tables/callers.toml` (`D33-4`);
`topics/{briefing,status-report}.md` (`D33-19`, and `origin-report`'s ORP-1).

**Not touched.** `S/{survey,clone,sync_combine,sync_push}.py` but for N1; `C/dispatch.py`; `D/`;
the wave's fence; the builders of `U/`.

**Test support.** `U/_team_claims.py`, on `TS`'s `U/_team_sync.py::pair` and `SB`'s
`survey_build_project`: `stories(pair, n)`; `caller(root)`, the one maker of a marker
(`survey_plan_project.caller_key`: `RS` P5); `person(root, *args)`,
`bin/vsdd` under a pty. Claims are made by the real `claims.take`.

## 3. Interfaces this unit provides

**3.1 `S/claims.py`** (`__all__` empty). `CLAIM_CAP = 1000`; `SCOPES`, the rows of
`SP/tables/work-claim-scopes.toml` as `Scope` objects; `BATCH_WORKFLOWS`, the story row's
workflows but `story`; `rel(scope, cycle)`; `is_claim(path)`; `parse_scope(text)`, else
`ClaimError("bad_scope")`. `read(root, cycle, scope)` never raises: `None` when absent; a
file that does not parse, fails the schema or the cap, or is misnamed is `{scope, cycle, holder:
{}, unreadable: <why>}`: held by somebody else. `claims_all(root)`; `team_on(root)`;
`state_of(root, cycle, story)`: `none` (team use off), `here`, `elsewhere`, `free`;
`covering(rel)`, the scopes that cover a path, `kind` `paths` or `new`; `guard(path)`,
`bind(root, run)` (D4); `admit_claim(root, cycle, story, run)`: a `take` unless `none` or
`here`; not `ok` raises `AdmissionError("claim_held", M-HELD)`.

**3.2 `claims.take(root, wants, *, run, workflow, subject="", optional=(), expect=None,
taken_from=None) -> dict`.** `wants` and `optional` hold `(scope, cycle)` pairs. Never raises;
`_result` builds every answer: `ok` bool; `state`, `error`, `remedy`, `commit` str; `held`, scope
ids; `lost`, `{scope, cycle, holder}` each; `holder`, the claim that refused or `{}`.

| `state` | `ok` | When |
|---|---|---|
| `off` | true | Team use off: nothing done |
| `held` | true | Each wanted scope, and each optional one not in `lost`, names this clone and `run` in the mount, in a commit the remote took |
| `elsewhere` | false | A wanted scope names another clone or is unreadable; an optional one goes to `lost` |
| `changed` | false | `expect` given, and the claim's bytes are not it |
| A state of `TS` 3.3 | false | A sync not `synced`; the push `missing`, `rewritten`, `refused`, unknown (`unpushed`); five lost races or the budget (`busy`); a hub (`RS` P8) with team use on or a record over `CLAIM_CAP` (`refused`) |

**3.3 The survey.** `FR/row_team_claims.py`, four rows `team_claims_<fn>`: `claim` and `answer`
(survey, after `begin` and `answer`), `bind` and `release` (checkpoint, after `run` and
`notify`). Each returns at once with team use off or when no lock entry names the run (D3).
- `claim` wants the run's own scopes: `cycle` for a workflow of that row; `spec` for `spec`, a
  run record with `amendment` true, and `ingest` in frame `mode` `project`; `story.<subject>`
  for `story`. For a workflow of `BATCH_WORKFLOWS`, of `FR.units.cycle_units(root, cycle,
  workflow, subject)` those `elsewhere` are listed and, of the rest, the first `batch(limits)`
  whose built unit `starts` are `optional`. One `take`; not `ok`: `FR.Stop(error)` (the lock is
  released).
- `answer` writes `elsewhere`, `[{story, holder, at}]` (the listed and the lost; their units
  leave `units`), and `limits.stories_per_run`: N, or the index of the first of the first N units
  that `starts` and is not `here`. `elsewhere` is absent with team use off and where a survey
  ends before `answer`.
- `batch(limits)`: N = `min(stories_per_run, max(0, (agents - attempts - config.CLOSE_RESERVE)
  // story_agents))` over `config.prelude_limits()`. `starts(u)`: `u["position"] != "delivered"
  and not (u["blocked"] and u["blocked"]["open"])`.

**Promise to the Workflows group:** the first `runStories()` call of `wave.js`, `verify.js`,
`feature.js` and `maintain.js` gets `s.units.filter(starts)` in the survey's order, with
`RUN.limits.stories_per_run` as returned.

**3.4 `S/claims_sync.py`.** `begun(root, cycle, story) -> bool | None` (T-RELEASE; `None`:
unmeasured). `releasable(claim, *, ending="", full=False, root) -> str`, a reason or
`""`: one loop over section 7's table. `release_run(root, run)` unlinks in the mount, under
`flush.lock`, each claim `releasable(claim, ending=run)`; the checkpoint's flush commits that.
`local/claims.json` (cap 4,000; `flush.lock`): `in_flight`, `""` or `claimed`; `lost`, ten
entries `{scope, cycle, commit, by, holder, at}`. The rows of `sync.ROWS`, each `Row(<kind>,
"vsdd.state.claims_sync:<name>")`:
- `early`: true when `full` and a claim is `releasable(..., full=True)`, or claims are owed (d).
- `switch`, `switch_refusal`: M-SWITCH for, in order, `delivery.mode` not `pr`; `delivery.ci` not
  `required`; a hub (`RS` P8); `host.serves(remote.address(root, <the integration branch's
  remote>))` is `None`.
- `local`, in order: (a) a claim that named this clone at the base and, at the fetched head, is
  gone or names another: a `lost` entry with the last commit that changed it and its author;
  (b) each path this clone changed under a scope whose claim at the fetched head names another
  clone is set aside, `claim_held_elsewhere` (a `covers_new` path only when this clone added
  it); (c) in a full sync each claim `releasable(..., full=True)` leaves the tree; (d) while
  `in_flight` is not `claimed` and the clone record's `how` is `switched` or `joined`: each
  admitted, undelivered story of an open cycle `begun` here and unclaimed in the tree gets a
  claim, workflow `story`, `run` empty (one held elsewhere joins `lost`); none owed:
  `in_flight` becomes `claimed`.
- `carried`: `vsdd.state.claims:is_claim`.

`claims._claimed_opening(fn)`: with team use on it holds `sync.hold`, takes `open` or
`open.hotfix` by the `kind` argument, calls `fn`, unlinks the claim and runs `sync.sync(root,
"open", paths=(<the cycle record>, <the claim>))`; a refusal is `StoreRefused("claim_held")`.

**3.5 `vsdd claim take <scope> [--cycle <id>] [-- note]`** (`needs="mounted"`). `require_person`;
a note of at most 200 characters; without `--cycle`, the one cycle whose `claims/` holds the
scope. It prints the holder and what was pushed, asks nothing, then `take(..., run="",
expect=<the bytes shown>, taken_from=<the holder, its `at`, the note>)`. Every answer has `ok`,
`state`, `scope`, `cycle`, `claim` (the one that stands, or `{}`), `taken_from`, `pushed`
(`{branch, head, stage}`; `head` `""`: nothing was pushed), `error`, `remedy`. Taken: `held`,
exit 0. `free`, `own`, `changed`, a state of 3.2: exit 1. A bad scope, several cycles holding
it, an agent, no terminal, team use off: exit 2.

**3.6 `status_claims`.** `collect` (nothing with team use off): `work_claims`, each `{scope,
cycle, name, email, clone, label, at, run, mine, unreadable}`, this clone's first, cut from the
end to `CLAIMS_BYTES = 1500` beside `work_claims_more` (`RS` P7). `problems`: `claim_lost` (`lost`, or
`taken_from.clone` is this clone); `claim_unreadable`; `claims_old_record` (`how` `remade`:
claims with this label and person under another id). `brief` (slot `running`): `Yours:` and
`Elsewhere:`, as `SP/topics/briefing.md` words them. `report`: a `Claims:` block. `checks`:
`claim_release_unpublished`, a claim file removed between `sync.remote_head` and the mount's
head.

**3.7 Messages;** `t:remedies` runs each remedy as the refused caller.
- M-HELD: "<scope> of <cycle> is held on another clone: <name> <email>, <label> (<clone>), since
  <at>. Wait for that run to end; or, if that clone is gone or its holder agrees, a person runs:
  vsdd claim take <scope> --cycle <cycle>" (`claims.WAYS`).
- `claim_not_held`: "<path> belongs to <scope>, held by <holder, or "no clone">: this run may not
  write it. vsdd status".
- M-SWITCH: "team use cannot be turned on while <cause>. In your own terminal: vsdd config set
  <key> <value>": `delivery.mode pr`; `delivery.ci required`; for a hub and an unserved
  remote, `team.enabled false`. `claim take`'s refusals end "vsdd status" or "run it again".

**Changed promises.** `admit` (callers by `grep`: `gate_plan._admit`, `fixstories`, `S/survey.py`,
`FR/feature.py`) may raise `AdmissionError("claim_held")`; `write_via_tmp`,
`StoreRefused("claim_not_held")`; `cycle_open`, `StoreRefused("claim_held")`.

## 4. Interfaces this unit needs

**At the base** (each opened): `store.{locked, write_via_tmp, safe_segment}`; `runs.{run_read,
run_live, run_require}`; `locks.lock_entries`; `cycles.{closure_read, closures_list, cycles_open,
cycle_open}`; `clone.clone_read`; `preflight.{run, plugin_version}` (the `identity` line gives
`holder`); `remotes.branch_remote`; `commits.record_kinds`; `worktrees.branch_name`;
`story_unit.build`; `FR.{Row, Stop, Ctx.measured}`; `SR.Section`'s verbs; `host.serves`,
`delivery.remote.address`; `require_person`; `prelude_limits`; `runWorkflowFile`.

**Promises, real code at the cut.** `TS`: `sync.sync(root, reason, paths=(), *, run="",
budget=60.0)` with the reasons `claim` and `open`; `sync.{hold, remedy, ROWS, Row}` and its four
row kinds; `sync_push.push_commit(root, commit, *, built_on, remote, timeout) -> {verdict,
remote_head, error}`; `sync_combine.{changed_between, Plan}`; `clone.clone_update`. `SB`:
`cycle_units`, `admit_units`, the frames. `SU`: `adoption.{RULES, decide}`. **Asked of
`team-sync`** (a hunk in its file if unbuilt). **N1:** a `local` row reads `plan.full`,
`plan.base`, `plan.ours`, `plan.theirs` and calls
`plan.set_aside(path, reason, theirs_by)`, `plan.remove(path)`, `plan.add(path, data)`,
`plan.lost.append(entry)`, which the result's `lost` returns. **N2:** `commits.state_message(root,
reason, *, run="") -> str`, a team flush's message with its trailers. `claims_sync._edit` alone
touches `Plan`.

**Same wave** (`RS`). `origin-refusals`: `shipped_script` stops a survey before `begin`
(`D36-17`); P5's rules hold this unit: no module-level import of `vsdd.rules`.
`X/test_origin_refusals__team_claims.py`, written here: such a survey leaves the remote's refs
and claims as they were. `origin-report`: P6 and P7, with their cross test
`X/test_origin_report__team_claims.py`, written here. `hub-state`: After this unit, second in
three of its files (P1); `init --hub` on a team clone is its refusal (P8). The Workflows group:
3.3's promise; the cross test is the consumer's, `X/test_team_claims__wf_<name>.py`, over
`batch.json`.

**One home.** Read, not retyped: `CLOSE_RESERVE`, `prelude_limits`, `HUMAN_ONLY`, the preflight's
identity, `record_kinds`, `RULES["none"]`, `changed_between`. Ties: `s:table_tie`; `b:table` with
`tb`; `r:closed_tie` (what `cycle_units` drops as delivered or descoped is closed for
`releasable`). New shared names: section 3's.

**Facts about tools** (git 2.50.1, in `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`).
- F1. A commit C built on `R0` with a temporary index (`read-tree`, `update-index --add
  --cacheinfo` or `--force-remove`, `write-tree`, `commit-tree`) changes the claim path alone
  and leaves the mount's `git status` empty; `push --porcelain
  --force-with-lease=refs/heads/F:<R0> shared <C>:refs/heads/F` prints `Done`.
- F2. `merge --ff-only C` over an untracked file of the claim's name and content exits 1, the
  head unchanged; with the file absent, 0.
- F3. `cat-file -e R0:<absent path>` exits 128, as a broken object does: absence is read from
  `ls-tree -r -z --name-only <rev> -- cycles`. `rev-list --count <base>..refs/heads/<branch>`
  prints `0`, then `1` after a commit; an absent branch, and `commit-tree` without an identity,
  exit 128. The sandbox: item 41.

## 5. Design decisions

- **D1.** `SCOPES` is the typed view, held to the spec's table by a test; `<cycle>` and `<id>`
  are named groups, `*` stays in a segment.
- **D2.** The claim precedes admission. The batch is the first N units that `starts`, in
  `cycle_units`' order; the limit falls to the first unheld one (blocked by an adoption conflict
  after the claim, or lost in a race), so the script starts nothing unclaimed. A story left free
  is a unit and is not admitted.
- **D3.** A run takes claims when a lock entry names it, whatever its frame: a report-only
  `maintain`, `spike` and `discover` take none.
- **D4.** `claim_not_held`: case 1 (a claim names another clone) for scopes held by `unit` or
  `run`; case 2 (no claim, a workflow that takes the scope) for `story.<id>` and `cycle`, for a
  run bound in this process whose `start` is not before the clone record's `created`. `spec`'s
  files are agents'; the `open` scopes cannot be told apart by path. The store's refusal is the
  early block; T-HOLD measures.
- **D5.** T-RELEASE gains "a story claim whose story is delivered or descoped, whatever its `run`":
  the spec's cases keep it for ever after a run that died.
- **D6.** What is in flight is claimed once: `in_flight` is set only by a sync that found nothing
  owed. One budget of 30 seconds a process for every `take` and its syncs (T-FRESH). `D33-5`'s
  seven properties are declared now (`status`'s by `origin-report`); three are written.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| A claim file that does not parse, fails its schema or cap, or is misnamed | Held by somebody else: M-HELD, "an unreadable claim" | `s:read`, `sv:refused` |
| `factory.toml` invalid at `guard`, a foreign claim on the path | `claim_not_held` | `s:guard` |
| No clone record or identity; a sync or push that fails, hangs or loses five races; the sandbox | `TS`'s state and text; no claim, no run, the lock released | `p:paths`, `p:race`, `sv:not_held` |
| `begun` cannot read; a hub with team use on | `None`, the claim kept and named; `refused`, M-SWITCH | `r:table`, `sv:hub` |
| `local/claims.json` corrupt; a row of this unit raises | `TS`'s `failed`, naming it | `h:blind` |
| A scope `story.../x`, `story.S 1`, `story.é`, `*`; a note of 201 characters; a name of 900 | Exit 2; exit 2; `refused` | `t:paths`, `s:record` |

No broad `except` but in `_bind_claims`: a line on standard error, nothing bound.

**5.2 Kill points and shared state.** `take` is one loop over five steps, five rounds, under
`sync.hold`: `sync` (`sync.sync(root, "claim", run=run)`; not `synced` ends with its state);
`read` (the claims in the mount: `elsewhere`, `changed`, or `held` when nothing is to write);
`build` (F1's commit on the synced head: the claim files, nothing else); `push` (`push_commit`:
`lost_race` goes again from `sync`; unknown puts the commit in `sync.unknown` and ends
`unpushed`; another verdict ends); `take in` (`sync.sync` again: `held`, or its state). A kill
after an accepted push leaves a claim the next sync brings in: its survey, run again, finds it
its own; otherwise a full sync removes it. `release_run`: a kill after the unlink leaves a
deletion the next flush commits, a push not taken one the next sync publishes (`checks`). An
opening: a kill before the record leaves a claim the next full sync removes, after it a record
that sync publishes. Every unlink and `local/claims.json` are under `flush.lock`; takings under
`sync.lock`.

**5.3 Destructive actions.** An unlink of a claim file, and `plan.remove`: the file or blob
parses, `holder.clone` is this clone's id, `releasable` gave a reason (`r:proofs`). `claim
take`: a person, the bytes shown, the push's lease on the synced head (`t:changed`).

**5.4 Text the unit reads but does not control.** All closed. (1) Another clone's claim file: a
grant (a free scope starts a run). Grammar: the schema, the stem, the folder; all else is held
by somebody else. Second checker: `s:spec_reader`, written from `records/work-claim.md`, against
`read` over generated files. (2) A typed scope: the five ids. (3) The identity line, split at
the last ` <`; `changed_between`'s paths; git's `-z` records.

## 6. Findings

`LFB` is `left-for-builder`.

| Id | Built here | Outcome |
|---|---|---|
| `D33-5` | 1 the seven properties, fixtures, the prelude rebuilt: `s:schemas`. 2 `elsewhere`: `sv:elsewhere`. 3 `work_claims`: `rp:status` | `LFB`, M3: the checkpoint's three writers; M4: `hand_commits`' |
| `D33-32` | 1 the function and the limit: `b:table`. 2 the test against `runStories()`: `tb`. 3 team use off: `sv:off` | `fixed` |
| `D33-4` (`team-sync` holds it) | `claim take` person-only, `claim release` in `author`, the pins, both cases: `g:*` | Its part, in this unit's outcome file |
| `D33-6`, `P3OPS-13`, `D33-19` (`team-sync`) | The claim after the lock, the removal before the checkpoint's sync: `sv:story`, `r:checkpoint`. The claim in place of the lease: `sv:refused`. The claim lines: `rp:*` | Its part; M3: T-HANDOFF, an unpublished settlement |
| `D33-18` (`rules-bash`), `D33-26` (`survey-upkeep`) | T-SWITCH asks `host.serves`: `h:refusals`. The claim's state passed to `decide`; `here`, `elsewhere`: `sv:adopt` | Its part; M4: T-BRANCH's rows |

Written here. TC-1 (M3): M-HELD gains "ask the holder to run vsdd claim release <scope>"; a
command that removes a claim syncs first (it settles `in_flight`). TC-2 (M4): a checkpoint that
meets `claim_not_held` on one unit maps the others and returns `partial`. TC-3 (S2c): `render`
prints a section's lines after the core's, not "after Running". TC-4 (M1): T-INCOMING's report
of another clone's claim changed by a third is unbuilt.

## 7. Tests

T-RELEASE by hand (`r:table`), for a claim of this clone; another clone's is never removed:

| Claim | Facts | Checkpoint of R | Full sync |
|---|---|---|---|
| `cycle` or `spec`, run R | R live | Removed | Kept |
| `cycle`, run Q | Q ended, or no record | Kept | Removed |
| `story.S`, run R | No commit beyond the base, no `pushed` | Removed | Kept while R lives |
| `story.S`, run R or Q | One commit beyond the base; or `pushed` is not the base | Kept | Kept |
| `story.S`, any run | Delivered; descoped | Removed if R's | Removed |
| `story.S`, run `""`; or Q ended and the base unreadable | Begun or not | Kept | Kept |
| `open` | - | Kept | Removed |

`batch.json` (`b:table`, `tb`), N by hand from `D33-32`'s formula, reserve 30: (900, 2, 40, 24):
21; stories 10: 10; agents 110: 1; 72: 1; 71: 0; 20: 0. Unit lists: none; two held and three free
with N 2 and N 4; a delivered, a blocked and a free unit first.

| Test | Proves | Break |
|---|---|---|
| `s:table_tie`, `s:covering` | D1; twelve paths by hand over the four `covers` fields, new and existing, and `local/` | Drop a `not_paths`; let `*` cross `/` |
| `s:read`, `s:spec_reader`, `s:record`, `s:schemas`, `s:flush_row` | 5.4 (1); the record against the schema; the fixtures, `tools/build.py --check`; the flush commits a claim, rejects `claims/x.txt` | `None` for a corrupt file; no row |
| `s:guard` | D4, each case, and 5.1's row | Skip case 2; test the path, not the file |
| `p:paths`, `:race`, `:unknown`, `:kill`, `:mount` | 3.2 by key and type on every row; with `TS`'s `hook`, four lost races then `held`, five `busy`; B takes the scope meanwhile; a lost answer, then settled; 5.2's kill; nothing in the mount before the take-in | Drop `lost` on one path; write the file first |
| `sv:*`, the eleven of 1.3, 1.4 and 5.1 | Rows 1 to 4 and 8 through the real frames, admission, `gate plan`, `new-fix`, `feature route`, adoption; exit 1 and no lock on a refusal | Claim after admission; admit a free story |
| `b:table`, `b:limit`, `tb` | `batch` and `starts` on the fixture; in the harness `runStories(units.filter(starts))` with a child stub starts `started`; the limit at the first unheld unit | Use `stories_per_run` alone; forget `attempts` |
| `r:*` | The table above; rows 3 and 6; an opening killed before and after its record; 5.3 | Remove a begun story's claim; keep `open` |
| `h:hold` and the other `h:*` | Row 5 at A, then `claim_not_held` at its checkpoint; A's closure under B's claim set aside, a settlement not; row 6, also after a first sync that failed; each M-SWITCH | Withhold a settlement; claim in flight twice |
| `t:*` | 3.5 on every path, under a pty; each remedy of 3.7 | Skip `expect`; a remedy naming `vsdd nosuch` |
| `rp:status`, `:brief`, `:bytes`, `:checks` | 3.6 by key and line; thirty claims under `CLAIMS_BYTES` | No cut; a lost claim listed as mine |
| `g:take`, `g:release` | `run_hook`, `gate-guard`'s row: `claim take` is `person_only` for every caller, `vsdd status` passing first; `claim release` passes main, not an implementer | Drop the entry |

The environment: the template's and `../wave-3/ORDER.md` 6.4; waits end at 20 s; one project at
`pro j é/`; no count is pinned.

## 8. Order of work, and what the builder returns

**Before the start,** below the unit: `team-sync`, `survey-build`, `survey-upkeep`, `gate-plan`,
`delivery-governed`, `prelude`; this plan corrected for N1, N2 and their names. Order,
each with its tests: (1) the schemas, `tools/build.py`, `s`; (2) `take`: `p`; (3) the rows, hunks
1 to 7, `feature_route`: `sv`, `b`, `tb`; (4) `claims_sync`: `r`, `h`; (5) `cmd_claim`, the two
lists: `t`, `g`; (6) `status_claims`: `rp`; (7) the spec files, `rewrite/tools/spec_lint.py`.
While working: this unit's tests (`pytest`; `node --test` for `tb`) and section 2's test files;
once, the whole suite
(`--ignore-glob='tests/cross/*'`) and `tools/check.py static`. The real story run is made from
the worktree before the unit lands. Return: the template's seven items; each hunk of section 2;
the bytes added.

**Open questions.** None for a person. For the close: N1, N2; `RS` 3 and 4.
