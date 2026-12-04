# Troubleshooting

What to do when a call is refused, a tool is missing, the plugin stays
silent, or the state on disk is from an older run.

## A tool call was blocked

A blocked call is a rule doing its work, not a malfunction. The refusal says
which rule blocked and why, in the session and on the command line; every
block is an event in the log, and `vsdd explain <id>` explains one block by
its id, or the most recent one. `vsdd rules` prints the rule table with each
rule's strength in this project, so you can see what blocked the call; if
the rule is tunable, `docs/configuration.md` says how the project's table
changes its strength. A block that comes from a headless run's origin check
says so in the refusal, and the run that passed the same check afterwards is
reported as "judged shipped".

## uv is missing

The plugin's Python is started through `uv`. When `uv` is not on your PATH,
the launcher refuses loudly: every hook that needs it fails with the remedy
in the message, and no `vsdd` command answers, because `vsdd doctor` itself
runs through `uv` and cannot stand there to check its absence. Install `uv`
the way your platform prefers (the uv project's installer), then check that
`uv --version` works in a fresh terminal. The plugin never downloads a
Python; if no interpreter is installed, run `uv python install 3.12`
yourself. With `uv` working, `vsdd doctor` checks the rest of the machine.

## The plugin did not load

If the `/vsdd-factory:` commands are unknown and no briefing appears at the
session start, the plugin is not loaded. Check the obvious first: the
marketplace and the plugin are installed (`/plugin` lists both), and the
session was started in the project you think you are in. For a
development copy, the plugin is loaded with `--plugin-dir <path to the
plugin>`, and `vsdd doctor` verifies the copy it finds. When the plugin's
files are missing where they were installed, the factory's gates block
instead of waving anything through, and the briefing says to reinstall the
plugin.

## Old state found

A project whose `.factory/` state was written by an interrupted run, or by
an older layout, is repaired from the state itself: `vsdd status` reports
what it found and proposes the command that continues or cleans up, and
`vsdd sync` brings this clone's state and the remote's together when the
state branch has moved under someone else. A run lock left behind by a dead
session is released with `vsdd lock release`. When in doubt, run
`vsdd doctor` — it prefers a finding it can name to a guess, and so does
everything the factory runs.
