---
kind: skill
id: setup
package: K1
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5, state.md#mounting]
---

# setup

Makes a project a factory project, mounts state on a fresh clone, or prepares the import of pre-1.0 state (it
runs `vsdd import --dry-run` and hands the person the import command, which only a person may run).

Invoked by: person.

Frontmatter beyond `name`:

```
description: "Makes this project a factory project, mounts factory state on a fresh clone, or prepares the import of pre-1.0 state."
disable-model-invocation: true
argument-hint: "[--hub]"
```

## What it does

Instructs the main session, in this order. The skill reads the condition first, by `vsdd status --json`,
which writes nothing: a joining clone and a ready project need no scope question.

1. The arguments are nothing or `--hub`; anything else: say so and stop.
2. `vsdd status --json`; read `condition`. `none`: steps 3, 4 and 8 to 11. `unmounted`: 5, 8 to 11.
   `legacy`: 6. `ready`: 7 to 11. `partial`: name `/vsdd-factory:status --fix`, and stop.
3. Ask the decision D4 question before anything is written: may the plugin approve its own routine tool calls,
   and at which scope (`off`, `core`, or `extended`, each described; `extended` is recommended for unattended
   runs). Never choose for the person: with no answer, stop, nothing has been written.
4. With `--hub`, first run `vsdd repos scan --list`; when it does not exit 0, say that this build cannot set
   a hub up, and stop, nothing has been written; else the person confirms the list. Then run
   `vsdd init --auto-allow <scope>`, with `--hub` for a confirmed hub. `init` is the one moment the
   plugin writes those keys, which is why the questions come first.
5. On a clone that joins a project: offer the host name as this clone's label (`vsdd init --label
   '<label>'`). A reply of `state` `unmounted` lists `remotes`: ask which the team shares, then run
   `vsdd init --remote <remote>`, with the label if given. Show `notice` word for word, `team`, and from
   `vsdd config --json` the scope, the delivery mode, the branches and the commands: the shared settings.
   The skill writes none of them and asks no scope question.
6. On pre-1.0 state `init` converts nothing: run `vsdd import --dry-run`. The session's call carries no
   caller key (no factory.toml stands, so the hooks write no marker, D24) and is no terminal, so the
   answer withholds every old name for it (ORCH-195). On `blocked`: show the count of uncommitted files
   that `next` gives and stop, telling the person that `vsdd import --dry-run` in their own terminal names
   the files. Else show `counts`, `worktrees`, `report` and the withheld sentence of `next`, tell the
   person the same, ask step 3, and give the person the `vsdd import --auto-allow <scope>` command as
   text: only a person may run it, in their own terminal, in this directory. With no `vsdd` on their path
   there, the launcher line is given as text instead
   (`sh "${CLAUDE_PLUGIN_ROOT}/bin/vsdd" import --auto-allow <scope>`). They type `/vsdd-factory:setup`
   again afterwards.
7. On a ready project: say it is initialised, show the scope and, as text, the two lines that set it in
   `.factory/factory.toml` (`[hooks.rules.auto-allow]` and `scope = "<scope>"`): a person changes the
   second, or adds both.
8. Show the detected configuration, any tracked file that falls in no path class (with its count), the
   checks not `ok`, and which lines of `factory.toml` to edit if a value is wrong (no tool call can write
   that file).
9. Run `vsdd doctor` ([[command:doctor]]).
10. Tell the person what `doctor` printed about the integration and release branches ([[command:doctor]],
   "The integration and release branches"), in words and not only as output. In `pr` mode: for a branch
   that is `not protected`, say that the factory relies on the repository's own protection there
   (decision D38, [[doc:decisions-later]]), give the fix `doctor` names and leave the choice to the
   person; for one that is `unmeasured`, say that it may be unprotected, never that it is fine, and give
   what would let `doctor` measure it. In `local` mode, pass on the one line. Ask nothing, go on to the
   next step whatever the answers are, and make no call that changes the repository's rules on the
   host: that is the person's act. At a `project.storybook` warning the person registers the project's
   Storybook server in `.mcp.json` at the project root, under the name `storybook`; until then the UI
   methods read its `index.json`. A person creates the remote and sets `delivery.mode`: setup does
   neither.
11. Offer, each with the person's confirmation: the terminal shim (`vsdd doctor --install-shim`); the setting
   that disables Claude Code's commit attribution — the settings file written whole, that key added and
   every other kept; moving build conventions out of the project's `CLAUDE.md`, by dispatching the
   `architect` with the method `conventions`, because the main session may not write `conventions.md`; and
   moving the sections of `CLAUDE.md` that describe the old process to `docs/archive/CLAUDE-pre-1.0.md`, which
   the main session edits and the person commits. Nothing is committed by the skill.

The answer the session gives ends with what the skill relays, and names no command, skill or workflow that
neither the skill file nor the output of a command it ran names: the notice `init` returns and the fixes
`doctor` names are the skill's to relay, though the file itself never names them.

`vsdd init` (run by this skill) does one of three things at first mount: with no state branch anywhere it
creates the orphan branch with a first commit holding `factory.toml`, `notes.json` and `.gitignore`, and
mounts it; with a state branch on the remote or locally it mounts that; with pre-1.0 state it converts
nothing, reporting `legacy` (the mounting rules are the state design's).

## Team use (decision D33; built when the build widens)

On a clone that joins a project, `setup` shows the shared settings it found, the decision D4 scope among
them, and writes none. When several remotes of the clone hold the state it asks which one is the
repository the team shares, and it offers the machine's host name as the clone's label, which the
person may replace. It shows the notice `init` returns when it mounts state another clone wrote while
team use is off ([[table:team-checks]], T-JOIN). The passage that offers team use and shows the line to
add is delivered by package M5, once the team proof has passed ([[packaging:proof-team]]).
