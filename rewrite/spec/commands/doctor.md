---
kind: command
id: doctor
package: T1
sources: [BLUEPRINT.md#4.9, packaging.md#2.10, BLUEPRINT.md#5.5]
---

# `vsdd doctor`

Operator tool ([[topic:command-conventions]]), run by the main session.

`vsdd doctor` checks `uv`, a Python at the floor that `uv` can find without the network, git, `gh` and its login,
the Claude Code version against the floor, the project's state (none, pre-1.0, 1.0), and that the event log is
writable. Warns about Docker and Node, which only the observability stack and the `npx` servers need. It is the
first thing `docs/troubleshooting.md` tells a person to run, in place of the diagnostics section of the old
`CLAUDE.md`.

`vsdd doctor --install-shim` writes the terminal shim ([[packaging:terminal-shim]]). `doctor` also checks each
sandbox need ([[packaging:sandbox-needs]]) — it is run through the Bash tool by `setup` — the attribution setting,
that `commands.run` takes its port from `{port}` or `$VSDD_PORT`, tracked product files that fall in no path class,
Node for the export tools, and whether the hooks are live: run through the Bash tool it looks for the caller marker
of its own call, as the survey does ([[topic:caller-identity]]); run in a terminal it says the hooks cannot be
checked from there. Only the main session may run `doctor` through the Bash tool.

A missing Python 3.11 or newer is not something the plugin fixes. `vsdd doctor` starts through the launcher with
`--no-python-downloads`, so it cannot start on the very machine that lacks one; the launcher's message names the
terminal command, `uv python install 3.12`, and that is the one fix. There is no `vsdd doctor --fix`.

Built by package T1 ([[package:T1]]), which depends on B3 and H9.

## The integration and release branches (decision D38)

What protects the two branches in each delivery mode is decision D38 ([[doc:decisions-later]]), and it
is stated there only. This section is the check that decision names. It is not on the thin slice path.

In a project whose `delivery.mode` is `pr`, `doctor` asks the host about the integration branch and the
release branch ([[config:branches]]) and prints one line for each: one line where both names are one
branch, and in a hub the lines of each member repository in `pr` mode, with its own branch names
([[config:repo]]). The host is the one behind the integration branch's remote, found as delivery finds
it ([[topic:worktrees]]). A branch counts as protected when the host's answer shows two things: a rule
in force on the branch requires a pull request for every change to it, and the login that asked may
not push past that rule. Each line gives one of three answers.

- `protected`: the host answered and both hold.
- `not protected`: the host answered and one does not hold. The line says which, and names the fix: on
  the host, require a pull request before merging into `<branch>` and do not let this login bypass it.
  The rule must not cover the state branch, which the tool pushes directly ([[topic:state-commits]]).
  Until then only the rule [[rule:merge-guard]] stands between an agent and that branch.
- `unmeasured`: anything else, with the reason: no remote is found, the remote is on a host the factory
  cannot ask (GitHub only in 1.0), `gh` is missing or not logged in, the host did not answer inside the
  time limit, the login may not read the branch's rules, or the answer could not be read. The line says
  that the branch may be unprotected and what would let `doctor` measure it.

Nothing but a host's answer that shows both things gives `protected`: there is no default, and a call
that would ask for a credential is stopped and counts as no answer. `not protected` and `unmeasured`
are printed as warnings, apart from the checks that passed, and do not change the exit status; under
`--json` each branch is an entry with `branch`, `login`, `answer` and `reason`. Whether git pushes
under the login that was asked is not measured, which is why every line names that login.

The check only reads. It changes nothing on the host or in the project, it refuses nothing, and no
other command reads its answer: what to do about a branch is the person's choice.

In `local` mode there is no host to ask and `doctor` makes no call. It prints one line instead, which
says that the two branches are guarded by the rule `merge-guard` only and gives that rule's limit
([[rule:merge-guard]], "Limit"). Outside an initialised project there is no delivery mode, and
`doctor` prints neither.

The question goes through the delivery's host module, as every call to the host does
([[command:story-deliver]]). Delivery never asks it, and it is defined here only. Package T1 adds this
one read-only question to the module, and its answers to the module's test stand-in, once package G4a
has built the module for `pr` mode ([[package:G4a]]), and settles in code which of the host's
interfaces answer it. T1 ships a case for each answer against that stand-in: both things shown; no
rule; a rule this login may bypass; each cause of `unmeasured`, none of which may print `protected`;
and local mode, which must make no call.

## Team use (decision D33; built when the build widens)

With team use on, `doctor` prints the lines of the preflight ([[table:team-checks]]): the git floor, the
plugin floor, a shallow clone, the identity git would use, the upstream of each factory branch, and
whether the remote answers a listing. It also prints the address each factory branch is pushed to, with
any user or password part removed, for people to compare between clones; the length of the state
branch; and what the factory needs of the repository's own rules ([[topic:team-sync]], "A remote with
its own rules"). Whether the clone may push stays unmeasured, and `doctor` says so.

## Shipped scripts only (decision D36; built when the build widens)

`doctor` prints two groups of lines from functions that packages P1 and P5 deliver, and takes them when
T1 is built. From O-INSTALL: each installed workflow script against the manifest, the manifest itself
when it cannot be read, the `PostToolUse` wire, the running Claude Code against the version the plugin
was tested through, and the variable that stops a session writing its records. From O-REPORT: the
refused calls, the launches that could not be read, and this session's launches. Both are rows of
[[table:script-origin-proof-checks]]; neither changes the exit status, and `doctor` runs with the
manifest missing.
