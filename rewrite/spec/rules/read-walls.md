---
kind: rule
id: read-walls
package: H3
sources: [hooks.md#2.10, hooks.md#2.11.2, hooks.md#2.3, hooks.md#2.7, BLUEPRINT.md#5.4, BLUEPRINT.md#4.3]
---

# read-walls

Enforces the read half of the information walls, keyed on the calling agent's type, from
[[table:walls]], [[table:path-classes]] and [[table:callers]].

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse` for `Read`, `Grep`, `Glob`, `Bash`, `Agent`, `Task`; also the browser navigation, tab and upload tools in both spellings (matcher: [[table:events]]); and `SubagentStop` for the final-message check |
| Result | `Block` |
| Fails | closed — "a secret or a holdout scenario cannot be unread" |
| Relax | locked (decision D12) |

## Mechanics

`read-walls` blocks when a path the call would read is in a class the row's `read_deny` lists,
unless a class containing it is listed in `read_allow`. The row judged is the call's wall row
alone (D2): the main session's relaxation, when `[hooks] main_session_wall` is `false`, the hook
core applies to the row, never re-read here. An existing directory is
judged as a file `_` directly in it, so the directory a class begins at is in the class (D3).
`read_allow` lifts only the denial of a class the allowed one nests in, never `outside` (D4):
a symlink at an allowed name to a file outside stays denied.

A path in the kept worktree of a walled spike is in `holdout` for a caller whose row denies it
([[rule:spike-bounds]]). For a search from above, the worktree's parent stands where the state directory does, with its own line of `.git/info/exclude`; in the limit for `Bash`, the
spike's branch stands where the state branch does.

How "the paths the call would read" is found:

- **`Read`** — `file_path`, literal and symlink-resolved; when the typed `file_path` holds a `..` component, the physical form — the resolved path, where the `..` binds to a symlink's target — is judged beside them, and a denial of any form blocks.
- **`Grep`, `Glob`** — the search root E and the verdicts (D5): the pattern splits at its first component holding a `*`, `?`, `[`, `{` or a `\` escape, and the literal prefix joins `path` or `cwd` as typed, `.` and `..` components kept, nothing normalised. An absolute `Glob` pattern's literal prefix replaces `path` or `cwd` — it names itself, whichever base the join starts from, a `path` field
  beside it judged at that reading, any block winning — while a `Grep` `glob` filters below `path` or `cwd` (ripgrep's `--glob`, a gitignore-style filter, no search root): an absolute glob keeps that base, its leading `/` dropped, its literal prefix joining no root: the prefix is judged as the path it spells beside E, one spelling among those the walked paths carry — a leading `./` or `~` is no
  mark: `./` resolves whole like any `.` component, and `~` joins as the literal name it spells, for only the shell expands a home — only the pattern's own last component left off when the whole pattern is literal; a trailing `.` or `..` joins the prefix instead, for it names the searched directory itself, and the rest is empty. The joined text resolves whole: E is judged at its lexical and
  physical form, a `..` after a symlinked component binding to the link's target (`.factory/stories/../holdout/*.md` searches `.factory/holdout` at both forms; `src/link/../holdout/*.md`, with `src/link` a link into the state directory, only at the physical one); any block wins. A `..` the split leaves in the rest — after a wildcard component, `*` as much as `**`, which matches zero components
  too, inside a brace or bracket alternative, or built by a brace standing beside a `.` — is a climb that cannot be read: any component of any brace expansion of the rest, escapes removed, that is or holds `..` is one (nested groups expanded, comma alternatives, at most 256 expansions; an unbalanced brace, or a pattern past the cap, is refused in its own words — "the pattern's braces cannot be
  read", alternatives written out), and the call is an `ancestor_search` ("the pattern climbs with .. out of a wildcard component below <E>, so where it leads cannot be read"; the fix names the climbed directory) whenever the row denies a class with shipped globs — a spike row's are `spike_walls_unbuilt`, judged before the tmp-and-plugin test. The order of those verdicts, their measured
  allowance and the readings a `Grep` `glob` carries are [[topic:ancestor-searches]].
- **`Bash`** — the grammar and its limit: "In `Bash` the rule blocks what it can read: a word, an input redirect or a `file:` address that names a path in a denied class, that class's own path written out, a `vsdd` read command and, for a row denied product code, a recursive search (`grep -r`, `rg`, `find`, `ls -R`, `du`, `tree`) from above it. What reaches the path another way passes: a name
  the command gives no literal, a substitution, a script, `git show` of the state branch and, for other rows, a recursive search from above the state directory; through a name it does give one, these spellings, limits and not promises: the string `eval` runs, an operator form, an array, an indirection, a name set by a builtin the threading does not read, a move through a name, more than
  thirty-two readings, a `file:` address; for a row denied `holdout`: [[topic:git-wall]]. For every row a recursive search rooted in the state directory or below, or at or below a kept worktree's parent, above a denied class with globs, is `ancestor_search`, naming the directory below; a search the reader places nowhere is
  judged at its candidate placements, every directory placed in so far and every literal move
  target since, and a recursive search whose candidates are not whole, a move by a substitution, a variable or a tilde spelling, which only the shell expands, is refused for a row that denies a product class, a row denying none never refused for being unplaced; a root at or above the project root stays that limit, the `Grep` tool reading the ignore line. The line is an allowance only for a
  program reading it (`rg` without `--unrestricted`, `--no-ignore`, a `u` cluster or a `-g`/`--glob`/`--iglob` glob). The rule refuses what its reader can positively read: it follows no shell function's body to its call, no variable used as a directory, no program its reader does not know as a reader of files, no archiver, no stream tool after a pipe, no command given to `xargs` or `eval`. Give
  a walled agent no general shell. `vsdd refs` and `coverage` print the paths and titles of files in the caller's denied classes save `holdout` and `reviews`; `vsdd path` prints the path of any identified artifact, a holdout scenario's included." The grammar reads, per segment at every depth: each argument word and an `x=value` word's value; the target of an input redirect; a `file:` address in
  any of them, read beside the word or value that holds it, its own path the address replaces not; a shell's command string, one level, its own targets are read the same way — not a code interpreter's `-c` string; a word is dropped when empty, begins with `-`, or holds a `$` the threading does not resolve or a backtick;
  a `${NAME}`, or a `$NAME` no `[A-Za-z0-9_]` follows (quotes, backslashes aside), that the same command gave a non-empty literal earlier at its level is
  read as that literal; `~` and `~/x` take the home, a relative word the segment's `where`, an unplaced segment's at its candidate placements, the directories placed in and the literal move targets, the set only growing; a call placed in no factory project is judged, its paths absolute or refused, never unjudged — and a glob word the globber expands, sorted, 200 paths at most; a candidate text
  spelled as one of /dev/null, /dev/stdin, /dev/stdout, /dev/stderr, /dev/tty, /dev/fd/0-2 is dropped where the word is read, before `~`, the working directory, a glob or `os.path.abspath` applies to it, at every position reading a path — the exact spelling is the one exemption, no spelling normalising onto a name carries it, while `/dev/fd/<n>` for n above 2 is `outside` by its spelling. A
  stream name (the eight less /dev/null, /dev/tty) is exempt only while no redirect of the command opens a path; else every path any redirect opens is read beside it — in every segment and shell string it enters, an `exec` segment's among them, by every path-opening operator: `<`, `>`, `>>`, `>|`, `<>`, `&>`, `&>>`, and `>&word` for a word no number or `-`; a duplication opens none, and a
  program-less segment — a compound command's closer — holds the name by its input redirects, the question over the whole command. Opaque shell text passes as the limit says, a stream name beside it: an `exec`, a `for` header, a substitution has no readable inside, every read in it unjudged but a denied class's own path prefix typed whole; one holding a move or a recursive search is refused for
  a row that denies a product class, cut into simple commands the reader reads as a segment; a row that denies none is refused when its words name the state directory or reach a walled worktree through its home — each word read as its literal text resolves — quotes and backslashes removed, braces expanded as the shell does (an expansion past 256 counted), judged at the placement and its real
  path. A word that passes through the home and climbs out over `..` is counted by where it lands — the home, an ancestor of it, a walled worktree below it, and a piece between the home and its last `..` holding an expansion counts without a landing; one resolving to the home is counted, and one below it whose first part is a walled worktree's own name, an unquoted glob matching that name, or an
  expansion (`$` or a backtick, quoted or not); a first part that is a literal name no walled worktree bears — a story worktree's path — passes. The stated limits, which pass: a glob in or above the home's own components, a tilde spelling of the home, a `cd` or `pushd` inside the string, then a relative word, an absolute word through a symbolic link, a brace sequence (`{a..b}`, read as its
  literal text) and an extended glob (`@(...)`, cut at its parenthesis). The rule over-approximates, following no descriptor. Beside the tokens, an occurrence of a denied class's own path prefix in the raw command text counts — compared without case, bounded by characters outside `[A-Za-z0-9_.-]`, and not continuing into a prefix of an allowed nested class. A here-document's body is raw command
  text for this count, whatever program reads it, or none (a note, a commit message).
- **Browser tools** (`browser_navigate`, `browser_navigate_back`, `browser_tabs`, `browser_file_upload`, in both spellings) — every string at any depth of `tool_input` is read for a `file:` address, an upload's strings as paths; a `file:` address is a `Read` of the path it names. An address naming a host other than `localhost`, a relative form or a bad escape is `address_unreadable`. The
  plugin's Playwright server also refuses `file:` addresses by default, and lint (L-MCP) checks the option loosening absent ([[packaging:plugin-manifest]]). `browser_click` is not matched: a Chromium page over `http` cannot navigate to a `file:` address by a click.
- **`Agent` and `Task`** — the row's `dispatch` list (D8): absent or empty starts nothing; `*` starts anything; otherwise `subagent_type` must be a member, a missing or non-string type the default agent, no member. A factory agent may start only the spike runner, the spike runner nothing, so a walled agent cannot send an unwrapped helper to read for it.
- **The final message of a dispatched agent (`SubagentStop`)** — only when the stopping agent's row does not deny `holdout`, `main_session_wall` is on, and the agent is no workflow step (D10). The message is the payload's `last_assistant_message` when that is a non-empty string, else the `text` blocks of the transcript's `assistant` lines after the last `user` line; a message sharing eight
  consecutive words with a file under `.factory/holdout/` is refused every time, not only the first, and each refusal is logged. No second-attempt pass here, unlike the spike stop check: the text would reach the main session. A stop on which the check cannot measure — no message, no transcript text, an unreadable holdout file — is `final_message_unreadable`, and an exception of the check itself
  is that refusal, never a stop the core only logs.

A `vsdd` call is read by `gate-guard`'s reader (D7): for `list`, the `[reveals]` entry
`list <kind>`, or every class the row denies when the kind has no entry; for the other read
commands, the entry of the longest match and, when the call carries `--include-walled` (three characters or more abbreviate it), that flag's entry. Every entry read from
`[reveals]` — the kind's, the longest one, and each one the `--include-walled` scan extends with —
must be a list of strings; anything else is `policy_invalid`, never a reading of the entry's
characters. The words the reader read are judged first: when they already deny — the longest entry, or the kind's for `list` —
the refusal is the lock, which the written-out call would meet as well. When only the fail-closed
addition denies — the `--include-walled` entry of a cut `refs`, `coverage` or `review show`, or
every denied class for a `list` whose kind was not read — the refusal names the unread argument, the remedy to write the call out: `vsdd <words> <id>` is judged on what it names, and
`vsdd list <kind>` on the kind it names. A `list` that names no kind and was not cut has nothing
unread; its refusal says that — "vsdd list names no kind" — with the same remedy. Revealed classes
are judged like a path's. A kind with no entry reveals every class the caller is denied: a
misspelt or new kind is refused for a walled caller, not passed. Every row denies the index cache
`local/index.json` (the `cache` class in `local`), the main session's included, with this remedy: the tool's index cache is no caller's to read; an artifact's frontmatter is shown
by `vsdd list <kind>`, which the walls judge; without a shell, work from what your prompt gives you,
or return blocked and say what you need. A refusal that finds its path by the scan of here-document bodies says first that a body is
refused whatever reads it, then gives the remedy of the class it names; any other gives no note (possible for a shell's
own document, a subshell, a shell string).

The block codes, in the order the rule answers them (3.1): `spike_walls_unbuilt` (a spike row reads
only `tmp` and the plugin until spike-bounds builds, D11, its climb and braces refusals those
sentences of the `Grep`, `Glob` bullet), `config_invalid` (with an invalid
configuration no product class can be computed: a row that denies one blocks every path outside the state directory, D12), `stray_state_path` (check 5 of [[rule:write-scopes]] — a path that
is, or resolves to, a stray `.factory` in a linked worktree — the correct absolute path
printed, reads included),
`class_denied`, `ancestor_search`, `reveal_denied`, `dispatch_denied`, `address_unreadable`,
`quotes_scenario`, `final_message_unreadable`. On `PreToolUse` a fault of the policy tables is
`policy_invalid` and any other crash is `rule_error`; both block. An invalid wall row — `read_deny`
absent or not a list of strings, `read_allow` or `dispatch` present and not one, an `agent_type`
that names the table key `reveals` or `callers` — is `policy_invalid` (D12's row shape), as is a `[reveals]` entry the rule reads that is not a list of strings.

## The main session's ancestor searches

How the main session's project-wide searches pass while `holdout` stays hidden — the measured allowance, the `Glob` from above, the glob reading's differential — is [[topic:ancestor-searches]].

## Notes

- The walls, their limits included (the shell is not sandboxed), are explained in [[topic:information-walls]]. How rules are tested, the case tables included, is [[topic:rule-testing]].
- The reads' one reader is `vsdd.hooks.reads`, the model of `vsdd.hooks.writes`; the scenario-text check is `vsdd.scenario_text`, which the tool's check before a fix story imports.
- Under the reference class (D14): `.reference/` is no product class, and no shipped row denies `reference`; adding the name to a row keeps it out.
