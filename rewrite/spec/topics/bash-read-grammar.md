---
kind: topic
id: bash-read-grammar
sources: [hooks.md#2.10, hooks.md#2.11.2, BLUEPRINT.md#5.4]
---

# The read walls' Bash grammar

The grammar the `Bash` item of [[rule:read-walls]] reads by, and the limits stated beside it.

The grammar reads, per segment at every depth: each argument word and an `x=value` word's value;
the target of an input redirect; a `file:` address in any of them, read beside the word or value
that holds it, its own path the address replaces not; a shell's command string, one level, its
own targets are read the same way — not a code interpreter's `-c` string; a word is dropped when
empty, begins with `-`, or holds a `$` the threading does not resolve or a backtick; a
`$NAME/${NAME}` — a reference's name ending where a shell ends it, at a closing quote or before
a backslash, so the word's own letters follow the value — that the same
command gave a non-empty literal earlier at its level is read as that literal; `~` and `~/x`
take the home, a relative word the segment's `where`, an unplaced segment's at its candidate
placements, the directories placed in and the literal move targets, the set only growing; a call
placed in no factory project is judged, its paths absolute or refused, never unjudged — and a
glob word the globber expands, sorted, 200 paths at most; a candidate text spelled as one of
/dev/null, /dev/stdin, /dev/stdout, /dev/stderr, /dev/tty, /dev/fd/0-2 is dropped where the word
is read, before `~`, the working directory, a glob or `os.path.abspath` applies to it, at every
position reading a path — the exact spelling is the one exemption, no spelling normalising onto
a name carries it, while `/dev/fd/<n>` for n above 2 is `outside` by its spelling. A stream name
(the six of the eight that are neither /dev/null nor /dev/tty; and /dev/fd/3 to /dev/fd/9, a
descriptor the command's own redirect opens read back by its name, itself never exempt) is
exempt only while no redirect of the command opens a
path; else every path any redirect opens is read beside it — in every segment and shell string
it enters, an `exec` segment's among them, by every path-opening operator: `<`, `>`, `>>`, `>|`,
`<>`, `&>`, `&>>`, and `>&word` for a word no number or `-`; a duplication opens none, and a
program-less segment — a compound command's closer — holds the name by its input redirects, the
question over the whole command. Opaque shell text passes as the limit says, a stream name
beside it: an `exec`, a `for` header, a substitution has no readable inside, every read in it
unjudged but a denied class's own path prefix typed whole; one holding a move or a recursive
search is refused for a row that denies a product class, cut into simple commands the reader
reads as a segment; a row that denies none is refused when its words name the state directory or
reach a walled worktree through its home — each word read as its literal text resolves — quotes
and backslashes removed, braces expanded as the shell does (an expansion past 256 counted),
judged at the placement and its real path. A word that passes through the home and climbs out
over `..` is counted by where it lands — the home, an ancestor of it, a walled worktree below
it, and a piece between the home and its last `..` holding an expansion counts without a
landing; one resolving to the home is counted, and one below it whose first part is a walled
worktree's own name, an unquoted glob matching that name, or an expansion (`$` or a backtick,
quoted or not); a first part that is a literal name no walled worktree bears — a story
worktree's path — passes. The stated limits, which pass: a glob in or above the home's own
components, a tilde spelling of the home, a `cd` or `pushd` inside the string, then a relative
word, an absolute word through a symbolic link, a brace sequence (`{a..b}`, read as its literal
text) and an extended glob (`@(...)`, cut at its parenthesis). The rule over-approximates,
following no descriptor.
