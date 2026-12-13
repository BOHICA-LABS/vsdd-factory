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

A here-document a shell interpreter (`sh`, `bash`, `dash`, `zsh`, `ksh`) reads is the commands
themselves and rides the segment's text; the body `cat`, `tee` or `git commit -F -` reads is data and
does not. The body is cut after an opener — `<<` or `<<-` followed by a delimiter word: a here-string
(`<<<`) and a `<<` inside an arithmetic expansion or an arithmetic command open nothing, and a `#`
comments only at the start of a word, so the line an `a#b`, `x#1` or `${#x}` sits on keeps its commands
and redirects (ORCH-10, step4-rules-fix-4-C2-1).

A command whose typed text leaves the rule is refused whole with
`opaque_heredoc`, before any placement question, for every caller and whatever grant, mode, branch
or key of the rule's own configuration stands. The refusal names the reason and ONE way to type
the command instead, for each kind of reason: for a here-document inside a substitution that is a
commit's message or a pull request's body, the text itself typed inside one pair of quotes behind
`-m` (or `--body`), over as many lines as it has, and nothing else is printed for that reason; for
a reason that stands before the `<<` in the command's own text (a continued line, a backquote, a
`#` inside a word), the command typed up to the opener on one line; for an arithmetic span, the
file ways, and beside them the shift typed as a multiplication where the shift is the typed text's
only lone `<<`; for the other spans the grammar reads nowhere, for a substitution it reads no
further, and for a `<<` that is no opener of the command's own — in a quoted word, a comment or a
body — the file ways: the text written to a file with the Write tool and the file handed to the
program by name, the message or body handed to the command from a file by the command's own file
option where the command carries one, a search by a pattern that does not hold the two characters
side by side — and, for the arithmetic span and the spans the grammar reads nowhere alone, the
span run a Bash call of its own beside the file ways: the span in one call and the here-document
in another, and a shift a multiplication in its own call where the multiplication is not already
named beside them; for the rest, the end word a name wholly inside one pair
of quotes on a plain line and the end word alone on its line.

The message form is part of the grammar. A here-document inside a substitution is read as its own
opener, body and end line where the substitution is the whole value of a message option of a ruled
command, the value inside one pair of double quotes: `git commit` with `-m` or `--message`, and
`gh pr create`, `gh pr edit`, `gh issue create`, `gh issue comment` and `gh pr comment` with
`--body`. The command of the substitution is `cat` alone, the end word quoted and alone, no second
here-document rides beside the form, and no pipe or a redirect stands inside the substitution.
Every other `<<` in a quoted word, a comment, a body or a substitution stays refused, and the body
of the form's own here-document is data the walls read as they read any here-document's body. The
form is given back only where the grammar's reason is the opener-inside-a-substitution reason at
the form's own opener line: a reason of any other kind, or on any other line, is answered as the
closed grammar answers it. The ruled command's words begin the line and the command's own option
word stands directly before the value's opening quote; what stands between is read by the three
readings like any other line, so a quoted value of another option stands as the typed-text rule
reads it and a lone `<<` in it is still refused. The opener's line is read by a positive grammar
of the whole line, and nothing else passes: the ruled command's words stand at the line's start
behind blanks or tabs, between them and the option word stand middle words of three kinds alone —
a plain word of the first round's characters, one double-quoted value and one single-quoted
value, each closed — and nothing else: no separator, no second command, no quote a word opens and
does not close, no quoted piece glued to a word. No quote stands open before the opener's line,
across its head or behind its closer: the grammar's own line reader walks the lines before the
opener's line, and where the text leaves the grammar on one of them, or a quote stands open
behind the last of them, the form is not given back. Of the form's own lines the opener's line is
excused in its substitution alone: the line that closes the substitution gives the three readings
its tail behind `)"`, and the readings walk that tail like any other line.

A shell that takes its COMMANDS from its standard input is refused whole with `opaque_stdin`, before
any placement question, for every caller and whatever grant, mode, branch or key of the rule's own
configuration stands: by a here-string; by a here-document or here-string with its descriptor
written out; by a pipe; by a redirected file; by the running shell's own `source`, `.` or `eval` of
what it reads; by two inputs at once; or behind an option that names a start file (`--rcfile`,
`--init-file`). The rule reads the redirects, the joiner and the option words the reader reports for
a segment whose program, or the program its wrapper words start, is a shell (`sh`, `bash`, `dash`,
`zsh`, `ksh`) — never the raw text — and its word is a shell, never another interpreter: a program
handed its program as a block of lines is judged as any other call. A shell whose commands stand
behind `-c` or in a script file given by name is judged as today, also when data is piped or
redirected into it, and a plain here-document with no descriptor written out stays read and judged
by the grammar above. A fed shell behind `-c` whose string is one bare shell is refused the same
way: that inner shell takes its commands from the feed. The refusal's one sentence says what to type
instead: the same commands behind `-c`, typed plainly, or in a script file the shell is given by
name; for a download, to a file, read it, run it by name; behind an option that names a start file,
the file loaded from the commands themselves (`bash -c '. <file>; <commands>'`). The ground is the
reader's own blindness: what the pipe, the here-string or the redirected file will carry it cannot
read, and a guard that refuses what it does not read is never weaker than its base. Not read, as a
limit and not as a promise: a shell fed inside a command string handed to a program the reader does
not enter (among them `su -c`, `watch`, `flock`, `script`, `ssh`, `find -exec`, `docker exec`,
`strace`): this rule does not refuse it; behind each program named here a download that a
here-string feeds to `cat`, piped into a shell, passes (`su -c 'cat <<< "$(curl -s …)" | sh'`: the
named limit H79), and with the here-string feeding the shell itself (`su -c 'sh <<< "$(curl -s
…)"'`) the destructive rule refuses the string (`rce_pipe_to_shell`), but for a string handed to
`ssh` with no shell word before it, which passes in that shape too; and two kinds the reader leaves
as they were: a command inside a subshell that also holds an ANSI-C word (`$'...'`) is left unread
where the same with a plainly quoted word is refused, and a list whose `||` is split by a backslash
and a line feed passes where the same list with the operator written whole is refused. Not refused,
as a limit: a pipe into a shell inside another shell's -c string that the reader leaves unread,
where that outer shell is fed (bash -c 'cat | sh' with a here-string): it passes the hook for every
caller. Type the commands behind -c of one shell, typed plainly, or in a script file the shell is
given by name. A fed shell behind `-c` whose string holds a bare shell beside another command, or
whose inner shell carries a redirect or a pipe of its own, is judged as today: that refusal takes
only a string that is one bare shell. An `eval` of a substitution that reads the standard input by
its name is refused for every caller also where a download is piped into it: write the download to a
file, read it, and run the file by name. The edges of these refusals are held by the kept forms, and
those of the `eval` of a read and of a bare shell in a fed `-c` string also by tests of the rule's
own functions over reader fields built in the tests; the reader's parse of the spellings at those
edges is not played.

A pipe written with a bar and an ampersand is read as the pipe a shell runs since the reader's
second round (ORCH-2285): the command behind it carries the joiner of the bar. One answer of
another rule moves with that, and it is said here as read in the code and played by nobody
(ORCH-2382: the first three spellings read by that round's independent look, the fourth by the
round's report). The secrets rule passes a listing of the environment that is piped into the
counting program, because counts alone leave the call. A listing piped into the counting program
by a bar and an ampersand, refused while the reader took the ampersand for a background operator,
answers as with the plain bar, in four spellings: the two characters written together; the two
parted by a backslash and a line feed, which a shell runs as the same pipe; the two parted by
blanks, which is a text no shell runs; and, inside a subshell whose interior the reader reads from
its rejoined words alone (one that stands in a double-quoted substitution the reader does not read
whole), the two with an empty quoted word between them, where a shell puts the listing into the
background and runs the counting program with no pipe. In none of the four does a secret leave:
counts alone leave, or nothing runs, or the listing is piped into a command that cannot run. This
is that rule's own answer for a pipe into the counting program and no promise beyond it: in front
of any other program such a listing answers exactly as behind the plain bar.

A shell handed its COMMAND STRING typed as, or holding, an unquoted ANSI-C part (`$'...`) is
refused whole with `opaque_ansi_c`, before any placement question, for every caller and whatever
grant, mode, branch or key of the rule's own configuration stands. The mark is the reader's own:
the branch of the word reader that meets the unquoted dollar and quote sets it, because the shells
disagree on where such a word ends, so it is never read as plain text; nothing is decoded, and the
refusal answers beside the grammar's and the standard input's refusals, never in their place. The
ground is the same blindness as above: a line end spelled by an escape inside such a word is no
line end for the reader, and the commands behind it — a forced push, a removal — would be read as
operands of the first command and heard by no wall. The refusal's one sentence names what to type
instead: a script file the shell is given by name; for a commit message that needs such characters,
the command's own file option; and, for a command string whose lines hold no here-document, the
command string in plain single or double quotes, its lines typed as lines or joined by semicolons.
Not covered, as a limit and not as a promise: the same
spelling handed to a program the reader does not enter (`su -c`, `watch`, `flock`, `script`: the
named limit H79's class), and an ANSI-C word that is no shell's command string — a message, a
search pattern, an argument — which stays as it is today, never read as plain text and never
refused for the mark.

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

