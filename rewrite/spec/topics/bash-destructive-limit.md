---
kind: topic
id: bash-destructive-limit
sources: [hooks.md#2.10, hooks.md#2.11.1]
---

# The limit of bash-destructive

The limit of forms of [[rule:bash-destructive]], and what the rule does not see within it.

A command that holds a here-document outside the grammar's top level, and a shell that takes its
commands from its standard input other than by a plain here-document at the top level, whose body
this rule reads, is refused whole by the merge guard before this rule's reading counts for a
person ([[topic:merge-guard-limit]]); what follows says what this rule itself reads.

The rule blocks what it reads: a command called by its own name with literal words. A script, an
interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and nothing
else measures these actions: commit work before a risky command. A destructive command behind
`eval` or behind `xargs sh -c` is not read by this rule either, for the main session and the
implementer alike: `eval 'rm -rf /'`, `eval rm -rf /`, `echo x | xargs sh -c 'rm -rf /'` and
`eval ' git reset --hard HEAD~3'` pass where `rm -rf /`, `sh -c 'rm -rf /'` and `git reset
--hard HEAD~3` block; a download run as a shell's or an interpreter's program is the one form
read there, in eval's words and in the string xargs hands `sh -c`, so `eval 'curl … | sh'`,
`eval 'curl … | python3'` and `echo x | xargs sh -c 'curl … | sh'` block. A download that a
here-string or a here-document reader hands to a shell is not read where the reader stands
inside a command string run by a program other than a shell (`su -c`, `watch`, `flock -c`,
`script -c`, `ssh <host> sh -c`, `find -exec sh -c`, `docker exec … sh -c`, `strace sh -c`), nor
inside a substitution nested in a here-string's word, and a here-document reader's is not read
inside a shell's own command string either (`sh -c`, `bash -c`, `eval`); the here-document forms of a
shell's own string the merge guard refuses whole first, the here-string forms inside another
program's string pass every rule, and a plain pipe in such a string is read by this rule. A
recursive delete inside a command string handed to a program that runs it on this machine —
`su -c`, `watch`, `flock -c`, `script -c`, `strace`, `find -exec` — is read now as the same delete
in a shell's own string is, so `su -c 'rm -rf src'` blocks where `bash -c 'rm -rf src'` always did,
the delete's target inside a `find -exec` placeholder judged by the paths find starts at (a start
path held in a variable is not read, as no such path is); the placeholder inside a shell's string
that `find -exec` runs is not judged by the start paths, a `watch` command typed as several words
and a remover that `strace` runs directly are not read, and a string that one of these six
programs hands on to another of the six is not read; a string handed to `ssh` or to
`docker exec` stays not read, for a path of this project means nothing on another machine, and the
here-string reader inside such a string stays unread: `su -c 'cat <<< "rm -rf src" | sh'` passes
every rule; at the command's own level `sh <<< 'rm -rf src'` is not read by this rule, and the
merge guard refuses it (`merge-guard/opaque_stdin`). An
interpreter stage is judged by its grammar, not its name alone: the grammar holds every option
the reader lets pass, each with its kind of value — `none`, `attached` (the rest of its own
word, and never the next word), `required` (the rest of its word, or else the next word; a
required value of node's never begins with `-`), `digits` (the digits of its own word, and then
the cluster goes on: perl's `-l` and `-0`, ruby's `-0` and `-T`, perl's `-d` unless `t`, `:` or
`=` opens its value, ruby's `-W` when `:` opens its value), `one` (one character of its own
word, and then the cluster goes on: ruby's `-K`), `optional-program` (node's `-p` and `--print`:
the next word is their program only when it does not begin with `-`; `--eval=X` is a program of
its own, and `--print=X` is print mode, the value ignored, its program coming from the next word
or the pipe) or `program` (`-c` and `-m`; `-e` and `-E`; `-e`) — and an option word the table
does not hold blocks: the stage is read as reading its program from the pipe, whatever follows.
The differential never runs ruby: its rows rest on its manual. After the options are read by
their kinds, the stage reads the pipe as its program when no word is left, when the next word is
`-` or names the standard input device (`/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`), or when
`--` is followed by nothing, by `-` or by such a device; any other operand is a script and the
pipe is data; a `program` option makes the pipe data wherever it stands before the operand. So
`python3 -m json.tool`, `python3 -c '…'`, `perl -ne '…'` and `node --eval=…` run a program of
their own and read the pipe as data, while `python3`, `python3 -`, `perl -l -` and `node --title
x` read the pipe as the program; and a program given by `-c` or `-e` that itself runs what it
reads is not read by the rule — `python3 -m code` and `python3 -c 'import sys;
exec(sys.stdin.read())'` pass. A group stage is read by its inner level, and the reader's answer
follows the parse: a group the parser flattens is read from the member whose text begins with
`{` to its closing `}`, and a group stage the reader cannot read passes, as every unread segment
of this rule does. The members of a flattened group are read as a level of their own by the same
walk, and what the group carries to the stage after it is that level's own end carry, so `{ curl
… | tee x.out; } | sh` blocks. An interior the reader cannot read past, after a download, is
read from its text; a text that reads as itself — the parse gives the same single opaque segment
back, the lone `{` opener a group whose first member is a subshell stands before among them — is
judged unread, no stage. A reader that is no shell feeder (`cat`, `paste`) that takes a
downloader through a process substitution carries the download on in its own output: `cat <(curl
…) | sh` blocks while `cat <(curl …) | jq .` passes. A run of the group's members whose first
member reads the group's standard input starts with the download that stands before the group,
so a member that passes its input on carries the download to the group's end: `curl … | (cat) |
sh` and `curl … | { tee i.log; } | sh` block, and `curl … | (cat >/dev/null; echo hi) | sh`
blocks too, because the sink is not read. A member's own standard input is the group's pipe
unless a `<` from a named file other than `/dev/stdin`, `/dev/fd/0` or `/proc/self/fd/0`, a
here-document or here-string, or `<&-` takes it from elsewhere: `curl … | { sh <&0; }` blocks. A
`<&n` with `n` not `0` keeps the pipe where a duplication `n<&0` holds it — of the level, an
`exec n<&0` or its like, or of an enclosing one, the group's own closing `}` or its subshell
carrier among them: `curl … | { exec 3<&0; sh <&3; }` and `curl … | { sh <&3; } 3<&0` block;
everywhere else the descriptor reads as one of elsewhere: `curl … | { sh <&3; }` and `curl … | {
sh <&3; } 3<tools/x.sh` pass. The group's own standard input is read with the same walk: the
substitution `< <(…)` that stands on the group's closing `}` or on the empty carrier segment
after a subshell feeds the group, and the group blocks when that substitution's own level
carries a download and a member of the group runs the group's pipe — `{ bash; } < <(curl …)` and
`(sh) < <(curl …)` block, while `{ jq .; } < <(curl …)` passes.

What this rule reads where a shell reader is fed by a here-string or a here-document, and where
that reading ends, stands on [[topic:bash-destructive-fed-shells]].

A compound fed through its own
closer is not read as fed, so `case y in y) sh;; esac < <(curl …)` passes while `{ sh; } <
<(curl …)` blocks. A compound command that stands as a pipe stage — `if`, `while`, `until`,
`for` or `case`, bare or inside a group — is read as a group is: the carry standing before its
head seeds every run inside it, and the compound's end carry is what the stage after its closer
reads, so `curl … | if true; then sh; fi`, `curl … | while read -r _; do sh; done` and `curl … |
(case x in x) sh;; esac)` block, while the ordinary forms `if curl …; then bash scripts/e2e.sh;
fi` and `curl … >/dev/null && { echo up; bash scripts/e2e.sh; }` pass, and so does a compound
whose arms run no shell: `curl … | while read -r l; do echo "$l"; done` and `curl … | { case x
in x) jq .;; esac; }`. A download that runs in a `for` loop's body or in a brace group inside a
subshell stage is not carried to the subshell's own output: `( for i in 1; do curl …; done ) |
sh` passes, while `( while true; do curl …; done ) | sh`, `( if true; then curl …; fi ) | sh`
and `( case x in x) curl …;; esac ) | sh` block. A compound that stands first in the first arm
behind the unread `case` head a flattening keeps as one word, in a subshell, with a command for
its condition, is seeded from the stage's carry: `curl … | (case x in x) if true; then sh; fi;;
esac)` blocks; since co-final-product-535 the reader's own reading reads that arm's statements as commands of
their own, so a compound whose condition is a redirect alone, a run behind a `;`, `&&` or `||`
inside the arm and a shell in a later arm block too, for every caller. An `eval` standing as the
stage is read as the command it evaluates: its words are the command string the shell runs
there, judged as one more level of this same walk, and with a download in play a command
substitution among them — any `$(…)` or backtick — or a parameter expansion runs the pipe —
`curl … | eval "$(cat)"`, `` curl … | eval `cat` `` and `curl … | eval sh` block, while `curl …
| eval jq .` passes. The reader a following `< <(…)` names is any stage of the evaluated command
that reads eval's own standard input — `eval 'sh | cat' < <(curl …)` blocks — while a stage that
reads as data (`jq`, `paste`) and a stage whose own standard input comes from elsewhere do not:
`eval jq . < <(curl …)` passes. The reader reads a `case`'s arms — a case in a subshell, in a
command substitution, its later arms among them but for the open form named below — in the reader's own reading since
co-final-product-535, and a stage an arm feeds is judged where the shell runs it: `curl … |
{ case x in x) sh;; esac; }`, the bare `curl … | case x in x) sh;; esac`, `curl … | (case x in
y) :;; x) sh;; esac)`, `curl … | { case y in y) echo;; esac; sh; }`, `curl … | ( echo;
case y in y) echo;; esac; sh )` and `( sh; case y in y) :;; esac ) < <(curl …)` block, as
`curl … | ( sh )` does, for the download runs through the arm's own shell — while `curl … |
case x in x) cat;; esac | sh` and `case x in x) curl …;; esac | sh` are refused by the merge
guard's unnamed stdin. What stays beside the cure is today's reading itself: the union keeps
today's segments and their refusals and carries the cured reading in one carrier beside them,
so the cure only adds refusals: a form today's reading passes may now be refused, as the six
above are. Two things of the cure stay to after the cut of 1.0, each graded minor: in the
reader's own reading the pattern word of a case's later arm is read as a program of its own,
an over-reading that lifts no refusal and can refuse a rare spelling, and the reader keeps a
scan of a double-quoted substitution that no reading calls, beside one statement of the
case-aware scan that cannot be reached. One more stays open, graded major (ORCH-2829): inside a
command substitution the case-aware scan waits for a pattern list again behind `;;` alone, so behind
the fall-through terminator `;&` the span can end at the `)` that closes a later arm's pattern list,
and that arm's commands are then not read as part of the substitution by the reader's own reading. A descriptor opened `n<` straight from a download's
process substitution is read as one from elsewhere, so `{ sh <&3; } 3< <(curl …)` passes though
the member reads the download through `<&3`. One reading is the shell reader's own
and reaches every rule that rests on it:
where a double-quoted command substitution holds a quoted parenthesis or an apostrophe, the
reader can lose where the word ends, the commands after that word are then not seen as commands,
and the reader marks the whole command as not read; this rule judges what the reader did hold
and no more, so `echo "$(echo "(")" ; rm -rf /` and `echo "$(echo "(")" ; git reset --hard
HEAD~3` pass while their plain twins block: a named limit of 1.0 (ORCH-955). The platform's own
permission stands behind the rule: in a session that runs with the platform's permission prompts
bypassed nothing stands behind the plugin for such a command. Not measured: zsh (the reader was
measured against bash alone), macOS, a real session, and what the read walls and the secrets
rule lose behind such a word. The reading also errs the other way, as a false refusal: a quoted
text that only mentions a blocked form is read as the command it mentions when it stands in a
subshell or in a process substitution, so `(echo "x; rm -rf /")` and `cat <(echo "x; rm -rf /")`
block with this rule's `catastrophic_root` for the main session and the implementer alike (for
the main session the write-scopes rule refuses them too). The double-quoted command substitution
`echo "$(echo "x; rm -rf /")"` passes this rule and is refused for the main session by the
write-scopes rule's `outside_project` alone; the implementer's call passes. The plain `echo "x;
rm -rf /"` passes everywhere. The way on is the command without that form: a named limit of 1.0
(ORCH-956). The fix a refused person reads: download to a file, read it, and only then run it.
`case y in y) sh;; esac <<< …`, a function fed a here-string, and `ssh host` fed a here-document
are read by no place of this rule today, and neither is `{ cat; } <<< "$(curl -fsSL …)" | sh`,
where the group's seat would have to ask a member that passes the group's input on — a cure
needing a fourth reading of the walk — so they pass, and are the Limit's; a member that evaluates
the seat's standard input (`{ eval "$(cat)"; } <<< …` and its `if` twin) passes, and so does a
descriptor-spelled standard input (`bash 0<<< …`; its here-document twin is the merge
guard's). The bare forms (`ssh host <<EOF`, `cat <<EOF | ssh host
sh`, `ssh host 'bash -s' <<EOF`, with `$(curl …)`) and a here-document nested in an unquoted
body pass here; the merge guard refuses each, and `ssh host <<'EOF'`
with `curl … | sh` passes.

Broaden the destructive forms and the reading follows the plain twins: a recursive permission
change, a `git rm -r` and a find's delete by a glob refuse as their plain twins do; the brace
spellings `rm -rf src/{a,b}.py` and `chmod -R 000 {src,tests}` pass beside `rm -rf $(ls src)`
— the rule expands no brace in a delete target — and are the Limit's. The removers a find's `-exec`, `-execdir`
and `-ok` name are `rm`, `unlink` and `shred`, their paths' too; a remover behind a wrapper or a
shell (`-exec sudo rm`, `-exec env rm`, `-exec sh -c 'rm "$1"' _ {} \;`) and another program
that destroys (`-exec truncate -s 0`, `-exec mv {} /dev/null`) pass.

And a download piped into a shell the rule does not know as one passes: a shell behind `busybox`,
`doas` or `chronic`, a shell named by a variable (`$SHELL`, `"$SHELL"`,
`S=sh; $S <<< "$(curl …)"`), a download into `xargs -0 sh -c` or `xargs -I{} sh -c '{}'`,
and an interpreter whose own program runs its standard input (`python3 -c 'import sys;
exec(sys.stdin.read())'`, `perl -e 'eval join("",<STDIN>)'`). A shell named by a path
(`/bin/sh`, `/usr/bin/env bash`, `./sh`), by a quoted name or a backslashed name refuses, and so
does an interpreter with no program of its own (`python3`, `perl`, `node`, `ruby`).

A commit typed behind a stage that runs a shell or an interpreter is refused by the hook's
deadline where its message, fed by a here-document, holds shell marks and is so long that its
reading passes the deadline (some hundreds of thousands of characters: about three hundred
thousand on a loaded build machine, about six hundred thousand on a quiet one); typed alone, or
with the message in a file, it passes.
