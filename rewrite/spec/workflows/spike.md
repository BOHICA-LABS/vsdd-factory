---
kind: workflow
id: spike
package: W1
sources: [pipeline.md#2.3, pipeline.md#2.8, pipeline.md#2.9.12, BLUEPRINT.md#4.5, BLUEPRINT.md#6]
---

# `spike`

Runs one research spike for a person, or opens, advances or closes a named spike.

Arguments: `question`, `kind`, `ref`, or `open` / `close` with a name; `repo`. Preconditions: none
beyond the common one, and it takes no lock. It does need an initialised project: hooks are silent
before setup, so no bound could be enforced there, and the workflow answers "run
`/vsdd-factory:setup` first" ([[skill:setup]]). Because it takes no lock, it is available while any
other workflow runs. The spike protocol, its limits and the walls the runner inherits are defined in
[[topic:spikes]]; the wrapper that serves spike requests inside a workflow is
[[topic:prelude-run-spike]].

## Calls

| Call | Steps | Returns |
|---|---|---|
| `{question, kind?, ref?}`, or the text `<question>` | A survey that stores the question in the run record (it takes no lock), then one `runSpike()` call | The spike finding |
| `{open: name, question}`, or the text `open <name> -- <mission>` | The same survey; then one spike-runner step whose first command is `vsdd spike open --name <name> --run <id>` and whose last is `vsdd spike record --increment`. No clerk opens the entry | The ledger's current state and next action |
| `{close: name}`, or the text `close <name>` | One spike-runner step that writes the final finding and runs `vsdd spike close --name <name>` | The final finding |

The workflow needs an initialised project and says so when there is none.

## Notes

The asker recorded for the `spike` workflow is the main session; the survey stores the question it
was given as `--question-uri` ([[command:spike-open]]). The user's own `resume-spike` convention keeps
working in any repository and can resume a named spike, because the branch, worktree and ledger file
names are the same ([[topic:named-spikes]]). Named spikes are listed in the session briefing.

There is no spike skill: the slash command is this workflow, which calls the same `runSpike()`
function as the wrapper. The main session on its own judgment dispatches the spike agent directly —
in the platform probe the model never started a workflow unprompted.

## As built

The script is `workflows/spike.js`. Every row runs the survey first: the run id, the directories
and the tier come from nowhere else. The run's status is the finding's: a cached or refused
finding settles it, and the close records the word without moving it. The text grammar is closed
and the mission required: a bare `open <name>` is refused with "A named spike needs its mission,
or what to do in this session: /vsdd-factory:spike open <name> -- <mission>.", and everything
else typed is the question. Closing a name that is not open opens and closes an empty entry; the
result is `blocked` and says so, in the built wording of [[topic:prelude-run-spike]]. The close's
word — a refusal's reason, the missing tool's remedy, the sentence that the checkpoint did not
answer — is kept whole at the summary's end, and the summary is what is cut, to the result's 600
characters. While
`survey-upkeep` is unlanded, `spike open --name` answers the worktree remedy (the `git worktree
add` command to run) and the run relays it to the person.
