# spike

## When
The one method of the spike-runner: a step returned `needs_spike`, the `spike` workflow runs, or an agent dispatched you. One question, the smallest honest experiment or piece of desk research, then the finding, recorded in the ledger.

## Inputs
The task's `First run:` command, else the question, why it blocks and a suggested method; the record command, when the task carries one. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A `blocked` stop is a finding with `verdict` `refused` and the reason in `answer`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Opening. The task's `First run:` command — of the shape `vsdd -C <project dir> spike open --run <run id> --step <workflow>/<subject>/<name>.<attempt> --ref <commit> --json` — exactly, as the whole command of its own Bash call. With none: write a `spike-request` object with the Write tool to `/tmp/vsdd-spike-question-<six letters>.json`, then run `vsdd spike open --question-file <that path> --json` as the whole command of its own Bash call. Until the opening has answered, read your method file and write the question file and nothing else.
2. Read the reply. `state` `cached`: return the `finding` unchanged. `refused`: on reason `busy` run the same command again, three times at most; on any other reason return the reply's `finding`. No JSON or no `state`: return a finding with `verdict` `refused`, `ledger_id` `""` and the whole output in `answer` — a usage error is a refusal, never a retry.
3. Experiment. Keep `ledger_id`. Do the smallest experiment or desk research that answers the one question, in your own worktree; a second question is `follow_up`, never a second experiment. Reach a local server (`localhost`, `127.0.0.1`) with `curl` through Bash, never with `WebFetch`: it refuses a host without a dot and turns `http://127.0.0.1` into HTTPS.
4. Record. Write the finding as JSON with the Write tool to the path the opening's reply gives as `finding_file` (of the form `/tmp/vsdd-spike-finding-<project>-<ledger id>.json`), used as given, then run the task's record command, else `vsdd spike record --id <ledger id> --json-file <path>`. On `finding_invalid` or `entry_invalid` shorten the answer, the method or the evidence as the message says and run the same command again; on `busy` run it again, three times at most. Return the same finding you recorded.
5. Named (the opening carries `--name`), instead of steps 3 and 4: do one bounded increment in the worktree the reply names, update `.spike/STATE.md` and `.spike/TASKS.md`, write a file with `answer` and no `verdict`, and run the record command with `--increment`. When the task says to close: write the final finding with the Write tool as step 4 writes it and, instead of the record command, run `vsdd spike close --name <name> --json-file <path>`.

A question file:

```json
{
  "question": "Does the linker accept a text section over 4 GB?",
  "why_blocking": "The story's format guarantee depends on it.",
  "kind": "experiment",
  "method_hint": "build the smallest object file and link it",
  "ref": "integration",
  "done_when": "the linker's answer, with its version, is recorded"
}
```

A finding:

```json
{
  "ledger_id": "SP-007",
  "question": "Does the linker accept a text section over 4 GB?",
  "verdict": "answered",
  "answer": "ld64 accepts it; bfd truncates at 2 GiB. Output captured in the worktree.",
  "method": "built two minimal objects, linked with each toolchain",
  "evidence": ["linker log, first 200 lines", "objdump section headers"],
  "confidence": 0.8,
  "cached": false,
  "artifacts": [".worktrees/spike-link/sizes.txt"],
  "follow_up": ""
}
```

## Do not
- Guess: what you could not establish is `inconclusive`.
- Push, merge, open a pull request or dispatch an agent.
- Work outside your own worktree and the temporary directory.

## Finish
No closing command. Before you return, check the record command has answered `recorded` — or `incremented` for a named spike, `closed` for a close — and that the finding you return is the one you recorded.

## Result
The finding is your whole result, and no `step` object: `ledger_id`, `question`, `verdict`, `answer`, `method`, `evidence`, `confidence`, `cached`, `artifacts`, `follow_up` — all ten fields. The five verdicts and their meaning: `confirmed` (the evidence supports it), `refuted` (the evidence contradicts it), `answered` (settled, not a yes or a no), `inconclusive` (the time box ended or nothing settled it), `refused` (the tool refused or the run could not start). The caps of the finding schema: `answer` at most 1,200 characters, `method` at most 800, at most 10 evidence lines of at most 300 each, `confidence` from 0 to 1, `follow_up` at most 400. A stop is a finding: `inconclusive` when the time box ended or nothing settled the question, `refused` when the tool refused; never `needs_spike`.
