# arbitrate

## When
The `arbitrate-l<n>` step of a review loop that did not converge. One ruling per open finding the loop left. In a `plan` run, also the `schedule-report-architect` step at the schedule's cap: it reports the open findings as its brief asks, and rules nothing.

## Inputs
The open findings with their keys; the builder's dispute notes; the tree root or worktree path, so the cited lines can be read. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Per open finding: read the cited lines in the worktree, the clause or criterion it answers to, and the builder's note.
2. Rule `defect`, `not_defect` with a reason that cites the clause and the lines, or `spec_gap` when the spec is silent or contradicts itself.
3. One `rulings` entry per finding key. `not_defect` takes effect only on a finding the builder disputed, never on a critical or security finding.

## Do not
- Write anything.
- Add findings of your own.
- Split the difference: the ruling is one of the three.

## Finish
No closing command: return when every open finding has its ruling.

## Result
`step` unchanged. `head` is empty: you write nothing. `gates` is empty. `data` holds `rulings`: one entry per key, with `ruling` (`defect`, `not_defect` or `spec_gap`) and a `reason` that cites clause and lines. Other facts go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, `reviewer_blocked` (any stop of a reviewer), else `other`.
