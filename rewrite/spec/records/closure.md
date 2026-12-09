---
kind: record
id: closure
package: S2a
sources: [BLUEPRINT.md#4.7, state.md#2.8, state.md#2.5]
---

# Closure record

`cycles/<cycle>/units/<workflow>[.<subject>].json`, for example `spec.json`, `plan.json`, `wave.W-02.json`,
`story.S-7.03.json`, `verify.json`; and in `cycles/_standing/`, `ingest.json` or `import.json`, which hold
the baseline (see [[record:baseline]]). Tracked. One schema serves every unit; the fields are in
[[schema:closure-record]].

## Written by

`vsdd checkpoint`, `vsdd story deliver`, `vsdd plan schedule`, `vsdd gate plan --story` and
`vsdd story new-fix` (admission), `vsdd import` — and `vsdd survey`, which writes `delivery.branch`
and `delivery.base` through the worktree library (finding VSA-16). Every writer goes through one
write path, `closure_update`, which owns the read-modify-write under the file lock and the
validation; no command writes the record file itself.

## What a closure record holds

- The plan's closure record also holds `waves`, the map from wave to stories that `vsdd plan schedule`
  computed.
  A wave the map holds with no story is the footprint of a move, not staleness: the plan gate compares
  the stored map with the fresh layering after dropping the empty waves of both ([[command:gate-plan]]).
- A wave's record holds its gate rounds, `stages.gate-r<k>`, each with its stories (ids), its failed
  checks, `needs` and the cut findings of a failed round. In a hub there is one wave closure record per
  repository with stories in the wave, under the subject `W-NN.<repo>` (D4, typed once in the hub's
  subject grammar, `unit_subject`; a member's standing `ingest` closure — the member's baseline —
  carries the member's name as its subject), and the wave is closed when every member with a story in
  the wave has its part closed.
- `verify.json` holds the checks per round and the properties proven.
- `release.json` holds under `release` what `vsdd release` did, and at its top level `version` and
  `tag`, written by the command's last part alone: on them the `release` checkpoint closes the cycle.
  At a hub the keys under `release` are a member's, under `release.repos.<name>`, and the top level
  is written once, after the last member: [[command:release]], 'At a hub'.
- A story's record carries the stuck count while the story is in flight on a team
  ([[topic:team-records]]): `stuck`, `{count, run, stages, settled}` — the runs without a stage entry
  and without a settled decision of the unit, stored by the checkpoint, added to for a new run and
  set to one on progress or on a settlement, so no time is compared and the count travels with the
  unit (D33-15). `stages` and `settled` are progress marks, not counts: digests of the closure's
  `(stage, state, sha)` entries and of the settled decision ids of the unit, so a stage re-stored at
  a new sha is the progress it is (WR-team-handoff-4). Optional in [[schema:closure-record]].
- A story's record, a wave's record and `verify.json` also hold `flaky`, the identities of inherited tests a
  gate recorded as flaky; the command that writes the record copies them from the gate's evidence, which is
  not kept. A story's `admitted_by` says how it became ready: `plan`, or the run that admitted it through
  `vsdd gate plan --story` or `vsdd story new-fix`.
- The stage entries are in the order the stages finished, which is what lets `revise` clear "from the review
  stage onward" without a list of stages. An amendment's settle (settle._clear_amendment) rewrites a feature
  closure's entry of a stage it reopens to state `reopened`, keeping its `at`. Such an entry is no stage done
  for the survey, the checkpoint or the stuck rule's progress, and its `at` still counts in the runless walk.
  The next checkpoint that measures the stage done writes it anew.
- A delivered story's record holds, before `review` and `deliver`, a `tests` entry and an `implement`
  entry (decision D35): `tests` at the commit of the red or re-freeze record, and `implement` at the commit
  of the green record, that the evidence lookup gives for the delivered head
  ([[topic:evidence-lookup]]). The checkpoint that closes the story writes them from the evidence it then
  drops ([[command:checkpoint]]). A kind with no red gate has no `tests` entry ([[table:story-kinds]]).
  Where the clone that closes the story holds no such record, an entry an earlier checkpoint stored stays
  and none is invented. The two are commit ids the record attests to: after a squash merge in local mode
  the story branch is deleted, so they need not be reachable. A project that wants the commits kept sets
  `delivery.merge_strategy = "merge"`.
- A story's record carries `closed` when it is closed: the ISO stamp of the checkpoint that closed it, like
  every stamp in the record family — not a boolean. (The cycle record's `closed` is the cycle's close
  date, written by the release checkpoint.)
- The `verdict` in the closure record is the convergence verdict as `vsdd.state.verdicts.summary` computes
  it: perimeter, head, patch_id, passes, rounds_used, outcome, and the counts of advisory, dismissed and
  waived findings. See [[topic:verdicts]].
- The closures of the spec, the ingest, the plan and the feature units store `verdict` too: the closure form
  of `verdicts.summary` read at the subject the run's records carry, when the checkpoint closed the unit and a
  counted pass stands — a story's closure stored it before. A reference ingest, a feature on a fast route and
  a close that holds store none. Until fix-spec-close-packet-C1-3 is repaired the stored form counts no waiver
  the person gave on `finding.<workflow>`.

## Cap and lifetime

Cap 16,000 bytes. Kept permanently.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. A story's record gains `delivery.pushed` (the head the holder last pushed,
or last brought in and checked), `delivery.merged_by`, `delivery.landed` and `delivery.hand_commits`;
where a run id is stored, the clone's id is stored beside it ([[topic:team-records]],
[[table:team-delivery-checks]]). The red record a hand-off needs is not kept in this record, whose cap
it could pass: it has a tracked copy of its own ([[record:evidence]]). The schema stays open.
