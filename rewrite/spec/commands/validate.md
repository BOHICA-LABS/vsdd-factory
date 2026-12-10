---
kind: command
id: validate
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, packaging.md#2.10, hooks.md#2.13]
---

# `vsdd validate`

Checks artifacts against the registry: path, identifier, frontmatter, references, caps and the lock.

## Syntax

`vsdd validate [--changed] [PATH...]`. `--changed` and the paths are alternatives, used
together they are a usage error.

## What it does

"Checks artifacts against the registry: path, identifier, frontmatter, references, caps, the lock,
acceptance criteria against contracts. For workflows, CI and `vsdd status`." "It checks artifact
frontmatter and size caps against the state design's schemas. The same module backs the hook rule on
writes" ([[rule:artifacts]]), "and it can run in a project's own CI." It is the hook design's batch
check and `packaging.md`'s `vsdd validate`: one command. Beyond one file, it reports register limits
(deferred items, on-demand reports) and an item defined twice, which is an error. The register limit is
a warning with exit 0 — a 41st deferred item never turns a project's CI red — and it is counted over
the whole tree in every mode, so `--changed` and a PATH report a register as it stands. A twice-defined
item is reported when at least one of its defining files is among the files checked, against the whole
tree. A `toml` or `json` body must parse (`frontmatter_invalid`), a `raw` file is checked for its size
only, and for a kind with a template the frontmatter block is flat: a line over 200 characters, or
starting with a space or a dash, is `frontmatter_invalid`. A story whose `impl_method` or `tests_method`
names no method of its kind's stage agent is `frontmatter_invalid` here, at the write, at the flush that
refuses a changed file of the state tree, and on the status line `validate_failed`: the one home
`state/artifacts.py::check_text` gives the write, this command, the plan gate, the flush and the status
line (ORCH-526, ORCH-688). A `toolchain` file the apply would refuse is
refused here too (`toolchain_refused`), by the apply's own check, the refusal naming the key and the keys
that exist. For an empty repository — no baseline and no test command in `factory.toml`; the minimum
is not asked during an ingest or import that has not closed, nor in an open cycle whose record stores
a baseline ([[artifact:toolchain]]) — a `toolchain`
file that stands but supplies less than `[commands].test`, `[commands].test_report`, a
`[paths].tests` glob and `[paths].manifests` with at least one name or glob is its own error here
(`toolchain_green_refused`; the fourth key counts as supplied where the configuration's own
`[paths].manifests` holds a name or glob, the apply leaving a class the configuration holds as it
stands), the report `vsdd status` and the
spec gate's S-VALID carry beside it and never a state flush's refusal of the file; a file that states no
command and no path — the skeleton `vsdd new` stamps — is the absent file's case, and the tool stamps
what validates: the minimum is asked at the specification's close, and the answer here says nothing of
it until a key is written. Every reference is
checked for existence — a
kind's file by its derived path, an item by its heading, the items read from the whole tree. A
relative `PATH` whose first component is `.factory` that the working directory does not hold is read
against the project root.

## The lock

The command carries the write-time lock of [[rule:artifacts]] over the files it checks. A checked file
is `artifact_frozen` when git reports it changed since the last state commit and the lock answers; the
reason is the lock's own sentence, then "it differs from the last state commit". A `set` lock counts
only while the approval no longer holds — while the digest still matches, the files are as approved.
A whole-tree run adds one row of its own: the set locked, its decision read stale, and no file of the
set among the changed paths — the change is already committed — reported at `.factory/specs` as "the
specification changed after \<id\> approved it, and the change is committed". With `--changed` or
explicit paths the row is not added: the check speaks of the files it was given.
A file deleted since the last state commit (a `D` record of git status) is weighed the same way in a
whole-tree run and under `--changed`: a deleted frozen file, or a deleted file of the locked set while
its approval no longer holds, is `artifact_frozen` with the lock's sentence; and a deleted set file is a
file of the set among the changed paths, so it adds no row at `.factory/specs`.

When the state directory is not mounted, nothing says what changed: one `lock_unreadable` error. The
same answer carries a record the lock must read that does not parse, and a git fault: the lock is
never silently switched off. `artifact_frozen` and `lock_unreadable` are errors (exit 1).

## Who may call it

Read-only: "Any caller, subject to its wall." It is the hook design's batch check, usable in a project's
own CI and called by [[command:status]] for files changed since the last flush.

## Output, exit behaviour and failure cases

One JSON object under `--json` ([[topic:command-conventions]]). A story whose criteria the plan gate
cannot read — no `### AC-<N>` heading where the kind owes one, or a parenthesis that is no contract
id — is a warning too (`criterion_unread`, exit 0: the story's own plan gate refuses it with the
form). A register over its limit is a warning
with exit 0, in every mode, so it can never turn a project's CI red. A structural defect is the negative
answer (exit 1); a usage or environment error exits 2. The one exception is the lock's no-mount answer
and its kin: when the lock cannot be read — the state directory not mounted, a record it must read that
does not parse, a git fault — the answer is the `lock_unreadable` error with exit 1, an environment
fault that is still a defect of the check. A caller whose row denies a class of a failing file is
answered in that file's stead: one `class_walled` error per denied class — the holdout class
answering its own `holdout_walled`, by the judgment and the word of the holdout's fold — the count
and the walls' word — `N file(s) or folder(s) of the <class> class fail their checks; a caller whose
row admits the class runs: vsdd validate` — and no file's name, no word of a problem's text, no
value and no absolute place, while a caller whose row denies none of the failing files' classes
reads every problem named ([[topic:walled-findings]]; ORCH-2247).
