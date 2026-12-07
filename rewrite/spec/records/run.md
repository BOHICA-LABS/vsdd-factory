---
kind: record
id: run
package: S2a
sources: [BLUEPRINT.md#4.7, state.md#2.8]
---

# Run record

`local/runs/<run-id>/run.json`. Not tracked. Fields in [[schema:run-record]]: the id itself (the directory
name, `r-<YYYYMMDD>-<HHMM>-<2 of [0-9a-z]>`), workflow, subject, repository,
cycle, session, start, agent count, parent run, the stories admitted to it, the request or question it was
given, whether it holds an amendment, and `ended`, which is empty while the run is live
([[topic:run-lock]]). Readers that order runs order them by `start`; the order of two runs whose
`start` is equal — one whole-second stamp sees both — is not defined (ORCH-993).

A run the session was cleared out of carries `ended_by: "clear"` with its `ended`, and both refusals that name
the run say so and point at `vsdd status` for the command that starts the work again (D10, PR7-3). The
checkpoint's `push_record` row stores the state push the checkpoint made as `push: {state, error}` — the
briefing's push source (findings WR-records-locks-6, -7 and -C2-1: one fault handler). Written by `vsdd survey`, which records
each story unit it returns in the run record's `stories`
(finding P3BLD-23); the parent frames' surveys record the stories their `admit_units` admitted in
the run record's `stories` the same way (P3OPS-07); the admission commands (`vsdd gate plan --story`, `vsdd story new-fix`) record
admitted stories in it. For `spike` the survey stores the question in the run record and takes no lock;
`vsdd feature route` marks the amendment flag in the run record.

## Child runs

A child run is a run whose `parent` names the run that holds the scope's lock entry. It takes no lock entry
of its own (decision D39 item 3): it is live while its parent's entry stands, and it ends when the entry is
released or taken over — a release or takeover ends each live child before the run itself, and a call
whose `--run` names a live child belongs to the parent's entry, refreshing its `seen`. Nothing shipped
calls one in 1.0 (child stories share the parent's run id); the store builds it for the workflows that
will.

Cap 2,000 bytes. Kept 30 days, or until the cycle closes.

## Team use (decision D33; built when the build widens)

A run record never leaves its clone, and a run does not move between machines
([[topic:team-records]]). With a clone record the id carries the clone id's first eight characters
(`r-<date>-<minute>-<clone>-<2 of [0-9a-z]>`), so two clones cannot mint one id in one minute and
tracked state names a run together with the clone. The survey stores, as `rounds_given`, the
`rounds_used` figure it handed the script for each story, one map entry per story id; the verdict's
replay reads it (S4R-verdicts-15). A record the figure pushes past the record's 2,000-byte cap is
refused whole and nothing is written: the survey's rounds row names the fault on the context and in
the result's `config.notes`, and the replay falls back to rule 9's count for that run — the figure
of a capped record is lost, not truncated. `rounds_given` is optional in [[schema:run-record]].
