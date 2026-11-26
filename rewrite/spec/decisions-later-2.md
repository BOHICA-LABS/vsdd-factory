---
kind: doc
id: decisions-later-2
sources: [decisions.md#D39]
---

# Decisions adopted from 2026-11-25, D39 onwards

The decisions D1 to D30 are in [[doc:decisions]] and D31 to D38 in [[doc:decisions-later]]. These follow
them and are fixed in the same way. Under each, "Decided" is what was decided and "What the answer
changes" records what the other answer would have changed. A file that comes from one of them cites it as
`decisions.md#D<number>`.

### D39

- **Question.** The planning of the first wave of the widening left eighteen questions, each with the
  default its unit builds. They were put to you in one list on 2026-11-25, with a recommendation to
  change two of the defaults (1 and 15) and keep the other sixteen. One more had been answered on its
  own the same day: is `vsdd obs reset`, which deletes the data volumes of the observability stack,
  restricted to a person?
- **Decided.** `vsdd obs reset` is not restricted, in your words: "vsdd obs reset no, this doesnt need to
  be restricted". To the list of eighteen you answered "adopt", on 2026-11-25: the two recommended
  changes are made and the sixteen defaults stand.

  | # | Question | Decided |
  |---|---|---|
  | 1 | May `vsdd cycle close` close a cycle that was never released? | **Yes**, when its `brief` or `spec` decision was settled `drop`. The command stays person-only ([[command:cycle-close]]) |
  | 2 | Does an approved toolchain overwrite a `[paths]` value that detection filled? | No |
  | 3 | Is a child run, a run under its parent's lock entry, used in 1.0? | Built in the store; nothing calls it |
  | 4 | Who detects the `[release]` settings? | Nobody: they are set by hand |
  | 5 | May `vsdd new` stamp a skeleton into a class its caller may not otherwise write? | Yes, any kind |
  | 6 | What may the main session write outside the project? | Claude Code's own memory and plan files only |
  | 7 | Until `@<method>` grants are built, the devops agent cannot create source or test files in a repo-setup story | Accepted for that time |
  | 8 | The stop check of a scenario reader | A quote is 8 consecutive words of a holdout file; a check that crashes or times out is logged, not refused |
  | 9 | Do the shell checks of `gate-guard` pass what they cannot read, as the other text rules do? | Yes |
  | 10 | Does `auto-allow` approve any shell command of a spike runner inside its own worktree? | Not built |
  | 11 | Does the scope `core` approve the lint and format-check commands? | No: at `extended` |
  | 12 | `vsdd obs up --port <service>=<n>` | No option: the ports are set in the shell that starts Claude Code |
  | 13 | May the main session add a derived render to a specification's assets after approval? | No |
  | 14 | The export engines are never downloaded by a command: a person runs a printed set-up command once | As planned |
  | 15 | A CI workflow for `next/` at the repository root while the rewrite is on its branch? | **Yes**, added once the CI workflow of `next/` is built. It is the one file the rewrite creates outside `next/`, and cutover step X3 deletes it ([[packaging:cutover-steps]]). It runs when the branch is pushed, which happens when you ask |
  | 16 | At cutover step X4: eight required check names, or one aggregate job? | Eight |
  | 17 | A cool-down period for rejected ideas? | None: rejected and deferred are permanent |
  | 18 | A workflow that survives `/clear` | Refused at its next step, with a message that names the clear; the lock is released at every session end ([[topic:platform-proven-5]], item 68) |

- **What the answer changes.** With the default for 1, a cycle whose brief or specification was dropped
  could never be closed and would refuse the opening of the next one. With the default for 15, nothing
  would run the suite on Linux until cutover: no Linux machine is within reach of the build, and several
  platform items are open for want of one. The sixteen others are built as their units planned them; a
  different answer to one of them later is a change to that unit's code and to the file that owns the
  fact.
