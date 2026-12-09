# Running the pipeline

The commands you type, where a run stops for you, and how to hand work your
own scripts do today to the factory. For the shape of the work the commands
drive, read `docs/concepts.md` first.

## The commands

The pipeline is started and continued by typed commands. One command opens a
run, and every later step of the same run is opened by its own command,
either by you or by the session that serves you:

- `/vsdd-factory:brief` — write the brief of a cycle, then
  `vsdd decide brief <choice>` approves it.
- `/vsdd-factory:ingest` — read an existing codebase into the factory:
  module map, per-module analysis, measured coverage and baseline. Ends at
  the spec decision on the recovered baseline.
- `/vsdd-factory:spec` — turn an approved brief into the specification set
  and review it to convergence. Approved with
  `vsdd decide spec approve`.
- `/vsdd-factory:plan` — decompose the approved specification into stories,
  schedule the waves and review the plan (`vsdd plan schedule` runs inside
  it).
- `/vsdd-factory:story` — deliver one story: failing tests, implementation,
  review to convergence, evidence, merge.
- `/vsdd-factory:status` — where things stand, and the exact next command,
  at any time.

Around them: `/vsdd-factory:research` for a research session,
`/vsdd-factory:review` for a review of changes,
`/vsdd-factory:retro` for a retrospective, `/vsdd-factory:observe` to look
at the event stream, `/vsdd-factory:export-pdf` to print a report, and
`/vsdd-factory:defer` to keep the register of things deliberately put off.

The workflow scripts behind the pipeline, one subsection each:

### /vsdd-factory:ingest

Reads an existing codebase and records what it is: the module map, the
recovered contracts, the architecture, the conventions, the dependency list,
the toolchain, and the gaps in security and verification, closing with a
measured baseline. It ends at the spec decision on the recovered baseline:
read what was recovered, then `vsdd decide spec approve` lets planning
start.

### /vsdd-factory:spec

Turns an approved brief into the specification set and reviews it to
convergence. It ends at the spec decision, a routine stop: read the packet
it prepared, then `vsdd decide spec approve`, or say what is missing.

### /vsdd-factory:plan

Decomposes the approved specification into stories, schedules the waves,
assigns the hidden scenarios, and proves the toolchain and CI work. It ends
with the schedule stored and the first wave queued; a plan decision is
opened only when the configuration asks for one or the estimate crosses its
threshold.

### /vsdd-factory:wave

Builds one wave: it delivers the wave's stories, then runs the wave gate to
convergence. You hear from it when a story's decision is yours.

### /vsdd-factory:story

The one per-story playbook: failing tests, implementation, review to
convergence, evidence, merge. It ends with the merged commit, or by asking
you when a decision is yours.

### /vsdd-factory:verify

Checks the release candidate: the full suite and scans, a system review,
security, the formal proofs, the hidden scenarios, performance, the user
interface and the documentation. When the evidence converges it opens the
release decision for you.

### /vsdd-factory:release

Ships the authorised commit, records the new baseline and writes the
retrospective. It starts only after the release decision has approved the
verified commit.

### /vsdd-factory:feature

Takes a change request for an existing product: it analyses the delta and
chooses the route. A fast route delivers one story or turns a flag with
nothing to decide; the standard route evolves the specification, and ends
at the spec decision with the delta packet attached.

### /vsdd-factory:maintain

Runs the maintenance sweeps — measured debts, dependency triage, docs
drift, pattern consistency, scenario freshness, accessibility, design
drift, risks and assumptions, post-release signals — and delivers the
mechanical fixes as fix stories through the same gates as any story. It
runs report-only while a product cycle is open, or while the project's test
commands are unset. Delivering fixes opens a maintenance cycle when none is
open, and its fixes go on through `/vsdd-factory:verify` to the release
decision, like any other change.

Two of the checks behind the sweeps are thinner than they look in 1.0.
While `commands.fidelity` is set, the sweep's clone-fidelity check runs the
same replay the wave gate runs — a recording made of the real service,
played against the fake — and it will not notice that the real service has
changed: record its behaviour again yourself when it does. And no sweep
measures coverage: `commands.coverage` is accepted and no gate runs it, and
a `coverage.min` floor fails `vsdd gate release` until you remove it.

### /vsdd-factory:spike

Runs one research spike for you, or opens, advances or closes a named
spike, under the project's spike bounds: a spike is time-boxed and its
finding lands in the register, not in the product.

### /vsdd-factory:discover

Research in two movements. The scan researches opportunities and ranks
ideas, and ends with the ideas decision carrying the ranked report; the
assessment makes a market check of one idea, brief or request, attaches the
result to a brief, and on approval opens the cycle and its brief decision.

### /vsdd-factory:multi

The hub's own workflow, one run over every member repository. The opening
survey answers the members with their state and the stage that is due next —
split, synthesize, contracts or integrate — and the run carries that stage's
steps: the split makes the members from the approved specification, the
synthesize stage holds the amendment that re-opens the specification, the
contracts stage measures the members' contracts, and the integrate stage
brings the members up together and runs the integration gate over their
trees; when it passes, the run names `/vsdd-factory:verify`.

## Where a run stops

A run stops at a decision, never mid-step: the workflow reaches a gate or a
point the plan marks as yours, records what it prepared, and ends its turn.
The stop is announced in the session and is visible in
`vsdd status`, which names the decision id and the command that settles it.
You settle it with `vsdd decide <id> <choice>`, optionally with keys and a
note; the next command reads the decision and continues. Typical stops: the
brief approval, the spec approval, a review's advisory findings, and the
release decision.

A run asked for in words instead of started by its command is refused at
its first step; see Your own workflows.

## Resuming

A stopped run is resumed, not repeated: nothing of a run lives in the
session that started it. A run's state — its steps, its decisions, its
locks — is in the project's `.factory/` directory. `vsdd status` names the
step a stopped run waits at; typing the workflow command again, or the one
`vsdd status` proposes, in a new session, resumes it from what is on disk.
A run left locked by a dead session is released by `vsdd lock release`.

## Driving

Typing each step yourself is safe and slow. `/vsdd-factory:drive` is the
skill that drives a run for you: it calls the Workflow tool in this session
to run the workflow's steps, reads where a run stopped, and asks you only
when a decision is yours.
`vsdd driver on` turns the driver loop on, `vsdd driver pause <decision>`
pauses at a decision, `vsdd driver off` turns it off. Between decisions you
can still read everything: `vsdd status`, `vsdd coverage`,
`vsdd report debt`.

## Your own workflows

- A factory workflow is started by its command. A workflow script of your
  own runs as before and can use the factory's agents and its read commands,
  but it cannot open a factory run, pass a gate for one or deliver a story.
- Asking in words can make Claude write a workflow of its own. Claude Code's
  ultracode setting (`/effort ultracode`) makes it plan a workflow for every
  substantive task, and the word `ultracode` or a request to "use a
  workflow" does it for one prompt. In a factory project a request such as
  "deliver story S-1.01" then becomes an improvised run, which the factory
  refuses at its first step. Type the command.
- To change how the factory works, change the plugin's script where the
  plugin is built: in the plugin's source repository, followed by its build,
  then loaded with `--plugin-dir` or published. An installed copy edited in
  place is refused, and `vsdd doctor` shows the script as `differs`.
- Stopping a factory run and resuming it is fine; so is starting the same
  command again in a new session, which continues from what is on disk.

## On a schedule

`/vsdd-factory:maintain` and `/vsdd-factory:discover` run unattended: put
the wrapper below in a scheduler and the run starts itself. Save it as
`vsdd-maintain.sh` in the project, with your project's path in place of
`<project>`:

```sh
#!/bin/sh
cd "<project>" || exit 1
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 exec claude -p "/vsdd-factory:maintain" --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep"
```

The wrapper for `/vsdd-factory:discover` is the same line with
`/vsdd-factory:discover` in place of `/vsdd-factory:maintain`, and an
output file of its own.

The line rests on the project's settings, as "Set up a project" in
[docs/getting-started.md](getting-started.md) leaves them: the Bash sandbox
off and the auto-allow scope set. It rests on the plugin, too: `claude -p`
finds the `/vsdd-factory:maintain` command only where the plugin is
installed and enabled for the project, as "Install" in
[docs/getting-started.md](getting-started.md) says. The ceiling variable in
the wrapper keeps the session to the workflow's end. And session records
are kept: the wrapper passes no `--no-session-persistence` and leaves
`CLAUDE_CODE_SKIP_PROMPT_HISTORY` unset, which the factory's origin check
reads while the run goes: a session that keeps none is refused as
`origin/platform_unrecognised`. Nothing checks a run of yours again after
it ends.

A scheduler starts a job with a bare `PATH` — cron with
`PATH=/usr/bin:/bin`, launchd with `PATH=/usr/bin:/bin:/usr/sbin:/sbin` —
that holds neither `claude` (its own installer puts it in `~/.local/bin`,
Homebrew in `/opt/homebrew/bin`) nor the commands of the project's own
configuration, which the run's sessions inherit that `PATH` from. Put your
terminal's `PATH` (`echo "$PATH"`) into the scheduler: as a first line in
the cron block below, and as `EnvironmentVariables` with a `PATH` entry in
the property list.

A scheduled session cannot ask anything: it reads the project's
configuration and the factory's records, and does what they say. When the
session's last words end in a question, that question is answered by you in
a session of your own, in the project.

The wrapper's output is the only place a scheduled run speaks: `claude -p`
prints the session's last words on standard output, and the wrapper
redirects nothing. In the run this recipe was measured with, those words
were the only place that said a fix story had stopped and why. So both
schedulers below send the output to a file; read the file after each run.
With cron, a run every day at 04:00, appended to `vsdd-maintain.out` in the
project:

```text
PATH=<your PATH>
0 4 * * * sh '<project>/vsdd-maintain.sh' >> '<project>/vsdd-maintain.out' 2>&1
```

With launchd, the same wrapper and the same file, on the same schedule:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>vsdd-maintain</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/sh</string>
        <string>&lt;project&gt;/vsdd-maintain.sh</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>&lt;your PATH&gt;</string>
    </dict>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>4</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>&lt;project&gt;/vsdd-maintain.out</string>
    <key>StandardErrorPath</key>
    <string>&lt;project&gt;/vsdd-maintain.out</string>
</dict>
</plist>
```

Beside the settings, the project needs its commands. While `commands.test`
or `commands.test_report` is unset, maintain runs report-only: it sweeps
and reports, and writes no fix story.
The keys are yours to set, with `vsdd config set`, a person-only command:
`commands.test` and `commands.lint` take a command, `commands.test_report`
takes `junit:` followed by the path of the report, and
`commands.lint_report` takes `sarif:` followed by the path.

A small project is measured in tens of minutes. The rehearsal this recipe
was measured with — two sweeps and one fix story on a four-file sample,
while the model server was busy — took thirty-nine minutes and cost well
under a dollar at the cheap model tier. Add `--max-budget-usd` with a
number of your own to the wrapper's `claude` line to cap what a run may
spend, and give the scheduler a period longer than a run.

After each run, read the output file, then `vsdd status`. A scheduled run
can leave nothing merged: a run that delivered a fix story leaves its story
branch and its worktree for the next run to take up. The summary line a
maintain run prints counts the measured sweep's findings alone — read the
report for the whole finding, not that line.
