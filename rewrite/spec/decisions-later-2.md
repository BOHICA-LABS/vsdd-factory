---
kind: doc
id: decisions-later-2
sources: [decisions.md#D39, decisions.md#D40]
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

### D40

- **Question.** The planning of the second wave of the widening left twenty-three questions, each with
  the default its unit builds ([[doc:decisions]] has none of them; the list is section 6 of
  `rewrite/plans/widen/wave-2/RESOLUTIONS.md`). They were put to you in one list on 2026-11-26, with four
  marked for a look (2, 11, 16, 22) and no change recommended but one: that the unit proposed for the
  walled spike in wave 3 be accepted (11).
- **Decided.** "adopt", on 2026-11-26: every default stands, and the walled spike gets its unit in wave 3.

  | # | Question | Decided |
  |---|---|---|
  | 1 | A notification as a GitHub issue | Not built: the channel `github-issue` answers `notify.failed` |
  | 2 | A `spec` decision approved and then made stale by an edit | Opened again: the specification set is unlocked until a person decides again |
  | 3 | The `trivial` route's `verify` | The suite and traceability only, as the design has it |
  | 4 | A second migration line in the briefing, for a clone whose state is not mounted | Built |
  | 5 | `limits.fuzz_seconds`, `coverage.min`, `perf.regression_pct` | 300; empty (no floor); 10 |
  | 6 | An imported file whose body fails the 1.0 checks | Imported as it is and listed; headings renamed by `imports/rules.toml` |
  | 7 | Old multi-repository state | Not imported |
  | 8 | Two of the eight old layouts are not where the design says on this machine | Built from the design's description, tried on fixtures only |
  | 9 | Are `[evidence]` and `[project]` in the configuration fingerprint? | No |
  | 10 | Are the configuration digests kept on the state branch? | No: local, as the spec places them |
  | 11 | The walled spike (`P3REQ-09` parts 2 to 4) | A unit in wave 3 builds it; until then an asker that may read `holdout` is refused a spike |
  | 12 | A key that exempts a fixture `*.pem`, `*.key` or `.mcp.json` from `secrets` | No key: only `strength` relaxes |
  | 13 | The size of a story and of the `trivial` route | At most 13 points; at most 10 files; constants |
  | 14 | `gate ingest`'s share of cited source files | 0.8, no key |
  | 15 | Brownfield mutation | A touched module under its rate fails whatever its baseline score |
  | 16 | The rebase form of `pr` mode (forced pushes of a story branch, with a lease) | Kept, as the spec says |
  | 17 | GitHub Enterprise | `github.com` only |
  | 18 | Readiness of a started product | By `curl` only; no `commands.ready` key |
  | 19 | The scenario seeds an ingest writes | Evaluated like any scenario: `active`, `must_pass: false` |
  | 20 | The devops agent's `observability` | The product's monitoring configuration, not the plugin's stack |
  | 21 | The 3 MB cap on the shipped plugin (L-SIZE) | Stands; the unit that crosses it reports |
  | 22 | `setup` creating the remote and protecting its branches | Not built: a new capability |
  | 23 | Five fields a script reads that are in no schema | Not typed: they stay in `data`, named in each method's Result |

- **What the answer changes.** Nothing in a plan: each unit of the wave is built as planned. A different
  answer to 2 would keep the approval and the lock after a hand edit and only report the change. A no to
  11 would leave the walled spike unbuilt in 1.0, against the rule that every capability of the old
  system ports. A no to 16 would make `pr` mode merge the integration branch into the story branch
  where it now rebases. The capabilities the defaults leave out (1, 7, 10, 12 to 14, 17, 18, 22) are
  candidates for `rewrite/BACKLOG.md`, which holds only what you put there.

