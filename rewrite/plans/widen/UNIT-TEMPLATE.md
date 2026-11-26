# Unit plan template for the widening

How every unit of the widening is planned. A planner fills in the form below; a Sonnet builder writes the
unit from the plan alone; an Opus reviewer checks the result against the plan by `REVIEW-CHECKLIST.md` in
this directory. The two files are a pair: each thing the plan must state is a thing the review checks.

## Where this comes from

The first milestone, the thin slice, was built as eleven units, each from a plan in eight sections
(`rewrite/plans/step-4/gates.md` is one). Most builders reported every test passing. The reviews then
raised 215 findings (3 blockers, 98 majors), and the confirmations after the fixes raised 101 more, about
half of them caused by a fix (`rewrite/findings/sources/extra-step[34]-*.json`; the runs are in
`rewrite/findings/results/`). Sixteen kinds of defect came back, fifteen of them unit after unit. The
eight sections keep their numbers, because the build and review instructions cite them. What changes is
what each must contain: for every kind, something the plan states up front, tagged `[K1]` to `[K16]`.
The last section lists the kinds with their evidence.

## Words

- **Unit, wave, base commit.** A unit is what one builder and one reviewer carry in one run. A wave is a
  set of units (`ORDER.md` names them) planned together. Each unit is built in its own git worktree cut
  from a base commit: the trunk's tip, or the top of the stack of closed units. A builder sees that
  commit and its own work, never a unit that is built at the same time.
- **Ledger.** `rewrite/findings/`: every known problem (a finding, with an id) and its outcome (`fixed`,
  `rejected`, `not-fixed`, or `left-for-builder` for the package that must take it).
- **Break.** A deliberate change to the code, made in a scratch copy, on which a named test must fail:
  the guard removed, the cached answer returned without a key, the lock made a no-op.
- **Ordinary use.** What a shipped file leads a person or an agent to do: an agent's method file, a skill,
  a workflow script, a user document, the default configuration.
- **Grant, early block.** A grant lets something happen: it approves a command, passes a gate, counts a
  review, delivers. An early block stops a mistake with a message while the guarantee is measured elsewhere.

## Instructions to the planner

1. **Read, in this order:** the unit's row in `ORDER.md` and its needs in section 6 there;
   `SHARED-FILES.md` (the rule for each file many units touch); the wave's `ORDER.md` and `paths.txt`
   (the unit's exact paths); the briefs `rewrite/spec/packages/<ID>.md`; every spec file they list and
   the files those link to; the findings assigned to the unit (section 6). If the slice built part
   of the package, also its slice plan (`rewrite/plans/step-<n>/`, the list "Left for when the build
   widens"), its results (`still_open` in `rewrite/findings/results/step<n>-<key>*.json`) and the code at
   the base commit. The code is what exists; the old plan is not.
2. **Verify, do not recall.** Open every interface you cite in section 4 in the code at the base commit.
   A statement about how git, a shell, another tool or the platform behaves is cited to the platform
   record (`rewrite/spec/platform.md`, `topics/platform-proven*.md`) or run by you in a directory made with
   `mktemp -d`, never in the repository; the plan gives the command and what it printed. What only the
   real platform can show is an open question that names the probe.
3. **Find the unit's open surfaces first** (5.4). They decide the design and when its review stops.
4. **Plan the whole package.** "Not at slice depth" is no longer an answer. Something is left out only
   when `ORDER.md` gives it to another unit or `rewrite/BACKLOG.md` holds it.
5. **Link, do not copy.** Where the spec gives a signature or a rule, cite the file and state only what it
   leaves open. Keep the plan under 28 KB. A numbered part that does not apply is written "None" with the
   reason in one line; it is never left out.
6. **State each seam exactly.** You cannot see the other plans of your wave. Take the interface from the
   spec where the spec gives it; a seam review of the plans follows.
7. **Do not settle what is the user's.** A new capability or a change of scope is an open question: the
   user has it restated to them, and answers, before it is designed.
8. **Return** what the planning workflow asks, and at least: files owned and extended, interfaces
   provided and needed, what the unit needs of a unit built at the same time, new shared names
   (section 4), open surfaces (5.4), open questions.

## The form

Start with: unit key, wave, packages, the briefs and spec files by path, the base commit, the plans it
builds on, and any path abbreviations.

### 1. Scope

- **1.1 Built by this unit.** One paragraph.
- **1.2 Already there.** For a package the slice built in part: the files and functions that exist at the
  base commit, from reading them.
- **1.3 Left out, and to whom.** Each item with the unit or backlog entry that takes it, and the loud
  refusal, with its test, that the unit gives when it meets the case meanwhile. It never guesses.
- **1.4 Ordinary use.** A closed table, each row naming its test in section 7. Rows that must work: every
  command, call, input and state that a shipped file leads a person or an agent to, with the file cited.
  Rows that must be refused or blocked: the plain form of each violation the unit exists to stop. This
  table is the unit's acceptance: the reviewer runs every row, and a case outside it cannot by itself
  hold the unit open (the checklist's stop rule). So leave nothing ordinary out. `[K5]`
  **The corpus.** Agents improvise shell that no shipped file names: read-only commands with pipes,
  quotes and here-documents, `python3 -c`, test runs, builds, commits in their own worktree. The
  slice's last two rules rounds were blocks of exactly such commands. They are collected in
  `next/tests/hooks/cases/ordinary-commands.toml`, from the transcripts of the probe rounds and of the
  first real run. A unit that reads shell text takes the whole corpus as rows that must pass, for
  every caller, through the real hook runner; an entry its rule must block is listed here by name
  with the reason. A new ordinary command found in review joins the corpus.

### 2. Files

One line per file under `next/`, saying what goes in it, in these groups. Every path is within the
unit's lines in the wave's `paths.txt`, and a new test file is named for the unit
(`test_<key>_*.py`); a path the unit needs beyond them is asked for in the return, not taken.

- **New.** Only this unit writes it.
- **Extended.** A file an earlier unit built: exactly what is added and what is changed, and which of its
  existing tests change and why. Nothing else in the file is touched.
- **Generated.** Named with its generator (`tools/build.py`); never edited by hand.
- **Spec files.** The files the briefs list under Implements, each with the sentences this plan's decisions
  change or add, so that the builder edits them with the code. A stale sentence in another package's spec
  file is not edited: it becomes a finding that carries the replacement text. `[K9]`
- **Not touched.** Nearby files of other units the builder may be tempted to edit, and what to do instead.

Test support: name the existing project builder the tests use (`tests/unit/_repo.py`, `story_ready.py`,
`gate_project.py`, `tests/hooks/rule_projects.py`), or say why none fits. Every fixture is a tracked file
that no `.gitignore` matches. `[K6]`

### 3. Interfaces this unit provides

For every function, command, record, schema or workflow result that another unit or a person relies on:

- The module and exact signature, or the command's syntax and arguments.
- **The path table.** One row for each way a call can end: measured now; answered from a stored record or
  a cache; pending; nothing to do; refused; could not measure; usage error; a dependency failed. Each row
  gives `ok`, the exit code, and every key of the result with its type or value. A key present on one path
  is present on all, unless the table says where it is absent. One named function builds the result on
  every path. `[K3]`
- **Errors.** Each exception class with its parent, its attributes by name, who raises it, and which
  exceptions may leave the function. "Never raises" is a promise a test holds against a corrupt input.
- **Messages that say what to do.** For a refusal or a block that names a command or a next step: the
  exact text, and a test that runs that remedy as the refused caller and sees it work. `[K13]`
- **Changed promises.** Any existing interface whose signature, result or refusals this unit changes, with
  every caller found by `grep` at the base commit and what happens to each.

For a unit of agent, skill or workflow files, sections 2 to 4 take the shape of the content, as
`rewrite/plans/step-5/agents.md` does; the path table then lists the results a step or a script can
return.

### 4. Interfaces this unit needs

- **In the code at the base commit:** module, function and file, as built.
- **Seams.** With a unit whose code is in the base commit: one test of section 7 goes through its real
  code, never a stand-in. With a unit built at the same time, only a need that `ORDER.md` section 6 or
  the wave's `ORDER.md` lists: the promise, cited with its signature. The builder codes against it,
  stands it in with a fixture in its tests only, and cannot see the other unit's code. Name the cross
  test, `next/tests/cross/test_<provider>__<consumer>.py`, which goes through both units' real entry
  points. The builder writes it and cannot run it: the unit's own runs leave `tests/cross/` out, and it
  first runs when the unit is stacked on the other (`ORCHESTRATION.md` 6.1). A need that is not listed
  is returned as a need, not built around.
- **One home for each fact.** Every constant, table, predicate, path layout, parser and helper the unit
  needs that already exists, with its home; search `next/` before defining anything. Whatever the unit
  defines that others will need is listed with its home as a new shared name, so that the seam review
  catches two units defining the same thing. A policy table is read, never retyped in code; where code
  needs its own typed view, a test loads the table and compares. No import of another module's underscore
  name: the name is made public by an edit listed in section 2, or asked for. `[K8]`
- **Facts about tools.** Each behaviour of git, a shell, the operating system or the platform that the
  design rests on, with the command that shows it and its output, or the item of the platform record.
  The slice was wrong about where a linked worktree keeps its refs, what `git patch-id` and `git diff
  --name-only` print, the exit code of `git config` for an unset key, and which branch `git rebase
  <upstream>` rewrites. `[K11]`

### 5. Design decisions

D1, D2, ...: each place where the spec was silent, ambiguous or contradicted itself for something this
unit builds, with what you decided and why in two or three lines. Choose by these goals in order: correct
and enforceable; low touch; restartable; lean. A decision that changes or adds to a spec file names the
file. Then four lists, each required.

**5.1 When it cannot measure, and input it does not expect.** For each check, gate, rule, lookup and
count: a row for every way its input can fail (the file is absent, unreadable, does not parse, fails its
schema; the configuration is invalid; a dependency raises or times out; the tool is missing; the set is
empty) and for each unexpected but legal input (an id that is not safe as a path segment; a name with a
space, a non-ASCII letter or a glob character; a record over its cap). Each row gives the result, the
message and the test. The result is never a pass, an allow, "done", an empty success or a silent default,
and never a traceback where a refusal is promised. A broad `except` exists in the code only if it is a row
here, with what it returns and what it logs. `[K4] [K15]`

**5.2 Kill points and shared state.** For each operation that makes more than one write (files, refs,
worktrees, records): the order of the writes and, for each gap between two, what a kill or an exception
there leaves (a lock still held, a run not ended) and how the next run tells and finishes or undoes it.
Every write is atomic (a temporary name in the same directory, then a rename; temporary names are ones
the pruning removes). For each record that more than one process writes: the one lock, and the rule that
the read, the decision and the write happen under that lock, never on something read before it was taken.
A mechanism with more than two states (a job, a product, a run, a lock entry) gets a table of state
against event, and the code is one loop over that table, so that a later fix adds a row and not a branch.
`[K10] [K7]`

**5.3 Destructive actions.** Each delete, kill, overwrite, forced move of a ref and edit of a file a
person owns: the proof checked first that the target is the tool's own (not that it looks like it), and
the test in which the proof fails and nothing is touched. `[K14]`

**5.4 Text the unit reads but does not control.** Each place the unit decides from text someone else
writes: a shell command, git's arguments, a path, a heading, a glob, a tool's output. For each:

1. What rests on the reading: a grant, or an early block with the place the guarantee is measured and the
   test of that measurement. Nothing measures what the rules that read shell text guard (`read-walls`
   and `write-scopes` for Bash, `secrets`, `bash-destructive`, `bash-git`). That question is before the
   user (`ORDER.md` 9.6), and until it is answered the plan takes this default: an early block that
   passes what it cannot read, as `ORCH-8` made `tests-first`; the limit stated in the rule's spec file,
   in a sentence a user can act on; and a list of what a stricter answer would change, as changes to
   the grammar and not to the design. `merge-guard` stays as built. Any other block with no measured
   backstop is an open question for the user, not a design.
2. The grammar: the forms it reads, listed positively.
3. Everything else: a grant refuses it; an early block passes it without a word. Neither guesses.
4. The tests: the rows of 1.4; for a grant, a second checker written from the spec's sentences and not
   from the code, and a differential test of the two over generated texts.
5. Known forms outside the grammar: one ledger entry (the open list of the checklist), not code.

A surface with such a grammar is closed; one without is open, and is reported as such. `[K5] [K7]`

### 6. Findings

Every finding assigned to the unit, and every ledger id that `ORDER.md` names for it. A package built
by several units has each of its open and `left-for-builder` findings assigned to exactly one of them,
in `rewrite/findings/triage/widen-wave<N>.json` (key `unit`); a unit that alone builds a package takes
all of that package's list. A finding assigned to another unit is not planned here, even when it
touches the unit's files: say so in one line and hand over what you know. A finding the unit itself
writes names the package that must settle it.

For each finding: the id; its parts, numbered (the finding's own resolution, clause by clause); and for
each part one of: the change and its test in section 7; another unit, with the resolution handed on; spec
text only, with the file and the sentence; rejected, with a reason a reviewer can check. State the outcome
the builder records. It is `fixed` only when every part is built here or was already confirmed built.
Otherwise it is `left-for-builder`, with the text "Built here: ...; remainder for <package>: ...". A
finding about spec text is fixed by the spec edit, never by code that happens to be tidy. `[K2]`

### 7. Tests

A table: the test (file and name); what it proves; its break, the smallest change to the code after which
it must fail. A test for which no break can be written proves nothing and is dropped. `[K1]` Required
rows:

- for each interface of section 3, one test over its path table: key set, types and exit code on every
  path, against the schema;
- each row of 1.4, through the real entry point (the launcher `bin/vsdd`, the hook runner fed a payload,
  the workflow harness), not an inner function;
- each row of 5.1; each gap of 5.2, with the kill injected and the next run made; each action of 5.3 with
  the proof failing; the tests of 5.4;
- each part of each finding of section 6; each table tie and seam test of section 4;
- for a test that something is refused for a reason, the same input first accepted with the reason absent,
  or the refusal proves nothing;
- for each rule the spec states as a count, a ratio, a threshold or a condition (how many tests may be
  exempt, which criteria count as covered, which files a re-freeze judges): a table of worked examples,
  each answer worked out by hand from the spec's sentence and not from the code, with the boundary on
  both sides (none, one, exactly at the limit, one past it, the empty set). Each example is a test, and
  the table cites the sentence. `[K16]`

The environment, for every test: `[K6]`

- projects are built under pytest's `tmp_path`; nothing is written into the repository and no tracked
  file is changed and restored;
- child processes get a closed standard input and an explicit environment: `LC_ALL=C`,
  `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, the identity set by the fixture, and nothing
  taken from `HOME` or from where `uv` happens to be installed;
- paths are compared after both sides are resolved (the temporary directory is behind a symlink on
  macOS), and file names come from git with `-z`;
- a unit that lists or commits files has one test project with a space and a non-ASCII letter in a name;
- a test that waits on a port, a process or a clock states its bound and holds it while eight suites run
  on the machine at once; one that fails only under load is a finding for its owner, never weakened;
- a driver that starts a real session builds its project outside the platform's temporary tree, where a
  project's `CLAUDE.md` is not loaded (`PR3-1`).

### 8. Order of work, and what the builder returns

What must be merged and passing before the builder starts; the steps in order, with generated files first
(a schema edit, then `tools/build.py`); what the builder must not touch. Then the return: `[K12]`

1. every test name of section 7 with passed, failed or absent;
2. the break report: each break applied in a scratch copy, and the test that failed on it;
3. each departure from the plan, also written as a finding;
4. the spec read-back: each spec file of section 2 read sentence by sentence against the code, the
   sentences changed, and a search of `rewrite/spec/` for every name the unit removed or renamed `[K9]`;
5. what each check printed, copied, not summarised;
6. the outcome of every finding of section 6, in parts;
7. each cross test written, which was not run, and each need of a unit built at the same time that
   the plan did not list.

## Why each requirement is here

Counts are of the eleven slice units; the ids are ledger ids.

| | Kind | In the slice | The plan states |
|---|---|---|---|
| K1 | A test that cannot fail | 11 units, about 45 findings. With the semaphore removed, all 19 job tests passed (`S3R-jobs-9`) | 7: a break per test. 8: the break report |
| K2 | A finding marked fixed when part of it was built | 10 units. Six outcomes at once (`S3R-survey-5`) | 6: parts; `fixed` only when every part is |
| K3 | A promised result in another shape on one path | 11 units. The cached green result had no `changed_files` (`S4R-gates-10`) | 3: path table, one builder, errors. 7: one test over every path |
| K4 | A check that passes or allows when it cannot measure | 7 units. An invalid `factory.toml` switched `tests-first` off (`S4R-rules-10`) | 5.1 |
| K5 | A rule or parser that lists what to stop, extended one spelling at a time | 2 units, six and five rounds, 57 of the 101 confirmation findings. Ended by a grammar (`ORCH-2`) and by a gate that measures (`ORCH-8`); the last two rounds were ordinary commands blocked | 5.4, and 1.4: what must pass, the corpus included, and what must block |
| K6 | Works only on the builder's machine | 9 units. A fixture that git ignored was never tracked (`ORCH-9`) | 7: the environment. 2: tracked fixtures |
| K7 | A fix that opens the next gap | 11 units. A fix added an `rmtree` that would delete a person's repository (`S3R-state-core-C1-1`) | 5.2, 5.4: tables a fix extends. 5.3. The checklist's fix rules |
| K8 | Two definitions of one thing | 9 units. Two readers of acceptance criteria that disagreed (`S4R-verdicts-7`) | 4: one home for each fact |
| K9 | A spec sentence left saying what the code no longer does | 11 units (`S4R-rules-13`) | 2: files and sentences. 8: the read-back |
| K10 | A kill or a second process leaves a state the next run cannot finish | 7 units. `init` killed between two steps answered "ready" for good (`S3R-state-core-2`) | 5.2 |
| K11 | A tool that does not behave as the plan assumed | 8 units; the list in section 4 (`S3R-records-26`) | 4: each fact with its command |
| K12 | An account that does not match the tree | 7 units. Four broken tests of an earlier unit reported as the unit's own (`S4R-rules-12`) | 8: the return |
| K13 | A message whose remedy does not work | 6 units. A printed git command that git refuses (`S3R-survey-8`) | 3: the text, and a test that runs it |
| K14 | A destructive action with no proof of ownership | 4 units. `update-ref` with no old value replaced a branch (`S3R-state-core-3`) | 5.3 |
| K15 | Legal but unexpected input crashes or escapes | 6 units. A decision id `../../../escape` wrote outside its folder (`S3R-records-19`) | 5.1: the input rows |
| K16 | A computed rule that does not compute what the spec states | 1 unit, three of its eleven majors: exempt tests counted as red, criteria never read, a re-freeze that judged unchanged tests (`S4R-gates-7`, `-4`, `-8`) | 7: worked examples from the spec's sentences, with the boundaries |
