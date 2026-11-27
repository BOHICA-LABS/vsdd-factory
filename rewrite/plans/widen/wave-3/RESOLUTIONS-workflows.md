# Resolutions: wave 3, workflows group

What was decided on `REVIEW-workflows.md` and written into the six plans (`prelude`, `story-rest`,
`wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest`). The plans cite this file as `RW`: section 2
for the promises between the six units (P1 to P11), section 3 for what crosses to another group (S1
to S9), section 4 for the build order, section 5 for what the planning close must write, sections
6 and 7 for text moved out of two plans unchanged. Only the six plans and this file could be
written here: `ORDER.md`, `paths.txt`, `../SHARED-FILES.md`, the other groups' plans and the ledger
are the close's. Every plan is under 28,000 bytes, in its eight sections. A builder reads this file
with its plan: where a plan says "RW P3", the text here is part of that plan.

Paths are abbreviated as in `../ORDER.md`. `PR` = `next/workflow-lib/prelude.js`; `HM`, `UT`, `PT`,
`ST`, `SS` = `TW/{harness.mjs,universal.test.mjs,prelude.test.mjs,story.test.mjs,
story_scenario.mjs}`; `SJ` = `WF/story.js`; `X/` = `next/tests/cross/`; `SP` = `rewrite/spec`.
Line numbers are those of trunk `8e1bbf81`.

"Fixed" means the six plans now say it. "close:" marks what the close must also write (section 5).
"Needs a person" means the decision lies in another group's plan or with the orchestrating session:
the plans state the need, the promise they would code against, and the loud path they take until
it is given, so each unit can be built and landed either way.

## 1. The findings, one line each

| Id | Outcome | What was done |
|---|---|---|
| WG3-workflows-1 | fixed | P1. The four `wf-*` units are cut After `prelude` and are planned against its plan (3.1, 3.2), not the base's tests. Each scenario module exports `UNIVERSAL` with the values of P1, builds every canned survey's `config` with `HM.surveyConfig()`, guards its command-line form with `isMain`, and holds relay text to the bullet of `clerk.md`. Each plan says universal tests 1 to 13 run on its script. P-B and `X/test_prelude__wf_spike_discover.py` are struck |
| WG3-workflows-2 | fixed | P2. `prelude` builds the named form: `runSpike(req, stepKey, phaseTitle, named)`, with the prompt lines of `wf-spike-discover` 3.1, the two schemas, the label and a `PT` test (p13). `spike.js` rows O and C call it; the script holds no `agent(` and names no tier |
| WG3-workflows-3 | fixed | P4. `story-rest` writes the one statement (its S4) and tests it (`sr::direct`); `prelude` 1.3 names it |
| WG3-workflows-4 | fixed | P6. `story-rest` drops the decision that rebuilt `surveyResult`'s `config` from the schema (its old D10) and no longer touches the statement: line 199 of `SS` is `prelude` H1's alone |
| WG3-workflows-5 | needs a person; close: S1, S2 | Not settled here: the rows are another group's. The five plans now state them in one form (S1, S2), each with the loud path the script takes meanwhile. The stage-done cross tests are written only if the close's `ORDER.md` lists S1 at the cut, so no unit is refused for a promise nobody made; what `survey-build` already provides (`unit_tree`, its 3.5) is tested in every case. The close chooses (a) `survey-build` takes S1 and S2 as written, or (b) a wave 4 unit does and `partial` is the limit of wave 3. S1d's first row stops every fresh `spec` run and should not wait |
| WG3-workflows-6 | fixed; close: S5 | `wf-spec` takes the hunk in `G/gate_spec.py` (its H1): `metrics.items`. `flags-plan` adds a row to `CHECKS` in the same file, another statement: either order. `seam::commands` tests it |
| WG3-workflows-7 | fixed | P3, in a narrower form than proposed: the rule is built once, in `converge()`, which withholds a walled finding from the fixer and the arbiter of every loop that does not pass `holder`. `story.js` passes at `prelude`'s landing with no edit; `plan.js` and `ingest.js` need no statement; `spec.js` passes `holder` and keeps its stricter `shown()`, tied to `walled()`. Test 10 runs on every shipped script and checks labels |
| WG3-workflows-8 | fixed | P10. `wf-ingest` D8 routes a `coverage` finding by its item: the analysis directory to the codebase-analyzer, the architecture directory to the architect, anything else to the product-owner (`rev::routing`). No `coverageOwner` in the prelude |
| WG3-workflows-9 | needs a person; close: S3 | Not settled here: the fix lies in `S/spikes.py` or the hook core, another group's. `wf-spike-discover` now stands without it: `rp::second_session` holds what the base gives (the attach), the attached runner's work is the cross test `X/test_spike_walled__wf_spike_discover.py`, written only if the close lists S3, and 1.3 records the limit |
| WG3-workflows-10 | fixed | P2: with a step key the label is `spike <n>: <stepKey>`; the person's own spike keeps its question. Test 10 checks labels (P1); p7 |
| WG3-workflows-11 | fixed; close: S2, S4 | `SJ` has one owner. `story-rest` writes the F-ITEMS statements (its S5, S6, `sr::flag items`) against `flags-story` 3.3 and 3.5; `flags-story` keeps its cross test and needs no hunk and no After. The one editor of `story-unit` is the State group's to name (S2) |
| WG3-workflows-12 | fixed; close: S7 | `prelude` section 4 says it is first in `S/survey.py` and that `survey-build` keeps `_empty_config()`; H9 covers the tests that pin `config == {}`. The exception for `C/dispatch.py` and the order are the close's to write |
| WG3-workflows-13 | fixed | P8: `prelude` takes the three rows with its spec edits; WP-1, WI-3 and SR-2 are no longer findings of their plans |
| WG3-workflows-14 | fixed | P5: the prelude homes `notOnPath` and `NOT_ON_PATH_SUMMARY`; its H10 removes the copy from `SJ`; no script declares one, and the tie tests go |
| WG3-workflows-15 | fixed | P11. The trap is in section 8 of `wf-plan` (written out) and of `wf-ingest` (cited) |
| WG3-workflows-16 | fixed | `wf-spec` lists `unit_tree` (N7, `survey-build` 3.5) and sends one located finding through `run_hook` in its cross test |
| WG3-workflows-17 | fixed; close: S6 | The plan now says one thing: the unit makes the hunk in `P/methods/discovery.md`, asked for in `paths.txt` |
| WG3-workflows-18 | fixed | `wf-spec` and `wf-plan` take part 5 of `AU-S2-01` for `spec.md` and `plan.md`; `story-rest`'s remainder names W3, W7 and W6 only |
| WG3-workflows-19 | fixed | P9: what goes into the prelude is decided here (P2, P3, P5), the budget is written, and the rule for a count over 400 names the comment blocks that go. `tools/check.py` is not touched |
| WG3-workflows-20 | fixed | `SL1-22` is `left-for-builder` until the probe; `P3REQ-09`'s outcome names the exemption and `spike-walled` D2, D3 |
| WG3-workflows-21 | fixed | `story-rest` D10: the wording stays, with a comment; the base's test of that branch stays; SR-4 hands the removal to `close-out` |

## 2. Promises inside the group

### P1. The universal profile (`prelude` to every workflow unit)

`prelude` 3.2 is the interface. `prelude` lands first; from then on `UT` runs tests 1 to 13 on every
shipped script, steered only by the export `UNIVERSAL` of `TW/<name>_scenario.mjs`, and `HM` checks
every stub's answer against its schema, so a canned survey must carry the typed `config`. Each
workflow unit therefore:

- exports `UNIVERSAL` from its scenario module:

| Script | `UNIVERSAL` |
|---|---|
| `spike.js` | `{args: {question: 'q'}, text: 'q', free: 'question'}` |
| `discover.js` | `{args: {}, text: '', free: 'subject'}` |
| `spec.js` | `{args: {guidance: 'g'}, text: 'g', free: 'guidance', survey: (s) => ({...s, config: {...s.config, frame: {ui: false}}})}` |
| `plan.js`, `ingest.js` | `{args: {guidance: 'g'}, text: 'g', free: 'guidance'}` |
| `story.js` | none: the default profile is the story's |

- builds the `config` of every canned survey as `surveyConfig(extra)` of `HM` (a frame goes in
  `extra.frame`), never as a literal;
- guards its command-line form (`dump` and the like) with the `isMain` test that ends `SS`,
  because `universalProfile()` imports the module;
- where its `contract()` holds a clerk's prompt to the relay text, reads the two sentences from the
  Rules bullet of `P/agents/clerk.md` (`prelude` H3), as `PT` p12 does: no typed copy, no import
  from `SS`;
- says in its section 7 that universal tests 1 to 13 run on its script, and has its builder run
  `node --test tests/workflows/universal.test.mjs` on the file stamped with the new prelude.

**Test 10 (u10), as `prelude` builds it.** Over the toy and every shipped script by its profile:
every answer whose schema holds `data.findings` carries two planted findings, one of category
`holdout` and one located at `.factory/specs/../holdout/HS-007.md`, the marker in the title and
`observed` of both; the first step of a type in `HOLDERS` asks one spike whose question holds the
marker, and is served. The marker is then in no prompt and no label of a call whose type is outside
`HOLDERS`, but the prompt of the spike-runner call that question started. That exemption stands on `spike-walled` D2
and D3 (the walled worktree and the sealed entry), not on the prelude. The toy must reach a second
review pass. A shipped script whose run reaches no review under these stubs is held by its unit's
own wall test: `sr::walled` (`story.js`), `wall::prompts` (`spec.js`), j10 (`plan.js`),
`walls::summaries` (`ingest.js`).

### P2. `runSpike(req, stepKey, phaseTitle, named)` (`prelude` to `wf-spike-discover`)

Why in the prelude: `T/lint/test_roster_lint.py::workflow_problems` (lines 116, 135, 804) refuses a
direct `agent(` call and any mention of `TIER`, `ROLE` or `OVERRIDE` in a script's hand-written
text, and the runner's tier cannot be found without them.

`named` absent: the quick spike as built, with two changes. An empty `stepKey` leaves ` --step
<key>` out of the `First run:` line. The label is `spike <RUN.spikes>: <stepKey>` when a key is
given, and as built (48 characters of the question) when it is empty: a step's question may be a
holder's and is shown wherever the platform shows labels (SW-1), the person's own is theirs.

`named = {name, mode}`, `mode` `'open'` or `'close'`; `req = {question, ref}` where `question` is
the mission (`open` only); `stepKey` is `''`. It counts in `RUN.spikes` and `RUN.agents` and starts
the spike runner on its own tier (or `RUN.tier`), `isolation: 'worktree'`, with:

- the prompt: lines 1 to 6 of `wf-spike-discover.md` 3.1, joined by newlines: 1, 2, 3, 4, then 5
  for `open` or 6 for `close`. `<name>` is `safe(named.name)`, `<dir>` `RUN.dir`, `<id>` `RUN.id`,
  `<root>` `RUN.root`; ` --ref <ref>` is there only when `safe(req.ref)` is not empty; M6 is the
  text of `wf-spike-discover.md` 3.3;
- the schema: `open`: `{...S_SPIKE_FINDING, required: ['answer']}`; `close`: `S_SPIKE_FINDING`;
- the label `spike open <name>` or `spike close <name>`.

It returns the runner's answer, or `null` when the runner returned nothing (the quick form keeps
its built inconclusive finding). **Input it does not expect:** a `named.name` for which `safe()`
is empty throws `Error('runSpike() was given no usable spike name.')`, and a `mode` that is
neither word throws `Error('runSpike() mode is open or close.')`, each before any agent starts
and before a counter moves. The caller has already held the name to `NAME`.

`spike.js` calls `runSpike({question: mission, ref}, '', 'Spike', {name, mode: 'open'})` and
`runSpike({ref}, '', 'Spike', {name, mode: 'close'})`.

**p13, worked.** `open`, name `n`, run `r1`, no ref: the prompt's lines in order; line 3 is `First
run: vsdd -C /proj spike open --name n --run r1 --json`; with `ref: 'main'` it ends `--ref main
--json`; the schema requires `answer` alone; the label is `spike open n`; the call is isolated, on
the runner's tier, and `RUN.spikes` and `RUN.agents` rose by one. `close`: line 6 in place of 5,
`S_SPIKE_FINDING`, the label `spike close n`. A dead runner: `null`. The name `../x`, and a mode
`'attach'`: each throws and no agent starts. Break: pass `--step`; one schema for both.

### P3. `walled(f)` and `converge`'s `c.holder` (`prelude` to every script)

`walled(f) -> boolean`, never throwing for any value. True when `f.category === 'holdout'`. True
also by the location: `String((f.location || {}).path || '')` with `\` read as `/`, normalised as
`posixpath.normpath` does it (empty and `.` segments dropped, `<segment>/..` removed, a leading
`..` kept); then cut after its last `/.factory/` when it has one, else a leading `.factory/` is
cut; walled when what is left is `holdout` or begins `holdout/`. A finding of the scenario-reviewer
is walled by who returned it, which `f` does not say: the loop that asks that reviewer passes
`holder`.

`converge(c)`: `c.holder` (boolean; absent is false) says the loop's fixer and arbiter may read
`holdout`, or that the script routes walled findings itself. False:

- `c.fix` and `c.arbitrate` are given only the open and advisory findings that are not `walled()`;
  when none of the open ones is left, the call is not made: the fix reads as `{ok: true,
  resolutions: []}`, the arbitration as no ruling;
- a walled finding stays open, never enters `disputed`, so no arbiter can dismiss it, and its
  claim is `{key, resolution: 'held', commit: ''}`;
- the verdict's keys, outcomes and reasons do not change: such a loop ends `blocked`, `cap`, or
  converges when the reviewer withdraws the finding. The decision that then opens shows the
  person the walled key and severity (`SP/topics/walled-findings.md`).

Why in `converge`: one rule for every loop, where `story.js`, `plan.js` and `ingest.js` would each
have filtered in its `fix` and its `arbitrate`; and `story.js`, which `prelude` may not edit,
passes test 10 at `prelude`'s landing. Why no verdict changes: `S/convergence.py::replay` reads a
pass with no fix record as no resolutions and takes the verdict from the last pass, so the tool's
rebuild still equals the script's.

Who passes `holder: true`: the toy's scenario loop; both loops of `spec.js` (the scenario loop's
fixer is the product-owner; the specification loop routes by `shown()`, which holds more than
`walled()` does, and `wf-spec`'s `wall::differential` adds "nothing `walled()` is `shown()`");
`wave.js` for its holdout loop (wave 4). Nobody else.

**The tie (s7).** The tool's one test of a holdout path is `steps._under_holdout`, an underscore
name; the test reaches it through public code: 40 location paths (plain, with `.`, `..`, `\`, and
absolute), each in one finding of a review record given to `verdicts.rebuild`; every key the tool
lists under `walled` is `walled()` in Node. One-sided: `walled()` is also true for an absolute
path.

**p14, worked.** Walled: category `holdout` with no location; `.factory/holdout/a`; `holdout/a`;
`holdout`; `/p/.factory/holdout/a`; `C:\p\.factory\holdout\x`; `specs/../holdout/a`;
`.factory/../holdout/x`. Not walled: `.factory/holdoutx/a`; `../holdout/a`; `''`; `f` `null`, a
string, an object with no `location` (none throws). A loop of cap 2 with an arbiter, pass 1
returning one walled and one plain blocking finding: `fix` sees the plain one alone; the walled
one's claim is `{key, resolution: 'held', commit: ''}`. Pass 2 returning the walled one alone:
neither `arbitrate` nor `fix` is called, one more pass runs, and the verdict is `blocked`, `cap`
with the walled finding in `blocking`. The same with `holder: true`: the base's calls, all
findings. Break: test the category alone; drop the filter.

### P4. `direct` in `story.js` (`prelude` to `story-rest`)

`prelude` builds `c.direct` (its 3.1, D1, p5). `story-rest` adds one member to the `converge({...})`
call of `review()` (its S4):

```js
direct: loop === 1 && Boolean(u.guidance) && (u.blocked || {}).kind === 'finding',
```

The fields hold at the base: `story_unit.build` sets `guidance` only while a `revise` stands, sets
`blocked.kind` from the deciding record, and holds `rounds_used` to the cap less one. Held by
`ST::a disputed finding is arbitrated and dismissed`, unchanged; proven by `sr::direct`. The
sentence `story-rest` adds to the Review part of `SP/workflows/story.md`: "A person's `direct`
gives the first loop exactly one more round: the arbiter is not asked."

**`sr::direct`, worked** (from `SP/tables/decision-kinds.toml`, "exactly one more round"; cap 3, a
finding the reviewer keeps open). A unit with `guidance` "fix the retry" and `blocked.kind`
`finding`, `rounds_used` 2: `review-adversary-l1-p1`, a fix, `review-adversary-l1-p2`, no
`arbitrate-l1` call; `blocked`, `cap` if the finding stays, delivered if it goes. The same unit
with `guidance` `""`, with `blocked.kind` `blocked`, or with `blocked` absent: the arbiter is
asked after pass 1, as at the base. A repair's loop 2 under the same unit: the arbiter is asked
(the member is false for every loop but the first). Break: pass `direct` in every loop.

### P5. The missing tool (`prelude` to every script)

`prelude` declares `notOnPath(r)` and `NOT_ON_PATH_SUMMARY` with the text of `SJ` lines 3764 to
3767, byte for byte. Its hunk H10 removes from `SJ` those two declarations and the four comment
lines above them (3760 to 3763); the uses in `SJ` then read the prelude's names. Held by
`ST::a missing tool ends the run at the survey`, `a missing tool at the close is named with its
remedy` and `a close error that carries the dictated name still gets the remedy`, unchanged. No
other file under `next/` names either (`git grep` at the base).

Every script uses the two names and declares neither; a script that declares one fails universal
test 1. So these go: `wf-plan` D9 and p3's comparison; `wf-ingest` D10's `lostTool` and
`LOST_TOOL` and their tie; the second half of `wf-spec`'s `tie::frame`; `wf-spike-discover`'s
`ls::not_on_path`. The rest of a script's head (the survey asked twice, classified before it is
adopted, the tier check, the close asked twice) is still written in each script after `SJ`'s.

### P6. The files of `story-rest` that `prelude` edits

`prelude` H1 (`SS`: `BACKGROUND_SENTENCES`, the three `config` values), H2 (`ST`: two tests) and H10
(`SJ`: P5). `story-rest` is cut After `prelude`, finds them in its base and changes none of those
statements. Line 199 of `SS` (`config: config || {...}`) is H1's alone.

### P7. The step names and tables each script owns

No two scripts share a table. New names, each with its one home: `test-defects-r<r>`,
`repair-<r>-again` (`SJ`); `PARTS`, `FIXES`, `STAGES`, the subject `scenarios` (`spec.js`);
`OUT_COLLECT`, `OUT_REGISTER`, `DATA_CANDIDATES`, `NAME` (`spike.js`, `discover.js`); `PLAN`,
`FIXERS`, `MODULE_CAP`, `RESERVED`, `WIDTH`, `GAP_FILES` (`ingest.js`). The corpus
`TH/cases/ordinary-commands.toml` is additive; the entry names are `wf-spike-discover-1` to `-6`,
`wf-spec-1` to `-8`, `wf-plan-1` to `-5`, `wf-ingest-1` to `-5`.

### P8. Rows of `SP/tables/step-methods.toml` (`prelude`, package B5, for three units)

`prelude` makes these with its spec edits; `python3 -B rewrite/tools/spec_lint.py` stays clean.

- `workflow = "plan"`, `stage = "review"` (WP-1): `agents = ["adversary", "architect"]`, `methods
  = ["review-stories", "arbitrate"]`, `note = "positional; the architect arbitrates at the cap;
  fixes by story-writer, method story"`.
- `workflow = "ingest"`, `stage = "synthesize"` (WI-3): `agents = ["codebase-analyzer",
  "architect", "architect", "product-owner", "security-reviewer", "product-owner"]`, `methods =
  ["ingest-synthesis", "architecture", "verification-assessment", "recover-contracts",
  "security-review", "domain-spec"]`, `note = "positional"`.
- `workflow = "story"`, `stage = "repair after a failed delivery"` (SR-2): `agents = []`, `methods
  = ["fix-findings"]`, `note = "by the kind's implement agent; repair-<n> and repair-<n>-again"`.
  A new row after it: `stage = "test-defects in a delivery round"`, `agents = ["test-writer"]`,
  `methods = ["test-fixes"]`, `note = "positional; test-defects-r<n>, once in a round when the
  repair returns blocked with test_defects; ends with vsdd gate red --refreeze"`.

### P9. The prelude's 400 hand-written lines

`tools/check.py` (`lint`'s file, not touched) counts every line of `PR` outside the two generated
blocks, comments and blank lines included. The base has 366, of which 54 are whole-line comments.
What goes into the prelude is decided here, not by the builder:

| Part | Lines, at most |
|---|---|
| `prelude` 3.1 as first planned (its prototype, fact 2) | 375 |
| P2: the named form and the label | 13 |
| P3: `walled`, and the filter and claim in `converge` | 10 |
| P5: `notOnPath`, `NOT_ON_PATH_SUMMARY` | 4 |
| Sum | 402 |

The sum can pass the cap by two lines; the rule below then applies. Stays in the scripts: the
rest of a script's head; the routing of `coverage` findings (P10); the allow-list `shown()` of
`spec.js`. If the count passes 400, whole-line comments that a spec topic
carries are cut, in this order and only as far as needed: the five above `emptyOf`
(`SP/topics/result-schemas.md`), the five `c.*` lines above `converge`
(`SP/topics/prelude-converge.md`), the four above `holdoutFindings`. No statement is dropped,
joined to another or moved to a script to fit, and the header's list of names stays whole. The
builder returns the count and what it cut.

### P10. `coverage` findings in `ingest.js` (`wf-ingest` D8)

`converge()` gives a finding for each item no reviewer checked: category `coverage`, owner
`test-writer`, the item in `spec_ref`. `FIXERS` has no test-writer, and a review whose unchecked
items were disputed by the script itself would spend its cap and close on something nobody
measured. So the review's `fix` routes such a finding by its item, a path of
`config.frame.items`: with a leading `.factory/` cut, an item that begins `analysis/` goes to the
codebase-analyzer, one that begins `specs/architecture/` to the architect, any other to the
product-owner; each gets its fix step with the method of `FIXERS`. The two prefixes are those of
the script's `ANALYSIS` and `ARCH`, already tied to `V/policy/artifacts.toml` by `lint::ties`. A chain's
validation (D5) is not touched: there every finding goes to the analyzer.

**`rev::routing`, worked.** One pass that leaves three items unchecked:
`analysis/codebase/module-core.md` is in the prompt of `fix-codebase-analyzer-l1-p1`,
`specs/architecture/overview.md` in that of `fix-architect-l1-p1`, `specs/product/BC-1.md` in that
of `fix-product-owner-l1-p1`; none is `disputed` by the script. An item `../x`: the product-owner.
A finding whose owner is `implementer`: no step, `disputed`, the note of D8. Break: `disputed` for
`coverage`; all to the architect.

### P11. The trap of universal test 1 (`wf-plan`, `wf-ingest`)

Universal test 1 refuses `/(^|\W)(require|process|fetch|module)\s*(\.|\()/` anywhere in a script
outside the stamped region, strings and comments included. `plan.js` names the module map and
`ingest.js` is about modules: a prompt, a summary or a comment that ends a sentence with "module."
or writes "module(s)" fails the test. Write "modules", "the module's file", "the module map", and
put another word between "module" and a full stop or a bracket.

## 3. What crosses to another group

Each is a need of this group's plans, with the promise the plan codes against. S1, S2 and S3 are
not given by any plan today.

### S1. Stages the survey and the checkpoint must judge without a step record (State: `survey-build`, or the unit the close names)

`survey-plan` D1 reads a stage from the name of a final `done` step record. In the new scripts the
last step of these stages is a clerk's relay, which leaves no record (`SP/rules/step-results.md`,
1), or a review loop, whose last pass may not be named for the stage without reading as done
whatever it found. Wanted, one predicate a frame:

| | Frame | The promise | Asked by | Until then |
|---|---|---|---|---|
| S1a | `plan` | `schedule` is done when the registered `plan` gate, measured now, passes and the plan closure holds `waves`; no step record | `wf-plan` N1 | The checkpoint answers `partial`; the run says M2 |
| S1b | `plan` | `review` is done when `verdicts.verdict(project, "", workflow="plan")` is `converged`; a cap opens `finding.plan`; the survey's `rounds_used` and `waived` are that verdict's | `wf-plan` N2, N4 | As S1a; each run has the whole cap |
| S1c | `spec` | `checks` is done when the `spec` gate passes, no step record; `review` is done when `verdict(project, "", workflow="spec")` and `verdict(project, "scenarios", workflow="spec")` each are `converged`, or `blocked` with reason `cap` | `wf-spec` N3 | `partial`; M4 |
| S1d | `spec` | `config.frame.ui`: the boolean `project.ui`. `config.frame.scenario_rounds_used`: an integer from 0. `done` gains the names in `data.covers` of every final `done` record named `intake` once `-retry<n>` is cut | `wf-spec` N2, N4, N5 | **Every fresh `spec` run stops `blocked` at its ux stage (R7, M3)**; 0; `survey-plan` D1 as built |
| S1e | `ingest` | `review` is done by S1c's rule over the verdict of the run's subject at perimeter `spec`, cap 2; `config.frame.items`: the review's items, a list of state-relative paths as `gate_spec.items` gives them; the packet rows of WI-1 | `wf-ingest` N2, N4 | No item is reviewed; `partial` |
| S1f | `discover`, `spike` | A scan closes with decision `ideas` though no step record is named `register`: that step is a clerk's relay. A `spike` run's checkpoint answers `ok` true though the run leaves a ledger entry and no step record | `wf-spike-discover` WSD-4 | A scan: `partial`. A spike: its status is the finding's (its D2), so only `ok` false would show |

`blocked` with `cap` counts as done for `spec` and `ingest` because `SP/topics/convergence.md`
says so: "findings still open at the cap are listed in it as open issues". `survey-build` 3.2
plans the opposite for every frame of `survey-plan` D8 ("closes only with the verdict
`converged`"): the close settles which, with S1.

Provided already, by `survey-build` 3.5: `worktrees.unit_tree(root, workflow, subject)` returns the
project root for `spec`, `plan` and `ingest`, so a located finding of those runs is stored and not
refused `step-results/tree_unknown`. `wf-spec` N7, `wf-plan` N3, `wf-ingest` N3; held in each
`X/test_survey_build__wf_<x>.py`.

**The cross tests.** `X/test_survey_build__wf_{spec,plan,ingest}.py` are written in every case, with
the `unit_tree` part alone: one located finding of the script's review step, sent through
`run_hook`, is stored. The stage-done part (a real survey, the dumped records stored, a real
checkpoint that closes) is added to the same file only if `wave-3/ORDER.md` section 6 lists S1 for
that frame when the unit is cut. `X/test_survey_build__story_rest.py` is written only if S2 is
listed.

### S2. The `story-unit` schema (State: one editor this wave)

`flags-story` plans `review_items` there; `story-rest` needs `spike_findings`; `../SHARED-FILES.md`
allows one editor of a shipped schema a wave (`REVIEW-state.md` WG3-state-11 proposes `flags-story`
as the editor and `survey-build` as the one that fills `spike_findings`). Wanted of that editor,
both properties optional (not in `required`), so that `UT`'s `storyUnit()` and `SS.unit()` stay
valid without them:

- `review_items`: as `flags-story` section 2 words it;
- `spike_findings`: an array of `spike-finding` objects, "The findings of the closed named spikes
  a person ran for this story's `blocked` decision; empty when there are none". `story_unit.build`
  fills it (`story-rest` N1): the findings of the closed named spikes whose `done` request names
  this story's `blocked` decision, each only where its entry's `read_deny` covers every agent row
  the story dispatches (`spikes.covers`); else `[]`.

Until then `story.js` reads an absent key as no finding and adds no sentence (`sr::found`); if
the close does not list S2, `story-rest` strikes its S3, D7 and the rows marked N1.

### S3. An attached runner of a named spike (Rules: `spike-walled`, or the unit the close names)

WSD-1 of `wf-spike-discover` and SW-4 of `spike-walled` are one defect: after `vsdd spike open
--name <n> --run <id>` attaches a second agent to an open named entry, `spikes.spike_entry` finds
no entry for that agent, so `spike-bounds` blocks its writes into `.worktrees/spike-<n>/` and its
`spike record --id <id> --increment`. The promise: after an attach, the attached agent is found
(`_attach` sets the entry's `agent` to the attaching agent and keeps the creator in `sessions`, as
`REVIEW-rules.md` WG3-rules-3 proposes; or `spike_entry` and the hook's carrier read the `sessions`
of an open named entry), and both calls pass. `spike-walled`'s own O6 needs the same. Until then a
later session's increment ends with the runner reporting the block; a person continues by hand in
the worktree, or closes. If the close gives the fix to `spike-walled` and cuts `wf-spike-discover`
After it, the content of the cross test goes into `rp::second_session` instead, which then runs
in the unit's own runs.

### S4. F-ITEMS in `story.js` (to State: `flags-story` N1)

`story-rest` provides, in `SJ` (its S5, S6): `flagItems` starts as `u.review_items || []` and
becomes `g.metrics.flags.review_items` of each passing green entry `takeGreen` returns, when that
is an array; each pass's prompt names `items` and `flagItems` in its "Account for each of"
sentence; a `flagItems` entry is covered only when a review record of the pass marks it `checked`,
else it is in `coverage_missing`. With no flag item, the base's behaviour, statement for statement.
`flags-story` writes `X/test_flags_story__story_rest.py` as it planned, takes no hunk in `SJ` and
needs no After on `story-rest`.

In `SJ`, exactly. Added above `takeGreen`: `let flagItems = Array.isArray(u.review_items) ?
u.review_items.slice() : []`; added inside `takeGreen`'s `if (g)` block: when `g.metrics &&
g.metrics.flags && Array.isArray(g.metrics.flags.review_items)`, `flagItems` becomes that array.
Changed (story-path statements S5 and S6 of `story-rest`): in the review prompt,
`${items.join(', ') || 'nothing'}` becomes `${items.concat(flagItems).join(', ') || 'nothing'}`;
`coverage_missing: items.filter((item) => !covered(item))` gains `.concat(flagItems.filter((item)
=> !rs.some((r) => ((r.data && r.data.coverage) || []).some((c) => c.item === item && c.state ===
'checked'))))`. An acceptance criterion is still covered by the adversary's row in any state but
`skipped`; a flag item only by `checked`, in any lens's record (`flags-story` 3.5). A value that
is no array is read as no item: the tool's verdict counts the items again and delivery refuses
without them (`flags-story` 3.5), so nothing passes on the script's reading. The sentence
`story-rest` adds to the Review part of `SP/workflows/story.md`: "While flags are on each pass
also accounts for the flag items the unit and the green result name, and only `checked` covers
one."

**`sr::flag items`, worked.** A unit with `review_items: ['flag-off:k']`: pass 1's prompt names
`flag-off:k` after the criteria; the adversary marks it `not_checkable`: the pass has a coverage
finding for it and the review does not converge on that pass; marks it `checked`: converged. A
green entry of a fix step with `metrics.flags.review_items: ['not-a-flag']`: the next pass names
`not-a-flag` and no longer `flag-off:k`. A unit with no `review_items` and green entries with no
`metrics`: every prompt and verdict equal `clean`'s. `review_items: 'x'`: no item. Break: count
`not_checkable`; read the adversary's record alone.

### S5. `metrics.items` of `vsdd gate spec` (Gates: a hunk in `gate-plan`'s file)

`wf-spec` H1, in `G/gate_spec.py::measure`: the result's `metrics` gains `items`, an object: for
each key of `PARTS` in scope (with `--only <part>`, that key alone; `scenarios` only for a caller
that may read `holdout`) the list `gate_spec.items(project, "spec", <key>)`; a key whose list is
`None` is left out; `--only flags` gives `{}`. `flags-plan` adds a row to `CHECKS` and `--only
flags` in the same file: other statements, either order.

### S6. `P/methods/discovery.md` (the file of `agents-analysis`, wave 2)

`wf-spike-discover` adds one sentence to its Result: "A synthesis also returns `candidates` in
`data`: one `{title, summary}` an idea, in the order of `## Candidates`, at most 12, a summary of
at most 600 characters." Without it universal test 6 fails `discover.js`.

### S7. `C/dispatch.py` and `S/survey.py` (`prelude` H5, H6)

`../SHARED-FILES.md` closes `C/dispatch.py` after `config-set`; H5 (one `elif` in `empty_of`) needs
the exception written into that row. `S/survey.py` is edited by three units of the wave: `prelude`
H6 (`_empty`) first; `survey-build` After it (its rewrite of `run_survey` keeps `_empty` and
`_empty_config()`); `team-sync`'s place is the State group's to say.

### S8. Governed delivery (Gates: `delivery-governed`, as `../ORDER.md` 6 lists)

As `SP/commands/story-deliver.md` gives it: `awaiting_merge` is `ok: true`, exit 0, `needs_person`
one of `protected_path`, `dependency`, `configured`, `pr` the link, or `""` in local mode;
`refused` with `needs_person` is gone (its 3.7). `X/test_delivery_governed__story_rest.py`,
written by `story-rest`.

### S9. Other statements the group relies on

`spike-walled` D2, D3: P1's exemption. `origin-verdict`: its list of run commands holds `idea
register` and `discover collect` without `--run`, and `gate spec`, `plan schedule`, `gate ingest`,
`survey` and `checkpoint` for the five new workflows. `team-claims` reads `config.CLOSE_RESERVE`
(`prelude` 3.4). `wf-wave` (4) passes `s.config.holdout` and `holder`.

## 4. Build order

1. `prelude`, after `origin-manifest` of wave 2. It changes what the other five are tested by.
2. Then, at the same time, each After `prelude`: `story-rest`, `wf-spike-discover`, `wf-spec`,
   `wf-plan`, `wf-ingest`. Their own files do not overlap; they share the additive corpus and the
   generated regions.
3. Other Afters, from wave 2: `story-rest` after `delivery-pr`, `spike-bounds`, `agents-analysis`;
   `wf-spec` after `survey-plan`, `gate-plan`, the six agents units, `verdicts-rest`, `rules-order`;
   `wf-plan` after `schemas`, `survey-plan`, `gate-plan`, `agents-architect`, `agents-reviewers`,
   `agents-analysis`; `wf-ingest` after `survey-plan`, `baseline`, `schemas`, the six agents units;
   `wf-spike-discover` after the units of its 4.2.
4. No unit of the group has to wait for `survey-build`, `spike-walled`, `flags-story`, `flags-plan`
   or `delivery-governed`: each need is a cross test or a stated limit. The close may still cut
   `wf-spike-discover` After `spike-walled` (S3).

## 5. For the planning close

- **`paths.txt`, sanctioned hunks.** `prelude` H1 `TW/story_scenario.mjs`, H2 `TW/story.test.mjs`,
  H10 `WF/story.js` (owner `story-rest`); H3 `P/agents/clerk.md`; H4 `T/lint/test_agent_files.py`;
  H5 `C/dispatch.py`; H6 `S/survey.py`; H7 `V/config.py`; H8 `P/schemas/survey.schema.json` with
  `U/fixtures/schemas/survey/valid_minimal.json`; H9 `U/test_schemas_widen.py` and the
  `survey-plan` tests that pin a refusal's `config == {}`. `wf-spec` H1 `G/gate_spec.py` (S5).
  `wf-spike-discover` `P/methods/discovery.md` (S6).
- **`../SHARED-FILES.md`.** The row "Commands": the exception for `prelude` H5 in `C/dispatch.py`.
  The row "Hand-written `workflow-lib/`": unchanged; P2, P3 and P5 are why nothing is owed after
  `prelude`.
- **`wave-3/ORDER.md`.** Section 4 above; the order in `S/survey.py` (S7); the story-path
  statements: `prelude` section 2's table, with `converge`'s `c.fix` and `c.arbitrate` calls and
  H10; `story-rest` S1 to S6.
- **Promises to list or to hand on** (section 6 of `ORDER.md`): S1a to S1f and S2 (to `survey-build`
  and the editor of `story-unit`, or to a named unit of wave 4); S3 (to `spike-walled`, or to a
  named unit); S4 (provided by `story-rest` to `flags-story`); `survey-build` 3.5 to the three
  `wf-*` units. And the conflict under S1 between `survey-build` 3.2 and
  `SP/topics/convergence.md` on a `spec` review at its cap. If S1 goes to wave 4, each of
  `SP/workflows/{spec,plan,ingest,discover}.md` gets, with its unit's spec edits, the sentence
  "Until the survey judges this workflow's last stages without a step record, a finished run ends
  `partial` and says so."
- **Cross tests.** `X/test_delivery_governed__story_rest.py`; `X/test_survey_build__wf_{spec,plan,
  ingest}.py` (the `unit_tree` part always); `X/test_verdicts_rest__wf_plan.py`;
  `X/test_flags_story__story_rest.py` (`flags-story` writes it); conditional:
  `X/test_survey_build__story_rest.py` (S2), `X/test_spike_walled__wf_spike_discover.py` (S3).
  Struck: `X/test_prelude__wf_spike_discover.py`.
- **Findings for the ledger**, written by the builders: `prelude` F1 to F6; `story-rest` SR-1,
  SR-3, SR-4; `wf-spike-discover` WSD-1 to WSD-5; `wf-spec` WS-1, WS-3 to WS-5; `wf-plan` WP-2,
  WP-3; `wf-ingest` WI-1, WI-2, WI-4. Taken inside the wave and no longer findings: SR-2, WP-1,
  WI-3 (P8); WP-4, WI-5 (P5); WS-2 (S5); SW-1 (P2). WS-1 and WSD-5 stay, narrowed to what is left
  of a script's head once the missing tool has its home.
- **A departure to know of.** To keep two plans under their size, text that was in them stands
  below, unchanged, and the plans cite it: the eleven worked rows of `prelude`'s test p2 (section
  6); the four replacement sentences of `story-rest`'s `AU-S2-01` and the text of its finding SR-1
  (section 7).

## 6. `prelude` p2: `gated()` with `each`, worked

From `SP/workflows/feature.md` (story-draft, Gate), `CL-R3` and E4 of `prelude` 3.1. P: passed,
with its unit in `data.units`.

| # | Attempt 1 | Attempt 2 | Result |
|---|---|---|---|
| 1 | S-1 P, S-2 P, two digests, nothing missing | - | `done` |
| 2 | no entry | no entry | `blocked`, "no gate result was returned" |
| 3 | S-1 P, S-2 fails | S-2 P alone | `blocked`: "S-1: no gate result this time" |
| 4 | S-1 P, S-2 fails | S-1 P, S-2 P | `done` at `-retry1` |
| 5 | S-1 fails, then S-1 P | - | `done` |
| 6 | S-1 P, then S-1 fails | the same | `blocked` |
| 7 | S-1 passed, no unit | the same | `blocked` |
| 8 | S-1 P listing `{need: 'ci'}`, S-2 P listing nothing | - | `done` |
| 9 | S-1 P, no `metrics.missing` | the same | `blocked`: "unknown" |
| 10 | S-1 P, `['harness']` | the same | `blocked`: "the route still needs: harness" |
| 11 | `S 1é` P and `../x` P | - | `done` |

## 7. `story-rest`, `AU-S2-01` parts 1 to 4: the sentences of `SP/workflows/story.md`

Spec text only; `story-rest` makes these four replacements.

1. "The red gate passes ... [[command:gate-red]]." becomes "What the red gate requires and freezes
   is [[command:gate-red]]."
2. "The green gate passes ... for the head." becomes "What the green gate requires is
   [[command:gate-green]]; the script reads `diff_patch`, `test_output` and, with `--since`,
   `changed_files` from its result."
3. In "Fixing a frozen test", from "The green gate would then fail" to "on the head commit."
   becomes "Its fix step ends with the re-freeze ([[command:gate-red]], Re-freezing)."
4. Details 1 and 4 become "The verdict's binding after a rebase or a repair, and what delivery
   never does, are [[command:story-deliver]]; after a repair the review loop runs once more with a
   cap of 2 over the new commits."

Part 5 is the same change in the other workflow files: `spec.md` (`wf-spec`) and `plan.md`
(`wf-plan`) in this wave; `wave.md`, `verify.md` and `feature.md` with their units (W3, W7, W6).
The two of this wave, spec text only; a sentence the command file does not hold stays where it
is and is reported:

- `SP/workflows/spec.md` (`wf-spec`): "References between artifacts are checked for existence by
  `vsdd gate spec` and at approval, not when a draft is written, so contracts may name subsystems
  that the architecture stage has yet to write." becomes "What `vsdd gate spec` checks, and when,
  is [[command:gate-spec]]; a draft is not held to it, so contracts may name subsystems that the
  architecture stage has yet to write."
- `SP/workflows/plan.md` (`wf-plan`): in "schedule and readiness" the bullet "Produces: ..."
  becomes "Produces: the wave schedule, the scenario assignment, the plan gate result, the
  baseline check and the estimate, as [[command:plan-schedule]] defines them."; in "Readiness" the
  last paragraph, "The plan gate checks coverage and shape in code: ... or a recorded reason.",
  becomes "What the plan gate checks is [[command:gate-plan]]."

**SR-1** (a finding of `story-rest` for package A4, with its text; also moved here unchanged).
`P/methods/fix-findings.md`, Do not: "...or `test_defects` in the implement stage and in a
repair"; step 5 gains "A frozen test that must change: resolve and stage what is yours, then
`blocked`, listing it in `test_defects`". `P/methods/test-fixes.md`, When: "...or, in a delivery
round, of a frozen test a merge changed".
