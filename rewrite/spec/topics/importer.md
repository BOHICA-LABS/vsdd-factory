---
kind: topic
id: importer
sources: [state.md#2.15, BLUEPRINT.md#5.2, BLUEPRINT.md#2.1]
---

# Importing pre-1.0 state

An importer is provided (decisions D1 and D3 of the blueprint). The eight projects on this machine hold real
specifications: five of them have between 86 and 278 contracts; `prism` has 352 story files, 95 decision
records and about 100 hidden scenarios across nine repositories; `pregolya` and `flowloom` each carry a
`STATE.md` of about 300 KB. Without an importer each project starts again from nothing or stays on rc.25.

Because storage is unchanged ([[topic:state-directory]]), the import is a transformation in place. When
`setup` finds pre-1.0 state it runs `vsdd import --dry-run` ([[command:import]]), shows the report, and gives
the person the command `vsdd import`, which only a person may run (in their own terminal, through the shim).
The import works in the existing `.factory` worktree on the existing branch, in five states read from disk
each turn, every step one killable unit, so a killed import resumes and finishes:

1. Refuses to start if the old state has uncommitted changes or a story worktree has uncommitted work.
2. Tags the current tip of the state branch `factory-pre-1.0`. That tag is the archive; nothing is deleted
   from history.
3. Builds the new tree in a work directory under `.git/vsdd-import` and switches it in by one ref update;
   the import makes its own commit, `factory: import to the 1.0 layout`, with the two trailers a state
   flush puts (Run, Code-Head), because a flush would leave each file it rejects uncommitted for good.
4. Writes what a 1.0 project needs in order to take a feature. Without these an imported project could not
   start: `feature` would refuse for lack of a baseline, and the route would send a project with hundreds of
   approved contracts back to `ingest`.
   - `factory.toml` ([[topic:project-configuration]]), by the same detection as `vsdd init` (and with
     `--auto-allow`, the answer `setup` collected), plus `[caps] waived`: the paths imported over their cap.
   - `cycles/_standing/units/import.json`, a baseline closure record ([[record:baseline]]) whose
     `baseline.create(contracts=...)` alone writes the closure's `baseline` and pages the contract ids
     imported as draft; then the closure is closed with `proven`, the ids of the properties imported as
     `draft` whose `verification_lock` was true.
   - One `story` closure record per merged story in `cycles/_standing/`, state `closed`,
     `admitted_by: import`, delivery `merged` at the integration head: that is what makes the story done.
   - One `spec` decision record in `cycles/_standing/decisions/`, status `approved`, `settled_by: import`,
     with the digest of the imported specification set and the ids of the accepted decision records in
     `accepted`. This is what makes the imported contracts the approved, locked specification
     ([[topic:spec-lock]]), and it is the only approval the importer writes; the record carries no `files`
     (the digest's own file set is the truth).
   - One queued change request ([[artifact:change-request]]), `requests/CR-<NNN>.md`, for each epic that
     had stories in flight, sixty stories a request. Its title is `Resume E-<n>` and its body one line per
     story in flight, `- <story id>`: ids only, for a story's or an epic's title is text of the `stories`
     class (fix-battery-import-C1-1), and the request is `requests`, which rows denying `stories` may
     read. Ids keep a request small but not bounded: at the longest title `request_new` admits (120
     characters, an epic number of 111 digits) a full sixty-story body measures 7139 bytes under the
     kind's 8000-byte cap, and an epic number of more than 111 digits exceeds the title cap, which
     refuses the apply `bad_title` (fix-import-titles-C1-3). The stories are
     imported as `draft`; the request is what brings them back through `feature` and `plan`, so no story is
     "ready" with no plan or wave behind it.
5. Writes a report: what was converted, what was left out, which files are over their cap, and the requests
   it queued. The report file `local/import-report.json` holds the whole lists, and it names a file by
   nothing its name can carry (fix-import-titles-C1-1): every path of the conversion holds its SHA-256
   digest in its place — `converted` under `from_digest` and `to_digest`, `left_out` and `not_imported`
   under `path_digest`, a `dangling` row under `record_digest` and `file_digest`, and the path of a
   `defaults`, `nonconforming` or `waived` entry likewise — for an
   old file's name can carry words of a walled class, and a NEW path that keeps the old basename carries
   them too, while the record is a file of the `local` class that rows denying that class may read
   (co-importer-r2-C1-1). The printed object keeps the old
   paths (cut to fifty) for a person's own call — the person's route is the tool's own check
   (`Invocation.require_person`: no caller key and a terminal on standard input, ORCH-195). A call that
   carries a caller key — read the dispatcher's way; a key whose marker cannot be read is fail closed — is
   judged by its row, every printed entry that carries a path walked by one rule (co-importer-r2-C1-1): a
   converted entry whose new place the row is denied withholds the old and the new name together, and
   every entry that stays an old file, whose class the old layout alone knows, printed as the class and
   the digest, the printed lists `defaults`, `nonconforming` and `waived` beside the four, so a list
   added later is covered by construction. A call with no key and no terminal — a session of a pre-1.0
   project, where the hooks write no marker without an initialised factory.toml (D24), a pipe, a script —
   gets the fail-closed reader: every old name withheld, whatever its class, the counts whole. The
   withheld-names note (`next`) counts the withheld path names, old and new together, and says where they
   show: a person's terminal, or, for a dry run the state branch's tip and after the import the archive
   tag's tree, whose paths (`git -C .factory ls-tree -r --name-only factory-pre-1.0`) hash to the record's
   digests — a NEW path's digest hashes `.factory/` before a path of the 1.0 tree
   (`git -C .factory ls-tree -r --name-only HEAD` after the import; the person's terminal before it), for
   a NEW name shows before the import in the person's terminal alone (co-importer-r2-C1-1).

`vsdd init` never runs the importer ([[command:init]]). On pre-1.0 state it reports `legacy` and prints the
dry-run command and the import command. The importer is exercised against synthetic fixtures in the shapes
of the eight real layouts, never against a person's project. Clean pre-1.0 story worktrees under
`.worktrees/` — its direct children, listed by the repository itself — are removed after the switch and
only while the state tip is the import commit; a dirty, locked or prunable one is kept, its report line
carrying the remedy. A killed import resumes. Of what the command refuses, the refusals of no repository
root, no git identity, no terminal, no state branch, no mount, a partial mount and a 1.0 project, and
the blocked answer, come before the lock and write nothing; the refusals of a tag not at the old tip,
a history changed under the import and a mount staged on neither tree come
under the lock and leave at most the lock file under `local/`; a refusal the run meets late — a work
directory that is not the import's, a record
over its cap, a refusing store, a failing `git` — follows the tag and precedes the switch, and the next
run resumes from `tagged`; when the import has moved on, that refusal comes under the lock with nothing
written. Whether `.factory` is the state's mount is judged by the `.factory/.git` pointer checked
against the repository's own worktree registration whose `HEAD` names the state branch. The mount
refusal reads two facts in the root and nowhere else — what stands at `.factory` (a stat and one
directory read for an entry named `.git`), and the records of `git worktree list --porcelain -z` — and
prints a command only when those facts are exactly a row of one closed table, each row judged by its
own facts and run by the generated test. Every command that mounts the state mounts it as plan 3.5
says, word for word: `git worktree add .factory factory-artifacts`. A worktree a person moved aside
by hand and then pruned keeps a pointer that names its old registration; the next add at `.factory`
takes that name, and the two directories are then one worktree to git — neither read of the refusal
can see a directory elsewhere, and no registration name closes that class: it is a declared limit of
the import, and `git worktree move` or `git worktree repair` is git's own way out of it. The rows:
the list whose records beside the main worktree, whatever they name, lie neither at nor under
`.factory` nor on the state branch, with nothing standing at the path, no record naming it, and the
branch local, or
absent and held by exactly one configured remote with no other tracking ref naming it — `git worktree
add .factory factory-artifacts`, which prunes and moves nothing; the list holding, beside the main
worktree and whatever records lie neither at nor under `.factory` nor on the state branch, none of
them prunable, exactly one prunable, unlocked registration — the one
at the path, and it holds the branch — with nothing standing there, the branch local, and no second
prunable record anywhere — `git worktree prune && git worktree add .factory factory-artifacts`, for
the same prune would forget a second prunable record; a stray holding no `.git` entry — a directory,
a file, a dangling link, or a link whose target holds no `.git` entry — with the branch local, no
live record on the branch, every record at the path or on the branch prunable and unlocked, and every
prunable record one of the branch's own whose directory is gone or replaced by the stray — the stray
moved aside to a target the refusal saw free, then `git worktree prune && git worktree add .factory
factory-artifacts`. A record whose path lies under `.factory` denies every row; any prunable record
the pruning rows do not name denies the rows that prune or move: the stray's move and the remedy's
prune would forget it, and a detached worktree's commit would be left
unreachable. Every other combination of facts, and
every fact the run cannot read — a `.git` entry no record of the repository names, a locked or
detached worktree at `.factory` or on the state branch, a submodule, a directory it cannot list, the
branch held by several configured
remotes, named by a tracking ref with no configured remote, or checked out in the main worktree, git's
own lists failing — gets the one general refusal, which states the two facts and that the import needs
the branch `factory-artifacts` checked out in a worktree at `.factory` and nothing else there, and
names no command that changes anything. Switched and at-import are told apart by the mount's index alone, so ordinary
uncommitted work between flushes is never mistaken for a half-finished import. A mount whose
index holds neither tree is refused with the staged paths named and a remedy that moves nothing. A
fixture test holds the whole path: import, then
one fast-route `feature`.

## What is converted

- **Product brief, domain spec sections, requirements document.** Moved under `specs/product/`. Index files
  dropped. Lists of contracts stripped from the requirements document.
- **Contracts, properties, decision records, subsystem documents.** Moved to the new paths. Frontmatter
  reduced to the registry's keys, each value cast to the registry's type. Old statuses mapped to the
  statuses a file may hold: active contracts and properties become `draft` files covered by the imported
  `spec` decision, which is what makes them approved; deprecated, retired and removed become `retired`;
  accepted decision records are listed in the imported decision's `accepted`; properties imported as draft
  and verified with a lock are listed as proven in the import closure. Reverse-link sections and changelogs removed; the
  headings the registry requires are renamed (Description to Behavior, Edge Cases to Edge cases, Canonical
  Test Vectors to Test vectors, Acceptance Criteria to Acceptance criteria). Every planned file goes
  through the registry's own write check at its new path, its own path waived and references off: no error
  and it is imported; only its size over the cap and it is imported and listed `waived`; only a missing
  heading, an unchecked criterion, a forbidden pattern, a malformed table or a long line and it is imported
  as it is, listed `nonconforming` for its next edit to conform; anything else — a path of another kind, a
  needed key unread — is left out with the reason. Identifiers kept: an identifier that does not fit its
  registry form is `id_unfit` for contracts, subsystems, decision records and properties (left out), and
  for a story it takes the next number in the epic its `epic_id` names, else in the first epic number above
  all in use, in byte order of the old ids, a full epic spilling into the next; the old id goes into
  `aliases` and `depends_on` is rewritten. Starred defaults of the conversion table (a contract's `origin`,
  a property's `method`, a story's `priority`, `kind` and `criticality`, and their like) are applied and
  each is listed in the report; none of them makes a file approved, done, accepted or proven.
- **Stories and epics.** Moved under `stories/E-<N>/`. A merged story gets a `story` closure record in
  `cycles/_standing/`, which is what makes it done. A story in flight is imported as `draft` and named in a
  queued change request for its epic. An identifier that does not fit `S-N.NN` gets a new one, and the old
  one goes into `aliases`, so references in code and commit messages still resolve through `vsdd refs`.
- **Hidden scenarios.** Moved to `holdout/`. Wave scenarios become ordinary scenarios.
- **Research, ingestion and port analysis.** Moved to `research/` and `analysis/`.
- **Technical debt register.** Open entries become deferred items ([[artifact:deferred-item]]) with
  `target: unscheduled`; resolved entries come along as nothing.
- **`STATE.md`, decision logs, burst logs, session checkpoints, lessons, indexes, amendment histories,
  cycle directories, wave and sprint state, policies, pull request and review archives, demo evidence,
  logs.** Not imported. They remain at the tag.

What the importer reads, it reads by closed grammars — the old frontmatter subset and the debt register's
tables; anything else is `unread`, never a value read differently from how it looks. `git`'s output is read
as NUL-separated records; a record of another form stops the run.

## Files over their cap

A file over its cap is imported as it is and listed under `[caps] waived` ([[config:caps]]) by path. The
planner measures the converted text, which may be larger or smaller than the old file, and lists that
size; the check, with the file's own path waived, does not test the cap. A
waived path holding `*` or `?` waives what its glob spells: both readers of `caps.waived` compile each
entry as a glob. That is a limit of 1.0 until they match a waived entry as the path it is, through
`globs.literal_glob`, which is built and has no caller yet (WR-importer-F2-1). The size check does
not test a waived file at all: a path listed under `[caps] waived` passes whatever its size, so a
waived file can also be written larger, and `vsdd status` counts them. Bringing one under the cap is
ordinary work for the owning agent: `/vsdd-factory:author conform <path>` for a file that is not locked (a
draft story, research, analysis), and the next amendment run for a file in the specification set, which the
imported `spec` decision locks. A frozen file (an accepted decision record, a done story) stays waived. The
import does not use a model, so it is deterministic, testable against synthetic fixtures in the shapes of
the eight real layouts, and has a `--dry-run` that writes only the report.

A project that prefers a clean start runs `vsdd init --fresh`, which renames the old branch to
`factory-artifacts-rc` and starts a new one.
