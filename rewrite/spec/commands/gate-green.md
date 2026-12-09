---
kind: command
id: gate-green
package: G2
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.1]
---

# `vsdd gate green`

Measures build, full suite, lint, format and unchanged frozen tests on a story's head commit and writes the
diff patch.

## Syntax

`vsdd gate green --story <id> --run <id>`; `--since <commit>`. A job command ([[topic:long-commands]]).

## Pass condition

"The green gate passes when the configured build, full suite, lint and format commands pass on the head
commit, no stub marker remains, the frozen tests are unchanged since the latest red or re-freeze record,
and for a UI story the configured UI check passes. On a project with a baseline, 'pass' means no new
failure: a test, lint finding or format finding that the baseline lists does not fail the gate, and
anything else does" ([[record:baseline]] states the comparison once, under Judgement). What the green
gate adds to it:

- Before the commands run, the gate takes at the story's base, in a detached worktree, every part of the
  baseline that can rise under today's configuration — that is the first green's work after an import or
  after `commands` were filled in. A corrupted record is strict with `metrics.baseline_error`.
- With the baseline, the suite's exit code fails the gate only when the report lists no failed case; the
  comparison is not built while the record is missing, and the result says so.
- Every new finding is named: `new <part> finding: <tool> <rule> <path>:<line>`. A finding part —
  `lint`, `format` or `scan`, with its report key configured or not — that failed at
  the baseline and has no report cannot fail this gate while the command exits with the status the
  baseline recorded; another non-zero status is not excused, and refuses with one line that names both
  statuses and the remedy (`commands.<key> failed (exit N): it exited <recorded> at the baseline, and
  another status is not excused; configure commands.<report>, which compares findings by name`). For a
  death by signal, or a command that did not run (exit -1), the line says so in place of the second
  status. A command of such a part that cannot start at the story's head (exit 126 or 127) keeps its
  failure line whatever the verdict: a tool that never ran is no inherited failure. The cost of the
  status rule: a tool whose exit status counts or encodes its findings fails a story that changes that
  status; the remedy is the part's report key. A tests part in mode `exit` refuses with a line that
  says what happened: `commands.test failed (exit N)` with the judge's note, a present 126 or 127
  included; for a suite that exited 0 while its report names failing cases, the line reads
  `commands.test exited 0 and its report names failing cases` with the note. The remedy the line
  names is this gate's: it measures the part again once it has kept a readable report of the suite
  at the story's base, at the path `commands.test_report` names — the run that first keeps the
  report measures the part at the next run — a record that holds a death by signal in either shape
  included, and no step named where the base's own suite cannot write one.

`metrics.baseline` is `""`, `not applied` or the record's name; with a name the metrics also carry
`inherited` (int), `fixed` (at most 50) and `notes`, and `flaky` in the result and the record. A
`docs` story's green gate "runs the documentation check
(`commands.docs_check`)" as well as the others — see [[table:story-kinds]]; a story with `ui` also needs
`commands.ui_check`, and a story whose kind or frontmatter requires a check that is not configured fails
the gate, naming it. The static checks — the red record, the frozen files, the stub marker and the
required checks — run first: if one fails, no command runs and the failing green record is written.

Two parts of the condition, made exact:

- **A red record must exist.** For a story whose kind has a red gate ([[table:story-kinds]]) the gate fails
  with `no red record` unless a passing red or re-freeze record exists on a commit between the base and the
  head ([[topic:evidence-lookup]]). "Unchanged" then means that every frozen file of that record has the
  recorded SHA-256 at the head.
- **The stub marker** is the literal string `VSDD-STUB`. The test-writer puts it in a comment on every stub
  it writes; the gate fails while any file of class `source` at the head contains it.

The worktree must be clean, as for every story gate ([[topic:gates]]).

At a hub the story's member measures (the widening's hub-gates): the configuration is the member's view,
the story's worktree is a worktree of the member's repository, and the cycle's baseline is the member's
`ingest.<repo>` ([[record:baseline]]).

## Who may call it

"The story's builder, `clerk`."

## Writes

"Evidence `green.<sha12>.json`; the diff patch `diff.<sha12>.patch` from the story's base — `diff.<since12>-<sha12>.patch`
when `--since` narrows the range, so a narrowed patch never replaces the whole patch the next run's full
review is given (PL4-6); the test output as `green.<sha12>.log`" — "Its result carries `diff_patch`, the
path of the patch it wrote for the head, `test_output`, and with `--since` the range's `changed_files`
(the one definition is `vsdd.state.verdicts.changed_files`); the record's `diff_patch` field and its
`patch_id` are always the base to the head" ([[record:evidence]]). The whole base-to-head patch is
written again on every call, a cached result included.

## Output and failure cases

The gate result with `diff_patch` ([[schema:gate-result]]). A result that did not pass names, in the
line after its first failure, each hand commit the story's closure records and the head holds
([[table:team-delivery-checks]]); the answers that end the measurement early (`_failed`: a dirty
worktree, a head that moved, refused evidence) name none. The flaky rule is stated once, in
[[record:baseline]]; the gate result lists the flaky tests in `flaky`, and the list reaches the unit's
closure record with the evidence.

Evidence lookup: "For `green` and `demo` it returns the record for the head commit, or one whose patch id
equals the head's after a clean rebase" ([[topic:evidence-lookup]]).

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. In a project that uses feature flags the gate also applies the checks of
[[table:flag-story-checks]] whose `form` names it.
