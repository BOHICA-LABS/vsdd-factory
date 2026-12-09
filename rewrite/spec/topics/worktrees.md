---
kind: topic
id: worktrees
package: S3
sources: [packaging.md#2.10, state.md#2.16, state.md#2.17, BLUEPRINT.md#4.1, BLUEPRINT.md#4.6]
---

# The worktree library

"(library, no subcommand) worktrees. One library, used by `vsdd survey` (create the story's worktree and
branch, or return the existing one), by the two commands that admit a story written after the survey
(`vsdd gate plan --story`, `vsdd story new-fix`), and by `vsdd story deliver` (verify the head, remove the
worktree). One creator, so paths cannot disagree. It is built in package S3."

"`vsdd pr-merge`, `vsdd worktree`, `vsdd cache` and `vsdd record-test` do not exist. Merging is a library
function inside `story deliver`. Worktree creation is one library used by `survey` and by the two admission
commands, so there is one merge route and one creator of worktrees."

Paths, from the blueprint's name table:

- `.worktrees/<story-id>/` for a story
- `.worktrees/_integration/` for wave and release gates (`.worktrees/_integration/<repo>/` in a hub)
- `.worktrees/spike-<name>/` for a named spike
- quick spikes use a platform worktree

## How a call's place is read

The hooks judge a tool call by the place its path names: a path under `.worktrees/<id>/` is that
story's worktree. The place is asked of the path as spelled, of the path re-spelled under the
root's own spelling, and, where both name nothing, of both sides resolved; the asking is
`vsdd.project.detect`'s. The root the questions are asked under is found the same way, and the
link's target text is not read: where the asked path lies below the walk's stop as spelled, the
root is the nearest ancestor of the stop, as spelled, that is the same place as the stop leads
to — the stop a link, or its spelling running through a link above it — and where no ancestor is
the place, the walk's stop, which holds the project's state, stands. At a hub,
a link inside a member's story worktree to the hub's root or to a folder above it — spelled
plainly or relatively, with a trailing separator or a dot part, a `..` behind another link, or a
chain of links — roots the
walk at the hub, and the place as spelled under it is the caller's own worktree's, so the forms
through the link get no permit, at a hub as in a single project (the ruling on
co-final-product-257-r2-C1-1; fix-worktree-by-place-r2-C2-1 and ORCH-1766 closed at a hub,
ORCH-1064). Where symbolic links enter, one measured rule stands: the holder a
question names — the slot `.worktrees/<first part>/`, with the member repository appended for
`_integration/<repo>/` — is taken by its spelling only where its resolved place is the spelled one
(`realpath(holder) == realpath(root)/.worktrees/<holder parts>`). Where the comparison fails — a
slot that is itself a symbolic link, or `.worktrees/` a link that leads out of the project — no
worktree is named by the spelling and the resolved question answers alone: the real worktree for a
slot that leads to one, none for a slot that leads out of the project. Of two answers the narrower
stands, in either spelling of the root. The consequence is ruled: a real worktree under a
`.worktrees/` that is a link out of the project names none by its place under the root, and its
story rows are refused as project code (`write-scopes/story_only`), not granted by the worktree's
spelling. The library question `containing_worktree` keeps naming the holder by its spelling.

Branches. `story/<id>`, `spike/<name>`, and `hotfix/<version>` for a critical fix cut from a release tag;
the integration and release branch names come from `[branches]` in the project configuration.

Creation. Story worktrees have one creator, `worktrees.create_story`; the named spike's worktree has
one too: `spike open --name` makes it through `worktrees.create_spike(root, name, branch, base, repo="")` —
the branch at the commit the ledger stored, idempotent as `create_story`, with its `WorktreeError`
codes `occupied`, `branch_mismatch`, `git` and `not_permitted` (no descent is checked: the base is
the stored ref). Every creator, the integration setter and the removal take `repo=""`: at a hub the
git runs in the member's checkout and the worktree stands under the hub's `.worktrees` (a member's
story branch checked out of the member's git, its path excluded on the hub), and a call that names
no member at a hub is `WorktreeError("hub")` — the `CODES` gained `hub` for it. A quick spike's
worktree stays the hub repository's: no member code, and it reads the members by path.

Removal. Story worktrees are removed by [[command:story-deliver]] at the merge. `status --fix` "removes
spike worktrees past retention and worktrees of delivered stories" ([[command:status]]). The retention
rule: "the ledger entry lists the worktree and branch; `vsdd checkpoint` and `vsdd status --fix` remove
spike worktrees older than `spikes.retain_days` (14) and those whose asking unit is delivered; the branch
`spike/<name>` of a named spike is kept until the spike is closed" ([[config:spikes]]).

Admission creates the branch and worktree together, with this library and under the run's lock
([[command:gate-plan]], [[command:story-new-fix]], [[topic:story-admission]]).

## The base of a story branch

A story branch is cut from the head of the branch the story will be delivered to, read at the moment the
branch is created. That target is the integration branch (in `pr` mode its remote head after a fetch), or in
a hotfix cycle `hotfix/<version>`, which the library creates at the release tag the cycle's `baseline` names
when the cycle's first story is admitted. In `pr` mode the fetch takes its remote from the target branch's
upstream and never names a remote in code; an upstream whose ref is not the target branch, and a missing
upstream with zero or several remotes, are refused with the branch and the git command that corrects them.
Admission records the target branch and that commit as `delivery.branch` and `delivery.base` in the story's
closure record ([[record:closure]]) when it creates the branch; the commit is the `base` of the story unit
([[schema:story-unit]]). The descent check every gate and
delivery make, the red gate's comparison report and the green gate's diff all use the recorded commit, never
a branch name, so stories delivered meanwhile do not change what a story is measured against.

## The integration worktree

`.worktrees/_integration/` is always on a detached head, because the integration branch is normally checked
out in the person's own checkout and git checks a branch out in one worktree only. Each command that uses it
(the wave and release gates, and local delivery in [[command:story-deliver]]) first sets it to the commit it
needs; the maintain survey at a member makes it, at the member's integration head, when it is absent
([[topic:survey-at-a-hub]]). Nothing but local delivery ever moves a branch from it.

## Team use (decision D33; built when the build widens)

A story branch is created at a commit id, so git gives it no upstream. It is pushed under its own name
to the remote of the branch it will be delivered to, and no remote's name is in code. A fetch of a
target branch or of a story branch goes into its remote-tracking ref, never into a local branch
([[table:sync-checks]], T-REMOTE). A story branch that holds a hand commit is never rebased, and the
one push that may replace commits on the remote names the head it expects
([[table:team-delivery-more-checks]], T-NEVER).

`worktrees.target_of(root, config, cycle)` is the one target read a cycle's stories are cut from: a
hotfix cycle's `hotfix/<version>` — the branch made at the commit of the cycle's `baseline` tag when
absent — and `target_head`'s answer otherwise; the tag gone is `WorktreeError` of code `git` (plan
widen/wave-3/survey-build.md 3.5, D3). The hotfix head is read where the delivery moves the branch: in
local delivery the branch's own head, in pull-request delivery the remote head after a fetch, read by
the full ref name `refs/heads/<branch>`, and the local head only where the remote lacks the branch
(`git ls-remote --exit-code` reads so, exit 2); every other fault of the remote read is refused as
`target_head`'s — a remote that cannot be read is never answered by the local head standing in.
Beside the head, `worktrees.hotfix_target_with_ref(root, config, cycle)` answers the full ref name the
head was read at — the remote-tracking ref where the fetch laid it, the branch's own
`refs/heads/<branch>` where the remote lacks the branch or in local delivery — which is the ref the
verify close binds its release decision on (records/decision.md). Where the remote lacks the branch
and a remote-tracking ref left by an earlier fetch names the very commit the local head names, it
answers that remote-tracking ref: the name differs, the commit does not.
`worktrees.unit_tree`
answers, for `story`, the story's worktree; for `wave`, `verify` and `release`, the integration
worktree; for any other frame the project root; a workflow of no frame is `missing`.
`worktrees.remove_story` forces by default — the delivery's cleanup of a merged story's
worktree, which may hold modified or untracked files; a descope passes `force=False` and
takes only a clean worktree, leaving what a killed call left standing. This departs from plan
widen/wave-3/survey-build.md section 2's table, which promised the reverse; the departure is
the unit's, named in its round record (WR-survey-build-15).
