---
kind: topic
id: bash-git-limit
sources: [hooks.md#2.10, hooks.md#2.11.6, BLUEPRINT.md#2.1]
---

# The limit of bash-git

The limit of [[rule:bash-git]], moved whole from the rule's page: what the rule's reading of a
commit, merge or tag cannot see, and what a stored separator set leaves unread.

## Limit

The rule blocks what it reads: a command called by its own name with literal words. A script, an
interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and nothing else
measures these actions: commit work before a risky command. A message the rule cannot read (a `-F`
file absent at the call, unreadable or named with an expansion; an `-m` value that is one variable)
passes, with an advice that says so. A message file is read as it stands when the command is
judged, before any part of the command line has run: a file that the same command line writes
before its commit is judged by its earlier text, or, where no file of that name stood, passes with
the advice `the -F file is absent`; what a person or an agent does is write the message file in a
command of its own, then commit in the next. An `-m` text that holds a variable or a substitution is judged
as typed (the trunk's own limit, ORCH-1945): the substitutions' own words are no message reading of
this rule in 1.0. The ANSI-C `$` marker the trailer readings drop is the shell
reader's packaging of the handover, and the readings cannot tell the marker of an ANSI-C word from a
literal `$` typed first in a single-quoted value: `--trailer '$Claude <c@example.com> (pairing:
day 2)'`, whose value git writes whole, as a key, is refused as its twin without the `$` is, and a
separator set the call carries that holds a literal `$` is read no better than an expansion — the
call's `--trailer` values are judged under every reading for it. A `--trailer` value the reader hands with a `$` and no substitution answers the advice
`message_unread` beside the readings of forms 2 and 3: the reader hands an ANSI-C word
and a double-quoted value that begins with a variable the same way. An `echo` whose operand
the shell expands by a brace — `--trailer "Co-authored-by: $(echo C{laude,})"`, under bash
`Co-authored-by: Claude C` — passes whatever git writes: a named limit of 1.0. A message handed
by a shortened `--file` (`--fil <file>`) is not read as `-F <file>` is: a named limit of 1.0.
A `--trailer` typed behind the value word of another value-taking option of the verb
(`-t <file>`, its bundle `-tm` among them) is read by the base's reading of the abbreviated
beginnings, wherever the beginning stands before a `--`, and the walk binds the whole word
where the message, file and trailer options leave it an option: a refusal of either reading
stands, and what both leave unread alone stays a named limit of 1.0.

The key of a trailer is read where the value is read: under git's own separators and under
a set the command itself carries (`-c trailer.separators=<set>`); what a stored
`trailer.separators` or an environment-given set leaves unread stays unread for the key
beside the value's (the named limit H64). Under a set that holds a blank one case is not read: a
value that holds the key's name, then that blank, then only blanks up to its first colon or equals
sign, one of them no blank or tab of git's own, has the key reading ask the value's own head in
place of the set's token and answer nothing — a named limit of 1.0 beside H64, not a promise. A
trailer line typed in a message's own text is read
by the patterns and by the session reading and not for its key; it passes, a named limit of
1.0 beside H64.

The session link line is read where it begins a line of a text as the rule holds it (an `-m` value
as typed, the command text where a value rode a substitution, a `-F` file's text), and, where the
shell makes the text's lines at run time (a value handed with a leading `$`, the command text), the
escape of a line's end (`\n`) ends a line for it as a newline does. The reading follows the kind of
text, not a proof that the shell makes an end there: a value the reader hands with a leading `$`
(an ANSI-C word, a double-quoted value that begins with a variable) and the command text (a
here-document's body among it) are read at the escape whether or not a line end is made. Five
limits of the narrower side: a line that begins the `$` word itself (`-m $'Claude-Session: <link>'`,
`--trailer $'Claude-Session: none'`, `--trailer $'<link>'`, `--trailer $'<link>\nfoo'`), that begins
after a quote mark of the command text (`$(printf 'Claude-Session: <link>')` and its like), that
follows an escape other than `\n` (a tab escape, `$'fix: x\n\n\tClaude-Session: <link>'` and its
`echo -e` piped twin; a hex escape, `$'fix: x\x0a\x0aClaude-Session: <link>'`), a backslash the
shell halves inside a double-quoted printf format, which printf then reads as a line end
(`$(printf "fix: x\\n\\nClaude-Session: <link>")`, where git reads the line and the rule splits no
further), or an ANSI-C part inside a word that does not begin with it
(`"fix: x"$'\n\n'"Claude-Session: <link>"`) — passes; a link typed in a plain quoted value is one
line to git and passes as typed, and a plain quoted `--trailer` value's first line is read as git
splits it, so a typed escape before a key line whose value is the link alone is refused; a file
read by `$(cat file)` is read neither by the patterns nor by the session reading. The cut has a
limit of its own: a closing quote that a further word follows ends no line, for echo joins the word
and printf may print it through a conversion — a format with no conversion prints once
(`printf 'fix: x\n\nRefs: <link>' "$X" | git commit -F -`, `printf 'fix: x\n\nRefs: <link>' as
typed | git commit -F -`: git reads the trailer there, and the rule passes), and a redirection
through a named descriptor (`printf 'fix: x\n\nRefs: <link>' {fd}>/dev/null | git commit -F -`)
ends no line either (git reads the trailer there, and the rule passes). Two limits of the
wider side, kept for parity with the co-author reading: in the command text the escape of a line's
end ends a line wherever it stands — also inside a here-document's body, a plain quoted
here-string, or an `echo` without `-e`, where the shell makes no line end — so a sentence there
that types the escape right before the key, or before a link that then stands alone on its line
(`the rule splits at \nClaude-Session: <link> now`), is refused where the same sentence with no
escape before it passes; and the cut reads a quote mark of the command text where the shell ends no
word at a quote mark — in a quoted here-document's body, in a substitution's here-document, in a
plain quoted here-string, in a double-quoted printf or echo format word piped to `-F -` or
substituted into `-m` — so a line there that ends at a quote that the line's end or blanks and
an operator follow (`Refs: <link>'; more words`), that a backslash that ends the line, after
blanks or none, follows, or that at least one blank and a comment follow (`Refs: <link>' \`,
`Refs: <link>' # words`, `printf "fix: x\n\nRefs: <link>' # words" | git commit -F -`), is
refused where the same line with no quote at its end passes, as the line's co-author twin is. The
eleven patterns, matched over the collapsed text, read further: a `printf` or `echo -e` format
piped to `-F -` or substituted into `-m` is theirs wherever its phrase stands.

The host tool's calls are read through the tables of the delivery host module; the rule spells the
tool nowhere.
