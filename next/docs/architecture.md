# Architecture

For a contributor: what the plugin is made of, how one story travels through
the parts, and the decisions that shaped what you see. It distills the
design; the repository checkout holds the design documents, the tests and
the build tooling.

## The parts

The plugin is one directory: `agents/` holds the agent definitions (planner,
builder, reviewer and clerk tiers of one roster), `skills/` the typed skills
a person or a model invokes, `workflows/` the JavaScript workflow scripts the
pipeline runs one step at a time, and `hooks/` their wiring. `py/vsdd/` is
the shipped Python: standard library only, started through `uv` by the
launcher (`py/launch.sh`), and organized into the rules and gates
(`hooks/`, `rules/`), the state (a git branch the factory mounts,
`state/`), the `vsdd` command line (`cli/` and the modules its commands
call — `vsdd survey`, `vsdd status`, `vsdd decide`, `vsdd config`,
`vsdd doctor` and the rest), the delivery checks
(`delivery/`), and the observability reader (`observe/`). `schemas/` holds
the JSON Schema of the project configuration; the marketplace metadata is in
`.claude-plugin/plugin.json`. Tests, the spec and the build tooling live in
the repository, not in the installed plugin.

## How one story travels

A brief is written and approved, and a cycle opens. The specification
workflow turns the brief into a specification set, reviewed to convergence;
the plan workflow cuts it into stories and layers the waves. Each story is
delivered in its own worktree by the story workflow: tests written and
measured red, the implementation written against them, review findings
grounded until the round converges, evidence collected, and the story landed
by its deliver step — merged in `local` mode, or by pull request in `pr`
mode. Gates measure at every hop: red before implementation, green on the
head, the spec and plan gates before scheduling, the wave checks on the
integration head after a wave, the release checks before a cycle closes. The
person settles the decisions the run stops at, with `vsdd decide`; everything
else is a session the workflow opened, reading and writing the state on the
mounted branch.

## Decisions that shaped 1.0

- The state is a git branch the factory mounts, not a database: it moves with
  the repository, and two clones meet through git (the `sync` command).
- Everything a gate counts is measured, never asserted: red and green runs,
  coverage, demo evidence, review grounding. The gates trust measurements,
  and the tests-first rule freezes them before the code exists.
- One rule over every Bash call reads the tree and refuses; the rules are
  data (`hooks/registry.py`), and a project tunes them by strength, with the
  locked ones fixed by design.
- Scripts of the plugin, not words of a model, open runs: the shipped
  workflow scripts are the only thing a run can start from, and the
  factory's own test runs check a headless run again afterwards against
  Claude Code's own record of what it ran. Nothing checks a run of yours
  again, headless or interactive.
- The user's model policy is a roster, and the roster is a failing test: the
  tiers, the agents and the budgets are linted against the table, and the
  generated prelude the workflows stamp in is built from it.
- Documentation that lists shipped parts is generated from the shipped
  files, so its counts cannot go stale; the hand-written pages hold the
  method and the reasons instead.
