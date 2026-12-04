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

`read-walls` blocks when a path the call would read is in a class listed in the row's `read_deny`,
unless a class that contains the path is listed in `read_allow`. The row the rule judges is the
call's wall row alone (D2): the main session's relaxation, when `[hooks] main_session_wall` is
`false`, is applied to the row by the hook core, never re-read here. An existing directory is
judged as a file `_` directly in it, so the directory a class begins at is in the class (D3).
`read_allow` lifts only the denial of a class the allowed class is nested in, never `outside` (D4):
a symlink at an allowed name to a file outside stays denied.

A path in the kept worktree of a walled spike is in `holdout` for a caller whose row denies it
([[rule:spike-bounds]]). For a search from above, the worktree's parent directory stands where the
state directory stands, with its own line of `.git/info/exclude`; in the limit for `Bash`, the
spike's branch stands where the state branch does.

How "the paths the call would read" is found:

- **`Read`** — `file_path`, literal and with symlinks resolved; when the typed `file_path` holds a
  `..` component, the physical form of the text as typed — the resolved path, where the `..` binds
  to a symlink's target — is judged beside them, and a denial of any form blocks.
- **`Grep`, `Glob`** — the search root E and the verdicts (D5): the pattern is split at its first
  component that holds a `*`, `?`, `[`, `{` or a `\` escape, and the literal prefix is joined to
  `path` or `cwd` as typed, its `.` and `..` components kept and nothing normalised. An absolute
  `Glob` pattern's literal prefix replaces `path` or `cwd` — joined as typed, an absolute prefix
  names itself whichever base the join starts from, so a `path` field beside it is judged at that
  one reading, any block winning — while a `Grep` `glob` filters the files below `path` or `cwd`
  (ripgrep's `--glob`, a gitignore-style filter, no search root), so an absolute glob keeps
  `path` or `cwd` for its base, its leading `/` is dropped, and its literal prefix joins no root: the
  prefix is judged as the path it spells beside E, one spelling among those the walked paths carry — a
  leading `./` or `~` is
  no mark: `./` is kept and
  resolved whole like any `.` component, and `~` joins as the literal name it spells, for only the
  shell expands a home — only
  the pattern's own last component left off when the whole pattern is literal, so a pattern ending in a
  wildcard is searched from its last literal component; a trailing `.` or `..` joins the prefix
  instead, for it names the searched directory itself, and the rest is empty. The joined text is
  resolved whole: E is judged at its lexical and its physical form, where a `..`
  after a symlinked component binds to the link's target (`.factory/stories/../holdout/*.md`
  searches `.factory/holdout` at both forms; `src/link/../holdout/*.md`, with `src/link` a link
  into the state directory, only at the physical one); any block wins. A `..` the split leaves in
  the rest — after a component holding a wildcard, `*` as much as `**`, which matches zero
  components too, inside a brace or bracket alternative, or built by a brace standing beside a `.`
  — is a climb that cannot be read: any component of any brace expansion of the rest, escapes
  removed, that is or holds `..` is one (nested groups expanded, comma alternatives, at most 256
  expansions; an unbalanced brace, or a pattern past the cap, is refused in its own words —
  "the pattern's braces cannot be read", with the alternatives written out as separate patterns),
  and the call is an
  `ancestor_search` ("the pattern
  climbs with .. out of a wildcard component below <E>, so where it leads cannot be read"; the fix names the
  climbed directory) whenever the row denies a class with shipped globs — for a spike
  row they are `spike_walls_unbuilt`, judged before the tmp-and-plugin test. The order of
  those verdicts, the measured allowance they stand on and the readings a `Grep` `glob`
  carries are [[topic:ancestor-searches]].
- **`Bash`** — the grammar and its limit: "In `Bash` the rule blocks what it can read: a word, an
  input redirect or a `file:` address that names a path in a denied class, that class's own path
  written out, a `vsdd` read command and, for a row denied product code, a recursive search
  (`grep -r`, `rg`, `find`, `ls -R`, `du`, `tree`) from above it. What reaches the path another way
  passes: a variable, a substitution, a script, `git show` of the state branch and, for other rows,
  a recursive search from above the state directory. For every row a recursive search rooted in the
  state directory or below, or at or below a kept worktree's parent, above a denied class
  with globs, is `ancestor_search`, the directory below named; a search the reader places
  nowhere is judged at its candidate placements, every directory the command has been placed
  in so far and every literal move target since, and a recursive search whose candidates are
  not whole, a move by a substitution, a variable or a tilde spelling, which only the shell
  expands, is refused for a row that denies a
  product class, a row that denies none never refused for being unplaced; a root at or above
  the project root stays that limit,
  the `Grep` tool reading the ignore line. The line is an allowance only for a
  program reading it (`rg` without `--unrestricted`, `--no-ignore`, a `u` cluster or a
  `-g`/`--glob`/`--iglob` glob). The rule refuses what its reader can positively read: it does
  not follow a shell function's body to its call, a variable used as a directory, or a program
  its reader does not know as a reader of files, an archiver, a stream tool
  after a pipe or a command given to `xargs` or `eval`. Give a walled agent no general shell. `vsdd
  refs` and `coverage` print the paths and titles of files in the caller's denied classes other
  than `holdout` and `reviews`; `vsdd path` prints the path of any identified artifact, a holdout
  scenario's included." The grammar reads, per segment at every depth: each argument word and the
  value of an `x=value` word; the target of an input redirect; a `file:` address in any of them,
  read beside the word or value that holds it, whose own path the address replaces not; the
  command string of a shell, one level, whose own targets are read the same way — the `-c` string
  of a code interpreter is skipped, code and no path of its own; a
  word is dropped
  when it is empty, begins with `-`, or holds `$` or a backtick; `~` and `~/x` take the home, a
  relative word the segment's `where`, an unplaced segment's at its candidate placements, the
  directories placed in and the literal targets of its moves, the set only
  growing; a call placed in no factory project is judged likewise,
  its paths absolute or refused, never unjudged — and a glob
  word is expanded by the globber, sorted, 200 paths
  at most; a candidate text spelled exactly as one of /dev/null, /dev/stdin, /dev/stdout,
  /dev/stderr, /dev/tty, /dev/fd/0-2 is dropped where the word is read,
  before `~`, the working directory, a glob or `os.path.abspath` is applied to it, at every
  position that reads a path — the exact spelling, as typed, is
  the one exemption, and no spelling anything normalises onto a name carries it, while `/dev/fd/<n>` for n
  above 2 is `outside` by its spelling. A stream name (the eight less /dev/null, /dev/tty) is exempt
  only while no redirect of the command opens a path; else every path any redirect opens is read
  beside it — in every segment and shell string it enters, an `exec` segment's among them, by
  every path-opening operator: `<`, `>`, `>>`, `>|`, `<>`, `&>`, `&>>`, and `>&word` for a
  word no number or `-`; a duplication opens none, and a program-less segment — a compound command's
  closer — holds the name by its input redirects, the question running over the whole command.
  Opaque shell text passes as the limit says, a stream name beside it: an
  `exec`, a `for` header, a substitution has
  no readable inside, every read in it unjudged but a denied class's own path
  prefix typed whole; one holding a move or a recursive search is refused for
  a row that denies a product class, cut into simple commands read as the
  reader reads a segment; a row that denies none is refused when its words
  name the state directory or reach a walled worktree through its home —
  each word read as its literal text resolves — quotes and backslashes
  removed, braces expanded as the shell expands them (an expansion past 256
  counted), judged at the placement and its real path. A word that passes
  through the home and climbs out over `..` is counted by where it
  lands — the home, an ancestor of it, a walled worktree
  below it, and a piece between the home and its last `..` holding
  an expansion counts without a landing; one that resolves to the home
  is counted, and one below it whose first part is a walled
  worktree's own name, an unquoted glob matching that name, or an expansion
  (`$` or a backtick, quoted or not); a first part that is a
  literal name no walled worktree bears — a story worktree's path —
  passes. The stated limits, which pass: a glob in or
  above the home's own components, a tilde spelling of the home, a `cd` or
  `pushd` inside the string, then a relative word, an
  absolute word spelled through a symbolic link, a brace sequence expression
  (`{a..b}`, read as its literal text) and an extended glob (`@(...)`, cut
  at its parenthesis).
  The rule
  over-approximates, following no descriptor. Beside the tokens, an
  occurrence of a denied class's own path prefix in the raw command
  text counts — compared without case, bounded by characters outside `[A-Za-z0-9_.-]`, and not
  continuing into a prefix of an allowed nested class.
- **Browser tools** (`browser_navigate`, `browser_navigate_back`, `browser_tabs`, `browser_file_upload`,
  in both spellings) — every string at any depth of `tool_input` is read for a `file:` address, and
  an upload's strings are read as paths; a `file:` address is a `Read` of the path it
  names. An address that names a host other than `localhost`, a relative form or a bad escape is
  `address_unreadable`. The plugin's own Playwright server also refuses `file:` addresses by default,
  and lint (L-MCP) checks that the option loosening that is absent
  ([[packaging:plugin-manifest]]). `browser_click` is not matched: a Chromium page over
  `http` cannot navigate to a `file:` address by a click, so there is nothing for the rule to see.
- **`Agent` and `Task`** — the row's `dispatch` list (D8): absent or empty starts nothing; `*`
  starts anything; otherwise `subagent_type` must be a member, and a missing or non-string type is
  the default agent, no member. A factory agent may start only the spike runner, and the spike
  runner may start nothing, so a walled agent cannot send an unwrapped helper to read for it.
- **The final message of a dispatched agent (`SubagentStop`)** — only when the stopping agent's row
  does not deny `holdout`, `main_session_wall` is on, and the agent is no workflow step (D10). The
  message is the payload's `last_assistant_message` when it is a non-empty string, else the `text`
  blocks of the transcript's `assistant` lines after the last `user` line; a message that shares
  eight consecutive words with a file under `.factory/holdout/` is refused, every time and not only
  the first, and each refusal is logged. No second-attempt pass here, unlike the spike stop check:
  the text would then reach the main session. A stop on which the check cannot measure
  — no message, no transcript text, an unreadable holdout file — is `final_message_unreadable`, and
  an exception of the check itself is that refusal, never a stop the core only logs.

A `vsdd` call is read by `gate-guard`'s reader (D7): for `list`, the `[reveals]` entry
`list <kind>`, or every class the row denies when the kind has no entry; for the other read
commands, the entry of the longest match and, when the call carries `--include-walled` (three
characters or more may abbreviate it), the entry with that flag. Every entry read from
`[reveals]` — the kind's, the longest one, and each one the `--include-walled` scan extends with —
must be a list of strings; anything else is `policy_invalid`, never a reading of the entry's
characters. The words the reader did read
are judged first: when they already deny — the longest entry, or the kind's entry for `list` —
the refusal is the lock, which the written-out call would meet as well. When only the fail-closed
addition denies — the `--include-walled` entry of a cut `refs`, `coverage` or `review show`, or
every denied class for a `list` whose kind was not read — the refusal names the unread argument,
and the remedy is to write the call out: `vsdd <words> <id>` is judged on what it names, and
`vsdd list <kind>` on the kind it names. A `list` that names no kind and was not cut has nothing
unread, so its refusal says that — "vsdd list names no kind" — with the same remedy. The revealed
classes are judged
like a path's. A kind with no entry reveals every class the caller is denied, so a misspelt or new
kind is refused for a walled caller instead of passing. Every row denies the index cache
`local/index.json` (the `cache` class in `local`), the main session's included, refused with
this remedy: the tool's index cache is no caller's to read; an artifact's frontmatter is shown
by `vsdd list <kind>`, which the walls judge; without a shell, work from what your prompt gives you,
or return blocked and say what you need.

The block codes, in the order the rule answers them (3.1): `spike_walls_unbuilt` (a spike row reads
only `tmp` and the plugin until spike-bounds builds, D11, and its climb and braces refusals are
those sentences of the `Grep`, `Glob` bullet), `config_invalid` (with an invalid
configuration no product class can be computed: a row that denies one is blocked from every path
outside the state directory, D12), `stray_state_path` (check 5 of [[rule:write-scopes]] — a
`.factory` path inside a linked worktree — with the correct absolute path printed, for reads too),
`class_denied`, `ancestor_search`, `reveal_denied`, `dispatch_denied`, `address_unreadable`,
`quotes_scenario`, `final_message_unreadable`. On `PreToolUse` a fault of the policy tables is
`policy_invalid` and any other crash is `rule_error`; both block. An invalid wall row — `read_deny`
absent or not a list of strings, `read_allow` or `dispatch` present and not one, an `agent_type`
that names the table key `reveals` or `callers` — is `policy_invalid` (D12's row shape), and so is
a `[reveals]` entry the rule reads that is not a list of strings.

## The main session's ancestor searches

How the main session's project-wide searches pass while `holdout` stays hidden — the measured
allowance, the `Glob` from above, and the differential that proves the glob reading — is
[[topic:ancestor-searches]].

## Notes

- The walls as a whole, their limits included (the shell is not sandboxed), are explained in
  [[topic:information-walls]]. How rules are tested, the case tables included, is
  [[topic:rule-testing]].
- The reads' one reader is `vsdd.hooks.reads`, the model of `vsdd.hooks.writes`; the scenario-text
  check is `vsdd.scenario_text`, which the tool's check before a fix story imports.
- Under the reference class (D14): `.reference/` is no product class, and no shipped row denies
  `reference`; adding the name to a row keeps it out.
