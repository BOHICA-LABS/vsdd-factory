---
kind: topic
id: merge-guard-limit
sources: [hooks.md#2.10, hooks.md#2.11.4, BLUEPRINT.md#5.4]
---

# The limit of merge-guard

The limit of [[rule:merge-guard]], moved whole from the rule's page: what the rule's reading of a
tool call cannot see, and the ruling that decides which form found to pass gets a reading and a
blocked case of its own.

## Limit

The rule reads the text of a tool call. It cannot see git run by a script, make or an interpreter, and
a git command can be written in more forms than its reading follows, so one it does not follow can
pass. What is merged is guaranteed by delivery's own checks ([[command:story-deliver]]). What protects
the two branches from such a move in each delivery mode, and that no guard at the ref is built for
1.0, is decision D38 ([[doc:decisions-later]]).

A git-bearing command that the shell reader marks as not read is refused with `opaque_git` unless
its place alone shows it harmless ([[rule:merge-guard]]). That refusal was measured for one class of
such commands, a double-quoted command substitution that holds a quoted parenthesis or an apostrophe,
and is claimed for no other (ORCH-955).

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

