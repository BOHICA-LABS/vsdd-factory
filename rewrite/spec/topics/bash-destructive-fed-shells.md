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
assignment's value, a test's operand, an argument and a single-quoted literal pass. The reading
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
`cat <<< 'x=$(curl -s …)' | sh` passes. The seat's here-document body is
the shell member's own program whatever the delimiter's quoting, judged as `bash -c`'s string is
by who parses the text, and the seat's here-string by the same split: `{ sh; }`, `( bash )` and
`if true; then sh; fi` with a quoted download body refuse, and `{ sh; }` with a quoted body of
one assignment from a download (`x=$(curl …)`) passes.
