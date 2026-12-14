---
kind: rule
id: gate-guard
package: H6
sources: [hooks.md#2.10, hooks.md#2.11.10, hooks.md#2.11.1, hooks.md#2.7, BLUEPRINT.md#5.4]
---

# gate-guard

Protects the gates themselves. New rule; it closes the "agent disables its own gate" hole.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tools `Edit`, `Write`, `MultiEdit`, `Bash` |
| Result | `Block` |
| Fails | closed — "the write would land; the agent can simply retry once the fault is fixed" |
| Relax | locked (decision D12) |

## What it blocks

- a write under the installed plugin directory (only when that directory lies outside the project, so
  developing the plugin in its own repository still works);
- a write to the runner's own directory;
- a write to a Claude Code settings file whose result sets `disableAllHooks`, disables or removes this
  plugin, or sets any `VSDD_*` environment variable (which is how a tool call could otherwise switch
  the hooks off for the next session);
- a Bash `claude` call whose words hold `plugin` or `plugins` directly followed by `disable`,
  `uninstall` or `remove`, or `config` directly followed by `set`, `add`, `remove`, `rm`, `get`,
  `list` or `ls`;
- a call of a tool subcommand on the person-only list (the `HUMAN_ONLY` constant of
  `vsdd/rules/gate_guard.py`; [[table:callers]] keeps the design's copy, which a test holds equal);
- a call of a tool subcommand (or a flagged form such as `status --fix`) in a group the caller's row
  does not grant, from `[callers]` in `walls.toml`; `--include-walled` is [[rule:read-walls]]'s, by
  `[reveals]`;
- for the main session, a Bash command that is not one plain call of the tool and of which a segment
  the rule judges is a driver line the marker or the ask is owed to (`driver off` needs no marker), or
  a call whose plain form the runner would decide `ask` (read from the `[callers]` table:
  `checkpoint brief`, `new brief`, `doctor` and the like; a help segment is spared): code `not_alone`
  — the marker and the ask are given to one plain call only, so the joined line would run unmarked or
  unasked, and the remedy names that line to run alone, an unread word written out ([[topic:caller-identity]]).
- a Bash command that assigns a `VSDD_*` variable itself (for every caller, because the runner adds the
  caller marker's key that way, see [[topic:caller-identity]]); `VSDD_CALLER` is the runner's own block
  `caller_forged`;
- a Bash call that reaches the tool's Python other than through `bin/vsdd` (it runs `py/vsdd`,
  `cli.py`, `hook.py` or `launch.sh`, or imports the package from Python), for every caller, so the
  checks on subcommands cannot be stepped around.

There is no canary command.

## How an entry matches

An entry is words, then at most one `--flag`. A call *carries* a flag when one of its `flags`, three
characters or longer, is a prefix of it. An entry *matches* when its words are a prefix of the call's
and the call carries its flag, if any; an entry with no words (`--version`, `--help`, `-h`) matches
only a call with no words whose `option` equals it. An entry's length is its token count. The call is
person-only when a `HUMAN_ONLY` entry matches and no longer `[callers]` entry does (`import --dry-run`).
Its *restricted flags* are the flags of all matching entries. A row grants it when a group it holds
(`vsdd`, or `["read"]` when the key is absent) has a matching entry naming every restricted flag. So
words nest (`gate` grants `gate red`) and a flagged form needs an entry that names its flag, as
`walls.toml`'s comments and "Who may call it" in `SP/commands/` say. Worked examples, granted: main
`status`; main and clerk `status --fix`; clerk and implementer `gate red --story S`; test-writer
`gate red --refreeze`; architect `gate spec --only prd`; main `import --dry-run x`; an untyped step
`--version`. Not granted: implementer `status --fix` and `status --fi`; clerk `gate red --refreeze`;
architect `gate spec`; main `checkpoint`. Person-only: main `import x` and `lock release --forc`;
clerk `init --fresh`.

## What it reads on Bash, and what it cannot

On Bash the rule is an early block that passes what it cannot read, except for a `tool_only` row
(the clerk and the four planners), where passing is the grant and all outside the plain call is
refused: the row's whole Bash text must be one plain `vsdd` call, the grammar the runner marks
([[topic:caller-identity]]). The subcommand words are read by [[#How an entry matches]]. A `VSDD_*`
assignment is read in a segment's assignments — `env`'s too — and in the arguments of `export`,
`declare`, `typeset`, `readonly` and `local`; `VSDD_CALLER` is not read, the runner's `caller_forged`
being its block. "Names the tool's Python" means runs it, or `python3 cli.py` would block in any
project. One rule
decides for every argument position: a segment matches when its program word, or — of a program that
runs a file (a Python of `python`, `python3`, `python3.<n>`, `pypy3`, a shell of
`HEREDOC_SHELL_READERS`, a `uv` or `uvx` segment, `uv pip` included) — one of its arguments, whatever
stands before it, an option's value included, resolves against the segment's directory to one of the
three entry leaves, the plugin's `py/cli.py`, `py/hook.py` or `py/launch.sh`. The run-operand reading
reaches the files under `py/vsdd/`: the operand the program runs — of a Python its first non-option
argument, the values of `-W`, `-X` and `--check-hash-based-pycs` consumed, attached, apart or bundled
behind a value-less flag (`-Wmodule`, `-Xtracemalloc=5`, `-bW module`, `-IX importtime`), a group's
last value letter taking the word after it, read when no `-m` or `-c`
comes before it, unless the `-m` module is one that runs the script named after it (`pdb`,
`profile`, `cProfile`, `trace`), whose operand is read behind the module, or is `runpy`, which runs
the module named after it, the word after it taken (`python3 -m runpy vsdd.cli`,
`python3 -m runpy runpy vsdd.cli`, `uv run --module runpy vsdd.cli`); of `uv run` the program
word after `run` and then that program's run operand, the value options of `uv run --help` consumed,
short spellings included, a short group walked letter by letter, its last value letter
(`p`, `w`, `i`, `f`, `P`, `C`; `uvx` adds `c`, `b`) taking the word after it (`-qp 3.12`), a value
letter before the group's end swallowing the rest of the word attached (`-mp3.12`); of `uvx` and
`uv tool run` the same, `uv run`'s value options consumed
along with their own — `--from`, `--constraints`, `--build-constraints`, `--overrides` and
`--torch-backend`, with the shorts `-c` and `-b` (a `uv tool run` read as `uvx`); of a shell its
script operand — resolves to a file under `py/vsdd/` — so a program that only names those files, a
linter or `py_compile`, is no run of the tool. Or a Python, `uv` or `uvx` has `-m vsdd[.<x>]`,
attached (`-mvsdd.cli`, `-Imvsdd.cli`), bundled (`-Im vsdd.cli`) or apart, `uv`'s `--module` read as
`-m`, and `uv run`'s `-m`/`--module` is a flag — the module is `uv run`'s command word, read past
its value options, short spellings included and a bundled group of short flags that holds `m` read,
the group's letters walked, its last value letter taking the word after it (`uv run -m --no-sync
vsdd.cli`, `uv run -m --directory /tmp vsdd.cli`, `uv run -mq vsdd.cli`, `uv run -mp 3.12 vsdd.cli`,
`uv run -qmp 3.12 vsdd.cli`), `runpy` read there too (`uv run --module runpy vsdd.cli`), a module
there that runs the script named after it handing its operand to the run-operand reading
(`uv run -m cProfile myscript.py` passes, `uv run -m pdb <a file under py/vsdd/>` blocks as its
script does); or a `-c` with
code matching `(^|[;\s])(import|from)\s+vsdd([.\s;,]|$)`, the bundled `-Ic` and the attached
`-c'import vsdd'` included. A word with `$`, or relative with no directory, is not read, and the
check is not applied to a plugin inside the project. A `claude` segment is read by the program word
`claude`, by word pair, wherever the pair stands: `plugin` or `plugins` directly followed by
`disable`, `uninstall` or `remove`; `config` directly followed by `set`, `add`, `remove`, `rm`,
`get`, `list` or `ls` — so `claude -n x plugin disable vsdd-factory`, `claude --debug hooks plugin
uninstall vsdd-factory` and `claude plugins remove vsdd-factory` are read, an opaque segment the
same way; bare `claude config`, `claude plugin list` and `claude mcp list x` pass. Every segment the
reader reads inside a command — a subshell's or a group's interior, a substitution's span, a shell's
command string, the shell that `uv run` or `uvx` runs included with its options consumed first
(`uv run bash -c 'vsdd decide D-1 yes'`), its parse walked — is judged as
a top-level segment is, with the same grant check and the same person-only check, at every depth the
reader reads. The words from the program word behind a `uv run`, `uvx` or `uv tool run` runner's own
options are judged as a segment's too — the grant, person-only, `VSDD_*`, `claude` and write checks
among them, each with the code its plain twin carries — and a runner line that starts no judged call
answers as the program uv starts would. Where the reader's two readings disagree it threads one carrier whose interior is its
own reading, quoting kept (fix-shell-interior-quoting), and the walk takes that reading whole: a
mention inside quotes is one word of its segment and no segment of its own, a shell's quoted
command string inside a subshell reaches the rule as that shell's `-c` string, and an interior
that reading leaves unread passes (an ANSI-C word `$'...'` in it does). A shell
write is read from the write targets the hook core returns; for `rm` and `mv` a target that contains
a protected place counts too. The settings places held this way are any directory named `.claude` —
removing or renaming it leaves the settings unmeasured — and, when the target contains one, the
`CLAUDE_CONFIG_DIR`, the `CLAUDE_PROJECT_DIR`'s, the session's and the governing project's `.claude`
directory and `$HOME`/`.claude`, judged in both
forms of the path, so `rm -rf cfg` with `cfg` a link to `.claude`, and `rm -rf /x` with
`CLAUDE_CONFIG_DIR=/x/cfg`, are refused as well. A path is held in both forms, absolute and
symlink-resolved, by component, case-folded on macOS; the plugin's places are the folder the hooks
run from and `CLAUDE_PLUGIN_ROOT` when it names one, each only when it lies outside the session root
and the governing project's root. The runner's directory is protected through the target's two
forms — the project lookup supplies it in the target's own literal form — so no single form of the
runner's directory alone holds.

Limit: on Bash this rule stops the plain forms listed here. A command that hides the call (a
substitution whose interior the reader does not parse, `eval`, a script file, a pseudo-terminal) is
not read. On the run-operand reading an
option value the grammar does not name reads as the operand, so a file under `py/vsdd/` behind such an
option passes, while the three entry leaves are caught wherever they stand — as does a script behind the
flags a script-running `-m` module takes before it (`python3 -m pdb -c continue <script>`). Do not rely
on it against an agent that sets out to get round it: a person-only command also refuses a caller
without a terminal, and `vsdd survey` refuses to start a run when the hooks are off. The open list
names kinds of one class, what the reader does not read passes (the wave's question 9), and
is no complete list of spellings: the program `"$(which vsdd)"`, a quoted mention, a function
body inside a subshell or a substitution, a group there that stands behind a move of the same list
or whose first command is a `for` header, an `eval` or `xargs`, an `exec` with a redirect and no
program or a word holding a substitution, or a group in a subshell or substitution that holds a move
the reader cannot place, an opaque
word beside a call in a subshell, a
subshell whose interior an ANSI-C word `$'...'` leaves unread, with `<(...)` beside
it, a call after a here-document in a subshell, a piped body read
by a shell, a here-string fed to a shell, the tool's name or subcommand written through an
expansion, `trap`, `source <(...)`, a runner or wrapper the reader does not unwrap (`pipx run`,
`npx`; the uv runners are judged), another interpreter's call, `eval`, on the write
side a bare brace group's first command, a function body, a write behind `eval`
and a call beside an ANSI-C word in a shell string, `script` forms,
`__import__("vsdd")` in a `-c`, a truncated flag (`status --fi$X`),
`xargs`, a
here-document read by a program that is no shell, and a level beyond the reader's depth all pass —
closing the class, a segment that names the tool,
`claude` or the plugin's package and cannot be read, reverses D39 question 9, which the user kept.

## Settings files

A settings file is `settings.json` or `settings.local.json` in a directory named `.claude` or
directly in `$CLAUDE_CONFIG_DIR`, or `managed-settings.json` anywhere, names case-folded. The result
must be a JSON object. Refused: `disableAllHooks` present and not `false`; a key of `enabledPlugins`
whose part before `@` is the plugin's name, not `true`; such a key `true` on disk and absent from the
result; a key of `env` starting `VSDD_`. A file not on disk enabled nothing, so a fresh write is
measured by its result alone. The result is `content` for `Write`, the built result of the
edit for `Edit` and `MultiEdit`; a shell write is always unmeasured, and so is a result that cannot
be read.

Limit: probe round 8 (P8-6, PR8-7) proved the keys of this paragraph in the project's
`settings.local.json` only — `disableAllHooks` set to true there stopped every hook of a plugin, and
an `env` entry given by settings reached hook processes and Bash children alike. The user-level,
`CLAUDE_CONFIG_DIR` and managed settings files, the project `settings.json` and `enabledPlugins` are
documented behaviour, not probed; the file list and keys are built as stated.

## The block codes

One block per code at most, in this order: `tool_only`, `person_only`, `not_granted`, `not_alone`,
`vsdd_variable`, `tool_bypass`, `claude_cli`, `plugin_write`, `runner_write`, `settings_disables`,
`settings_unmeasured`. A `tool_only` block is returned alone.

A block's remedy names what the caller itself may do, or who acts and that the caller reports; it
never sends the caller to make the refused change in another place.

The project configuration and the evidence, decision and step-record stores are covered by
[[rule:write-scopes]], because their classes cannot be written by a tool call.

## How subcommand groups work

`shell.py` classifies each Bash segment into at most one command family ([[table:command-families]]);
a call of the plugin's own tool is in no git family, and this rule decides it instead: the subcommand
must be in a group the caller's row grants (`[callers]` in `walls.toml`, see [[table:walls]]), and
the person-only subcommands are refused for every caller, including the main session's model.

A row with `tool_only = true` (the clerk and the four planners) may run nothing but calls of the tool,
written as `vsdd ...` or `vsdd -C <dir> ...` in a single segment, with no `cd` in front, no pipe and no
redirect. `-C <dir>` is a global option of the tool ([[packaging:cli-entry]]), which is why a clerk
never needs a `cd`.

An agent that is blocked by a gate therefore cannot switch the gate off, and cannot weaken a gate
indirectly by changing the test command, the source globs or a threshold: only a person can change the
`[hooks]` table (see [[topic:rule-tuning]]).

Related: the person-only `decide` subcommand is what makes [[rule:decisions]] "only by a person" true.

## Team use (decision D33; built when the build widens)

`claim take` joins the person-only list ([[command:claim-take]]).
