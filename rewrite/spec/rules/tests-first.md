---
kind: rule
id: tests-first
package: H5
sources: [hooks.md#2.10, hooks.md#2.11.4, hooks.md#2.5, BLUEPRINT.md#5.4]
---

# tests-first

The replacement for the old `red-gate`; implements `pipeline.md` guard G1 and wall W4 and the
write-scope split of `agents-skills.md` (its need N-HOOK-4). The old hook trusted a JSON list of
"currently red" files that agents edited by hand.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tools `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `Bash` |
| Result | `Block` |
| Fails | closed — "the gate is the point of the method" |
| Relax | yes (`strength = "advise"` to trial, `off` to skip; see [[topic:rule-tuning]]) |
| Spike exemption | yes |

There is no declaration decorator: the `RuleEntry` row in `registry.RULES` is the rule's one
declaration (HD1, [[topic:rule-model]]), and the module holds `check` and nothing else.
[[topic:rule-model]] shows `tests-first`'s row as its example, with `spike_exempt = True`.

## Evidence split

These delivery-order rules follow the split in `pipeline.md` section 2.2: scripts steer, the tool
measures, hooks enforce. The tool's gate command runs the project's configured commands and writes an
evidence record (gate, subject, commit, passed, measurements) that no agent tool call can write. A hook
then refuses the action the evidence does not support. Nothing here reads a prompt; the old hooks found
the story by running `grep` over the dispatch prompt and the project by looking for `cd <path> &&` in
it.

Evidence must come from a command that sees the real exit code: watching test commands in
`PostToolUse` does not work, because agents routinely pipe test output through `tail`, which hides the
exit code, and a false "green" is the dangerous direction.

Which story a call belongs to: `ctx.story` is the story whose worktree contains the target path, or for
a `Bash` segment its effective directory ([[topic:rule-model]]). The
pipeline creates story worktrees at `.worktrees/<story-id>/`; the rule also accepts any worktree whose
checked-out branch matches the story branch pattern (need P3), so it holds when a worktree was made
another way.

## What it checks

- It applies when `ctx.story` is set, the work is not in a spike, and the story's kind has a red gate
  (`kind_has_red_gate`, read from the story-kind rows of [[table:story-kinds]]).
- Which class a path is in follows the precedence of [[table:path-classes]], as in
  [[rule:write-scopes]]. A file that both a source glob and a tests glob match is a test file. So the
  test-writer is not caught by `red_already_recorded` when it fixes `src/parser/tests.rs` after red,
  and the implementer cannot edit that file under its `source` grant. Three cases hold it: the
  test-writer edits `src/<m>/tests.rs` after red (allowed); the implementer edits it (blocked by
  `write-scopes`); the red gate counts the tests in it.
- A frozen test the test-writer changes after red is recorded by `vsdd gate red --refreeze`, which
  [[rule:gate-guard]] allows for the test-writer's row only. This rule has nothing to do there: the
  green gate compares frozen tests with the latest red or re-freeze record.
- "A passing `red` record for the story" means the latest passing red record on any commit of the story
  branch since its base, which is what the state design's `evidence` function returns for the `red`
  gate. It is not tied to the head commit: the red gate passes on the test writer's commit, and the
  record must keep holding as the implementer commits once per test. The case tables include an
  implementer edit after its own commit (allowed) and a test-writer source edit after red at a later
  commit (blocked).
- For a path in the project's `source` class: a caller whose grant is plain `source` (the implementer,
  and the main session) is blocked until the evidence store holds a passing `red` record for the story
  (`no_red_evidence`). A caller whose grant is `source:before-red` (the test writer, for stubs) is
  blocked once that record exists (`red_already_recorded`).
- For a test file that the red record lists as frozen: only a caller whose grant is `tests:frozen` (the
  test writer) may change it (`red_test_frozen`). A grant with an `@<method>` restriction
  (`tests:frozen@regression-test`) holds only when the stage the story's kind gives the caller is that
  method — the story's own `impl_method`/`tests_method` key first, else the kind row's
  (`story_unit.stage_method`). Other builders that may write tests, such as the
  verifier in its harness directories, cannot touch the tests that defined the story.
- The implementer cannot weaken any test, because its row does not grant `tests` at all. That is
  `write-scopes`, not this rule.
- An invalid `factory.toml` falls back to the built-in defaults (the invalid-configuration row of
  `topics/hook-failure.md`). For this rule the fallback empties the path-class table, so no write in a
  red-gated story worktree can be classified; instead of letting every write pass unjudged, the rule
  blocks it with `config_invalid` — naming the configuration error and the fix — until the file parses
  again. The scope is the rule's own: one write inside a story worktree while the governing project's
  `factory.toml` is invalid, whichever caller made it. Outside a story worktree the rule does not apply,
  and the other rules' defaults keep the gates at full strength.
- A `Bash` command is held to the same two checks for every path it writes: a redirect target, and the
  path arguments of the shell write commands that [[rule:write-scopes]] lists in its check 4 — `tee`,
  `rm`, `touch`, `truncate`, the in-place files of `sed` and `perl`, the destination of `cp`, `mv` and
  `ln` and the sources of `mv`, and `dd`'s `of=`. So `sed -i` on product source before red, or `cp` over
  a frozen test, is blocked like the edit it stands for. Words that expand at run time (`$`, a backtick)
  name no guessable file and are left out, except a name the same command assigned a literal (below);
  glob words are expanded, 200 paths at most; a relative path in
  a segment whose directory is unknowable is left out, because the green gate still holds: it needs a red
  record and unchanged frozen files. What a program writes when it runs cannot be seen by a hook; the
  gates cover that: the green gate needs a red record and unchanged frozen files
  ([[command:gate-green]]).

The case tables also hold the `Bash` forms: `sed -i` on a source file before red by the implementer
(blocked), a redirect into a frozen test by the implementer (blocked), and the same `sed -i` after red
(allowed).

## What the rule reads in a Bash call (decision ORCH-8)

The rule blocks only what it can positively read as a violation, and passes, silently, every command it
cannot read (a name the command gives a value the reader cannot know still names no file): treating each command it cannot read as the violation it could be cannot be made complete
and blocks ordinary work, while the guarantee here is measured, not parsed. What it reads is a write
whose target it sees — a redirect (also after a here-document opener), `tee`, `sed -i`, `perl -pi`,
`cp`, `mv`, `rm`, `unlink`, `shred`, `touch`, `dd`'s `of=`, `git checkout` or `git restore` of a path, and `git rm`/`git
mv` by their operands —
held as a frozen test after red or as product source before red, through a
wrapper the parser's wrapper table knows, after a `cd` its parse threads, and inside whatever a
segment runs within itself, where the parser reads it — a subshell, a `$(…)` or backtick span, and
the command string of `sh -c`/`bash -c`. A target given through a name that the same command, earlier
and at the same shell level, gave a literal is read as that literal — bare, in `${NAME}` and inside
double quotes, the words having lost their quotes in the parse, so a single-quoted `'$NAME'` reads
the same way and a file whose name is literally `$NAME` is judged by the value's target (ORCH-616).
The reader of those names walks every way the shell may take through the command, and at each place
a name holds EVERY literal it may hold there when the shell expands the words; a write-target word
is read once per literal and the readings are united with the reading as typed, so targets only grow
(ORCH-746). A plain assignment surely runs and replaces what the name held; an assignment that may
or may not run — behind `&&`/`||`, in a branch of an `if`, in a loop's body, in a `case` arm, as the
last element of a pipeline — adds its literal and keeps what stood, so a walled literal still in
force refuses; a function's body is walked from the state at each call, where its plain
assignments replace and the constructs the header's folded first statement opens are opened — the
loop among them follows its next pass —, and
a name the body declares is the function's own from the declaration on;
an assignment that runs elsewhere — a non-last element of a pipeline, a command sent to the
background, a subshell or a substitution — reaches nothing behind it. Where the ways of a branch
meet, the attributes are united as maybe, never carried last-wins: a name made readonly on one way
taken is maybe readonly behind the join, so an assignment to it there adds its literal and keeps
what stood, and a nameref holds only where every way taken made one, so a maybe-nameref keeps what
stood at the `unset -n` (T3). A value the reader cannot
know (a substitution, an arithmetic, an operator form, a tilde, an array, an empty value) and a
name a builtin takes (`read`, `readarray`, `mapfile`, `getopts`, `unset` — but `unset -f` takes
only a function, no variable, an `unset` given both `-f` and `-v` fails in bash and takes nothing,
and an `unset` given `-n`, with or without `-v`, in any order, joined or apart, takes only a name
the command itself made a nameref: a plain name keeps what stood —, `printf -v`, `let`, an
arithmetic command for the names it assigns, a declare-family assignment whose minus options change how
the value is read — a plus letter clears an attribute, and the value is assigned as typed, and the
options of the call end at its first name —) leave
the name with no literal. A bare name of a declare-family call keeps what
stood, bash holding the value across every option but a nameref, which only `-n` makes, and only a
call that gives the name a value makes one the reader may later take away — a bare `declare -n X`
on a name that holds a value fails in bash and makes none (`declare +n
X` clears the attribute and keeps the value); an `unset` of a name an enclosing
call declared `local` reveals what the name held outside that declaration, the chain of the
enclosing declarations united, so a name unset under more than one enclosing `local` may hold what
any of them or the global gave it; and a `local` at the
level, which bash fails, is read as maybe — its literal is kept as one the name may hold, beside
what stood. A function called in a loop's body adds, behind a use, what its body and the functions
it calls give the name: the next pass; and a readonly the body makes — in its own words or
through a call of a function the command defines — is carried into
the next pass, whose assignment to the name adds its literal and keeps what stood (T4, U8). Forms
the reader does not follow, and the readings it does not reach, answer as the base and are limits of
the reader, not of the walls: `eval`'s own string, a value read at run time (`read` from a
here-string, a substitution), an operator form (`${X%.py}`), an ANSI-quoted value, a nameref, a
`cd "$D"` before a relative target, a loop's list, an array element (`X[0]=`), the positional
parameters, `trap`, `python3 -c`, the folded statement's own words of a `function NAME {` body
(the parse folds them into the header's words; the constructs they open are read), an appending
assignment inside a loop, a `case` inside a subshell (lost by the
parse), `source` of a file that sets the name, a `cd` or `pushd` to a word the reader cannot read whole before a relative target (ORCH-879),
and a value that names an unset name beside a walled literal (`X="$P$EMPTY"`: the unset name
resolves to nothing and the reading is dropped with it). Of these, a `case` inside a subshell is
lost by today's reading alone: the reader's own reading, which the parse carries beside it, reads
that case (ORCH-2825). The reading is bounded: a made literal
is never longer than a path can be — 4,096 characters, the largest of the platforms' PATH_MAX;
the kernel refuses a longer path, so no write reaches it — while a literal the command gives as
typed text is kept whatever its length (ORCH-1037). The readings
of one segment's words are bounded (thirty-two), and four calls of a function are followed in
depth: the literals of the functions to the fifth in a chain of calls are given, and an
assignment a deeper function makes is not read — a limit of the reader, like the forms above
(ORCH-1041). Every literal the
command gives as typed text is kept. Of the literals the reader makes, a value that names one
name once keeps every literal of that name until the name already holds the readings' count of
made literals, where the copy reads the first literal of its one name; a value that names
several names, or one name more
than once, is read in the readings' shape (every literal of each referenced name once, the
others at their first) and the readings' own fit cuts what passes the readings' count — every
referenced name gives its every literal whatever the assignment replaces at the value, and what
two value sets of one name unite drops the older side's duplicates first and fits the rest as
one set, where the literals are fitted a name keeps thirty-one made
literals that are not its own growth beside the newest one of their kind, thirty-two in all
(U3, U2b, X3, r7). The
own growth is a made literal whose value names the name itself at its head (`X="$X…"`, an
appending assignment besides): while the name holds fewer than sixteen own-growth literals the
value crosses every literal the name holds, the other names it references read in the
readings' shape, and past the sixteen it extends every literal the name holds by the value's
first reading — one literal a held literal, so nothing multiplies; the step of the name alone
(`$X` or `${X}` the one name named once) and the append spelling are unfitted, and a sure
own-growth step that names a second name is fitted (A09b); where states are united, the older
side's duplicates are dropped first and the rest is fitted as one set by the same fit — the
newest made literal of the united set is the walk's last distinct one, so a walled literal the
newer set holds is kept where the older set holds a duplicate of it, and the count a name holds
never grows with a form's steps (r4-C2-1, ORCH-1039, r7). The union's limits, said with rows
that answer as the tree before the sixth pass answers them: a union fits the made literals of
its two sides, an older copy's and a newer one's alike, to the first thirty-one and the newest
(B04, B09), a union right
after an unfitted step fits the own growth to fifteen beside the newest (A10, A13), and a copy
into a name that already holds the readings' count of made literals reads the first literal of
its one name (R4a to R4d, P4); a walled
tail the last step appends is read whatever stood before it
(U4, X1, T2, r4-C2-1, r5-C1-1, r7). The guarantee is
the gates:
the green gate fails on any frozen test whose content changed since the latest red or re-freeze record,
by file hash ([[command:gate-green]]), and the red gate fails when the new tests do not fail
([[command:gate-red]]), so an edit by any route is caught before delivery.

## Wave order needs no hook of its own

The old `validate-wave-gate-prerequisite` blocked a dispatch for a later wave while an earlier wave's
gate was pending. In 1.0 the tool creates a story's worktree only when the story is ready (in the
survey, or when it admits a story written after the survey), a builder can write project code only
inside a story worktree (`story_only`), and the tool refuses to close a wave without its evidence. An
agent started out of order has nowhere to write.
