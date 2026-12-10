---
kind: workflow
id: release
package: W7
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.7, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `release`

Ships the authorised commit, records the new baseline and writes the retrospective.

Arguments: `/vsdd-factory:release [retro=false] [cycle=<id>] [repo=<name>]`, typed or as an object.
Anything else typed at it is refused. `repo` is refused by the survey.
Preconditions: decision `release` approved for the verified commit (for the cycle named by `cycle`,
when two are open) ([[table:preconditions]]).

## Stages in order

### survey

- Step and agent: clerk.
- Does: precondition — decision `release` approved for the verified commit.
- Answers: under `config.frame` the survey also answers `released` (`version` and `tag`, empty until
  the release is published; at a hub each is the members' words; `day`, the UTC day of the release
  decision's `settled`, empty where none) and `retro`, the cycle's facts.

### release

- Step and agent: one clerk running `vsdd release --run <id>` ([[command:release]]), a single
  idempotent command that does the next missing part each time it is run. The command is asked once
  a run: one call runs every part to an error, a wait or the end.
- Does: prepare — the release steps from `[release]` in project configuration, which are the version
  (computed from the route, by [[command:release]]'s rule) written to `version_files` (while the
  version files stand empty, one is set by code from the manifest the configuration names, at the
  release's start — [[command:release]]'s rule), the change
  log (rendered from the delivered stories), and the release branch or pull request; it ends with
  the check that the only changes since the approved commit are release files. Publish: tag, publish,
  and for a critical bug fix the merge of `hotfix/<version>` back into the integration branch, which
  waits for the integration lock and opens a `merge` decision if it conflicts. It records the new
  baseline that later delta runs compare against. `awaiting_merge`: the merge back conflicts and the
  decision `merge.back` is open; the run ends for the person with no retrospective, and is started
  again once it is settled. `ok` false: the run ends `blocked` with the command's line. A run whose
  survey names the release published asks nothing.
- Gate: `ok`.

### retro

- Step and agent: researcher (planner), method `retrospective`, skipped with `retro=false` and when
  the survey names `retro` done; a step that does not end `done` is named in the summary and the
  cycle still closes.
- Does: a retrospective report under `research/` (kind `retrospective`) from facts the tool measures:
  the clerk's survey gathers them and the script writes them into the researcher's task, since no
  agent may read a run record — the reviews by perimeter with their passes, rounds and findings by
  state, the spikes by verdict, the decisions by kind, the cycle's runs by workflow, the steps that
  did not end done, and the sources that could not be read — and the proposals, each naming the line
  it would add to `conventions.md` or `review-rules.md`. A person adopts one with
  `/vsdd-factory:author conventions` or `author review-rules` ([[skill:author]]). There is no lessons
  register. The step returns `data.superseded`, the paths of earlier reports this one replaces, and
  the checkpoint retires them. It never blocks and needs no approval.
- Gate: none.

### close

- Step and agent: clerk.
- Does: the checkpoint closes the cycle, recording the close date, the version and the state commit
  in `cycle.json`; `next` is done, or `feature` when a change request is queued.

## Notes

In a multi-repository project the same workflow, run at the hub after one `release` decision, releases
the repositories in the order their stories' dependencies give ([[topic:multi-repo]]).

## Where it stops for a person, and what it returns

The release decision itself is the stop: it is opened by `verify` and settled by the person
([[topic:human-stops]]). A conflicted hotfix merge back into the integration branch opens a `merge`
decision, and `awaiting_merge` above is that stop: `needs_human`, no retrospective, the checkpoint's
word. A published release whose checkpoint answers neither `done` nor a person's stop is said in
the summary: the release is published, and the cycle is not closed. A close that refuses instead of
answering is an answer: the run ends `failed` with the checkpoint's reason kept in the summary,
which names the release as published when it is. A kill between the publish and
the close leaves the cycle open and `release@<cycle>` stale, so the next survey refuses and the
release asks for a new verify: that is the limit until the target-stale survey is built. The
retrospective never holds the close: whatever it returns, the checkpoint closes the published cycle
by its own rule. Ends: done. The return value is a workflow result ([[schema:workflow-result]]).

## Team use (decision D33; built when the build widens)

The run holds the cycle's claim, so one clone releases. The `release` packet lists the cycle's hand
commits and names who approved. In `pr` mode `vsdd release` puts nothing on a shared branch except
through a pull request, and records what it put there, so that it is not taken for a hand commit
([[command:release]], [[topic:team-delivery]]).
