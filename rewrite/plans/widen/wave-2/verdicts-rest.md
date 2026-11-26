# Unit plan: verdicts-rest (wave 2; package G3)

Brief `rewrite/spec/packages/G3.md`. Spec (`SP` = `rewrite/spec`): `topics/{verdicts,evidence-lookup,
holdout-findings,walled-findings,convergence,wave-script}.md`, `commands/review-{show,prepare}.md`,
`packaging/tests-conformance.md`. Base `f8db295b`; neither seam 1 nor step 6's `prelude.js`
(`4ee27b22`) changes what the unit reads. Builds on `rewrite/plans/step-4/verdicts.md` (3.3: "the rules" 1
to 9). Of `records-locks` only 1.3 is used: the store's `walled_not_built` is this unit's. **Waits
for the first real run** (it rewrites bodies of `S/verdicts.py` and `S/steps.py`: story-path
code); above seam 2 (`GATES`, P1). P<n>: a promise, in section 2 of `RG` (`RESOLUTIONS-gates.md`,
beside this plan).

`P` = `next/plugins/vsdd-factory`; `S` = `P/py/vsdd/state`; `U` = `next/tests/unit`; `TC` =
`next/tests/conformance`; `X` = `next/tests/cross`; `<x>::<n>` = `test_<n>` in
`U/test_verdicts_rest_<x>.py`; `V` = `S/verdicts.py`; a row = a row of `PERIMETERS` (3.2).

## 1. Scope

**1.1 Built by this unit.** The verdict at `spec`, `plan`, `wave` and `release`, from one table;
`holdout_findings` in Python; walled findings stored, a waiver naming a walled key, the evaluation
file and its schema; `vsdd review show` and `review prepare`; the `red` lookup by patch id.

**1.2 Already there.** The story verdict in `V` (`step.workflow == "story"` only); `store_step`
refusing a finding under `holdout/`; `red` by commit or ancestry.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| The rule's own `walled_not_built` block | `rules-order` (2), N3 | The hook blocks (their `test_walled_refused`); the store accepts (`walled::store`) |
| Measured rounds of `wave`, `release`; loop-1 items of `spec`, `plan` | `gate-wave` (2), `gate-release` (3): N1; `gate-plan` (2): N2 | `failed`/`no_result`, named in `problems` (`perim::no_source`) |
| Calling `evaluation_write`, and `review show` reading its files; closures, packets, `unit_tree`, covering beyond a story | `survey-plan` (2), `survey-build` (3) | No caller; M2 |
| F-ITEMS, T-ITEMS; the report path in a sync; the symptom check | `flags-story` (3), `hand-commits` (6); `team-claims` (4); the writer of fix units | Not met here |
| `judge()` and a walled waiver; `--include-walled` for a main session whose wall is off | `prelude` (3), VR-2; `hook-core` (2), VR-3 | The tool's verdict stands; summarised, M1 |

**1.4 Ordinary use.** Command rows go through `dispatch.main`, row 1 also through `P/bin/vsdd`.

| # | Row | Result | Test |
|---|---|---|---|
| 1 | `vsdd review show S-9.01` (`walls.toml` names it); `wave.W-01 --json` | Findings, exit 0 | `review::show`, `::launcher` |
| 2 | `--include-walled` in a terminal, or by `vsdd-factory:product-owner` | Full form | `review::walled_shown` |
| 3 | `vsdd review prepare code S-9.01`; `diff [base]`; `security` (`SP/skills/review.md`) | A patch for the first two; the report path | `review::prepare` |
| 4 | `V` called for a story | As at the base | `U/test_verdicts.py`, `TC`, but one test; `perim::story_same` |
| 5 | `store_step` with a scenario-reviewer's result or a finding under `.factory/holdout/`; `vsdd decide finding.<s> waive key=walled:<12 hex>` | Stored, hidden publicly; waived | `walled::store`, `::hidden`, `::waiver` |
| 6 | `evidence(p, "red", story)` after a message-only amend or a clean rebase | The record | `red::examples` |
| 7 | Refused: `--include-walled`, the caller's row denying `holdout`; `show nosuch`; `show ../x` | Summarised, M1; exit 1, M2; exit 2 | `review::walled_denied`, `::show_refused` |
| 8 | Refused: `prepare bogus`; `prepare code`; `prepare code S-0.00`; `red` after an amend that changed a test | Exit 2; 2; 1, M3; `None` | `review::prepare_refused`, `red::examples` (d) |

No corpus: the unit reads no shell text.

## 2. Files

**New.** `S/evaluations.py`; `S/cmd_review.py`; `P/schemas/holdout-evaluation.schema.json` (all five
keys required, `commit` and `seed` strings: only code writes the file) with
`U/fixtures/schemas/holdout-evaluation/` (`valid_full.json`, `invalid_scores.json`, its `.expect.txt`);
`U/verdicts_rest_fixtures.py`; `U/test_verdicts_rest_{perim,walled,eval,review,red}.py`;
`X/test_{gate_wave,gate_plan}__verdicts_rest.py`; cases `TC/cases/h01-*.json` to `h05`,
`r23-*.json` to `r30` (7).

**Extended.** Additions and the changes named, nothing else; a story's results do not change.

- `S/convergence.py`: adds `holdout_findings`, `_fixed2`.
- `V`: adds the names of 3.2 and 3.3 and `_result`. Changed: `_classify` gains
  `workflows=("story",)` and tests `not in workflows`; an arbitration entry keeps its `pass`; the
  comment in `_rebuild` on a clone's records is replaced (D4); `rebuilt` answers through `_result`.
  `REVIEW_METHODS` and `ARBITER` stay and make the story row.
- `S/steps.py`: adds `under_holdout = _under_holdout`; removes `store_step`'s `if
  _has_holdout_finding(result): raise`, that helper and the code in the docstring. `status`'s
  branch before `store_step`'s second `run_not_live` raise is kept.
- `S/gate_evidence.py`: adds `RED_WALK`, `_branch_patch_ids`, one pass after the `red` loop (D5);
  seam 2's `GATES` stays.
- `TC/test_conformance.py`: kind `holdout`; the two holdout rows move from `DEFERRED_TO_G6A`
  into `SPEC_ROWS`; `test_records_case` hands on a case's optional `perimeter`,
  `workflow`, `rounds`, `holdout`; `test_holdout_differential`. `TC/conformance.test.mjs`: a
  `holdout` branch; cases from `$CONFORMANCE_CASES`, results to `$CONFORMANCE_OUT`, if set.
- Changed tests: `U/test_state_steps.py` 72 to 88 (three refusals become stored records);
  `U/test_verdicts.py::test_public_verdict_hides_walled` (`store_step` replaces the `raises` block
  and the hand-adjusted record).

**Generated.** None changes.

**Spec files** (G3's). `topics/verdicts.md`: the table of 3.2; R2, R4, R7; "two loops that must not
share claims carry different subjects"; D4's sentence for "`used` is the number of loop-1 passes
recorded for the unit in earlier runs"; a waiver may name a walled key, and keys sharing one are
waived together. `commands/review-show.md`: the unit's grammar, the paths, M1, M2, the limits (D6,
VR-3). `commands/review-prepare.md`: `[target]`, the paths. `packaging/tests-conformance.md`: the
kind `holdout`, the new rows. Another package's file only if `paths.txt` sanctions it.

**Not touched.** `R/step_results.py`; any other file of `S/`; `P/py/vsdd/{delivery,gates,policy}/`;
`workflow-lib/`; `next/tests/workflows/`; `next/tools/`; the builders in `U/`.

Test support: `U/story_ready` (`make_project`, `run_vsdd`); on it, `U/verdicts_rest_fixtures.py`:
`agent_caller(root, agent_type) -> key` (by `hooks.caller.write_marker`), `store_pass` (by
`store_step`), `use_rounds`, `use_items` (`monkeypatch` on a source table). No record is written
by hand.

## 3. Interfaces this unit provides

**3.1 `convergence.holdout_findings(unit, scores, opts=None) -> list[dict]`:** `holdoutFindings` of
`workflow-lib/prelude.js` (3687 to 3726) statement for statement; `toFixed(2)` is `_fixed2(x)`,
`Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP)`. Pure.

**3.2 `PERIMETERS: dict[str, Perimeter]`**, a frozen dataclass a row:

| | `workflows` | `methods` and owner; `*` accounts for items | `arbiter` | `cap` | `fix` |
|---|---|---|---|---|---|
| `story` | story | `REVIEW_METHODS` | `ARBITER` | `passes` | `gated` |
| `spec` | spec, feature, ingest | `review-specs`* adversary; `ui-review` ui-reviewer; `review-scenarios`* scenario-reviewer | none | `passes`; ingest 2 | `plain` |
| `plan` | plan | `review-stories`* adversary | `ARBITER` | 2 | `plain` |
| `wave` | wave | `review-wave` adversary; `security-review` security-reviewer; `ui-review` ui-reviewer | `ARBITER` | `rounds` | `implicit` |
| `release` | verify, multi | `review-system` adversary; the other two of `wave` | `ARBITER` | `rounds` | `implicit` |

`cap` is a key of `[convergence]` or a number, by workflow; a later loop's cap is 2; `spec` has
no arbiter (`topics/convergence.md`). `wave` and `release` have `measured=True`,
`scores=("holdout-eval", "holdout-evaluator")` and `scope` `integration` and `system`.
`WORKFLOW_PERIMETER` inverts `workflows`.

**3.3 `V`.** `verdict`, `rebuilt`, `public_verdict`, `summary`, `passes_used`, `rounds_used` gain
`*, workflow="story"`; `vsdd.state.verdict(project, subject)` and `covering` are unchanged. A
workflow of no row raises `StoreRefused("bad_perimeter")`.

- `rebuild(records, *, subject, cap, waived, acs, changed, perimeter="story", workflow="",
  rounds=None, holdout=None)`: `acs` the loop-1 items, `None` for "cannot say"; `rounds` as N1;
  `holdout` the three thresholds.
- `cap_of(project, workflow="story") -> int`. `is_walled(agent_type, finding) -> bool`, as
  `_walled_from` tests. `walled_key(key) -> str`: `walled:` and 12 hex of the SHA-256 of the key's
  UTF-8.
- `ITEM_SOURCES: list[(perimeter, module, function)]`, shipped with `("story",
  "vsdd.state.verdicts", "story_items")`, `("spec",
  "vsdd.gates.gate_spec", "items")` and `("plan", "vsdd.gates.gate_plan", "items")` (N2); a source
  is `fn(project, workflow, subject) -> list[str] | None`; a perimeter's sources are joined in list
  order.
- `ROUND_SOURCES = {"wave": ("vsdd.gates.gate_wave", "review_rounds"), "release":
  ("vsdd.gates.gate_release", "review_rounds")}`.

What the rules read for another row:

- R2. Methods and owners are the row's. A scores record is `done` with the method and owner of
  `scores` and valid `holdout-data`; per run, loop, pass and step name the highest attempt counts.
- R4. `gated` as built. `plain`: `done`, a `pass`, valid `fix-data`. `implicit`: a pass followed by
  another of its loop has `{ok: True, resolutions: []}`; the last has none.
- R7, measured. Pass k of a run takes the round with that `run` and `round` k; none: not `ok`.
  `passed` false: `{ok, head: sha, findings: the round's, claim_checks: [], coverage_missing: []}`,
  its reviewer records `skipped` as `round_failed`. `passed` true: `ok` only with a review record
  of the row's first method, of `security-review` if `needs.security`, of `ui-review` if
  `needs.ui`, and `batches` scores records, none blocked or invalid, each `reviewed_sha` the `sha`;
  findings: the review records' in row order, then `holdout_findings(subject, scores, {**holdout,
  **round["holdout"], "scope": row.scope, "symptoms": ...})`.
- R8. Loop-1 items: the sources joined, `[]` for a measured row. No source, a failed import or
  `None`: the loop's passes are not `ok`.
- R9. Cap and arbiter from the row. `used` of a loop 1: `max(0, cap - p)` when the loop has an
  arbitration record at pass `p`, else the rule's count.
- Waived: `waivers()` and, for each entry `^walled:[0-9a-f]{12}$`, the unit's walled keys that
  hash to it.

`rebuilt` answers through `_result`, on every path, with `verdict` (valid against `verdict`),
`loops`, `skipped`, `chain`, `passes_used`, `walled`, `problems: list[str]`:

| Path | `verdict` | `problems` |
|---|---|---|
| Counted passes | The replay's | `[]` |
| No counted record, no round | `failed`, `no_result`, `passes` 0, `head` `""`; `summary` is `None` | `[]` |
| No items (R8); no rounds (no source, it raises, a key of N1 absent) | `failed`, `no_result` | `["no items for <p>: <why>"]`; `["no measured rounds for <p>: <why>"]` |
| An unreadable step record; a story file gone | `StoreCorrupt`; `ArtifactError`, as built | |

`rounds_used`: the largest of `passes_used` (a round counts as a pass), the closure's count and
each loop-1 verdict's `rounds_used`. The functions that read the stores take the cap from
`cap_of`, the thresholds from `[holdout]`, items and rounds from the two tables; `summary` beyond
a story has `patch_id` `""`.

**3.4 `S/evaluations.py`.** `EVALUATION_CAP = 24_000`. `evaluation_write(project, *, cycle,
workflow, subject, run, commit="", seed="") -> {written: bool, path: str, walled: [str], scores:
int}`; `<stem>` is the subject, else the workflow, through `safe_segment`:

| Path | Result |
|---|---|
| The run's records of the unit hold scores or walled findings | `.factory/holdout/evaluations/<cycle>/<stem>-<n>.json`, `n` above every one there; `written` true |
| The newest file of the stem holds this content; nothing to write | `written` false, with its `path`; with `""` |
| Over the cap; unsafe cycle or stem; no lock in 2 s; a file there failing its schema | `over_cap` (VR-4), `unsafe_id`; `StoreBusy`; `StoreCorrupt`; nothing written |

Content: `commit`, `seed`; `scores`, `symptoms` joined from the scores records; `walled_findings`,
each `is_walled` finding of the unit's `done` records in full, the last record winning a key.

**3.5 Commands.** `vsdd review show <unit> [--include-walled]`, `needs="initialised"`. `<unit>` is
`<workflow>.<subject>` or `<workflow>` for a workflow of 3.2, else a story id; a subject passes
`safe_segment`. One function builds `unit`, `workflow`, `subject`, `perimeter`, `verdict`,
`walled: int`, `walled_shown: bool`, `skipped`, `problems`:

| Path | `ok`, exit | `verdict` |
|---|---|---|
| Counted passes | true, 0 | `public_verdict`, or `verdict` when walled findings are shown |
| None | false, 1 | The empty verdict; M2 |
| Unsafe unit; corrupt record; invalid configuration | `Refuse`, 2 | |

Walled findings are shown, given the flag (R1 of `RG` 4, `gate-plan`'s rule too), when
the call has no caller key and standard input is a terminal, or `callers.caller` names a type whose row of `hooks.policy.tables()` is no spike row and
has no `holdout` in `read_deny`; no marker, or `PolicyInvalid`, is denied. A hidden finding prints
as `- walled:<hex> [<severity>] details are inside the holdout wall`.

`vsdd review prepare <lens> [target]`, `needs="mounted"`. `LENSES`: the eight rows of
`SP/skills/review.md`. `target`: the story for `code` (required); a commit for `diff` (default
`git merge-base HEAD <[branches].integration>`); refused for another lens. Keys on every path:
`lens`, `agent`, `method`, `patch`, `base`, `head`, `report`, `error`. Exit 0: `code` and `diff`
with `patch` by `diffpatch.write_patch` (subject the story, or `on-demand`), another lens with
`patch`, `base`, `head` empty. Exit 1: `code` without worktree or base, `diff` whose base is no
commit; `error` is M3 or git's line. `Refuse`, 2: an unknown lens, a missing or surplus target,
one starting `-`. `report`: `.factory/reviews/<date>-<lens>-<n>.md`, `date` the first ten
characters of `store.now()`, `n` one above the highest in a name `^<date>-<lens>-(\d+)\.md$`
there, 1 for none.

**Messages.** M1: "vsdd review show: --include-walled shows walled findings only to a caller whose
wall allows holdout, or in a terminal. In a terminal run: vsdd review show <unit> --include-walled"
(its test runs that line in a terminal). M2: "vsdd review show: no review pass is stored here for
<unit> (a story id, or <workflow>[.<subject>])." M3: "vsdd review prepare code: story <id> has no
worktree to review."

**Errors.** No new class.

**Changed promises.** `store_step` takes a walled finding (`R/step_results.py:49` blocks first).
`rebuilt` gains `problems` (`D/checks.py:213` reads `skipped`). `evidence(.., "red", ..)` answers
after a rewrite; `G/gatelib.py:725`, `:847`, `G/gate_demo.py:170`, `D/checks.py:173`,
`R/tests_first.py:189` go on as with an ancestor record. `rounds_used` can grow in D4's case
(`S/story_unit.py:312`).

## 4. Interfaces this unit needs

**At the base** (each opened): `store.{read_record,write_record,locked,safe_segment,now}`;
`gate_evidence.patch_id`; `gates.diffpatch.write_patch(project, subject, base, head, *, tree,
since="")`, imported inside the function as `survey.py` imports `gates.jobs`;
`worktrees.{story_path,head}`; `callers.caller(key, *, project)`;
`hooks.policy.tables().row(agent_type)`; `policy.load("artifacts")`;
`hooks.caller.write_marker(ctx, key, root)`.

**Seams.** Base code through its real entry: the dispatcher; `store_step` with `steps_list`;
`commits.flush` over an evaluation file (`eval::flushes`); `D/checks.red_record` (`red::delivery`).
Units built at the same time:

- N1 (P7), of `gate-wave`, then `gate-release`: `vsdd.gates.gate_wave.review_rounds(project,
  subject) -> list[dict]`, the measured rounds in order, each `{run, round (from 1, per run), sha,
  passed, findings, needs: {security, ui}, batches: int, holdout: {seed, contracts}}`. Stood in
  by `use_rounds`; `X/test_gate_wave__verdicts_rest.py`, a real round read by `verdict(root, wave, workflow="wave")`.
- N2 (P8), of `gate-plan`: `gate_spec.items` and `gate_plan.items`, the two shipped rows; stood in
  by `use_items`; `X/test_gate_plan__verdicts_rest.py`.
- N3, to `rules-order`: `store_step` takes walled findings; `steps.under_holdout(path) -> bool`;
  `verdicts.is_walled`. They remove the rule's block; `X/test_verdicts_rest__rules_order.py` is theirs.
- N4, seam 2: the schema's name. N5 (P9), to `delivery-pr`: D5 is its red lookup after a rebase,
  once it records the new base; the cross test is its.

**One home.** Read, not retyped: `patch_id`, `store.now`, `write_patch`, `safe_segment`,
`story_unit.acs`; the cap from `artifacts.toml` (`eval::cap_tie`); owners against
`tests/lint/roster.toml` and the agent files that exist (`perim::table_ties`). New shared names:
those of 3.1 to 3.4 where named; `under_holdout` (`S/steps.py`); `LENSES` (`S/cmd_review.py`);
`RED_WALK` (`S/gate_evidence.py`); the evidence subject `on-demand`; `review_rounds` (N1).

**Facts about tools.** Git 2.50.1 in `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`: a branch from B
with commits R, then I. After `git commit --amend -m x`, `git merge-base --is-ancestor R HEAD`
exits 0; after `git rebase main` onto a moved base N, 1. Then `git rev-list --first-parent
N..HEAD` prints I', R'; `git diff N R' | git patch-id --stable` prints the id of `git diff B R`;
`git diff N I'` and `git diff B I'` give two others. An empty diff gives none. Node:
`(0.125).toFixed(2)` is `0.13`; Python: `f"{0.125:.2f}"` is `0.12`.

## 5. Design decisions

- **D1.** The checkpoint writes the evaluation file (`evaluation_write`); `store_step` keeps the
  full form in the step record only: so the machine row, `topics/walled-findings.md`,
  `commands/checkpoint.md` and `packages/S3.md`, against three sentences (VR-1).
- **D2.** The caller names the workflow and the table gives the perimeter: a method cannot,
  since `security-review` serves four perimeters and a failed wave round has no review record.
- **D3.** Items and measured rounds come from source tables; no source means "cannot measure". A
  wave and a release have no items (the script passes `coverage_missing: []`) and an implicit
  fix: the script claims every open finding `fixed`.
- **D4.** `used` is derived: the script arbitrates at the first pass with `used + pass >= cap`, and
  the arbitration step's identity carries that pass; in no other case does `used` change a grant.
  Limits: a failed arbiter step on a clone with short records reads `failed` where the script said
  `blocked`, `cap` (neither grants); a cap changed since the run shifts the figure.
- **D5.** `red` also takes the latest passing or re-freeze record whose `patch_id` is not empty and
  equals `patch_id(tree, base, c)` for a commit `c` of `git rev-list --first-parent base..head`, at
  most `RED_WALK = 30`. No hash condition: a frozen file the rebase changed must reach `gate red --refreeze`, which refuses
  without a record.
- **D6.** `<unit>` is the closure file's stem. The command itself decides who sees walled
  findings, beside the hook's `[reveals]`: it holds with hooks inert. It prints this clone's step
  records only; the evaluation files are for the checkpoint's unit to read.
- **D7.** `[base]` is the story for `code` (the skill hints "<lens> [path or story]"); `diff` uses
  a local base, no fetch; the report is the reviewer's to create (`reviews:create`).

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| No item or round source, `None`, an exception, a round lacking a key; invalid scores data; a record `needs` asks for absent | Passes not `ok`; `problems`, or `skipped` `data` | `perim::no_source`, `::bad_rounds`, `::wave` |
| No scores; no scenario ran; a must-pass scenario not run | `[]`; no aggregate; scored 0 | `h03`, `h05` |
| `red` walk: git fails, over 30 commits, empty `patch_id` | `None` | `red::examples` (g), `::walk_bound` |
| `review show`: no marker, `PolicyInvalid`. `prepare`: no `reviews/`, a stray name there | Summarised. `n` 1; ignored | `review::walled_denied`, `::numbering` |
| A subject with a space, `é` or `..`; a finding key with `é`; an evaluation over its cap | `unsafe_id` or exit 2; hashed as UTF-8; `over_cap` | `review::show_refused`, `eval::refusals`, `walled::key_utf8` |

One broad `except`, around a source's call (row 1): it returns the `problems` line and logs
nothing. `_branch_patch_ids` catches `GitError` and `StoreRefused`.

**5.2 Kill points and shared state.** No operation makes two writes. `evaluation_write` takes its
number and writes under `locked(project, "flush.lock", wait=2.0)`.

**5.3 Destructive actions.** None: `evaluation_write` never writes a name that exists
(`eval::no_overwrite`).

**5.4 Text the unit reads but does not control.** All closed. (1) Step records, from which the
verdict grants: valid against `step-record`, a method of the row, the owner's stored type, valid
data; the rest is `skipped` or unread. Second checker: the prelude, through `TC` and
`test_holdout_differential` (300 generated score lists, ties at .125 and .625). (2) `<unit>`,
`<lens>`, `[target]`, names in `.factory/reviews/`: 3.5; nothing is granted. (3) Git's output for
`red`, a grant: lines of 40 or 64 hex, else no match. (4) A waiver word: `^walled:[0-9a-f]{12}$`,
else a plain key. (5) Rounds and items of other units: held to N1, 3.3.

## 6. Findings

- **S4R-verdicts-15.** (1) Replay with the script's `used`: D4, `r25`, `perim::used`. (2)
  `rounds_used`: 3.3, `perim::rounds_stable`. (3) The comment in `_rebuild`: replaced. (4) The
  probe (closure count 1, cap 3, no earlier record, a dispute ruled `not_defect`): `converged`,
  `clean`, `rounds_used` 3, covered (`perim::clone_probe`). (5) The figure on the run record: not
  built. `left-for-builder`: "Built here: parts 1 to 4, from the arbitration record's pass;
  remainder for M3 with S3: the survey records the figure it hands out, for a failed arbiter step
  on a clone with short records."
- **S4B-verdicts-1.** `r23` (pass 1 a finding and its fix; pass 2 blocked; pass 3 checks no claim:
  still open) and `r24` (pass 3 marks it `resolved`: `converged`). `fixed`.
- **S4B-delivery-1.** (1) The lookup: D5, `red::examples`. (2) "when the frozen files' hashes
  still match": rejected (D5); the green gate measures it. (3) The sentence: VR-5, alone on this
  lookup (it settles `VSA-01` part 2 too). `fixed`: `paths.txt` sanctions that edit.

Written by this unit. VR-1 (H7, S2a): in `rules/step-results.md` item 6,
`topics/state-api.md` and `records/step.md`, "the step record keeps its full form, and `vsdd
checkpoint` writes it to the evaluation file". VR-2 (B4a): `judge()` cannot match a waiver that
names a walled key. VR-3 (H1, S2c): nothing outside a hook gives the `main` row as
`hooks.main_session_wall` relaxes it; no retention covers `local/evidence/on-demand/`. VR-4 (S3):
a unit's walled findings over 24,000 bytes cannot be recorded. VR-5 (S2a),
`topics/evidence-lookup.md`: "For `red` it returns the latest passing record, or re-freeze record,
on a commit between the story's base and its head, or one whose patch id equals the diff from the
base to such a commit: the same change committed again, as after an amended message or a clean
rebase."

## 7. Tests

`h`, `r`: cases of `TC/cases/`.

| Test | Proves | Break |
|---|---|---|
| `h01`, `h02` | The two spec rows: a blocking `holdout` finding each | Drop `judge`'s holdout exemption |
| `h03`, `h05`; `h04`, `test_holdout_differential` | The thresholds below; both copies print one title | `<=` for `<`; count a scenario not run; `f"{x:.2f}"` |
| `r23`, `r24` | S4B-verdicts-1 | `claims = []` after every return point |
| `r25`, `perim::used`, `::clone_probe`, `::rounds_stable` | D4; storing the summary moves no verdict | The rule's count alone; floor `used` by the closure |
| `r26`, `r27`, `perim::wave` | R7: a failed round, a passed one, holdout scores | Read reviews of a failed round; skip `needs` |
| `r28`, `r29`, `r30`, `perim::scenario_apart` | 3.2; a loop is read by workflow and subject | `arbiter=True`; `cap=3`; join by run and pass alone |
| `perim::paths`, `::bad_perimeter`, `::no_source`, `::bad_rounds` | 3.3's paths; with the source there the same records converge | No `problems` key; a default perimeter; no source read as `[]` |
| `perim::story_same`, `::table_ties` | Row 4; owners match the roster | Change a story default; retype an owner |
| `walled::store`, `::hidden`, `::waiver`, `::key_utf8` | Row 5; 5.1 | Keep the refusal; skip `dismissed`; compare unhashed; hash as Latin-1 |
| `eval::paths`, `::refusals`, `::no_overwrite`, `::cap_tie`, `::flushes` | 3.4; 5.3; the real flush commits the file | Write when empty; start `n` at 1; retype 24000 |
| `review::show`, `::launcher`, `::show_refused`, `::show_paths` | Rows 1, 7; 3.5 | Print `verdict` unredacted; drop a key on the empty path |
| `review::walled_shown`, `::walled_denied` | Rows 2, 7; M1's line run | Show whenever the flag is given |
| `review::prepare`, `::prepare_refused`, `::numbering`, `::prepare_paths` | Rows 3, 8; the numbering | Count every file; create the report |
| `red::examples`, `::walk_bound`, `::delivery` | D5; 30 found, 31 not | Compare the head only; drop the bound |
| The two cross tests | N1; N2 | Written, not run |

Worked by hand from the sentence cited; each is a test:

- Thresholds (`config-keys.toml`: "at least this", "below this"), exact in binary. Floor 0.5: 0.5
  none, 0.25 one, not run one. Mean, floor 0.75: 0.75 and 0.75 none; 0.5 and 0.75 one. Spread, max
  0.25: 0.5 and 1.0 one; max 0.5 none. No scores none. Title of 0.125: "0.13".
- `used` (D4), cap 3: nothing earlier, no arbitration: 0; two earlier passes: 2; arbitration at
  pass 2: 1; at pass 3: 0; at pass 1 with three earlier passes: 2; at pass 4: 0; a later loop: 0.
- `red` (VR-5). Found: (a) the record at the head; (b) under a later commit; (c) its commit
  amended in message only; (e) rebased under a later commit, the base re-recorded. None: (d)
  amended with a changed test; (f) the base not re-recorded; (g) an empty `patch_id`, rewritten;
  (h) a failing record with the matching id.
- Numbering: no file 1; `-1` there 2; `-1` and `-3` there 4; another lens or date there 1.

The environment is the template's; `red` and `prepare` use a test file named with a space and
`é`. Node is required; the differential test allows 120 s. `launcher` starts `P/bin/vsdd` as
`U/test_init.py` does.

## 8. Order of work, and what the builder returns

Before the start: the first real run passed, its fixes on the trunk; `records-locks` and seam 2 on
the stack, every check passing there. Order: the
schema with its fixtures and `tools/build.py --check`; `holdout_findings`, the `h` cases, the Node
branch; `V` (`perim::story_same` before any other change), then `steps.py`, `evaluations.py`,
`gate_evidence.py`, `cmd_review.py`, each with its tests; the cross tests; the spec files. While
working: `tests/unit/test_verdicts*.py`, `test_state_steps.py`, `test_state_gate_evidence.py` and
`tests/conformance`, less `tests/cross/`, then `tools/check.py`.

The return: the seven items of the template's section 8; in (4) G3's four spec files and a search
of `rewrite/spec/` for `walled_not_built`; in (6) the three findings in parts and the VR findings;
in (7) the cross tests, not run, and each need beyond N1 to N5.
