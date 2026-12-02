---
kind: topic
id: state-directory
sources: [state.md#1, state.md#2.2, state.md#decision-keep-the-separate-branch-and-take-every, state.md#mounting, BLUEPRINT.md#5.2]
---

# The state directory and its storage

In 1.0 a project's factory state is still one directory, `.factory/`, kept on its own git branch and
mounted as a worktree. What changes is who does the work. Code mounts it, validates every write before it
lands, commits it and pushes it. No agent keeps state. The lock lease and the state-manager agent are gone,
and the person's own checkout is never switched, pulled or committed to. The one thing the tool does there is
the fast-forward that hands over a local delivery ([[command:story-deliver]]).

The rules of storage:

1. One state directory, independent of every product branch and worktree.
2. Each fact is stored in one place. A link is stored on the artifact that depends on the other, and the
   reverse view is derived ([[topic:stored-and-derived]]).
3. There are two kinds of file. Agents write prose artifacts, and code validates them before the write.
   Code writes records, and no agent can write them. See [[topic:artifact-rules]] and
   [[topic:machine-records]].
4. Every file has a size cap that is checked before the write. Nothing is compacted afterwards, because
   nothing is allowed to grow.
5. Nothing derived is stored, and nothing stored is updated after the fact. No commit id, count or version
   is ever patched to match something else.
6. Everything needed to resume is on disk at each step boundary. Tracked state is enough to resume on
   another machine; the local store only saves repeating work on this one.
7. The subsystem costs an agent nothing until it is used: one model-visible skill, no index to load, no
   state file an agent must read before working.

Rules 3 and 4 are carried out by the artifact rules ([[topic:artifact-rules]]) and the machine records
([[topic:machine-records]]); rule 5 is the stored-versus-derived division ([[topic:stored-and-derived]]).

One of these code-written records is the catalogue's index cache, `local/index.json`, a class of its
own (`cache`, contained in `local`): one file holding every artifact's frontmatter, title, criteria
and items gathered from every class, denied to every caller, the frontmatter itself read through
`vsdd list <kind>` ([[topic:information-walls]]).

The store's file locks are one context manager, `vsdd.state.store.locked`, at `.factory/local/<name>`:
`flush.lock` (the default name: the lock of the store's own writes, among them the tracked records, the
local clone record, `vsdd config set`, the fix-story mint, the sync's local steps and doctor's sandbox
probe), `lock.flock` for the run lock, `sync.lock` for a sync, `spikes.lock` for the hook runner's
admission store, `fingerprint.lock` for its configuration-fingerprint record
([[record:config-fingerprint]]), `deliver.lock` for a delivery ([[command:story-deliver]]), which every
gate that stands the integration worktree at a head also holds, through
`vsdd.gates.gatelib.integration_under_lock` (the gate sweep, the wave gate, the release gate and
`env start`), and the gates' own `baseline.lock`, `gate-release.lock` and `gate-<story>.lock`. The job
locks under `local/jobs/` (`<key>.lock`, `<key>.settle.lock`, `<key>.cmd.lock`, `ports.lock`,
`slots/<n>.lock`) are the job layer's own, taken through `vsdd.gates.jobs` (`take_lock`, or its flock
helper `_acquire` on a descriptor opened in place; `vsdd.gates.env` uses both), not by this context
manager. The lock is re-entrant in one thread, so a wait bound bites only across processes or threads:
the holder's own thread re-enters, and a `busy` answer names a lock another process or thread holds.

## Decision: keep the separate branch, and take every chore away from agents and people

The old design kept state on an orphan branch (`factory-artifacts`) mounted as a git worktree at
`.factory/`. That storage is kept and everything around it is replaced. Three alternatives were weighed.

| | A. Separate branch mounted as a worktree (chosen) | B. Tracked directory on the integration branch | C. Tracked directory on every work branch, so state travels with code |
|---|---|---|---|
| The person's checkout | Never switched, pulled or committed to (local delivery fast-forwards it) | Must stay on the integration branch, and state commits land in it | Free, but every worktree holds its own copy of the state |
| One state directory | Yes, whatever branch any checkout is on | Yes, if story worktrees leave the directory out | No. The right copy depends on which unit the work belongs to |
| Product history and pull requests | No state in either | One state commit per sync on the integration branch | State files in every story pull request |
| Protected branches | Unaffected | The integration branch must accept direct pushes | Works |
| Hidden scenarios | Outside the product tree, and skipped by search tools because the directory is excluded | Inside the product tree and inside packages built from it | In every worktree |
| A fresh clone | One command mounts the state | Works at once | Works at once |
| Specification and code change in one commit | No | No | Yes |

B and C save the mount. In exchange B constrains the person's checkout for as long as the project lives,
and C gives every hook rule and every prompt the job of working out which copy is the right one. The
pipeline design leaves the person's checkout alone, apart from the fast-forward of local delivery, and the
hooks and agents-skills designs both assume a single state directory. A is the only
option that satisfies all three without a standing constraint.

The justification against low touch is that the branch was never what cost the effort. The chores around it
were, and each one moves into code.

| What the old design cost | In 1.0 |
|---|---|
| Skills to create the branch, mount the worktree, check its health and repair it | `vsdd init` creates or mounts it. `vsdd status --fix` remounts it. No questions are asked. ([[command:init]], [[command:status]], [[topic:state-commits]]) |
| A lock lease kept in `STATE.md` (two crates, four scripts, two skills, two hooks) | A local run lock taken by the survey command ([[topic:run-lock]]). Two machines are reconciled by git when state is pushed. |
| One agent allowed to commit, one commit per "burst", commit-message rules, 3,489 state commits made by agents | `flush`, one function. Nobody composes or reads state commit messages. ([[topic:state-commits]]) |
| A compare-and-swap push script | `vsdd checkpoint` pushes ([[topic:state-commits]], [[command:checkpoint]]). |
| Hooks guarding the branch, the path root and staging (old registry entries 39, 49, 70) | One precondition checked by file reads: `.factory/` is a worktree whose branch is the state branch. ([[topic:hooks-inert]]) |
| `STATE.md` citing product commit ids, kept current by hand | No stored commit id is ever updated. Each state commit carries the integration head as a trailer. |
| A `.gitignore` edit in the product | Three lines in `.git/info/exclude`, written at mount. No product file changes. |
| CI mounting the branch for validators | Optional. A project that wants `vsdd validate` in CI adds two lines. |

What is left for a person: run `/vsdd-factory:setup` once per clone.

## Mounting

- Location: `<project root>/.factory`. Branch: `factory-artifacts`. The name is kept because the eight
  existing projects, the hook design's precondition and every document already use it.
- `vsdd init` (run by the `setup` skill) does one of three things. With no state branch anywhere it creates
  the orphan branch with a first commit holding `factory.toml`, `notes.json` and `.gitignore`, and mounts
  it. With a state branch on the remote or locally it mounts that. With pre-1.0 state it converts nothing:
  it reports `legacy` and prints the dry-run command and then the `vsdd import` command, which only a person
  may run ([[topic:importer]]). There is no status record to build: the briefing is computed
  ([[topic:status-report]]).
- It writes `.factory/`, `.worktrees/` and `.claude/worktrees/` into `.git/info/exclude`. Search tools that honour git exclusions
  then skip the state directory in a search from the project root, which answers `agents-skills.md`
  N-STATE-8 for every search tool that honours them. The hook design's read walls still cover the rest.
- The state branch's own `.gitignore` contains `local/`.
- Story and spike worktrees are worktrees of product branches, so they contain no `.factory/` at all. A
  `.factory` path inside a linked worktree is always a mistake, and the hook design's `write-scopes` check 5
  blocks it and prints the right path.

## The five project conditions

How code tells the conditions apart, with file reads only:

| Condition | Test |
|---|---|
| Not a factory project | Neither `.factory/factory.toml` nor `.factory/STATE.md` exists. Hooks are inert and silent. |
| Pre-1.0 state | `.factory/STATE.md` exists and `.factory/factory.toml` does not. Hooks are inert except for one briefing line: "Pre-1.0 factory state found. Run /vsdd-factory:setup to import it." |
| 1.0, ready | `.factory/factory.toml` exists, and `.factory/.git` is a file pointing at a worktree whose `HEAD` is `refs/heads/factory-artifacts`. An invalid file is reported by the loader; the mount test itself reads no configuration. |
| 1.0, partial | The configuration file is there but the mount test fails. All gates run, state writes are blocked, and the briefing names `/vsdd-factory:status --fix`, which remounts. |
| State exists but is not mounted | `.factory/` is absent and `refs/heads/factory-artifacts` or `refs/remotes/<remote>/factory-artifacts` for a remote the repository's configuration names exists. `vsdd doctor` and `setup` report it. No gate runs there. On `SessionStart` the launcher prints one fixed line naming `/vsdd-factory:setup`; `vsdd status` answers with it. |

The function is `vsdd.state.detect(root)` and returns `none`, `legacy`, `ready`, `partial` or `unmounted`.
These are the five conditions every design uses. `partial` has one cause, a broken mount.

## The git directory's configuration file

When the team checks ask which remotes hold the state branch, the answer comes from git itself: the
listing `git remote` gives, verified by `git show-ref`, and `vsdd init` decides with that answer
([[table:team-checks]], T-JOIN). Two places read the file with file reads alone: `vsdd.state.mount.detect`,
for the "State exists but is not mounted" row above and the `SessionStart` launcher line that follows it,
through `vsdd.state.mount.remote_holders` — the file twin of the listing git gives. The twin's `unmounted`
is then a report only; `init` still decides with git. The file grammar the twin follows is git's own
config reader:

- A section header is `[base]`, `[base "extra"]`, the dotted `[base.sub]` or the combined
  `[base.sub "extra"]`. The base lowercases letter by letter and holds letters, digits, `.` and `-`;
  blanks open the quoted extra, which keeps every character verbatim behind a backslash, and `]`
  stands right against the extra's closing quote. A header with an empty base (`[]`) is a bad config
  line.
- The blanks are SP, HT and CR — at the line start, between the base and the quoted extra, inside
  that run of blanks, and after `]`. After a key name only SP and HT are blank. A vertical tab or a
  form feed is no blank wherever it stands: git stops there with a bad config line, and the twin
  answers as git does.
- Wherever git dies with a bad config line, the file yields nothing: `[ remote "x"]`, `[remote x]`,
  any text between the extra's quote and `]`, an unclosed quote or bracket, a key that starts with
  anything but a letter, an escape that is not one of git's.
- `#` or `;` outside quotes comment to the end of the line, and a comment never undoes a key.
- A key line is a letter, then letters, digits or dashes, then its `= value` when one follows. Any
  key line, valued or not, lists the `remote` section it follows — git's remote listing makes a
  remote at every key of the section; a section with no key line stays unlisted.
- A value runs to an unquoted newline: quotes open and shut, and the escapes are `\\`, `\"`, `\n`,
  `\t`, `\b` and the backslash-newline continuation, in and out of quotes; the continued line is
  value text whatever it opens with, so a trailing backslash under `[core]` swallows a
  `[remote "x"]` header just as it does under a remote section of its own.
- Only a `remote` section with a subsection names a remote: the dotted part after `remote` and the
  quoted extra join with a dot (`[remote.Dot]` names `dot`, `[remote.a "b"]` names `a.b`).
- A name whose ref `refs/remotes/<name>/factory-artifacts` is no refname by git's
  `check_refname_format` holds nothing on both sides: the twin applies the one rule over the whole
  ref — no empty component, none beginning with `.`, none ending with `.lock`, no `..` sequence, no
  `@{`, no character a component may not carry (space, control characters, `~ ^ : ? * [ \`\\\`, 0x7f),
  no `//`, no trailing `/` — before the ref read, and `git show-ref --verify` refuses the name alike
  (finding WR-team-core-C1-1 d1; the differential seeds a slot inside the name with a ref and holds
  the 14 measured names).
- A UTF-8 BOM at the file's head is skipped, and a CRLF pair folds to one newline.

The twin reads the file's grammar and stops there; it runs none of git's value callbacks and reads
no included file. Three consequences a reader of the file alone must expect (each pinned as a case in
the differential's limit tests): a valueless `remote.<name>.url`, `.pushurl`, `.fetch` or `.push`
makes git's own read die with "missing value", where the twin still names the section; a valueless
`[core]` key (`core.editor`) stops `git show-ref` while `git remote` runs on, so git's own two
answers divide; an `include.path` adds remotes for git and not for the twin. The rule the callbacks
follow, completed (WR-team-core-C1-1 d2), measured from git's own reader: a valueless key is an error
only where the reading command's callback demands a value string — `remote.<name>.url` stops `git
remote` with "missing value", and a valueless `core.editor` stops `git show-ref` — while a valueless
boolean (`remote.<name>.mirror` or `.prune`, `core.filemode`) is taken as true and stops nothing, so
no list of keys is complete, and the twin, which reads the file's grammar alone, still names the
section where a command of git's moment died. A generated differential
ties the twin to git itself, construct by construct and character by character
(`tests/unit/test_team_core_remotes.py`), and holds the limit cases apart.

## What this design provides

`vsdd.state.detect` and the five conditions are one of the interfaces the state design provides to the
others; the full list is in [[topic:seams-state]]. The layout of the directory is [[topic:state-layout]].

## Team use (decision D33; built when the build widens)

Not on the thin slice path. Three things in this file change when it is built. The state branch on a
remote is found through the remotes git lists, never by the name `origin`. On a clone that did not
create the state, `vsdd init` joins the team when team use is on, and otherwise mounts as it does today
and says that another clone wrote the state; `detect` keeps its five conditions
([[table:team-checks]], T-JOIN). When the twin names a holder and git finds no branch, init asks
`detect` once more; a standing disagreement is no race — the files and git disagree, and a holder
whose ref is no refname git accepts is no holder — so init goes on as `none` and creates the branch;
the refusal "no state branch exists although the files said there was one" stays for the race alone
(fix-team-core-C2-2). The twin's unmounted is then a report only; init still decides with git. And rule 6 holds as written: what another machine resumes from is
tracked state and the branches on the remote ([[topic:team-records]]).
