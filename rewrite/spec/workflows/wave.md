---
kind: workflow
id: wave
package: W3
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.2, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `wave`

Builds one wave: delivers its stories in parallel, then runs the wave gate to convergence.

Arguments: `wave` (default: the next open wave), `repo`. Preconditions: the plan is ready; the
baseline check passed; every earlier wave is closed; `[commands]` is configured
([[table:preconditions]]). Script skeleton: [[topic:wave-script]].

## Stages in order

### survey

- Step and agent: `survey`, clerk.
- Given: wave id or none.
- Returns: survey; each story of the wave with its position, worktree, criticality, flags and any
  settled decision.
- Gate: preconditions — the specification is approved, the plan is ready, the baseline check passed,
  every earlier wave is closed, `[commands]` is configured.

### stories

- Step and agent: `story` as a child through `runStories()` ([[topic:prelude-run-stories]]), one per
  story that is not delivered and not waiting on an open decision, all in parallel. A unit's
  `deferred` is a list of findings, never a mark on the story: the script starts every unit that is
  not `delivered` and not waiting on an open decision.
- Given: the unit from the survey.
- Returns: story result.
- Gate: none here. If the run could not start every story (story or agent limit), checkpoint and
  return `partial`.

### gate

- Step and agent: `integration-r<k>`: clerk running `vsdd gate wave`
  ([[command:gate-wave]]), which for a UI wave runs the UI check as part of the same job. Then in
  parallel: `review-adversary-l1-p<k>`, adversary (reviewer); `review-security-reviewer-l1-p<k>`,
  security-reviewer (reviewer), when the wave has critical, high or security stories;
  `review-holdout-b<i>-l1-p<k>`, holdout-evaluator (reviewer), one per batch of up to
  `holdout.batch` (12) scenarios; for UI waves `review-ui-reviewer-l1-p<k>`, ui-reviewer
  (reviewer). The review loop is loop 1: the pass is the only number that moves.
- Given: integration worktree, commit range of the wave, story ids, the gate's `diff_patch`, findings
  deferred by the story reviews, claims. The findings deferred by the story reviews are keys to
  account for, and for one that is not walled the gate's lenses are also given the owner and the
  title it came with; a finding that is still there keeps that owner (the wave's fix story is of
  the kind the owner builds).
- Returns: wave gate data; review data; holdout data.
- Gate: `converge()` at the `wave` perimeter returns `converged` ([[topic:convergence]]).

### fix (inside the gate loop)

- Step and agent: `new-fix-r<k>`: clerk running `vsdd story new-fix`
  ([[command:story-new-fix]]), which writes the fix stories and admits each. Then `story` as a child
  for each fix story, through `runStories()` and its reserve check.
- Given: the round number.
- Returns: units; story results.
- Gate: every open finding is claimed fixed; the commit is the delivered fix story's `merged_sha`,
  and empty when its fix story was not delivered — an undelivered fix story's finding comes back
  in the next round's claims.
- A fix story's dispute has no channel at this gate in 1.0: the script claims every open finding
  fixed with the delivered story's commit, so the arbiter rules on what the reviewers still uphold
  and can dismiss nothing as disputed; a finding upheld at the cap goes to a person.

### close

- Step and agent: `close`, clerk (`close-2` only when it printed nothing once; a close that refuses with an error of its own is an answer: the run ends `failed` with the checkpoint's reason kept whole after the summary).
- Given: run id.
- Returns: close.
- Gate: the command closes the wave only if the evidence supports it.

## Details

- What `vsdd gate wave` measures, what `--settle` moves and what a failed gate carries are
  [[command:gate-wave]]; the script reads the keys [[topic:wave-script]] names.
- When the measured gate fails, its output already carries the fix units, so no separate `new-fix`
  clerk is needed in that case. When everything left in the wave waits on decisions the run returns
  `needs_human` and the route names them.
- From the second round, reviews are scoped to the fix commits and the claims, and scenarios are
  re-run only if a fix changed product source.
- Scenario scores become findings as [[topic:holdout-findings]] fixes them.
- A wave-level demo is not part of the gate. It can be switched on in project configuration.
- In a multi-repository project the gate, its rounds and its integration worktree are per repository
  ([[topic:multi-repo]]).

## Starting again and limits

Where a re-entered run starts is the survey's answer alone: the script starts the units the survey
lists, by each unit's position, and the gate loop counts the survey's `rounds_used` against the
cap. While a person's `direct` on the frame's `finding.<W>` decision stands, the survey answers
`config.revise` with the note and `rounds_used` at most the cap less one; the note reaches every
review, and the pass it buys skips the arbiter. Until then a run that starts with `rounds_used` at
the cap makes no pass and ends `blocked`, `cap`. A fix round that delivered nothing leaves the
head where it was: a further pass has no round for the tool to answer, so the run ends `partial`,
its summary naming the round and a child's summary, and the same command typed again asks the
survey, which reads the stored round.

- Stories the gate still lists in `pending` end the run `partial` ("Stories not yet delivered:
  <ids>."); a fix round that did not fit beside the close reserve ends it `partial` ("A fix round
  for <wave> did not fit in this run."); the agent budget spent in a review ends it `partial`
  ("The agent budget of this run is spent."). Each remedy is the same command typed again.
- A fix story this wave's own rounds admitted that waits on a person (named in the survey's
  `config.frame.fix_stories`, its unit's `blocked.open` true) leaves the gate nothing to measure:
  once the runnable units are started the run asks no gate, records no round and ends `blocked`
  (over the checkpoint's `partial`), the decision in its `decisions`, the summary "the fix story
  <id> waits on <decision>".

A wave names no advisory finding of an earlier pass that a later pass did not raise again: a
converged wave opens no decision and its closure keeps the last pass's verdict alone (a limit of
1.0; ORCH-770).

## Waves and open decisions

One rule, written here, in the route table ([[table:routes]]) and in [[topic:human-stops]].

- A story that waits on its own decision (`finding.<story>`, `merge.<story>`, `spec-gap`,
  `blocked.<story>`) does not hold its wave: `--settle` moves it, with its dependents, to a later or
  trailing wave, the wave gates and closes without it, and the next wave starts with every story that
  does not depend on it.
- A wave whose own gate waits on a decision (`finding.<wave>`, opened when the gate loop reached its
  cap) is not closed, and no later wave starts, because nothing more should be built on an
  integration head that has failed its gate. The route's first answer is then "human" with that
  decision; it does not return `wave` for a survey that would refuse.

The survey precondition "every earlier wave is closed" and the route's "could run" test are one
function. A scenario test holds the second case: a wave gate at its cap gives a route of "human" with
that decision on the first try.

## Ends

`done` (next is the next wave or `verify`); `partial`; or `needs_human` with decisions queued. The
return value is a workflow result ([[schema:workflow-result]]); the last step is a clerk running
`vsdd checkpoint wave --run <id>` ([[command:checkpoint]]).

## Feature flags (decision D31; built when the build widens)

`vsdd gate wave` runs one more check, `flags` ([[command:gate-wave]]), and the product the reviewers and
the evaluator are given is started with the live temporary flags on ([[topic:flag-lifecycle]]).

## Team use (decision D33; built when the build widens)

Not on the thin slice path. The stories of one wave can be held by different clones. This run claims
the free ones it can start and leaves the others free, returns `partial` when only stories held
elsewhere are left, and runs the gate once they are in. The gate's review accounts for each hand commit
in the wave's range ([[table:team-delivery-more-checks]], T-WAVE; [[table:team-delivery-checks]],
T-ITEMS). The pending stories' stop names
each story with its holder (a claim that does not read is named so, in the gate's words); while the
stories held elsewhere cover the pending list, the run's `next` is a person's.
