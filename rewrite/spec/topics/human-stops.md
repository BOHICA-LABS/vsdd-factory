---
kind: topic
id: human-stops
sources: [pipeline.md#2.6, BLUEPRINT.md#4.11]
---

# Human stops

Decisions as a person meets them: the three routine stops, the exceptional ones, queuing, and how
work is reopened. The nine decision kinds, their grammar and their statuses are one table,
[[table:decision-kinds]]; this topic is how a person encounters them. Each kind's choices are held
once, in that table, the one line of what a choice does to the run living beside its verb in
`py/vsdd/state/decisions.py`; where the wording here differs from the table's, the table's is the one.

A human stop exists only where a person must decide. It is always a workflow boundary: the workflow's
checkpoint opens a decision, returns, and nothing waits inside a running script. The decision kinds
and choices are defined by the pipeline design ([[topic:decisions]] carries the store; the statuses
and records are [[record:decision]]).

## Routine stops, three per product cycle

- `brief` — what to build, for whom, and whether it is worth the money. Opened by the brief skill, or
  by `discover` in `assess` mode; either way the checkpoint that opens the decision also opens the
  cycle. Choices: `approve` → `spec`; `revise -- <guidance>` → the brief is reworked; `drop`.
- `spec` — the specification is the contract for what the product will do. Accepting it, choosing
  between design variants, and deciding whether to split into repositories are product and
  organisation decisions. Opened by `spec`; `feature` on the standard route or as an amendment;
  `multi` for a project-level specification. For an empty repository the packet also shows the
  toolchain lines (`[commands]`, `[paths]`) that approval will write into `factory.toml`; a toolchain
  file the apply would refuse is named by its refusal, with the file, and one whose keys are all set
  says so — the 'no line planned' line never stands for either (ORCH-358). The packet of a
  feature cycle's `spec` decision names the cycle's stored change analysis: the route it derived, the
  specification files it names — the first eight and the count of the rest — and a why line spelled from
  the keys the store keeps (the intent, the severity when the analysis holds one, the files estimate, the
  critical modules), never a free-text `why` the store refuses; a cycle
  that stores no analysis says so. Choices:
  `approve [variant=<id>] [topology=single or split]` → the specification set is locked, next is
  `plan`; `revise [stage=<name>] -- <guidance>` → `spec` or `feature` runs again from that stage (by
  default from the review stage) with the guidance; `drop`.
- `release` — shipping to users. The person accepts the residual risk shown in the convergence
  report: waivers, dismissed findings, advisory counts, scenario scores. Opened by `verify`.
  Choices: `approve` → `release`; `hold -- <guidance>` → `verify` runs again with the guidance.

The grammar is `<id> <choice> [key=value ...] [-- note]` for every choice in this section. Values are
named, a key may repeat, and free text follows `--`. There are no positional values and no quoted
strings.

## Conditional stops, present only when configured or when the situation arises

- `ideas` — which opportunities to pursue is strategy. Raised at the end of `discover` in `scan`
  mode. One command settles the list: `select pursue=<ids> research=<ids> defer=<ids> reject=<ids>`.
  Rejected and deferred ideas are remembered so they are not proposed again.
- `merge` — a story touched a protected path (by default `.github/**`, `.env*`, `CODEOWNERS` and the
  files `[release]` names); it adds a dependency or upgrades one beyond what
  `specs/architecture/dependencies.toml` and earlier approved `merge` decisions list; or project
  configuration sets `delivery.merge = "human"`. The packet carries the pull request link. In
  `maintain`, dependency changes are batched into one decision per run. `approve`: the next
  `vsdd story deliver` for that story performs the governed merge, and a dependency the decision
  names is recorded in the decision record as approved, so the next story that uses it does not ask
  again. `reject`: the next survey closes the pull request and the story is descoped; with team
  use on, a story another clone holds is kept with the claim's own refusal and its pull request
  is not touched ([[topic:team-claims]]).
- `plan` — authorising the spend. Opened when project configuration sets `stops.plan = "always"`, or
  the plan's estimate exceeds `stops.plan_ceiling_agents` (default 600).
- `spec` (the recovered baseline) — whether the recovered contracts, architecture and toolchain
  describe the system well enough to build on. Raised at the end of `ingest` with `as: project`.
  Approval locks them as the specification and, where `[commands]` or `[paths]` are unset, writes the
  recovered toolchain into `factory.toml`. It is one decision, once per ingested project. Where a
  `[commands]` key is unset and the recovered toolchain holds its line, the packet prints the
  `vsdd config set` command for it above the choices, under "Set these before you approve: the
  baseline is taken again at the next survey of a cycle.", and closes with "After approve: start work
  with /vsdd-factory:feature <what you want>.".

## Exceptional stops

These are queued, not blocking: the blocked unit waits, and the route continues with every other unit
that does not depend on it. The one exception is a wave whose own gate waits on a decision, which
holds the waves after it ([[workflow:wave]]).

- `finding` — a review loop reached its cap with an upheld blocking finding or an uncovered item, or
  a critical or security finding that an agent may not dismiss. Choices: `waive key=<key> [key=<key>
  ...] -- <reason>` (risk acceptance), `waive-coverage item=<item> [item=<item> ...] -- <reason>`,
  `direct -- <guidance>` (exactly one more round with the guidance), `descope`. The packet's evidence
  carries each finding's title after its key and place — a walled finding key and severity only — and
  names `vsdd review show <unit>`, which reads a finding whole (ORCH-560).
- `spec-gap` — a reviewer showed that the approved specification is silent or wrong on a point the
  story depends on. Choices: `amend` (the gap joins the amendment run, [[topic:amendments]]),
  `not-a-gap -- <reason>`, `descope`. The reason typed for `not-a-gap` is the next run's guidance,
  once, as a `retry`'s note is.
- `blocked` — a unit cannot continue. The reason is in the record, the packet and the briefing line:
  `reviewer` (a reviewer returned blocked, for example because it declined the material or an input
  was missing; opened the first time it happens); `spike_limit` (a step still needs an experiment
  after the spike limits, [[topic:spikes]]); `environment` (a credential, access right or tool is
  missing and cannot be supplied by an agent); `stuck` (a story's delivery was refused with no commit
  above its base, which opens it at once with the true words, or the unit failed in two runs for no reason a
  person was asked about, or a story's step stopped at the red gate with no honest red, as where the
  behaviour stands already). The packet holds the blocked step's name and method, the kind and the whole
  reason the step gave; a blocked step of a walled review loop (the scenario review) prints, in the
  reason's place, the line "details are inside the holdout wall" ([[topic:walled-findings]]), and every
  packet row another unit wires to the packet table is still asked after those lines, once each; a
  close's packet asks the rows of the sections its frame does not declare too, in
  the nine sections' order, before the review section where the frame declares one. The packet holds no
  choice command without its line of what it does to the run: `retry`
  runs the blocked step once more with your note as guidance and keeps every stage that is done (the
  note is the next run's `config.guidance`, and for a story the story unit's `guidance`, which the story
  script hands every builder and reviewer of the run as the person's direction — never beside a
  `finding` decision, whose pair the script reads as a direct); `direct -- <guidance>` runs the unit once more with
  your note in every task of the run that follows; `descope` takes the unit out of the cycle. On the feature
  frame's `blocked.feature` decision of a fast route (trivial, bugfix, hotfix), or of a cycle whose
  route was never written, `descope` takes the cycle's undelivered stories out by the story rule at
  the next feature survey; a story already merged goes on to its release, and a cycle whose every
  story is descoped and none merged closes with no release ([[command:cycle-close]]). For
  `spike_limit` also `open-spike name=<name>` (a named, human-led spike, [[topic:named-spikes]]). For
  an optional environment check also `skip` — it leaves the blocked step out and goes on — listed only
  where a step is so marked; `skip` on a step that is not is refused with the packet's own words. A
  `stuck` unit's packet names the loop that is at its cap with its counts as the store holds them and
  the open findings of the last review pass, the first eight and the count of the rest, and its
  `retry` runs the frame's next step once more — there is no blocked step (ORCH-390), but for the
  red-gate stop below the packet holds the blocked step's reason and question. The packet ends with
  the who-settles sentence ([[topic:decisions]]).

The four reasons are one decision kind, because their choices are the same; the identifier is
`blocked.<subject>`.

Which decision a blocked step becomes: the checkpoint maps the stored result, not the script. A
review loop that ended at its cap opens `finding`. A review loop whose verdict reason is
`reviewer_blocked`, or a step blocked with kind `reviewer_blocked`, opens `blocked` with the reason
`reviewer` at once, the first time. A step blocked with kind `spec_gap` opens `spec-gap`;
`spike_limit` opens `blocked` with the reason `spike_limit`; `environment` opens `blocked` with the
reason `environment`. A step blocked with kind `gate`, `conflict` or `other`, and a unit that
`failed`, open nothing the first time: the next run retries, and the second failure opens `blocked`
with the reason `stuck`. The delivery's refusal is such a stop a retry does not cure while the
branch holds no commit above its base: the checkpoint opens `blocked.<story>` at once, in the
local and in the pull-request mode; a branch whose commits merge to nothing opens it at once
under the local squash delivery alone. One such stop is not retried: a story's step blocked with kind `conflict`
whose final record holds a failed `red` gate entry with `no red test` or a line that begins
`red by removal`, and whose last `red` gate entry is a failed one — a record whose last `red` entry
passed holds an honest red, and opens nothing; the next run retries — opens `blocked` with the
reason `stuck` at once, the first time, and the packet holds the step's own reason and its question,
since a second run of the same step finds no honest red there. Its packet says in plain words what
the gate measured on the record's last `red` entry alone — that every new test of the step passed on
the story's base, or what the gate found where the step took out what the story's base holds, with
the red count beside it: a test that is red only because lines of the base were taken out is no
honest red — that `retry` and `direct` end at the same stop while that behaviour stands where every
new test passed, and what `descope` leaves (the worktree is removed — save where the step left a
file uncommitted in it: there the removal is not forced, and the worktree and the file stay; the
tests the step wrote are merged nowhere, and what was committed stays on the story's branch); the
red gate's removal lines stand in the packet whole, so a delivery the gate names is named there: the
last measure's whole, an earlier measure's while the packet's budget bears them, the rest counted —
counted by the one line while the budget bears it too: where not even that line fits, the earlier
measures' lines stand in the step record alone. On
a fast route's feature frame the same stop of a child story opens
`blocked.<frame>` at once; as a 1.0 limit, that frame's packet holds the blocked step's name, method
and whole reason only — not the step's question and not the plain words of this paragraph, which are
the story decision's (the frames' packet builder is held to what it prints today). Kind
`agent_budget` is not a decision; the run returns `partial`.

## How a decision is recorded, and why an agent cannot forge one

- A decision is opened only by `vsdd checkpoint`, which is code. For the brief, the interactive brief
  skill runs `vsdd checkpoint brief` when the person says the draft is ready. The packet is a file a
  person can read: what is being decided, the evidence, the choices, and the recommendation where
  there is one. Every packet ends with "A person settles this: type `/vsdd-factory:decide <id>
  <choice>` in the session, or run `vsdd decide <id> <choice>` in a terminal." — the same sentence the
  survey's refusal for a waiting decision ends with.
- A decision is settled only by a person. They type
  `/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]`, which is the person-only `decide`
  skill ([[skill:decide]]). The hook runner sees the typed command on the prompt-expansion event and
  writes the decision record itself, before any model reads the message. A person can also run
  `vsdd decide` in their own terminal, through the shim that `setup` installs. Every agent is blocked
  from that command and from writing the decision store.
- An approval is bound to a digest of what was approved: the specification file set for `spec`, the
  commit for `release`. The brief, which has its own decision, and the two guidance files,
  `conventions.md` and `review-rules.md`, which have their own lock, are outside that set. Approval
  changes no file, so the digest is over the files exactly as they are. If the content changes
  afterwards the decision reads as `stale` and the stop returns. In a session, settling writes the
  decision record and nothing else; the next survey commits it.
- The approved specification set is locked as a whole: while the latest `spec` decision is approved
  and no live run holds an amendment, no file in the specification classes can be written, whether or
  not it carries a status. It changes only inside a `feature` or `spec` run that holds an amendment,
  and that run ends at decision `spec` again, whose packet lists each changed file. An accepted
  decision record stays frozen even under an amendment. Specification gaps found during a wave are
  batched: the stories wait, the wave finishes, and one amendment run covers them all, inside the
  open cycle ([[topic:amendments]]).
- When a decision opens, the tool notifies through the channel in project configuration, and the
  session briefing lists open decisions.

Reopening work is explicit. `revise` and `hold` mark stages as not done in the unit's closure record,
from the stage named by `stage=` or, by default, from the review stage, whose fix loop then works on
the guidance ([[topic:resume]]).

A second cycle beside the main one is [[topic:hotfix-cycle]].

## Feature flags (decision D31; built when the build widens)

No decision kind is added, and no story stops because of a flag. `spec` carries the choice of the
product's flag system, and approving a specification that proposes one needs the value `flags`
([[topic:flag-system-choice]]). Where the project's setting says a person confirms the removal of a
flag, `merge` carries that question once for each flag, before the removal is built
([[topic:flag-lifecycle]]).

## Team use (decision D33; built when the build widens)

No decision kind is added and no stop. A decision opened on one clone is settled by any person on any
clone, the first settlement pushed stands, and the record names the person and the clone
([[topic:team-records]]). A commit made by hand reaches a person through two existing kinds: `finding`,
when its review item is still open at the cap, and `spec-gap`, when the specification has fallen behind
it ([[topic:team-delivery]]).
