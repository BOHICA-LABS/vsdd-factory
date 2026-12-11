---
kind: doc
id: decisions-later-2
sources: [decisions.md#D39, decisions.md#D40, decisions.md#D41, decisions.md#D42]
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
  | 2 | Does an approved toolchain overwrite a `[paths]` value that detection filled? | No — the catch-all `source = ["**"]` init writes when it finds no source folder is no detected value: it counts as unset, and the toolchain's line replaces it in place; amended on 2026-12-06: see the item "Amended, 2026-12-06 (answer 2)" below |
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
- **Amended, 2026-12-06 (answer 2).** The clause on the catch-all in row 2 was built on 2026-12-05 as
  yours to overturn, and on 2026-12-06 it was allowed by an answer given on your behalf, which you can
  overrule: the toolchain application may replace init's catch-all — the class `source` alone, the value
  `["**"]` exactly; every other set value stays as answer 2 says, and a toolchain file that names no source
  leaves the catch-all. The planned line a person approves says that it replaces the catch-all. To keep
  the catch-all on purpose, write it as a value of your own: `source = ["**/*"]`.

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

### D41

- **Question.** The planning of the third wave of the widening left eighteen questions, each with the
  default its unit builds (section 6 of `rewrite/plans/widen/wave-3/RESOLUTIONS.md`). They were put to
  you in one list on 2026-11-27, nine of them marked as a new capability. You asked to go through the
  four whose default was a plain no (3, 6, 9, 17). Each was set out with what a yes adds, and with a
  recommendation: yes to 3 and to 9, no to 6 and to 17, and 6 onto the backlog.
- **Decided.** "adopt recommendations", on 2026-11-27. As read back to you: 3 and 9 are yes, 6 and 17
  stay no, 6 goes into `rewrite/BACKLOG.md`, and the other fourteen defaults stand.

  | # | Question | Decided |
  |---|---|---|
  | 1 | A closed named spike's branch | Kept |
  | 2 | A hotfix's version | The last release's, its last number raised by one; amended on 2026-12-06: a version whose hotfix cycle was closed with no release is passed over and the next is reserved: [[topic:cycles]] |
  | 3 | In `pr` mode, may the tool put `hotfix/<version>` on the remote? | **Yes**, by one plain push that only creates the branch |
  | 4 | A dependency "beyond" what was approved | By equality of the constraint's text |
  | 5 | A file of absolute performance budgets | No: `perf.regression_pct` against the cycle's base only |
  | 6 | The sweep gate opening the `finding` decision through `commands.audit_report` | No in 1.0; backlog item 5 |
  | 7 | A sweep with `commands.audit` unset | It passes, and the report says the audit was not measured |
  | 8 | `gh auth status` for a caller that holds `git-read` | Yes |
  | 9 | Git's read commands for an agent that is not the plugin's (the wall row `other`) | **Yes**: `commands = ["git-read"]` |
  | 10 | A walled finding returned on a `--step` the runner types, until the step key is recorded | Yes |
  | 11 | The `spec` workflow's `variant` | A design variant the person already prefers, read by the `ux` step alone |
  | 12 | The `source` of an ingest | The name of a clone a person made |
  | 13 | `ingest-synthesis` | A step of the script |
  | 14 | The research lanes of a scan | `market` and `competitors` always; others by a stored source's name |
  | 15 | The discover thresholds, and three literal shapes with no schema file | Constants; the literals |
  | 16 | `--repo` in `setup`'s argument hint | Dropped |
  | 17 | The technical-writer writing documentation outside a story worktree | No: `author doc` takes a story id |
  | 18 | A research report that a new one replaces | Deleted only on the person's word |

- **What 3 and 9 change.** 3: a hotfix cycle works on `hotfix/<version>`, made at the release's tag. In
  `pr` mode the tool puts that branch on the remote itself: one plain push, never forced, that only
  creates the branch at the tag's commit and is not made when the branch is already there. Where the
  repository refuses the push, the tool answers as it did before: a person pushes the branch once, and
  the message gives the command. This is the one target branch the tool pushes; decision D38 stands for
  every other. 9: the wall row `other`, which is every agent type the plugin does not list (the
  platform's own agents, another plugin's, a person's), gains git's read commands. The row keeps its read
  denials, and `read-walls` blocks what it can read of a command (a walled path named in it). It does
  not read `git show <state branch>:<path>`, for this row as for every row that holds `git-read`: that
  is the rule's stated limit, and whether it is accepted is asked of you as finding RB-6 (this entry
  first said the read walls judge that form; they do not, and you were told on 2026-11-27).
- **Why.** 3: a hotfix is where a step by hand costs most; a push that only creates a branch at a
  released commit overwrites nothing; and who may create a branch is the repository's to enforce, as
  D38 and team use have it. 9: the main session may run every command and the row `other` may already
  write project files, so refusing `git status` and `git log` to the agents a person's session starts
  all day would only make ordinary work fail. 6: the release gate already reads a scan report without
  a model, which is where a critical vulnerability must stop a release; the sweep is upkeep, where the
  triage step and the person's decision are enough for 1.0. 17: a writer outside a story would be a
  second way for project files to change, past the story's gates, its review and its delivery.
- **The other answers.** A no to 3 keeps the person's push. A no to 9 leaves every agent the plugin
  does not list without git in a factory project. A yes to 6 is a new key and one more judge in the
  sweep. A yes to 17 widens the technical-writer's row of the wall table and takes the story id out of
  `author doc`. The capabilities the defaults leave out (5, 6, 11, 12, 14, 16, 17) are candidates for
  `rewrite/BACKLOG.md`, which holds only what you put there; 6 is there by this decision.

### D42

- **Question.** The lint check L-SIZE holds the shipped plugin under a total size: 3 MB (3,145,728 bytes), with
  256 KB a file. Decision D40, answer 21, kept that cap and had the unit that crossed it report. It was crossed
  in wave 2 of the widening, on 2026-11-29: the Python tool alone is 2.4 MB; with the forty-two closed levels
  that waited to land on 2026-12-01 the plugin is 5,056,289 bytes; and at about 64 KB a unit the finished
  plugin is estimated at 7 to 8 MB. Nothing built after the crossing could land. Three ways were put to you on
  2026-11-29 and again on 2026-12-01: (a) raise the total cap, to 10 MB as recommended; (b) keep 3 MB and cut
  what ships, for which no way within the design was seen (the tool compressed or stripped); (c) one cap per
  kind of file in place of one total.
- **Decided.** "we can raise the cap as much as we need for Item 27", on 2026-12-01. As built on that word: way
  (a). The total cap is 10 MB (10 x 1024 x 1024 bytes), one named constant in the lint's own file with the two
  spec sentences tied to it by a test (the round `fix-size-cap`, built and confirmed on 2026-11-29 and landed
  first); the cap of 256 KB a file stands. Should the finished plugin need more than 10 MB, the constant is
  raised again under this decision, and you are told the new figure when it is. Raised again on 2026-12-11: the
  constant was set to 12 MB (12 x 1024 x 1024 bytes) under this decision, when the plugin stood at 10,477,685
  bytes on the stack's top and the next sealed unit took it over 10 MB, and the owner was told the new figure
  (USER row 215 of the record).
- **What the answer changes.** (b) would have had the tool shipped compressed or stripped, a change of how the
  plugin runs. (c) would have replaced one total by a table of caps by kind of file.
- **Why.** The cap was set against what the old plugin had become, 102 MB of shipped files; 10 MB still stops
  that, and it holds the estimate with a quarter to spare.
