---
name: author
description: Has the owning specialist create or change one artifact.
argument-hint: "<artifact type> <what>"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

This skill has the owning specialist create or change one artifact: the type names the agent, the agent's method and the directory line of the prompt; `conform` finds the owner from the path of a file that does not conform.

## Rules

Run one line of this block. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

Dispatch with the Agent tool, the type as written. The prompt is the `prompt` block, filled in, and nothing else: no opinion, no summary of this conversation, no earlier finding. Relay the reply's STATUS, SUMMARY and ARTIFACTS. A `blocked` reply is relayed with its reason; nothing is tried another way. A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop.

Inside the state directory write only what this skill names. When a command's output names a decision that waits for the person — a brief, a specification approval, a finding — show the line the person runs, `vsdd decide <id> <choice>`, with the id as printed, and never run it; where no output names one, say nothing about settling. The architecture decision record the `decision` type writes is an artifact, not such a decision.

Paths the commands print are relative to the project root: run each line from the project root.

The answer ends with what this skill relays, and names no command, skill or workflow that this file does not name.

## Steps

The first word is the artifact type, from the table; the rest of the arguments are the task, in the person's words. A first word outside the table, or no arguments: run nothing; say The command is /vsdd-factory:author <artifact type> <what>.

The directory line of the prompt block, by agent, under `<project dir>/.factory/`, each ending in a full stop: the architect `Architecture directory: <project dir>/.factory/specs/architecture.` for `decision`, `architecture`, `diagram`, `data-model`, `conventions` and `review-rules`; the product-owner `Product spec directory: <project dir>/.factory/specs/product.` and for `holdout` `Holdout directory: <project dir>/.factory/holdout.`; the story-writer `Stories directory: <project dir>/.factory/stories.`; the ux-designer `UX directory: <project dir>/.factory/specs/ux.`; the technical-writer `Worktree: <project dir>/.worktrees/<story id>.`; the researcher and the codebase-analyzer none.

| Type | Agent | Method |
|---|---|---|
| `decision` | `architect` | `decision-record` (`methods/decision-record.md`) |
| `architecture` | `architect` | `architecture` (`methods/architecture.md`) |
| `diagram` | `architect` | `diagram` (`methods/diagram.md`) |
| `data-model` | `architect` | `data-model` (`methods/data-model.md`) |
| `conventions`, `review-rules` | `architect` | `conventions` (`methods/conventions.md`) |
| `contract` | `product-owner` | `requirements` (`methods/requirements.md`); `spec-delta` (`methods/spec-delta.md`) when the task changes or retires an existing contract |
| `requirements`; `domain` | `product-owner` | `requirements` (`methods/requirements.md`); `domain-spec` (`methods/domain-spec.md`) |
| `holdout` | `product-owner` | `holdout-scenarios` (`methods/holdout-scenarios.md`) |
| `story` | `story-writer` | `story` (`methods/story.md`) |
| `flag` | `story-writer` | `story` (`methods/story.md`) |
| `ux`; `design-system` | `ux-designer` | `ux-spec` (`methods/ux-spec.md`); `design-system` (`methods/design-system.md`) |
| `doc <story id>` | `technical-writer` | `docs` (`methods/docs.md`) |

`conform <path>` reads its owner from the conform table, first match, the paths under `<project dir>/.factory/`; no row matches, or the row's agent is `none`: say <path> has no owner agent. and give the route.

| Path | Agent | Method |
|---|---|---|
| `specs/product/brief.md` | none | route `/vsdd-factory:brief` |
| `deferred/` | none | route `/vsdd-factory:defer` |
| `specs/product/domain/` | `product-owner` | `domain-spec` (`methods/domain-spec.md`) |
| `specs/product/` | `product-owner` | `requirements` (`methods/requirements.md`) |
| `specs/architecture/decisions/` | `architect` | `decision-record` (`methods/decision-record.md`) |
| `specs/architecture/conventions.md` | `architect` | `conventions` (`methods/conventions.md`) |
| `specs/architecture/review-rules.md` | `architect` | `conventions` (`methods/conventions.md`) |
| `specs/architecture/` | `architect` | `architecture` (`methods/architecture.md`) |
| `specs/ux/design-system/` | `ux-designer` | `design-system` (`methods/design-system.md`) |
| `specs/ux/` | `ux-designer` | `ux-spec` (`methods/ux-spec.md`) |
| `stories/` | `story-writer` | `story` (`methods/story.md`) |
| `holdout/` but `evaluations/` | `product-owner` | `holdout-scenarios` (`methods/holdout-scenarios.md`) |
| `research/` but `inputs/` | `researcher` | `research` (`methods/research.md`) |
| `analysis/` | `codebase-analyzer` | `ingest-deepen` (`methods/ingest-deepen.md`) |

```sh
vsdd validate '<path>' --json
vsdd render diagram '<source>' --out '<target>' --json
```

1. Dispatch `vsdd-factory:<agent>` with:

```prompt
Method: <method>.
Project directory: <project dir>.
<directory line>
Task: <what the person asked, in their words>.
This is an on-demand task: no change request, delta record, outline, findings or closing command is given.
```

2. A file that is locked: say That file is locked. A specification file changes in an amendment run: /vsdd-factory:feature <the change>. Guidance changes between cycles.
3. `doc` outside a story worktree: say Documentation is written inside a story worktree: /vsdd-factory:author doc <story id> <what>. Outside a story this session edits the file on your word.
4. `flag`: the task names the flag's key and what changes in its record. Turning a flag on, or removing one, is a change request: /vsdd-factory:feature <the change>.
5. `conform <path>`: run line 1 first; never read the file yourself. Line 1 exits 1 with `problems`: dispatch with the block above, the `Task:` line replaced by the two lines `File: <path>.` and `Problems: <the problems array as printed>.` Line 1 exits 0: nothing to conform — say so and dispatch nobody.
6. After `diagram`: offer line 2 with the source from ARTIFACTS and a target outside the state directory that the person names; the default is `docs/diagrams/<name>.svg`: make its directory with `mkdir -p 'docs/diagrams'`, then render. `rendered` false: the source is the deliverable.
7. A path that holds a single quote is not run: tell the person and stop.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
