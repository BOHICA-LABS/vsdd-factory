---
kind: command
id: story-deliver
package: G4a
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.1, BLUEPRINT.md#4.13, packaging.md#2.10]
---

# `vsdd story deliver`

The only merge onto the integration branch.

## Syntax

`vsdd story deliver --story <id> --run <id>`. A job command "keyed ... by the story"
([[topic:long-commands]]), run by a clerk who "waits on [it] by running the same command again".

## What it does

"Does everything mechanical, as one detached job ... push, open the pull request with a body rendered from
the story and its evidence and a trailer naming the story (or adopt one that is already open), wait for CI,
merge under a file lock, remove the worktree. It rebases only when the pull request conflicts with the
integration branch." (pipeline.md#2.9.1) The trailer names the story in the form `Factory-Story: S-7.03`
(state.md#2.11). The governed merge passes `--match-head-commit`, "and only
when that head's patch id equals the one the verdict covers" ([[topic:governed-delivery]]).

Agents cannot merge or push to the integration branch any other way ([[rule:merge-guard]]). "Delivery never
force-pushes the integration or release branch. After a rebase it pushes the story's own branch with
`--force-with-lease`. It never skips git hooks, and its commits carry no AI attribution."

Conflict repair: before the repair step runs ([[topic:story-script]]), the tool brings the integration
branch's head into the story branch itself (a merge on the story branch, pushed with `--force-with-lease`
where the branch has one). This is why the builder wall rows hold only `git-commit` and `git-read`
([[table:walls]]): the repair needs no `git-integrate` grant and no new command family, and the least
privilege of the builder rows is unchanged.

The target branch is the branch the story's base was read from ([[topic:worktrees]]): the integration
branch, or `hotfix/<version>` in a hotfix cycle. In `pr` mode a hotfix branch the remote lacks is put
there by one plain push at the release tag's commit (D7, D41); refused, the delivery answers
G-T: `<target> is not on <remote>: a person pushes it once (git push <remote> <target>), then run the
story again`.

## What it refuses

The tool merges only when every one of these holds, and returns `refused` naming the first that does not:

- the story is recorded in the run it is given, its worktree exists at the recorded path, and its branch
  descends from the recorded base ([[topic:worktrees]]);
- for a story whose kind has a red gate ([[table:story-kinds]]), a passing red or re-freeze record exists on
  a commit between the base and the head ([[topic:evidence-lookup]]);
- green evidence covers the head;
- a converged verdict covers the head ([[topic:verdicts]]);
- the demo gate holds ([[command:gate-demo]]);
- in `pr` mode with `delivery.ci = "required"`, CI is green. With `delivery.ci = "none"` (no CI, recorded
  by `vsdd init`) it does not wait for checks; only then does "no checks" count as a pass.
  `none` stops counting once a chore story whose `impl_method` is `ci` is delivered
  ([[command:gate-plan]] reads the same fact through `vsdd.delivery.checks.ci_required`);
- the files the story changes against the target can be listed by git (11a), and no `merge.<story>`
  decision of the cycle is stored `rejected` — one that is refuses with
  `<story> was descoped by decision merge.<story>: it is not delivered` (11b);

Verdict binding: "The verdict and the green evidence are bound to the head commit and to the `git patch-id`
of the story's diff. After a clean rebase the patch id is unchanged, so both still hold and the tool runs
the build command only; the base is then recorded anew and the red record is found by its patch id. After
a repair, or when a rebase changed the patch, the review loop runs once more
with a cap of 2 over only the new commits" ([[topic:verdicts]]).

## Pull-request mode

`pr` is the default `delivery.mode`; the machine has a remote where `vsdd init` set it. `pr` starts
after the admission row and runs the built rows — the remote (P4), the host (P5),
the strategy (P6), the worktree clean, the red record, the green record, the verdict match, the demo
gate, needs-person — then the push, the pull request, the two forms, the CI wait and the merge. In
`pr` mode the local target branch is never moved or read: the fetched head travels by commit id.

The remote of the target branch is `vsdd.state.remotes.branch_remote` ([[command:sync]]'s read);
`none` is refused with "add one, or a person sets `delivery.mode = "local"`" and any other answer
that is not `.ok` carries its message. The host is reached through one module, `vsdd.delivery.host`,
the only file that names the vendor's tool ([[topic:team-use]], "Delivery"): it answers which
repository an address names (`https://[<user>[:<pw>]@]github.com/<owner>/<name>[.git][/]`,
`git@github.com:...`, `ssh://git@...`; anything else is not served, and the address is named
without credentials), and finds, reads, opens, merges and closes pull requests. Every function
raises one `HostError` (`missing`, `login`, `failed`, `unreadable`, `timeout`) whose message names
the fix; a field or value outside the module's tables is `unreadable`, so an unknown answer is
never read as `pass`, `yes` or `merged`. What a rule guards is the module's `MERGE_ARGV`
([[rule:merge-guard]]).

The story branch is pushed to the remote of its target, never to an upstream ref (T-REMOTE), by one
table: with the remote's head equal to the local one, no push; with the pushed head empty or an
ancestor, a plain push (`-u` while the branch has no upstream); after the tool's own rebase — the
rebased head, or a repair commit descended from it —
`--force-with-lease=refs/heads/<branch>:<pushed>` (T-NEVER); otherwise the branch was rewritten
outside the tool and is refused: put the pushed commits back. A push that did not report success is
judged by a fetch into the remote-tracking ref and a comparison of commits, never by its exit
status: the pushed commit contained in the fetched head is accepted; the fetched head equal to the
recorded pushed head is `not_taken`; commits that arrived are brought in (T-BRANCH); a failing fetch is
`unknown`. Exit 0 is accepted. The pushed head is recorded as `delivery.pushed` (T-BRANCH reads it; a
push of the state branch is T-PUSH's own row).

Of the pull requests of that head and base: an open one with the trailer line
`Factory-Story: <id>` is adopted, without it the refusal names the line and its remedy; one merged
at the pushed head is adopted whole; one closed at this head is refused; one merged or closed
elsewhere is answered in [[topic:team-delivery]]; else one is opened with a body of the story's
title, criteria and trailer. `pr.created` is written once for the link; a kill after the create is
repaired by the adoption, which writes the event only when the log holds none for the link.

"Bring the story branch up to date" is one function with two forms, reached only when the pull
request conflicts. The rebase form is tried when the closure holds no `hand_commits`, the story's
own commits contain no merge commit, and the branch head is the pushed head: the commits are
replayed onto the fetched target in a detached worktree, and kept only when the replay exits 0, the
commit counts match pair by pair in `git patch-id`, and every frozen file of the red record is the
same blob. Kept: `delivery.rebased` records `{from, to, base, onto, built}`, `built` saying
whether the build has passed; then the reset, and
`record_base` records the fetched target as the base — D8's order; the next call finishes a kill at
either write before its rows read the base (5.2 of the unit's plan), and its lookups then find the
red record by its patch id, so nothing is written again; the build command runs at the head the
push would take — the rebased head, or a repair commit upon it — before any push, in this call or,
when a kill or a repair commit left it owed, in the next one (its failure is
`ci_failed` at that head, and the remote's story branch keeps the pushed head until the build has
passed); the push carries the lease. Not kept, or the repair path: the target's head is merged into the story
branch (the conflict answer names the files), the branch is pushed, and the repair step concludes
the merge. One behind, or blocked by a repository rule, is the repository's own affair
(T-DELIVERY, `unmeasured`): the host's refusal is quoted.

`delivery.ci = "required"` waits for the checks, polled every 15 s until `ci_wait_minutes`. A
`fail` or `cancel` bucket answers `ci_failed` with `<check>: <link>`; the deadline with no check,
a pending one, or an unknown mergeability is refused ("run the story again"); with `delivery.ci =
"none"` nothing is asked (see "What it refuses"). The merge holds the delivery lock from the last read of the
pull request to the merged record, not across the CI wait; it passes `--match-head-commit` with the
reviewed head and the story trailer, then the target is fetched and the merge recorded with
`delivery.pr`. A delivery writes its events whoever calls it: with no session in the environment
(a person at a terminal) the line carries the fixed name of a terminal call
([[topic:event-log]]).

## Local mode

With `delivery.mode = "local"` (no remote) there is no push, pull request or CI wait, and `pr` is empty. The
merge is made away from every checkout a person works in and then handed to the target branch:

1. Under the delivery file lock the tool reads the head of the target branch, sets the integration worktree,
   which is on a detached head ([[topic:worktrees]]), to that commit, and merges the story branch there with
   the configured merge strategy. Git hooks run and the commit carries no AI attribution. A conflict leaves
   that worktree reset and returns `conflict`.
2. The tool then moves the target branch from the head it read to the new commit, and only from that head.
   When no worktree has the branch checked out it runs `git update-ref refs/heads/<branch> <new> <old>`.
   When a worktree has it checked out, which with no remote is normally the person's own checkout, it runs
   `git -C <that worktree> merge --ff-only <new>`: git moves the branch, the index and the files together,
   keeps uncommitted changes the merge does not touch, and refuses, changing nothing, when it would
   overwrite one or when another git operation is in progress there.
3. If the branch moved after step 1 (a person committed to it), the tool starts again from step 1.
4. If git refuses the fast-forward, delivery returns `checkout_dirty` with `ok: false` and an `error` that
   names the checkout and the fix: commit or stash the changes there, then run the story again. Nothing has
   moved, and the next delivery repeats the merge.

That fast-forward is the one thing the tool ever does in a checkout it does not own. `vsdd release` moves
the release branch the same way in local mode ([[command:release]]).

The mechanics of the built local delivery, stated once: the merge commit's message is `<id>: <title>`, a
blank line and the `Factory-Story: <id>` trailer, and nothing else — no squashed message and no
attribution line is carried over, and `pre-merge-commit` never runs. The delivery holds the file lock
`.factory/local/deliver.lock` around the merge, the branch move and the conflict merge-in. From the
merge commit until the event that follows the record an intent sits at `.factory/local/delivery/<story>.json` (`story`, `run`,
`branch`, `old`, `new`, `head`, `patch_id`, `at`); a delivery that finds one adopts the commit it names
when that commit sits on the target and carries the trailer, and otherwise deletes the intent and merges
again — with the intent lost, a commit in `<base>..<target>` whose trailer names the story is adopted,
and an empty merge with none is refused. After the record the story worktree is removed and the story
branch is deleted while it still sits at the delivered commit: a squashed branch is unmerged to git, so
the deletion is `git update-ref -d` and asks no merged check; a branch that moved is kept. Text that
reaches a tracked record or a decision packet is project-relative (`.worktrees/<story>`,
`.worktrees/_integration`, `.factory/local/jobs/<key>.log`), and the person's checkout is named "the main
checkout"; only the command's own output may stay absolute. A story worktree with a merge in progress is
answered `conflict` again before the clean-worktree check, so a repair step that died is simply run again.

The delivery tests cover, in local mode: the target branch checked out in the person's checkout and clean;
an uncommitted change the merge would overwrite and one it does not touch; checked
out nowhere; and moved by a person between step 1 and step 2.

## Who may call it

`clerk` ("deliver-<n>: clerk running `vsdd story deliver`").

## Writes

"The pull request (with the story trailer), the merge with the head-commit match, the `pr.created` and
`pr.merged` events, the story's delivery closure, which is what makes the story done"
([[record:closure]], [[topic:event-log]]); worktree removal via the worktree library
([[topic:worktrees]]).

## Output, exit behaviour and messages

"Delivery data with `diff_patch`" for the range from the reviewed commit to the head
([[schema:delivery-data]]). Its `state` is one of:

- `merged`;
- `awaiting_merge`: "a person must approve; the checkpoint opens a `merge` decision with the link, and once
  it is approved the next `vsdd story deliver` for the story merges" ([[topic:governed-delivery]]); in
  local mode `pr` is empty, and an approval counts for the patch it was given for;
- `queued`: the host accepted the merge and has not made it; no decision opens; the next delivery
  adopts it;
- `ci_failed`, `conflict`;
- `review_stale`: "the story's patch changed since the converged review";
- `refused`: something under "What it refuses" does not hold, named in `error`;
- `checkout_dirty`: local mode only, as above. The workflow ends `blocked` with the `error` line as its
  summary, and no decision opens the first time ([[topic:human-stops]]): the checkpoint reads the
  closure's last delivery `state` with its `detail` and `needs_person`, the `stuck` packet quotes them
  when the story stops making progress, and running the story again once the checkout is clean delivers
  it.

`ok` is whether the command ran and reached a state the script acts on: `merged`, `awaiting_merge`,
`queued`, `ci_failed`, `conflict`, `review_stale` are `ok: true` (each starts the delivery repair
loop's next move, [[topic:story-script]]); `refused`, `checkout_dirty` and an empty `state` are
`ok: false`. The schema's one-line rule:
[[schema:delivery-data]].

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. Package F3 adds two sections to the pull request body: "Rollback", in every
pull request of every project, and "Feature flags", for a story that names a flag
([[topic:flag-lifecycle]]). A flag adds no refusal and no wait to this command.

## Team use (decision D33; built when the build widens)

Not on the thin slice path, and local mode is untouched. In `pr` mode the host is reached through one
module, which opens, reads, merges and closes a pull request and answers whether it can serve a remote,
and, for `vsdd doctor`, whether a branch is protected, a read-only question that package T1 adds
([[command:doctor]], "The integration and release branches").
Nothing else in the tool names the host's tool, and no configuration key names the module.

With team use on or off: the branch is pushed under its own name to the remote of its target, never
to an upstream ref (T-REMOTE); commits that arrived on it are brought in, where T-BRANCH's `runs`
cell has the remote asked, and a push of it is judged by a fetch, not by its exit status (T-BRANCH); a branch that holds a hand commit is never rebased or forced; and where this
file says `--force-with-lease`, the lease names the head the tool expects (T-NEVER). The closure gains
`delivery.pushed`, `delivery.merged_by`, `delivery.landed` and `delivery.hand_commits`, and the result
gains the state `queued`; on a team it syncs first and refuses a story whose claim this clone does
not hold (T-DELIVERY).

The checks are [[table:team-delivery-checks]] and [[table:sync-checks]].
