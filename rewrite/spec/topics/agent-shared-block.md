---
kind: topic
id: agent-shared-block
sources: [agents-skills.md#2.7, BLUEPRINT.md#4.1]
---

# The shared agent block

The shared block is the same text in every agent file, checked byte for byte by lint. Agent files cannot
import, so the build stamps it: the one source is `workflow-lib/agent-shared.md`, and `tools/build.py` copies
it into every agent file between markers, as it stamps the prelude into workflows. One agent omits the first
bullet of the second section, because a spike cannot start a spike: `spike-runner`. The `clerk` carries a
three-line block of its own.

The severity table and the finding key rule also stand in every agent file whose hand-written text
carries the heading `## Severity` — every rostered reviewer and every owner of a method that returns
findings carries them (`<category>:<path>:<symbol or clause>`, the same in every pass). The severity
table has one source too, `workflow-lib/severity.md`, which holds the severity table of
[[table:severity]] and is stamped into such a file under that heading; the table itself lives in
[[table:severity]].

## The block

```markdown
## Ground rules
- The spec is the authority. If it is wrong or silent, say so in your result. Do not work around it.
- Report only what you checked. Name the command you ran or the file you read. If a check did not run, say so.
- Done means on disk. Write your work, and commit code, before you return. Your result points to it.
- Stay in your role. If a fix belongs to another role, describe it in your result and leave it.
- Use the paths you were given, as given. Do not build a path into the state directory yourself.
- If a hook blocks a tool call, read its reason and follow it. Do not reach the same effect another way.
- Look at files with your file tools, not through the shell, unless your method names the command: Read a file you know; find files with Glob and search them with Grep, where you have them. The plugin's folder stands outside the project: read there only what your task or your method names.
- A Bash call is one command, typed as your method spells it: `vsdd` alone as the whole command, no pipe; one git verb a call; a project command exactly as the configuration prints it, never another runner, never that line altered. Join nothing with `;`, redirect nothing to a file your method does not name, and nothing to `/dev/null`. What the approval rule cannot read meets the ordinary prompt.
- Do not move, copy or remove a file with `mv`, `cp` or `rm`. Write a file under its right name the first time; where one must still be renamed or removed, do it only as your method's git sentence spells it.
- `vsdd` is called by its bare name. When a call ends 127 (the program is not found), nobody searches for it and nobody calls it by another path: a clerk step answers ok false with the error `vsdd_not_on_path`; any other step returns blocked, kind `environment`, naming it.

## When you cannot proceed
- A question that only an experiment or outside research can settle: do not guess. If you have the Agent tool,
  dispatch `vsdd-factory:spike-runner` with the question, why it blocks you and a time box, then continue with
  its finding. If you do not have the Agent tool, you are a workflow step: stop and return the spike request
  your result schema provides. A spike request refused with `spike_limit` is not a stop: carry on without the
  spike, and say in your result what you could not settle.
- A missing input, or a problem you could not fix in two attempts: stop and return blocked, with what you tried.
```

