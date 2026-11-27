---
kind: config
id: spikes
package: S1
sources: [state.md#2.12, BLUEPRINT.md#4.12, BLUEPRINT.md#6, decisions.md#D34]
---
# [spikes]

Keys and defaults belong to the pipeline and hooks designs. Per-day and named-spike counts are enforced by
`vsdd spike open`; the time box by the hook runner. See [[topic:spikes]]. Keys, types and defaults:
[[table:config-keys]].

## Zero: agents start no spikes (decision D34)

`0` is a legal value of `per_step` and of `per_run`; a negative value is a configuration error, and every
other key of this section is at least 1. The two keys bound the spikes that agents ask for. With
`per_step` at 0 no workflow step is served a spike; with `per_run` at 0 no agent is, in a workflow or
outside one. Two things enforce it, as they enforce every value of these keys ([[table:limits]]):

- the wrapper, for a step that returns `needs_spike`: the step ends `blocked` with the kind
  `spike_limit` ([[topic:prelude-steps]]), and the checkpoint opens the `blocked` decision with that
  reason ([[topic:human-stops]]);
- `vsdd spike open`, the backstop: with `per_run` at 0 it refuses, with the same reason, the two
  entrances an agent uses, which are `--step` and `--question-file` ([[command:spike-open]]).
  An agent whose request is refused with `spike_limit` carries on without the spike, and says in its
  result what it could not settle.

A spike a person starts is not counted against `per_step` or `per_run`, at any value. That is the
entrance of the `spike` workflow a person types, `vsdd spike open --run <id>` with or without `--name`
([[workflow:spike]], [[topic:named-spikes]]). `per_day`, `max_open` and the time box bound it as before.
So a project with both keys at 0 still runs the spikes its people ask for, the `open-spike` choice of a
`spike_limit` decision among them.

## Retention (`spikes.retain_days`)

A spike worktree is removed once its entry is recorded and `spikes.retain_days` have passed, or its
asking story is delivered; never while the entry is open; one with changes is kept and listed; the
branch is kept. What removes it, and when, is in [[topic:worktrees]].
