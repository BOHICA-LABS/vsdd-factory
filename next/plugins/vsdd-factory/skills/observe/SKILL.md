---
name: observe
description: Starts, stops and checks the local observability stack, registers a project with it, and sets the telemetry environment.
argument-hint: "<up or down or status or register or telemetry>"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

The first word chooses the command; no argument means `status`. Run one line of this block. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else.

```sh
vsdd obs status --json
vsdd obs up --json
vsdd obs down --json
vsdd obs logs --tail 50 --json
vsdd obs dashboard --json
vsdd obs list --json
vsdd obs register '<path>' --json
vsdd obs unregister '<path>' --json
vsdd obs telemetry --json
vsdd obs telemetry --off --json
vsdd obs telemetry --replace --json
vsdd obs reset --json
```

1. A first word that is none of the block's ten: run nothing; show the ten.
2. `<path>` is the person's, or `.` when none was given, always in its single quotes. `--off`, `--replace` and `reset` run only when the person typed them.
3. `up`: the Bash tool's `timeout` at 600000. On `ok` true show each of `projects` with its `state`, then run the `dashboard` line and give its `url`.
4. Relay: `status`: `running`, `owner`; `logs`: `lines`; `list`: `projects`; `dashboard`: `url`; `register`, `unregister`: `path` with `added` or `removed`; `telemetry`: `file`, `changed`; `down`, `reset`: `compose_exit`.
5. Exit 1 is an answer: nothing is running (`status`); a compose command failed (`compose_exit`); `telemetry` found another value: show each `key` and `found` of `conflicts`; the `--replace` line waits for the person's yes.
6. Exit 2: show `error` and stop. Never reach Docker another way.
7. `vsdd obs up --adopt` is the person's alone: relay a message that names it; never run it.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
