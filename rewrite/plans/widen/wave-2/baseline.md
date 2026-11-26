# Unit plan: `baseline` (wave 2)

Packages G7 and G2 (the slice's rest). Briefs `SP/packages/{G7,G2}.md`; spec
files `SP/records/baseline.md`, `SP/commands/gate-{ingest,green,red,demo}.md`. Base: trunk `f8db295b`
with seam 1, read there, not the checkout's uncommitted step 6 files; cut above seam 2 (it adds a
schema; seam 2 carries `GATES`, P1); After: none, and no wave 1 promise: section 4 is all in the
base. P<n>: a promise, in section 2 of `RG` (`RESOLUTIONS-gates.md`, beside this plan). Builds on `rewrite/plans/step-4/gates.md`. Paths as `../ORDER.md`; `SP` = `rewrite/spec`, `GL` =
`G/gatelib.py`, `BL` = `G/baseline.py`, `GI` = `G/gate_ingest.py`; tests `rec`, `cmp`, `fnd`, `ing`,
`grn`, `red`, `dem` = `U/test_baseline_{record,compare,findings,ingest,green,red_at,demo}.py`.

## 1. Scope

**1.1 Built.** `BL`: the baseline record (a summary in the closure
`_standing/units/<ingest|import>.json`, its lists in page records) with one reader
and one writer, its parts measured by a table, and the two rules every measured gate judges by.
`vsdd gate ingest`. In green: the comparison, the flaky rerun, taking a part nobody measured. Red at
a recorded commit. In demo: the report of a green record found by patch id.

**1.2 Already there.** `GL` and the three story gates measure a cycle that names a baseline strictly
(`metrics.baseline = "not applied"`, one line in a failing result, `flaky` `[]`); `S/remeasure.py`
answers `unrestorable`.

**1.3 Left out, and to whom.**

| Item | Taken by | Meanwhile (test) |
|---|---|---|
| Keys `commands.{lint,format,scan}_report` | `config-set` (N1) | The key reads `""`: mode `exit`, said in the result (`grn::exit_mode_note`) |
| The `mutation` part | `gate-release` (3): a row of `BL.PARTS` over `mutation.scores` (BL-1) | `metrics.baseline.unmeasured` names it (`ing::unmeasured_named`) |
| A release tag's record | `release` (4): a row of `BL.SOURCES` | Strict as built (`grn::tag_is_strict`) |
| The survey calling `take_job` and red `at` | `survey-build` (3) | Green takes the part (`grn::takes_at_base`); `unrestorable` as built |
| A hub, `--repo` (P3REQ-05) | `hub-state` (4) | Not attempted, naming the hub (`ing::hub_refused`) |
| The closure's list of fixed tests; `report debt` and readiness reading the summary | `close-out` | `metrics.fixed`; the records as stored; `facts` and the modes |

**1.4 Ordinary use.** No shell text is read: no corpus rows.

| # | Must work (what leads there) | Test |
|---|---|---|
| O1 | `vsdd gate ingest --run <id> --wait 540` by the clerk (`SP/workflows/ingest.md`) through `py/launch.sh cli`: pending, then the result; after more analysis, coverage counted again, the baseline not | `ing::` `launcher_round`, `second_round` |
| O2 | A codebase with a failing test and failing lint: recorded, `passed` by coverage alone; commands unset: parts `none` | `ing::` `debt_recorded`, `unset_commands` |
| O3 | `vsdd gate green` (`P/methods/tdd.md`) under baseline `ingest`: an inherited failing test and failing lint pass; a test passing in the second run is in `flaky` | `grn::` `inherited_passes`, `flaky_once` |
| O4 | The first green gate after an import, or after commands were filled in, takes the parts | `grn::takes_at_base` |
| O5 | The story gates with no baseline: unchanged | `U/test_gate_*.py` as they stand |
| O6 | `registered_gate("red")(root, story, run, wait=, retry=, at=<sha>)` restores a lost red record | `red::at_restores` |
| O7 | Demo after the head moved under a green record found by patch id | `dem::patch_id_report` |

| # | Must be refused | Test |
|---|---|---|
| R1 | Green: a test the baseline does not list fails twice; a story's own test fails; a test an earlier story fixed fails again | `grn::` `new_failure`, `own_no_rerun`, `fixed_then_regressed` |
| R2 | Green: a new lint finding (`ids`); lint failing where the baseline passed | `grn::` `lint_new`, `lint_was_clean` |
| R3 | Ingest: cited files under the share; no source file; a run that is ended or not `ingest`; an approved specification | `ing::` `below_share`, `no_source`, `refusals` |
| R4 | Red `at` a commit not between base and head; `at` with `refreeze` | `red::at_refused` |

## 2. Files

**New.** `G/baseline.py`; `G/gate_ingest.py` (registers `ingest` last); `G/cmd_gate_ingest.py`
(`("gate", "ingest")`, `needs="mounted"`, `output="gate-result"`); `P/schemas/baseline.schema.json`
with fixtures in `U/fixtures/schemas/baseline/`; `U/fixtures/sarif/`; `U/baseline_project.py` (on
`U/gate_project.py` and `U/_repo.py`; records only through `BL.create`, `BL.take` in a real job,
`runs.run_open`); the seven test files; `X/test_config_set__baseline.py`.

**Extended**, by insertion only (story-path code: `RG` 5).
- `GL`. h1, at the end: `coded_command`, `base_cases`, `file_of`, bound to the underscore names. h2:
  `measure` gains `at: str = ""`; in its `try`, after the `since_full` line, `at_full =
  _resolve_at(spec, at, refreeze)`; after the `except`, `if at_full: return _measure_at(...)`. h3: new
  `_resolve_at`, `_measure_at`, `work_context_at`. h4, in `_green` under `if not static:`: before the
  `_green_commands` call `_baseline_prepare(ctx, spec)`; after it `metrics["_cases"]` and `["_codes"]`
  popped (one line sets them before `_green_commands`' `return`) and `applied =
  _with_baseline(...)`, which replaces `failures` when not `None`; after the record literal `if
  flaky: record["flaky"] = flaky`; after `metrics["_baseline"] = baseline`, when applied,
  `metrics["baseline"] = name` and `metrics["_baseline"] = ""`. h5: new `_baseline_prepare`,
  `_with_baseline`, `_line_failed`, `_line_command`.
- `G/gate_red.py`: `measure` gains `at: str = ""` and an inserted `if at:` branch passing it on; new
  `work_at(ctx)`. `G/gate_demo.py`: in `_green_cases`, before the `raise`, D12.
- No existing test changes: the baseline tests of `U/test_gate_green.py` name one with no `SOURCES` row.

**Generated.** None (`baseline` is in `NON_PRELUDE_SCHEMAS`).

**Spec files.** `SP/records/baseline.md`: D1 to D5, D7; the first-release sentence becomes the
blueprint's: "A cycle with no release, ingest or import baseline is a first release, and `verify` runs
it in full scope; every other cycle runs in delta scope." `gate-ingest.md`: D9, D11, "A part whose
command is unset is recorded as not measured"; "Closure rounds for `ingest`;" leaves Writes.
`gate-green.md`: D6, D7, 3.5. `gate-red.md`: D10. `gate-demo.md`: D12. Findings, with the text,
for: the spec's `baseline` schema (C1); `commands/survey.md`,
`topics/story-life.md` (S3); `tables/config-keys.toml` (S1); `commands/feature-route.md`,
`topics/brownfield.md` (G5); `topics/gates.md` (`--only` for `ingest`).

**Not touched.** `S/`, `G/{jobs,cmd_gate_story,junit,diffpatch,gate_green}.py`, `V/config.py`, the
shipped `closure-record` schema, the `U/` builders, `tools/`: a need there is reported. Fixtures are
tracked files no `.gitignore` matches.

## 3. Interfaces this unit provides

**3.1 The record** (`baseline.schema.json`: `oneOf` of two open objects). Summary, the `baseline` of
`closure(_standing, <name>, "")`: `kind: "summary"`, `v: 1`, `source`, `head` (40 or 64 hex),
`release_tag` (`git describe`, section 4, matching `release.tag_format` with `{version}` as `*`; `""`
on exit 128), `facts: {suite, junit: bool or null; ci: bool}`, `contracts: {count, pages, digest}`,
`parts: {<part>: {mode, at, exit, count, pages, digest, sample, reason}}`, every key always: `at`
the commit measured; `exit` int or null; `sample` at most 5 identities cut to 120 characters. Page,
the `baseline` of `closure(_standing, "baseline-page", "<name>-<part>-<NNN>")` with `state:
"baseline-page"`: `kind: "page"`, `v: 1`, `part` (a part, or `contracts`), `page` (from 1),
`items`: at most `PAGE_ITEMS = 400` strings of at most 24 characters, sorted, a repeated identity
repeated. An item is `ident(identity)`: the first 16 hex digits of the SHA-256 of its UTF-8; a
contract id of at most 24 characters is its own item (an import can bring 2,000).
`digest` is the SHA-256 of the items joined by newlines, `count` their number.

**3.2 `BL`, the record.** `NAMES = ("ingest", "import")`; `MODES = ("none", "exit", "ids")`; `PARTS:
tuple[PartRow(name, command, report, measure), ...]`, rows `tests`, `lint`, `format`, `scan`;
`SOURCES: tuple[(match: str -> bool, name), ...]`, two rows by equality; `DESIGN_PARTS`. Frozen:
`Baseline(name, head, release_tag, facts, parts, contracts: frozenset)`, `Part(name, mode, at, exit,
count, ids: Counter, sample, reason)`. `BaselineError(Exception)` has `code`; `StoreCorrupt` may
leave a reader. `create` and `read` run no git: `project` may hold `.factory` and no repository
(P6).

| Function | Ends |
|---|---|
| `create(project, name, *, head, release_tag="", contracts=(), replace=False) -> dict` | Written: every part `none`, `facts` null but `ci`, the contract ids paged. There with this `head`: as stored; with another: `StoreRefused("baseline_exists")`, or with `replace` rewritten unless `spec_approved` (`"baseline_approved"`). `name` not in `NAMES`: `unsafe_id` |
| `read(project, name) -> Baseline \| None` | `None`: no closure, or `baseline` absent or `{}`. `BaselineError("corrupt")`: the schema, a page missing, `count` or `digest` not met |
| `load(project, cycle) -> Baseline \| None` | `None`: the cycle names none. `BaselineError("no_record")`: no row of `SOURCES` matches, or no record |
| `take(ctx, name, commit, *, config, outputs, parts=None) -> dict`, in a job | Always `{parts: {<part>: {mode, count, exit, reason}}, changed, unmeasured, facts}`. `BaselineError("no_record")`; `StoreBusy`, `JobTimeout`, `WorktreeError` go to the job layer |
| `take_job(project, name, commit, *, wait=None, retry, session_id=None) -> dict` | `take`'s object with `ok: true`; the pending object; `{ok: false, error}`. Job `baseline take`, `name`, commit; work `vsdd.gates.baseline:take_work` |

**3.3 `BL`, the rules** (pure; D4 to D7).
- `judge_tests(part, first, second=None, *, reference=None, own=frozenset()) -> TestVerdict(new, flaky,
  inherited, fixed, rerun, note)`: identity lists; reports as `junit.read_report` gives them. When
  `rerun` is not empty the caller runs the suite again and calls with `second`.
- `judge_findings(part, *, exit_code, now) -> FindingVerdict(failed, new, note)`; `now`: identities,
  or `None` for no readable report.
- `read_sarif(path, tree) -> list[Finding(tool, rule, path, line, identity)]`, else
  `ReportError(Exception)`; `sarif_relative(config, key) -> str` for `sarif:<path in the worktree>`.

**3.4 `vsdd gate ingest --run <id>`**, and `GI.measure(project, subject, run, *, wait=None, retry="",
session_id=None)`. One builder, `GL.result`: gate and subject `ingest` (the subject given is
ignored), `evidence` the record's path or `""` (D11).

| Path | `ok`, `passed`, exit | Beyond the gate-result keys |
|---|---|---|
| Share met | true, true, 0 | `metrics`: `share`, `cited`, `total`, `threshold`, `uncited` (at most 200), `uncited_total`, `baseline` (`take`'s object, or the stored parts) |
| Share not met; no source file; an analysis file unreadable | true, false, 1 | The same; `failures[0]` says which |
| The baseline job runs | true, -, 0 | The pending object alone |
| Not attempted: run unknown, ended, not `ingest`; configuration invalid; hub; no local integration branch; specification approved | false, false, 1 | `GL.not_attempted` |
| The job failed, or the record was refused; usage | false, false, 1; exit 2 | `GL.normalize`; the dispatcher's |

**3.5 Green with a baseline.** Keys as built. `metrics.baseline` is `""`, `not applied` or the
record's name; with a name `metrics` holds `inherited` (int), `fixed` (at most 50), `notes`; `flaky`
in result and record. After `BaselineError("corrupt")`: strict, with `metrics.baseline_error`.

**3.6 Red at a commit.** `gate_red.measure(project, subject, run, *, wait=None, retry="",
refreeze=False, at="")`. `""` or the head: as built. Else the red result at that commit (`sha`, the
record `red.<at12>.json`), a passing record there returned unmeasured; R4 is `not_attempted`. Job
`gate red --at <sha>`, commit `at`, work `vsdd.gates.gate_red:work_at`.

**Messages** name no command but the job layer's `retry`. **Changed promises.** `gate_red.measure`
and `GL.measure` gain `at`; the base's callers (`cmd_gate_story._run`, `remeasure.settle`) pass none.

## 4. Interfaces this unit needs

**In the base.** `S/`: `cycles.{closure_update, closure_read, closure_path, cycle_read}`,
`store.{locked, root_of, git, schema_of, SCHEMA_DIR}` and its errors, `runs.run_require`,
`decisions.spec_approved -> tuple[bool, str]`, `worktrees.{detached, is_ancestor, head}`,
`gate_evidence.{evidence, evidence_read, evidence_write, evidence_dir, register_gate}`. `G/`: `jobs.{JobSpec, attach,
JobContext}`, `junit.read_report`. `V/`: `project.path_class`, `config.load`, `Config.command` (`""`
for an unknown key), `schema.{validate, load_registry}`.

**Seams.** The base's real code: store and flush (`rec::flush_commits_pages`), jobs (`ing`, `grn`,
`red`), the evidence lookup (`dem`), `step-results` (`ing::relayed`). Built at the same time:
- N1 `config-set`: the three keys of 1.3, stood in by `config.data["commands"]`;
  `X/test_config_set__baseline.py`: a moved inherited finding passes green.
- N2 `agents-analysis`: `ingest-deepen` cites by 5.4 (1), the path unquoted (`git ls-files -z`).
- Provided: P3 (`gate-wave`), P12 (`gate-plan`), P6 (`importer` writes `import.json`'s baseline,
  with its contract ids, by `create`); each writes `X/test_baseline__<unit>.py`.

**One home.** Used: `GL.report_relative`, `dirty_files`, `frozen_set`, `capped_failures`, `result`;
`worktrees.detached`. New shared names: those of 3.2 and 3.3 (`BL`); `COVERAGE_MIN`, `ANALYSIS_DIR =
".factory/analysis/codebase"` (tied to the `[analysis]` row by `rec::analysis_row_tie`), `citations`,
`coverage` (`GI`).

**Facts about tools** (run in a `mktemp -d` repository, `LC_ALL=C`). In a tree made by `git worktree
add --detach ../t <A>`, `git diff --name-only -z <B> <A>` prints `tests/t.py`, `git status --porcelain
-z --untracked-files=all` nothing, `rev-parse HEAD` `A`. `git describe --tags --abbrev=0 --match 'v*'
HEAD` prints `v1.2.0`, or exits 128 with no such tag. `git rev-parse --verify
'refs/heads/nope^{commit}'` exits 128. `git ls-tree -r -z --name-only HEAD` prints `s p/mó.py` raw. A
full page of 24-character items is 13,843 bytes as `write_record` writes it (cap 16,000).

## 5. Design decisions

- **D1.** The closure cap is 16,000 bytes and flush refuses a tracked file under `cycles/`
  that no row of `commits.record_kinds` claims, so lists are identity digests in pages that are
  closure records, written before the summary and read only when it counts them.
- **D2.** A part rises `none`, `exit`, `ids` and never falls; in `ids` it is never written
  again, but by `create(replace=True)`. `tests`: `ids` when a report was read, `exit` when the
  command ran without one, `none` when `commands.test` or `test_report` is unset; `lint`, `format`,
  `scan` likewise, the report a SARIF file. `facts`: `suite`, the test command ran; `junit`, a report
  was read; `ci`, `ci_required` (P11; not on the stack: `delivery.ci != "none"`) at the write.
- **D3.** Any caller measures, by `take`, in a detached worktree at the commit its work starts
  from: `gate ingest` at the integration head; the green gate at the story's base, for a part that
  can rise under today's configuration (`tests` in `exit`: only when the kept base report parses).
  `take_job` is for a survey; no gate waits for one.
- **D4.** With `tests` in `ids` (or `exit` with exit 0, an empty list) a failing test is
  inherited when the record lists it and, given a `reference`, fails there too; green's reference is
  the story's base report (`GL.base_cases`; `None` when the base has none), so a test an earlier story
  fixed is no longer inherited. In any other mode only `own` tests fail, and `note` says so.
- **D5.** `own`: the red record's `tests`, and each test whose file (`GL.file_of`)
  `frozen_set` lists. A failing test not inherited, not `own` and, given a reference, in it, is in
  `rerun`: after one more run of `commands.test` it is `flaky` if it passed there, else `new`. The
  first report is written back and is the record's copy.
- **D6.** With a baseline, the suite's exit code fails the gate only when the report lists no failed case.
- **D7.** A finding's identity: `tool|rule|path|ident(the line, whitespace collapsed)`, the line read in
  the measured tree, `""` without one. `ids`: `new` is the multiset now less the baseline; no readable
  report now is `failed`. `exit`: after a baseline exit 0 a non-zero exit fails; else nothing fails,
  with the `note` "<part> failed at the baseline and has no report: it cannot fail this gate". `none`:
  the exit code alone. A report is deleted before its command runs and after it is read.
- **D8.** `_with_baseline` removes from `_green_commands`' lines those `_line_failed(id)` and
  `_line_command(name, code)` rebuild, and adds `new <part> finding: <tool> <rule> <path>:<line>`.
- **D9.** Coverage total: the files of `git ls-tree -r -z --name-only <head>` in class `source`;
  cited: those a citation names in a `*.md` directly under `GI.ANALYSIS_DIR`; passed when `cited /
  total >= COVERAGE_MIN`, 0.8. Counted in the calling process at every call; the job,
  keyed by the head, measures the baseline only.
- **D10.** `_resolve_at`: `rev-parse --verify <at>^{commit}`, the base its ancestor and not
  it, it an ancestor of the head. `work_context_at` runs `_measured` on `{**spec, worktree: a detached
  tree at it, head: it}` under the story's gate lock. At a re-freeze commit, where the tests pass,
  the red rule fails and nothing is written.
- **D11.** A measured `gate ingest` ends by writing `{gate: "ingest", subject: "ingest", sha: <the
  integration head>, passed}` through `evidence_write` (P1), so `step-results` accepts the relayed
  result; the summary stays the baseline's record. It passes `replace` at a new head or over a
  corrupt record. No `--only`.
- **D12.** `_green_cases` reads `green.<record sha12>.xml`, else `green.<head12>.xml`, else
  fails as built.

**5.1 When it cannot measure, and unexpected input.** No broad `except` is added.

| Case | Result | Test |
|---|---|---|
| Summary or page fails the schema; a page missing; `digest` not met | `BaselineError("corrupt")`: green strict with `baseline_error`; `gate ingest` measures again | `rec::corrupt`, `grn::corrupt_is_strict`, `ing::corrupt_replaced` |
| A closure that does not parse; `factory.toml` invalid | `StoreCorrupt` to the job layer, `ok: false`; not attempted | `ing::` `store_corrupt`, `refusals` |
| No JUnit report, or an unparsable one; a missing tool (exit 127) | `exit` with `reason`, never an empty `ids`; the exit code as any | `rec::` `no_report_is_exit`, `exit_127` |
| SARIF absent, not JSON, no `runs`, no `ruleId`; a tracked report | `ReportError`: `exit` at the baseline, `failed` at a gate | `fnd::` `unreadable`, `tracked_report_kept` |
| The job's limit | `JobTimeout`; the summary unchanged | `rec::timeout_leaves_summary` |
| No failing test; no analysis file; no source file | `ids`, count 0, no page; share 0 fails; 0 of 0 fails | `rec::empty_list`, `ing::` `no_analysis`, `no_source` |
| An identity with a newline, `é`, 4,000 characters; 401 items | Hashed, `sample` cut; two pages | `rec::` `odd_identities`, `paging` |
| A source file `s p/mó.py`; a cited path with `*`, `[`; `./x`, an absolute path, a directory | Listed and cited by its exact path; the last three cite nothing | `ing::` `space_non_ascii`, `citation_forms` |
| `name` `../x`; `at` `../x`, a branch, a tag | `unsafe_id`; `rev-parse`, then the ancestry test | `rec::bad_name`, `red::at_refused` |

**5.2 Kill points and shared state.** `take` holds `locked(root, "baseline.lock",
wait=ctx.remaining())` over read, decision and write, with `flush.lock` taken inside it by
`closure_update` and `gate-<story>.lock` outside it by the green job. A part's
state is `_rise(old, new) -> bool` over `MODES`; the writer is one loop over `PARTS`. Gaps: (1)
killed while measuring: `.worktrees/_tmp-baseline-<key>` (or `_tmp-red-<key>`) stays, and `detached`
removes a tree of that name first. (2) Between pages, or pages and summary: those pages are not
counted; the next run writes pages 1 to n, then the summary. (3) Killed after `create`: every part
`none`; `gate ingest` starts the job again. (4) After the second run, before the write-back: every
gate deletes the report before it runs; no record was written.

**5.3 Destructive actions.** (a) Deleting a SARIF report: the path is `sarif_relative`'s, inside the
tree, and `git ls-files --error-unmatch -- <path>` fails; a tracked report is kept: `ReportError`.
(b) Writing a page: a record already at its path (3.1) must have `workflow` `baseline-page` and
`baseline.kind == "page"`, else `StoreRefused("not_a_page")`
(`rec::foreign_record_kept`). (c) `create(replace=True)`: `spec_approved` false, read under the lock
(`ing::approved_never_replaced`).

**5.4 Text the unit reads but does not control.**
1. **Analysis files** (a grant: coverage passes the gate). A citation is the text between two
   backticks on one line, holding no backtick, less one suffix `:<digits>` or `:<digits>-<digits>`,
   equal to a listed path; nothing else cites. Tests: `ing::citation_forms`;
   `ing::citations_differential`, a second reader from this sentence, over 2,000 generated texts.
2. **SARIF** (a grant: what is not read does not fail). An object with `runs`, a list; each run
   `tool.driver.name`, a string, and `results`, a list; each result `ruleId`, a string, and optionally
   `locations[0].physicalLocation` with `artifactLocation.uri` (a relative path, or a `file:` URI under
   the tree, percent-decoded) and `region.startLine`, an int from 1. Anything else is `ReportError`,
   never an empty list. Tests: `fnd::sarif_forms`; `fnd::sarif_differential`, as above.
3. **`cycle.json`'s `baseline`**: equal to a row of `SOURCES`, else strict.
4. JUnit reports, git's `-z` lists: the base's readers. Outside the grammars (reference-style code
   spans, SARIF `relatedLocations`): one ledger entry. Surfaces 1 to 3 are closed.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3OPS-11` | 1 report keys: `config-set` (N1). 2 identity: D7 (`fnd::identity`). 3 exit status, announced: D7 (`grn::exit_mode_note`); the chore: `close-out`. 4 a moved finding: `fnd::moved_line` | `left-for-builder`: "Built here: 2, 3 but the chore, 4; remainder for S1: the keys; for G5: the chore" |
| `P3OPS-12` | 1 identities measured or not; the chore's gate on its own tests; taken once a report exists: D2 to D4 (`grn::` `own_only`, `takes_at_base`). 2 one readiness condition: `gate-plan` D9. 3 a fixed test is not inherited: D4 (`grn::fixed_then_regressed`); the closure's list: `close-out` | `left-for-builder`: "Built here: 1, 3 in the gates; remainder for G5: 2; for S2a: the list" |
| `P3REQ-04` | 1 unset commands recorded: D2 (`ing::unset_commands`). 2 taken later: D3 (`grn::takes_at_base`); the survey's call: `survey-build`. 3 readiness from `facts` (`rec::facts`); its reader: `close-out`. 4 spec: section 2 | `left-for-builder`: "Built here: 1, 2 in the gates, 3's source; remainder for S3: `take_job`; for G5: the reader" |
| `S4B-survey-2-1` | 1 red at a recorded commit: D10 (`red::at_restores`). 2 the survey calls it: `survey-build` | `left-for-builder`: "Built here: 1; remainder for S3: `remeasure` passes `at`" |
| `AU-P2-03` | 1 green, red, re-freeze stay in `gate-green.md`, `gate-red.md`: read-back. 2 the copies and the five other facts: W2, G4a, S1, S4 | `left-for-builder`: "Built here: 1; remainder for W2, G4a, S1, S4: link to the owner files" |
| `AU-P2-06` | 1 the flaky rule once, in the blueprint's words: read-back. 2 the first-release sentence: section 2. 3 the rule built: D5 (`grn::flaky_once`) | `fixed` |
| `S4B-delivery-2` | 1 the fallback: D12 (`dem::patch_id_report`). 2 the sentence in `gate-demo.md` | `fixed` |

`P3REQ-05` and `D33-27` (G7) are `hub-state`'s and `release`'s. The unit writes BL-1 (G6b) and
BL-2 (S3: nobody gives `create` the ids an ingest recovers after its gate).

## 7. Tests

A test named in sections 1 to 6 proves its row through 1.4's entry point; here, what else it
proves and its break.

| Tests | Proves | Break |
|---|---|---|
| `rec::` `paths`, `rise`, `page_fits`, `killed_between_pages`, `two_takers`, `contracts` | 3.2: each row, keys and types against the schema; `_rise` over the nine pairs; a full page under the cap; 5.2 (2); two jobs at once; 0, 1, 401 and 2,000 contract ids: 0, 1, 2 and 5 pages, with no repository | Drop `facts` in `create`; let `ids` fall; summary first; a no-op lock; call git in `create` |
| `rec::`, the twelve named above | Their rows, each refusal first accepted; 0, 1, 400, 401, 800 items: 0, 1, 1, 2, 2 pages | Page size 401; skip the digest test; `ids` with no report |
| `cmp::examples` | D4, D5 by hand. Record {A, B}; base: A fails, B, C pass; N own. First {A}: nothing new. {B} or {C}: rerun, then new or flaky. {N}: new, no rerun. A passes: fixed. No reference, {A}: inherited. `exit` 1, {A, C}: nothing; {N}: new. None fails: all empty | Drop the reference test; let `own` rerun |
| `cmp::findings_examples` | D7. Baseline {a: 2, b: 1}; now a a: none; a a a: a; c: c; none: none; empty baseline, a: a; `None`: failed. `exit` 1 then 1: passes, note; 0 then 1: fails; 0 then 0: passes | A set for the multiset |
| `fnd::`, the six named above | 40 lines lower, the same identity; a changed line, another | Hash the line number; `[]` without `runs` |
| `ing::` `paths`, `share_examples`, `relayed` | 3.4: each row, keys, exit code, schema. D9: 0 of 0 fails; 1 of 1, 4 of 5, 80 of 100 pass; 79 of 100, 0 of 5 fail. D11: given `""`, answers as `ingest`; `step-results` accepts the relayed pass; a refused record: `ok: false` | `>` for `>=`; write no record |
| `ing::`, the sixteen named above | Their rows | Serve the first coverage again; drop the approval test; match across a line break |
| `grn::`, the twelve named above | Their rows; `flaky_once` also in record and cached result, the `.xml` copy the first report | Use the record's list alone; keep the second report; take at the head |
| `grn::` `suite_exit`, `line_tie`, `no_baseline_unchanged`, `killed_before_write_back` | D6, D8; with no baseline, the base's keys and no private key; 5.2 (4) | Drop the line for every exit code; leave `_cases` in `metrics` |
| `red::` `at_restores`, `at_cached`, `at_refused`, `at_refreeze_commit`, `killed` | D10, 5.2 (1), through `registered_gate` and a real job | Measure at the head |
| `dem::patch_id_report` | The record's `.xml` gone, the head's there; with neither, fails as built | Drop the fallback |
| `U/test_schema_fixtures.py`; the cross test | The schema's fixtures; N1 (not run) | - |

Environment: the template's, in `U/baseline_project.py`; a test that waits on a job passes
`--wait 120`. While building: the unit's files, `test_gate_*.py` and
`test_schema_fixtures.py`, less `tests/cross/`.

## 8. Order of work, and what the builder returns

Before the start: seam 2 on the stack. Order: schema and fixtures, `tools/build.py`; `BL` with `rec`,
`cmp`, `fnd`; `GI` and its command with `ing`; `GL` h1, h4, h5 with `grn`; h2, h3, `gate_red` with
`red`; `gate_demo` with `dem`; spec files; the cross test; `tools/check.py`. Not to touch: section
2's list, and any existing line of `GL`, `gate_red.py`, `gate_demo.py` but the two `def` lines that
gain `at`: `git diff <base>` shows insertions only.

The return is the template's seven; the read-back also searches `SP/` for `not applied` and
`unrestorable`.

**Open question.** The design says "the configured share" and gives no key or number.
Default: the constant 0.8; a yes to a key makes it `ingest.coverage_min`, `config-set`'s.
