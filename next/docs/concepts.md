# Concepts

The method this plugin runs, and the words it uses for its parts. Written for
someone who has just installed the plugin; `docs/running-the-pipeline.md`
says how to drive the work day to day.

## The specification chain

Work moves through artifacts that hang together: a brief states what is
wanted, the specification set says what will be built about it, the plan cuts
the specification into stories and lays them into waves, and every story
carries a pointer to the specification part it serves. Each artifact is
typed, has an identifier, and is checked by a gate before the next one
consumes it; `vsdd validate` checks any artifact against its kind, and
`vsdd list` and `vsdd refs` show what is there and what links to it.

## Stories and waves

A story is one unit of delivery, small enough that one agent writes it, one
reviewer cycle converges on it, and one branch holds it. A wave is a set of
stories that are safe to run beside each other; the plan schedule layers the
waves so that what a story depends on lands first. Waves are delivered one
after another, and a wave's checks run on the integration head when its
stories are in.

## Tests before code

Product source is written only after the tests that will judge it exist and
fail for the right reason. The story's tests are written first, measured red
(`vsdd gate red` freezes them at that moment), and only then implemented.
Tests frozen at the red gate stay frozen for every other builder: the
evidence a story's wave shows is measured against the tests that existed
before the implementation did.

## Review and convergence

A story's implementation is reviewed by a reviewer agent that did not write
it, and every finding is either fixed or grounded — answered with evidence
from the tree. The round repeats until the reviewer's findings converge to
zero ungrounded, which the plan's convergence limits bound. Adversarial
review is the norm: security, UX and product standpoints review by default,
and the convergence rule keeps the round from spinning.

## Holdout scenarios

Before a plan is scheduled, a few scenarios are held out of the stories: the
behavior they cover is written, but no story is planned against them. When
the waves have run, the holdout scenarios are demonstrated against what
landed, which measures whether the specification said what it meant — the
stories could only satisfy what it wrote down.

The read walls judge a shell command by the words it types, not by the file
the shell finally opens. A word that climbs with `..` out of a symbolic link,
or a brace word such as `{a,b}`, is judged as typed, so it can reach a file
the agent's wall denies. The walls guard against a careless read; they are not
a sandbox.

## Spikes

A question that blocks work but cannot be answered by reading is opened as a
spike: a bounded task (`vsdd spike open`) whose session explores, records its
finding (`vsdd spike record`) and closes (`vsdd spike close`). A spike
exempts the tests-first rule while it runs, and its finding feeds the
decision or the specification part that asked for it.

## Glossary

- artifact — one typed document the factory keeps: a brief, a spec part, a
  story, a review report, a spike finding.
- brief — the first artifact of a cycle: what is wanted and why.
- cycle — one pass of the pipeline around a brief, from briefing to release.
- decision — a settled question, recorded with its choice and keys; `vsdd
  decide` records one.
- evidence — the measured output a gate reads: a red run, a green run, a
  coverage figure, a demo record.
- gate — a measured check a run must pass: red, green, spec, plan, wave,
  release, demo, ingest.
- run — one execution of one workflow, holding its own state and lock.
- story — the unit of delivery; a branch, a worktree, tests, an
  implementation, reviews and evidence.
- wave — a set of stories delivered together, and the checks run after it.
- worktree — the git worktree in which one story is written.
