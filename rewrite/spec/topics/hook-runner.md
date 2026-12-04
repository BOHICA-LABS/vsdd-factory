---
kind: topic
id: hook-runner
sources: [hooks.md#1, hooks.md#2.4, hooks.md#2.3, BLUEPRINT.md#5.4]
---

# The hook runner

In 1.0 the hook subsystem is one small Python program that uses only the standard library. A 70-line
POSIX shell launcher starts it through `uv`, and one checked-in `hooks/hooks.json` wires it to eight
events. It replaces the Rust dispatcher, 37 WebAssembly plugins and 36 bash hooks (79 registry
entries) with 18 rules.

A rule is a plain Python function. It receives the hook payload plus facts about the project and
returns allow, block, advise, add context, or permit. Gates run before the action, so an invalid write
never lands.

In a project with no factory configuration file the launcher exits before Python starts (about 8 ms).
Every failure of the launcher or of a gate rule blocks and says why. A gate can be relaxed only by a
person, and every relaxation is announced at each session start.

The rules cover general safety, information walls keyed on the calling agent, artifact validity, tests
before code, the governed merge, decisions only a person can record, spike bounds and containment,
storing every workflow step result, the session briefing and the pre-compaction flush. One JSON-lines
event log feeds the observability stack and the `vsdd explain` command.

## Layout

The layout follows [[packaging:python-package]]: one standard-library package, `vsdd`, shared by the
hook entry and the `vsdd` command.

```
<plugin>/hooks/hooks.json     generated from the rule table, checked in
<plugin>/py/
  launch.sh                   the launcher (see [[topic:hook-launcher]])
  find-root.sh                project discovery, sourced by launch.sh
  hook.py                     hook entry: inline metadata, version check, sys.path, call vsdd.hooks.main
  cli.py                      entry for the vsdd command (packaging design)
  vsdd/
    project.py                shared core: project root, state directory, worktrees, story and spike detection
    config.py                 shared core: loads and validates the project configuration, including [hooks]
    frontmatter.py            shared core: the small frontmatter reader (a strict YAML subset)
    events.py                 shared core: the one event writer and reader (see [[topic:event-log]])
    hooks/
      main.py                 read stdin, build the context, select rules, run them, emit, log
      model.py                Ctx, RuleEntry, the outcome types (the registry row is the declaration)
      registry.py             the rule table: (event, tool) -> rule modules; generates hooks.json
      emit.py                 the only module that writes a hook's stdout, stderr and exit code
      caller.py               the caller marker and the vsdd-call grammar; the plugin's root and name ([[record:caller-marker]])
      origin.py               the verdict of `script-origin`: one loop over the states of the codes table ([[table:script-origin-codes]])
      launches.py             the session launch record: one JSONL file per session ([[record:workflow-launch]])
      policy.py               loads the three policy tables
      paths.py                path normalisation, symlink resolution, path-class matching
      shell.py                splits a Bash command into segments, tokens, redirect targets, command families
      edits.py                computes the content a file would have after a Write, Edit or MultiEdit
      fingerprint.py          the configuration fingerprint: digests, the comparison at every session
                              start, and the record ([[record:config-fingerprint]])
      liveness.py             keeping the run lock fresh and releasing it at session end ([[topic:run-lock]])
      writes.py               the writer table of one shell reader ([[rule:write-scopes]])
      reads.py                the reader of what one call reads ([[rule:read-walls]])
      gitfs.py                git facts from files; one subprocess helper with a timeout
      gitcmd.py               the governed git command families of the merge guard
      admissions.py           the spike admission store's hook-side writes ([[record:spike-admission]])
      webcalls.py             the web rows of auto-allow's switch ([[topic:tool-call-approval]])
    rules/                    one module per rule (18 modules)
    policy/                   walls.toml  classes.toml  artifacts.toml
    state/  cli/              (state and packaging designs)
```

The frontmatter reader accepts one `---` fenced block at the top of a file containing scalars
(string, integer, boolean, null, a bare ISO date), flow lists (`[a, b]`), block lists of scalars, and
one level of nested mapping. Anything else raises an error with a line number, which the `artifacts`
rule reports as a block.

Its semantics are fixed by one rule: refused, not misread. On every input it accepts, its value equals
what YAML 1.1 as PyYAML's `safe_load` reads, because that is what the differential test compares with
([[packaging:tests-python]]). Every plain scalar that YAML 1.1 would read as something other than it
looks is refused, with the line number and the instruction to quote it: `yes`, `no`, `on`, `off` and
any other spelling of a boolean or null than `true`, `false`, `null` and `~`; numbers with a leading
zero, a sign, an underscore or a base prefix; floats; `12:30`; and a plain scalar holding `#` or `: `.
An agent's artifact is therefore never read differently from how it looks.

## Dispatch

Selection and the loop: for the event and tool at hand, `registry.select` yields the rules; each runs
inside a deadline; a rule crash or the deadline turns into the rule's declared failure behaviour
([[topic:hook-failure]]); `emit.finish` logs and writes stdout and stderr, returning 0 or 10. The
model of what a rule is and may return is [[topic:rule-model]]. The wiring is [[topic:hook-wiring]].

Interpreter floor: Python 3.11, the first release with `tomllib` in the standard library. The runner
has no third-party imports.

Budgets: a rule may start at most one `git` subprocess, with a 1.5 s timeout, and no rule makes a
network call. Git facts that can be read from files (`HEAD`, worktree pointers) are read from files.
Gate calls are expected in 55 to 70 ms warm; the performance test fails if the median of twenty warm
`gate` launches reaches the bound of its system: 120 ms on macOS, 250 ms on Linux, 400 ms on a GitHub
hosted runner of either system (ruled 2026-12-04; CI-5, 2026-12-02).

The readers of git's files answer only the forms git writes, and their rule is a round trip: each
reader — `HEAD`, the `.git` pointer, `commondir`, `packed-refs` — has one writer that writes its
answer back in the one form git writes, and the reader answers only when the bytes it read equal
that writing; anything else is unreadable, judged fail-closed. The pointer reads `gitdir: ` + path +
one newline; a pointer in any other form is taken for a git place whose branch is judged guarded, and
its remedy is a person's `git worktree repair`, run from the main checkout, which rewrites the
pointer. The pointer's reading is one half of the git directory's resolution, and the project's
readers of the branch and the main checkout read through that half without git's
own test of the candidate, which stays with `gitfs.git_dir`. The finder of the project root reads at
least what git reads — the pointer's first line, a final newline not required, the exact
`gitdir: ` prefix, `.git/worktrees/` in it — in the shell twin
`find-root.sh` and in Python alike, so a worktree whose pointer git follows is inside its project,
and its branch there is judged by the strict readers, guarded. `packed-refs` is read only as the file
the writer gives back: git's header, records of one id — one width through the file, as git writes
one object format per repository — and one space and the full ref name in ascending order, and a
peeled `^<id>` line directly behind its record, whatever the record's ref name is — git peels any
record whose object is an annotated tag.

Time budget per call:

| Path | Claude Code timeout | Runner's own deadline | Expected time |
|---|---|---|---|
| Not a factory project | n/a | n/a | about 8 ms (measured), no uv, no Python |
| `gate` | 30 s | 4 s, then a block that names the rule that was running | 55 to 70 ms warm (measured 57 ms on a prototype with uv start, JSON, TOML and four module imports); about 190 ms on the first call after an install |
| `brief` | 15 s | 8 s, then the fixed fallback briefing | 60 to 90 ms |
| `notify` on `PreCompact` | 30 s | 25 s, of which the state flush may use 20 s | 80 ms plus the flush |
| `notify` elsewhere | 15 s (1.5 s on `SessionEnd`) | 1 s | about 55 ms |

The platform's timeout is the only one that covers the whole launch: the shell
line of `hooks.json`, `find-root.sh`, the search for uv, uv's own start and
Python's, all before the runner's first line. On a machine waking under load
that launch alone has eaten the whole ten seconds a gate once had, and the
refusal it bought was invisible to the product (ORCH-161). The launcher
therefore stamps its start, in epoch milliseconds, in
`VSDD_FACTORY_HOOK_STARTED_MS`, taken in the hook entry only, after the two
inert exits and always over whatever value the environment held; one start of
`date`, never an interpreter, and unset where `date` fails or answers in no
form the runner reads. An unreadable stamp is never a refusal: the runner then
behaves as it does without one.

The runner reads the stamp before the alarm, the selection and every rule. A
launch that started more than two seconds ago writes one `runner.late` event,
severity warn, with the milliseconds and, in `refused`, whether the call was
refused for it; in `notify` and `brief` mode a late launch refuses nothing. In
gate mode, when the launch left less of the row's platform timeout than the
row's own runner deadline (a `PreToolUse` or `UserPromptExpansion` launch later
than 26 seconds, with the rows as this page's table has them), the call is
refused at once, before any rule runs and before anything is stored: the block
`runner_late`, of the runner's own, with the reason "the machine is busy: this
check started <n> s late" and the remedy "Call again.", logged as every block
is beside its `runner.late` event. The numbers are the event row's; nothing is
typed beside them. What the stamp cannot see is the time before the launcher's
own line ran — the platform's start of the shell and the guard command of
`hooks.json` — which the limit counts too.

The refusal is emitted through the output step as every block of the call is:
the head names the caller's tool (`blocked this Bash call.`), the `More:`
line follows the caller's wall row, and the capture and debug lines of every
path run on it. A stamp is epoch milliseconds, thirteen digits: a value longer
than sixteen digits is unreadable as any other misspelling is and refuses
nothing. And a call over 300 ms is logged `runner.slow`; the call
whose deadline struck names under `rule` the rule that was running, so its own
slowness counts for no other call's load — the busy machine's cause reads only
the slow calls that did not themselves strike a deadline, and reads their stamp
back through the events module's own reader (`vsdd.events`'s `stamp_ms`), the
one home of the stamp's form.
