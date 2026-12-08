---
kind: rule
id: bash-destructive
package: H2
sources: [hooks.md#2.10, hooks.md#2.11.1]
---

# bash-destructive

Carries over the old `destructive-command-guard`, with the same reason codes so the old test cases can
be harvested.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tool `Bash` |
| Result | `Block` |
| Fails | closed — "the actions are irreversible" |
| Relax | yes; `allow_pr_close = true` is the shown key (hooks.md 2.6) |
| Spike exemption | no (the safety rules still apply inside a spike) |

## What it checks

It works on a parsed command (segments, tokens, redirect targets), not the whole string — this removes
the old false positives (a commit message that mentions `git reset --hard` was blocked) and the old
misses (`rm -r -f`, `rm --recursive`). An option of `rm`, `git rm` and the mode programs is read only
before the first `--`, after which every word is an operand: `rm -- -rf src` names two operands and
recurses nothing, while `rm -rf -- src` recurses and blocks — save that a mode program's
`--recursive` is read wherever it stands, failing closed: `chmod 777 -- --recursive .` blocks.

Blocked:

- Recursive `rm` of `/`, `~`, `$HOME`, `*`, `.*`.
- Recursive delete (`rm -r`, `find -delete`, `find -exec rm`) that would destroy a file of the
  state directory or the project's `source` and `tests` classes; what git ignores may go whole.
- Delete, truncate or clobbering redirect of a state file.
- `git reset --hard`, `git clean -f` (not a dry run), `git checkout -- .`, `git restore .`
  (`--staged` alone passes), `git stash drop` and `clear`.
- `git branch -D` of a protected branch (and `-d` with `-f`), `git filter-branch`,
  `git filter-repo`, `git reflog expire --expire=now`, `git gc --prune=now`,
  `git worktree remove --force`, wherever it points.
- `gh repo delete`, `gh release delete`, `gh issue delete`, `gh pr close`.
- `curl`, `wget` or `fetch` piped into a shell, or into an interpreter that reads its program from
  the pipe. A pipeline inside a brace group or a parenthesised subshell is read as one at the top
  level, and inside a command string. A group or a subshell standing as a stage of the pipe is read
  by its inner level: it is the downloader when the top level's own carry is set at the end of any
  of its inner pipe runs — `{ curl …; echo a; } | sh` and `(curl … | tee x.out) | sh` block — and a
  reader when any member that reads the group's standard input runs the pipe as a program, so
  `curl … | (cd /tmp && sh)` blocks while `curl … | (cd /tmp && jq .)` passes. A run of the group's
  members whose first member reads the group's standard input starts with the download that stands
  before the group, so a member that passes its input on carries the download to the group's end:
  `curl … | (cat) | sh` and `curl … | { tee i.log; } | sh` block, and
  `curl … | (cat >/dev/null; echo hi) | sh` blocks too, because the sink is not read.
- Recursive `chmod` or `chown` on protected paths.

Inside a spike worktree the "discard work" commands (`git reset --hard`, `git clean -f`,
`git checkout -- .`, `git restore .`, `git stash drop`) are allowed when the command has no `cd`, `-C`,
`--git-dir` or `--work-tree` that points elsewhere, because a spike worktree is disposable. The
exemption holds when the segment sits in a spike, no git directory or work tree is named, and no
segment of the command sets `GIT_DIR` or `GIT_WORK_TREE`.

A recursive delete is measured before it is refused: one `git ls-files` child lists what the delete
would destroy that git does not ignore, and the target blocks when a listed file is of the `source` or
`tests` class. A target the measure cannot read through — a nested repository, an unreadable file, a
`git` child that fails, two worktrees in one call, over 2,000 paths — is refused loudly, never passed. The delete's own worktree is the one holding the place the command runs in; only the
tool removes a worktree directory, and a sibling worktree's contents are a person's to name.

## Limit

The rule blocks what it reads: a command called by its own name with literal words. A script, an
interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and nothing else
measures these actions: commit work before a risky command. A destructive command behind `eval` or
behind `xargs sh -c` is not read by this rule either, for the main session and the implementer
alike: `eval 'rm -rf /'`, `eval rm -rf /`, `echo x | xargs sh -c 'rm -rf /'` and
`eval ' git reset --hard HEAD~3'` pass where `rm -rf /`, `sh -c 'rm -rf /'` and
`git reset --hard HEAD~3` block; a download run as a shell's or an interpreter's program is the one
form read there, in eval's words and in the string xargs hands `sh -c`, so `eval 'curl … | sh'`,
`eval 'curl … | python3'` and `echo x | xargs sh -c 'curl … | sh'` block. An interpreter stage is
judged by its grammar, not its
name alone: the grammar holds every option the reader lets pass, each with its kind
of value — `none`, `attached` (the rest of its own word, and never the next word), `required` (the
rest of its word, or else the next word; a required value of node's never begins with `-`),
`digits` (the digits of its own word, and then the cluster goes on: perl's `-l` and `-0`, ruby's
`-0` and `-T`, perl's `-d` unless `t`, `:` or `=` opens its value, ruby's `-W` when `:` opens its
value), `one` (one character of its own word, and then the cluster goes on: ruby's `-K`),
`optional-program`
(node's `-p` and `--print`: the next word is their program only when it does not begin with `-`;
`--eval=X` is a program of its own, and `--print=X` is print mode, the value ignored, its program
coming from the next word or the pipe) or `program` (`-c` and `-m`; `-e` and `-E`; `-e`) — and an option word the
table does not hold blocks: the stage is read as reading its program from the pipe, whatever
follows. The differential never runs ruby: its rows rest on its manual. After the
options are read by their kinds, the stage reads the pipe as its program when no word is left, when
the next word is `-` or names the standard input device (`/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`),
or when `--` is followed by nothing, by `-` or by such a device; any other operand is a script
and the pipe is data; a `program` option makes the pipe data wherever it stands before the operand.
So `python3 -m json.tool`, `python3 -c '…'`, `perl -ne '…'` and `node --eval=…` run a program of
their own and read the pipe as data, while `python3`, `python3 -`, `perl -l -` and `node --title x`
read the pipe as the program; and a program given by `-c` or `-e` that itself runs what it reads is
not read by the rule — `python3 -m code` and `python3 -c 'import sys; exec(sys.stdin.read())'` pass.
A group stage is read by its inner level, and the reader's answer follows the parse: a group the
parser flattens is read from the member whose text begins with `{` to its closing `}`, and a group
stage the reader cannot read passes, as every unread segment of this rule does.
The members of a flattened group are read as a level of their own by the same walk, and what the
group carries to the stage after it is that level's own end carry, so `{ curl … | tee x.out; } | sh`
blocks. An interior the reader cannot read past, after a download, is read from its text; a text
that reads as itself — the parse gives the same single opaque segment back, the lone `{` opener a
group whose first member is a subshell stands before among them — is judged unread, no stage. A
reader that is no shell feeder (`cat`, `paste`) that takes a downloader through a process
substitution carries the download on in its own output: `cat <(curl …) | sh` blocks while
`cat <(curl …) | jq .` passes. A run of the group's members whose first member reads the group's
standard input starts with the download that stands before the group, so a member that passes its
input on carries the download to the group's end: `curl … | (cat) | sh` and
`curl … | { tee i.log; } | sh` block, and `curl … | (cat >/dev/null; echo hi) | sh` blocks too,
because the sink is not read. A member's own standard input is the group's pipe unless a `<` from a
named file other than `/dev/stdin`, `/dev/fd/0` or `/proc/self/fd/0`, a here-document or
here-string, or `<&-` takes it from elsewhere: `curl … | { sh <&0; }` blocks. A `<&n` with `n`
not `0` keeps the pipe where a duplication `n<&0` holds it — of the level, an `exec n<&0` or its
like, or of an enclosing one, the group's own closing `}` or its subshell carrier among them:
`curl … | { exec 3<&0; sh <&3; }` and `curl … | { sh <&3; } 3<&0` block; everywhere else the
descriptor reads as one of elsewhere: `curl … | { sh <&3; }` and `curl … | { sh <&3; } 3<tools/x.sh`
pass. The group's own standard
input is read with the same walk: the substitution `< <(…)` that stands on the group's closing `}`
or on the empty carrier segment after a subshell feeds the group, and the group blocks when that
substitution's own level carries a download and a member of the group runs the group's pipe —
`{ bash; } < <(curl …)` and `(sh) < <(curl …)` block, while `{ jq .; } < <(curl …)` passes.
A compound fed through its own closer is not read as fed, so
`case y in y) sh;; esac < <(curl …)` passes while `{ sh; } < <(curl …)` blocks.
A compound command that stands as a pipe stage — `if`, `while`, `until`, `for` or `case`, bare or
inside a group — is read as a group is: the carry standing before its head seeds every run inside
it, and the compound's end carry is what the stage after its closer reads, so `curl … | if true;
then sh; fi`, `curl … | while read -r _; do sh; done` and `curl … | (case x in x) sh;; esac)` block,
while the ordinary forms `if curl …; then bash scripts/e2e.sh; fi` and `curl … >/dev/null && { echo
up; bash scripts/e2e.sh; }` pass, and so does a compound whose arms run no shell: `curl … | while
read -r l; do echo "$l"; done` and `curl … | { case x in x) jq .;; esac; }`. A download that runs
in a `for` loop's body or in a brace group inside a subshell stage is not carried to the subshell's
own output: `( for i in 1; do curl …; done ) | sh` passes, while
`( while true; do curl …; done ) | sh`, `( if true; then curl …; fi ) | sh` and
`( case x in x) curl …;; esac ) | sh` block. A compound that
stands first in the first arm behind the unread `case` head a flattening keeps as one word, in a
subshell, with a command for its condition, is seeded from the stage's carry:
`curl … | (case x in x) if true; then sh; fi;; esac)` blocks; a compound whose condition is a
redirect alone, a run behind a `;`, `&&` or `||` inside the arm and every later arm pass, a reading
the Limit names. An `eval` standing as
the stage is read as the command it evaluates: its words are the command string the shell runs
there, judged as one more level of this same walk, and with
a download in play a command substitution among them — any `$(…)` or backtick — or a parameter
expansion runs the pipe — `curl … | eval "$(cat)"`, `` curl … | eval `cat` `` and
`curl … | eval sh` block, while `curl … | eval jq .` passes. The reader a
following `< <(…)` names is any stage of the evaluated command that reads eval's own standard
input — `eval 'sh | cat' < <(curl …)` blocks — while a stage that reads as data (`jq`,
`paste`) and a stage whose own standard input comes from elsewhere do not:
`eval jq . < <(curl …)` passes.
Four readings of the reader's own side stay open, named so that a person knows what the rule does
not see: the parser loses a `case` head and its joiner, so a flattened `case` body is read as its
own command and whether the stage joins the pipe cannot be read — `curl … | { case x in x) sh;;
esac; }` and the bare `curl … | case x in x) sh;; esac` pass though the shell the case runs reads
the download, and what such a case's arm passes on to a later stage is not followed either, so
`curl … | case x in x) cat;; esac | sh` passes, and the head is lost altogether when a download is
what the case's own body runs, so
`case x in x) curl …;; esac | sh` passes; in a subshell's `case` only the first arm's first
command is read as joined to the pipe: a compound whose condition is a redirect alone, a run behind
`;`, `&&` or `||` in the arm, and every later arm pass, so `curl … | (case x in y) :;; x) sh;;
esac)` passes — and so does every member that follows a `case` in a subshell, for the case
pattern's `)` ends the subshell for the reader, a member that follows a `case` standing first in a
brace group, and any member of a subshell that holds a `case` and is fed through its closer, for
the case's extent is lost with its head: `curl … | { case y in y) echo;; esac; sh; }`,
`curl … | ( echo; case y in y) echo;; esac; sh )` and `( sh; case y in y) :;; esac ) < <(curl …)`
pass, while `curl … | { sh; case y in y) echo;; esac; }`,
`curl … | ( sh; case y in y) echo;; esac )` and `curl … | { echo; case y in y) echo;; esac; sh; }`
block; a descriptor opened `n<` straight from a download's process
substitution is read as one from elsewhere, so `{ sh <&3; } 3< <(curl …)` passes though the member
reads the download through `<&3`; and a brace group inside the process substitution a reader that
is no shell feeder takes is left unread, so `cat <(curl … | { cat; }) | sh` passes.
One reading is the shell reader's own and reaches every rule that rests on it: where a double-quoted
command substitution holds a quoted parenthesis or an apostrophe, the reader can lose where the word
ends, the commands after that word are then not seen as commands, and the reader marks the whole
command as not read; this rule judges what the reader did hold and no more, so `echo "$(echo "(")"
; rm -rf /` and `echo "$(echo "(")" ; git reset --hard HEAD~3` pass while their plain twins block: a
named limit of 1.0 (ORCH-955). The platform's own permission stands behind the rule: in a session
that runs with the platform's permission prompts bypassed nothing stands behind the plugin for such
a command. Not measured: zsh (the reader was measured against bash alone), macOS, a real session,
and what the read walls and the secrets rule lose behind such a word. The reading also errs the
other way, as a false refusal: a quoted text that only mentions a blocked form is read as the
command it mentions when it stands in a subshell or in a process substitution, so `(echo "x;
rm -rf /")` and `cat <(echo "x; rm -rf /")` block with this rule's `catastrophic_root` for the main
session and the implementer alike (for the main session the write-scopes rule refuses them too).
The double-quoted command substitution `echo "$(echo "x; rm -rf /")"` passes this rule and is
refused for the main session by the write-scopes rule's `outside_project` alone; the implementer's
call passes. The plain `echo "x; rm -rf /"` passes everywhere. The way on is the command without
that form: a named limit of 1.0 (ORCH-956).
The fix a refused person reads: download to a file, read it, and only then run it.

## Siblings

Command families are in [[table:command-families]]; the git-side rule is [[rule:bash-git]]; shell
writes into the state directory are [[rule:write-scopes]] check 4.
