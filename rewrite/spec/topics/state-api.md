---
kind: topic
id: state-api
sources: [state.md#4, state.md#2.8, hooks.md#5]
---

# The state API

The functions the state design provides in `<plugin>/py/vsdd/state/` and the hook design imports
(need S7). The two designs build to one signature each, and each returns within one second except
`flush`: `detect`, `status`, `briefing`, `flush`, `digest`, `verdict`, `caller`, `lock_seen`,
`lock_release`, and the store functions below. The team sync adds three flat names
(package M1): `opening(root)`, the survey's opening-sync text; `remedy(result)`, what a person
does about a sync outcome; and `hold(root, wait)`, the clone's sync lock. The sync function itself
is `vsdd.state.sync.sync`, beside its module: the module is not named after a flat export. `status(root)` computes the status object
([[topic:status-report]]) and `briefing(root, session_id, source)` renders it ([[topic:briefing]]),
one from the other, both without a write or a subprocess.

Two of them resolve the shared names other files define: `vsdd.project.path_class(path)` resolves a
path to one of the seven product classes with the precedence of [[table:path-classes]]; the stores'
paths and caps are [[record:step]], [[record:evidence]], [[record:decision]] and the spike ledger,
and `vsdd.state.verdict(project, subject)` is computed from the stored passes of any run for the
unit, so a converged review still outlives the run that produced it; it always returns an object —
`failed` with `no_result` when no pass is stored, never None — and "no pass is stored" is tested as
`summary(project, subject)` being None.

`locks.lock_join(project, run, scopes)` takes every scope of `scopes` for a run that holds one
entry already (the hub-level run of D5), under the lock file's flock: each scope is free or its run
ended (taken), this run's (kept), or stale (taken over, its run ended); a live holder of another run
refuses, all judged before one write. At a hub a hub-level run's scopes are the hub's own and every
member's, so two members build at once and nothing runs beside a hub-level run; a member's run takes
that member's scope (`<name>:<branch>`), and a child's scope is always one its parent holds.

`store_step(project, result, agent_type, head, *, agent_id="", origin=None)` writes the step record, refusing `not_shipped_run` when the call's origin is a run no marker judged shipped (finding D36-10, OR-3; [[topic:script-origin-routes]]). It writes the step record at the path of [[record:step]]
with the calling agent's type and the worktree head, and refuses one over its cap. For a walled
finding the step record keeps its full form, and `vsdd checkpoint` writes it to the evaluation file
([[topic:walled-findings]]). `settle_decision(project, id, choice, values,
note, session_id)` writes the decision record and nothing else (and, for `spec-gap amend`, the
amendment request); it raises with a reason when the decision is not open, the id is ambiguous, the
choice is not one of its kind's, or the digest of what is being approved no longer matches.
`evidence(project, gate, subject)` returns the passing record by the per-gate rule of
[[record:evidence]] (for `red`, the latest passing or re-freeze record on any commit of the story
branch since its base), or nothing. `spike_entry(project, agent_id, worktree)` returns the newest ledger
entry of that agent, recorded or not; else the newest open one at the worktree, both paths resolved; else
nothing. An entry carries `opened`, `verdict`, `asker_type` and
`read_deny`. `spike_admit` and `asker_types` are functions of `vsdd.hooks.admissions`, not of the
state API: the first records who dispatched a runner, the second answers `vsdd spike open` with the
askers it may claim. There is no `spike_attach`. `story_kind(project, story)`
reads the story's `kind`, and `kind_has_red_gate(kind)` reads the story-kind table.
`spec_locked(project)` is true when the latest `spec` decision is approved and no live run record
holds an amendment; it takes no path, because the lock covers the whole specification set. A run holds
an amendment for this only while its lock entry, or its parent's, is not stale.
The main session's wall row is relaxed only by the governing project's
`[hooks] main_session_wall` configuration key, and the wall stands when no project governs the call,
when its configuration does not load, and when the read of the key fails. When the key reads `false`,
the wall table's `main` row — and only a row whose `relaxed_by` names that key — is served with
`holdout` dropped from its `read_deny` classes and `spec-product`, `spec-arch` and `spec-ux` added to
its `write` classes, and no other row changes. One reader outside a hook gives the row by the same
key: `spike open`'s asker deny (`vsdd.state.spikes._asker_deny`), which drops `holdout` from the main
row's `read_deny` classes while the key reads `false`. Inside the hook core, the walled-worktree read
(`hooks.model._HookProject._compute_walled_worktrees`) takes the same relaxed row through
`_relaxed_row` and `_wall_stands`.
`artifact_locked(project, path)` is true for an accepted decision record, a proven property and a done
story. `guidance_locked(project)` is true when `spec_locked(project)` is true and a cycle is open; it
governs `conventions.md` and `review-rules.md`. `unit_tree(project, workflow, subject)` returns the
root that a unit's finding paths are relative to. `caller(key)` reads the caller marker for a `vsdd`
call ([[record:caller-marker]], [[topic:caller-identity]]). `lock_seen` and `lock_release` serve the
hook runner's liveness duty ([[topic:run-lock]]). When `lock_release` cannot end a run in time it
keeps the entry and raises `StoreBusy` whose `released` attribute carries the entries it did release
and whose `kept` carries the ones it held back; these attribute names are the seam's contract, and
the session-end caller logs the `released` entries as `lock.released`
(finding step3-records-fix-3-C1-2). The story's wave is in
`cycles/<cycle>/units/plan.json`, and a wave's gate status is in its closure record,
`units/wave.<W-NN>.json`.

Used by [[rule:step-results]] (`store_step`, `unit_tree`), [[rule:decisions]] (`settle_decision`),
[[rule:tests-first]] (`evidence`, `story_kind`, `kind_has_red_gate`), [[rule:artifacts]]
(`spec_locked`, `artifact_locked`, `guidance_locked`) and [[rule:spike-bounds]] (`spike_entry`).
