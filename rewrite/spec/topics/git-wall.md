---
kind: topic
id: git-wall
sources: [agents-skills.md#2.9, BLUEPRINT.md#4.3, hooks.md#2.11.2, hooks.md#2.7]
---

# The git wall


The state branch `factory-artifacts` tracks the holdout in the project's repository; git prints any commit
a word names, and the read walls judge paths. So for a caller whose joined `read_deny` (the row's and a
spike's ledger entry's) holds `holdout` (the main session, `[other]`, every agent row but `product-owner`,
`holdout-evaluator`, `scenario-reviewer`, at every scope) [[rule:read-walls]] refuses a git call that names
a revision other than a HEAD form, widens to every branch, reads objects by id or brings another history
in (ORCH-697, row 72 (B)). A wall, not a narrower permit: where the hook gives no decision the platform runs
a read-only git call (`git show <branch>:<path>`) itself. Every other caller keeps every answer; no permit
is narrowed. The grammar, `hooks/gitrev.py`, reads the git reader's call at every depth the shell reader
enters and asks git nothing. A long option word is read as each judged name a prefix git takes can
mean, three characters or more, the strictest reading holding; an option word that is one of git's own
options whole stands for itself alone (`--decorate` before `--decorate-refs` of `log` and `show`,
`--force` before `--force-create` of `switch`): the word behind it is judged as git judges it, an
operand, never a value (ORCH-1843); an abbreviation of an option the wall
does not judge stays unjudged. A form inside a subshell, a group or a command substitution answers
as its plain twin where the reader's second reading reads the interior; an interior the judged
reading cannot read — an opaque segment with no inner — whose words hold `git` is refused as
unread, an ordinary git call in it too: with quotes and backslashes taken out, a word that is
`git` or ends in `/git`, wherever it stands in the text, behind a reserved word, a wrapper, an
assignment, a separator, a redirection's arrow (`git</dev/null`, `git>/dev/stdout`) or inside
a nested shell string (the fifth round's (G1)).

- **HEAD forms (W1).** `HEAD` with `~` and `^` steps only (`HEAD~2^`), two as a range (`HEAD~3..HEAD`,
  `...`; an empty side is `HEAD`), `^` before one, `:<path>` after one. Every
  other word in a revision's place is refused: `@`, `@{u}`, `@{-1}`, `HEAD@{1}`, `:/<text>`, `<rev>^{...}`,
  `ORIG_HEAD`, `FETCH_HEAD`, `MERGE_HEAD`, `stash`, `refs/...`, a branch, a tag, an id, `-`, and a range,
  `^<rev>` or `<rev>:<path>` with one of them.
- **Refused whatever the verb (W2):** a call the git reader cannot read (hidden, no verb, no git command,
  an alias, a key that redirects the verb); an expansion in a judged verb's words, global options too, but
  one whole `$(git [-C <dir>] rev-parse|merge-base ...)`, alone or left of a range to a HEAD form, its call
  judged as a segment; a `GIT_` name set or exported but `GIT_AUTHOR_*`, `GIT_COMMITTER_*`,
  `GIT_TERMINAL_PROMPT`, `GIT_OPTIONAL_LOCKS`, `GIT_PAGER`, `GIT_EDITOR`, `GIT_SEQUENCE_EDITOR`; `--git-dir`, `--work-tree`, `--namespace`, `--exec-path=`, `--super-prefix`,
  `--config-env`, `--bare`, an `--attr-source` no HEAD form, `-c alias.*`, `-c include*`,
  `-c core.worktree`, a `-c` key the shell expands; `HOME` and `XDG_CONFIG_HOME`, set for the call or
  exported for the calls after it — `HOME` redirects the configuration git reads. A redirecting name
  assigned on a program whose interior the reader enters (`GIT_DIR=<d> sh -c 'git log -1'`, `env`,
  at every depth) refuses every git call of that interior with the plain twin's words; a name of
  `PLAIN_ENV` passes, a program whose interior holds no git call is not judged, and the names are
  carried to the interior's calls alone, never to a call beside the program. A command that
  defines a function — a segment whose program is `function`, at every depth, or a `name()`
  head, a segment with a program, no arguments and no assignments followed by the reader's
  empty `()` opener segment, whatever stands before the name and whatever characters it has
  (`then f`, `f.x`, `f:x`) — whose definition's words, the reader's own segments from the head
  to the body's close, hold `git` as a word of (G1), is refused as unread, its
  git calls with it: where the keyword form is used, the keyword's body the reader reads as the
  program's own words (the reader's own reading of the keyword a rider to the shell reader's
  owner), or where any segment of the command, at any depth, assigns or exports a redirecting
  name (`f() { git log -p -1; }; GIT_DIR=<d> f`); `f() { git status; }; f` and
  `f() ( true ); HOME=<d> f; git status` answer as the base. The reader segments no
  here-document body and no quoted string, so a keyword typed inside one is no definition of
  the command, and a script staged with `cat > <wt>/x.sh <<'EOF'` passes. A top-level
  `command`, `xargs` or `eval` segment that is opaque with no inner is judged by the command
  the wrapper runs, `git` as its first word after the wrapper's own options and assignments —
  `command -v` and `-V` run nothing, for `xargs` the first non-option word is the command it
  runs, and `eval`'s string is read as an interior — so `command -v git`,
  `find <wt> -name '*.py' | xargs grep -l git` and `eval "echo git"` answer as the base; where
  the segment's text holds a command substitution its words are judged whole, and
  `echo "$(command -v git)"`, with `GIT=$(command -v git); $GIT ...` after it, stays refused
  (the price of (G1)). By its place: the
  state directory, the project's git directory, a worktree whose HEAD is the state branch (a copy of
  its folder); for a verb of (W4) or (W5), a `-C` the shell expands — an unquoted `*`, `?` or `[` in a
  `-C` word is an expansion, a quoted one a plain word — or one whose HEAD is the state's commit, while
  the state directory is a worktree of its own; where `.factory` is a plain folder there is no state
  commit, and the rule is silent. The history of another repository is the caller's own.
- **Widening options (W3)**, on every verb of (W4) and (W5): `--all`, `--branches`, `--remotes`, `--tags`,
  `--glob`, `--reflog`, `-g`, `--walk-reflogs`, `--stdin`, `--alternate-refs`, `--indexed-objects`,
  `--not`, `--bisect`, `--exclude-hidden`, cat-file's `--batch` options, and a prefix of one (git takes
  it), `--exclude` aside.
- **Every operand a revision (W4):** rev-parse, rev-list, merge-base, describe, name-rev, cat-file (after
  its type word), show-branch, cherry, range-diff, verify-commit, verify-tag, diff-tree, diff-index,
  merge-tree, whatchanged, format-patch, fast-export, archive (its tree), reflog (its ref), bisect; and,
  bringing another history in, checkout, switch, reset, merge, cherry-pick, rebase, revert, read-tree,
  pull (any operand), symbolic-ref (a second word). Every operand before `--`, and of a call with no `--`, is a HEAD form; after `--` too for a verb
  that takes no path. merge, rebase, pull and cherry with no revision take the current branch's
  upstream, read from the repository's config file (`branch.<name>.remote` and `.merge`, the branch
  from `HEAD`'s file; an `include` is not followed): refused when the call carries a `-c` key under `branch.`
  or `remote.`, when the merge ref names a state branch or `HEAD` in the spelling `refs/heads/`,
  `refs/remotes/<r>/` or `heads/` gives it, when the remote is not a plain remote name (a path or an
  address is refused), when the branch's section holds more than one distinct `merge` (the key is
  multi-valued and git takes every value), when the remote is the repository itself and the ref is not
  the branch `HEAD` names, and when either cannot be read; passed otherwise. A control option answers
  before the upstream, each verb its own (`merge`: `--abort`, `--continue`, `--quit`; `rebase` its
  seven; `pull` and `cherry` none); so is a bare show-branch, which shows every branch.
- **A revision or a path (W5):** log, show, diff, grep (after its pattern, unless `-e` or `-f` gives
  it), blame, annotate, shortlog, ls-tree. A word after `--` is a path, the path walls' (but
  the word after the path of `blame -- <path> <rev>`); a word before `--` is a HEAD form; with no `--` a
  word is a HEAD form or a path that stands at the call's place, for git refuses a word that is both. A word
  that is neither is refused: the wall cannot tell a missing path from a branch or an abbreviated id
  without asking git ("put `--` before a path"). `ls-tree`'s first operand is a revision; `diff --no-index` is not judged, the whole
  word only: a prefix of it is refused, for git 2.43 reads the prefix for another option of the diff. `blame` and `annotate` get no path test, for git never refuses a word that is both: with
  no `--` one operand is the path, of two one is a HEAD form, of more each but the last is one.
- **Revision-valued options (W6)** are HEAD forms: `restore --source`/`-s`, `rebase --onto`, `commit -C`,
  `-c`, `--reuse-message`, `--reedit-message`, `--fixup`, `--squash`, `--default`, `--ancestry-path=`,
  `blame --ignore-rev`, `format-patch --base`, `--interdiff`, `--range-diff`, `check-attr --source`,
  `ls-files --with-tree`; a short one's attached value (`-s<rev>`) too.
- **Not judged (W7):** status, add, mv, rm, ls-files, clean, check-ignore, check-attr, commit, restore,
  branch, tag, for-each-ref, show-ref, ls-remote, remote, config, push, fetch, init, version, help, gc,
  fsck, count-objects, hash-object, write-tree, update-index, checkout-index, apply, am, rerere, prune,
  repack, pack-refs, maintenance, stash, worktree. But for the words that move a stash, or name, place or print the state branch's
  history, read after `--` as before it, an expansion refused: `stash` other than `push`, `save`, `pop`, `apply`, `drop`, `list`, `clear`, `create`, a named
  stash, `stash list` with a patch; a `branch` start point (`-f`, `-t`), a `-u`/`--set-upstream-to` of
  no HEAD form, and a `tag`'s object, other than a HEAD form (a listing, delete or verify aside); a
  copy or a rename (`-m`, `-M`, `-c`, `-C`) only when an operand is a state branch's name or holds an
  expansion the shell can split, a lone new name holding more than one expansion whole (`git tag "v$V"`) answering as the
  base gives, and a lone operand that is one expansion whole (`git tag $X`, quoted or not) refused
  whatever its quoting, for it may split into two; a `--format` of `for-each-ref`, `branch`, `tag` refused of the atoms that print an object's
  bytes, `%(raw` and `%(*raw` with any `:` suffix, the atoms that print a commit's or a tag's message
  passing, as `branch -v` prints one already (the hole named below); `worktree add` of a revision, with
  `-f`, or of none and no `-b`, `-B`, `--detach`, `--orphan`, when the path's last part names a state
  branch or a branch that stands at the state branch's commit, read from the files;
  `worktree move`; `update-index --cacheinfo`, `--index-info`; a `fetch` refspec with a destination,
  `--update-head-ok`; a `push` to a repository on disk (`.`, a path, `file:`), `--all`, `--branches`,
  `--mirror`, `--repo`; a `remote add`/`set-url` of one, `--mirror`; `-c` keys and `config` writes of
  `remote.*`, `url.*`, `receive.*`. `fetch . <branch>` writes `FETCH_HEAD`, refused in every revision's place.
- **Every other verb is refused (W8):** it reads objects by id, brings another history in or cannot be read
  (bundle, clone, replace, update-ref, notes, filter-branch, commit-tree, submodule, difftool
  and the rest); so are options that run a program or read another
  repository or a file of revisions: `rebase -x`, `grep -O`, `archive --remote`, `blame -S`.
- **The refusal** is `read-walls`/`class_denied`: "<the word or the verb, and why>: a revision can name
  the state branch, which holds the holdout class; the <row> caller may not read it." Instead, by the
  refusal's kind: a word in a revision's place — "Name no revision but HEAD, HEAD~<n> or HEAD^
  (`git show --stat HEAD`, `git log --stat -<n>`, `git diff HEAD~<n>..HEAD`), and put `--` before a path.";
  a place — "Run the call in the story's or the project's own tree."; an option or a name that
  redirects or runs a program — "Drop the option or the name that redirects what git reads, or runs a
  program."; a verb or a form the wall does not read — "The wall does not read this verb or form; run
  it in your own terminal."

What the git wall cannot see, by name: a program that runs git itself (`python3 -c`, `make`, a test, a
script: the hook gives no decision; a shell fed its commands on stdin (a here-string among them) is
refused whole, with its limits, by the merge guard (`opaque_stdin`, [[topic:merge-guard-limit]])); `xargs git ...` and `eval "git ..."`, which
the shell reader does not enter; a git call inside a file the caller runs; what another caller made: an
alias or a configuration in the repository's config, a stash in the state directory (`stash pop`), a
branch or worktree of an earlier state commit, read at a HEAD form, another repository whose HEAD is an
earlier state commit, and any such worktree's files `cat` reads; a configuration, a hook or an
attribute file the caller writes into the git directory without git (`python3 -c
"open('.git/config','a').write(...)" && git diff HEAD~1`), with the object store; the
write walls refuse a tool call's readable write into the git directory (check 8 of
[[rule:write-scopes]], ORCH-1471) and no other; a write they do not read reaches it; the
program word an expansion (`$G log -p --all`, `$(echo git) log`, `git${IFS}log`); a `trap` string,
beside `eval`; a place the same command makes, a link or a copy, read before it stands; the names, ids
and messages (W7) prints (`branch -v`, `tag -n`, a `--format` of the message atoms); a `cd` the shell
expands (`cd "$X" && git log -p -1`, `cd "$(...)/../../.factory"`), judged where the reader places the
call, as the walls judge a variable, a `cd` spelled with a glob (`cd <root>/.fac*y && git log -p -1`)
beside it, and a `-C` the shell expands for the other verbs of (W7), `worktree add` behind one
refused, the call's place cannot be read; a relative `-C`
whose `..` climbs over a symbolic link, read at its lexical form; a repository nested in a hub's tree; and
the object store read without git (`.git/objects`, `packed-refs`): a limit of 1.0, a finding of its own.
Of a call's options the wall still cannot tell an abbreviation git takes for a judged name from the name's
whole form: it reads the word as every judged name it begins, refused where one refuses, a value judged
where one takes a revision, and otherwise, where it begins a value-taking name, the next word is taken as
that value and not judged. Where git takes the abbreviation the word is a value for git too; where git
takes none (git 2.43 takes no abbreviation for `log` and `show` and refuses an unknown or ambiguous one
outright) git itself refuses the call. An option the tables do not judge stays unjudged by name.
Row 72's (C), after 1.0, closes the class: git asked, read-only, whether each revision read and the
place's HEAD lie in HEAD's own history (`merge-base --is-ancestor`).

