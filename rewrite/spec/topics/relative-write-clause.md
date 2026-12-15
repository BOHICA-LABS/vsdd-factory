---
kind: topic
id: relative-write-clause
sources: [agents-skills.md#2.9, BLUEPRINT.md#4.3, hooks.md#2.11.2, hooks.md#2.7]
---

# The relative-write clause

The paragraph of [[topic:information-walls]] on a relative write behind a move the reader cannot
read; the walls' other limits stand on that page.

- A relative write behind a move the reader cannot read from the command's own text — a
  substitution, a backtick, a name the command gave no literal value, a tilde spelling, a glob, a
  brace, an arithmetic word, a default expansion, or a CDPATH the command itself sets — is refused
  for every caller, which names the two ways that work: the file's absolute path, or a move
  by a literal directory; each judged as the write rule always judged it (ORCH-2030).
  A move spelled as a wrapper's directory option (`env -C`, `env --chdir`, `sudo -D`, `sudo --chdir`)
  at such a word is such a move for the wrapped program alone: its own relative writes, and those of
  the commands inside it (a wrapped `sh -c`), are refused, and nothing behind it. The option's word is
  read as text: a quoted folder name that holds `$`, a backtick, `*`, `?`, `[` or `{`, or begins with
  `~`, and a name the command itself gave a literal value, count as unread there. So a relative write
  under such an option is refused also where the folder is a name the same command set to a
  written-out folder, though a `cd` by that name passes by its value, and where it is a quoted name
  that holds such a character: for example, a line that sets a name to the source folder and runs a
  shell's string under `env -C` at that name, or at a quoted folder name holding a dollar sign, and
  writes a file by a relative name there; write the file's path whole, or write the folder out. A
  relative write inside a substitution among the wrapped command's own words, which the calling shell
  runs before the wrapper moves, is refused as it is written: for example, an `echo` under `env -C` at
  a folder that a substitution prints, whose argument is a substitution that writes a file by a
  relative name; write the file's path whole. A later wrapper's directory option at a written-out
  relative folder keeps the refusal, the place still hanging on the word nobody read; one at a
  written-out folder that begins with a slash takes it away, and the write is judged at that folder; a
  word that begins with a slash and holds such a character keeps it.
  The record the walk keeps ends with its subshell and at a later literal-absolute-directory
  move only where three things hold: the move's own joiner is none, `;`, a newline or `&&`
  (never `||`, `|` or `&`), every segment from that move to the judged one is joined by `&&`, and
  every reading of its word is an absolute directory that exists — a relative or unread reading
  keeps the record; the record stands again behind `cd -`, `popd` and a bare `cd`. The CDPATH
  kind's readings are named in [[topic:risks-hooks]]. A `for` header's literal words are readings of the record beside the
  readings the command's own assignments give the name, never in their place: where every reading
  is a literal and the loop's body assigns the name nothing, the record is not raised; it is raised
  where one reading is unread — a glob, a substitution, a header without its `in` list — and where
  the body assigns the name and no literal of that assignment reaches the move: a value the reader
  cannot read, and also a prefix assignment on a command or an assignment inside a subshell, which
  the clause refuses though the shell's name keeps the header's word there.
  What the clause does not read,
  a limit and not a promise: a write the write reader names no target for — an interpreter's own
  write (`python3 -c "open('f', 'w')"`), a program whose write the reader does not know
  (`cargo fmt`, `npm install`), a write inside a shell's command string that the reader cannot parse
  as a whole (ORCH-2838) — a write by an unread word, a write by an absolute path, a write behind a
  move by a literal directory, and, by a reading of the code and not by a play, a value a loop's
  body gives the loop's name by `read`, `printf -v`, `mapfile`, `getopts`, a `${d:=...}` default or
  arithmetic; the checks the write rule's page lists answer before the clause, and a call another
  check refuses keeps that check's code and its remedy. Behind a
  wrapper's directory option the clause does not read: a redirect written on the command that carries
  the wrapper, which the calling shell opens before the wrapper moves; a wrapper or an option the
  reader's table does not hold, `--chroot` among them; and, not measured, a subshell or a chain
  headed by `pushd` behind such an option. The reader's own `-C` of `git` and of `vsdd` is no move of
  the clause.
