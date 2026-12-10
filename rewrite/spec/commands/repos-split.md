---
kind: command
id: repos-split
package: G7
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.11, state.md#2.14, state.md#2.12]
---

# `vsdd repos split`

Creates member repositories after a spec decision and appends their entries to `factory.toml`.

## Syntax

`vsdd repos split` (no arguments; a stray argument is exit 2). Needs a mounted project.

## What it does

The `split` stage of `multi`: "A `spec` decision chose `topology=split`: the tool creates the member
repositories from the `repo` key of the architect's subsystem files and appends their `[[repo]]` entries.
This is the one case in which code adds to `factory.toml` after `init`, and the next briefing announces it"
([[topic:multi-repo]], [[config:repo]]). "It remains the case in which a `spec` decision creates the
members" — distinct from `init --hub`, which writes the entries when it creates the file.

Without an approved `spec` decision whose `values.topology` is `split`: M4, exit 1, `repos` as they
stand. The remedy follows the state M4 is printed in, read from the decision's status as it stands —
a stale decision is not an open one, and its typed approval is refused `stale`. A decision that
reads `open`: `repos split: no approved spec decision chose topology=split: vsdd decide spec
approve topology=split` — the approval typed where the person stands. A decision stored approved
without the split's topology while the `synthesize` row holds: `repos split: no approved spec
decision chose topology=split: run /vsdd-factory:multi stage=synthesize` — that run holds the
amendment, and its close opens the `spec` packet (`needs_human` with `spec` open,
[[workflow:multi]]). A decision stored approved without the split's topology while the
`synthesize` row does not hold: no command re-opens the decision, and M4 says so and names the
hub's route's own answer, read as it stands (`vsdd.state.route.next_step`) — a workflow answer as
`run /vsdd-factory:<command>` followed by every argument of the answer as `<key>=<value>`, each
value as the workflow reads it typed — a truth value as `true` or `false`, every other scalar by
its text (ORCH-2052) — an argument whose value is a list or a mapping not rendered, in the
answer's order (the `multi` workflow's `contracts` stage only while that stage's row is due), a
`done` answer as a fixed line that names no flow (`nothing is due at the hub`), a human answer by
its reason (widen-hub-run-r2-C2-1):
`repos split: no approved spec decision chose topology=split: no command re-opens the decision:
<the route's answer>`. Everything else —
no decision, one stale, revised or rejected — is named a step that opens or re-opens the decision,
and only where that flow's own survey accepts the state (never a flow whose survey refuses):
`repos split: no approved spec decision chose topology=split: run /vsdd-factory:ingest` while a
member lacks its baseline (the one reader: the member's standing ingest or import closure closed
with its record — the latest `spec` decision is not approved there, so the ingest survey
accepts the state, and the project ingest's close opens the `spec` decision); `repos split: no
approved spec decision chose topology=split: run /vsdd-factory:spec` where the `spec` survey's own
preconditions hold (a cycle open with its brief approved); else the step the `brief_approved`
refusal leads to: while the cycle's `brief` decision stands open and unapproved, the refusal names
it for the person to settle — `repos split: no approved spec decision chose topology=split: the
brief decision is open: vsdd decide brief approve` — and where the brief flow's own checkpoint
accepts the cycle's `brief` state (co-final-product-401-C1-1), the state read beside the flow's
own close, the refusal names `/vsdd-factory:brief`, no single open cycle of the hub's own among it
— no `brief` decision open for the cycle, one settled `revise`, or one that reads `stale` because
the brief was edited after the decision — `repos split: no approved spec decision chose
topology=split: run /vsdd-factory:brief`. A `brief` decision settled `drop` (status `rejected`)
the checkpoint refuses with its own sentence, and the refusal answers the same and names no flow:
`repos split: no approved spec decision chose topology=split: the brief was dropped; close the
cycle: vsdd cycle close --cycle <id>`. Where the state is one the flow's own close refuses, the
refusal answers the close's own sentence and names no flow (co-final-product-401-C2-1): the
decision `approved` — beside an open hotfix cycle among the worlds — and a cycle of a kind other
than product or hotfix open, whose sentence is the close's `cycle <id> is open`. State and
sentence are read at the one home of what the close refuses,
`vsdd.state.surveys.brief.brief_refusal`, which the close itself asks before its first write; that
the split's answer and the checkpoint's agree, state for state, is what
`tests/unit/test_hub_run_repos.py::test_the_brief_answers_agree_with_the_checkpoint` holds
(co-final-product-401-C2-1). Every other unmet detail of the
`brief_approved` row is answered at the brief flow's own home, the checkpoint's one answer deciding
(co-final-product-401-r2-C1-1): where the checkpoint accepts the cycle's state, the refusal names
the flow — `repos split: no approved spec decision chose topology=split: run /vsdd-factory:brief` —
and where the checkpoint refuses, its own sentence and no flow named. A `brief` decision record
the store cannot read is answered with the
store's own words and the record's path — the same sentence the close refuses with, at exit 1,
where the close's old answer was the exit-2 internal error (ORCH-2053), no flow named by either:
`repos split: no approved spec decision chose topology=split: the decisions cannot be read:
<fault>`; the open cycles' own fault is answered
`the open cycles cannot be read: <fault>`, no flow named; a member's baseline the one reader
cannot read (`vsdd.state.surveys.feature.members_without_baseline` raises `BaselineError` or
`StoreError`) is answered `the members' baselines cannot be read: <fault>`, no flow named
(co-final-product-429-C1-1).

At a hub whose members hold their baselines and where no specification decision stands, the refusal
and `vsdd status` name two true steps, not one: the route's own step — the `synthesize` stage,
`run /vsdd-factory:multi stage=synthesize`, whose run holds the amendment the hub's next work owes,
where the `synthesize` row (`vsdd.gates.hubdue.synthesize`) holds, a member the `repo` of no
`active` subsystem, and the route's next row where it does not — and the split's
`run /vsdd-factory:brief`, because the split's mandate is an approved `spec` decision choosing
`topology=split` and none stands. The brief flow is the walk that builds one, every step of the
walk accepted when typed (`vsdd new brief`, `vsdd checkpoint brief`, `vsdd decide brief approve`,
then the `spec` survey, whose close opens the decision, and `vsdd decide spec approve
topology=split`); behind that approval the split runs. A person who owes the hub the amendment
follows the route's stage, and a person who wants the members split begins at the brief flow.

A new member: `git init -b <branches.integration> repos/<name>`, a first empty commit, the member's
exclude line in the hub's `.git/info/exclude`; then one append of all the new `[[repo]]` entries,
written under `flush.lock` the way the toolchain write is measured: the new text parses to the old
data plus these entries, passes the loader and keeps the old text as its prefix. A kill between the
first commit and the append leaves a repository and no entry, which the next run adopts, commits if
it holds no commit, and appends. A repository already at the path is adopted, never re-initialised;
a directory that holds files and no `.git` directory is refused, untouched; a member whose `.git` is
a file — a worktree, a submodule, or a repository whose git directory is kept elsewhere — is refused
too, untouched: a member holds a `.git` directory of its own (ORCH-949).

A member holds a repository of its own, inside the hub. Before anything is made the split asks git
where a first commit would be written — the member's object directory, its branch refs, its logs,
its index and its commit message file, links followed, and the object directory's own entries — and
refuses the member, untouched, where one of these places lies outside the hub (move the repository
under `repos/<name>`, or name another member), in the hub's own repository (remove the link or the
folder, give the member a repository of its own, or name another member; ORCH-802), or in another
repository of the hub (give the member a repository of its own, or name another member; ORCH-1026,
ORCH-1027): the split's first commit is written only into a git directory that lies inside the hub
and is the member's own, and a member whose common directory is another repository's — the admin
folder of a worktree moved in by hand — is refused by the same measure. A place that lies in the hub
in no git directory at all, a plain folder, is refused with its own sentence (give the member a
repository of its own, or name another member), and a place in a bare repository names that
repository by its own folder (co-final-product-140-C1-3). The guard looks at
those places and no further: a hard link, a mount, and a link that stands deeper inside the object
directory, the refs or the logs than the places named are read as git reads them. A member folder
whose real path lies outside the hub — a link to a repository kept elsewhere — is refused, untouched,
before anything is made (ORCH-804), and so is a member whose git directory's real path, or whose
common directory, lies outside it (ORCH-948). A member whose `.git` is the hub's own repository, or
a link to it or to a worktree of it, is refused, untouched, so the split never reads the hub's
repository for a member and, the hub's head unborn, never writes its first commit into it (ORCH-802).
A member folder that is a link to a folder elsewhere inside the hub is adopted as it stands, the
entry's `path` and the first exclude line naming the folder the link answers, and the split writes
one more exclude line, the link's own path anchored at the hub's root, without a slash at its end
(`/repos`, `/repos/app`), so the hub's `git status` names no path under `repos/` and still names the
person's untracked paths outside it (ORCH-950). A `.git` directory at
the path that git does not read as a repository (another `repos split` is making the member, or an
interrupted `git init` left it) is refused, untouched, and the refusal names both remedies; every
git call the command makes for a member is held to the member's own folder and never answered by,
or written into, the hub's repository (ORCH-767). Two `repos split` commands run at the same moment
may leave a new member with two empty first commits: both read the member as holding no commit — the
head's read and the first commit are held by no lock, `flush.lock` by the append alone — the
configuration holds one entry, and nothing else differs. That is a named limit of 1.0 (ORCH-803).
What the could-not-be-read refusal answers, the path
named: a link that leads back to itself or cannot be read, an object directory that cannot be listed, a
member folder or its `.git` that cannot be stated, a place of the first commit in a folder of the hub
that cannot be searched, where the guard asks which repository holds it (ORCH-1267) — give it read and
search permission or repair the link, then run the same command again (exit 1, before anything is made);
a place the guard cannot state for want of a permission is judged by its path as spelled, as on the base
(co-final-product-140-r2-C2-1, co-final-product-140-r2-C2-5). The `.git` stat's own error names the first folder on the way to the `.git`, the
link's own way included, whose lookup errs — the `.git` where its link's way errs on
it, the member folder where the read wanted the folder's search (co-final-product-227-C2-1) —
the remedy carried out on the path named ends in a split or in another, true refusal, never
the same sentence again. Where git itself
refuses the split's first commit, the refusal is git's own and can leave the attempt's files — the index,
the commit message file, loose objects — in the member's own git directory; nothing is written outside it
(ORCH-1268).

Appended entries carry `name`, `path` and `url`, with `url` the member's path: a member made by
`repos split` has no remote and the tool makes none (a question open with the user); another clone
cannot fetch it until a person gives the member a remote and writes its `url` in the entry.

## Output and failure cases

`{ok, error, repos}` ([[schema:repos-split-result]]), exit 0; a refusal answers `ok` false, exit 1,
`repos` as they stand: a name outside `[[config:repo]]`'s name grammar, an occupied path, a member
whose `.git` is a file, a member folder that links outside the hub, a member git directory that links
outside the hub, a member whose git directory's common directory lies outside the hub, a member
whose git directory is the hub's own, a member whose first commit's places lie outside the hub, in
the hub's own repository or in another repository of the hub, a member whose first commit's place
lies in the hub outside any git directory, a `.git`
directory that is no repository, a member git could not read, the hub's own repository git cannot
read or state, a member path that cannot be read, a git refusal, a missing git
identity, the text not measured, the flush lock busy. Every name and path is
validated before anything is made: a refusal of one member leaves the others unmade. Every refusal
names its remedy; the remedy that is a command is run as typed by the tests
(`vsdd decide spec approve topology=split`), each of M4's remedies played to its close
(`tests/unit/test_hub_run_repos.py::test_remedies`).

## Who may call it

`clerk` (the `split` stage of `multi`).

## What the tests hold

Every path of the table, the kill point, the refusals and remedies, the adopt proofs:
`tests/unit/test_hub_run_repos.py`.
