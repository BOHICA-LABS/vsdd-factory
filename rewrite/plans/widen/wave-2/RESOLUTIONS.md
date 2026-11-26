# Wave 2: resolutions of the planning close

The integrating step of `rewrite/workflows/widen-plan-close.js` (Fable), 2026-11-26, on trunk
`4ee27b22` (`next/`) and `77ed400f` (`rewrite/`). One line per finding of `REVIEW-cross-groups.md`
(section 1) and one per finding of a group review that its integrator did not settle (section 2).
Then the lists the orchestrating session acts on: what is its own to do (3), the spec pass (4), the
probes owed before a unit is cut (5), the questions for the user (6). Section 7 says what changed in
`../ORDER.md`, section 8 what was written.

"Fixed" means the plans, `ORDER.md` and `paths.txt` of this directory now say it. Nothing under
`next/`, `rewrite/spec/`, `rewrite/tools/` or the ledger was written.

**What changed in the order of work.**

- Seam 2 has a task of six items (`ORDER.md` 3) and stands below every unit of the wave but
  `delivery-pr`. Beyond the cross review's proposal it changes one test of `T/lint/test_build.py`,
  which pins the two-sided mapping check and would have turned the seam's own check red.
- A twenty-ninth unit, `survey-story`, holds the story-path part cut out of `survey-plan`. It has
  a plan (`survey-story.md`), a row in `ORDER.md` 2, its lines in `paths.txt`, and takes HC-3.
- Five units wait for the first real run and its fix round: `rules-order`, `jobs-rest`,
  `origin-manifest`, `verdicts-rest`, `survey-story`. No agent unit goes on the stack before that
  fix round, which carries the `toy-build.js` line.
- One story-path rule for every unit (`ORDER.md` 1): four units change a statement of story-path
  code before the run, each listed and held by a named test that passes unchanged. `hook-core` is
  not held for the run, so `artifacts-rule`, `spike-bounds`, `rules-secrets`, `flags-core` and
  `importer` are not either.
- `hook-core` no longer waits for `observe`. `jobs-rest` and `origin-manifest` come After `doctor`.
  `flags-core` comes After `config-set` and `artifacts-rule`; `importer` After `baseline` and
  `flags-core`; `status` After `team-core` and `survey-plan`; `wave-checks` After `gate-wave`.

## 1. The findings of the cross review

| Id | Severity | Outcome | What was done |
|---|---|---|---|
| WC2-1 | major | fixed | `ORDER.md` 3 is seam 2's task, items 1 to 6, each with its file, its change, its test and its break. (1) `LITERAL_NAMES` gains seven names and `NON_PRELUDE_SCHEMAS` fourteen, `work-claim` and `workflow-launch` among them; `_mapping_problems` becomes one-sided. Added to the review's text: `T/lint/test_build.py::test_mapping_without_a_shipped_file_is_an_error` asserts the two-sided form today and becomes its opposite. (2) `check.DESIGN_SCHEMAS`, the 51 names; `schemas_are_the_single_source` holds `shipped <= DESIGN_SCHEMAS`. (3) The relayed tuple gains its two names and skips an unshipped one. (4) `GATES`, thirteen names, in `evidence_write`; the schema's description. (5) The agent tables of `AF`, as `RA` SA gives them, built on the `AF` the base holds. (6) Eight corpus entries with callers, `where` and the literal run id `r-1`. The new test files are named for the seam (`T/lint/test_seam_2_schema_names.py`, `U/test_seam_2_gate_list.py`). `paths.txt` has its nine lines; `schemas` cites the item for its need N1. For the orchestrating session: `SHARED-FILES.md` gets the count 51 and an owner for `workflow-launch` (section 3) |
| WC2-2 | major | fixed | `importer` 3.4: `BL.create(W, "import", head=..., release_tag=..., contracts=<the ids imported as draft>)` writes the baseline and pages the ids; the `closure_update` sets `state`, `closed` and `proven`, no more. A1 reads the ids through `BL.read(...).contracts`; its finding F4 is withdrawn. `RS` P4, P6 and the line of `X/test_baseline__importer.py` in `RS` 3 are corrected, and `ORDER.md` 6.1 states P5 and P6 in `baseline` 3.2's signature. `proven` stays a closure key: the properties are a few dozen |
| WC2-3 | major | fixed | One sentence in the three methods, promise P-READY of `ORDER.md` 6.1: "`ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names." `agents-reviewers` R10 carries it for `holdout-eval` and `ui-review` (t4 pins R10 whole); `agents-support` adds c4 to step 1 of `methods/demo.md` (`L::pinned`). `jobs-rest`'s "Changed promises" names the three methods as callers and its new `cli::callers` holds the sentence in each file that is on disk |
| WC2-4 | major | fixed | `ORDER.md` 1 has the one rule and the list: `hook-core`'s five statements, `status`'s `_release` call, `survey-plan`'s R1, seam 2's condition in `evidence_write`, each with the story-path test that passes unchanged. The three plans cite it; `hook-core` no longer says "or holds the unit". Insertions and keywords with today's default are named there as accepted additions. A changed statement a reviewer finds outside the table is a finding against `ORDER.md` |
| WC2-5 | minor | fixed | `hook-core` drops its After on `observe` (`../ORDER.md` keeps `session-rules` alone). The hunk in `U/test_observe_event_types.py` is `hook-core`'s only when `observe` is below it at the cut (its `hunk` line stays for that case); else `observe`, whose file it is, writes the test with no exemption when it is cut above `hook-core`, or drops the exemptions in the round that stacks it there (`ORDER.md` 8) |
| WC2-6 | minor | fixed | `status` takes `WR-records-locks-6`, `-7` and `-C2-1` as findings it fixes: a row in its section 2, a row in section 6, a row in section 7, each citing `ORDER.md` 9, which holds the hunk (one `except GitError` in `_push`, `git_fault` gone, the docstring of `_rc_push_command`) and the five tests with their breaks. `team-core` keeps hunk H and the `[team]` case of `push_paths` and says where the rest went. Both have their `hunk` lines in `paths.txt`, `status` above `team-core`. `status` is 27,963 bytes: paid for by dropping D13 (a pointer), the stale watchdog sentence and a note of what wave 1 handed on |
| WC2-7 | minor | fixed | HC-3's taker is `survey-story`: `status` has no room, and `survey-story` already adds a row to `status`'s table. Its plan, 3.3: `S/status_rule_errors.py`, a rule with three or more `rule.error` events in the two newest daily files gives the problem `rule_errors` and one briefing line. `hook-core` 1.3 and section 6 and `status` section 6 name the taker. For the ledger: section 3 |
| WC2-8 | minor | fixed | `team-core`'s outcome for `D33-22` reads "remainder for M1: 2, 3"; `doctor`'s `team.pending` line stays the placeholder until `team-sync` (`ORDER.md` 6.2, R6) |
| WC2-9 | minor | fixed | `jobs-rest` takes JR-4 as the Row R-CURL of `ORDER.md` 6.2: `V/doctor/checks_jobs.py` with `Check("machine.curl", "machine", "vsdd.doctor.checks_jobs:curl")`, `warn` when `env.probe_tool()` is `None`, never `fail`; its test `cli::doctor_curl`. `jobs-rest` is After `doctor` (`../ORDER.md`), owns the module and has a `hunk` line for `V/doctor/table.py`; `doctor` 3.2 and section 6 name it |
| WC2-10 | minor | fixed | `agents-analysis` D4: "the path relative to the codebase root exactly as `git ls-files -z` gives it, never in git's quoted form". `ORDER.md` 6.1 states it as P28 with `X/test_baseline__agents_analysis.py` |
| WC2-11 | minor | fixed | (1), (2) P4 and P5 of `ORDER.md` 6.1 are in `baseline`'s words; `RS` P3 and P6 are corrected. (3) `gate-plan` 5.4 checks `severity` against `surveys.feature.SEVERITIES`, so the list has one home; `survey-plan` drops `plan_ready` from what it promises `gate-plan` (it stays a function of its own). (4) `survey-plan` D8: a close drops the evidence of each gate the frame measured under the gate's own name, `spec`, `plan`, `ingest` |
| WC2-12 | minor | fixed | `delivery-pr` 1.3: "two functions and one keyword (3.4), one handler row and one control function (3.6)". `paths.txt` has `doctor`'s three hunks; `ORDER.md` 6.3 names them |
| WC2-13 | minor | fixed | `schemas`' sentence for `result-schemas.md` gains "except a field a script reads, which stays in `data` and is named in the method's Result until a schema types it (`S5P-N2` part 3)"; its D8, the row of 1.3 and open question 1 name the five fields. The question is now for the user (section 6, question 23) |
| WC2-14 | minor | fixed | `origin-manifest` edits nothing of the hand-written prelude: on "differ" it sets `ASCII_ONLY` and returns the need, or finds the change on its base when round 9 ran the probe first. The four places are named by their text. `paths.txt` has no such hunk. Section 3, item 2 |
| WC2-15 | minor | fixed | `ORDER.md` 7, rules 4 to 7: no new ruff finding; the lint contract of `lint.md` 3.2; a failure that `lint`, `doctor`'s selftest or `observe`'s T14 finds in another unit's file is that unit's fix round, reported and not edited; a break names no real command. `agents-architect`'s L7 break is `vsdd nosuch`; `lint` section 4 cites the rule |
| WC2-16 | minor | fixed | `survey-plan` 5.1 gains the row: a `data` key a packet row reads that is absent or of another type gives the line "the <step> step returned no <field>", never an empty section; T17 holds it |
| WC2-17 | minor | fixed | The markers form. `RS` 2's sentence now names only `FR/` for "one new module, no edit" and says a row of `status`'s table is a module and one line between the markers; `ORDER.md` 6.2, R5. For the orchestrating session: `S/status_report.py` on the additive list (section 3) |
| WC2-18 | minor | fixed | Accepted as planned: two readers of a story's method, tied by `gate-plan`'s T3. GP-7 is in `ORDER.md` 9 for `close-out` with the fold; `gate-plan` section 6 names the taker. The ledger entry: section 3 |
| WC2-19 | minor | fixed | `ORDER.md` 5 has the table. `delivery-pr` already records `S4R-delivery-C2-1` `left-for-builder` for `close-out`. `D33-1`: the triage gains `config-set`'s part. `D36-14` moves to `origin-manifest`; `doctor` writes no outcome for it. `XF2`: `doctor` partial (T1's Node line), `lint` partial (B0's sentence). `P3BLD-24`: `agents-product`, partial. `S5P-N7`: `agents-analysis` (A3) and `spike-bounds` (H8), the remainder `story-rest` and E2. `PR4-2` part 3: built by `agents-support`, said in `jobs-rest`'s outcome. The handed findings are in `status`, `schemas` and `rules-order` (WC2-6; `ORDER.md` 9). The triage file itself is the orchestrating session's (section 3) |

## 2. The findings the groups left open

What each group's integrator did is in `RESOLUTIONS-<group>.md`; this is what the close added.

| Id | Outcome | What was done |
|---|---|---|
| WG2-state-11 | fixed | `artifacts-rule` D4 already places a kind with a `stem` cell by `kind.id_of(rel)` (`RR` WG2-rules-6, written after the state group's file). `ORDER.md` 6.1 states both sides as P13 |
| WG2-state-16 | fixed | `gate-plan` imports `surveys.feature.INTENTS` (its 3.5) and now `SEVERITIES` (5.4), and takes "delta or full" from `plan_scope` (its D3). P3 of `ORDER.md` 6.1; `X/test_schemas__gate_plan.py` ties the three |
| WG2-state-23 | fixed | `paths.txt` names every row and hunk: `flags-core`'s changed cells in the three policy tables, both hunks of `store_step`, the corpus entries. The additive list is the orchestrating session's: `TH/cases/ordinary-commands.toml`, `V/doctor/table.py` and `S/status_report.py` join it; the two policy tables stay out, because `flags-core` changes cells there (section 3) |
| WG2-rules-7 | fixed | A `hunk` line for the corpus file for each unit that adds entries (`ORDER.md` 6.2, R4). The additive list: section 3 |
| WG2-rules-8 | fixed | The limit is in `ORDER.md` 7 and the hand-on in `ORDER.md` 9 (`rules-bash`: a named hunk in `R/secrets.py`). The sentence for the `H/shell.py` row of `SHARED-FILES.md` and the H2 ledger entry: section 3 |
| WG2-rules-9 | fixed | `ORDER.md` 6 and 8 and the After cells of `../ORDER.md`: `rules-order` After `hook-core`, with `status` and `verdicts-rest` by promise (P29, P30); `artifacts-rule` After `walls-write`; `rules-secrets` After `auto-allow`. Not taken: `hook-core` After `observe` (WC2-5) |
| WG2-rules-11 | rejected | As the group decided: a project root whose `.git` is a file is not a layout the product runs in |
| WG2-rules-14 | fixed | `rules-secrets` has `hunk` lines for `H/registry.py`, `R/auto_allow.py`, `TH/cases/auto-allow.toml`, `TH/test_auto_allow_inputs.py` and `rewrite/spec/rules/auto-allow.md`; `ORDER.md` 6.2, R1, says the `auto-allow` row is changed in place. Its section 8 reads "granted" |
| WG2-rules-17 | needs-a-person | Probe 1 of section 5, before `spike-bounds` is cut |
| WG2-rules-19 | fixed | `hook-core`'s five changed statements are accepted in `ORDER.md` 1 (WC2-4); the unit is not held for the first real run |
| WG2-gates-1 | fixed | Seam 2, item 4 (WC2-1) |
| WG2-gates-6 | fixed | `importer` 3.4 (WC2-2) |
| WG2-gates-12 | fixed | `verdicts-rest` is among the units that wait for the first real run, in `../ORDER.md` 3 and 4 and `ORDER.md` 1; its lines are in `paths.txt` |
| WG2-gates-20 | fixed | GP-8's sentence is item 1 of the spec pass (section 4); `route` is in `GATES` |
| WG2-gates-23 | fixed | The takers are in `ORDER.md` 9; the ledger entries are the orchestrating session's (section 3) |
| WG2-gates-26 | fixed | `agents-analysis` D4 (WC2-10) |
| WG2-gates-27 | fixed | `paths.txt` has each gate unit's files and hunks; `ORDER.md` 2 and `../ORDER.md` 4 the After cells; seam 2 adds the group's corpus entries |
| WG2-agents-1 | fixed | Seam 2, item 5; `lint` edits only E1 and E2 of `AF` (WC2-1) |
| WG2-agents-2 | fixed | Seam 2, item 5 (e) and (f); `lint` dropped E3, E4 and its T28, T29 (`RT` WG2-tools-8) |
| WG2-agents-3 | fixed | Decided by the orchestrating session: the fence's owner changes the line of `toy-build.js` in the fix round after the first real run. The exact line is in section 3, item 1; `ORDER.md` 8 keeps the agent units off the stack until then |
| WG2-agents-5 | fixed | The After cells of `RA` SD are in `../ORDER.md` 4 and `ORDER.md` 2; the needs in `ORDER.md` 6.3 |
| WG2-agents-6 | fixed | `schemas`' sentence (WC2-13); `survey-plan`'s packet rows read `data.feasibility.issues` and `data.recommended` and say so when a key is absent (WC2-16); P26 |
| WG2-agents-11 | fixed | `paths.txt`: `AF` is `lint`'s with a `hunk` line for seam 2; no agent unit has a line for it |
| WG2-agents-12 | fixed | `AF.section` is seam 2's (item 5 g); `lint` publishes `grant_parts` and `stamping_sources` (`RT` WG2-tools-8) |
| WG2-agents-13 | fixed | `hunk` lines for the corpus file for `agents-analysis`, `agents-support` and `agents-architect`; the additive list: section 3 |
| WG2-agents-14 | fixed | The spec hunks of `RA` 3.7 are in `paths.txt`, no agent spec file twice: `research-and-browser-tools.md` is `agents-analysis`', `agent-file.md` `agents-support`'s |
| WG2-agents-19 | needs-a-person | Probe 2 of section 5 |
| WG2-tools-6 | fixed | In the plan; the two edits (`WHOLLY_GENERATED`, the "Generated text" row) are section 3, items 4 and 6. `paths.txt` has the manifest as a generated file any unit may rebuild |
| WG2-tools-7 | fixed | `prelude` (3) comes After `origin-manifest` in `../ORDER.md` 4; the `SHARED-FILES.md` row: section 3 |
| WG2-tools-12 | fixed | In the plan; the sentence for `ORCHESTRATION.md` 3: section 3, item 4 |
| WG2-tools-14 | fixed | The row-adders of `doctor`'s table are `ORDER.md` 6.2, R6 and R-CURL; JR-4 is `jobs-rest`'s (WC2-9). The words for the `hub-state` row of `../ORDER.md`: section 3 |
| WG2-tools-18 | needs-a-person | Question 21 of section 6 |
| WG2-tools-25 | fixed | `paths.txt` has the three units' lines, the Afters are in `../ORDER.md` 4; the additive list: section 3 |

## 3. For the orchestrating session

1. **The fence, `next/tests/workflows/toys/toy-build.js`.** At `4ee27b22`, line 3803: `{ phase:
   'Scenarios', method: 'evaluate', data: S_HOLDOUT_DATA })` becomes `{ phase: 'Scenarios', method:
   'holdout-eval', data: S_HOLDOUT_DATA })`. In the fix round after the first real run, on the
   trunk, before any agent unit is stacked. The uncommitted tree of the main checkout already
   carries this line. `agents-reviewers` writes the one finding (B5).
2. **The prelude's four non-ASCII places,** only if the probe of `D36-16` (section 5, probe 11)
   answers "differ": in `next/workflow-lib/prelude.js`, `// workflow-lib/prelude.js —` and
   `*.schema.json —` (the dash becomes `--`), `` `${subject} · ${name} #${n}` `` and `` `${subject}
   · ${name}${n > 1 ...` `` (the middle dot becomes `-`), then `tools/build.py`; first `grep -rn
   '·\|—' next/tests/workflows` for a label a test pins. Before `origin-manifest` is cut.
3. **Seam 2.** Cut and run it (`ORDER.md` 3). The first real run's fix round adds
   `VSDD_NOT_ON_PATH_RULE` and its test to `AF` and one Rules bullet to each agent file: if seam 2
   is cut before that round is on the trunk, the replay meets it in `AF` (two additions apart),
   and item 5 keeps both. The six agent plans are corrected for the new bullet at their cut
   (`ORDER.md` 7, rule 8: `agents-reviewers` t1 pins "at most eight Rules bullets").
4. **`rewrite/tools/` and the process files.** `unit.sh` (its check command, line 104) and
   `../ORCHESTRATION.md` 3 run `tools/check.py static` (the base ignores the word; above `lint`
   the bare command runs `tests/cross` too). `ORCHESTRATION.md` 3 also gains: "A reviewer's break
   copy is a `git clone --local` or a detached worktree, never an `rsync` copy: one check fails
   outside a work tree" (`lint`'s changed promise 2). `REVIEW-CHECKLIST.md` 3: the default ruff
   rule set over the unit's files, no finding in a new file and none added in an edited one.
   `rewrite/tools/resolve_generated.py` and `proto/`: `next/plugins/vsdd-factory/py/vsdd/hooks/workflow-scripts.toml`
   joins `WHOLLY_GENERATED`, before `origin-manifest` is cut.
5. **`../ORDER.md`.** Changed by this close: section 7 below. Left to you, because it is a new row
   and not a move: the row of `survey-story`, with the counts (29 units in wave 2, 95 in all) and
   its name in the wait list of section 3:

   | `survey-story` | S3, S4 | The story-path part of `survey-plan` (`wave-2/survey-story.md`): `amend` and `open-spike` settled, the story held while its request is active; a stale approved specification opened again by `survey story`; the story checkpoint's push through `survey-plan`'s checkpoint table; route rows 10, 12, 14's clause and the spike line; two rows of `status`'s table (`spec_stale`; the rules with repeated `rule.error` events, HC-3) | `S/surveys/push_rows.py`, `S/status_{spec_stale,rule_errors}.py`; hunks in `S/{decisions,survey,checkpoint,route}.py` | survey-plan, status, hook-core; the first real run |

   Also there: the `hub-state` row's "Builds" gains "one row in `doctor`'s `delivery` section";
   `PACKAGES.md` names `survey-story` under S3 and S4.
6. **`../SHARED-FILES.md`.** Schema files: 51 names, the twenty-first `workflow-launch`
   (`origin-verdict`), and `release-result`, `repos-split-result` relayed; "a shipped schema is
   edited by one unit per wave": in wave 2 `schemas` edits `survey`, `step-result`, `story-unit`,
   `decision-record`, `closure-record`; `status` `run-record`; seam 2 `evidence-record`. Schema
   name sets: "all 51 names", `check.DESIGN_SCHEMAS`. The hook core row: "the carrier of a spike
   runner's ledger worktree for `spike-bounds`". `H/shell.py`: "`rules-secrets`' one-level `-c`
   reading and its first-argument git test stand until `rules-bash`". Generated text: the
   manifest `H/workflow-scripts.toml`. Hand-written `tools/build.py`: `origin-manifest` (2) for
   its seventh product, before `prelude` (3). Row tables: "a row is one new module and one line
   between the table's markers; the survey and checkpoint tables of `S/surveys/` find a module by
   itself". The story-path rule: the text of `ORDER.md` 1.
7. **`../additive-files.txt`** gains `next/tests/hooks/cases/ordinary-commands.toml` (after
   checking that `test_ordinary_commands.corpus` reads no order: it returns the entries in file
   order and the test runs each alone), `next/plugins/vsdd-factory/py/vsdd/doctor/table.py`,
   `next/plugins/vsdd-factory/py/vsdd/state/status_report.py`. `V/policy/{walls,artifacts}.toml`
   stay out.
8. **The triage and the ledger.** `triage/widen-wave2.json`: the changes of `ORDER.md` 5. The
   takers of what the plans hand on, as `ORDER.md` 9 lists them (`close-out`: G3-1,
   `S4R-delivery-C2-1` with the sentence of `RG` 5, `P3OPS-11` part 3, `P3REQ-04` part 3, GP-1,
   GP-7, the briefing line of `P3REQ-03`, `gate-wave`'s G1 finding, HC-2; `gate-release`: BL-1;
   `survey-build`: `take_job`, red `at`, BL-2; `rules-bash`: `MERGE_ARGV`, the H2 entry of
   `rules-secrets`). The H3 open list loses "a subshell" when `rules-order` lands. Once each: B5
   for the toy (`agents-reviewers`), B4a for the stamps (`agents-support` AS-2), K3b for
   `skills/research.md` (`agents-analysis` AA-3). HC-3: `survey-story`. JR-4: `jobs-rest`.
   `WW-6` is the ledger's name for `WR-walls-write-F2-2`.
9. **At each cut.** A plan's base line reads `4ee27b22`. A plan is corrected for what its wave 1
   After units built (`ORDER.md` 9 has two cases already known). `hook-core` and `observe`:
   `ORDER.md` 8. `survey-story`, `rules-order`, `verdicts-rest`, `jobs-rest`, `origin-manifest`:
   corrected for the first real run and its fix round. `survey-story` was written at the close
   from `RS` 4 and has had no group review: read it against the built `survey-plan` and `status`
   before it is cut.
10. **The launch notes of wave 2,** for every unit: the answers of section 6 once the user has
    given them; "run your own test files while you work and the whole suite once before you
    report, inside your turn"; "a file you changed outside your lines of `paths.txt` is named in
    your return as a hunk"; `tools/check.py static`.
11. **The wave 3 triage,** from this close's return (`next_triage`). Not assigned there, because
    their takers are in wave 4 or later: `P3REQ-05` and `D33-27` (the hub, the release),
    `P3OPS-22` (`wf-wave`), `D33-15` and `S4R-verdicts-15`'s remainder (`team-records`).
    `P3BLD-24`'s remainder is edits of the generated briefs, which no unit can make.

## 4. The spec pass

Texts the plans want in spec files that no package of theirs implements, or that no unit of the
wave can reach in time. One round on the trunk before the units are cut. Word for word where a
plan gives the words; where it gives the substance, the sentence here is the close's and says so.

1. **`SP/topics/gates.md`** (`gate-plan` GP-8). Add: "`vsdd feature route` answers in the
   gate-result shape under the name `route` and writes an evidence record, so that the
   `step-results` rule can check the relayed result. `route` is not a gate: the gate names stay
   eleven."
2. **`SP/schemas/evidence-record.schema.json`** (C1; the twin of seam 2, item 4). The description
   of `gate` becomes: "A name of gate_evidence.GATES: red, green, demo, spec, plan, wave, release,
   ingest, contracts, integration, sweep, review or route."
3. **`SP/tables/rules.toml`, `[rules.secrets]`** (`rules-secrets` H1). `tools` becomes `["Read",
   "Grep", "Bash", "WebFetch", "WebSearch", "the research tools", "the browser navigation
   tools"]`.
4. **`SP/tables/rules.toml`, `[rules.spike-bounds]`, and `SP/tables/events.toml`** (`spike-bounds`
   SB-2). `tools` becomes `["Any guarded tool called by a spike runner, including its
   StructuredOutput call", "Agent and Task (to record who dispatched a spike runner)",
   "SubagentStop"]`; in `events.toml`, `[events.SubagentStart]` no longer names `spike-bounds`
   (the close's words for the plan's "no `SubagentStart`; `Task`"). The reason, in the plan's
   words, is the unit's own sentence for `rules/spike-bounds.md`: "The rule does not run on
   `SubagentStart`: a gate cannot be wired on an asynchronous hook, and nothing orders it before
   the runner's first command."
5. **`SP/topics/rule-tuning.md`** (`hook-core` HC-1). Under "Nothing is relaxed silently", the
   list and the three sentences after it become: "The runner announces a change to a
   gate-bearing section once ([[record:config-fingerprint]] has the list and the rule)."
6. **`SP/topics/artifact-rules.md` and `SP/topics/spec-lock.md`** (`artifacts-rule` F9). In
   `artifact-rules.md`, "that makes a file smaller is always allowed" becomes "that does not make
   an over-cap file larger is always allowed" (its D8). Both files gain, in the close's words for
   the plan's "name `validate`'s lock check": "`vsdd validate` checks the same lock for a whole
   tree: a locked or frozen file that differs from what was approved is reported
   ([[command:validate]], 'The lock')."
7. **`SP/config/coverage.md`, `SP/config/perf.md` and their registry rows** (`config-set` CS-F4).
   Two new files, each worded as `SP/config/maintain.md` is (a link to `[[table:config-keys]]`,
   no default restated): `[coverage]` with `min`, a floor by criticality, empty for none;
   `[perf]` with `regression_pct`, 10. The close's words; the keys and defaults are `config-set`
   D8, D9.
8. **`SP/tables/identifiers.toml`, `SP/topics/project-configuration.md`,
   `SP/artifacts/{story,toolchain,deferred-item}.md`** (`flags-core` FC-3). A row: "Flag key: any
   key existing code reads, `^[a-z0-9][a-z0-9._-]*$` for a new flag; the stem is D5's; never
   reused; the encoded form is `table:flag-checks`". In `project-configuration.md`, "the loader
   rejects it…" becomes "the loader reads it" (the file is also `config-set`'s this wave, so
   this is applied before it is cut). The "built when the build widens" sentences of the three
   artifact files go.
9. **`SP/topics/state-api.md`** (`spike-bounds` SB-1; `verdicts-rest` VR-1). "`spike_admit(project,
   session_id, dispatcher_type)` records an admission, and `spike_attach(project, agent_id, cwd)`
   pairs a starting runner with it." becomes, in the close's words: "`spike_admit` and
   `asker_types` are functions of `vsdd.hooks.admissions`, not of the state API: the first
   records who dispatched a runner, the second answers `vsdd spike open` with the askers it may
   claim. There is no `spike_attach`." The list at line 54 loses both names. VR-1, in the plan's
   words, where the file speaks of a walled finding: "the step record keeps its full form, and
   `vsdd checkpoint` writes it to the evaluation file".
10. **`SP/tables/environment.toml`** (`survey-plan` SP-F3). Four rows, the close's words:
    `[environment.VSDD_DECISION_ID]` does "Set for the notify command only: the id of the decision
    that was opened."; `[environment.VSDD_DECISION_KIND]` "Set for the notify command only: its
    kind."; `[environment.VSDD_DECISION_SUMMARY]` "Set for the notify command only: the one-line
    question of its packet."; `[environment.VSDD_DECISION_PACKET]` "Set for the notify command
    only: the path of its packet."; `who`, each: "The checkpoint's notify worker; no tool call."
    (`hook-core` edits the same file for the `VSDD_OBS_*_PORT` rows: this pass goes first.)
11. **`SP/tables/script-origin-proof-checks.toml`, `[O-INSTALL]`** (`origin-manifest` OM-3; its
    D8). The lines gain `unreadable`, `empty` and `unmeasured`, and no script line stands beside a
    manifest line. The close's words for the plan's "the additions of D8"; the exact lines are
    `origin-manifest` 3.1's table.
12. **`SP/topics/hooks-inert.md` and `SP/topics/state-directory.md`** (`status`, for S1). The
    `unmounted` rows end: "On `SessionStart` the launcher prints one fixed line naming
    `/vsdd-factory:setup`; `vsdd status` answers with it". **`SP/topics/rule-model.md`** (`status`):
    "until H9's briefing exists" becomes "beside it". `team-core` and `hook-core` edit
    `state-directory.md` and `rule-model.md` in the wave: this pass goes first.

Not in the pass: VR-5 (`SP/topics/evidence-lookup.md`) is a sanctioned hunk of `verdicts-rest`,
which builds the lookup; `D33-12` part 5 (`SP/commands/init.md`, `SP/topics/state-directory.md`)
is a sanctioned hunk of `team-core`.

## 5. Probes owed before a unit is cut (round 9)

Already answered by platform items 67 to 83, and so narrowed in the plans, not listed:
`rules-order` 1 (the event fires for a typed command and not for a plain prompt), `rules-secrets`
P-RS-1 (item 79: the main session only), `spike-bounds` 2c (item 81: a workflow step only),
`gate-wave`'s large result (item 82: 48,500 ASCII bytes), `agents-analysis` Q1 (an agent body is
substituted, and a forked skill returns, each shown alone).

| # | Question | Unit that waits | A yes | A no |
|---|---|---|---|---|
| 1 | Does an `Agent`-tool dispatch with `isolation: worktree` run in a linked worktree of the project under `<project>/.claude/worktrees/`? (item 81 shows it for a workflow step) | `spike-bounds`: cut after the answer | As planned | Its 3.4 needs another proof of the runner's own worktree |
| 2 | Does a sandboxed Bash child read a file the Write tool made under `/tmp`? (item 80: the child's `TMPDIR` is `/tmp/claude-501`) | `agents-analysis`, `agents-architect` | As planned | Both D7s name another directory; `spike open --question-file`, `spike record --json-file` (`registers-spikes`, `spike-bounds`) and `feature route --delta-file` (`gate-plan`) change with them |
| 3 | What do `Edit`, `MultiEdit` and `Write` put on disk: normalised `old_string` matches, `new_string` byte for byte, `file_path` as typed; does `MultiEdit` exist? | `artifacts-rule` | Exactly as its 3.1: nothing changes | A row of `edits.result` |
| 4 | In the default mode, does a hook's `allow` admit a plugin agent's `WebFetch`, `WebSearch` and MCP call with no prompt? | `rules-secrets` (none at the cut) | As planned | The rows `web` and `loopback-browser` go; `setup` (K1) writes static rules |
| 5 | Does an agent whose `tools` line is quoted and names an MCP tool get it, in both spellings and as `mcp__storybook__<tool>`, and still call `Read`? The first real run's implementer may show it | `agents-product`, `agents-support` | As planned | The MCP agents drop `tools` (`topics/risks-agents.md`); the quoting rule and the lint's reader change |
| 6 | Is `${CLAUDE_PLUGIN_ROOT}` substituted in the agent body of a forked skill? | `agents-analysis` (none at the cut) | As planned | `skills-tools` (3) writes the method's path into the skill body |
| 7 | Does plain standard output of a plugin's `SessionStart` hook reach the model? | `status` | As planned | Both lines become the JSON form of `print_down_briefing` |
| 8 | Does anything but a person's typing fire `UserPromptExpansion` with the command's name (the model's Skill call, a scheduled prompt, another session's message), and does a failing or late hook on it end the prompt? | `rules-order` (after the run) | To the first: `not_typed` gains the field that tells them apart, or the user is asked | To the second: RO-3 blocks K1 |
| 9 | Is `CLAUDE_CODE_EXECPATH` set, ending in the running version, in a Bash child of a main session, a step, a sandboxed call, an npm install? (macOS) | `doctor` | As planned | The session source of its D3 goes |
| 10 | Do empty `attribution.commit` and `.pr` remove both trailers, and does the project-local file win? | `doctor` | As planned | Its D6 and M8 change |
| 11 | `D36-16`'s macOS leg: does a hook get the whole text, with the file's digest, for 110 KB holding `·` and `—`? (`origin-manifest`'s step 1 by `../ORDER.md`; run here it also settles section 3, item 2, before the unit is cut) | `origin-manifest` | `ASCII_ONLY = False` | "Differ": `ASCII_ONLY` and the prelude's four places; cut short: O-LAUNCH cannot hold, to the user before P4 is planned |
| 12 | A wave result above 48,500 bytes, and one above 50 KB, through a step | `gate-wave` (none at the cut) | As planned | A cap on the result |
| 13 | Does the platform's schema check accept a nested property that is a `oneOf` of `{type: null}` and an object? | `prelude` (3), stage 2 of `schemas` D7; not `schemas` | The text of `schemas` section 6 | "none" becomes `{model: "", effort: ""}`; `_tier_override` and the story script's check change |
| 14 | Is `CLAUDE_CODE_SKIP_PROMPT_HISTORY=0` read as set? (OM-4) | P3's planning (wave 5) | As planned | P3's design |
| 15 | For `e2e-smoke` (4), not before a wave 2 cut: a dispatched runner's `spike open --question-file` finds its admission, two overlapping dispatches included; a dispatched agent's `Agent` call carries its `agent_type` | `e2e-smoke` | As planned | The entrance is designed again; a dispatch with an `agent_id` and no type is refused |

**Recorded as open, not within reach.** Each unit is built on documentation and answers
`unmeasured` for a shape it does not know. A scratch GitHub repository with two logins: `doctor`
Q1 (the branch-protection shapes of its D10) and `delivery-pr` P-GH (the JSON of `pr list`, `pr
checks`, `pr merge --match-head-commit`; a difference changes the tables of `host.py` and the
double only). A Linux machine: `survey-plan` 1 (the detached notify worker outlives a clerk's
step; built detached), the Linux legs of `D36-16` and of probe 9. Answered by the root `next.yml`
once it runs on Linux (D39, answer 15), so no probe: `jobs-rest`'s `curl` exit codes
(`ready::real_curl`).

## 6. For the user

Each is built on its default; none holds a unit. None repeats a question decision D39 answers.

| # | Question | Default built | Unit |
|---|---|---|---|
| 1 | A notification by GitHub issue needs an "open an issue" operation the host module lacks | Not built: the channel `github-issue` answers `notify.failed` | `survey-plan`, `delivery-pr` |
| 2 | A `spec` decision approved and then made stale by an edit is opened again (the specification unlocks until decided again), or approval and lock stay and the change is only reported? | Opened again | `survey-plan` (frames), `survey-story` (the story) |
| 3 | The `trivial` route's `verify`: "suite and traceability only" (the design) or "baseline only" (`workflows/verify.md`)? | The design (no plan of wave 2 builds either) | `survey-build` (3) |
| 4 | A second migration line in the briefing, for an unmounted clone, beside D24's one | Built | `status` |
| 5 | `limits.fuzz_seconds` 300; `coverage.min` empty (no floor); `perf.regression_pct` 10 | As listed | `config-set` |
| 6 | A file whose body fails the 1.0 checks: imported as it is and listed, or left at the tag; headings renamed? | Imported and listed; headings renamed by `imports/rules.toml` | `importer` |
| 7 | Old multi-repository state | Not imported | `importer` |
| 8 | Two of the eight old layouts are not where the design says on this machine | Built from the design's description, tried on fixtures only | `importer` |
| 9 | Fingerprint `[evidence]` and `[project]` too? | No | `hook-core` |
| 10 | Keep the configuration digests on the state branch, so a deleted record hides nothing and each clone announces another's change? | Local, as the spec places them | `hook-core` |
| 11 | No unit builds the walled spike (`P3REQ-09` parts 2 to 4): meanwhile an asker that may read `holdout` is refused a spike | Refused; a unit proposed for wave 3 | `spike-bounds` |
| 12 | No key exempts a fixture `*.pem`, `*.key` or `.mcp.json` from `secrets`; only `strength` relaxes | No key | `rules-secrets` |
| 13 | A story at most 13 points; `trivial` at most 10 files | Constants | `gate-plan` |
| 14 | `gate ingest`'s share of cited files | 0.8, no key | `baseline` |
| 15 | Brownfield mutation: a touched module under its rate fails whatever its baseline score | As stated | `wave-checks` |
| 16 | Keep the rebase form of `pr` mode (forced pushes with a lease)? | Built as the spec says | `delivery-pr` |
| 17 | GitHub Enterprise | `github.com` only | `delivery-pr` |
| 18 | Readiness by `curl` only, or a project command `commands.ready`? | `curl`, no key (a yes adds a row to `V/config.py`, a named hunk) | `jobs-rest` |
| 19 | Are the scenario seeds an ingest writes evaluated like any scenario? | Yes: `active`, `must_pass: false` | `agents-product` |
| 20 | Does devops' `observability` mean the product's monitoring configuration or running the plugin's stack? | The product's configuration | `agents-support` |
| 21 | L-SIZE's 3 MB total will be crossed by a workflow unit of wave 3 or 4 | The cap stands; that unit reports | `lint` |
| 22 | `setup` creating the remote and protecting its branches (`P3COV-13`'s other alternative) | Not built: a new capability | `doctor` |
| 23 | Five fields a script reads are in no schema (`feasibility`, `clones_required`, `port_candidates`, `recommended`, `superseded`): type them in two new schemas (`architecture-data`, `research-data`)? | Not typed: they stay in `data`, named in each method's Result | `schemas` |

## 7. What changed in `../ORDER.md`

Only what waits for what. No unit changed its wave.

| Unit | Change |
|---|---|
| Wave 2, the table of section 3 | Seam 2 is below every unit but `delivery-pr`, not only below a unit that adds a schema |
| `verdicts-rest` | Joins the units that wait for the first real run (section 3; its After cell). The sentence also names `origin-manifest`, which its row already had, and says that no agent unit of wave 2 goes on the stack before that run's fix round |
| `survey-plan` | After gains `registers-ideas` |
| `status` | After gains `cycles`, `records-locks`, `catalogue`, `init-detect`, and inside the wave `team-core`, `survey-plan` |
| `importer` | After gains `records-locks`, and inside the wave `baseline`, `flags-core` |
| `artifacts-rule`; `spike-bounds`; `rules-secrets` | After gains `walls-write`; `gate-guard`, `session-rules`; `auto-allow` |
| `doctor` | After gains `export` and `team-core`; `delivery-pr` stays |
| `gate-wave`; `wave-checks` | After `catalogue`; After `gate-wave` |
| `jobs-rest`; `origin-manifest` | After gains `doctor` |
| `team-core`; `flags-core` | After gains `records-locks`; `records-locks`, and inside the wave `config-set`, `artifacts-rule` |
| `rules-order` | After gains `hook-core` |
| The six agent units; `lint` | The After cells of `ORDER.md` 2 |
| `prelude` (3) | After `origin-manifest`: both write the hand-written `tools/build.py` |
| Section 6, the wave 2 rows | `flags-core`, `wave-checks`, `rules-order`, `importer`, `status`, `doctor`, the agent units: After; the rest points at `ORDER.md` 6 |

Not changed by this close: no row was added (`survey-story`: section 3, item 5); `hook-core`'s
After stays `session-rules` alone.

## 8. What was written

- `ORDER.md`, rewritten: the fence and the story-path rule; the twenty-nine units; seam 2 in six
  items; promises P1 to P30 and P-READY with signatures and cross tests; rows R1 to R8 and R-CURL;
  the Afters; nine rules for every unit; the stages and the stack; what wave 1 handed in, with
  the texts the plans cite; what is handed to wave 3 and later.
- `paths.txt`, new: 601 rules for seam 2 and twenty-nine units. Checked by script: every
  line parses as `unit_scope.py` reads it; no path has two owners; every file the group returns
  name is covered by its unit's lines; five spec files are edited by two units, each pair in
  stack order (named in the header).
- `survey-story.md`, new: the plan of the unit, in the template's eight sections, from `RS` 4.
- Twenty-six of the twenty-eight plans (all but `baseline` and `gate-wave`), each still under
  28,000 bytes and in its eight sections: `importer`, `delivery-pr`, `team-core`, `hook-core`,
  `doctor`, `jobs-rest`, `agents-reviewers`, `agents-support`, `agents-analysis`, `spike-bounds`,
  `schemas`, `config-set`, `flags-core`, `gate-plan`, `survey-plan`, `status`, `rules-order`,
  `origin-manifest`, `lint`, and one or two lines each in `agents-architect`, `agents-builders`,
  `agents-product`, `wave-checks`, `verdicts-rest`, `rules-secrets`, `artifacts-rule`. Where a
  plan had no room, the full text of an addition is in
  `ORDER.md` (6.1 P-READY, 6.2 R-CURL, 9) and the plan cites it: a builder reads the wave's
  `ORDER.md` with its plan.
- `RESOLUTIONS-state.md`: P3, P4, P6, the line of `X/test_baseline__importer.py`, the rule on
  rows, and the opening of section 4.
- `../ORDER.md`: section 7 above.

No plan tells a builder to start the suite and report while it runs: checked by search.
