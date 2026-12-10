---
kind: topic
id: merge-guard-limit
sources: [hooks.md#2.10, hooks.md#2.11.4, BLUEPRINT.md#5.4]
---

# The limit of merge-guard

The limit of [[rule:merge-guard]], moved whole from the rule's page: what the rule's reading of a
tool call cannot see, and the ruling that decides which form found to pass gets a reading and a
blocked case of its own.

## The closed grammar of the here-document reader

The shell reader pairs a here-document's opener and its end line inside one closed grammar. The
command's text is read from its start in one of three places: outside quotes, inside single quotes
(to the next single quote, over lines), inside double quotes (to the next double quote, over lines).
Outside quotes and inside double quotes the text holds no backslash, no backquote, no carriage
return, none of `$[`, `$'`, `((`, `[[`, `<(`, `>(`; a `$(` only as a substitution of plain
characters (the letters and digits, the blank and `_ . / : = + % @ , -`), a `${` only as `${name}`;
a `#` only at a line's start or behind a blank or tab, the rest of that line a comment. An opener is
`<<` or `<<-` outside quotes and comments, then blanks or tabs or none, then the end word: a name,
bare or wholly inside one pair of quotes, behind it a blank, a tab, one of `; | & ) < >` or the
line's end. One or several openers on a line; no quote stands open at an opener's line's end; the
bodies follow in order, each ending at the first line that is the end word (the dash form: after
its leading tabs alone are taken off). A bare end word's body holds no backslash, no backquote, no
`$(`, no `$[`, and a `${` only as `${name}`; an opener without the dash closes at no end word
behind leading tabs; the end line stands in the text. The rule reads the typed text alone: one
function of it, no parse asked, nothing carried up from an inner text. Beside the openers the
reader pairs at the top level, the typed text holds no lone `<<` — two, not three or more —
anywhere: not on any line outside quotes, not in a quoted word, not in a comment, not in the body
of a top-level here-document. The text is read in three forms: as typed; with every continued line
joined and every quote character taken away; the same with every backslash taken away. One such
`<<`, and the command is refused whole.

A command whose typed text leaves the rule is refused whole with
`opaque_heredoc`, before any placement question, for every caller and whatever grant, mode, branch
or key of the rule's own configuration stands. The refusal names the reason and ONE way to type
the command instead, for each kind of reason: for a here-document inside a substitution that is a
commit's message or a pull request's body, the text itself typed inside one pair of quotes behind
`-m` (or `--body`), over as many lines as it has, and nothing else is printed for that reason; for
a reason that stands before the `<<` on the opener's own
line (a continued line, a backquote, a `#` inside a word), the command typed up to the opener on
one line; for a `<<` that is no opener of the command's own — in a quoted word, a comment or a
body — the text written to a file with the Write tool and the file handed to the program by name,
the message or body handed to the command from a file by the command's own file option where the
command carries one, a search by a pattern that does not hold the two characters side by side, an
arithmetic shift as a
multiplication; for the rest, the end word a name wholly inside one pair of quotes on a plain line
and the end word alone on its line. What the rule refuses beyond the grammar's own reading is
given back by a later round that shows its bound, the message form's round first.

## Limit

The rule reads the text of a tool call. It cannot see git run by a script, make or an interpreter, and
a git command can be written in more forms than its reading follows, so one it does not follow can
pass. What is merged is guaranteed by delivery's own checks ([[command:story-deliver]]). What protects
the two branches from such a move in each delivery mode, and that no guard at the ref is built for
1.0, is decision D38 ([[doc:decisions-later]]).

A git-bearing command that the shell reader marks as not read is refused with `opaque_git` unless
its place alone shows it harmless ([[rule:merge-guard]]). That refusal was measured first for a
double-quoted command substitution that holds a quoted parenthesis or an apostrophe (ORCH-955); the
grammar's refusal in the section above is a second reading of an unread text, and no longer the one
class alone.

The rule guards against what an agent writes in ordinary work, on purpose or by mistake, and it is not
widened to chase spellings. A form found to pass that would change a guarded branch gets a reading and
a blocked case only when it is ordinary: git called by its own name with literal words, as a person
would type the command, alone or joined to other commands; or any form that a run's own record shows
an agent wrote. Every other form found stays inside this limit and gets neither. This limit
covers only the forms the reading above does not follow. Where "What it checks" covers a form and the
code does not do what it says, that is a defect: the code is fixed and the form gets a blocked case,
whatever the form. Such are a form that
needs something to change what its words mean (an alias, a configuration key or environment variable
that redirects a verb or a place, an expansion, glob or brace in the program or in a branch name,
`eval`, a function, `CDPATH` for a bare relative `cd`), a ref written as git resolves it but nobody
types it (`heads/<name>`, a wildcard, a bare `:`), a `update-ref` or `symbolic-ref` reached through
`HEAD`, a `checkout --track origin/<branch>`, a `bash -o <option> -c`, text piped to `bash -`, a
symlinked place, and the program reached through an expansion, a glob or an alias. Package H5's
builder makes that call for each form found,
and its reviewer checks each call.

