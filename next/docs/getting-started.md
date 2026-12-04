# Getting started

For a new user: what to have, how to install the plugin, how to make a project a
factory project, and how to read what the factory tells you. Everything here is
about Claude Code sessions you run yourself; the factory never talks to the
network on its own.

## Requirements

- Claude Code 2.1.331 or later, the floor the plugin is built for; the version
  a release was tested through is what `vsdd doctor` prints.
- Python 3.11 or later. `uv` finds it; `uv` never downloads an interpreter for
  you, so install one yourself (`uv python install 3.12` works).
- `uv`, the tool that starts the plugin's Python.
- `git`, and `gh` (the GitHub command line) when your project's repository is
  hosted there.

## Install

In Claude Code, add the marketplace and install the plugin:

    /plugin marketplace add bohica-labs/claude-mp
    /plugin install vsdd-factory@claude-mp

The equivalent terminal form is `claude plugin install vsdd-factory@claude-mp`.
The plugin is downloaded from the `claude-mp` marketplace
(https://github.com/bohica-labs/claude-mp), whose listing links the plugin's own
documentation at https://github.com/bohica-labs/vsdd-factory. An internet
connection is needed for the install itself; the shipped Python is
standard-library only and never touches the network.

## Set up a project

Change into the project's directory, start Claude Code, and type
`/vsdd-factory:setup`. The skill asks for the approvals a factory project
needs, writes the project's configuration, mounts the factory's state on the
project's repository and runs the doctor at the end.

Two things in the setup's run deserve your attention:

- The factory's hooks need Claude Code's Bash sandbox off, and the plugin's
  own rules and the session's approvals in its place. The setup writes no
  sandbox setting of its own: it runs `vsdd doctor`, whose sandbox lines say
  for each path "allow writes to <path> in the Bash sandbox or switch it off:
  a factory run needs it off in 1.0", and changing that setting of Claude
  Code is yours to do.
- The one question the setup asks is the scope of the calls the factory may
  approve by itself: `off` approves none of them, so every such call asks;
  `core` approves the build and test commands of the configured commands and
  components; `extended` approves the other configured commands too, never
  `test_report`, and the read-only commands inside the caller's own worktree,
  and is recommended for unattended runs. The setup passes your answer to
  `vsdd init --auto-allow <scope>`, which writes it into
  `.factory/factory.toml` as `[hooks.rules.auto-allow]` and, under it,
  `scope = "<scope>"`; on a project that is already set up, the setup shows
  those two lines and you change the second. The delivery
  mode is a line of the project's configuration that a person sets and the
  setup shows: `local` means the factory lands stories by merging in this
  clone; `pr` means it opens or expects pull requests and measures the
  repository's branch protection. You can change this later in the project's
  configuration (see `docs/configuration.md`).

After the setup, the project has a `.factory/` directory with its
configuration, and the factory's state is mounted as a branch of the
repository.

`vsdd init`, which the setup runs, writes into `[commands]` only what it
detects in the project's build files (a Makefile or justfile, Cargo,
Python, Node or Go) and saw start in one trial run: the build, lint and
format-check commands, and the test command together with its report;
every other key stays empty, `lint_report` always among them, and while
`commands.test` is empty a story's gate refuses with "commands.test is not
configured; the gate cannot measure". On an existing codebase, a person
sets the keys still empty, or corrects a detected one, with
`vsdd config set` (a person-only command, as `docs/configuration.md`
says of it): `vsdd config set commands.test '<command>'`,
`vsdd config set commands.test_report junit:<path>`,
`vsdd config set commands.lint '<command>'`,
`vsdd config set commands.lint_report sarif:<path>`. On a
new product, the approved specification's toolchain supplies them: the
first survey after the specification is approved writes the values that
are still unset.

## The session briefing

Every session in a factory project starts with a briefing. It says where the
work stands: the cycle that is open, the decision a run waits for, the command
that continues from where things stopped, and, when a call was refused, the
refusal and its code. Read the briefing before you type anything else; the
command it names is the one that moves the work on.

## Check the install

`/vsdd-factory:status` prints where things stand at any time, and the exact
next command. In a terminal, the `vsdd` command is the shim the setup offers
to install (`vsdd doctor --install-shim`, which writes `~/.local/bin/vsdd`);
through it, `vsdd doctor` checks the machine, the project, the sandbox needs
and the delivery, and says what to do about each line that is not satisfied.
If both come back clean, read `docs/concepts.md` next and
then start with `/vsdd-factory:brief` or `/vsdd-factory:ingest`.
