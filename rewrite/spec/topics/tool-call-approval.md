---
kind: topic
id: tool-call-approval
sources: [hooks.md#2.11.10, hooks.md#2.6, BLUEPRINT.md#5.4, BLUEPRINT.md#2.4, BLUEPRINT.md#2.1]
---

# Tool-call approval (decision D4)

Decision D4, adopted: the plugin may approve its own routine tool calls, so that unattended runs do
not stop on permission prompts. Plugin agents cannot set a permission mode, so in the default mode
every edit, build, test and commit inside a workflow asks the person. A call is approved only when
every other hook rule passes.

## The question and the answer

- The question (decision D4, [[doc:decisions]]): "May the plugin approve its own routine tool calls, so that
  unattended runs do not stop on permission prompts?"
- The answer, scoped: edits inside story and spike worktrees and the state directory by the agent
  whose role may write them; the project's configured build and test commands; `git add`, `commit`,
  `status`, `diff` and `log` inside those worktrees; and `vsdd` commands the caller's role allows.
- Where the answer is built: `auto-allow` (build package H6); the storage of the
  answer is part of `vsdd init`.

## The mechanism

The one mechanism is [[rule:auto-allow]] returning `Permit`; static permission rules in a settings
file are only the fallback if a platform change breaks the hook permit, because static rules cannot be
scoped by agent role. The rule has two parts: a narrow built-in permit (the plugin's own method,
template and asset files, and a single `vsdd` call the caller's row grants), and the project's chosen
scope. What each scope approves (`off`, `core`, `extended`) is the scope table in
[[rule:auto-allow]].

A worktree of the project is a linked worktree at or below its resolved root whose pointer names a
folder of the `worktrees` of a git directory of the project — its own (git's common directory of the
checkout at that root, a submodule's and a separate one included) and, at a hub, each member
repository's that the configuration names — that names it back, and a permit takes the worktree git
itself would discover from the call's place, so a `.git` between them gives none, and the permit's
worktree is one whose own pointer is the one of its place (ORCH-704). A path with a part named
`.git`, in any case, is never a builder's scratch file nor an edit permit's target.

A marked `vsdd` call the main session runs in a prompting mode asks the person, and the reason the
question carries says what is asked: that this `vsdd` command — named by the words the dispatcher
registers it under, `vsdd -C` and its like skipped — waits for the approval when the main session
runs it. The reason does not say the command changes factory state, because read-only calls the
rules do not grant outright are asked too (ORCH-46, second round). The caller marker's key is not
shown there (it rides the rewritten command the prompt already carries, finding ORCH-46): a reason
of the key's own read like the command's output, and a session that could not answer took it for
one.

## The switch

The answer is stored as `[hooks.rules.auto-allow] scope` in `factory.toml`. `setup` asks the person
before it runs `vsdd init`, and passes the answer as `vsdd init --auto-allow <scope>`, because `init`
is the one moment the plugin writes that file; on a project that is already initialised, `setup` shows
the two lines to add. `vsdd config set` is person-only, so an agent cannot change the scope (see
[[topic:rule-tuning]]). `extended` goes beyond the list in decision D4, so the plugin never turns it
on by itself: `setup` describes both scopes and the person chooses.

The smoke tier counts prompts in the default permission mode for one builder step and one experiment
spike, and the greenfield proof counts them for a wave; an experiment spike still meets prompts for
commands outside the forms ([[rule:auto-allow]] has the forms and the rationale).

## Platform facts

The probe of 2026-11-23 proved the permit in the default permission mode, in the main session, a
dispatched agent and a workflow step; in the `auto` permission mode the platform allowed the
unapproved control call as well. Whether the permit is honoured for the `Workflow` tool, and the
fallback if it is not, are in [[topic:hook-platform-facts]].


## The new reads of a builder's row (rows 65 and 67, answered 2026-12-05)

Row 65 of the owner's list — parts (A1), a compound of permitted reads is
permitted, and (A2), a look at paths inside the project and the story's
worktree — was answered by the director on the owner's behalf on 2026-12-05
with terms, attacked by four independent reviewers, and narrowed; row 69
carried the narrowings back and the director answered it the same day. Row 67
(1), the search tools of the platform under the plugin's own folders, was
answered with it. What is built is the amended ruling of the round
fix-wave-read-permits (RULED-FORMS-2.txt and its row-69 addendum); this
section is the product's own text of it. The ceiling of the greenfield proof
stays 0: the permits are no wider than the calls a real wave typed, and a
fresh wave is not expected to reach zero prompts by reading alone.

G-WHO. The new forms stand only for an eligible caller at the scope
[[rule:auto-allow]] `extended`: a row of this plugin's own agents that is not
`tool_only` and not the spike row, of the three kinds that typed the fifteen
calls — the implementer, the test-writer, the devops (row 69's narrowing) —
whose `commands` list the word `git-commit` (a `*` does not count) and whose
`read_deny`, joined as [[rule:read-walls]] joins it, names no product class.
For every other caller and every other scope every text gets the base's
answer.

The grammar gains two things and nothing else. `;` is a third separator
beside `&&` and `|`: never first, last or beside another separator; it ends a
word; inside a quoted literal it is the literal's. `2>/dev/null`, these eleven
characters, is a token of its own: only at a token's start, only as the last
token of its call, never on one call together with `2>&1`. The second gate
reads a call with the token to exactly one redirect, `2>` to `/dev/null`.

The base's forms come first. Every call of a text is first asked of the
base's forms as it stands, without its `2>/dev/null` if it carries one; a call
a base form approves is that form's, wherever it stands, and is never a look
call or a tool-read call. A new-form text is a text that holds a `;`, a
`2>/dev/null`, a look call, or is a tool-read text. Every other text takes the
base's code path unchanged, not one answer moved. A new-form text is
permitted when all of (n1) to (n7) hold; else it gets the base's answer for
the same text, allow among it.

(n1) G-WHO holds. (n2) G-CD: no call of the text is `cd`. The base's own
leading `cd <worktree> &&` form stays exactly as it is and combines with
nothing new: a text that holds a `cd` anywhere and also a `;`, a
`2>/dev/null`, a look call or a tool-read call gets the base's answer, and
calls 15 and 26 of the real wave keep their prompts. (n3) G-READ: every call
of the text is one of R1, R3 (the look call) or F, or the text is a tool-read
text. There is no R2: a call of the base's read form is no read call of a
new-form text. R1 is a git read call of the shapes the fifteen typed and no
other: the program is the bare word `git`; its first two words are
`-C <dir>`; the directory is a bare word that begins with `/` and holds no
part `..`, no part `.` and no empty part, and both its abspath and its
realpath equal W itself; then exactly one of `status --short`; `log` with only
`--oneline`, `-<digits>` and `--format=%H` and no operand; `show --stat HEAD`.
No revision but HEAD (row 69's second term). F is a filter, only directly
after `|`: only `head`, with the options the base's filter form gives head and
no operand. (n4) every call that follows `|` is F. (n5) `2>/dev/null` stands
only on a look call; `2>&1` only on the tool call of a tool-read text. (n6)
the configured command is never a read call, also where its own string holds a
new token; the loopback curl and every git write verb are no read calls —
G-READ is the positive list, never a list of what is refused. (n7) one W a
text: every look operand and every R1 `-C` name the same story worktree.

W is `<the project's resolved root>/.worktrees/<id>`, the folder's name as
stored, found by place with the root-anchored reader
`project.containing_worktree` of kind story; a folder that only a `.git`
pointer or a branch makes a worktree is none (the base the round
fix-worktree-by-place lays). The worktree's own `.git` entry is the one of
its place as the permit's finder `_worktree_holding` reads it; where that
finder does not believe the worktree, the base's answer stands.

C3, the look call: the program is the bare word `ls` or `cat`; no word of the
call begins with `-` (no option, no `--`); at least one operand; every operand
a bare word of the grammar, never a quoted literal, that begins with `/` and
holds no part `..`, no part `.` and no empty part but one trailing slash; for
each operand `P`, `os.path.abspath(P)` and `os.path.realpath(P)` both lie in W
itself or below it; the resolved form holds no part `.factory` below W and is
no regular file with more than one link; and the operand's abspath is one of
the paths `hooks/reads.read_targets` names for the segment, so read-walls and
secrets have judged every operand the permit takes — a call whose operand the
reader does not name gets no decision. The call carries no `2>&1`;
`2>/dev/null` may be its last token.

C4, the tool-read text: the whole text is one pipeline — bare `vsdd`, `-C`,
one bare word whose realpath equals the hook's project's resolved root,
`config`, `--json`, an optional `2>&1` as its last token — then F calls; no
`;`, no `&&`, no other subcommand, no path to the tool. What such a text runs:
the runner rewrites a plain call alone, never a pipeline, so the text runs the
`vsdd` the session's own path finds, with no caller marker and the plugin's
bin not put first, exactly as the same text runs when a person approves it. A
Permit carries a reason and nothing else, so the permit prefixes nothing: where
the session's path holds no `vsdd`, the permitted text fails as it does when
approved by hand; where it holds another program of that name first, that
program runs. No permitted call puts a file on that path or makes one
executable.

The limits, by name: every option of ls and cat; a quoted operand; an operand
with `..`; a link into the worktree from outside; a hard-linked file; a
`.factory` of the worktree; tail, grep and wc after a pipe in a new-form text;
every git verb, option and operand but R1's three shapes, so a commit's id
after `show --stat` — call 17 as it was typed keeps the prompt, typed with
HEAD it is permitted; a git call that rests on where it stands; a spike's
worktree; two worktrees in one text; every subcommand of the tool but
`config --json`; the tool by a path; grep, head and tail with a file from the
root, and the main checkout; the plugin's folder for the shell; a cd in the
middle; the main session and every row that is no builder's; the scopes core
and off.

The third entry, the search tools: a `Grep` or `Glob` call is permitted, at
the scopes and for the callers the Read permit stands at, when the call's
`path` is given, is absolute, and lies under one of the four folders
`methods`, `templates`, `assets` and `skills` of the plugin's root both as
`os.path.abspath` of the typed form and as `os.path.realpath` — a link that
leads in from outside, or out from inside, gets no permit; a Glob `pattern`
holds no part `..`, never begins `/` or `~` and carries no brace — a tilde
may hide inside one (`{x,~}`) —, a Grep `glob` filter the
same; a call
with no `path` gets no permit; the plugin's root itself and its `py`,
`policy`, `hooks` and `bin` are none of the four; the root is the one the
Read permit reads, never a folder that `project.detect` or a `.git` pointer
names. Nothing for the shell: the four calls of the real wave that read the
plugin's folder keep the prompt.

The measure of `_tmp_folds` is named (ORCH-656): the predicate reads the
folder the temporary directory stands in, not the way the temporary directory
reads the names inside it; a temporary directory that folds case by its own
attribute under a parent that reads case is not seen, and there the folded
spelling would keep the permits.

The git form's readings, relocated from [[rule:auto-allow]] with the round's
changes so that the one table stays the rule page's: a write verb's operand
holds no part named `.git`, in any reading — in `add` and `commit` after a
pathspec's magic too — nor does the folder the call runs in (a `-C` folder as
typed and resolved, a leading `cd`; no link followed), case-folded
(`.gitignore` and friends are not it). A path that does not exist passes (a deleted file, a
rename's new name nobody holds — no parent of it an entry); for `restore` and
`rm` off the disk, the index overlaid with HEAD's tree
(`git ls-files --with-tree=HEAD`) answers the reading: the path's one entry,
no parent an entry — a folder restores or removes its staged files whole; a
submodule's entry reads as its one entry, a named limit; a linked-folder
operand or a `-C` folder whose chdir parts from its text is none; the folder
the call runs in (a `-C` folder, a leading `cd`) must stand on the disk,
every row — absent from the disk, no decision where it answered allow, the
base's narrowed cell.

Limit: a routine command in one of [[rule:auto-allow]]'s forms gets no permit and
asks, though a person would call it ordinary (the limits, relocated from the rule
page with the git form's readings above for the same reason — the grammar page
stays small): a here-document or a commit message
with a line break inside one quoted `-m` (a message given as several `-m` gets
its permit); a tilde in a bare word other than those HEAD forms — the HEAD
forms of the rule's grammar, under `git log` and `git diff` alone (ORCH-1579);
`||` or a redirect to a file; a semicolon outside the new reads of this topic;
an assignment before the command; `python3 -c`; a `cd` into a subdirectory of
the worktree before a configured command. 1.0 ships with these; they are
weighed again once the proofs have counted prompts.
