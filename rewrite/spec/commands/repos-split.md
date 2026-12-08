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
`run /vsdd-factory:<command>` with its `stage=<stage>` (the `multi` workflow's `contracts` stage
only while that stage's row is due), a human answer by its reason:
`repos split: no approved spec decision chose topology=split: no command re-opens the decision:
<the route's answer>`. Everything else —
no decision, one stale, revised or rejected — is named a step that opens or re-opens the decision,
and only where that flow's own survey accepts the state (never a flow whose survey refuses):
`repos split: no approved spec decision chose topology=split: run /vsdd-factory:ingest` while a
member lacks its baseline (the latest `spec` decision is not approved there, so the ingest survey
accepts the state, and the project ingest's close opens the `spec` decision); `repos split: no
approved spec decision chose topology=split: run /vsdd-factory:spec` where the `spec` survey's own
preconditions hold (a cycle open with its brief approved); else the step the `brief_approved`
refusal leads to: while the cycle's `brief` decision stands open and unapproved, the refusal names
it for the person to settle — `repos split: no approved spec decision chose topology=split: the
brief decision is open: vsdd decide brief approve` — and where no brief decision is open for the
cycle, `repos split: no approved spec decision chose topology=split: run /vsdd-factory:brief`.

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
(co-final-product-140-r2-C2-1, co-final-product-140-r2-C2-5). Where git itself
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
