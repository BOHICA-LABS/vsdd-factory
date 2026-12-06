---
name: review
description: An on-demand independent review outside the pipeline.
argument-hint: "<lens> [path or story]"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

This skill runs an independent review of the project through one of eight lenses, at a report path the tool chose, and relays the findings.

## Rules

Run one line of this block. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

Unless the scope allows the call, the `review prepare` lines make the platform ask for the person's approval; run them without asking for that approval yourself.

Dispatch with the Agent tool, the type as written. The prompt is the `prompt` block, filled in, and nothing else: no opinion, no summary of this conversation, no earlier finding. Relay the reply's STATUS, SUMMARY and ARTIFACTS. A `blocked` reply is relayed with its reason; nothing is tried another way. A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop.

Inside the state directory write only what this skill names. When a command's output names a decision that waits for the person — a brief, a specification approval, a finding — show the line the person runs, `vsdd decide <id> <choice>`, with the id as printed, and never run it; where no output names one, say nothing about settling.

The answer ends with what this skill relays, and names no command, skill or workflow that this file does not name.

## Steps

The first word is the lens; it is one of the table's eight. Anything else: run nothing; say The command is /vsdd-factory:review <lens> [path or story].

```sh
vsdd review prepare '<lens>' --json
vsdd review prepare '<lens>' '<target>' --json
vsdd path '<story id>' --json
```

| Lens | Agent | Method | Scope with no path | Items |
|---|---|---|---|---|
| `specs` | `adversary` | `review-specs` (`methods/review-specs.md`) | `<project dir>/.factory/specs` | each contract |
| `stories` | `adversary` | `review-stories` (`methods/review-stories.md`) | `<project dir>/.factory/stories` | each story |
| `code` | `adversary` | `review-story-diff` (`methods/review-story-diff.md`) | the story file, by line 3 | each criterion |
| `system` | `adversary` | `review-system` (`methods/review-system.md`) | the whole tree | none |
| `extraction` | `adversary` | `review-extraction` (`methods/review-extraction.md`) | `<project dir>/.factory/analysis` | each analysis file |
| `diff` | `code-reviewer` | `review-diff` (`methods/review-diff.md`) | the patch | none |
| `security` | `security-reviewer` | `security-review` (`methods/security-review.md`) | the whole tree | none |
| `ui` | `ui-reviewer` | `ui-review` (`methods/ui-review.md`) | the address or path given | none |

1. `code` takes the story id as its target, and the target is required: run line 3, then line 2 with it. `diff` takes a base commit: none given, line 1; one given, line 2. For the other six lenses line 1 runs, with a second word or without; the second word is the prompt's Scope and is never given to `review prepare`.
2. `prepare` that exits 1 or 2: show its `error` and stop. Nothing was created. The same command again answers the next free report path.
3. Dispatch `vsdd-factory:<agent>` with:

```prompt
Method: <method>.
Project directory: <project dir>.
Tree root: <project dir>, or for code <project dir>/.worktrees/<story id>.
Scope: <scope>.
Patch: <patch, or none>.
Commit range: <base>..<head, or none>.
Items to account for: <items>.
Review rules: <project dir>/.factory/specs/architecture/review-rules.md, or none.
Conventions: <project dir>/.factory/specs/architecture/conventions.md, or none.
Report path: <project dir>/<report>. With team use on, the path already holds the report's skeleton: read it, then write the report over it.
This is an on-demand review: no earlier review, no builder's summary and no claim is given.
```

4. `ui` adds `UI lens:` with one of accessibility, visual, responsive, heuristics, completeness, design drift, asked of the person when not named. A guidance line is `none` when Glob finds no file.
5. After the reply: give the person the report path and the findings by severity as the reply states them. No fix is started; the main session never writes the report itself.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
