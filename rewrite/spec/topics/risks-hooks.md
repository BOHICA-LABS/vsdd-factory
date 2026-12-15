---
kind: topic
id: risks-hooks
sources: [hooks.md#7]
---

# Hook risks

The risks the hook design names and what mitigates each, taken with the other rules from the hook
design (the sources line above).

1. **Unverified platform behaviour.** The three facts the first spike did not cover were probed on
   2026-11-23. `step-results` and `decisions` are proven as designed. `spike-bounds` is proven in part:
   a refused `SubagentStop` does not hold a workflow step that has already returned its result, so the
   rule holds a step at its `StructuredOutput` call instead. What is still unverified is listed in
   [[topic:hook-platform-facts]]: the command rewrite that carries the caller marker's key, the
   session id inside workflow steps, and the permit for the `Workflow` tool. Each has a named
   fallback, and in every case the tool's own checks at the point of no return still hold.
2. **The shell is not sandboxed.** Walls and write scopes over `Bash` are heuristics. A command such
   as `python -c "open(...)"` passes them, and so could a write to the evidence or decision store.
   Mitigation: walled agents get the narrowest tool set; the tool re-measures at delivery instead of
   trusting a stored record alone ([[topic:risks-pipeline]]); `vsdd validate` re-checks artifacts at
   gates. A real sandbox is out of scope for 1.0.
3. **Fail-closed lockout.** A runner bug, a broken uv, or a missing interpreter blocks every guarded
   tool in every factory project. Mitigation: `vsdd hooks selftest` in CI and in `vsdd doctor`,
   messages that carry the fix, and the emergency switch.
4. **False positives cause workarounds.** A guard that blocks legitimate commands teaches agents to
   route around it. Mitigation: parsed commands, the harvested old cases, `advise` strength for
   trials, and `rule.would_block` events to measure a rule before enforcing it.
5. **Latency and load.** About 55 to 70 ms is added to every guarded call, including every `Read`, and
   up to 16 agents run at once. Mitigation: the inert path costs 8 ms, imports are per event, bytecode
   is cached, and the performance test guards the budget. If `Read` volume proves costly, the `if`
   field can narrow that matcher at the price of weaker walls.
6. **Hooks disabled outside the runner's sight.** `disableAllHooks`, a disabled plugin or a bare
   headless run switches every gate off without any code of ours running. Mitigation: `gate-guard`
   blocks tool edits that would do it, and the survey of every workflow detects it, because its call
   has no caller marker.
7. **Policy tables have three owners.** A row that names no agent file, or a class glob that does not
   match the state layout, silently protects nothing. Mitigation: the policy tests in
   [[topic:rule-testing]].
8. **The main session and ancestor searches.** Until one of the three options in the read-walls rule
   is confirmed ([[rule:read-walls]]), project-wide searches by the main session are blocked in any
   project that has holdout scenarios, which will be felt at once. This needs an answer from the
   state design before the build.
9. **uv changes.** The launch relies on four uv flags and on uv's exit codes. Mitigation: `vsdd
   doctor` runs the exact launch command instead of comparing version numbers, and the launcher blocks
   on any unexpected exit.
10. **A hook now sits on every step boundary.** `step-results` runs when each workflow step returns. A
    bug there stalls every workflow, and a slow grounding check on a large review adds to every pass.
    Mitigation: it reads only the files the findings name, each at most once, under the same 4 second
    deadline, and it has launcher cases with real recorded results.
11. **Scope pressure.** `artifacts.toml` could regrow the old validator family one check at a time.
    Mitigation: a check is added only for a stored fact that cannot be derived, and each kind has a
    size cap so the table itself stays small.
12. **A `cd` before a background `&`.** A `cd` that ends no pipe and that a real `&` sends to the
    background runs in a child and moves nothing: the command after it is judged where the list
    stands, as its plain twin is (ORCH-1095); where the `&` is read as joined to an operator beside
    it, the move is taken as any move's (item 14 names one such reading). The reader's other unplaced forms — a `pushd -n`, a tilde after `HOME` is set,
    `git -C ~` — are answered unknown, and refused.
13. **A repository whose refs are kept in the reftable format is not supported in 1.0.** Its `HEAD`
    holds a placeholder (`ref: refs/heads/.invalid`) the branch reader does not read, so the merge
    guard refuses every commit as on a guarded branch, and the remedy it names
    (`git switch <branch>`) does not help there.
14. **In a top-level subshell, the base reading reads a real background `&` with a spaced
    `>`-family redirect behind it as the joined `&>`.** The subshell's interior is read from
    rejoined words, where the blanks between the two cannot be told apart from the joined
    spelling, so the commands behind the move are judged at its target as well: a refusal where
    the plain twin may pass (`( cd X & >/dev/null; echo x > f )` beside `( cd X & echo x > f )`).
    Inside a span the reader declines (a
    double-quoted substitution that holds a lone parenthesis) a command behind a backgrounded cd
    with a spaced redirect behind the `&` is read the same way: it is judged at the place the cd
    names and, as behind a move that may not have run, at the place before it (item 20), so a
    caller a wall denies is refused there where its plain twin is.
    A named limit of the walls' shell reader, recorded before cutover
    ([[rule:read-walls]], [[rule:write-scopes]]).
15. **`cp`'s link-keeping.** `cp`'s link-keeping is read from one setting, in the order written —
    `-L`/`--dereference` set follow, `-P`, `-d`, `-a`, `--no-dereference` and `--archive` set
    keep, the last one written wins — a recursion (`-r`, `-R`, `--recursive`) keeps where none is
    written, and one of the base's four letters `P`, `a`, `d`, `R` in a short word keeps the link
    whatever stands behind it: the floor's spellings (`-PL` and its twins) are read as keeping
    the link where `cp` follows, so the wall refuses more than `cp` keeps there, and never less
    (co-final-product-425-C2-1). A named limit of the walls' write reader
    ([[topic:information-walls]]).
16. **The CDPATH kind of the relative-write clause's move record
    ([[topic:relative-write-clause]]).** The CDPATH kind is read from a prefix assignment on the move itself, from a
    plain assignment of an earlier segment, from a prefix assignment on an earlier command, and from a word
    of `export`, `declare`, `typeset`, `readonly` or `local` that holds `=`; `printf -v`, `read` and
    a `${CDPATH:=...}` default are not read. A named limit of the walls' write reader
    ([[topic:information-walls]]).
17. **The fallback if the two platform facts of [[rule:step-results]] change (the payload
    carries the whole result; a block makes the agent answer again) needs no tool in the
    agent.** There is no `vsdd step
    record` command: the adversary, the code-reviewer, the security-reviewer and the
    scenario-reviewer have no shell, so no fallback that needs a tool in the agent can stand in.
    If a later platform release changes the behaviour, the fallback is one that needs no tool in
    the agent: the runner stores the result at `SubagentStop` from the subagent's transcript
    (`agent_transcript_path`), and ungrounded findings are marked advisory when the tool computes
    the verdict. The weekly conformance tier re-checks the two facts ([[rule:step-results]]).
18. **A whole directory moved, removed or copied over by a walled agent ([[rule:write-scopes]]).**
    For a walled row — a row no full grant of the project class covers — a shell call that takes a
    standing directory whole (the source of a move, the operand of a recursive removal, a copy's
    destination that stands) is judged by the files the directory holds, each answering as it
    answers when the call names it. The clause answers only for a directory of the project: one
    that resolves into the project's root or into a story worktree the product recorded, or that
    holds one of them, read where the directory resolves to and not as the word is typed; outside
    it the answer is what it was before the clause, so an agent clears a scratch folder of its own
    outside the project as before. The walk reads at most 256 files: a directory of the project
    that holds more is refused whole, a directory of the agent's own files among them, and the
    refusal names the three ways that work — the files, or the subdirectories of at most the
    bound, by their own names; build output by the tool that made it; the directory left to the
    main session. A walk that meets the hook runner's deadline is refused. The main session and an
    agent of no page meet none of this. As a limit and not a promise, what the clause does not
    ask, the hole staying open there as before it: a directory named by a name that the command
    itself gave a value (an agent that first gives a folder's path to a name of its own in the
    same line and then moves the folder by that name is not asked about the files the folder
    holds); a directory in a part of the command whose place the reader cannot read; a word whose
    parent components stand behind a link, which is read where its letters lead and not where the
    disk leads, so a directory of the project reached that way through a link outside it is not
    asked (its landed example, the recursive removal of the parent folder typed where the call's
    place is spelled through a link outside the project that leads into the story worktree, is
    refused today by the destructive rule's row `bash-destructive/worktree_delete`,
    [[rule:bash-destructive]]); a directory typed inside the project that resolves outside it; and
    the programs that take no directory whole — a `find` with an expression, `touch`, a restore, an
    archiver's extraction over a standing directory, `install -d` — which are judged as the single
    targets they are. The wider readings are rounds behind measures of their own and are not begun
    for 1.0 without the owner's word (ORCH-591, ORCH-2669, ORCH-2670, ORCH-2708).
19. **A `.git` entry planted between a walled agent's shell target and the worktree the product
    recorded ([[rule:write-scopes]]).** For a walled row, as item 18 names it, a shell write the reader
    reads, to a path that no class matches where it stands because an entry named `.git`, a file or a
    folder, stands between the path and the governing worktree, is classed again against that worktree:
    the story worktree the product recorded where one holds the path, the project's root otherwise. The
    ordered checks then answer for the class the path has there: a class the row may not write is
    refused, a class the row's grants cover passes as before, and a fault of the anchor's own readings
    is answered by the refusal, never by the pass. The main session and an agent of no page meet none of
    this. As a limit and not a promise, what the anchor does not cover: the plant itself, which the
    anchor does not refuse and which is still made wherever the git-directory clause (check 8 of
    [[rule:write-scopes]]) reads no target; a `.git` entry planted inside a hub member's tree, which is
    not read, that member's own root governing its tree; and a git submodule, which nobody measured
    (fix-create-own-file-C1-7, ORCH-2732).
20. **Behind a move that may not have run, a command is judged at both folders.** A `cd`, a `pushd`
    or a `popd` may fail or not run, and the shell then stays where it was. For a caller a wall
    keeps from a class of files (the holdout-evaluator and the scenario-reviewer from the source, a
    writer caller from the source files it is not given), a read or a write by a relative name that
    a semicolon, a line feed or `||` joins to such a move is judged at the folder the move names
    and at the folder before it, and is refused wherever its plain twin is refused, also where the
    move did run: the hook cannot tell whether it ran. For example, the holdout-evaluator that
    moves into a folder that does not exist, types a semicolon and reads a source file by its
    relative name is refused. A command that `&&` joins to the move is trusted, and so is a pipe
    behind such a command, so the method's filtered test run (a move into the worktree, `&&`, the
    test command and a pipe into `tail`, `head`, `grep` or `wc`) keeps its automatic allowance. A
    move that another element of a pipe follows, or that ends no pipe and a single `&` sends to the
    background, moves nothing (item 12); a move that ends a pipe leaves the place unknown, also
    where a single `&` sends that pipe to the background, and what follows it by anything but `&&`
    is judged there and at the folder before the move, what `&&` joins to it there alone; where a
    line feed stands between the pipe's bar and the move, the move is read as a plain one. As a limit and not
    a promise, a move whose word the reader cannot read whole keeps the limits it had
    ([[rule:read-walls]], [[rule:write-scopes]]). The same holds behind a move that itself stands
    behind `||`, behind a move with the word of negation before it (not where the shell's timing
    word stands before that word: below), and for a command inside a pair of parentheses behind
    such a move: a relative read or write there is judged at both folders also where `&&` joins it.
    The refusal is the wall's own sentence about the file and does not name the way out; where the
    command in the parentheses itself changes into the source folder, the refusal names that folder
    rather than the file. Type the move and the command joined by `&&`, with no `||` before the
    move and no word of negation, and the command outside parentheses; or write the path whole. Two
    shapes of the same class stay open, each a major whose cure is a round of its own: where the
    shell's timing word stands before the word of negation, a negated move is still trusted unless
    the move itself stands behind `||`, so a command `&&` joins to it is judged at the folder the
    move names and not where the shell stands when the move fails (ORCH-2827); and behind a move
    that may not have run, a further move by a relative name is followed only from the first move's
    folder, so what follows it is judged where the shell stands when the first move fails and the
    second runs only where that folder is one the hook judges anyway (ORCH-2828). In both a walled
    caller's relative read or write can pass where its plain twin is refused: such a caller writes
    the path whole, or, behind the second shape, joins every move by `&&` with no `||` and no word
    of negation before it (ORCH-1096, ORCH-2786, ORCH-2817).
