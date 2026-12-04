# Observability

Where the factory writes what happened, how to read it, and the dashboards
that keep watch while work runs.

## The event log

Every hook call the factory's rules make is written as one event: the rule,
the tool, the verdict (block, advise, allow), the duration, and the session
it belonged to. Events are JSON lines under the project's
`.factory/local/events/` directory, written by the plugin's hooks as the
sessions run; nothing is sent anywhere by itself. The run's own steps,
decisions and gate results are in the project's `.factory/` state, and
`vsdd events schema` prints the schema the event writer validates against.

## Reading it

The `vsdd events recent` command and its siblings read the log from a
terminal (the `vsdd` of a terminal is the shim the setup offers to install;
see `docs/getting-started.md`):

- `vsdd events recent` — the last events, filterable by severity and type.
- `vsdd events stats` — totals over a window: outcomes, distinct codes and
  rules.
- `vsdd events reasons` — counts of one shape of event: type, severity,
  rule, code.
- `vsdd events top` — the most frequent block codes and rules.
- `vsdd events durations` and `vsdd events summary` — how long agent runs
  and event types took.
- `vsdd events replay` — one session's hook activity in order;
  `vsdd events open` — agent starts with no paired stop.
- `vsdd events grep` — whole events with one code.
- `vsdd events report daily` (and `range`, `weekly`) — a Markdown report
  over a day or a range.

`vsdd explain` explains one block by its id, or the most recent one, in
plain words with the rule that produced it. For what a refusal means, read
`docs/troubleshooting.md`.

## The dashboards

The observability stack is a Grafana stack this project registers with.
`vsdd obs up` starts it, `vsdd obs status` says whether it runs, and
`vsdd obs dashboard` prints the URL to open. `vsdd obs register` adds a
project (by default, this one) to the watched-factories registry, so one
stack watches every factory project on the machine; `vsdd obs list` shows
the registered ones and each one's state. `vsdd obs logs` tails the
collector's and Grafana's logs, `vsdd obs down` stops the stack keeping the
data volumes, and `vsdd obs reset` stops it and removes the volumes.

## Sending events elsewhere

The stack's collector reads the events the projects write and feeds
Grafana; nothing else ships events off the machine. `vsdd obs telemetry`
writes (or, with `--off`, removes) the telemetry settings in this
project's settings file, which govern what the local tooling sends to the
stack; the plugin's shipped Python itself opens no network connection. To
forward events to a service of your own, read the collector's output the
way Grafana does — the JSON lines under each project's
`.factory/local/events/` directory are the one source.
