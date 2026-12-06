# Configuration

What a person sets, where it lives, and what no setting changes. The full
list of keys, with their types and their defaults, is generated from the
configuration schema in `docs/reference/configuration-keys.md`.

## The project file

A factory project keeps its configuration in `.factory/factory.toml`. The
file starts with `schema = 1` and holds one table per concern: `project`
(the name, languages and layout), `branches` (the integration, release,
story and spike branch names), `commands` (the commands the green and red
gates run: build, test, lint and their report forms), `paths`, `delivery`,
`limits`, `spikes`, `hooks` and the rest. `vsdd config` prints the effective
configuration as data, including every default the file leaves unset;
`vsdd config set <key> <value>` sets one scalar key, and is a person-only
command — the agents ask you, never the other way round.

Two of the measured checks are thinner than their keys in 1.0.
`commands.coverage` is accepted but no gate runs it, and a `coverage.min`
floor fails `vsdd gate release` until you remove it. The clone-fidelity
command runs at the wave gate and the maintenance sweep, but it only replays
a recording made of the real service against the fake: nothing records the
real service again, so when the service changes you record its behaviour
anew yourself.

## API keys

The API keys are optional and are set when the plugin asks for them at
install or later in the plugin's settings: `perplexity_api_key`,
`tavily_api_key` and `context7_api_key`. Research agents use them to search
the web and fetch documentation. Leave them empty to work without them; the
pipelines that need a key say so when they run.

## Tuning a rule

Each hook rule is tuned from `[hooks.rules.<id>]` in the project file: set
`strength` to `block`, `advise` or `off`, with the rule's own options
beside it. `vsdd rules` prints the rule table with each rule's current
strength in this project. Some rules are locked: their strength is fixed by
the design and the project's table cannot relax them — `vsdd rules` shows
which. The rules of the table are `artifacts`, `auto-allow`,
`bash-destructive`, `bash-git`, `compaction`, `decisions`, `gate-guard`,
`lifecycle-log`, `merge-guard`, `purity-advice`, `read-walls`,
`script-origin`, `secrets`, `session-briefing`, `spike-bounds`,
`step-results`, `tests-first` and `write-scopes`; what each one watches,
and which options its entry takes, the generated
[docs/reference/rules.md](reference/rules.md) lists rule by rule.

## Delivery mode

`delivery.mode` decides how the factory lands work. In `local` mode the
story's deliver step merges in this clone, and the integration and release
branches are guarded by the rule merge-guard only, which cannot see git run
by a script, make or an interpreter. In `pr` mode the branches are measured
against the host's own rules, and `vsdd doctor` asks the host about each
branch and answers one of:

- `protected` — the host answered: a rule in force on the branch requires a
  pull request for every change to it, and this login may not push past that
  rule. Nothing is asked of you.
- `not protected` — the host answered and one of the two does not hold. The
  line says which, and names the fix: on the host, require a pull request
  before merging into the branch, and do not let this login bypass it. The
  rule must not cover the state branch, which the tool pushes directly.
- `unmeasured` — anything else, with the reason: no remote is found for the
  branch, the remote is on a host the factory cannot ask (GitHub only in
  1.0), `gh` is missing or not logged in, or the answer could not be read.
  The line says that the branch may be unprotected and what would let
  `vsdd doctor` measure it.

## What no setting changes

No setting relaxes this rule, and the two emergency switches stop the
factory and do not open it. The rule is the one that lets only a step of a
run of a workflow script the plugin ships open a run, act on one or have its
result stored. This check stops Claude from improvising its own version of a
factory workflow, or editing the plugin's, and having the result count. It
is not a security boundary. The factory needs Claude Code's Bash sandbox off, so a session
that set out to forge the records this check reads could do it. The factory's
own test runs check a headless run again afterwards, against Claude Code's
own record of the script it ran; an interactive session is not. Nothing
checks a run of yours again, headless or interactive.
