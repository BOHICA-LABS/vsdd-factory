---
kind: topic
id: walled-findings
sources: [pipeline.md#2.7, BLUEPRINT.md#4.10, state.md#2.5]
---

# Walled findings

What makes a finding walled, where its full form lives, and what everything outside the holdout wall
is shown. The wall itself is [[topic:information-walls]]; the findings built from scenario scores are
[[topic:holdout-findings]].

A finding returned by the `scenario-reviewer`, or any finding whose location lies under
`.factory/holdout/`, quotes or names a hidden scenario. Such a finding is walled: its full form is
stored only in the `holdout-evaluations` class — the evaluation file
`holdout/evaluations/<cycle>/<unit>-<n>.json`, inside the holdout wall, which also holds
`walled_findings` (the full form of scenario-review findings and of any finding located under
`holdout/`), written by `vsdd checkpoint` from the evaluator's and the scenario-reviewer's step
records ([[record:holdout-evaluation]]).

Its key holds the scenario's path and clause, so everywhere else it is named by its walled key:
`walled:` and the first 12 hex characters of the SHA-256 of the key, which is as stable across passes
and reveals nothing.

Decision packets, closure records, claims and `vsdd review show` ([[command:review-show]]) carry the
walled key and the severity and nothing else for a reader who may not read `holdout`, and a waiver
names the walled key. The closure record, the decision packet and `vsdd review show` keep the walled
key and severity only, with the line "details are inside the holdout wall";
`vsdd review show <unit> --include-walled` prints the full form for a caller whose wall allows
`holdout`, and for a person in a terminal.

The scenario review therefore runs as its own convergence loop ([[workflow:spec]]), with its own
claims, routed only to the `product-owner`. A universal harness test asserts that no prompt sent to
an agent that is denied `holdout` contains text from a walled finding. A policy test asserts that no
record outside the holdout class and `runs` contains a scenario path or a quote from one.

A limit of 1.0 on the walls: a finding whose location lies in the holdout wall and holds a further
`.factory/` segment inside it — `.factory/holdout/<...>/.factory/<...>` or
`holdout/<...>/.factory/<...>` — is placed by the workflows' scripts otherwise than by the tool's
own wall predicate: `walled()` and the spec workflow's `placeOf` cut such a path at its last
`.factory/` segment and the feature workflow's `placeOf` at its first, so the feature workflow holds
the first form and shows the second, while the tool's predicate holds both; every ordinary holdout
path is held. What the specification loop's hand-overs of a bare path name — a later fixer's
"changed in this round" list and a claim's `files` — is masked beside the place by a reading wider
than the tool's own: the tool's `under_holdout` reads the pair only at the path's start, while the
mask reads it anywhere — a path with a `.factory/holdout` pair anywhere in it, or a holdout segment
at its start (backslashes as slashes, dot segments resolved, the two segments' ASCII letters
folded), is named to neither, whatever a nested `.factory/` maps its place to; the place reading and
the routing do not move (ORCH-1864). A path that reaches the holdout folder through a symbolic
link's name is read as outside by the tool's own text reading and by every script's mask, so its
text can be named to an agent the wall denies; the read walls, which resolve the path, still refuse
the read. Off the path of ordinary use. What a person does: keeps no symbolic link into the holdout
folder.

The state's two readers of artifacts fold the same way ([[command:validate]], [[command:status]]):
a caller who may not read `holdout` has `vsdd validate` answer one `holdout_walled` error — the
count and the wall's word, `N file(s) or folder(s) inside the holdout wall fail their checks; the
product-owner runs: vsdd validate`, where a folder that cannot be listed counts with the files and
is called no file — and `vsdd status` fold the same files in its `validate_failed` line and its
`uncommitted_state` line by the same rule: a path stands behind the wall by its name or by where it
resolves, the uncommitted line judges each entry by its own record of `git status --porcelain=v1
-z` (a rename's or a copy's original path judged with its record's new name), and a problem whose
message names a holdout place while its own path lies outside the wall — the lock's
`lock_unreadable` at `.factory` — folds with the others. The fold is asked of the walls' own
judgment — for the spike row, the row's list joined with the `read_deny` of the asker recorded in
the runner's ledger entry, the read wall's own joining — and answers for every class a caller's row
denies, not the holdout's alone, in two places: `vsdd validate`'s problems and `vsdd status`'s
`validate_failed` line. `vsdd validate` answers one `class_walled` error per denied class —
`N file(s) or folder(s) of the <class> class fail their checks; a caller whose row admits the class
runs: vsdd validate`, the holdout class answered by its own judgment and `holdout_walled` word as
above — and `vsdd status` folds the same files into its `validate_failed` line, its fix naming the
reader the walls admit. Within those two places no answer to a caller whose row denies a class
carries a file's name, a word of a problem's text, a value or an absolute place; a caller whose row
denies none of the failing files' classes reads the full forms in both commands where the walls can
read those classes, and a call with no
caller key reads the full forms of every class but the holdout's, which stays folded for a keyless
call that is not on a terminal, as before the unit; nobody is refused a command by it. The status's
other problem lines fold by the same judgment: an `uncommitted_state` entry, the records reader's
`unreadable` lines and a check's `check_failed` line say of a file whose class the caller's row
denies a count and the walls' word, but for a class that every row of the wall table denies: that is
the tool's own store (read from the table at the call; as shipped, `runs` and `cache`), no row is
its reader, and its lines keep the full form, except to a caller whose row denies a further class of
the file that some row admits. Where the fold holds a caller's key and cannot judge — a marker that
cannot be read, a key that names no marker, a policy table that does not parse, a spike row whose
ledger cannot be read — they fold every failing file, as the holdout's own judgment denies there;
and where the walls cannot read a failing file's classes, as in a project whose `holdout` folder
cannot be listed or entered, every caller that carries a key, the main session and the product-owner
among them, reads for that file a count: the words `the walls cannot read their classes` in
`vsdd validate` and in the `validate_failed`, `unreadable` and `check_failed` lines, and `N path(s)
hold uncommitted changes; a call with no caller key runs: vsdd status` in the `uncommitted_state`
line, which counts the folder's own entry among its paths; in the status's three lines, where the
root's spelling folds case, a file below a folder that the walls read as the tool's own store, and as
no further class the caller's row denies, keeps its full form — the nearest folder on the file's way
whose classes the walls can read is asked; a runs folder that cannot be listed at all there (mode
`0o000` or `0o300`) stays the classless count, a limit of this reading, the nearest folder the walls
can read being the runs folder itself, of `local` alone; the folder itself stays named in the
`unreadable` line of `vsdd validate`, and a call with no caller key reads the full forms
(ORCH-2247, ORCH-2236; ORCH-2288, ORCH-2289, ORCH-2352, ORCH-2353, ORCH-2390). A check that cannot measure because an
error's text names a holdout place answers `check_failed` with `the <id> check could not run: `
and the gate's refusal line, the error's class and the folder alone, and the remedy that gives the
folder its read and search permission again; where the status's route cannot be computed over such
an error, the Next line's reason and the route's problem carry the wall's word, and the full text
is put back for a caller whose wall admits `holdout` by the status command, which alone sees it.
Where the walled spikes' place cannot be read, `status` answers one `spikes_unreadable` line on
every Python: the wall's word for a caller the wall does not admit and, for one it admits, the
folder named alone project-relative with a remedy that works. No answer to a caller the wall does
not admit carries a path, a word of a problem's text or an absolute place of what lies behind the
wall, and a caller the wall admits reads the full forms, but for a file whose classes the walls
cannot read, where it reads the count as every keyed caller does. Where `holdout` is itself a symbolic link, whole-tree `vsdd validate` adds one `holdout_link` warning
naming the path alone in every link world — `.factory/holdout is a link to a folder; the files under it
are not checked` where the link's target can be read as a folder, `.factory/holdout is a link whose
target cannot be read; the files under it are not checked` where it cannot — and nothing else, and the
exit is unchanged (whole-tree only: a `--changed` or named-path call says nothing of it); a changed path
that is a link to a folder that can be reached reads the same one line in `validate` and in the status's
`validate_failed` line; every other unreadable path, a real folder among them, keeps the ordinary
`unreadable` line with the interpreter's error, and the asks of both sites cannot raise on any Python
([[command:validate]]). The survey's own list of the files its opening flush refused folds the same way: a caller who may not read
`holdout` reads the count and the wall's word in the place of every refused file behind the wall, and every other
refused file by its name.

## A walled spike

Decision D40, answer 11 ([[doc:decisions-later-2]]): built in wave 3 of the widening. When a spike is
walled, and where its ledger entry is kept inside the holdout wall, is in [[topic:spikes]]. Outside its
file a walled spike is known by its id, and a named one by its name, which is its branch and
directory. No reader outside the spike commands is given its question, answer, method, evidence,
artifacts or follow-up. For a walled entry a command's reply carries the sealed entry and no finding,
but on `cached`. A walled entry's frontmatter has no `question` and no `method` line. The index cache
copies frontmatter into the `cache` class inside `local`, which every caller is denied; the copied
frontmatter of a walled entry still carries no `question` and no `method` line.
