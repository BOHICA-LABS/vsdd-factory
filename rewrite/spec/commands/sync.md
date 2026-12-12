---
kind: command
id: sync
package: M1
sources: [decisions.md#D33]
---

# `vsdd sync`

Built when the build widens past the thin slice ([[packaging:build-plan]]). Decision D33.

Brings this clone's state and the remote's together: fetch, combine, push. It refuses out loud when it
cannot.

## Syntax

`vsdd sync [--label <text>] [--json] [--wait <seconds>]`. A job command, so a second call attaches to
a sync that is running, and the `decisions` rule can start one without waiting; how the job is keyed,
and why a finished sync is never served to a later call, is in [[topic:long-commands]]. `--label` sets
the clone's label ([[record:clone]]).

## What it does

It is the command face of `vsdd.state.sync(root, reason, paths)`, the one function through which state
leaves or enters a clone. The survey, the checkpoint, delivery, the claim commands, `vsdd decide` in a
terminal and `vsdd status --fix` call the function; a person or the main session runs the command when
the briefing says state is unpublished or behind. Each check named below is a row of
[[table:sync-checks]], [[table:team-checks]] or [[table:work-claim-checks]]; the reasons are in
[[topic:team-sync]].

In order:

1. The preflight (T-VERSION, T-REMOTE, T-WHO), and `local/sync.lock`, a file lock that is free again the
   moment the process holding it ends or dies: one sync runs in a clone at a time.
   A second waits for the first, inside its own time budget, and then runs its own; when the budget
   ends first it answers `busy` and has changed nothing. A command that takes a claim, mints an id or
   opens a cycle holds the same lock for the whole of its act, the syncs it calls included, so no
   other sync of the clone runs in the middle of one (T-PUBLISH, T-MINT, T-RELEASE).
2. Flush, under `flush.lock` (T-LOCAL). A sync is **full**, and flushes everything pending, when its
   caller is a survey, a checkpoint, `vsdd status --fix` or `vsdd sync` and no run but the caller's own
   is live on this clone. Every other sync is **partial**: its flush commits only the paths its caller
   names, and may name none. A settlement names the decision's record; `vsdd claim release` names the
   claim and every changed path its scope covers; a command that opens a cycle inside a run names the
   new cycle record, the removal of its `open` claim and, where the cycle opens with a change request,
   that request's file; the sync the `decisions` rule starts names the record of the decision it
   settled. The half-written work of a live run is therefore published only by that run's checkpoint.
3. List the remote's state branch. The sync ends `synced` here, without a fetch, only when the later
   steps have nothing to do: the listed head is `sync.remote_head`, the mount's head is that commit
   too, `sync.unknown` is empty and, in a full sync, this clone holds no claim that T-RELEASE has a
   sync remove. Otherwise fetch, into the remote-tracking ref and nowhere else (T-REMOTE), and judge
   the fetched head (T-HISTORY).
4. Under `flush.lock`: check what arrived since `sync.remote_head` (T-INCOMING), settle the commits
   whose push had got no answer (T-PUSH), combine (T-COMBINE), withhold what another clone holds
   (T-HOLD, T-SETTLE), remove the claims a full sync removes (T-RELEASE), fast-forward the mount and
   then, not before, write the clone record with the fetched head as `sync.remote_head` (T-HISTORY).
   Of each record that arrived under `cycles/` that check judges only that it parses: it reads no
   schema, no cap and no artifact registry, and no record outside `cycles/`. A path under `local/`
   in the tree that arrived refuses the whole step (T-LOCAL): the mount takes nothing of it until a
   commit on the remote has removed the path. When the one git call that reads the tree fails, the
   check answers as for a tree clean of local paths and the step goes on, at the arrival and at the
   push alike: a path under `local/` is then taken, or pushed, and it stays: a later sync does not
   see it arrive again, and the person removes it with a commit and syncs.
5. Push the mount's head, naming the head it was built on, and judge the answer (T-PUSH). A lost race
   goes back to step 3 with `sync.remote_head` as it was, so step 4 checks all that arrived.
6. Under `flush.lock`: write the outcome to the clone record ([[record:clone]]).

`flush.lock` is held for the local steps only, each of which takes about as long as a flush, and never
across a listing, a fetch or a push. The record stores and the hook that settles a decision take the
same lock with a wait of a few seconds, and the network can take far longer. If the mount's head moved
between two local steps, the fast-forward fails without changing anything and the step is repeated.

While team use is off the command does the state push of [[topic:state-commits]] and nothing else of
the above: its answer carries that push's own states `off` (nothing to push to) and `no_remote` (no
remote of the state branch) beside `synced`, and `ok` is true for `off`, `no_remote` and `synced`.
Which checks act on that push all the same is stated at the head of [[table:team-checks]].

The decisions this build rests on (2026-11-29): **D1**, a team clone with no record is judged from the
fetched `factory.toml` — team use off there means the clone is switching, and the switch rows run
before `clone_new(how = "switched")`; team use on means `joined` for the reason `join`, `remade` for
`fix`, and the M-NOREC refusal for any other reason. **D2**, the preflight's listing is the sync's
first network call, and its lines grade the outcome: the remote line `refused` is `missing`,
`unmeasured` is `unreachable`, any other line not `ok` is `refused`. **D3**, the early `synced`
without a fetch needs the listed head equal to `sync.remote_head`, the mount's head equal to it,
`sync.unknown` empty and no `early` row with work. **D4**, the combined commit carries the parents
`Fh` and `L`, so the lease on `Fh` and the fast-forward from `L` both hold.

## Time, and nothing that waits for a person

Each network call has a time limit of 30 seconds. Called inside a foreground command (the survey, the
checkpoint, `vsdd decide`, the claim commands) a sync has 60 seconds for its wait for `local/sync.lock`
and all its network calls together, retries included, so that the command stays inside the Bash tool's
default limit (T-FRESH) also while a long sync job holds the lock. Run as this command it is a job, with
ten minutes for its wait for the lock and for each call, which is what a clone far behind uses. Every
network call is made so that it cannot wait for a person ([[topic:team-sync]], "Credentials"); one that
would have asked fails, and the failure is `unreachable` with git's own line.

## Who may call it

The main session and a person in a terminal. The clerk never needs it: the survey and the checkpoint call
the function themselves.

## Writes

State commits on the state branch (the flush's and, when there is one, the combined commit); the
remote-tracking ref of the state branch; the clone record; files under `.factory/local/aside/`. It
never touches a product branch.

## Output and failure cases

`ok`, `state`, `remote`, `head`, `pulled` (the commits a fast-forward took in; where the sync combined,
the paths it took and staged), `pushed` (1 where the sync pushed, else 0), `aside` (what was set aside,
with whose version stands), `lost` (claims this clone no longer holds and, at a switch or a join, stories
of an open cycle that another clone holds or whose claim names no holder — [[topic:team-claims]], at
`A story begun here`, tells when such a story is listed — and a commit whose push got no
answer that the remote does not hold), `hand_edits` (what T-INCOMING reports), `settled` and `error`.
`settled` lists each commit whose push had got no answer and that this sync measured: the claim or the
minted file it carried, and whether the remote had taken it. The clone record keeps the list, so
`vsdd status` and the briefing show it too ([[record:clone]]).

The answer that is not `--json` names what the sync set aside: one line each set-aside entry of that
sync, with the path, the reason in words (`held by <clone>` where another clone's claim held the path,
`a removal` where this clone's version was none, a change or a decision on both sides otherwise) and
where the kept copy lies under `.factory/local/aside/`. The `sync_aside` problem of `vsdd status` names
the first three paths beside the count, and its fix line says what in fact clears an entry: the entry
stands until the retention ends, `vsdd status --fix` then removing the kept copy and dropping it, and
nothing typed there clears a fresh one. Where an entry stands because another clone's claim held the
path, a copy restored by hand is set aside again while that claim holds; `vsdd claim take` is the way
back.

| `state` | Meaning | What a person does |
|---|---|---|
| `synced` | The clone and the remote hold the same state | Nothing |
| `unpushed` | Combined here; the push got no answer and the remote could not be asked | Run it again |
| `unreachable` | The listing or the fetch failed or ran out of time; nothing changed | Restore the network or the credential; `vsdd sync` for a clone far behind |
| `missing` | The remote has no state branch; nothing changed | Restore the branch with the push the message gives |
| `rewritten` | The remote's state branch lost commits this clone built on; nothing changed | Push the old head back, or move the mount onto the remote's history, which drops the commits the remote lost |
| `diverged` | A text conflict, or a combined file that fails its check; nothing changed | Merge in `.factory/` with git, then run it again; where a git merge itself succeeds and the merged file does not load or parse, the answer says which and the remedy names the file to repair first |
| `blocked` | The mount could not move without overwriting an uncommitted file, which is named | Correct or remove that file |
| `refused` | The preflight, T-SOLO, T-SWITCH or T-LOCAL refused (at the push, or on the tree that arrived), or the remote did not take the push though nobody else had moved the branch; `error` names which, with the line to change or git's own line | Change that line, or the rule of the remote |
| `busy` | Five pushes in a row lost to other clones, or another sync of this clone held the lock until this call's time ran out | Run it again; `vsdd sync` attaches to a sync that is running |
| `off`, `no_remote` | Team use off: the built state push answered; with no remote there was nothing to push | Nothing |
| `partial` | Team use off, and the state directory is not mounted on the state branch | Mount it, then run it again |
| `failed` | The configuration does not load, the sandbox refused a write, or a surprise; `error` names it | Read `error`, act on it |

The git commands of the last column run in a person's own terminal — the walls refuse them to a
session — and the sync's answer says so beside each of them.

- `refused` with a path under `local/`: remove it with a commit (`git -C .factory rm --cached <path>`, at the remote for a tree that arrived), then run it again.

Neither direction takes a symbolic link standing in a state file's place. The rule sits at the sync
of a clone that has joined — a clone that joins mounts the remote's state as it stands, a link among
it — and it holds with team use on: with team use off `vsdd sync` is the plain push of
[[topic:state-commits]] and takes no part in it. Each side judges the entry itself (`lstat` here,
the tree's mode there), never the link's content. Out: a changed state file that is a link is
refused before anything of it is staged, its committable neighbours are committed by a flush of
their own, as beside a record that does not parse, and nothing is pushed while the link stands; the
push then refuses a span whose commits would land one — an earlier whole flush (`vsdd status --fix`,
the compaction flush, the survey's flushes) may have committed a link this sync then holds back.
In: an arriving entry whose mode is a link (`120000`) is not taken into the state directory, however
this clone's own file at that path stands, and when the git call that reads the arriving tree fails
the arrival is refused, taking nothing. While the remote's newest state holds a link, every sync of
every clone that would take it is refused before anything is taken or pushed: no such clone can take
or publish anything through `vsdd sync` until the state branch is repaired with git by hand — clone
the state branch into a scratch folder (`git clone --branch <state branch> <remote> <folder>`), put
the record back in the link's place from an earlier commit of that branch
(`git show <commit>:<path>`), commit, `git push origin HEAD:<state branch>`, then run `vsdd sync`
on every clone. A clone that already holds the link, such as one that joined after it landed, syncs
as before. Each of the three link refusals keeps its remedy inside the status's line (the record
cuts an error at 200 characters): the reason and the remedy come first and the path last, so the cut
can shorten only the path — for the way-in refusal, whose reason names the remote before its remedy,
the remedy is whole at a remote name of up to 72 characters. The two refusals for a failed git call
name what failed: the arrival's takes nothing of the arrival, and the push's pushes nothing; work
the sync took from the remote before the push was judged stays taken. Out, remove the link; if a
record stood there, restore it from git. In, put
the record back in its place on the state branch with a commit. For the held-back push,
`git -C .factory reset --soft` on the head the error names, then remove the link and restore the
record from git: after the reset `HEAD` holds it again, and so does the remote's copy
(`git -C .factory show refs/remotes/<remote>/<state branch>:<path>`).

`ok` is true for `synced` and, with team use off, for `off` and `no_remote`. The record's `sync.remote`
names the remote the outcome belongs to, and `sync.ahead` counts the state commits the remote has not
accepted yet ([[record:clone]]).
