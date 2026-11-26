# Review checklist for a widening unit

What the reviewer of a unit does, in order; what the confirmer does after each fix; what counts as a
finding at each severity; and when a unit is done. It is the pair of `UNIT-TEMPLATE.md` in this directory:
the section numbers and the tags `[K1]` to `[K16]` are that file's.

## How a unit runs

A Sonnet builder writes the unit from its plan. An Opus reviewer, who did not write it, reviews it once.
Then comes one fix round of two passes: a Sonnet fixer takes every finding and an Opus confirmer checks
each fix; what the confirmer leaves gets one more fix and one more confirmation. The unit's run ends
there; the stop rule below says what becomes of anything still open.

Four practices of the thin slice are kept, as steps 3, 5, 7 and 8 below: rerun every check; check each
promised interface; break the code and see a test fail; check each recorded outcome. The stop rule is
new: in the slice the two units that read shell text took six and five rounds, because each confirmer
searched afresh and found new spellings.

## Rules for reviewer and confirmer

- Trust nothing in the account. A claim is a command you ran or a line you read; cite it.
- Change nothing in the unit's tree. You write only the findings and outcome files your task names. Break
  code only in a scratch copy outside the repository, made as `ORCHESTRATION.md` section 3 gives it (a
  clone of the unit's last mark, never a plain copy of `next/`): change the copy, and from the copy's
  `next/` run the named test with the interpreter the checks use
  (`<checkout>/next/.venv/bin/python -B -m pytest -q -p no:cacheprovider <file>`). Where the text of
  your task gives another copy or another check command than that section, the section stands: follow
  it and say so in your result.
- The tree passed every check at the base commit and no other unit writes to it. So a failure is this
  unit's, a broken test of an earlier unit included, with one exception. Up to eight suites run on the
  machine at once, and a test can fail under that load. Run a failing test that is not the unit's own
  once more by itself: if it passes, it is a minor finding for the package that owns the test, it does
  not hold the unit open, and you go on; if it fails again, it is the unit's.
  `tests/hooks/test_latency.py` and `tests/cross/` are not part of a unit's run
  (`ORCHESTRATION.md` section 3).
- A finding states the class, not only the example: the rule that is broken; every instance found, as
  numbered parts; the smallest reproduction with its output; the proposed fix; the test and its break. Ten
  spellings of one gap are one finding.
- Each finding says whether it is on the path of ordinary use. It is when it fails a row of the plan's
  1.4, 5.1 or 5.2 or a promise of section 3; when you cite the shipped file that leads a person or an
  agent to it (report then that the plan lacks the row); or when a rule blocks a command of the corpus
  of ordinary commands, or one of its kind that the corpus lacks: read-only shell, a test run, a build,
  a commit in the caller's own worktree, as an agent improvises them with pipes, quotes,
  here-documents and `python3 -c`. No shipped file names such commands, and the slice's last two rules
  rounds were blocks of them. Give the command, so that it joins the corpus. A finding is not on the
  path when it needs input written to get round a rule, or calls that overlap and lose nothing.
- A finding names the package that must settle it, which is the unit's own unless the defect is in a
  file another unit owns.

## The reviewer, in order

1. Read the plan in full and the unit's row in `ORDER.md`, before the builder's account.
2. List what changed against the base commit: `git --no-optional-locks status --porcelain --ignored`,
   which writes nothing (and `git diff --name-status <base>` if the tree holds commits). A changed file
   that section 2 does not list, or that is outside the unit's lines in the wave's `paths.txt`, is a
   finding. So is a file the tests read that git ignores (a `!!` line). `[K6]`
3. Run every check and compare the numbers with the builder's `[K12]`. Also run
   `uv run --no-sync ruff check --no-cache --select F821,F822` over the unit's files: an undefined name is
   a finding. For a unit of wave 2 or later, run the default ruff rule set too (`uv run --no-sync ruff
   check --no-cache`) over the unit's files: a finding in a new file is a finding, and so is one added
   in an edited file, counted against the same file at the base (`wave-2/ORDER.md` 7, rule 4).
4. Every test name of section 7 exists, is collected and passes. A cross test the plan names
   (`tests/cross/`) cannot be run here: read it against the promise as the wave's `ORDER.md` states
   it, and against the unit's own fixture that stands the other unit in; a difference is a finding.
5. Interfaces `[K3] [K13]`. Each has the plan's name, module and signature. For each row of each path
   table, bring that path about (the cached answer, the refusal, the failed dependency) and compare the
   key set and the exit code. Raise each error. Run each remedy a message names. Count the rows checked
   and the rows as promised.
6. Ordinary use. Run each row of 1.4 yourself through the real entry point, not through the unit's test.
7. Breaks `[K1]`. Apply the plan's break for every test that guards something (the refusal rows of 1.4;
   5.1, 5.3, 5.4; section 6) and for one in three of the rest. If one break fails no test, apply them all.
   A branch that no test reaches is tested or removed.
8. Ledger outcomes `[K2]`. For each entry: every part in the plan's section 6 is built and its test fails
   on its break; what the entry says is true of the tree now; a remainder names its package and a
   resolution. Count the entries checked and confirmed.
9. The lists of section 5. 5.1: bring about each row, and search the unit's code for `except Exception`,
   a bare `except` and a default returned from a handler; each is a row of 5.1 or a finding `[K4] [K15]`.
   5.2: raise at each gap and run again; run two processes at once `[K10]`. 5.3: give each action a target
   that is not the tool's `[K14]`.
10. The code against the plan. Read all the unit's code beside section 5 and the spec files of section 2:
    each decision is built as written, and nothing is built that no section asks for. Computed rules
    `[K16]`: for each rule the spec states as a count, a ratio, a threshold or a condition, work two of
    the plan's examples and one of your own out by hand from the spec's sentence, then run them; a
    rule of that kind with no worked examples is a finding. One home `[K8]`:
    search `next/` for a second definition of each constant, table, predicate and helper the unit adds,
    and for imports of another module's underscore names.
11. Spec read-back `[K9]`. Read each spec file of section 2 against the code, and search `rewrite/spec/`
    for the names the unit removed.
12. Environment `[K6]`. Run the unit's own tests once more with `GIT_CONFIG_GLOBAL=/dev/null`,
    `GIT_CONFIG_NOSYSTEM=1`, a non-English `LC_ALL`, standard input closed, and `TMPDIR` set to a symlink
    to a directory with a space in its name.
13. The surfaces of 5.4, once `[K5]`. On a closed surface, try to make the grammar accept a text that does
    something other than what is granted; each success is a finding. On an open surface, try at most
    thirty further cases, one per construct and not one per spelling; what gets through goes into the open
    list below, not into findings of its own.

The verdict gives the counts of steps 5, 7 and 8, the rows of 1.4 that hold, and the departures that are
right, which the orchestrating session passes to the units built against the promise.

## The fixer

The fixer takes every finding it is given, the minor ones and every numbered part included. For each it
fixes the rule and not the example, searches the unit for the same pattern, and adds a test that fails on
its break. A fix extends the table of 5.2 or the grammar of 5.4. It does not add a branch beside them, a
new mechanism, or a destructive action that 5.3 does not list `[K7]`. It keeps the promises of section 3
and touches no file outside section 2; where it cannot, it changes nothing and says so. It returns, for
each finding, the files and functions it changed.

## The confirmer, in order

1. Run every check, the `ruff` lines of step 3 included.
2. For each finding and each numbered part: the problem is gone; the test fails on its break; a
   rejection's reason holds.
3. Beside the fix `[K7]`. Read every function the fixer changed, and its callers. Look for: a branch no
   test reaches; a path of section 3 that changed; an import, a key or a row that was dropped; a new
   delete, kill or overwrite; a spec sentence the fix made stale; a file outside section 2.
4. Run the rows of 1.4 again.
5. Search no further. A confirmer does not sweep the unit again: its field is the findings, the changed
   functions and 1.4. What it meets on the way is recorded by the same rules, and a case outside 1.4 on an
   open surface goes into the open list.

It lists what is still open, keeping the ids, and anything new under a new id, saying whether a fix
caused it.

## Severity

Severity follows the effect on ordinary use, not the cleverness of the case.

- **Blocker.** A row of 1.4 does not work. An interface other units are built on is missing or unusable.
  The unit can destroy or lose a person's work or the project's state. A grant lets through, in a plain
  form, what it exists to hold. The checks cannot be run.
- **Major.** Wrong behaviour on the path of ordinary use, an ordinary command blocked included. And,
  wherever it is found: a check that passes or allows when it cannot measure; a computed rule that
  gives another answer than the spec's sentence; a promised interface that
  differs on any path, unless the builder reported the departure and it is right; an outcome `fixed` that
  is not, in any part; no test that fails for a guard, a refusal, a path or a part of a finding; a state
  after a kill that the next run cannot finish; a test that passes only on the builder's machine; a change
  to another unit's file or to a promise that the account does not report; a regression of something an
  earlier pass confirmed; a grant built on an open surface; a grant that accepts a text which then runs
  something else.
- **Minor.** Anything else worth fixing: a message that misleads while its remedy works; a second
  definition that agrees today; a stale spec sentence (major when a finding marked fixed was about it);
  dead code; a race that needs overlapping calls and loses nothing; a case outside 1.4 on an open
  surface; a text a grant accepts that then runs nothing.

## The stop rule

**Rounds.** A fix round runs two passes. After it the orchestrating session reads what is still open.
Only a blocker, or a major on the path of ordinary use, gets another round, again of two passes.
Everything else is assigned to the package that must settle it, as `left-for-builder` with a concrete
resolution, in an outcome file and a triage file. Nothing is dropped, and nothing stays open without an
owner.

**The open list.** One minor entry for each open surface of a unit, addressed to the package that owns the
surface: "Open list for <package>", then every case with its exact input and what was measured, then the
change of approach that would close the class. It does not keep the unit open. A later confirmation
measures the list again and replaces it; there is never a second. The same single entry serves a mechanism
of 5.2 whose remaining races lose nothing and heal on the next call.

**The same class twice.** When a confirmation finds a second case of a class already found on the same
mechanism, the fix covered the example. The confirmer writes one finding, "class not closed", with the
cases, and proposes the change of approach: a grammar in place of a list; one loop under one rule; a
guarantee measured elsewhere; a differential test in place of chosen cases. The orchestrating session
sends that class to no further patch pass. It has 5.2 or 5.4 of the plan amended, asks the user first
when the change is a new mechanism in the product, and the next round builds the new approach.

**Done.** A unit is done when all of these hold: every check passes in its tree, run by a confirmer and
not only by a fixer; every interface of section 3 is as promised, or its departure is recorded and passed
on; every finding of section 6 has an outcome a reviewer confirmed; every row of 1.4 holds; no blocker is
open, and no major on the path of ordinary use; everything else open has an owner and a resolution in the
ledger; the unit's spec files say what the code does.

**Where the rest goes.** In this order: the package that owns the file, when a unit of it is still to be
built (`ORDER.md` and `PACKAGES.md` say which); else the package whose check would catch it and has a
unit still to come (the lints of B6 in `lint-close`); else `close-out`, the unit of wave 6 that
`ORDER.md` names for exactly this, from the list the orchestrating session keeps in
`rewrite/STATE.md`. A finding goes to a proof (E3, E4, M5) only when nothing but that proof's run can
measure it; a defect in code is never parked there, since the proofs come after `close-out`. A
resolution names the file and the function, the rule to build, and the test with its
break; "look into it" is not one. A limit the build means to ship with is written into the spec file
that owns the fact, and the user sees the list of such limits before cutover. Only the user moves
anything out of 1.0: such an item goes under "Waiting on the user" in `rewrite/STATE.md`, with the
default that stands meanwhile.
