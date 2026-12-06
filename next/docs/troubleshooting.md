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
everything the factory runs. If this project ran a release candidate, the
steps that bring it to the 1.0 state are in
[docs/migrating-from-rc.md](migrating-from-rc.md).

## Refused runs

A run of the factory is opened and carried only by steps of a workflow
script the plugin ships. When a call that works for a factory run is made
by anything else — a direct dispatch, a copied script, a session whose
records went away — the factory refuses the call instead of accepting any
work it did. A refusal starts with the tag `[origin/<code>]`, and holds the
cause and the remedy — the survey's answer to a script puts the remedy
first — and ends with the pointer `More: docs/troubleshooting.md, under
origin/<code>.`, which lands on the entry below. Without reading an agent's
output, the refusal's trail is in the project's event log: every refusal
writes one `origin.refused` event there, with its code beside it, and
`vsdd events recent --type origin.refused` lists the refusals. `vsdd
status` and `vsdd doctor` are the first places to look when a run is not
behaving.

The check behind the codes is not a security boundary: a session that sets
out to forge the records it reads can get a run past it, as the design's
probe showed. The second check decision D36 named for that case — the
platform's own run record, read at the wave, verify and release gates
through a run id and a session folder kept with each step record — is not
in 1.0. While a run goes, the refusal above is what stands; after a run
has ended nothing shipped with the plugin measures a step's origin again.

### origin/main_session

A command that works for a factory run was called by the main session, not
by a step of a factory workflow. Start the run again by its command, in the
session that serves you.

### origin/platform_unrecognised

Claude Code's records of this session are not where this plugin version
reads them, so the factory cannot tell which script this step belongs to.
Nothing in the project is wrong when this happens. Two causes are known:
the session writes no records — it was started with
`--no-session-persistence`, or with `CLAUDE_CODE_SKIP_PROMPT_HISTORY` set —
or Claude Code is newer than the version this plugin was tested through.
`vsdd doctor` shows which. Take the switch away, or run the tested version
of Claude Code until a plugin version follows; there is no setting that
lets a run through. Then start the run again by its command, in a new
session.

### origin/direct_dispatch

This agent was dispatched directly, not as a step of a factory workflow. It
can do its own work; it cannot open a factory run or act for one. The run
it belongs to is started by its command, like any workflow of the factory.

### origin/session_cleared

This session was cleared with the clear command while this workflow run was
going. The factory does not carry a run across a clear. Start the run again
by its command, in a new session; it continues from what is on disk.

### origin/records_disagree

The records of this workflow run are incomplete or do not agree with each
other, so it cannot be accepted. Start the run again by its command. If a
run started that way is refused with this code too, that is not caused by
anything you did: `vsdd doctor` shows whether Claude Code is newer than
the version this plugin was tested through. The refusal does not say which
record disagreed, so tidying the records into an acceptance is not a way
round.

### origin/launch_not_seen

The factory did not see this workflow run start: the hooks were not running
at that moment, or what they noted of it is gone. Start the run again by
its command. If a run started that way is refused with this code too, that
is not caused by anything you did: `vsdd doctor` shows whether the hooks
are wired, and `vsdd status` whether the rule is failing or switched off.

### origin/resumed_elsewhere

This workflow run was launched in another session and resumed here, where
the factory did not see it start. Start the run again by its command. The
factory continues from what is on disk, so nothing that was finished is done
again.

### origin/no_reference

This plugin install is incomplete or damaged, so no workflow run can be
shown to be the plugin's. A damaged install is not caused by anything you
did. `vsdd doctor` shows what is missing. Reinstall the
plugin, or in the plugin's source repository run the build, then a new
session, and the run by its command.

### origin/unreadable

The check itself failed while it judged this step. Run `vsdd doctor` and
report the fault; then start the run again by its command, in a new session.

### origin/unjudged

This call carried no verdict on which script it belongs to. A command that
works for a factory run is obeyed only as the whole Bash command of a step
of a factory workflow: not typed at a terminal, not under a wrapper and not
inside a longer command line. At a terminal or in the main session, start
the run by its command. In a step of a factory workflow, run the command
alone, as the whole Bash command; if it was, or if the call was a step's
result, `vsdd status` shows whether the rule is failing or switched off.

### origin/not_shipped

The run was not started by the plugin's workflow as it ships, and the
refusal says which way it went: the run was started from a script file, a
copy or an edited copy of a factory script; the plugin changed after the
session began, and the session still holds the earlier workflow — start a
new session; the installed script is not the one this plugin version was
built with — `vsdd doctor` names it, and you reinstall the plugin or run the
build in the plugin's source repository; or the run was started from a
script written in the session, which ultracode invites, or a request that
asks for a workflow. A plugin that changed under the session, or an install
that differs, is not caused by anything you did. Start the run again by its
command, in a new session: an improvised run is refused again, and nothing
it returns is accepted. The check behind the code is not a security
boundary, and the second check decision D36 named for a session that forges
the records it reads is not in 1.0, so nothing measures a step's origin
after a run has ended.
