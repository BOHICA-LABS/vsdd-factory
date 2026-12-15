---
kind: topic
id: bash-destructive-fed-shells
sources: [hooks.md#2.10, hooks.md#2.11.1]
---

# What bash-destructive reads where a shell is fed

What [[rule:bash-destructive]] reads where a shell reader is fed by a here-string or a
here-document, and where that reading ends; the rest of the rule's limit of forms stands on
[[topic:bash-destructive-limit]].

A command that holds a here-document outside the grammar's top level, and a shell that takes its
commands from its standard input other than by a plain here-document at the top level, whose body
this rule reads, is refused whole by the merge guard before this rule's reading counts for a
person ([[topic:merge-guard-limit]]); what follows says what this rule itself reads.

Where a shell reader is fed, the text a here-string or a here-document on its standard input
brings is its program, whatever the delimiter's quoting: text the outer shell expands holds the
download standing wherever a substitution runs one, its output spliced into the program, and the
text's own pipes are its reader's — `bash <<EOF` or `bash <<'EOF'` with `curl … | sh` for
its line, `sh <<< 'curl … | sh'`, `bash <<< "curl … | bash"`: each answers what its
`bash -c` twin answers, while `rm -rf src` in a body refuses, as do `bash -c "$(curl …)"` and
`sh < <(curl …)` there; the same delete brought by a here-string, `sh <<< 'rm -rf src'`, passes
where its here-document and `bash -c` twins refuse (finding ORCH-1737). Text
the reader parses itself is judged as the base judges the same text as the string of `bash -c`: a
command of it whose program is a command substitution that runs a downloader refuses, and an
assignment's value, a test's operand, an argument and a single-quoted literal pass. The same command
refuses typed at the command's own level, in a subshell or a
group whose interior the reader reads, behind a wrapper the reader takes off, and behind the head of a shell's or an eval's command string; and an eval of
such a substitution refuses inside a command string as it does typed at the command's own level. The
reading
has limits: a command of the text that stores a download's output and runs it later passes, as
its `bash -c` twin does; an escaped `$(` as the program word in a quoted body or a
single-quoted here-string refuses where its `bash -c` twin passes, an escaped backtick as the
program word in a quoted body refuses too, an escaped `$(` as an argument in a quoted body
passes; a here-string's word held in parts is one text to the reader: an assignment
from a download in the reader's part refuses where another part of the word runs a command
substitution of any kind (`bash <<< "cd $(pwd); x=\$(curl …); echo \$x"`) and passes where the
other part holds a parameter alone, and the way on is the reader's part alone as the whole word,
in one kind of quoting (`bash <<< 'x=$(curl …); echo $x'`, `bash <<< "x=\$(curl …); echo \$x"`),
or its assignment as the line of a quoted here-document (`sh <<'EOF'` with `x=$(curl …)`): each
passes; two backslashes before an opener in an unquoted body
pass this rule's reading and are refused whole by the merge guard; inside a command substitution
a shell fed by a here-string is read and one fed by a here-document is the merge guard's whole
refusal, and an interior here-string beside a later here-string of the same text takes that
one's quoting. A reader that is no shell feeder passes a here-document or a here-string of its own
through to the stage after it, the download standing in its text judged by who parses it: `cat`,
`jq .` and `tac` under `<<< "$(curl …)"` into `sh` refuse,
`cat <<< 'x=$(curl -s …)' | sh` passes. An `eval` stage whose own here-document or here-string leaves a download
standing is read in the walk of the pipe as such a reader of that text alone, a limit of 1.0: behind a download in a pipe this
rule does not ask there whether the eval's words run the pipe; where the merge guard finds in those words
a substitution it takes for a read of the standard input by its name, it refuses the command whole, with
that guard's own way out ([[topic:merge-guard-limit]]); for the eval's other words this sentence promises
no refusal, and the entry is open (ORCH-2340). The seat's here-document body is
the shell member's own program whatever the delimiter's quoting, judged as `bash -c`'s string is
by who parses the text, and the seat's here-string by the same split: `{ sh; }`, `( bash )` and
`if true; then sh; fi` with a quoted download body refuse, and `{ sh; }` with a quoted body of
one assignment from a download (`x=$(curl …)`) passes.

Beyond one command string the rule reads on at every depth of command strings to eight, typed or fed
to a shell: a shell's string that evals a second shell's string that pipes a download into a shell
blocks as the plain pipe does. Command strings more than eight deep inside each other, or one inside
another longer than 100,000 characters, are refused unread whatever they hold, and the refusal says
why: write the commands into a script file and run that file, or type them with fewer levels. A
command of millions of characters, from about 2.8 million with every rule a project runs, is refused
at the runner's deadline instead, the block naming whichever shell rule was running, a locked wall
among them; what that block says, and that the quarantine is not set for it, is in
[[topic:hook-failure]].

Where the reader leaves an interior unread, inside a pair of parentheses or inside a command substitution
among an assignment's or an argument's words, this rule judges it from its text ([[topic:bash-destructive-limit]]) as the same line typed alone
(ORCH-2853, the cure of ORCH-2808): a download piped into a shell that stands inside a shell's own string is refused
there as it is refused typed bare, and so is one that stands inside a shell's own here-document within a pair of
parentheses; within a command substitution a shell's own here-document is not this rule's to judge: the merge guard
refuses such a command whole for every caller ([[topic:merge-guard-limit]]), and there the refusal rests on that guard
alone. Instead of such a line: download to a file, read the file, and run it by name.

Two limits of 1.0 stand inside a pair of parentheses (ORCH-2808, open in this part; measured for the 22 caller rows of
the walls table). Where one group holds more than one here-document and a program that is no shell reads the first, a
shell further down the group that is fed a download piped into a shell is not read by this rule: the group passes it
for every caller row, and 16 callers are let through, where the same lines typed alone are refused for every row. And
where a group opens two here-documents on one line under one delimiter name, the first read by a program that is no
shell, this rule judges the shell by the other reader's body: a group whose shell is fed a harmless body is refused
for every caller row when the first body holds such a pipe, though no line of it typed alone is refused; written on
separate lines, the same group passes as its lines typed alone do.
