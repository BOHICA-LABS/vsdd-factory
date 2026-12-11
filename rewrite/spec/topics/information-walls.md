---
kind: topic
id: information-walls
sources: [agents-skills.md#2.9, BLUEPRINT.md#4.3, hooks.md#2.11.2, hooks.md#2.7]
---

# The information walls

The walls are the design's answer to "who may know what": they keep hidden scenarios out of builder
context, keep reviewers independent of each other, and keep every agent inside its write scope. They
are enforced by the hook runner from data and records, keyed on the calling agent's type. This topic
is the map; the definitions live in the tables and rules.

## The four tables, and where they live

| Table | Defined in | Enforced by |
|---|---|---|
| Path classes | [[table:path-classes]] (the content of `classes.toml`, which is authoritative on names) | [[rule:read-walls]], [[rule:write-scopes]], [[rule:tests-first]] |
| Wall rows, one per caller | [[table:walls]] (the content of `walls.toml`) | [[rule:read-walls]], [[rule:write-scopes]] |
| Dispatch | the `dispatch` key of a wall row | `read-walls` on `PreToolUse` for `Agent` |
| Command scopes | the `commands` and `vsdd` keys of a wall row, with [[table:command-families]] and [[table:walls]] | [[rule:bash-git]], [[rule:gate-guard]] |

What each wall key means (`read_deny`, `read_allow`, `write`, `story_only`, `dispatch`, `commands`,
`tool_only`, `vsdd`, `spike`, `relaxed_by`) and the write-grant suffixes (`:create`, `:frozen`,
`:before-red`, `@<method>`) are documented in [[table:walls]].

## The walls, in short

The rulings, authoritative for the roster's walls:

- **Holdout.** `holdout` (hidden scenarios, their evaluations, and review findings that quote them) is
  readable only by `product-owner`, `scenario-reviewer` and `holdout-evaluator`.
- **Reviews.** Reviewers cannot read `reviews`.
- **Runs.** No caller can read `runs` (stored step records), the main session included; what a step
  needs from an earlier step arrives in its prompt, and people read findings through `vsdd review
  show`.
- **The tool's cache.** The index cache the catalogue keeps at `.factory/local/index.json` (the
  `cache` class, contained in `local`) gathers every artifact's frontmatter, title, criteria and
  items, so it holds what walled classes hold; every row denies it, the main session's included, and
  the way to an artifact's frontmatter is `vsdd list <kind>`, which the walls judge.
- **Code-reviewer.** Reads nothing in the state directory except `evidence` and `guidance` (the
  conventions and review rules it is given).
- **Holdout evaluator.** Cannot read source, tests, CI, stories, or any specification except the
  brief.
- **Scenario reviewer.** Cannot read source, tests or the gate evidence the review patch is kept in.
- **Outside.** Agents with no shell or a `vsdd`-only shell, the clerk and the spike runner, whose
  shell runs git and vsdd in its own worktree, cannot read outside the project, the plugin and the
  temporary directory; a device [[rule:read-walls]] lists carries no class.
- **The main session** is walled like an agent (decision D6): it cannot read `holdout`, `runs` or
  the `cache`;
  inside the state directory it writes only `brief` and `deferred`; and it cannot commit on the
  integration or release branch. When it dispatches an agent that can read hidden scenarios, the hook
  checks that agent's final message for scenario text before the message reaches the main session.
  `[hooks] main_session_wall = false`, which only a person can set, relaxes this row alone and is
  announced in every briefing.

## Reads, writes and searches

- "May not read" covers the `Read`, `Grep` and `Glob` tools and any `Bash` command that names a path
  in the class, a `vsdd` read command that prints the class ([[table:walls]] `[reveals]`), and a
  browser tool opening a `file:` address in it. Wherever a row says `holdout`, it covers
  `holdout-evaluations` too.
- How `read-walls` finds the paths a call would reach, per tool, is in [[rule:read-walls]], including
  the ancestor-search case that lets the main session search the project root.
- The seven checks `write-scopes` makes, including shell writes into the state directory, stray
  `.factory` paths in worktrees and the `partial` mount condition, are in [[rule:write-scopes]].
- Builders write project code only inside a story worktree, and only in the classes their row grants.
  A path in the product tree belongs to exactly one class (the precedence of
  [[table:path-classes]]).

## What the walls rest on

- Spike containment: a spike runner inherits the asker's walls, on hook-written facts ([[rule:spike-bounds]]). This is what lets `code-reviewer`, `holdout-evaluator` and `scenario-reviewer` ask safely.
- A walled spike keeps its ledger entry inside the holdout wall, and its kept worktree is read as the
  class `holdout` by the one reading, denied to callers denied `holdout` ([[rule:spike-bounds]]);
  which spikes are walled is in [[topic:spikes]], and what a reader outside the wall is given of one
  in [[topic:walled-findings]] (decision D40, answer 11; built in wave 3 of the widening).
- Step results store walled findings so that derived outputs carry only the walled key ([[rule:step-results]]).
- Every agent with a `read_deny` entry has only tools the runner can inspect, plus tools that cannot
  read project files; a lint test checks this against `walls.toml` (need A2).

## The git wall

The git wall of [[rule:read-walls]] — what a caller walled from the `holdout` class may not type,
and what it cannot see — holds a page of its own: [[topic:git-wall]].

## Limits

Stated plainly in [[topic:risks-hooks]]: the shell is not sandboxed, so the
`Bash` checks are heuristics; tools the runner cannot inspect are kept off
walled agents (need A2); a real sandbox is out of scope for 1.0.

The `Bash` reading's limits of 1.0, each a form that passes for a caller denied the class the path
holds (`holdout`, or a product class the row denies; the process-relative one only where the
descriptor is a plain file), measured on the tree through the real hook (ORCH-30's filing entry;
Linux has no `/.vol`):

- An import lists each file over its cap by its new path, whole, in the `[caps] waived` row of
  `.factory/factory.toml`, which is of the `config` class: a role denied the waived file's own class
  reads the file's name there and never its contents; the hidden scenario over its cap is listed as
  `.factory/holdout/HS-<NNN>.md` (fix-import-unkeyed-C2-1).

- A word that holds `..` after a symbolic link is classed at its lexical form, and the kernel
  resolves the link first: with a link outside the project to `.factory/holdout`,
  `cat <outside>/l/../holdout/HS-001.md` reads the holdout file (answer 0) while the same read
  through the link without `..` is refused (ORCH-34).
- A file under the holdout folder that is itself a link out of the wall, reached by a path
  through a link to that folder (`tlnk/s.md`), is read as the file it leads to: by that path a
  caller the walls keep from the holdout may Read or cat it, and a step result may cite it; its
  own `.factory/holdout/` spelling is refused. Keep no link in the holdout folder that leads
  out of it.
- A `cd` whose target is spelled with a tilde gives the next segment no place, so its relative
  words are read at the old directory: with the project under the home,
  `cd ~/<project>/.factory && cat holdout/HS-001.md` passes (0), while the tilde word
  `cat ~/<project>/.factory/holdout/HS-001.md` and `cd .factory/holdout && cat HS-001.md` are
  refused (ORCH-35).
- The word of `case` is not walked as a `for` header's words are, so a substitution inside it is
  not read: `case $(cat .factory/holdout/HS-001.md) in *) echo x;; esac` passes (0) while the same
  read in a `for` or `select` header is refused (ORCH-388).
- On macOS a file named by its volfs spelling (`/.vol/<device>/<inode>`, a directory's entry as
  `/.vol/<device>/<inode of the directory>/<name>`) has no ancestor that is the project root, so
  every wall that classifies a path through the path helper classes it outside the project (ORCH-30).
- Inside a shell command string the parse does not enter (one that holds a `for` loop, as below), a
  brace group that holds a quoted comma is kept whole where the shell cuts it at its unquoted commas
  and expands it: `bash -c 'for i in 1; do cat .worktrees/{spike-other,"x,y"}/HS-001.md; done'`
  passes (0) while the same string with `{spike-other,xy}` is refused (fix-walls-rule-r4-C2-1); a
  string the parse enters is read as segments, whose argument words are not brace-expanded:
  `cat .factory/{holdout,x}/HS-001.md` passes (0) while the plain word
  `cat .factory/holdout/HS-001.md` is refused (co-final-spec-C1-1).
- On a command's own path a line continuation before the command's first word hides nothing:
  the lexer skips a backslash-and-line-feed pair wherever no word has begun, so a command
  indented on the line behind `\` is read exactly as its one-line twin, and a real background
  `&` with a spaced `>`-family redirect behind it is a background operator everywhere but an
  interior the reader hands on as rejoined words, where the pairs are gone from the text and
  `& >` cannot be told apart from `&>` (co-final-product-108-r4-C1-3, co-final-product-108-r4-C2-1);
  what passes there is item 14 of [[topic:risks-hooks]].
- A process-relative name outside the device list (`/proc/thread-self/fd/<n>`, a name through
  `/proc/self/root/...`, `//dev/fd/<n>`) is not classed by its spelling: the answer is taken from
  where the judging process's own descriptor leads. The same `cat /proc/thread-self/fd/1` was
  refused for the holdout-evaluator with the pipe a real hook runs behind and allowed when the
  descriptor was a plain file (fix-dev-fd-C1-1).
- An archiver or a recursive copy over the state directory passes: `tar cf - .factory | tar tf -`
  and `cp -r .factory <outside>` answer 0 (WR-walls-read-13).
- A link maker one of whose words the reader cannot read whole makes no overlay entry, and a
  write through that link's name as spelled (the name, a path beneath it, or the
  same unread word), by a relative or unread target, is refused for a caller under a create-only
  grant or a class wall — `create_only` where the landing's covering grants are all create-only, naming
  the landing's own class, and `unread_link` otherwise, a landing of no class among them — the
  sentence naming the step that works: make the link in a call of its own. A caller a full grant of
  the project class covers, the main session and a caller of no page, stands behind no wall. The
  plain readable twin of the same command keeps its answer, and a link to a new name of the story's
  own stays allowed (ORCH-1792, ruling (F-3)). A relative write to another name behind a maker
  whose name the reader cannot read is not refused, though the link may stand at that name
  (ORCH-2093). The landing the clause holds moves with the link: a `mv`, and a link-keeping `cp`,
  set it down at their destination, and the write behind the link is read behind
  the name it stands at now (ORCH-2092). A link the command itself made whose text is relative is
  read again from the place the carrier lands it: under a create-only grant the write through the
  moved link to a file the codebase came with is refused `create_only` (ORCH-2204); the write
  behind a moved relative link is judged, for every caller, at what the link's text names from the
  place it lands, so a refusal for the place the text pointed at before the move does not stand
  where the landing's reading lies inside the caller's grant. What `cp`'s link-keeping is read
  from is named in [[topic:risks-hooks]]. A remover's operand that
  names a made link by its closing separator (`rm -r link/`), a glob beneath a made link, and
  `find`'s `-delete` over such a path resolve through the overlay as a write beneath the link
  does: the remover is judged at the entries the link's target holds, and the glob is expanded
  there — the glob expanded only where the write reader takes the word as a target, so a
  read-only call through a made link keeps the answer the base holds it to
  (co-final-product-425-C1-2). `find` reads its leading options (`-H`, `-L`, `-P`, and `-O`
  with its level and `-D` with its debug classes) before its start points, and with `-L` or
  `-H` a start point that is a made link is followed into its target, whose entries the
  deletion empties (co-final-product-425-C1-5).
- The output word of `patch` is a write target beside the operands the call keeps, in `-o <file>`,
  `-o<file>`, `--output <file>` and `--output=<file>`; the `.rej` companion file patch writes on its
  own is not read (ORCH-1793).
- A remover behind `xargs` or `busybox` is read as the plain one. An `xargs` option word the tables
  do not know as a plain flag is read both ways, as a flag and as an option with a separate value,
  and the targets of both readings are judged; the options whose value is optional and joined
  (`--max-lines`, `--eof`, `--replace`, `-e`, `-i`, `-l`) never take a separate word. An
  interpreter's own delete (`perl`'s `unlink`, python's `os.remove`) and an operand the wrapper
  takes from its standard input are not read, where the plain remover of the same file is refused
  (ORCH-1700). A short option word of more than two characters is one word of its own: a word
  whose every letter is a plain flag's is a plain flag (`-0r`, `-r0t`), and a cluster that ends in
  a value-taking letter with its value written fused — the first letter a value letter among them
  (`-n1`, `-P4`, `-i{}`, `-0n1`) — is that option with the rest of its word for the fused value;
  the word after either is the program. A cluster that ends in a required-value letter with
  nothing written after it (`-0n 1`, `-tn 1`) takes the word after it for that option's value,
  and the word beside the program: one word is only a cluster whose value is written fused
  (co-final-product-425-C1-1). A word no table knows is read both ways as before
  (the ruling (Q4), co-final-product-357-r2-C1-1).
- A relative write behind a move the reader cannot read from the command's own text — a
  substitution, a backtick, a name the command gave no literal value, a tilde spelling, a glob, a
  brace, an arithmetic word, a default expansion, or a CDPATH the command itself sets — is refused
  for every caller, which names the two ways that work: the file's absolute path, or a move
  by a literal directory; each judged as the write rule always judged it (ORCH-2030).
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
  (`cargo fmt`, `npm install`) — a write by an unread word, a write by an absolute path, a
  write behind a move by a literal directory, and, by a reading of the code and not by a play, a
  value a loop's body gives the loop's name by `read`, `printf -v`, `mapfile`, `getopts`, a
  `${d:=...}` default or arithmetic; the checks the write rule's page lists answer before
  the clause, and a call another check refuses keeps that check's code and its remedy.
