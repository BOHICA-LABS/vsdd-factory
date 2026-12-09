---
kind: rule
id: auto-allow
package: H6
sources: [hooks.md#2.10, hooks.md#2.11.10, hooks.md#2.6, hooks.md#2.3, BLUEPRINT.md#5.4]
---

# auto-allow

New rule (decision D4). Approves the plugin's own routine tool calls so that unattended runs do not
stop on permission prompts. It is the one mechanism for decision D4; static permission rules in a
settings file are only the fallback if a platform change breaks the hook permit, because static rules
cannot be scoped by agent role.

| Registration | |
|---|---|
| Kind | advisor: the rule returns `Permit` and never speaks otherwise |
| Runs on | `PreToolUse` for `Read`, `Grep`, `Glob`, `Bash`, `Edit`, `Write`, `Workflow` and `Skill`. The web and research tools of the `extended` scope come with `rules-secrets` (wave 2), which extends the matcher. |
| Result | `Permit` (`permissionDecision: "allow"`). The runner honours a Permit only when no rule returned `Block` or `Advise`. A row that rests on another rule's judgement permits only while that rule judges the call at full strength (`ctx.judges`). |
| Fails | open — no permit means the normal permission prompt |
| Relax | a scope, not a strength: `off`, `core` or `extended`, written by `vsdd init --auto-allow` from the answer `setup` collected (decision D4). See [[topic:tool-call-approval]]. |

Changed promises: a session start no longer calls `[hooks.rules.auto-allow]` unknown; `Workflow` now
starts the runner, and so does `Read` — within the runner's latency bound (120 ms on macOS, 250 ms
on Linux: [[packaging:tests-python]]; [[topic:hook-platform-facts]]).

The platform probe of 2026-11-23 proved the permit in the default permission mode, in the main session,
a dispatched agent and a workflow step. In the `auto` mode, which the user's own sessions use, the
platform allowed the unapproved control call too, so there the rule changes little: it matters most
for the default mode and scheduled headless runs. Whether the permit is honoured for
the `Workflow` tool is [[doc:platform]] item 30; if it is not, `setup` writes one static allow rule
for this plugin's workflows.

## Part one: the built-in permit (always on, narrow)

- a `Read` of a file under the plugin's `methods/`, `templates/`, `assets/` or `skills/` directory;
  a `Grep` or `Glob` rooted there under the same resolved-path rule (`plugin-search`);
- a `Bash` command that is exactly one call of the `vsdd` command (`vsdd ...` or `vsdd -C <dir> ...`)
  with no pipe, redirect or second segment, whose subcommand the caller's row grants. For the main
  session only read-only subcommands are permitted this way; anything that changes state still
  asks — a person-only subcommand excepted: gate-guard refuses it for every caller, and this rule
  gives no permit.

Tool commands take their inputs as arguments or as a file under the temporary directory, never on
standard input, so a clerk's command never needs a redirect; free text travels percent-encoded in an
argument, and the spike commands take files the runner writes. It exists so that an agent is never
prompted for reading its own procedure or calling the plugin's own command
(`agents-skills.md` N-HOOK-6).

## How a command is read

Every Bash decision after the built-in part is a match of the whole raw command text against one
positive grammar (`ORCH-3`); nothing is approved because nothing dangerous was found. The text is
tokens separated by spaces or tabs — words and the fixed tokens `&&`, `|`, `;`, `2>&1` and
`2>/dev/null` — where a word
is a bare word of the safe characters `A-Z a-z 0-9 _ @ % + = : , . / -` (not starting `=`), or a
bare prefix ending `=` followed by one single- or double-quoted literal. Under `git log` and
`git diff` alone (ORCH-1579) a bare word may also be a HEAD form — `HEAD`, `HEAD~<n>`,
`HEAD~<a>^2`, `HEAD~<a>^2~<b>`, `HEAD~<a>^2~<b>^2`, `HEAD~<a>^2~<b>^2~<c>`, or a range
`<one>..<other>` of two of them, standing as an operand of the subcommand before its `--` —
never as the `-C` folder, the value of `-n`, or a path after `--` — the one place a `~` or `^`
stands in a word. A single-quoted literal
holds no `'` and no character below U+0020 or U+007F; a double-quoted one none of `" $ \` \ !` and
no such control character. A word also ends where `&&`, `|`, `;` or its quoted literal ends, so a
separator may stand without blanks around it; `2>&1` is a token of its own — never inside a word
(`pytest -q2>&1`, `x 12>&1` are outside the grammar) and only after a blank (`pytest -q 'x'2>&1`
is outside too: the shells read the word `x2` with a plain `>&1`) — and it is only the last token of
a call, where `2>/dev/null` is a token under the same rules, a look call's alone (below). `&&`, `|`
and `;` separate calls and never stand first, last or together. A call's first token is a bare word
with no `=`, beginning with a letter, a digit, `_`, `.` or `/`; a text over 8192 characters is
outside the grammar. One reading of one grammar for every shell.

The parsed command (`shell.parse`) is the second gate: the parse must agree with the grammar's
reading call for call — the same programs, arguments and joiners, no assignment, and no redirect
but the dup's `2>&1` and the look call's `2>` to `/dev/null`. An optional leading `cd <one
argument>` joined by `&&` — the argument
absolute or beginning `./` or `../`, since a bare name may be diverted by `CDPATH` — moves the
calls after it and is approved by nothing itself; a `cd` anywhere else approves nothing. Each
remaining call is
then approved by the first form that holds (below), or there is no permit.

A command outside these forms is not refused: it meets the ordinary permission prompt. To have one
approved, run it as one of them. The methods that run a project command carry the
spelling an agent types (`plugins/vsdd-factory/methods/`), held by the lint
`tests/lint/test_method_command_spelling.py`; the limits of [[topic:tool-call-approval]] are what
an agent meets when it types another.

The forms, at the scope the row names, are:

- `filter` (`core`), a call that follows `|`: `head`, `tail` or `wc` with options of the read table
  and no operand; or `grep` with the options of the read table but `r`, one operand and no `-e`.
- `command` (`core`: the `build` and `test` keys of `[commands]` and of each `[[component]]`;
  `extended`: the other string keys but `test_report`): the configured-command match of D5 below.
- `git` (`core`): `git [-C <dir>] <sub>` with the git table's subcommand and options (`GIT` in
  `py/vsdd/rules/auto_allow.py`; the writes `add`, `commit`, `rm`, `mv` and `restore` are family
  `git-commit`, judged by `merge-guard`; the reads `status`, `diff` and `log` are `git-read`; the
  row `log` takes the flags `--decorate` and `--first-parent` and the count `--skip=<n>`,
  ASCII digits),
  the row's `commands` holding the family or `*`, every operand inside the worktree, and for
  `rm`, `mv` and `restore` a literal path of a file — no pathspec magic (an operand starting `:`),
  no empty word, no glob character (`*`, `?`, `[`, `\`; git's glob spans `/`), and no folder, which
  `rm`, `mv` and `restore` remove or rename whole — `rm` of one takes `-r`, a flag the row lacks,
  and a `mv` destination that is a folder gets none. No write verb's operand, in any reading (in
  `add` and `commit` after a pathspec's magic too) nor the folder such a call runs in (a `-C`
  folder as typed and resolved, a leading `cd`; no link followed) holds a part named `.git`,
  case-folded; the git form's other readings (the index overlaid with HEAD, the folder that must
  stand on the disk, the rest) stand in [[topic:tool-call-approval]].
  Limit: `the worktree` is a story or spike worktree of the project — the hook knows no caller's
  story, so a second story's operands read as inside (case row `git-rm-other-story`). An
  operand on the disk reads from the disk: where the index holds a folder under a file's name,
  `restore` acts on its entries.
  The form reads `git` alone, which the family `git-read` also holds
  ([[table:command-families]]): the host tools' read commands meet the ordinary prompt.
- `read` (`extended`): `ls`, `cat`, `head`, `tail`, `wc`, `grep`, `rg` or `find` with the options of
  the read table (`READ` in `py/vsdd/rules/auto_allow.py`), every operand and option value inside
  the worktree, `read-walls` and `secrets` judging; a recursive reader (`rg`, `find`, `grep` with
  `r`, `ls` with `R`) only for a row whose `read_deny` names no product class.

## Part two: the project's scope (decision D4)

The answer is `[hooks.rules.auto-allow] scope` in `factory.toml`. `setup` asks the person before it
runs `vsdd init`, and passes the answer as `vsdd init --auto-allow <scope>`, because `init` is the one
moment the plugin writes that file; on a project that is already initialised, `setup` shows the two
lines to add.

### `off`

Only the built-in part above.

### `core`

What decision D4 lists, made to work unattended.

- Edits inside story and spike worktrees and the state directory by a plugin agent, with `Edit` or
  `Write`: the target and the resolved file both lie in a story or spike worktree of the project or
  under `<root>/.factory`, with `write-scopes` and `gate-guard` judging. A builder's scratch file
  is approved too: an `Edit` or `Write` whose target lies under the temporary directory, in no
  project, by a plugin agent whose row grants `git-commit` or `*`, with `write-scopes` and
  `gate-guard` judging, and a `Read` of such a file with `read-walls` and `secrets` judging; a shell command on
  it still asks. The architect's change analysis is approved too: a `Write` that creates a file
  under the temporary directory, in no project, by the row `vsdd-factory:architect`, while the
  project's one live run is of the workflow `feature`, with `write-scopes` and `gate-guard`
  judging — an `Edit`, a `Write` over an existing file, another agent's row, another workflow, and
  a live run that cannot be read or of which more than one is live, get nothing. The platform's
  own folder of the temporary directory (`claude-<digits>/`) gets no permit of the scratch file
  or of the change analysis unless the target lies under `-<project>/<session>/scratchpad/`.
- The project's configured commands (`P3SEAM-09`): the `build` and `test` keys of `[commands]` and
  of each `[[component]]`. A string that reads as one call with no dup matches a call with the same
  program whose raw words begin with the string's, when the call's effective directory is the
  resolved root of the main checkout or of a worktree; any other non-empty string matches the text
  call for call — program, raw words, joiner and dup — against the calls after the leading `cd`, or
  against the whole text's calls when the string carries its own leading `cd`
  (finding `P3OPS-15`).
- `git add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` inside those worktrees, as
  the git form of "How a command is read" gives them, the row's `commands` holding the family or `*`,
  and `merge-guard` judging every write verb of the table ([[topic:rule-model]]).
- A `vsdd` call the caller's row grants, including for the main session `vsdd driver`,
  `vsdd checkpoint brief` and `vsdd note`, which the driver and the brief skill run.
- A `Workflow` call by the main session that starts one of this plugin's workflows by its name and
  nothing else: its `name` is `vsdd-factory:<workflow>` and it carries neither `script` nor
  `scriptPath`. A call that names a shipped workflow runs another text when it also carries
  `scriptPath` ([[topic:platform-proven-4]], item 63), so the name alone approves nothing. Every other
  `Workflow` call, a resume included, is left to the ordinary permission prompt. This is so the driver
  is not stopped at each workflow boundary; whether a run counts is [[rule:script-origin]]'s,
  not this rule's.
- A `Skill` call that names one thing this plugin ships and nothing else: its `skill` is
  `vsdd-factory:<name>`, it carries at most `args`, and `<name>` is a shipped skill
  (`skills/<name>/SKILL.md`), for the main session and this plugin's own agents but a tool-only row,
  or a shipped workflow (`workflows/<name>.js`), for the main session only. The platform runs a
  workflow's command through the same tool: a session that typed `/vsdd-factory:story` called `Skill`
  with that name before it called `Workflow`, and met the prompt (ORCH-396; ORCH-312 records the
  observation as also seen). The permit starts nothing: a workflow is still started by `Workflow`,
  which the row above approves and [[rule:script-origin]] judges. Another plugin's skill, a name that
  is no file of this plugin and a call with any other field get no permit. A real probe of
  2026-12-04 measured the platform honouring the hook's permit for the tool `Skill` (the call decided
  `accept`, source the hook) and accepting the shipped skill `status` by its own configuration
  without the hook, so the prompt the row closes is the one for a workflow's command and for a
  `disable-model-invocation` skill.

### `extended`

`core`, and what a real unattended run also does.

- The other configured commands (`[commands]` keys but `test_report`, each `[[component]]`'s too),
  matched as the `command` form gives them.
- A fixed list of read-only commands inside the caller's own worktree: `ls`, `cat`, `head`, `tail`,
  `wc`, `rg`, `grep` and `find` with the options of the read table (`READ` in
  `py/vsdd/rules/auto_allow.py`), every operand and option value inside the worktree, `read-walls`
  and `secrets` judging; a recursive reader (`rg`, `find`, `grep` with `r`, `ls` with `R`) only for
  a row whose `read_deny` names no product class.
- The new reads of a builder's row: reads joined by `;`, the `2>/dev/null` token on a look call,
  the look call itself (bare `ls` or `cat`, absolute operands inside one story worktree), and the
  tool's `config --json` into `head` — G-WHO, the seven conditions, every limit:
  [[topic:tool-call-approval]].
- A `curl` call to the loopback port of a product that `vsdd env start` started for the run, by a
  caller's row whose `vsdd` holds `env` (`rules-secrets`, with the port lookup of `jobs-rest`), with
  `secrets` judging: the closed grammar of `webcalls.loopback_call` — every word a flag, a valued
  option with its value or an address, each address loopback on a recorded port.
- A browser navigation (`browser_navigate`) to a loopback address on such a recorded port, by a
  caller's row whose `vsdd` holds `env`, with `read-walls` and `secrets` judging.
- `WebFetch`, `WebSearch` and the research tools under `secrets`, for a plugin agent's row
  (`rules-secrets`).
- Not built yet, each until its owner lands: any Bash command of a spike runner inside its own spike
  worktree (an allow-list cannot read "every path" of an arbitrary command; decision D39, answer 10);
  `git` subcommands beyond the five of the git table (`rules-bash`, wave 3, after the one git reader
  of shell.py); `[[repo]]` command overrides (the hub, wave 4); `MultiEdit` and `NotebookEdit` (the
  spec names `Edit` and `Write`; the limit stands until a decision widens it). Each gets no permit
  meanwhile.

`extended` goes beyond the list in decision D4, so the plugin never turns it on by itself: `setup`
describes both scopes and the person chooses. With `core` alone a wave in the default permission mode
still raises prompts for builders' read-only commands and every spike experiment. Without any
scope, plugin agents (which cannot set a permission mode) prompt for every such call and an
unattended run stalls. The smoke tier counts prompts in the default mode for one builder
step and one experiment spike, and the greenfield proof counts them for a wave; an experiment spike
still meets prompts for commands outside the forms.

## Interaction with the caller marker

The caller-marker rewrite is one more thing `auto-allow` and `tool_only` must accept: the runner adds
the `VSDD_CALLER=<key>` prefix after every rule has judged the command as the caller typed it. A
rewrite grants nothing (item 39), so no static rule matches the prefixed command: in `core` every
granted `vsdd` call gets a Permit, which travels with the runner's `updatedInput`; at `off` the main
session's state-changing calls ask, unless gate-guard refuses them outright. See
[[topic:caller-identity]].
