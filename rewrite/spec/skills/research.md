---
kind: skill
id: research
package: K3b
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5, agents-skills.md#2.10]
---

# research

Researches a topic with cited sources and saves a dated report.

Invoked by: person.

Frontmatter beyond `name` and `description`:

```
argument-hint: "<domain or general or market> <topic>"
disable-model-invocation: true
context: fork
agent: vsdd-factory:researcher
```

The body is the built `skills/research/SKILL.md`'s task, six lines: the method named with its
relative file (`research`, or `market-intel` when the first word is `market`), the topic line, the
factory-root guard with its `blocked` reply, the kind rule (`domain`, `general`, `market`), the
report with its summary of at most five lines, and the M1 line that carries `vsdd retire '<path>'`.

## What it does

Runs in a forked `researcher` ([[agent:researcher]]). The researcher has no shell, so it cannot delete a report
its new one replaces: its reply ends with the superseded paths, and the command that deletes one,
`vsdd retire <path>`: a typed forked skill gives the main session no turn ([[topic:platform-proven-7]], item 89),
so the person asks for the deletion or runs the command. Inside a workflow the checkpoint does that from the
step's `superseded` list.

The first word is the kind: `domain`, `general` or `market`; any other is part of the topic, read as `general`.
Outside the root of a factory project the skill writes nothing and says so. If a forked researcher cannot call
the research tools its list names, this skill and `retro` take the fallback of [[doc:platform]] items 11 and 32:
the main session dispatches the researcher.

When a research server is missing, nothing fails: the `research` method tells the researcher to prefer
Perplexity, Context7 and Tavily, to fall back to `WebSearch` and `WebFetch`, and to record which tools it used;
its `summary` names the count of sources and the tools used, so the workflow can refuse a report with no
sources. Which tools reach it is [[topic:research-and-browser-tools]].
