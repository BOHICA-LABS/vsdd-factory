---
kind: topic
id: skill-file
sources: [agents-skills.md#2.12]
---

# Skill files

Thirteen skills, in directories `<plugin>/skills/<name>/` with a `SKILL.md` each, invoked as
`/vsdd-factory:<name>`. One, `status`, is model-visible. A workflow is already a slash command
(`/vsdd-factory:<workflow>`), so no skill exists to start one, with one deliberate exception: `drive`, which
follows the route from one workflow to the next so a person does not type each command.

## The two shapes

A skill either instructs the main session or runs in a forked agent:

- **Main-session instruction.** `disable-model-invocation: true`, so only a person can run it; the body tells
  the main session what to run or dispatch, and relays what comes back. Eleven of the thirteen.
- **Forked.** `context: fork` with `agent: vsdd-factory:<name>` naming an existing agent (a lint-checked fact);
  the skill body becomes that agent's task. `research` and `retro`.

The skeletons of both shapes are in the skill files themselves ([[skill:decide]] and [[skill:research]] carry
them verbatim). The frontmatter keys beyond `name` and `description` used by the roster are
`disable-model-invocation`, `argument-hint`, `context` and `agent`.

## Why only one model-visible skill

The platform spike measured about fifteen cents of fixed context per agent start, and noted that skill
listings are part of it. The model needs to find one thing on its own: where the project stands. A question
that needs an experiment is answered by the `spike` workflow or by dispatching the spike agent, neither of
which needs a skill. Everything else is either started by a person or is a workflow. Agents themselves are
found through the agent listing, which is why the 20 descriptions are one sentence each.

Because `defer` cannot be invoked by the model, the old rule that only a person may defer work is enforced by
the platform and not by a paragraph of prose.

The lint budget for skills: exactly one file without `disable-model-invocation: true`, and it is `status`;
its description at most 400 characters; `SKILL.md` at most 150 lines; no skill has a workflow's name
([[topic:seams-agents]]).

## The frame

One frame for the twelve skill files of packages K1, K2 and K3b: every skill but `preview`. Each of the
three packages holds its own four files to it in its lint, a quoted sentence word for word.
`lint-close` (B6) holds every skill file to it in L-SKILL; `preview` is the exception, named so in the
checker (`preview` carries the frame exemption K3a), and the exemption is held current: a skill the frame
exempts that comes to pass every clause is named, for its exemption is stale. The lint checks are
[[table:lint-checks]]. A paragraph is cited by its letter.

**F-a. File and frontmatter.** `skills/<name>/SKILL.md`, the only file of its folder, within the line
cap above. Frontmatter keys in this order and no other: `name` (the folder's name); `description`;
`argument-hint` (double-quoted; absent in `drive`, which takes no argument);
`disable-model-invocation: true` (absent in `status` only); then, in a fork, `context: fork` and
`agent: vsdd-factory:researcher`. No tool list. `description` is the one the skill's spec file gives:
its skeleton's (`decide`, `research`), else the `description:` line of its frontmatter block, else the
sentence under its title; one line, double-quoted when it holds `: `. A description that is worded
when the skill is built is written into the spec file's frontmatter block. L-SKILL holds the key set
of every skill; the order is held for these twelve, so `preview` stands as built.
The frontmatter block of a skill's spec file gives keys and values and sets no order: the order in
`SKILL.md` is this one, whatever the block's.

**F-b. Arguments.** A main-session skill that reads arguments opens its body with the line
`Arguments: $ARGUMENTS`. A fork holds `$ARGUMENTS` once, on the labelled line of its task
(`Topic: $ARGUMENTS`, `Scope: $ARGUMENTS`). `decide`, whose arguments the hook reads, and `drive`,
which has none, hold no `$ARGUMENTS`. The platform replaces the variable with the typed text, whole,
in a typed main-session skill, in a skill called through the Skill tool and in a fork's task
([[topic:platform-proven-8]], item 100), so the line stands as written.

**F-c. Blocks.** Three kinds of fenced block and no other, each named by the word on its opening
fence. `sh`: commands the main session runs, one a line. `text`: a line for the person alone, a
command only they may run or a line they add to a file. `prompt`: a dispatch prompt (F-h). A file
that holds an `sh` block says once, in these words: "An `sh` line is run as one Bash call that holds
that line, its placeholders filled, and nothing else." A fork holds no fence.

**F-d. Command form.** An `sh` line is bare `vsdd <words>`, with no `-C`, and within the grammar of a
call that gets a caller marker ([[topic:caller-identity]]): bare words of safe characters and
single-quoted strings. A placeholder is `<lower-case words>`. The launcher finds the project by
walking up from the session's directory (`py/find-root.sh`), and a command reads a relative path from
the directory the call runs in. Every `vsdd` command a file names, in a block or in a backticked
span, is registered; the one exception is `repos scan` in `setup`, which the lint of K1 lists as not
built until package W12 registers it. Why bare: the spec names its commands so, and with no project
path in the line no path can break the grammar and cost a call its caller marker, which `driver on`
and `driver pause` refuse to do without.

**F-e. Values.** Free text and paths stand in single quotes in the line (`'<title>'`, `'<path>'`): a
bare word that holds a space, a non-ASCII letter, `[` or `*` is outside the grammar. An id, a number
or a word of a closed list (`<scope>`, `<lens>`, `<decision id>`, `<remote>`) may stand bare. No value
holds a single quote: free text is reworded; a path that holds one is not run, and the person is
told. Percent escapes are written only on the options of a command that decodes them, which among
these skills is `defer add`: there `%` is `%25` and a single quote is `%27`, and the step says so.
Nothing else is ever escaped: `retire`, `validate`, `path`, `render diagram`, `review prepare`,
`note`, `obs` and `export pdf` take a value as typed.

**F-f. Failure.** Every main-session file but `decide` ends with the section `## If something fails`,
which begins, in these words: "A command that exits 127, exits with a code this page does not name,
or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do
not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what
its `Instead:` line says." What the skill adds for itself follows (its refusal messages; in `drive`, the one
retry of a `vsdd driver` line whose call carried no caller marker, and `vsdd driver off`).

**F-g. Plugin root, workflows.** `${CLAUDE_PLUGIN_ROOT}` stands only in a `text` line (`setup`'s
launcher line; [[topic:platform-proven-6]], item 73). No other plugin variable, no Markdown link, and
no Read of a file under `skills/`: the `plugin-read` row of [[rule:auto-allow]] approves `methods/`,
`templates/` and `assets/` only. `Workflow` is named in `drive` alone.

**F-h. Methods and prompts.** Each method a file dispatches or forks to is named once with its
relative file, in the form `` `<name>` (`methods/<name>.md`) ``, never with a root: in a table's
Method cell or a step's sentence, outside every `prompt` block; in a fork, on its `Method:` line.
This is what the reach clause of L-METHOD reads (a skill names the method); `decision-record`,
`diagram`, `data-model`, `conventions`, `brief` and `review-diff` are reached through these skills
alone. A `prompt` block is labelled lines, each ending in a full stop. Its first two are
`Method: <name>.` and `Project directory: <project dir>.`, where `<project dir>` is the directory the
session started in. It names no file of the plugin. The on-demand form, for a dispatch that writes an
artifact outside a run (`author`, and `setup`'s dispatch of the architect for the build conventions),
is: those two lines; the agent's directory line (the architect's is
`Architecture directory: <project dir>/.factory/specs/architecture.`); `Task: <the task>.` (for
`conform`, a `File:` and a `Problems:` line); and last, in these words: "This is an on-demand task:
no change request, delta record, outline, findings or closing command is given."

**F-i. Readers and their tests.** Each package's reader of skill files is its own: none is a shared
name and none imports another's. A reader takes the fenced blocks out first (from a line that begins
with three backticks to the next such line) and reads them by their lines, then collects backticked
spans from the rest. The lint of each package is shown to find a misspelt `vsdd` command in backticks
after a block. A quoted sentence of this frame is looked for with each run of white space folded to
one space, so a file may wrap it.
