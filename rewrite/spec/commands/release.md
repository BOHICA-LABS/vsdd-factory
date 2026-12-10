---
kind: command
id: release
package: G7
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.7]
---

# `vsdd release`

One idempotent command that prepares and then publishes a release; the only route onto the release branch.

## Syntax

`vsdd release --run <id>`. A job command ([[topic:long-commands]]); the job is keyed by the cycle,
and a result made for another run is not served: the command attaches again. Each landing the cycle
has (two; a hotfix three) adds one `delivery.ci_wait_minutes` to the job's run-time limit in `pr`
mode.

## What it does

"One idempotent command that does the next missing part" each time it is run. The parts are measured
from git and the closure, never remembered; a part not done does its writes. In the order they run:

| Part | Done when, measured | Else it |
|---|---|---|
| `commit` | the tool's branch `release-<version>` (or `release.commit`) names a commit with one parent, the approved commit, whose diff is within the release files and whose version files read the version | the release commit, made in a detached worktree: the version files, the change log, one commit `Release <version>`; the branch, pushed in `pr` mode |
| `release_branch` | the release commit is in `branches.release`; where `branches.release` is the target branch, the part is done and `target` moves it; a hotfix whose release branch is no ancestor leaves it, with a note | the branch landed: created when absent, or a fast-forward from the head read, or a merge |
| `tag` | `refs/tags/<tag>^{commit}` is the release commit (on the remote too, in `pr` mode) | the annotated tag `Release <version>`, pushed in `pr` mode; never moved |
| `page` | `local` mode, `release.github_release` false, or `release.page` set in the closure | the host's release page made at the tag, the change log's section its notes, the url recorded in the closure as `release.page` (REL-5) |
| `publish` | each `release.publish` command is in the closure's `release.published` | each command in order, in a detached tree at the release commit, recorded after exit 0 |
| `baseline` | the standing record's head is the release commit; or an older line, its note written | the standing release baseline created and replaced ([[record:baseline]]) |
| `merge_back` | no hotfix; or the release commit is in `branches.integration`, or `merge.back` settled `rejected` | the integration branch landed; a conflict opens `merge.back@<cycle>` and waits |
| `target` | the release commit is in the target branch | the target branch landed, last of the moves |
| `published` | the closure's top-level `version` and `tag` | they are written; the tool's `release-<version>` branch is removed from its checkout when the target holds the release |

Prepare is the first two parts (`commit`, `release_branch`); publish is the rest.

The version (decision D4): a hotfix cycle takes its id's; otherwise the base — the highest released
version, else the first version file's value at the approved commit, else `0.0.0` — raised by the
route: `standard` raises the second number (or the only one) and zeroes the later ones; `trivial`,
`bugfix`, `hotfix` and no route raise the last; another route is refused. A first release (no
baseline, none released) whose file holds a version above `0.0.0` takes it as it stands. No release is
a major, and no version is named by a person. The tag is `release.tag_format` with `{version}` once,
valid by `git check-ref-format`.

At the release's start, while `release.version_files` stands empty — the list `vsdd init` writes —
the tool sets it by code from the manifest the configuration's `paths.manifests` names, of a kind
the release's own readers can write (`pyproject.toml` `project.version`, `Cargo.toml`
`package.version`, `package.json` `version`): the commit and every release after it write the
manifest's version (the same detection runs at the toolchain's application,
[[table:config-keys]]'s `release.version_files` row). A manifest whose version is dynamic, or two
candidates, or a manifest that is no UTF-8 text at the approved commit, set nothing and say
why — the release's `notes` hold the why, and the toolchain's plan
says it where the answer is not one. A value a person set is never replaced; a list a person
emptied reads as unset, the by-code set's own ground, until a value of it stands again. At a hub
nothing is set by code: the version files are a person's to name, per member. Nothing is set by
code before a first release — the first release's version is not taken from a manifest by code —
and a manifest whose version stands above the version the release computes is left alone, the why
said once: no file of a person's is written down by a key they did not set.

Survey precondition: "decision `release` approved for the verified commit (for the cycle named by `cycle`,
when two are open)". The approval (decision D2): published, the answer at once; begun and started
(`release.approved` set, and a release commit of its own on disk), the decision's stored `approved` is
enough and the release goes on from the recorded commit, although the target's move makes the decision
read `stale`; begun with nothing yet made from the approval, and not begun, the decision reads
`approved` and the target's head is its digest. A survey between the target's move and the close reads
`stale`, and the route names `verify`; the next approval finds the release published, and the cycle closes.

In local delivery mode the release branch, and the merge of a hotfix back into the integration branch,
are moved the way local delivery moves the integration branch: the merge is made in the integration
worktree under the one hold of the delivery lock, and handed to the branch, with a fast-forward where
the branch is checked out ([[command:story-deliver]]). `governed.measure` is not called: the `release`
decision is the person's word, and a hotfix's stories were governed when each was delivered.

## States

`published` when every part is done; `awaiting_merge` with `ok` true while `merge.back@<cycle>` is
open; `""` with `ok` false when a part failed or the command could not measure; `pending` while the
job runs. Kills between writes are safe: a second run measures, adopts the branch, pushes again,
and records once ([[topic:long-commands]]).

## Refusals

A refusal is one line ending `; then run /vsdd-factory:release again` (the approval lines have their
own remedy). The seven, by their causes: M-APPROVE `release@<c> is <status>: vsdd decide release@<c>
approve`, and for `stale`, `revise` and a target that is not at the approved commit, `...: run
/vsdd-factory:verify`; M-TAG, `tag <tag> is at <h>, not at the release commit <r>: remove it (git tag
-d <tag>) if it is no release`; M-BRANCH, `<branch> holds commits this release did not make: remove it
(git branch -D <branch>)`; M-DIRTY, `the checkout that holds <b> has changes the release would
overwrite: commit or stash them`; M-CONFLICT, `release <V> does not merge into <b>: merge it by hand
(git merge <W>, or the pull request <url>); then run /vsdd-factory:release again; the merge runs in
your own terminal`; M-PUBLISH, `publish command <n> failed (exit <k>): <text>;
log: <log>`; M-FILE, `<path>: <why>: set release.version_files` — a version file's faults, and the
change log's, name `set release.version_files`; the tag format's own faults name
`set release.tag_format`. Before any part is written, the
release files, the tag format and the change log's path are checked, and M-FILE is answered.
Beside the seven, the staging, the release commit, the tag and the landing can be refused by the
delivery's git environment strip — a dropped git variable whose name no shell can unset, so that no
git child was started (co-final-product-277-r4-C1-1). That sentence is built in one place and is
interpolated unframed: `… unset it in the shell the factory was started from, then deliver again;
log: <log>` stands inside the refusal beside the release's own remedy, and the line still ends
`; then run /vsdd-factory:release again`.

## Who may call it

`clerk` ("One clerk running `vsdd release --run <id>`").

## Writes

Version files, the change log, the tag, the publish commands, the hotfix merge-back, the new baseline
record, the release closure. One of the two governed merge routes ([[topic:governed-delivery]]).

The change log's story section is one line a delivered story of the cycle, `- <title> (<id>)`: the stories
row reads the delivery record, so a story whose delivery record says merged with its `merged_sha` beside
it takes its line although its closure stands open at position ready — a frame's child story, a
verify's or a wave's fix story. A story the cycle descoped, no merge recorded, takes no delivered line: it
is named apart, after the delivered ones, `- descoped: <title> (<id>)`. Until the frame's checkpoint
closes it, the child's own closure record stays open; the status, the list and coverage already read the
story as delivered.

The change log's day is the UTC day of the approval — the release decision's `settled` — whatever zone
the machine keeps. The release's retrospective is named with that same day, handed to its writer by the
release workflow's task. In a single project the closure's `release` table holds `done` (`version`
and `tag`) too, written by the last part beside the top-level `version` and `tag`; at a hub it is the
member's `release.repos.<name>` that holds its own.

## Output and failure cases

`{ok, error, state, version, tag}` ([[schema:release-result]]). The checkpoint of `release` closes the cycle,
"recording the close date, the version and the state commit in `cycle.json`; `next` is done, or `feature`
when a change request is queued".

## Feature flags (decision D31; built when the build widens)

The change log gets one line for each flag the release turns on or removes ([[topic:flag-lifecycle]]);
`RF.SECTIONS`' rows are the change log's line-makers, and the flags row is a later one.

## Team use (decision D33; built when the build widens)

In `pr` mode the command moves no shared branch by a push of its own. The release branch is pushed to
carry the release commit; the release branch's landing into a shared branch, and the merge of
`hotfix/<version>` back into the integration branch, each go through a pull request that the delivery's
host module opens and merges ([[command:story-deliver]]): a repository set up as decision D33 expects
refuses a direct push to those branches. The integration lock named above is a file lock on one clone;
what orders two clones is the host's merge. The command records in the `release` closure each commit
and pull request it puts on a target branch, so the hand-commit check does not count them
([[table:team-delivery-more-checks]], T-NEVER; [[table:team-delivery-checks]], T-NOTICE).

The host's release page (REL-5): in `pr` mode, after the tag is pushed, the command makes the page at
that tag through the delivery's host module, titled `Release <version>` with the change log's section
as its notes, and records the page's url in the closure as `release.page`. With
`release.github_release` false the page is skipped; a page the module cannot name is the part's error,
with the remedy of running the release again. In `local` mode no page is made.

## At a hub

At a hub the command releases every member with a delivered story in the cycle, in dependency order,
as one job; each member's release is the single project's, run in the member's home with the hub's
approval (decision D6). The order reads the `depends_on` of every delivered story of the cycle, each
id mapped to the member its story's `repo` names: a member is placed after the members of the stories
its delivered stories depend on; a dependency on a story of the member itself, on a story not
delivered in the cycle, on a story whose `repo` names no member, or on an unknown id holds nothing
back; members that wait on each other, directly or through other members, are released together as
one group, in the closures' order, since no order inside such a group keeps every dependency; of the
groups that wait on no member still to be released, the one whose first member stands earliest in
the closures' order goes next. So the members stand in the closures' order (the order of the closure
records' names) wherever that order keeps every dependency between groups and holds every group
together. The approval binds the one
hub head, `SH.head_of(SH.hub_heads(...))`, which
the `verify` close wrote as `release@<c>`'s digest; a member's approved commit comes from the heads
read with the digest (`release.heads`), and a member whose branch has moved since reads `stale`
(M-APPROVE). Every member's refusals are answered before any part is written — the approval, each
member's version files and tag format, and, for a member whose view delivers by `pr` with
`release.github_release` true, the release-page refusal. Each member's parts run to its own closure
object `release.repos.<name>`, whose `done` is written by that member's last part alone; the
closure's top-level `version` and `tag` — the members' words, `<name>-<version>` and `<name>-<tag>`
joined by single spaces — are written in one write after the last member. The job's run-time limit is
`limits.gate_minutes` plus, for each member whose view delivers by `pr`, that member's own
`delivery.ci_wait_minutes` twice. Once a member's branch has moved and no new approval stands, the
decision reads `stale`, as it does in a single project, and a survey names `verify`; the next
approval finds the members done and goes on with the rest. A failing member ends the call `ok` false
with `error` `<name>: <its line>`, the members already done keeping their words and the top level
absent; the next call goes on at the first part not done, each member measured by its own `done`.
With no member a delivered story, the answer names the remedy: deliver a story of the cycle at a
member, then run /vsdd-factory:release again. A descoped story does not make a member released: a
member whose every story of the cycle was descoped is released by none and gets no tag and no
change log of its own, and where every member's stories were descoped the answer names the remedy.
A hotfix cycle at a hub is not built in this release (it
answers `a hotfix cycle at a hub is not built in this release`), the walk refuses it before any
workflow is served for the cycle at the hub — a cycle of another kind whose route is `hotfix` walks
and releases as any cycle of its kind does — and the hotfix opening at a hub answers the base's M5
and queues the request, so no hotfix cycle is built that the command then refuses (HR-8), and
`--repo` is no option here. The
change log of a member carries the delivered stories whose `repo` is that member, and, apart, the
descoped ones whose `repo` is that member ([[topic:flag-lifecycle]]); the flags rows of the change
log are made per member in the same pass.
