---
kind: topic
id: hook-platform-facts
sources: [hooks.md#2.16]
---

# Platform facts the hook design relies on

The status of each fact, and what the design does if it turns out false. Beyond these, the platform
facts common to all designs are in [[doc:platform]].

| Fact | Status | If it turns out false |
|---|---|---|
| Exit 2 from a uv-launched Python hook blocks a tool call and the model sees stderr | Proven by the spike | n/a |
| `agent_type` is in the payload for calls inside a subagent and empty in the main session | Proven by the spike | n/a |
| `SessionStart` `additionalContext` reaches the model on startup, resume and compact | Proven by the spike | n/a |
| `PreCompact` fires; hooks fire for the `Workflow` and `StructuredOutput` tools | Proven by the spike | n/a |

Six facts share one fallback. They are `onFailure: "block"`; `PreToolUse`
`additionalContext`; `PreCompact` stdout becomes summary instructions; the plugin `SessionEnd` budget
of 1.5 s; a `WorktreeCreate` hook replaces worktree creation; and `UserPromptSubmit` also fires for
prompts no person typed. Status: hooks documentation, read 2026-11-23; `onFailure: "block"` is also probed, for a plugin
`PreToolUse` hook, which refuses the call past its timeout or on a nonzero exit ([[topic:platform-proven-6]],
item 74). On `UserPromptExpansion` the key is probed too: a keyed hook there, past its timeout or dead
before it can exit, ends the typed command, and one without the key lets the prompt run
([[topic:platform-proven-7]], item 91). If they turn out false: the
launcher blocks without `onFailure`, and the self-guarding command covers missing plugin files;
`onFailure` is not relied on for either. Advice would move to `systemMessage`. The compaction
instruction is a bonus.

| Fact | Status | If it turns out false |
|---|---|---|
| `UserPromptExpansion` fires for `/vsdd-factory:decide`, carries `command_name` and `command_args`, can add context, and a block ends the prompt before any model reads it | Proven by the probe of 2026-11-23, headless | n/a |
| `PreToolUse` on `StructuredOutput` carries the whole result in `tool_input`, and a block makes the agent correct the result and call again | Proven by the probe of 2026-11-23 | n/a. If a later release changes it: the fallback in [[rule:step-results]]. |
| Exit 2 on `SubagentStop` keeps an agent running | Probed 2026-11-23: it holds an agent that returns text; it does not hold a workflow step that has already returned a schema result | The design follows the observation: a workflow step is held by blocking its `StructuredOutput` call, a dispatched agent by refusing its stop ([[rule:spike-bounds]]). |
| A hook's `permissionDecision: "allow"` is honoured in the main session, a dispatched agent and a workflow step | Proven by the probe of 2026-11-23 in the default permission mode. In the `auto` mode the unapproved control call was allowed as well | Static allow rules written by `setup`, which cannot be scoped by role. |
| A hook's `updatedInput` rewrites a Bash command, in every context | Proven with allow: auto mode in the main session, a dispatched agent and a step ([[topic:platform-proven]], item 27); default mode in a step ([[topic:platform-proven-2]], item 38) | n/a. If a later release changes it: the caller marker is named by a hash of the call's arguments ([[topic:caller-identity]]). |
| Tool calls inside a workflow step carry the main session's `session_id` | Proven ([[topic:platform-proven]], item 28) | n/a. If a later release changes it: the lock is kept alive by calls that name the run or touch its worktrees ([[topic:run-lock]]). |
| The permit is honoured for the `Workflow` tool | Proven in the default mode ([[topic:platform-proven]], item 30) | n/a. If a later release changes it: one static allow rule for this plugin's workflows. |
| The payload `cwd` of a worktree-isolated agent is its worktree | Proven by the spike | n/a |
| `Grep` skips a directory in `.git/info/exclude` | Probed 2026-11-23: a call without a `glob` skips it. Remeasured 2026-11-29: a `glob` reaching the directory's name overrides the skip; a `/`-holding glob is matched at the walked path, the strip the paragraph below states | n/a. If a release changes it, ancestor searches are blocked for walled callers ([[rule:read-walls]]). |
| `isolation: worktree` in an agent file | Probed 2026-11-23: honoured for a dispatch with the Agent tool, ignored for a workflow step | Every workflow step that needs isolation passes it itself, which the spike wrapper does. |

The 2026-11-29 remeasurement ran on the command line, to which the `Grep` tool's `glob` field maps,
in a project whose `.git/info/exclude` holds `.factory/`: a `glob` reaching the directory's name
(`*.*`, `*[a-z]`, `*[!A-Z]`) overrides the skip; a `glob` holding `/` anchors where rg is run or at
the path it is given (`<name>/**` beside a `path` naming the project reads in; the same
glob beside an absolute `path` typed from below the project reads nothing, and so does `*/*` there,
while a bare `*` reads in); a `glob` reading only deeper files (`**/*.md`, `docs/**/*.md`) leaves
the excluded directory closed at every placement. Beside it stands a code reading of the installed
`Grep` tool, Claude Code 2.1.332 — a reading of its code and not a run of it — which settles what
the command line cannot: the tool splits the `glob` field at runs of its ECMAScript `/\s+/` (a
piece holding both `{` and `}` kept whole, every other piece at `,`) and passes each piece as its
own `--glob`;
it adds `--hidden`; it starts rg inside the canonical search directory with target `.`, and only
when rg is found by name on PATH does it run rg from the session's directory with the absolute path,
spelled as the payload computes it, the lexical form — a target through a symlink is walked as it
is spelled (measured: `rg -g '**/link/**' <link>` prints the holdout line). The rule reads the
field with the same split and judges every piece and every brace expansion of it, computing, by
ripgrep's own strip, the spelling each spawn matches a glob at: the state directory's parts below
the search directory for the spawn inside it; for the by-name spawn, the walked path — the
spelling of the search root joined with the state directory's parts below it — with rg's working
directory removed as a byte prefix where it begins it, one leading `/` removed, the remainder
split at `/`, the walked path whole elsewhere; the strip read against the real path of the
working directory, against its on-disk spelling — `getcwd` answers the names on disk, so on
a case-insensitive file system a case variant of the payload's spelling is no strip for rg —
and against its text, which rg's PWD fallback can use; the strip by bytes, the
path as typed, a leading `./` dropped, a `.` the strip leaves in the walked remainder kept
beside the drop, the state directory's parts below the search root contained, where the
resolved text says outside, by file identity, the spellings of the measurement below — a
command-line measurement of rg 15.2.0 of 2026-11-29
beside the reading of the tool's code ([[rule:read-walls]]); the differential of [[rule:read-walls]]
runs rg both ways this reading gives, at a link typed absolute and relative, the link to the
project root, the byte-prefix sibling, the climb and the canonical root among its placements.

The containment spellings, measured 2026-11-29 on macOS (APFS, the case-insensitive default),
on the command line: `os.path.realpath` unifies none of the four spellings of one directory
with its on-disk path — a case variant of a component, the path spelled through
`/System/Volumes/Data`, a name typed in the other Unicode normalisation, and the
`/.vol/<device>/<inode>` spelling; `os.path.samefile` identifies each of the four with the
on-disk directory; and `fcntl(F_GETPATH)` on an open of the directory answers the on-disk
path, as `getcwd` answers it there, for the case, Data-volume and Unicode spellings alike.
rg's override root is its working directory as `getcwd` answers it, so the rule reads the
strip against the on-disk spelling and contains by identity where the resolved text says
outside.

The `grep` a session's `Bash` tool runs need not be the system grep: in a Claude Code
session the word `grep` is a shell function the session's shell snapshot defines, and the
function runs the Claude Code binary as its embedded ugrep (measured 2026-12-06 in the
session: `grep --version` answers `ugrep 7.8.4`, Claude Code 2.1.335; the machine's own
`/usr/bin/grep` is GNU grep 3.11, and the function hands it the call whenever an argument
begins with `-z` or `-Z`, is a cluster of short options that holds one, is `--null` or
`--null-data`, begins with `---` or `-@`, or is an option that holds `-filter`, `-pager`,
`-view`, `-format-open`, `-config` or `-save-config`: one session's `grep` is either
program, call by call, and `egrep`, `fgrep` and `rgrep` are the system's own). The read
walls' reader reads `-d` / `--directories` for the two programs' readings and not for GNU
grep's alone ([[rule:read-walls]]): ugrep takes the whole word `dereference-recurse` for
the recursive value, which GNU grep 3.11 refuses as an invalid argument, so the reader
reads that word whole as recursion and no abbreviation of it, for ugrep abbreviates it not
at all; ugrep on its side refuses the unambiguous prefixes of `recurse` (`rec`, `recu`,
`recur`, `recurs`) that GNU grep takes, so the reader's prefix rule for ugrep refuses only
commands that fail anyway (finding co-final-product-107-C1-2). The depth of the session's
own grep recurses too, and the reader reads it as it reads `-r` at the same place
(finding ORCH-1023): measured by the orchestrating session in its own `Bash` tool on
2026-12-06 (Claude Code 2.1.335, ugrep 7.8.4), the session's `grep` searches a folder
recursively with a depth — `-2`, `-3` and `-22` were run, alone and inside a short
cluster (`-n2`, `-2n`, `-i3`); `-1` reads the files that stand directly in the folder;
the reader takes every digit 1 to 9 so — and with `--depth` (the whole word; ugrep
takes no abbreviation, `--dep=2` is refused) with its value behind `=` or as the next
word, and the reader takes every such form for the same call with `-r` in the depth's
place. A digit that is the joined value of an option that takes one (`-C`, `-A` and
ugrep's `-J` were run; `-B`, `-D`, `-d`, `-e`, `-f` and `-m` take a value in both
programs' manuals) is no depth, and neither is `-0` nor `--depth=0`. Measured by the
orchestrating session in its own `Bash` tool on 2026-12-07 (Claude Code 2.1.335, ugrep
7.8.4), `--max-depth=<value>` and `--min-depth=<value>` are read as a depth too,
whatever the value — a value the program refuses reads no file; the blank form
(`--max-depth 2`, the value as the next word) is refused by the program and is not read
(finding ORCH-1079). The
session's `find` is bfs 4.1.1, and the reader already reads a root wherever bfs takes one
on its command line: after the expression, as the value of `-f` and after an `-H` that
follows a predicate (measured in the same hour); bfs also takes roots through
`-files0-from`. Not read by the reader: `grep --from`
and `find -files0-from` name their targets through a file, and like a command given to
`xargs` the reader does not read that file's lines (finding ORCH-1023). Not measured, and
named here so that no reader of the page mistakes it: a digit joined behind ugrep's other
value letters (`-K`, `-O`, `-g`, `-t`, `-M`, `-N`), which the reader reads as a depth; and
a root written `-f<path>` as one word.
