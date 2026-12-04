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

## Where a run stops

A run stops at a decision, never mid-step: the workflow reaches a gate or a
point the plan marks as yours, records what it prepared, and ends its turn.
The stop is announced in the session and is visible in
`vsdd status`, which names the decision id and the command that settles it.
You settle it with `vsdd decide <id> <choice>`, optionally with keys and a
note; the next command reads the decision and continues. Typical stops: the
brief approval, the spec approval, a review's advisory findings, and the
release decision.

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
