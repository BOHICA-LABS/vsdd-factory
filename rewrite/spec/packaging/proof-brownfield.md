---
kind: packaging
id: proof-brownfield
package: E4
sources: [packaging.md#layer-4-end-to-end-headless, BLUEPRINT.md#9.6, BLUEPRINT.md#5.5, BLUEPRINT.md#3.4]
---

# The brownfield proof (E4)

**Four runs** (on the sample project and its fixture overlays, [[packaging:sample-project]]), each
started as `tests/e2e/proofs/run.py <name>`: `brown-ingest`, `brown-bare`, `brown-import` and
`brown-hub`:

1. `brown-ingest`: `tally` with its tests and one known lint failure and no factory state: `setup`, `ingest`, approval of the
   recovered baseline, a standard-route feature through to release, then a bug fix. Its lint failure is
   reported as SARIF: a part measured only as a failed exit status cannot fail a later gate
   ([[record:baseline]]). After the baseline is approved a person pushes one commit made by hand, whose
   lint failure is new and whose content is nothing a contract would have to cover: the wave gate of
   the feature fails on it and passes once it is fixed. A limit today: the judge's check reads the
   wave's gates alone, so a leg in which the story's own green gate meets the failure first and its
   builder cures it there answers not ok on this check (ORCH-1460, open; its cure comes with ORCH-1620
   in a round of its own).
2. `brown-bare`: the same package with no tests and no CI, where a person types the test command, its report and the
   tests glob before the first run, as in `brown-ingest`: the first run schedules the harness and CI chore stories.
   The recipe plants two defects in two functions of two modules: `spread()` answers an empty input with the
   builtin's message, and `label()` leaves a zero value out. The first bug fix is asked for the first, the second for
   the second, and they are apart so that no fix of the first can meet the second request before it is typed. The
   second cycle schedules no CI story (P3REQ-03).
3. `brown-import`: an import fixture cut from `vantage` or `opnrynkr`: `vsdd import`; an imported
   project's `[commands]` are empty, so after the import the person sets the test command and its
   report, as run 2 types them; then one feature. Its two delivered contracts are brought level with
   the sample's code by hand, so this run does not meet the seam where a review sharpens a delivered
   contract, and does not show that seam cured.
4. `brown-hub`: a two-repository hub with a change that crosses both. Both repositories exist
   beforehand; one `ingest` run measures a baseline for each (P3REQ-05). Its members deliver locally:
   the pull request double serves one repository, so this run shows the hub's gates and scripts, not a
   member's pull requests. A passed `brown-hub` says that the released `api` holds the median in its
   summary; it says nothing of the report: the script names the api half's effect alone (a limit of 1.0).

**Asserts:**

- the inherited lint failure does not fail any gate, and a new one does; `verify` runs in delta scope;
- plan coverage asks for no story for an untouched recovered contract;
- a fast-route story is admitted and delivered;
- after the import the route is `feature` with the request the importer queued for an epic in flight (steady state
  if it queued none);
- the cross-repository change yields one story per repository and the wave closes when both repositories' parts
  close.

The assertions are code: `tests/e2e/proofs/brown_checks.py`. The check `record` also holds the script the record
names against the tree's own script of that proof and a table of digests in the judge's file, so a leg played from
another script, or from the tree's script with a row changed, is no proof. The judge reads, for each request a
script types or queues, the fact its script names in the tree that request's cycle released; a passed effect check
says that the one fact the script names stands in the released tree — a stub that defines the name meets the ingest
run's feature effect, and what the feature does is judged by the leg's own tests and its holdout (a limit of 1.0).
The judge reads the released tree as the tag's own objects hold it and follows no replacement ref.
The reader runs the call in a child process of a bounded wait whose streams go to the null device: a process the
project starts in a session of its own is not ended by the judge and is not waited for. The effect's call runs the
released tree's own code; a tree whose code writes the answer itself, in the child or from a process it starts, is
read as it writes. One sparing the hooks check allows, the greenfield judge's own and read from its one home: a `rule.timeout` whose
cause is `load` is a deadline the product itself marks as the machine's; it is named in the check's line, and fails
`hooks_healthy` only above two in a leg ([[packaging:proof-greenfield]]).
Its report carries the key `not_shown`, read from the
run's project through its configuration: the empty list when the configuration holds a `[commands] run`, one
sentence when the configuration does not read — whatever the way it fails to read — and otherwise the two sentences
proof-green's report carries — no demo evidence: the product has nothing to start, and no holdout evaluation at a
wave's gate or at verify: a product with nothing to start has no evaluated hidden scenario in 1.0.

These are the routes [[topic:brownfield]] states for existing code and finished builds — a codebase the factory did
not build, a project whose first build is finished, a project on the old plugin, a codebase with no tests or CI, and
several repositories. Inherited debt does not block new work: on a project with a baseline the measured gates
compare against it; a test that already failed, a lint or scanner finding that already existed, and a module the
cycle did not touch do not fail a gate; anything new does. Plan coverage and traceability apply to the contracts a
cycle added or changed, not to every recovered contract. Package E4 proves these routes end to end before cutover
([[packaging:build-plan]]).

The user asked whether the factory covers adding features to an existing project and to a project whose first build
is finished. E3's last step and E4 are the proof that it does, and they are why the cutover of the eight real
projects, which are all brownfield, is not gated on a greenfield run alone ([[packaging:proof-greenfield]],
[[packaging:cutover-projects]]).

Delivered by package E4, which depends on E3, W9, W12 and S5 ([[package:E4]]). What cutover waits for
is in [[packaging:cutover-steps]].

Decision D33, built when the build widens: a repository with a remote also receives commits made by
hand. That case is proved in [[packaging:proof-team]], in its scenarios of commits made by hand, and
of the four runs above only run 1 holds such a commit, the one that brings its new lint failure, which
the gates list.
