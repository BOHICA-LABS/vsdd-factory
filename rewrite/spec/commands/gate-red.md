---
kind: command
id: gate-red
package: G2
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.1]
---

# `vsdd gate red`

Measures that a story's new tests fail on assertions and freezes their identities; `--refreeze` records
changed frozen tests.

## Syntax

`vsdd gate red --story <id> --run <id>`; `--refreeze`. A job command ([[topic:long-commands]]).

## Pass condition

"The red gate passes when the stubs build, the new tests fail on assertions and not on build errors, and at
least half of the non-exempt new tests are red. The exemptions carry over: tests that are green by design
and wiring tests. The gate reads per-test results from the JUnit report named by `commands.test_report`.
Record `file="<path>"` for every case in the test report — `vsdd init` warns when the configured, readable
report names no file, because the gate's red record cannot then say which file a failed case is in.
New tests are the test identities missing from the report of the base commit. The gate records the identity
and file hash of every new test; those are the frozen tests. Which file is a test file follows the class
precedence: a path that matches a tests glob is in `tests` even when a source glob also matches, so the
tests in `src/parser/tests.rs` count and the test-writer may still edit that file after red. A test defined
in a file classed as `source` does not count." (Story kinds without a red gate: [[table:story-kinds]],
[[rule:tests-first]].)

## What the gate reads

- **Test identity.** `<classname>::<name>` of each `<testcase>` in the JUnit report.
- **The base report.** The identities at the story's recorded base ([[topic:worktrees]]). The gate runs the
  test command once on that commit, in a temporary detached worktree the worktree library makes and
  removes, and keeps the report as `local/evidence/_base/<sha12>.xml`; every story cut from the same commit
  reuses it. When the test command produces no report at the base, the base set is empty.
- **A red test.** A new test whose `<testcase>` holds a `<failure>`, or an `<error>` whose `type` ends in
  one of the not-implemented types held as a constant in code (`NotImplementedError`,
  `NotImplementedException`, `UnsupportedOperationException`): a stub that raises is the expected red. Any
  other `<error>`, and an `<error>` with no `type`, is a build or harness error, and one of those among
  the new tests fails the gate, named with the identity and the type.
- **Exempt tests.** A new test whose name contains `wiring` or `green_by_design`, compared without case.
  At least half of the non-exempt new tests must be red, and at least one test must be red, so exemptions
  alone never pass the gate. A new test that is skipped fails the gate, named, exempt or not: it cannot be
  judged; make it run or take it out.
- **Removal.** The first freeze reads the tests step's source-class diff from the base: no
  context lines, no renames, no textconv, the per-file pathspec read literally whatever the
  person's pathspec settings — and a context line the person's git prints nevertheless
  (`GIT_DIFF_OPTS`, `diff.interHunkContext`, a dropped `-U0`), like a blank context line printed
  bare (`diff.suppressBlankEmpty`), counts as context, ends the run of changed lines and never
  stands on both sides; a `source`-class hunk
  taking text out — what it removes, blanks and line ends aside, does not stand, character for
  character, in order, in what it adds — fails the gate, `red by removal: <path>`; a line that
  only gains text is a stub's. A `--name-status` answer outside the grammar is refused. A base
  test the head no longer reports fails, `red by removal: <identity>`. Its holder is the file
  that held the test at the base, read out of the base tree's own files (a base case whose file
  cannot be told is not named; a base case's `file` attribute is read against the base tree's
  own files, an absolute path naming its holder by its one ending, else by the classname rule,
  never against the story's worktree); where the classname rule finds several files, the holder
  is one of them, counts as changed when any of them is in the step's diff, and has the
  excuse counted over all of them. A holder the
  step changed or deleted excuses its gone tests only up to the number of the step's red,
  counted, non-exempt new tests in it — a fix story's regression test takes the base test's
  place in its own file, one for one (ORCH-727) — and the gone tests beyond that number are
  named, in the base report's order; the excuse is counted per file and spent once, a gone
  test taking one unspent red new test from the first of its candidates that has one,
  whatever the candidate sets (ORCH-1507). Where the holder is one of several files, a red,
  counted, non-exempt new test the report tells with no file — two files and more answer its
  classname, read against the base tree's own files — whose classname answers the same
  several files is spent on a gone test of those candidates before a red new test told in
  one of those files, once (ORCH-1734), and only within what the base counted: no more gone
  tests of those candidates are excused than red, counted, non-exempt new tests are told in
  those files. What stays refused under a report with no file names is a replaced test of a
  file whose classname a like-named file also answers, where no red new test is told in
  either file; a person answers it with a report that carries file attributes. A holder the
  step did not change excuses its gone tests one for one, up to the number of new identities
  the head's report holds in it,
  spent in the base report's order (ORCH-1478; a run-dependent name the shape of it: one
  identity gone, one new, ORCH-728), and when the head's report holds the holder's module as
  not imported — the import break, the loader's `unittest.loader._FailedTest.<module>` case
  of that module, or, with pytest as the runner, its collection-error case, the classname
  empty and the module read whole as the case's name: the case's own file where the report
  gives one, else the module read whole from the case's identity (its name, under pytest),
  compared for equality with the holder's dotted path and never by a bare tail (ORCH-1479;
  co-final-product-301-C1-1); an erroring test of the holder's own file, the holder's other
  tests having run, is no build error of the module (ORCH-1540); an error
  case the base's report already holds as a build or harness error excuses no holder: a module
  that did not import at the base held no test that ran at the base (co-final-product-301-C2-2).
  pytest's collection error
  stops its run, so the base tests of the modules that did import are named beside the build
  error, a limit of 1.0. Otherwise the gone test is
  named. A base test the
  head's report holds as skipped, when the base's report held it unskipped, is named
  `red by removal: <identity>: a test of the story's base is skipped`. A flag story's moved
  test is not gone.
  The removal lines come
  after the build or harness errors, the half rule and `no red test`. A stub only adds; a story whose new
  tests pass on its base is delivered: blocked, kind `conflict`, saying which behaviour stands on the
  base. The removal line of a path names, directly after its first clause, who wrote the lines taken
  out: each commit by its first twelve characters and, where exactly one story's delivery record holds
  it (its `merged_sha`, a commit of its `landed`, or a commit a merged delivery brought in — the third
  way reads the merged commit's first parent as the integration side), that story; a commit no record
  holds is named as such; at most two commits are named and the rest are counted; what the gate cannot
  read it says. The blame of those lines reads with the person's `blame.ignoreRevsFile` set aside, the
  project's own ignore list included: a commit that only rewrote the lines is named as their writer.
  Each git read of the naming lists the answers that are its own — an object the repository does not
  hold answers `<id> missing` to `git cat-file --batch-check`, and `merge-base`'s exit 1 says not an
  ancestor — and anything else is a fault and is said: a fault of the blame or of the shallowness read
  as `the gate could not read which commit wrote them`, a fault of a read about one commit as `its
  delivery record could not be read`, never read as a fact of ancestry or of absence. In a clone whose
  history is cut (a shallow clone), a commit at the cut is never named as the writer: its part says
  that this clone's history is cut at it and the writer cannot be read, and no story is named. A
  history a person cut with the repository's grafts file is read as git shows it: the line
  may name the commit at the cut as the writer, and its story as the delivery. A cut made with a
  replace ref is not read as git shows it: the tool's git children read history as the objects hold
  it and follow no replace ref (ORCH-1429), so the true writer is named. No step searches the
  history for the delivering story.
  Neither the re-freeze nor a withdrawal's early answer ([[table:flag-story-checks]]) reads it.
- **The file of a test.** The `file` attribute of its `<testcase>` when the report has one; otherwise the
  longest prefix of the classname (`.` and `::` read as `/`) that equals, or ends, the extension-less path
  of exactly one `tests`-class file — the file itself, extension included; two candidates name no file
  (VSA-12). A test whose file is classed `source` does not count. A test with no file found counts;
  `vsdd init` and `vsdd doctor` warn when the report names no files, because the exclusion then cannot be
  applied.
- **Frozen files.** Every file of class `tests` that the diff from the base to the head adds or changes.
  The record lists each with its SHA-256, and the new test identities ([[record:evidence]]).
- **Criteria.** A test covers criterion `AC-<N>` when its name contains `ac<N>` followed by a non-digit,
  compared without case (`test_ac2_rejects_empty` covers AC-2; `ac12` does not cover AC-1). The record
  keeps the map from criterion to test identities, which is what [[command:gate-demo]] builds its table
  from.

The worktree must be clean, as for every story gate ([[topic:gates]]).

At a hub the story's member measures (the widening's hub-gates): the configuration is the member's view,
the story's worktree is a worktree of the member's repository, and the cycle's baseline is the member's
`ingest.<repo>` ([[record:baseline]]).

## Red at a recorded commit

`--at <commit>` measures the red rule at a commit between the base and the head — never with
`--refreeze`. The commit is resolved with `rev-parse --verify <at>^{commit}` (a branch name or a tag
resolves too), the base must be its strict ancestor and it an ancestor of the head; the head itself
measures as built. A passing record at the commit is returned unmeasured; otherwise one job, keyed by the
commit (`gate red --at <sha>`, work `vsdd.gates.gate_red:work_at`), measures in a detached worktree at it
under the story's gate lock, and the record is `red.<at12>.json`. A kill leaves
`.worktrees/_tmp-red-<key>` behind, which the next measure at that key removes. At a commit whose tests
pass, the red rule fails and the failing record is written there — no frozen set is; the widening plan's
D10 wording "nothing is written" is departed from, reported by the unit's outcome.

## Re-freezing

"A review finding of category `test` ... is the test-writer's to fix, and the hook lets it change a frozen
test. The green gate would then fail on 'frozen tests unchanged'. So the test-writer's fix step ends with
`vsdd gate red --refreeze --story <id>`, which only the test-writer may run: it requires every changed
frozen test to still exist and to either pass or fail on an assertion, as the red gate does, and records the
new hashes as a re-freeze record on the head commit."

Made exact, as the code runs:

- The re-freeze needs a red record; without one it fails with `no red record`. A refused re-freeze writes
  no record, so the earlier one stands. A passing record for the head is returned as it is.
- The frozen set is computed afresh from the base to the head. A file the earlier record froze that is no
  longer in it is the failure `frozen test file removed`.
- When no file changed or was added, the record is written at the head with the earlier tests and
  criteria, and the suite does not run: an unchanged test broken by half-done code is not the
  test-writer's to mend.
- Otherwise the suite runs once. Each earlier identity must still be reported. Each earlier identity of a
  changed file, and each with no file, must pass or fail on an assertion: a skipped one fails the
  re-freeze, and so does a build or harness error among them. Each new test in a changed or unknown file
  must pass or be red as the red gate judges red; the half rule does not apply to a re-freeze. An
  unchanged test broken by half-done code does not refuse the re-freeze.
- The record carries the complete frozen set, tests and criteria at the head, with `refreeze: true`
  (finding P3SEAM-15). The gate itself does not re-check who may run it twice over: `--refreeze` is
  honoured only as the whole single-segment command of the caller, because only such a call carries the
  caller marker ([[topic:caller-identity]]), and the caller's row must hold `refreeze`.

## Who may call it

"`test-writer`, `clerk`; `--refreeze` the `test-writer` only."

## Writes

"Evidence `red.<sha12>.json` with the frozen test identities and hashes, read from the JUnit report"; with
`--refreeze`, "a re-freeze record with the new hashes of frozen tests the test-writer changed, written only
if each still exists and either passes or fails on an assertion" ([[record:evidence]]).

## Output and failure cases

The gate result ([[schema:gate-result]]), pending-shaped while the job runs
([[topic:long-commands]]). Evidence lookup for later gates: "For `red` it returns the latest passing
record, or re-freeze record, on any commit between the story's base and its head" ([[topic:evidence-lookup]]).

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. For a story that names a feature flag the gate follows F-STATES in
[[table:flag-story-checks]]: a story that ships behind a flag needs tests in three states, and a story that
removes a flag has rules of its own there.
