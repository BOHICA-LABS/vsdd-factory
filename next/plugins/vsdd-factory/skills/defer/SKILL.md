---
name: defer
description: Adds, lists or resolves an entry in the deferred-work register.
argument-hint: "<add or list or resolve> ..."
disable-model-invocation: true
---

Arguments: $ARGUMENTS

This skill keeps the deferred-work register: an entry is added from the person's words, the register is listed, or an entry listed before is resolved into retirement.

## Rules

Run one line of this block. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

Unless the scope allows the call, the `defer add`, `defer list` and `retire` lines make the platform ask for the person's approval; run them without asking for that approval yourself.

A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop.

On the `defer add` lines write `%` as `%25` and a single quote as `%27`: that command decodes them. Leave out an option that has no value.

Inside the state directory write only what this skill names. When a command's output names a decision that waits for the person — a brief, a specification approval, a finding — show the line the person runs, `vsdd decide <id> <choice>`, with the id as printed, and never run it; where no output names one, say nothing about settling.

Paths the commands print are relative to the project root: run each line from the project root.

The answer ends with what this skill relays, and names no command, skill or workflow that this file does not name.

## Steps

The first word is the verb: `add`, `list` or `resolve`. Anything else: run nothing; say The command is /vsdd-factory:defer <add or list or resolve> ...

```sh
vsdd defer add --title '<title>' --target '<target>' --source '<source>' --severity '<severity>' --json
vsdd defer add --title '<title>' --slug '<slug>' --json
vsdd defer list --json
vsdd retire '<path>' --json
vsdd validate '<path>' --json
```

1. `add`: the title is the person's words in one line; `--target` only for a story or epic id they named; `--source` and `--severity` only when they said one. Run line 1. On `ok`: with more than the title given, Edit the file at `path` to add it below the frontmatter, then run line 5 — it exits 1 while `problems` stand — and fix each `problems` entry it names, checked twice at most; tell the person `path` and `count`. On `exists` (exit 1): say An entry of that name exists: <path>. Adding it under another name. — and run line 2 with a slug of lower-case letters, digits and hyphens. On `busy`: run the same line once more. On another code: show `error` and `problems` and stop.
2. `list`: run line 3. Give the `slug`, `title`, `target`, `severity` and `decided` of each entry, and an entry's `problem` where it holds one. The register is empty (exit 1): say the `error` as it is printed.
3. `resolve`: run line 3 first. The entry whose `slug` is the argument is retired at once by line 4; tell the person the retired path. On `not_found` (exit 1): the entry is gone already; tell the person. One entry matches the words of the argument: show it and retire it on a yes. None, or several: show the candidates and ask; never pick one yourself. Only a `path` that `defer list` printed is given to `vsdd retire`.
4. A value that holds a single quote outside the `defer add` lines is reworded, or the call is not run: tell the person and stop.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
