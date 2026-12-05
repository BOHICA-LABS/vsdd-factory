---
name: setup
description: Makes this project a factory project, mounts factory state on a fresh clone, or prepares the import of pre-1.0 state.
argument-hint: "[--hub]"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

Long commands of this file run with the Bash tool's `timeout` at 600000. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else. A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop. Unless the project's auto-allow scope already allows a call, the call asks for the person's approval.

```sh
vsdd status --json
vsdd repos scan --list
vsdd init --auto-allow <scope>
vsdd init --auto-allow <scope> --hub <members>
vsdd init --hub <members>
vsdd init
vsdd init --label '<label>'
vsdd init --remote <remote>
vsdd init --remote <remote> --label '<label>'
vsdd import --dry-run
vsdd config --json
vsdd doctor
vsdd doctor --install-shim
```

1. The arguments are nothing or `--hub`; anything else: say so and stop.
2. Run `vsdd status --json`; read `condition`; an exit 2 without one counts as `none`. An exit 1 with `condition` `legacy` or `unmounted` is that answer. `none`: steps 3, 4 and 8 to 11. `unmounted`: 5, 8 to 11. `legacy`: 6. `ready`: 7 to 11. `partial`: name `/vsdd-factory:status --fix`, and stop.
3. Ask the scope question. `off` approves none of them: each such call asks. `core` approves the build and test commands of `[commands]` and of each `[[component]]`; `extended` approves the other configured commands too, never `test_report`, and the read-only commands inside the caller's own worktree, and is recommended for unattended runs. Never choose for the person. With no answer, stop: nothing has been written.
4. With `--hub`, first run `vsdd repos scan --list`. It exits 2 with the report when it found repositories and 0 with none; any other answer is a refusal: show it and stop. Repositories found: the person confirms the list; none found: the person names the members. `<members>` is `--member <name>=<path>` once a confirmed repository, as listed. Then run `vsdd init --auto-allow <scope>`, with `--hub <members>` for a confirmed hub: `vsdd init --auto-allow <scope> --hub <members>`. Each of the two calls asks for the person's approval unless the scope allows it.
5. Offer the host name as this clone's label. Run `vsdd init`, or `vsdd init --label '<label>'`. A reply of `state` `unmounted` lists `remotes`: ask which the team shares, then run `vsdd init --remote <remote>`, with the label if given: `vsdd init --remote <remote> --label '<label>'`. Show `notice` word for word, `team`, and from `vsdd config --json` the scope, the delivery mode, the branches and the commands: the shared settings. Write none of them and ask no scope question. Unless the scope allows the call, it asks for the person's approval.
6. Run `vsdd import --dry-run`. On `blocked`: show the count of uncommitted files that `next` gives and stop, telling the person that `vsdd import --dry-run` in their own terminal names the files. Else show `counts`, `worktrees`, `report` and the withheld sentence of `next`, and tell the person that `vsdd import --dry-run` in their own terminal names the files it withholds; do step 3; then give the person the import line as text. Only a person may run it, in their own terminal, in this directory. With no `vsdd` on their path there, offer the shim of step 11(a) first, or give the launcher line as text. They type `/vsdd-factory:setup` again afterwards. Stop. Unless the scope allows the call, it asks for the person's approval.

```text
vsdd import --auto-allow <scope>
```

```text
sh "${CLAUDE_PLUGIN_ROOT}/bin/vsdd" import --auto-allow <scope>
```

7. Say the project is initialised; show the scope from `vsdd config --json` and, as text, the two lines that set it in `.factory/factory.toml` — a person changes the second, or adds both. With `--hub`, the hub is confirmed now: run `vsdd repos scan --list` and build `<members>` as step 4 has it, then run `vsdd init --hub <members>`, and show `hub.block` from its answer as text to paste. Then run `vsdd init`, which changes nothing here; unless the scope allows the call, it asks for the person's approval.

```text
[hooks.rules.auto-allow]
scope = "<scope>"
```

8. `init` exited 0: show `detected`, `undetected`, the `checks` not `ok`, `unclassed` with `unclassed_count`, `leftovers`. No tool call can write `.factory/factory.toml`. A wrong value is a line the person changes in the file `config` names. Another exit: show the message and stop.
9. Run `vsdd doctor`. Exit 0 or 1: show it and go on. Unless the scope allows the call, it asks for the person's approval.
10. Tell the person what `doctor` printed about the integration and release branches, in words and not only as output: for a branch that is `not protected`, the factory relies on the repository's own protection, and the person chooses after the fix `doctor` names; for one that is `unmeasured`, say that it may be unprotected, never that it is fine, and give what would let `doctor` measure it; in `local` mode, pass on the one line. Ask nothing, go on to the next step whatever the answers are, and make no call that changes the repository's rules on the host. At a `project.storybook` warning, the person registers the project's Storybook server in `.mcp.json` at the project root, under the name `storybook`; until then the UI methods read its `index.json`. A person creates the remote and sets `delivery.mode`: setup does neither.
11. The four offers, each only on a yes. (a) Run `vsdd doctor --install-shim` — unless the scope allows the call, it asks for the person's approval. (b) The `fix:` of `machine.attribution`: write the settings file it names whole, with the Write tool, as valid JSON, that key added and every other kept. Without it, a commit whose message carries Claude Code's trailer is refused by the factory's git rule. With it, a line the model writes itself, such as 'Generated with Claude Code', is still refused: the commit is made again without it. (c) Dispatch `vsdd-factory:architect` with the Agent tool, method `conventions` (`methods/conventions.md`), the prompt below and nothing else. On done, remove from `CLAUDE.md` the lines its summary lists, each only if it is there word for word; on blocked, say why and change nothing. (d) Show the headings of the sections on how the factory worked before 1.0; those confirmed go, unchanged, to the end of `docs/archive/CLAUDE-pre-1.0.md` first and are then removed. After (c) or (d): commit nothing, and say: the factory's agents never read `CLAUDE.md`, and an unattended session may not load it, so nothing a factory run needs may live only there.

```prompt
Method: conventions.
Project directory: <project dir>.
Architecture directory: <project dir>/.factory/specs/architecture.
Task: copy the build conventions of <project dir>/CLAUDE.md into conventions.md, leave CLAUDE.md as it is, and list in your summary each line you copied.
This is an on-demand task: no change request, delta record, outline, findings or closing command is given.
```

12. The answer ends with what this skill relays, and names no command, skill or workflow that neither this file nor the output of a command it ran names.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
