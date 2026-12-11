---
kind: topic
id: state-commits
sources: [state.md#who-commits-state-and-when, BLUEPRINT.md#5.2]
---

# Who commits state, and when

Nobody is asked to commit state. Flush does it. It is the function `vsdd.state.flush(root, reason)`. There is
no `vsdd flush` command: nothing needs one.

| Called from | When |
|---|---|
| `vsdd survey` | At its start, after preconditions pass, for anything pending. In practice this is a decision a person settled since the last checkpoint: settling writes the record and nothing else, so that it fits inside the hook's time limit. |
| `vsdd checkpoint` | After it writes closures and decisions. This is "saves state" in the pipeline design. It then pushes. |
| `vsdd story deliver`, `vsdd status --fix` | After their own writes. |
| The hook runner on `PreCompact` | Always ([[rule:compaction]]). |
| `vsdd cycle close` | An opening flush before the close's writes, whose committed head becomes the cycle's `archive_commit`, and a last flush that commits the deletions after the prunes (decision D5, [[topic:cycles]]). Where this clone's own sync has reported a claim of the cycle lost, one more flush behind the opening one, whose committed head is then the `archive_commit`. |
| `vsdd sync` (also the sync the checkpoint's push runs with team use on, and the join a push runs when the remote's state branch has team use on and this clone's mount does not) | Its step 2: a full flush for survey, checkpoint, fix and sync when no other run is live, else a flush of the paths its caller names ([[command:sync]]). |

Flush runs at these points only. `vsdd decide` and plain `vsdd status` do not flush, and `vsdd status`
writes nothing at all. Flushing on every command or on every agent stop would make hundreds of state commits
per wave. Nothing is lost in between: the files are on disk.

## What flush does

1. Takes `.factory/local/flush.lock`. A second flush waits up to 5 seconds and then leaves the work to the
   holder.
2. Checks the mount. If `.factory/` is not a worktree on the state branch it changes nothing and reports
   `partial` ([[topic:state-directory]]).
3. Validates each changed or new file against the registry (the same check as the write hook
   [[table:artifacts]]). A file that fails is left uncommitted and reported, so something written through
   the shell cannot slip in. A state folder that can be listed and not entered leaves its files
   uncommitted with the checkpoint's own record committed, on the flush's own path: the question whether
   a changed file stands is asked so that it cannot raise, an OSError reading as "not there to commit"
   (finding ORCH-1382), and the leftovers selection asks a changed file's kind under the same reading
   (package S3, finding co-final-product-276-C1-3), so a close whose changed file that git lists stands
   in such a folder answers so on every Python, the answer 3.14's pathlib gives. It reads the changed
   paths through the state core's `changed_paths`
   helper, which passes `-uall` to `git status`, so an untracked directory is never collapsed to its
   directory name (finding S3B-state-core-3). The record kinds flush validates are its own table
   (`vsdd.state.commits.record_kinds`), and a tracked file under the record folders — the cycles tree
   and `notes.json` — that no row of that table claims is refused and named, not committed unchecked:
   a new tracked record kind must register its validator there in the same step as it first lands in
   the state tree (S3B-records-2).
4. Runs `git -C .factory add` on the valid paths and `git -C .factory commit` with the message
   `factory: <kinds and identifiers changed>` and two trailers, `Run: <run id>` and `Code-Head: <head of
   the integration branch>`: `Run:` is `-` when there is no run to name, and `Code-Head:` is `-` when no
   head could be read (a git or configuration error; with team use on also when no remote is chosen for
   the integration branch); the head is twelve hex digits. With team use on, `Code-Head:` holds the
   remote-tracking head of the integration branch (`_integration_head` with `remote_tracking=team`), and
   the two trailers are joined by `Clone: <clone id>` and `Plugin: <plugin version>` (each when the
   clone record and the plugin version give it; Team use below). That message form's home is the flush module
   `vsdd.state.commits` (`_message`); `vsdd import` reproduces it for its own commit to read as a
   state commit, and `vsdd sync`'s combined commit carries its own subject with the `Run`, `Clone` and
   `Plugin` trailers ([[command:sync]]). The path-taking git calls (add, `rm --cached`, commit) run with literal
   pathspecs (`GIT_LITERAL_PATHSPECS=1`), because record names may carry glob characters and a pattern
   would widen the commit to files flush just rejected (finding step3-records-fix-3-C1-1), and they force
   the other global pathspec settings off (`0`), because literal is incompatible with an inherited
   `GIT_ICASE_PATHSPECS=1` or `GIT_GLOB_PATHSPECS=1` and every flush with changes would fail (finding
   step3-records-fix-3-C2-1). The commit runs
   with an empty hooks path and without signing, because the
   product's git hooks are written for product code and would run in a tree that has none.
5. Never touches a product branch, a product file or the person's index.

It is idempotent, makes no network call, and takes well under 2 seconds on the 2,000-contract corpus of the
old engine. The hook design gives it 20.

It never raises: every failure comes back as the result, with the state `failed` and the cause in
`error`. A flush called from a sandboxed Bash call cannot write under `.factory/.git` (the platform
probes of 2026-11-24: the Bash sandbox refuses every write under `.git/worktrees/`), so a git failure
of that shape comes back with a cause that names the sandbox; a flush run from a hook is not
sandboxed (finding PR4C-08).

## Push

`vsdd checkpoint` pushes the state branch when `state.push = true` (the default when the repository has a
remote — [[config:state]]). Decision D33: the push never rebases and never rewrites the remote. It takes
no file lock at all — not `flush.lock`, which it never holds for any step, and not the run lock: a push
that moves nothing on the mount cannot collide with a run's writes, and the remote is moved only while a
lease still names the head the push listed.

The push is one loop, twice at most, over three commits: T, the head this clone last judged at the
remote, H, the remote's listed head, and L, the mount's head. H absent is a push that creates
the branch with an empty lease when this clone never saw one there, and `missing` when it did. H equal to L
is `synced`, nothing to do. Otherwise the remote is fetched — moving the tracking ref, never the mount —
and judged by comparing commits, never by git's text: T not contained in H is `rewritten` (the branch lost
commits this clone built on); H contained in L is pushed as L with the lease H; no merge base of L and H is
`refused` — the histories are unrelated, as after `vsdd init --fresh`; anything else is `refused` naming
the commits the remote holds and their authors (T-SOLO: a second machine pushed state; nothing is
combined or pushed unasked). A push git did not report done is listed and fetched again: L contained in the
new head is `synced` whatever git said, an unchanged head is `refused` with git's line, and a moved head
goes round once more. The head the push judges by is `sync.remote_head` of the clone record where a record
exists; a clone with no record keeps it at `.factory/local/push.json`, which never leaves the clone and is
no clone record; a clone with neither starts, once, from the head its tracking ref names before the push's
own fetch. A stored head that names no commit this clone holds is set aside: the push then starts from the
tracking ref as a clone with neither does, and with the remote's branch absent it still answers `missing`.
A stored head this clone holds but the mount does not descend from is the mark of a rebuilt history and
does not stop the push: a limit of 1.0.

The push carries `-c core.hooksPath=/dev/null`, so the product's own hooks never run in the state tree, and
`--force-with-lease=refs/heads/<branch>:<the listed head>`, so the remote takes it only while its head is
still that commit (T-PUSH). The mount is never written. Where to push is the branch's configured remote, or
the one remote; with several remotes and none chosen the push is `refused` naming the configuration line
that chooses (T-REMOTE). The states of the result are those of [[command:sync]]: `synced`, `refused`,
`missing`, `rewritten`, `unreachable`, `partial`, `failed`, with `off` and `no_remote` when pushing is off
or there is no remote. The whole push has a budget of 60 seconds for its network calls; a budget spent is
`unreachable`. It never raises: every failure comes back as the result. Nothing else pushes state, so
nothing replaces `factory-cas-push.sh` as a separate tool.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. With team use on, the push above is the sync ([[command:sync]]): it also
runs at the start of every survey and after a settlement, and it combines by a commit built without
touching the mount where this file stops and refuses (T-SOLO). It holds `flush.lock` for its local
steps only and never across the network, so a flush, a record write and a typed settlement wait no
longer for it than they do for another flush. A flush can be limited to named paths. A state commit
then also carries the trailers `Clone:` and `Plugin:`, and the flush refuses a clone for which git
has no identity ([[table:team-checks]], T-WHO, T-LOCAL). State commits stay unsigned on a team, as
step 4 says ([[topic:team-sync]], "A remote with its own rules").

With team use off, a push that finds the remote moved stops and says so
([[table:sync-checks]], T-SOLO); with it on, the same situation is the sync's to combine.
