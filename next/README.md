# vsdd-factory

Verified Spec-Driven Development for Claude Code: specifications, stories, test-first delivery,
adversarial review, holdout evaluation and release gating, run by workflows and enforced by hooks.

## What it does
You write a specification; the plugin's workflows carry it through stories and waves as Claude Code
sessions, and its hooks enforce the rules while they run. Tests come before code, review is
adversarial, and a release is gated on what the pipeline measured, not on what anyone promises. The
command-line tool `vsdd` inspects and steers a project between sessions.

## Requirements
- Claude Code 2.1.331 or later, and Python 3.11 or later, which `uv` locates but never downloads.
- `uv`, `git` and `gh`.
- macOS or Linux.

## Install
In Claude Code, run:

    /plugin marketplace add bohica-labs/claude-mp
    /plugin install vsdd-factory@claude-mp

## First steps
Inside the project the pipeline is to work on, run `/vsdd-factory:setup`. It checks the tooling,
initialises the project and briefs the session. `/vsdd-factory:status` shows where things stand at
any moment, and `vsdd doctor` examines a project that looks unwell. Begin with
docs/getting-started.md.

## Documentation
- [Getting started](docs/getting-started.md): for a new user.
- [Concepts](docs/concepts.md): for a new user.
- [Running the pipeline](docs/running-the-pipeline.md): for a user.
- [Configuration](docs/configuration.md): for a user.
- [Observability](docs/observability.md): for a user.
- [Troubleshooting](docs/troubleshooting.md): for a user.
- [Migrating from a release candidate](docs/migrating-from-rc.md): for release-candidate users.
- [Reference](docs/reference/): for lookup.
- [Architecture](docs/architecture.md): for a contributor.

## Contributing
- [CONTRIBUTING.md](CONTRIBUTING.md): the layout, the check command, how to add a part.
- [RELEASING.md](RELEASING.md): the release procedure.
- [CHANGELOG.md](CHANGELOG.md): what changed, version by version.

## License
MIT. The text is in LICENSE.
