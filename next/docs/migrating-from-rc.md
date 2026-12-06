# Moving a project from the release candidate to 1.0

You installed `vsdd-factory` from the release-candidate line
(`1.0.0-rc.25`) and the old `.factory/` state is yours. This page moves one
project to the 1.0 plugin. Every step is safe to run twice.

Before anything: **finish or drop the work in flight**. Commit or discard
what lies uncommitted in the project and in its story worktrees — the 1.0
installer refuses to run over uncommitted old state, and `vsdd import`
leaves the branches of your story worktrees standing.

## Take the old agent setting out

The release candidate drove the project through an `agent` entry in
`.claude/settings.local.json`. Take it out; 1.0 wires nothing there. The
key names the old plugin when its value starts with `vsdd-factory:` — that
entry is 1.0's to remove, and `tools/cutover.py apply <project>` removes it
with a backup beside the file, on the machine that runs the eight projects.
On any other machine, remove the line by hand.

## Update the plugin

```sh
claude plugin update vsdd-factory@claude-mp --scope project
```

When the marketplace pull request of the version you want has not merged
yet, the update records no final version; run the line again after the
merge.

## Bring the old state in

In a session in the project, run `/vsdd-factory:setup`. It shows the import
dry run and then gives you the `vsdd import` command. Type it:

```sh
vsdd import --dry-run
```

the report in hand, then

```sh
vsdd import
```

Your stories, cycles and requests come across; the clean story worktrees
under `.worktrees/` are removed, their branches kept and listed in the
report. One thing to know: a file imported over its size cap is listed by
its new path, whole, under `[caps] waived` in `.factory/factory.toml`. That
file is configuration, which every role that reads configuration may read, so
the file's name (not its contents) can be read by a role denied the file's
own class. This is a named limit of 1.0. Where the project holds no state at
all — a fresh clone, say —
`/vsdd-factory:setup` tells you so and you initialise instead of importing:

```sh
vsdd init
```

## What you see once

Two prompts come the first time and never again per project: the three
optional API keys the plugin asks for the first time it is enabled (they
are stored per user), and one approval prompt per bundled server.

## Leaving

To leave the plugin in a project, uninstall it and take the two settings
out of `.claude/settings.local.json` — `agent` and `vsdd-factory`. The old
state under `.factory/` is left alone.

```sh
claude plugin uninstall vsdd-factory@claude-mp --scope project
```
