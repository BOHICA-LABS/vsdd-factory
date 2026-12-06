---
kind: skill
id: drive
package: K1
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5, pipeline.md#2.4]
---

# drive

The low-touch driver: runs the pipeline from where it stands until a person is needed. The one deliberate
exception to "no skill exists to start a workflow": it follows the route from one workflow to the next so a
person does not type each command.

Invoked by: person.

Frontmatter beyond `name`:

```
description: "Runs the factory pipeline from where it stands, one workflow after another, until a person is needed."
disable-model-invocation: true
```

## What it does

Instructs the main session to run `vsdd driver on` ([[command:driver-on]]), read `next` from
`vsdd status --json` ([[command:status]]), start that workflow with the Workflow tool, read `next` from its
result and repeat. A `next` of `kind` `workflow` is started by a Workflow call of exactly two keys, `name`
(`vsdd-factory:` and the workflow's bare name) and `args` (`next.args`); `script` and `scriptPath` are never
passed. At a human decision it runs `vsdd driver pause <decision id>` ([[command:driver-pause]]) with the
first id, runs `vsdd status --json` again and takes each decision's packet from that reply: step 2's reply
predates the run, and a result carries none; when the person settles that decision, the `decide` hook's
context tells the main session to resume ([[skill:decide]]), so the person does not type
`/vsdd-factory:drive` again after each approval. A `human` next without ids, a `done` next, or anything
else the reply gives turns the driver off with `vsdd driver off` ([[command:driver-off]]). Two runs in a
row whose result does not say `progress: true` turn it off too: a missing `progress` counts as none.
A step of its own says a run that ends `failed` or `blocked`, or on a tool's own fault, is not
repaired by the session: it tells the person what the run returned, does no step's work by hand,
changes nothing of the plugin and commits nothing for a story.
The failure section adds one retry of its own: a `vsdd driver` line that exits 2 saying its call carried no
caller marker was not run alone and is run again as one Bash call, once.

It lives in the main session because a workflow may nest only one level. After a compaction the briefing tells
the main session that the driver is active or paused and how to continue. The driver only steers: if the main
session starts the wrong workflow, that workflow's survey refuses, so enforcement does not depend on the
driver behaving. With the driver, a greenfield project needs three human actions after the brief conversation:
approve the brief, approve the specification, authorise the release.
