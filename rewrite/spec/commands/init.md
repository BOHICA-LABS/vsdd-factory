---
kind: command
id: init
package: S1
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#mounting, state.md#2.12, pipeline.md#2.9.11]
---

# `vsdd init`

Creates or mounts the state branch and writes `factory.toml` by detection; converts nothing on pre-1.0
state.

## Syntax

`vsdd init [--fresh] [--auto-allow <scope>] [--remote <name>] [--label <text>] [--hub [--member [<name>=]<path>]...]`

## What it does

"Creates or mounts the state branch, writes `factory.toml` by detection (with the D4 answer and, for a hub,
the `[[repo]]` entries that `setup` collected), `notes.json`, `.gitignore` and the two exclusion lines. On
pre-1.0 state it converts nothing: it reports `legacy` and prints the dry-run command and the import
command. `--fresh` needs the person."

Mounting, one of three things: "With no state branch anywhere it creates the orphan branch with a first
commit holding `factory.toml`, `notes.json` and `.gitignore`, and mounts it. With a state branch on the
remote or locally it mounts that. With pre-1.0 state it converts nothing." It writes `.factory/`,
`.worktrees/` and `.claude/worktrees/` into `.git/info/exclude`, and the state branch's own
`.gitignore` contains `local/`.

Detection. "Init writes the first version by detection (`Cargo.toml`, `package.json` scripts,
`pyproject.toml`, `go.mod`, a `Makefile` or `justfile`, the current branch names, the release configuration,
whether there is a remote and whether there is CI) and then runs each detected command once to see that it
starts. It detects the globs of the seven product classes and lists any tracked file that falls in none. It
detects a JUnit report for the test command (nextest, `pytest --junitxml`, jest-junit, go-junit-report). It
checks that `commands.run`, when set, takes its port from `{port}` or `$VSDD_PORT`. A command it cannot
detect is left empty and listed in the briefing." Missing commands are a state, not an error. Where a
remote stands and no pipeline file is found, init writes `ci = [".github/**"]` — the value the write
hook's own refusal names; `delivery.ci` stays `none`, and with a pipeline the detected glob stands.
It also lists
every file those trial runs left untracked and not ignored, because a story gate refuses a worktree that
holds one ([[topic:gates]]). The release configuration is not detected; it is set by hand (D39, question 4).

The trial is one command runner with one kill rule: a trial that runs past 12 seconds is killed with
its whole process group, and its command is written anyway, to be measured by the red gate. A trial
that exits on its own may leave a background process behind; only a trial cut at the deadline, or
interrupted, has its whole group killed. A candidate whose trial started — its exit is neither 126
nor 127, and a cut trial counts as started — is written into the file; one that does not start stays
empty and undetected. Code never rewrites a
key that is set. `test` and `test_report` are written together or not at all: the pair is written when
the trial left a new report — absent before the trial, or changed in size or mtime — that holds at
least one test; a cut trial writes the pair as unmeasured, for the red gate to measure.

What the trials left is what `git status` lists after them and not before, with the written
configuration in force: files left modified, or untracked and not ignored. `init` removes none; a
story gate refuses a worktree that holds one ([[topic:gates]]).

The check of `commands.run` reads the text only: the port's home is `{port}`, `$VSDD_PORT` or
`${VSDD_PORT` with no name character after. A quoted form still reads well, and a product that reads
the variable itself reads as missing; the port is measured again when the product starts, where the
grant is. The check is a hint that parses no further: a comment (`serve # {port}`), an escaped or
doubled dollar, and a port handed to another command in the same line all read as if the port were
there, though the product may start with none.

Hub. "Init does not guess a hub. `setup --hub` runs `vsdd repos scan`, shows the repositories it found, and
passes the confirmed list to `vsdd init --hub`, which writes the `[[repo]]` entries when it creates
`factory.toml`."

## Who may call it

"Main session in `setup` for `init` and `import --dry-run`; `init --fresh` and the real `import` are run by
the person." `--auto-allow <scope>` and `--hub` "carry the answers `setup` collected before it ran `init`,
because `init` is the only moment the plugin writes those keys."

## Writes

`factory.toml` ([[config:project]]), `notes.json` ([[record:notes]]), `.gitignore` and the two exclusion
lines; with `--fresh` it renames the old branch to `factory-artifacts-rc` and starts a new one.
`--fresh` deletes nothing uncommitted and touches no remote: it unmounts only a state mount whose
status is empty, renames the old branch with `git branch -m` (never `-M`, and never over an existing
`factory-artifacts-rc`), and lists the remotes that still hold the old branch. A step git refuses is
reported with git's own stderr, and the run is safe to repeat: each step of a killed run is finished
by the next one, and what the old commit was stays reachable at `factory-artifacts-rc`.

## Exit behaviour and failure cases

One of the commands that work outside an initialised project ([[topic:command-conventions]]). On pre-1.0
state it reports `legacy` and prints the dry-run and import commands; it never converts. State exists but
is not mounted is reported by `vsdd doctor` and `setup`, not repaired here.

The git identity is needed only where a commit is made: the ready, legacy and mount paths run without
one, and creating refuses before anything is written. One refusal without a commit needs it too: a join
of a team whose team use is on is refused when git has no identity, by the preflight's identity line
([[table:team-checks]]). A branch `init`
creates gets no upstream: with several remotes the first push is refused, naming the `git config` to
set. On every path that prints an object, the result's keys are the code's: `state`, `root`,
`config`, `renamed`, `created`, `mounted`, `detected`, `undetected`, `next`, `remote_branches`,
`trials`, `checks`, `unclassed`, `leftovers`, `unclassed_count`, `leftovers_count` — and `notice`,
`remotes` and `team`, carried by every reply and filled by a run that measured a team join
([[table:team-checks]], T-JOIN). The checks never
change `ok` or the exit code: a missing command is a state, and they are measured on every path whose
mounted file loads.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. `vsdd init` finds the state branch on whatever remote holds it and, when
more than one does, mounts nothing until `--remote <name>` says which is the repository the team
shares. On a clone that did not create the state it joins the team when team use is on there, giving
the clone its record and the label of `--label`; otherwise it mounts as it does today and returns a
notice that another clone wrote this state ([[table:team-checks]], T-JOIN; [[record:clone]]).

`--hub` lays the project out as a hub (D1, built by `hub-state`): `--member [<name>=]<path>`, repeated,
adds one member — a directory at or under the root with a `.git` directory that git, held to the
member's own folder, names as the top of its own work tree; a `.git` directory git does not read as a
repository is refused, the line naming both remedies (run the same command again; `git init <dir>`),
and where git refuses to read the member's repository for a reason of its own, the line says that
git will not read it, carries git's own first line (ORCH-990), and names no `git init`: the step it
names is the same command again once what git names is settled, in the person's own terminal
(ORCH-1781); a repository
with no work tree (a bare one) is refused with its own line naming the git dir git found — the
folder's `.git` bare-configured, or the folder itself where the bare repository holds the `.git`
entry (co-final-product-141-C1-1) — a member is a place where work is done, so clone the member
again; a repository whose work tree git names elsewhere (`core.worktree` set) is refused with a
line of its own that names the path git printed and the cure measured to work — `git -C <dir>
config --unset core.worktree` in the person's own terminal, then the same command again
(co-final-product-141-C2-1); and the
door's test and the url's reads are held to
the member's own folder (ORCH-777); the name defaults to the
base name and fits `[a-z0-9][a-z0-9-]{0,39}`, no name twice; the url is the remote the member's branch
tracks, else its one remote; a member with no remote is refused with the `git remote add` remedy (M7).
No member gives a hub with no entry. A fresh project gets the layout line and the `[[repo]]` tables in
the written `factory.toml`; a project whose state file is already there is rewritten never — the reply's
`hub` key carries `written: false` and the text to paste in `block`. Team use on in the clone is refused
(M10), the remedy `vsdd config set team.enabled false` in the person's own terminal. Every reply of the
command carries `hub`: `{}` without `--hub`, else `{members: [{name, path, url, detected}], written,
block}`, `detected` holding what detection found of `branches`, `commands`, `paths` and `delivery` at
the member.
