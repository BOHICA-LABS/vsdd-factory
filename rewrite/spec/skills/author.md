---
kind: skill
id: author
package: K2
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5]
---

# author

Has the owning specialist create or change one artifact.

Invoked by: person.

Frontmatter beyond `name` and `description`:

```
disable-model-invocation: true
argument-hint: "<artifact type> <what>"
```

## What it does

Instructs the main session to dispatch the owner agent with its method.

Artifact types and the agent and method each dispatches:

| Type | Agent | Method |
|---|---|---|
| `decision` | `architect` | `decision-record` |
| `architecture` | `architect` | `architecture` |
| `diagram` | `architect` | `diagram` |
| `data-model` | `architect` | `data-model` |
| `conventions`, `review-rules` | `architect` | `conventions` |
| `contract` | `product-owner` | `requirements`; `spec-delta` when the task changes or retires an existing contract |
| `requirements`; `domain` | `product-owner` | `requirements`; `domain-spec` |
| `holdout` | `product-owner` | `holdout-scenarios` |
| `story` | `story-writer` | `story` |
| `flag` | `story-writer` | `story` |
| `ux`; `design-system` | `ux-designer` | `ux-spec`; `design-system` |
| `doc <story id>` | `technical-writer` | `docs` |
| `conform <path>` | the owner of the path's class | the owner's method, to fix what the lint tool reported |

For `flag` the task names the flag's key and what changes in its record. Turning a flag on, or removing one,
is a change request: `/vsdd-factory:feature <the change>`.

`conventions` and `review-rules` deserve the why: this is how a retrospective's proposal is adopted, and how
`setup` moves build conventions out of a project's `CLAUDE.md` — the edit lands in the file every builder
(`conventions.md`) or every reviewer (`review-rules.md`) is given. These two guidance files are locked with the
specification while a cycle is open, so nobody changes the rules in the middle of a build, and are writable by
the architect between cycles, which is when a retrospective's proposals arrive. They are outside the `spec`
decision's digest, so adopting one leaves the approval current. Any other specification file that is locked is
changed through `/vsdd-factory:feature`, the agent returns `blocked` and the skill names `/vsdd-factory:feature`.

The prompt names the method alone and carries no closing command. A render is made by the main session,
outside the state directory (D39, answer 13).

The diagram renderer behind `author diagram` is `vsdd render diagram` (need N-PKG-4).
