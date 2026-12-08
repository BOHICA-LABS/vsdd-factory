# Widening: units in their own worktrees, and how they land

Written 2026-11-25 by the orchestration planner of `rewrite/workflows/widen-plan.js` and corrected for
`REVIEW.md`: how units are built without sharing a working tree, and how their work reaches `rewrite/v1`.
The order of work is `ORDER.md`; the plan form and the review rules are `UNIT-TEMPLATE.md` and
`REVIEW-CHECKLIST.md`; what the workflow scripts say is `SCRIPTS.md`. "Seen" marks what was run in a
scratch clone (section 9).

| Name | Meaning |
|---|---|
| R | The main checkout, `/Users/jmagady/dev2/vsdd-factory`, on `rewrite/v1` (the trunk). The session's directory |
| U | The units root, `/Users/jmagady/dev2/vsdd-factory-units`: beside R, not inside it; kept across a reboot |
| Unit `<key>` | Worktree `U/<key>`, branch `widen/<key>`, private refs `refs/widen/<key>/*`, record name `widen-<key>` |
| P | The plugin, `next/plugins/vsdd-factory` |

## 1. The scheme in short

- Every unit is built, reviewed and fixed in its own worktree. Once the slice's last units have reported,
  no agent works in R.
- Agents never move a branch or touch an index. The orchestrating session commits a unit's worktree when
  the unit reports (`seal`). Between phases an agent records a mark, a commit under `refs/widen/<key>/`
  made with a throwaway index, so a reviewer sees exactly what a builder or a fixer changed.
- A unit reaches the trunk as one commit, by fast-forward only, after it has been replayed on the trunk's tip
  and every check has passed in a worktree at exactly the commit that lands.
- Until the slice is complete nothing lands (the hold, 5.1). Closed units wait on the stack, one replayed
  on another above the trunk, and a unit that builds on them is cut from its top (5.2).
- Generated content is never merged; where two lines of work meet, the generator runs again (section 4).
- Up to 8 units are in flight at once (6 while two slice units still build in R), each one workflow of at
  most six agents: a rolling window, filled as `ORDER.md` section 3 says. Probe P3 sets the number again.
- The git side is one helper, `rewrite/tools/unit.sh` with `resolve_generated.py` and `unit_scope.py` (6.3).

## 2. Worktrees and branches

**Cut and removal.** The orchestrating session creates the worktree before it launches the unit, with
`unit.sh new <key> [<base>]`: a worktree and branch, its virtual environment, and the base recorded as
`refs/widen/<key>/onto`. A failed `worktree add -b` can leave its branch behind (platform item 41):
delete it before trying again. After the unit has landed, `unit.sh drop <key>`; it fails on uncommitted
files or an unlanded branch, and neither is forced without reading why.

**The commit it is cut from** is the trunk's tip or, for a unit that builds on units not yet landed, the
top of the stack (`unit.sh new <key> widen/<top>`): always a commit that passed every check, never R's
uncommitted files. The unit's plan, its wave's files and the helper must be in it, because every path an
agent is given is inside its worktree. So they are committed first, by path: `git -C R add` and
`git -C R commit -m "docs(rewrite): ..." --`, both with `rewrite/plans/widen`, the three helper files and
`rewrite/workflows/widen-*.js`, and nothing else. That is safe while slice units write in R, since they
use no git; it is also why a slice commit is never again built from a snapshot (5.1).

**Pointing agents at it.** A workflow step always starts in R: `agent()` takes no working directory, and
its `isolation: 'worktree'` gives each step a fresh worktree that the unit's next step would not see. So
the script gets `worktree` in `args`, builds every path from it, and tells each agent the one directory
it works in (`SCRIPTS.md` 1). A Grep or Glob with no path searches R: the likeliest slip.

**What a step can do outside R.** Seen from two workflow steps (one Fable, one Opus; Claude Code 2.1.331,
mode `auto`; no `sandbox` key in the user's or the project's settings): Bash, Write, Edit and Read worked
with no prompt in a new directory beside R, under `$TMPDIR` and in a linked worktree of a scratch clone;
`git worktree add`, a signed commit (`%G?` is `G`; the signing key is unprotected), a rebase and an
amend ran unattended; every Bash call starts in R again. So no Bash sandbox was on, against STATE.md's
line that the assistant's shell runs sandboxed: what stops `uv` reaching the package index is a local
proxy with its own certificate. Not seen: any of this from a Sonnet step, or under U itself. Probe P1.

**If the sandbox is on after all,** it refuses writes under `R/.git/worktrees/` and under `$HOME` (item
41), and U is under `$HOME`: an agent could neither build nor test there. Then U moves to the session
scratchpad (writable from a step; a reboot can clear it) or the sandbox is turned off for the session
that runs the widening; if P2 shows the orchestrating session's shell cannot write git's files, the
user runs `unit.sh` in a terminal. Sandbox or not, agents do not commit: the harness asks an agent for
a session trailer, which the user forbids, and a branch only the orchestrating session moves is what
makes a landing checkable. An agent's one git write is the mark (`.git/objects` and `.git/refs/widen/`
only, seen); it reads with `git --no-optional-locks status`.

## 3. Running the checks in a worktree

**The virtual environment.** `uv run --no-sync` in a worktree with no `.venv` was seen to create an empty
one and fail with `No module named 'pytest'`. Two ways work, both seen:

1. The worktree's own (chosen): `uv sync --frozen --offline` in `U/<key>/next` took 0.24 s from the warm
   cache and made a `.venv` of about 40 MB that git ignores. Every command is then the one the plans give.
   `unit.sh new` does it, falling back to `UV_SYSTEM_CERTS=1 uv sync --frozen` if the cache lacks a wheel.
2. Another checkout's: `UV_PROJECT_ENVIRONMENT=<that>/next/.venv uv run --no-sync ...` used it and created
   nothing. A reviewer who breaks code to see a test fail does it this way in a copy, never in the
   worktree. A reviewer's break copy is a `git archive` export of the unit's last mark or, where git itself is
   needed, a `git clone --no-hardlinks`; never `--local`, never an `rsync` copy and never a copy of the
   worktree (since 2026-12-05: a clone with `--local` shares the objects' files with the worktree, and a
   copied worktree's `.git` pointer leads back into the main repository); every test in it runs through
   the test queue (`rewrite/tools/test_slot.py`): one check fails outside a work tree (`shipped_files_are_not_gitignored`, from the unit `lint`
   on). The clone, seen: `S=$(mktemp -d) && git clone -q --no-hardlinks --no-checkout U/<key> $S/<key> && git -C
   $S/<key> fetch -q U/<key> refs/widen/<key>/last && git -C $S/<key> checkout -q --detach FETCH_HEAD`
   took three seconds, wrote nothing under U, and held the tree of the unit's last mark, `rewrite/spec`
   included; a test run from its `next/` with the unit's interpreter passed. A tree with no mark, or
   changed since its last one, is marked first (`unit.sh mark <key> <label>` touches no branch and no
   index). A detached worktree writes under `R/.git/worktrees/`, so only the orchestrating session
   makes one.

**The commands**, the same for builder, fixer, reviewer and confirmer, each as one Bash call:

```
cd U/<key>/next && uv run --no-sync python tools/build.py --check
cd U/<key>/next && uv run --no-sync python tools/check.py static
cd U/<key>/next && uv run --no-sync python -m pytest -q --ignore-glob='tests/cross/*' --deselect tests/hooks/test_latency.py
cd U/<key>/next && node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs
cd U/<key>      && python3 -B rewrite/tools/spec_lint.py
cd U/<key>/next && uv run --no-sync python tools/build.py        # builder and fixer only (section 4)
```

The check is `tools/check.py static`, in `unit.sh check` too. A base without the unit `lint` ignores
the word and runs the registry; above `lint` the bare command runs three tiers, `tests/cross` among
them, which a unit's own run leaves out.

**The scripts say the same.** `widen-build-unit.js` and `widen-fix-open.js` give every agent these
commands, and a reviewer and a confirmer the clone above (`SCRIPTS.md` 1 and 2). Before a launch
(section 7) the orchestrating session runs this from R, and launches only when it prints nothing:

```
for f in rewrite/workflows/widen-build-unit.js rewrite/workflows/widen-fix-open.js; do
  grep -q 'python tools/check.py static' $f && grep -q 'git clone -q --local --no-checkout' $f &&
  ! grep -qE 'rsync|python tools/check\.py($|[^ ]| [^s])' $f || echo "STALE $f"
done
```

A script is `STALE` when it lacks the word or the clone, names `rsync` or the bare command, or cannot
be read. Seen 2026-11-26: `STALE` for both scripts as they stood (finding `widen-wave2-spec-pass-C1-3`),
nothing for copies with the two check lines and the two copy texts replaced, `STALE` again for a copy
with only the check line replaced and for one with the check line removed.

The cross tests are left out with `--ignore-glob='tests/cross/*'`: once `tests/cross` is among the
`testpaths` (seam 1), `--ignore=tests/cross` leaves nothing out (tried with pytest 8.4.2; `wave-1/REVIEW-tools.md`,
WG1-tools-6).

An agent never installs anything (`uv sync`, `uv add`, `pip`) and never runs `uv` without `--no-sync`; it
reports a missing module. It imports the plugin only with `python -B`. A `__pycache__` under
`next/plugins/` now fails only that unit's checks, and `seal` deletes it.

**Whose failure it is.** The base passed every check and nobody else writes in the worktree, so a failure
is the unit's own, with one exception: a test that fails in a full run and passes when run again by
itself failed under the machine's load. At `db0d655c`, with the load average between 160 and 380,
`tests/unit/test_env.py::test_start_retries_on_the_next_port` failed in the full run and then passed
alone three times. Whoever sees a failure the base is not known to have runs that test once more alone;
only a failure that repeats is the unit's. The other kind is a finding for the test's owner (that one:
G1, `jobs-rest`) and holds nothing up; `unit.sh check` applies the same rule. `tests/hooks/test_latency.py`
measures the machine, so it is left out of every unit's run and read alone when a wave closes (5.5).
`tests/cross/` is left out of a unit's own runs, not of `unit.sh check` (6.1).

**Readings** at `db0d655c` in a fresh worktree were STATE.md's counts (30 of 30 checks; pytest 1,326
passed, 1 skipped). One full check took 15 minutes 41 seconds under that load, against about 3 minutes
on a quiet machine: full-suite runs are the scarce thing, so a builder runs its own test files while it
works and the whole suite before it reports. P2 takes the counts at the base of wave 1.

## 4. Generated files and the process record: one rule

**A generated file or region is never merged and never edited by hand; its generator produces it from the
merged sources.**

| Generated | Generator | In a unit's worktree | When the unit meets the trunk | On the trunk |
|---|---|---|---|---|
| The table and schema blocks of `workflow-lib/prelude.js`; the stamped regions of `P/workflows/*.js`, `tests/workflows/toys/*.js`, `P/agents/*.md`; `P/hooks/hooks.json` | `tools/build.py` | Builder and fixer run it after changing one of its sources and before their final checks; its output is committed with the unit | `sync` drops conflicting generated content, reruns the generator and folds its output into the unit's commit, before any check | Not run: the landed tree is the checked tree |
| `rewrite/findings/ledger.json`, `by-package/*.md`, `outcomes/ORDER` | `findings.py build` | Never. `seal` keeps the three paths out of the commit and restores them if an agent ran it | Nothing: no unit commit holds them | The orchestrating session, after each landing (5.4) |
| The generated part of `spec/packages/<ID>.md` and of `spec/registry.toml`; `spec/source-index.json` | `gen_packages.py`; `sections.py coverage --write-index` | Never. A unit that changes the spec runs `spec_lint.py`, which reads neither | Nothing | The same |

**What a unit writes of the record:** only its own new files, `rewrite/findings/outcomes/widen-<key>*.json`
and `sources/extra-widen-<key>*.json`. The orchestrating session writes the rest in R (`results/`, its own
outcome and triage files, `ORDER`, the generated files), so no path has two writers. A unit's findings
enter the ledger when it lands; until then they are in its saved result and its sealed commit, and
`still_open` is read from the result. Each finding a unit's agents write carries `packages`, the package
that must settle it (the unit's own, or another's for a foreign defect), and `on_slice_path`, which from
the widening on means "on the path of ordinary use" as `REVIEW-CHECKLIST.md` defines it. `findings.py` is
changed once to read `packages` from an entry of `extra-*.json`: without that a unit's finding about a
file under `next/` shows in no package's list (seen).

**The generated files stay tracked.** With one writer on one branch they cannot conflict, and a fresh
worktree has its by-package lists.

**`outcomes/ORDER` is written, not derived.** `findings.py` appends unlisted outcome files by modification
time. After a merge every file of a unit carries the checkout's time, and the order seen was `-confirm-2`,
`-confirm`, `-fix-2`, `-fix`, then the unit's own file: a first-round "fixed" applied after the
confirmation that reopened it. So the orchestrating session appends the landed unit's files in the order
they were written (`widen-<key>.json`, `-fix`, `-confirm`, `-fix-2`, `-confirm-2`; the workflow returns
it) before it builds. Seen: a reopened finding then reads `not-fixed`.

**Drift exists today:** at `db0d655c`, `sections.py coverage --write-index` changed the index, and
`ledger.json` with it. Regenerate both in the slice's next commit.

## 5. Landing

### 5.1 The rule for the trunk

`rewrite/v1` is the only line, and only the orchestrating session moves it, in three ways: the slice's
step-boundary commits; after the hold, a fast-forward to unit commits that passed every check at exactly
the commit that lands; and after a landing, a record commit of its own files under `rewrite/`.

**The hold.** Until the slice is complete (`ORDER.md` section 1) nothing of the widening lands, and
`unit.sh land` refuses while the file `rewrite/plans/widen/HOLD` exists. So the first real run is made
on the slice's own code, the trunk never holds the slice's uncommitted files beside a landed unit, which
nobody would have checked, and no record commit is built over sources that are not in it. Closed units
go on the stack (5.2). The orchestrating session removes `HOLD` when the slice is complete and the
story run has passed on the stack's top (5.3), and commits the removal with the first record commit.

**A slice commit is made from R's own tree,** when no slice workflow is writing there and every check has
passed: `git -C R add -A rewrite next`, then the two commits STATE.md describes. Never again from a
snapshot archive: `commit_snapshot.sh` stages a deletion for every path the archive lacks, so a commit
built from a snapshot taken before the trunk last moved (a commit of the plans is enough) undoes that
move. Seen: built after a landing, it put the landed unit's six files back to their old content and
deleted its outcome file on the trunk, while the working tree still showed them. The archives stay as a
net; a script that ever commits from one records the HEAD the snapshot was taken at and refuses when
HEAD has moved since.

**A record commit** is made only when `git -C R status --porcelain -- rewrite next` lists nothing but the
record's own paths, so that the generated files in it match the sources in it. That holds once the slice
is complete, since no agent writes in R after it.

Seen: a fast-forward refuses, and changes nothing, when R holds an uncommitted change to a file the unit
changed, and passes over unrelated uncommitted files such as `STATE.md`. A landing counts as a step
boundary under the user's leave to commit locally; a mark is an unsigned checkpoint commit under
`refs/widen/`, on no branch, deleted when its unit is dropped. Both are put to the user (`ORDER.md` 9.6).

### 5.2 The stack

A unit goes on the stack when it is closed (`REVIEW-CHECKLIST.md`, "Done"), sealed, and `unit.sh scope`
finds its changed files within its wave's `paths.txt`. `unit.sh stack <key>...` replays the first on the
trunk and each next on the one before; those that later units wait for go lowest, seams first, and
STATE.md holds the order. A replay (`sync`) folds the unit's seals into one commit, rebases it, resolves
what is mechanical (5.6), runs `tools/build.py` and folds its output in.

- **Check the top:** `unit.sh check <top> full`. Its tree is the trunk as it would be with every level,
  and the cross tests run there. If it is red, check levels by halving until the first red one is
  found: that unit's failure, or its collision with one below. The failures become findings for a
  `widen-fix-open` run in that unit's worktree, which sits on what is below it; the levels above wait
  and are replayed after the fix. Nothing is taken off a stack: replaying a unit without the unit that
  had been beneath it was seen to stop on a conflict in an additive file.
- **Cut from the top:** a unit whose After units are all on the stack is cut with
  `unit.sh new <key> widen/<top>` once the top has passed a full check (seen), and when it closes it
  is replayed onto the top of that time.
- **When the trunk moves** (a slice commit during the hold, a landing after it), the stack is replayed
  on it before anything more is cut from it. A level that stops or turns red there is a fix round.

### 5.3 A landing

After the hold, `unit.sh land <top>` moves the trunk to the top of a stack, which may be one unit. It
refuses unless the hold is off; R is on `rewrite/v1`; the worktree is clean; `refs/widen/<top>/checked`,
which only a green full check of a sealed tree writes, names the commit that would land; that commit
sits on the trunk's tip with one commit a level; and every level's changed files are within its wave's
paths. Seen: each guard refuses, and after a landing the trunk's commit is the checked one.

1. **Ending the hold.** When the slice is complete: replay the stack on that commit, check the top,
   and make the story run from the top's worktree (5.5, with `U/<top>` for R). The rules of wave 1 meet
   the story there for the first time, and one that blocks an ordinary command of the run is a blocker
   of its unit. Then remove `HOLD` and land.
2. **Land early** after that, whenever a unit closes: a stack of one, or of the levels that are ready.
   It is safe because nothing lands unchecked, units in flight do not see the trunk move, and each
   meets what landed at its own replay, where every check runs again. Hold back a unit that reports a
   departure from a promised interface until the change is written as a finding against every unit
   built against that interface.
3. **Record** in R (5.4), then `unit.sh drop` each landed unit.
4. **Tell.** A running step takes no message. A unit in flight learns of a landing where it next takes
   input: `landed_since` in the args of its next fix round.

### 5.4 The record after a landing

`unit.sh order <file>...` with each landed unit's outcome files in written order, then the orchestrating
session's own; it appends them to `ORDER` and runs `findings.py build`. Then `gen_packages.py`,
`sections.py coverage --write-index` and `spec_lint.py`. For every finding of the unit that is not fixed
or rejected, see that it shows in the list of the package that must take it, and write
`triage/widen-<key>.json` where it does not; one whose package has no unit still to come goes on the
close-out list in STATE.md. Commit named paths only (the ledger, the briefs, the index and registry,
`STATE.md`, `LOG.md`, `plans/widen/launch`) as `docs(rewrite): record <keys>`. A unit's commit is
`feat(next): <title> (<packages>)`, a fix run's `fix(next): ...`. No attribution, no session trailer,
never `--no-verify`.

### 5.5 Closing a wave

When the wave's last unit has landed. No new unit workflow is launched until the close is through; those
in flight go on in their worktrees.

1. **Every check in R,** where no agent writes: the commands of section 3 without the two exclusions,
   so the cross tests run; then `tests/hooks/test_latency.py` by itself. If the window's load fails
   that one, it is read again when fewer than three units are in flight.
2. **The story run,** from a shell outside the Bash sandbox (the session's own if P2 showed it is one;
   else the user runs the one command): `cd R/next && uv run --no-sync python -B tests/e2e/run.py
   story`, cheap tier, capped at 6 dollars a session and 12 over the close's attempts. Once `e2e-story`
   has landed, also its pull-request form; once `e2e-smoke` has, also the smoke tier; before the
   proofs, once, the roster tier (30 and 60 dollars).
3. **A failure of 1 or 2** is findings for a `widen-fix-open` run on the package that owns the defect,
   in a worktree `fix-<name>` cut from the trunk; it is confirmed, checked and landed like a unit, and
   1 and 2 are made again. No unit is cut from a trunk whose close is red.
4. The `rewrite/` generators, the snapshot archive, STATE.md, the record commit.

### 5.6 Conflicts

| The conflict is in | Rule | Who |
|---|---|---|
| A wholly generated file (`hooks.json`) | Take the trunk's copy; the generator rewrites it | Helper |
| A generated region of a hand-written file | Empty the regions in all three versions and merge the rest; if that is clean, the generator refills the regions | Helper |
| A file on the additive list, both sides only added rows | Keep both sides' rows whole, the trunk's first (`git merge-file --union --diff3`); then the checks | Helper |
| Anything else: the same hand-written lines changed twice; a side changed or removed existing rows; a file added on both sides, or added or deleted on one | Not the orchestrating session. The replay stays stopped with markers in the files, and `sync` takes the mark `conflict` of the tree as it stands. `widen-fix-open` runs there (`SCRIPTS.md` 2) with one finding per file naming both units' plans: Sonnet keeps both behaviours, Opus confirms `conflict..<the fixer's mark>`, which is the resolution and nothing else (seen). Then `unit.sh continue <key>`. Two owners of one file is also a finding against the wave's `paths.txt` | Fixer, confirmer |

**The additive list** is `rewrite/plans/widen/additive-files.txt` (`SHARED-FILES.md` says what belongs
on it). Seen to resolve: one-line rows in `tests/lint/roster.toml`, a section added to `config.py` by
each of two units, and multi-line rows in `hooks/registry.py`. Plain `--union`, which is what a
`merge=union` attribute does, spliced two multi-line rows into one; `--diff3` keeps each whole.

## 6. Needs, foreign defects, and the helper

### 6.1 A unit needs what a unit built at the same time is building

**Planned** needs are in `ORDER.md` section 6 and, exactly, in each wave's `ORDER.md`. For a promise, the
consumer codes against the cited signature or record shape. In its own tests it stands the provider in
with a fixture built to the promise, never with a copy in product code, and it writes
`next/tests/cross/test_<provider>__<consumer>.py` through both units' real entry points. Nobody can run
that test until both are on a stack: a unit's own runs leave `tests/cross/` out, the reviewer reads the
test against the promise, and `unit.sh check full` runs it at the consumer's level, with the provider
below. Its failure there is a finding of the consumer's unit, fixed with the provider's code in sight.

**Unplanned** needs are a planning defect, recorded against the wave's `ORDER.md`. The builder writes no
copy and no stand-in in product code: it builds what does not need the thing, lists the rest under
`deferred` and the need under `needs`, and is reviewed on what it built. If nothing useful can be built
it returns `blocked` at once. When the provider is on the stack the orchestrating session replays the
unit onto it and launches a continuation: `widen-build-unit` in the same worktree, with the deferred
part and the cross test in `notes`.

### 6.2 A unit finds a defect in a file it does not own

It does not edit the file, unless its wave's `paths.txt` gives it the edit as a hunk, and it does not
work around the defect. It writes a finding in its `extra-widen-<key>.json`, with the owner's package,
and, where it can, a test in its own test file that shows the defect, marked as an expected failure
naming the finding id. It lists the finding under `foreign_defects` and says whether it is blocked. The
orchestrating session routes by owner:

- **Landed:** `widen-fix-open` in a new worktree `fix-<name>` cut from the trunk; at once if the finder
  is blocked, otherwise batched per owner when the wave closes. The finder meets the fix at its replay,
  where its expected-failure mark comes off.
- **Slice code, during the hold:** a `slice-fix-open` round in R, as today; the finder meets it when
  the stack is replayed on the slice's next commit.
- **On the stack, or in flight:** added to the findings of the owner's next fix round, in the owner's
  worktree; the levels above are replayed after it.
- **A unit of a later wave:** left-for-builder against that package, with the resolution.

### 6.3 The helper

`unit.sh` with `resolve_generated.py` and `unit_scope.py`: `HELPER.md` has each command and what was
tried. The three files are in `rewrite/plans/widen/proto/` as they ran end to end in a scratch clone;
the orchestrating session installs them in `rewrite/tools/`. The commands: `new`, `mark`, `seal`,
`scope`, `slip`, `sync`, `stack`, `continue`, `check`, `land`, `order`, `drop`, `list`.

## 7. Around a unit's workflow

The scripts themselves (`widen-build-unit.js`, `widen-fix-open.js`, the two planning scripts, the probe
round and the install check) are in `SCRIPTS.md`: their arguments and the text that changes from the
slice's. Seams, wave planning and work that is not a worktree build are there too.

**Before a launch:** the script check of section 3 prints nothing; the unit's plan is in the commit it
is cut from; `unit.sh new <key> [widen/<top>]`;
the checks on the base, once per base commit, as `base_checks`; `unit.sh slip <key>` prints nothing; the
args saved as `rewrite/plans/widen/launch/widen-<key>.json` (in the repository, not the scratchpad); the
unit's row in STATE.md; launch; task id, run id and transcript directory into the row.

**After it reports:** save the result as `rewrite/findings/results/widen-<key>.json`.
`unit.sh slip <key>`: a path it prints is one of the unit's own, written in the wrong checkout; move it
into the worktree by hand and record a finding. This is the check that works while R holds the slice's
uncommitted files, since nobody else writes the unit's paths. `unit.sh seal <key> "feat(next): <title>
(<packages>)"`: each path it prints as outside the unit's lines is a finding for the fix round. Triage
`still_open`, `needs`, `foreign_defects` and departures by the rule of two passes
(`REVIEW-CHECKLIST.md`): a `widen-fix-open` round in the same worktree, or outcome and triage files in
R. The unit is then closed, and goes on the stack (5.2).

## 8. Resuming

**STATE.md holds,** in a section "Widening": U; the trunk's tip and the commit of the last quiet reading;
whether the hold is on; the stack, in order; the number of units allowed in flight; whether commits are
signed; each probe's result; what has landed since the last wave closed; the close-out list; and one row
per unit not yet dropped: key, packages and wave; state (`cut`, `building`, `reported`, `sealed`,
`fixing <round>`, `closed`, `stacked on <key>`, `conflict`, `landed`, `recorded`, or `blocked on <key or
finding>`); the base commit; the workflow (script, task id, run id, transcript directory, args file
under `launch/`); the saved result file; the one next action.

In the session that launched it, a killed workflow is relaunched with `resumeFromRunId` and its finished
steps return from the cache. A cold session reads the row, then the evidence: `unit.sh list`,
`git -C R for-each-ref refs/widen`, and the files in the worktree.

| What is there | Means | Carry on by |
|---|---|---|
| A worktree, no mark, no saved result | The builder was interrupted | The same args, with a note that a partial build is in the worktree to be continued |
| Mark `built`, no `extra-widen-<key>-review.json` | Built, not reviewed | The same args with `start_at: "review"` |
| A review file; fix or confirm files missing | Mid fix | `widen-fix-open` with the findings still open, from the review file and the last confirm file (or the transcript directory's `journal.jsonl`) |
| A saved result and a dirty worktree | Reported, not sealed | Section 7, after it reports |
| `rebase-in-progress`, and a mark `conflict` | A replay stopped on a conflict | `git -C U/<key> status`, then 5.6 |
| Clean, sealed, not an ancestor of `rewrite/v1` | Closed and on the stack, or waiting to go on it | STATE.md's stack order; `unit.sh stack` in that order, then 5.2 |
| The branch is an ancestor of `rewrite/v1`, the worktree exists | Landed, not recorded | 5.4, then `drop` |
| `HOLD` exists though STATE.md says the slice is complete | The hold was not ended | 5.3, item 1 |
| `MISSING-ON-DISK`, the branch exists | The folder was lost | `git -C R worktree prune`, `worktree add U/<key> widen/<key>`, `uv sync`. With no seal on the branch, `git restore --source=refs/widen/<key>/last --staged --worktree -- .` then `git reset -q`, both in the worktree, bring the last mark back uncommitted (seen) |

## 9. Before the first wave

Set up, in order: install the helper (6.3); write the scripts (`SCRIPTS.md`); `additive-files.txt` and
`HOLD` are in `rewrite/plans/widen/`; commit those and the plans on the trunk, by path (section 2). Then
the probes:

| Probe | Pass when |
|---|---|
| P1. A step works in a unit worktree. Cut `U/probe-a`; a one-step Sonnet workflow creates a file with Write, changes a tracked file with Edit, runs `check.py` there, `git --no-optional-locks status --porcelain --ignored`, the mark, and the reviewer's scratch copy (section 3) with one test run from it | 30 of 30; the status and `git diff --stat <base> <mark>` list exactly the two files; the test in the copy passes; no prompt reached the user; `git -C R status --short` is unchanged. If Write or Edit is refused: the user adds U with `/add-dir`, or U moves to the scratchpad |
| P2. The orchestrating session's own git and shell: `new probe-b`, `check probe-b full`, an edit, `seal`; the same for `probe-c`; `stack probe-b probe-c`; drop both | The check's counts are those of the trunk's last quiet reading and become `base_checks`; every command exits 0, none prints `Operation not permitted`; into STATE.md go `git log -1 --format=%G?` of a sealed commit and whether this shell is outside the sandbox (then it makes the story runs itself). If a commit prompts or fails on signing: `UNIT_NOSIGN=1` |
| P3. Load: the full suite in as many worktrees as units are allowed, at once; and as many one-step workflows launched together | All green, or red only by tests that pass alone; all return; the wall time is recorded; over 15 minutes, lower the number or find the other load |
| P4. The installed helper against a scratch clone (`UNIT_REPO`, `UNIT_ROOT`): the trial below, once more from `rewrite/tools/` | Every guard refuses as below; `build.py --check` clean on the scratch trunk; the `ORDER` lines in written order |

**What was tried** is in `HELPER.md`: three trials in scratch clones, the last at `0f52e854` with the
helper as it is in `proto/`. "Seen" in this file refers to them. Not run by any: the real full suite
through `check full`, anything from a Sonnet step, anything under U. So three things stay open until
the probes: signing in the orchestrating session's own shell (P2; unsigned if it prompts, and STATE.md
says so), U outside the repository (P1; the scratchpad if it fails), and how many units at once (P3).
