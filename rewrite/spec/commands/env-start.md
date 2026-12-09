---
kind: command
id: env-start
package: G1
sources: [BLUEPRINT.md#4.9, state.md#2.16]
---

# `vsdd env start`

Starts the product on its own port for a demo, a UI review or scenario evaluation, recorded with the caller.

## At a hub

At a hub a story's product runs in the story's worktree and the member's `commands.run`; a subject that
is no story id runs in the named member's integration worktree — `--repo <name>` is required at a hub
(the refusal names the command and the members), and `--head <commit>` with it. The head is checked
against the member's git and the member's integration branch.

## Syntax

`vsdd env start --subject <id> [--head <commit>]`; `--repo <name>` at a hub.

## What it does

"Start the product on its own port for a demo, a UI review or scenario evaluation. The process is recorded
with the caller, and is stopped when that agent stops or at the checkpoint." The port comes from the
product's own configuration: "A product process on its own port (`{port}` in `commands.run`, or
`$VSDD_PORT`), recorded as a job record with the caller's agent id from the caller marker"
([[topic:caller-identity]]). The caller's identity is what lets the hook runner clean up: "On
`SubagentStop` it stops any product process that agent started with `vsdd env start` and left running; the
checkpoint stops whatever is left."

Where the product runs, and how the port is chosen (G1): a story id runs in its story worktree, anything
else in the integration worktree (`.worktrees/_integration/`), both paths under the root as
[[topic:worktrees]] lays them out, and a story worktree directory that does not exist is the negative answer, and an absent integration worktree is made at the `--head` commit.
A subject that is no story id names the commit its product runs:
`--head <commit>`, a full commit id on the history of the integration branch or of a hotfix branch as
this clone holds them (nothing is fetched), required for it and refused for a story id.
Before a launch the start makes the integration worktree stand at that commit
under the local delivery lock ([[command:story-deliver]]), held until the launch has answered.
A running product is answered only when its record's commit is that commit and
the integration worktree stands at it; otherwise it is stopped and started again.
A named spike's product runs there too, at such a commit, never in the spike's own worktree.
The port is the lowest in 28100 to 28199 that no live product record holds, chosen without a socket under
the store's `ports.lock`. A port that already answers is passed over before the launch —
`curl -q -s -o /dev/null --max-time 2 --noproxy '*' http://127.0.0.1:<port>/`, whose exit 0 is any HTTP
answer — and a port passed over is no attempt of the three; a port the look does not pass over reads as
this product's, and the log names what was passed. Readiness is that look's exit 0, asked on the url the
product was given; the tool itself opens no socket. After a launch the watch polls the process and looks
every quarter-second, and ends on an event: the command's exit (the next port; the three attempts count
launches, so the three are three launches, whatever ports they took), an answer (`ready: true`), or, once
two seconds have passed and, when a `curl` is present, fifteen seconds have passed too, `ready: false`.
The two-second watch is the missing `curl`'s alone: with a `curl` on `PATH` whose look cannot be run, hangs,
or answers nothing, the watch runs the full fifteen seconds and its log line names the last look's curl
exit, or unknown when that look could not be run or passed its five seconds (WR-jobs-rest-10). Readiness is
not stored: an answer from the running record looks once, now. A start at the same head commit answers
the running product's record; a start at a new commit stops the old product and starts again. The start
calls of a subject run one at a time: the call takes the subject's settle lock before it probes the
product lock and holds it to the return, so the wait for another start is up to fifty seconds,
with `--head` up to 170: the wait for the delivery lock is added. Under the
settle lock each round probes the product lock and then reads the record: the product lock taken — a
stale record and result are cleared, and the product is launched; the lock held over a `running` record
whose process group lives at this commit and is held to be the product's by the judgement of
[[command:env-stop]] (a process with the recorded id born at the recorded mark, or, that process gone,
a living member of the group holding the lock) — answered; where that group lives and is not held to be
the product's — refused at once with `the product lock stays held: ` followed by the sentence of
[[command:env-stop]], nothing launched, nothing signalled, the record kept; the lock held over a
`running` record whose group lives at another commit, or over a `starting` record whose group lives —
the product is stopped by the
nonce the read carried, once per nonce, and the round runs again; anything else — a record that fails
[[schema:job-record]], a record of another key, a `starting` record without a pid, a group that is gone,
or a nonce stopped once already — is waited on, and five seconds after the start or the last stop the
call is refused: the tool does not stop what it did not record. A record that holds no start mark —
one written by a build from before the mark, or at a launch where the system did not tell it — is
answered only where no process wears the recorded id and a living member of its group holds the
lock; while a process wears that id the start refuses with `the product lock stays held: ` and the
sentence of [[command:env-stop]] — at once over a `running` record at this commit, after the
five-second wait otherwise — and the person ends the product by hand and starts again.
On a system without /proc the member's hold is told by the system's lsof, and where that tool does
not answer the start refuses likewise. A limit of the integration worktree: once the start has
returned, a gate's job, a local delivery or a start with `--head` for another subject re-sets the tree
beneath the running product, which is not told; the step that started it starts it again
(WB-gate-wave-5).

## Who may call it

"`demo-recorder`, `ui-reviewer`, `holdout-evaluator`, `clerk`."

## Writes

A job record with the port, process id and the caller's agent id ([[record:job]]); the product process
itself.

## Output and failure cases

`{ok, url, port, pid, ready, log}`, and `head` on a start with `--head` ([[schema:env-result]]): a started
product answers exit 0 with `ready`
the one look's answer, and `log` naming the product's log file. A refused start is the negative answer,
`{ok: false, error, log}`, exit 1: the story's worktree does not exist (on a start with no `--head`, the
worktree for the subject does not exist), `commands.run` is empty, no
port is free in 28100 to 28199, the run command exits on three ports, `ports.lock` stays held while another
start is choosing a port, the product record would exceed the job record's 4,000-byte cap less the 128 bytes
kept for later writes, another start of the subject is still settling after the wait for the settle lock, or
the product lock stays held: the lock's path is held by a process the tool did not record, or, where
the record names a process id and its group, living or gone, could not be told to be the product's,
the same words followed by the sentence of [[command:env-stop]]; and, on a start
with `--head`, the commit is not a commit of this repository,
is on the history of neither the integration branch nor a hotfix branch,
or the integration worktree could not be set. A subject outside
the id grammar (`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`) is a usage error, exit 2, and so are `--head` for a
story id, a subject that is no story id started without `--head`, and a `--head` that is no full commit id
in lower-case hexadecimal. The product is stopped by
[[command:env-stop]], by the hook runner when that agent stops, and by [[command:checkpoint]] for anything
left.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. In a project that uses feature flags the command gives the product its flag
values itself: how is F-KEY in [[table:flag-story-checks]], and which flags it turns on is in
[[topic:flag-lifecycle]].
