---
kind: rule
id: bash-git
package: H2
sources: [hooks.md#2.10, hooks.md#2.11.1, hooks.md#2.11.6, BLUEPRINT.md#2.1]
---

# bash-git

Carries over the old `verify-git-push` and `block-ai-attribution`, with the same reason codes so the
old test cases can be harvested.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tool `Bash` |
| Result | `Block` |
| Fails | closed — "the actions are irreversible" |
| Relax | yes; `attribution = "block"` (commit messages and pull request text) is the shown key (hooks.md 2.6) |
| Spike exemption | no (the safety rules still apply inside a spike) |

Adopted decision D11: the old git rules hold as default gates — no AI attribution in commits or pull
requests, no `--no-verify`, no force push, no direct push or commit to protected branches — on by
default, each relaxable per project by a person.

## What it checks

Blocked:

- `git push --force` and `-f` (with `--force-with-lease` allowed here, and a push onto the
  integration or release branch [[rule:merge-guard]]'s).
- `--no-verify`, `-n` on commit (an `n` before the first of `mFCctSu` in a bundle), `--no-gpg-sign`,
  and `-c core.hooksPath=`.
- AI attribution (the eleven old patterns) in a commit message or in pull request text — a rebase's
  `--trailer` value is read as a commit message's is, the trailer alone, and a rebase that carries
  `--trailer` at all is refused, at every strength of `attribution`, for git writes a rebase's
  trailer in forms the check cannot all read. A commit's, merge's or tag's own `--trailer` value is
  read as git reads it — the default reading splits at the value's first `:` or `=`, the blanks
  around the separator dropped, the key's case folded — so a key of the patterns in any spelling
  answers as the colon form does, and a
  key the check cannot resolve (an alias, a prefix of a configured key) has its value read as the
  colon form reads a `Co-authored-by:` value, no more and no less — it names an AI when the value
  begins with a name of the patterns, ending before a character that is no letter or digit — while a
  value with no key before its first `:` or `=` (only blanks before the separator, or none at all —
  git writes a trailer there too, and its separator may come from configuration the check does not
  read) is searched whole: an AI's name as a word of the text before the first `<`, begun at its
  start, after a blank, or after a character that is no letter, digit or hyphen, so an address or a
  hyphenated person's name does not name one; a value that names an AI is refused, fail closed, under
  the `ai_attribution_trailer` code. Beside the default, never wider than its ruling and never
  weaker than its base: a value the blind split keys but git's key-run split does not — git splits
  at the separator behind the value's leading run of letters, digits and hyphens, read in ASCII, and
  writes a value whose run no separator of its set follows whole, as a key — is read by its
  beginning, as the colon form reads a `Co-authored-by:` value, the ANSI-C `$` marker dropped, an
  answer there carried under the `ai_attribution_trailer` code; and a separator set the call itself
  carries (`-c trailer.separators=<set>`) is read where the default leaves the value passing, the
  value split as git splits it under that set — `=`, git's command-line set, plus the set — and
  judged as the default judges it: the token reading for a key, the beginning reading for a value
  the call's set leaves keyless that the blind split keys, and the whole judgment for no key. A set
  the call carries whose value holds a `$` cannot be read — the shell reader hands a literal dollar
  sign and an expansion the same way — and the last pair decides, as git's last `-c` does: where
  the last pair's set holds a `$` the call fails closed, every readable set the call carries before
  that pair judged beside it, and a readable pair behind an unreadable one stands; there each
  `--trailer` value is judged under every reading — whole, under each readable set the call
  carries before it, and with each character that is no letter or digit as the separator, beside
  the default set's reading — and a refusal of any stands, an AI's name behind any character
  refused under the `ai_attribution_trailer` code (the findings ORCH-1657, form 1, and ORCH-2131).
  A value that holds the shell reader's ANSI-C `$` marker anywhere
  is read a second time with the escapes bash decodes behind each `$` decoded — a tab, an octal, a
  hex, a unicode escape of one to four digits (`\U`: one to eight) and the single-letter kin —
  beside the reading as typed, a refusal of either standing; the marker is handed for a pure
  ANSI-C word and for a double-quoted value that begins with a variable alike, and may stand
  beside literal text (forms 2 and 3); a value a read substitution wrote is judged as the text
  git writes where the rule can know it — each value bound to its own word by its place (an
  attached `--trailer=` of a whole substitution is bound to none: see Limit), every
  substitution of that word an `echo` of plain words, or a `printf` whose directives are `%s`
  alone with plain operands, resolved to its operand as the shell hands it, the one text judged
  exactly as a typed value is — and advised where it cannot, as where a `trailer.<token>.cmd`
  or `.command` pair of the call's own configuration stands beside any `--trailer`, the call
  answering the advice `message_unread` — the command's own literal words judged for the
  patterns beside it; nothing is refused for words git does not write (forms 4 and 6); and a
  `--trailer` or `--message` typed by a beginning git takes for the whole word
  (`--trail` for `--trailer`, the beginnings held per verb of the message verbs, measured against
  git 2.43.0's option tables — `tag`'s `--mes` to `--messag` for `--message`, `merge`'s and
  `notes`' `--m` to `--messag`) is read as the whole word is (form 5).
  The named
  limit: a `trailer.separators` held anywhere else — a configuration file, a `--config-env` pair
  (its value names an environment variable), or the environment's
  `GIT_CONFIG_KEY_n`/`GIT_CONFIG_VALUE_n` and `GIT_CONFIG_PARAMETERS` — stays unread, and a value
  only such a set would split differently is judged by the default and the readings beside it
  alone; a `trailer.<token>.cmd`/`.command` pair of the call's own is no part of that limit — its
  advice answers as the forms above give. The
  patterns are matched over the text with markdown links flattened and runs of white space
  collapsed, so the platform's own footer line, `Generated with [Claude Code](...)`, is held; the
  value-carrying letters of a bundle (`-am`, `-qm`, `-aF`) are read as `-m` and `-F` are.
  The session link line the platform adds to a commit message is held too, for commit, merge and
  tag alone (not a note's text, not pull request text), under the `ai_attribution_session` code with
  a remedy of its own (remove the session link line from the message and commit again): a session
  link is an `http` or `https` URL whose host is exactly `claude.ai` and whose path begins
  `/code/session_` and goes on with a letter, a digit or an underscore. A line of a read text (split
  at its newlines — and, where the shell makes the text's lines at run time, at the escape of a
  line's end beside them: a value the shell reader hands with a leading `$`, the command text where
  a value rode a read substitution and the command text of a `-F` file that is `-` — before white
  space is collapsed), after its leading blanks, is a session line when its key, case folded, is
  `claude-session` before blanks and a `:`, whatever the value; when a token of letters, digits and
  hyphens stands before blanks and a `:` and the value is one word and that word is a session link;
  or when it is a session link alone (git reads that as a trailer). In the command text — where a
  value rode a read substitution, and the text of a `-F` file that is `-` — a line of the two link
  forms is read as typed and as cut at each quote mark that ends its quoted word, a session line
  when any reading reads so: the cut ends it at the quote mark that the line's end follows, or
  that, after none or more blanks, a control operator of the shell (`|`, `||`, `&&`, `|&`, `;`,
  `;;`, `&`, `)`) or a redirection operator with its optional descriptor number (`2>`, `2>>`,
  `2>&`, `>`, `>>`, `>&`, `>|`, `<`, `<<`, `<<-`, `<<<`, `<>`, `<&`, `&>`, `&>>`) follows, at the
  quote mark that a backslash that ends the line, after blanks or none, follows (the shell joins
  the next line), and at the quote mark that at least one blank and a comment (`# words`) follow,
  for a printf or echo format ends
  its word there and carries the rest of the command, and a redirection adds no text to what printf,
  echo or the here-string hands git. A `--trailer` value is split
  into its lines as a read text is, at its newlines and, where the shell reader handed it with a
  leading `$`, at the escape of a line's end beside them; the value with no separator at all is the
  key, the first line is read as git splits a `--trailer` value — its key `claude-session` whatever
  the value, or any other key whose value is a session link — every further line is read as a line
  of a text, and a first line that, whole and unsplit, is a session link, is one (git splits its
  scheme and writes that as the trailer `https: //claude.ai/...`). The link in a sentence is no
  session line, and a link in angle brackets under another key is not the link alone: it passes.
  `attribution` is `block` (the default), `advise` or `off`, for this check alone.
- A command family the caller's row does not grant (see [[table:command-families]] and
  [[table:walls]]).
- For spikes: a `spike/*` branch leaving its sandbox — nobody may merge, cherry-pick or rebase a
  `spike/*` ref onto another branch, or open a pull request whose head is one; the pull request's
  `--head` (or `-H`, spelled attached or apart) is judged wherever the call runs, in a spike worktree
  or out of one. The spike runner's row grants no push, no merge and no pull request.

Pushes and merges onto the integration and release branches belong to [[rule:merge-guard]].

## Parsing

Like [[rule:bash-destructive]], it works on a parsed command. It reads what the command points at: a
commit made with `git commit -F <file>` has its message file scanned for attribution; the old hook
scanned only the command string.

## Limit

The rule blocks what it reads: a command called by its own name with literal words. A script, an
interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and nothing else
measures these actions: commit work before a risky command. A message the rule cannot read (a `-F`
file absent at the call, unreadable or named with an expansion; an `-m` value that is one variable)
passes, with an advice that says so. An `-m` text that holds a variable or a substitution is judged
as typed (the trunk's own limit, ORCH-1945): the substitutions' own words are no message reading of
this rule in 1.0. The ANSI-C `$` marker the trailer readings drop is the shell
reader's packaging of the handover, and the readings cannot tell the marker of an ANSI-C word from a
literal `$` typed first in a single-quoted value: `--trailer '$Claude <c@example.com> (pairing:
day 2)'`, whose value git writes whole, as a key, is refused as its twin without the `$` is, and a
separator set the call carries that holds a literal `$` is read no better than an expansion — the
call's `--trailer` values are judged under every reading for it. Three forms pass whatever git writes, as before
this reading (a named limit of 1.0): a `--trailer=<value>` typed attached with the whole word whose
whole value is a substitution (`--trailer="$(echo ...)"`) is read by no reading, and each later
`--trailer` value of that command is then judged in the word before its own; a `--trailer` whose
whole value is a substitution behind a short bundle whose message word is an option's name
(`-qm --trailer --trailer "$(echo ...)"`); and an `echo` whose operand the shell expands by a
brace. A `--trailer` value typed as an ANSI-C word that no reading refuses answers the advice
`message_unread`.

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
