---
name: drive
description: Runs the factory pipeline from where it stands, one workflow after another, until a person is needed.
disable-model-invocation: true
---

You steer; each workflow checks for itself whether it may run. Run one line of this block. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else. A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop. Unless the project's auto-allow scope already allows a call, the call asks for the person's approval.

```sh
vsdd driver on
vsdd status --json
vsdd driver pause <decision id>
vsdd driver off
```

1. `vsdd driver on`. Unless the scope allows the call, it asks for the person's approval.
2. `vsdd status --json`; take `next`.
3. Apply the first row that fits, each time there is a `next`:

| `next` | Do |
|---|---|
| `kind` is `workflow` | Call the Workflow tool with exactly two keys: `name`, which is `vsdd-factory:` followed by the workflow's name, and `args`, which is `next.args`. Never pass `script` or `scriptPath`. The name is `next.command` less a leading `/vsdd-factory:`, in lower-case letters, digits and hyphens, or this row does not fit. At the run's end take `next` and `progress` from its result, do step 4, come back here |
| `kind` is `human`; `next.args.decisions` lists ids | `vsdd driver pause <decision id>` with the first — it asks for the person's approval unless the scope allows it; `vsdd status --json` again; tell the person each open decision, its packet (`decisions` of that reply) and `/vsdd-factory:decide <id> <choice>`, where the choices are the lines under `How to decide` in that packet, named as the packet lists them and no other word; give no example choice of your own; stop |
| `kind` is `human`; no ids | `vsdd driver off` — it asks for the person's approval unless the scope allows it; tell `next.args.reason`, and `next.command` if it holds one; stop |
| `kind` is `done` | `vsdd driver off` — it asks for the person's approval unless the scope allows it; say that nothing is left to do; stop |
| Anything else: no `next`, another `kind`, a Workflow call that was refused or gave no result | `vsdd driver off` — it asks for the person's approval unless the scope allows it; show what came back; stop |

4. Count the runs in a row whose result does not say `progress: true`. At two, run `vsdd driver off` — it asks for the person's approval unless the scope allows it — show the person both results and stop. Where a result leaves a decision for the person, its choices are the lines under `How to decide` in that decision's own packet, named as the packet lists them and no other word; give no example choice of your own.
5. A result that lists `decisions` while `next` is a workflow: tell the person each in a line and carry on.
6. Start nothing that `next` did not name.
7. After a compaction, follow the briefing's driver line.
8. A run that ends `failed` or `blocked`, or on a tool's own fault, is not repaired by you: tell the person what it returned. Do no step's work by hand, change nothing of the plugin and commit nothing for a story.

Tell the person the report. The answer ends with what this skill relays, and names no command, skill or workflow that neither this file nor the output of a command it ran names.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says. A `vsdd driver` line that exits 2 and says its call carried no caller marker was not run alone: run that one line again as its own Bash call, once; if it says so a second time, show what it printed and stop. When a failure this section names stops the loop after step 1 succeeded, run `vsdd driver off`; the pause of step 3 is no failure and leaves the flag paused.
