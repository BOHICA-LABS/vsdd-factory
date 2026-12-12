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
  the `ai_attribution_trailer` code. A trailer's key is read beside its value: a key whose
  leading hyphen parts spell one of the names the rule's own list holds — hyphens and blanks
  alike (`Claude:`, `Claude-Code:`, `Claude-Sessions:`, `GPT-4:`, `Anthropic-API:`), the blanks
  git drops around the separator (`Claude :` — git writes `Claude: yes`) included, under the
  default split and under a set the command itself carries, the key the reading's own split
  answers (`Claude9 yes` under `-c trailer.separators=9`) — is refused
  with the rule's own sentence and way out; a key that only holds such a name inside another
  word (`Clauder:`), or that holds it behind its first part (`Pair-Claude:`), passes. One case
  under a set the command itself carries is not read: where the set holds a blank, and the value
  holds the key's name, then a blank, then only blanks up to its first `:` or `=`, one of them no
  blank or tab of git's own, the key reading asks the value's own head in place of the set's token
  and answers nothing, and the whole-value and beginning readings judge the value — a named limit
  of 1.0 beside H64, not a promise. A trailer
  line typed in a message's own text is read by the patterns and by the session reading and not
  for its key; it passes, a named limit of 1.0 beside H64. A
  `Generated-with` or `Generated-by` key whose value begins with an AI's name is refused
  whatever follows the name, as the same value is refused under a key the rule does not know.
  What the readings cannot see — the host tool's calls among it — stands on
  [[topic:bash-git-limit]]. Beside the default, never wider than its ruling and never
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
  git writes where the rule can know it — each value bound to its own word by the walk of the
  call's message, file and trailer options and their beginnings (an attached `--trailer=` whose
  whole value is a substitution among them), the walk's reading standing beside the base's own
  reading of the option pairs and a refusal of either standing, so nothing the base's reading
  refuses passes (the bound by construction of co-final-product-355-r2), every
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

The rule's limit of forms is a topic of its own: [[topic:bash-git-limit]].
