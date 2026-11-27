# Wave 3, group "gates": seam review of the plans

Units: `gate-release` (G6b), `gate-sweep` (G7), `delivery-governed` (G4b), `team-harness` (M5).
Plans read in full: `gate-release.md`, `gate-sweep.md`, `delivery-governed.md`, `team-harness.md`.
Read with them: `../SHARED-FILES.md`, `../ORDER.md` sections 4 and 6, `ORDER.md` of this wave (the
group's row), and, where a seam was in doubt, the plans of the other groups this group meets
(`survey-build.md`, `team-sync.md`, `story-rest.md`, `origin-verdict.md`, `flags-story.md`), the
wave 2 promises (`../wave-2/{gate-wave,wave-checks,baseline,gate-plan,verdicts-rest,delivery-pr,
schemas,config-set}.md`, `../wave-2/ORDER.md` 6 and 9), `../wave-1/ci.md`, `../ORCHESTRATION.md` 3,
the spec files the plans cite (`SP/workflows/{verify,maintain}.md`, `SP/commands/gate-release.md`,
`SP/schemas/sweep-data.schema.json`), and the code at trunk `8e1bbf81` (`S/{gate_evidence,store,
runs,worktrees,decisions,cycles,registers}.py`, `G/{jobs,gatelib}.py`, `D/{deliver,checks}.py`,
`H/caller.py`, `R/step_results.py`, `V/policy/{walls,artifacts}.toml`, `V/config.py`,
`next/pyproject.toml`, the shipped schemas). `paths.txt` of this wave does not exist yet.

Paths are abbreviated as in `../ORDER.md`. Findings are ordered by severity.

## Verdict

Not ready to cut. Two blockers: the release perimeter's verdict has no source (`gate-release`
builds no `review_rounds`, which `verdicts-rest` and `survey-build` both read), and the `merge`
decision `survey-build` opens carries no digest, so an approval never answers the bound needs
`delivery-governed` measures. Eleven majors, most of them seams with the State group
(`survey-build`, `team-sync`) that no plan of either group owns. Within this group the four units
write disjoint files (the corpus `TH/cases/ordinary-commands.toml` is additive); the one order
inside the group is `gate-release` before `gate-sweep` for the `bench` row (WG3-gates-7).

## Blockers

### WG3-gates-1. `gate-release` provides no `review_rounds`, which two units read (blocker)

Plans: `gate-release`, `survey-build`, `delivery-governed`; promise of `verdicts-rest` (wave 2).

`../wave-2/verdicts-rest.md` 3.3 ships `ROUND_SOURCES = {"wave": ("vsdd.gates.gate_wave",
"review_rounds"), "release": ("vsdd.gates.gate_release", "review_rounds")}` and its line 30 names
`gate-release` (3) as the source of the measured rounds of the `release` perimeter; rule R7 takes
"pass k of a run ... the round with that `run` and `round` k; none: not `ok`". The round shape is
P7's: `{run, round (from 1, per run), sha, passed, findings, needs: {security, ui}, batches: int,
holdout: {seed, contracts}}`. `survey-build` 4 also calls `gate_release.review_rounds(project, "")`,
each round with P7's keys and `proven: list[str]`, and closes `verify` on "a counted verdict at the
commit of `ref`". `delivery-governed` D9 takes the `--verify` fix stories from
`rebuilt(...)["verdict"]["blocking"]` of the same perimeter.

`gate-release` builds none of it: its record is one per commit, merged check by check, with no
run, no round number, no `needs`, no holdout batches or seed; its one reader is
`standing(project, cycle, *, head="")`, which no wave 3 plan calls (survey-build reads
`review_rounds`, not `standing`). Nobody computes the holdout batches and seed of the verify
`scenarios` step (`holdout-r<k>-b<i>`), which gate-wave computes for a wave. Built as planned:
the release perimeter never has a counted pass, so `verify` never converges, `story new-fix
--verify` refuses on `problems`, and the verify checkpoint never opens `release`. The subject is
also unsettled: survey-build passes `""`, gate-release keys everything by the cycle id.

Resolution: `gate-release` adds `review_rounds(project, subject) -> list[dict]` in P7's shape plus
`proven`. A round is one head measured by one run, as gate-wave 3.5 defines it: the worker writes
an entry per (run, head) after the measured call (for example `stages["gate-r<k>"]` of the cycle's
`verify` closure, one `closure_update`, the way gate-wave writes the wave closure), with `passed` =
`standing(...)["complete"]` at that head, `findings` the failed round's first 8, `needs` by
gate-wave 3.2's rule over the cycle's delivered stories, `batches` and `holdout` from gate-wave's
rotation (`gate_wave.sample`, read, never retyped) over the cycle's must-pass scenarios, and
`proven` D12's set when `formal` stands. The close fixes the subject (`""` means the run's cycle,
or every caller passes the cycle id) in this wave's `ORDER.md`. Because `verdicts-rest` is
already built, `gate-release` writes the seam test itself through the real `verdicts.verdict(...,
workflow="verify")`; `survey-build` keeps `X/test_gate_release__survey_build.py`.

### WG3-gates-2. The `merge` decision is opened without the patch id it must be bound to (blocker)

Plans: `delivery-governed`, `survey-build` (State group).

`delivery-governed` D1, D2 and N7: a bound need (`configured`, `protected_path`, an unlistable
dependency change) is answered only by `merge.<story>` stored `approved` whose `digest` equals the
story's patch id now; "an empty patch id answers nothing". It records `delivery.patch_id` and asks
the checkpoint to call `decision_open(..., digest=delivery.patch_id, dependencies=...)`.
`survey-build` 3.2 writes `merge.<s>` with "`pr`, `needs_person`, `detail`, `dependencies`" and its
section 4 lists what it reads of the closure as "`awaiting_merge` with `pr`, `needs_person`,
`detail`, `dependencies`, `at`": no `patch_id`, no `digest`. `FR.packet.open_unit_decision` has
`digest=""` (survey-plan 3.5); survey-build adds only `dependencies=()` and `ref=""`.

Built as planned: every approval is stored with `digest` `""`, delivery reads "approved for another
patch", waits again with a new `at`, and the checkpoint opens `merge.<s>` again: a story with a
protected path or `merge = "human"` never merges.

Resolution: survey-build's checkpoint passes `digest=delivery.patch_id` (and reads `patch_id` among
the closure keys of section 4); its test `mg::merge` asserts the digest; the cross test
`X/test_survey_build__delivery_governed.py` (delivery-governed's) runs approve-then-merge through
both units. The close writes the decision's exact call in this wave's `ORDER.md` section 6.

## Majors

### WG3-gates-3. Two implementations of closing a descoped story's pull request (major)

Plans: `delivery-governed`, `survey-build`.

`delivery-governed` 3.3 provides `governed.close_pull(root, cycle, story) -> {ok, state, pr, error}`
"to survey-build, for descoping", with 5.3's proofs (no `merged_sha`; a decision `<kind>.<story>`
stored `rejected`; the pull open; its head the story branch; its base `delivery.branch`; its body
holding the trailer). `survey-build` 5.2 and 5.3 close the pull itself ("Descope: 1 the pull
closed"), with its own, shorter proofs (no base test, no `merged_sha` test), calling
`host.{find, close}` of `delivery-pr` directly; it does not list `close_pull` among its needs. Two
homes for one destructive action, with proofs that differ.

Resolution: survey-build's descope calls `governed.close_pull` (a promise inside the wave, cross
test `X/test_delivery_governed__survey_build.py`, which survey-build already writes) and drops its
own proofs; `mg::proofs` keeps the "nothing touched" assertions through the call.

### WG3-gates-4. `runs.run_set(cycle=)` is needed and nobody builds it (major)

Plans: `delivery-governed` (N8), `survey-build`.

`delivery-governed` D10 opens a maintenance cycle from `story new-fix --maintain` and must move the
run into it with `runs.run_set(project, run, *, cycle=<id>)`; it returns this need to
`survey-build`. `run_set` at the base takes `agents`, `amendment`, `request` only, `S/runs.py` is
not among `survey-build`'s files ("Not touched: every other module of `S/`"), and survey-build's
`maintain` frame picks "an open `maintenance` cycle, else standing" and opens none. So in wave 3
no maintenance cycle is ever opened, and `new-fix --maintain` refuses `the cycle of run <id> cannot
be set` on every run that has fixes: maintain delivers nothing.

Resolution: `delivery-governed` takes a named hunk in `S/runs.py`: `run_set` gains `cycle: str |
None = None` (today's behaviour by default, allowed by `../SHARED-FILES.md`'s story-path row), with
its test; the close lists it in `paths.txt`. Survey-build's maintain checkpoint then reads the
run's cycle, not the one it picked at the survey (say so in its 3.2).

### WG3-gates-5. Nobody publishes `hotfix/<version>` in `pr` mode (major)

Plans: `delivery-governed`, `survey-build`.

`survey-build` 1.3 hands "publishing `hotfix/<v>`" to `delivery-governed`; its `WT.target_of` makes
the branch locally at the tag. `delivery-governed` D7 refuses a `hotfix/` target the remote lacks
(G-T: "a person pushes it once") because the tool pushes no target branch (D38, T-NEVER), and asks
the user (its open question 1). Each plan believes the other owns the push.

Resolution: the close records one owner. Default, matching D38: nobody; survey-build's `hf::open`
packet or route line names G-T's remedy at the opening, so the person pushes before the first
delivery, and survey-build's 1.3 row is rewritten. A "yes" to open question 1 puts the push in
`governed.remote_target` and changes D38.

### WG3-gates-6. The release gate measures the integration head in a hotfix cycle (major)

Plans: `gate-release`, `survey-build`.

`gate-release` 3.1 (4) and D1 take `H` from `worktrees.target_head` (`[branches].integration`, or
its remote head). In a hotfix cycle, `survey-build` 3.5 delivers to `hotfix/<v>` through the new
`WT.target_of(root, config, cycle)` (and changes `admission.admit` to it). `gate-release` routes
`hotfix` explicitly (`ROUTES["hotfix"]`), so it is a real case: it measures `develop`, whose head is
no descendant of the hotfix stories' base, and refuses (5.1 c), or measures the wrong code.

Resolution: `gate-release` (and `standing`) take the target from `WT.target_of(root, config,
cycle_read(root, C))`: a same-wave promise of `survey-build` 3.5, imported inside the function that
calls it, with the cross test `X/test_survey_build__gate_release.py` written by gate-release. Add
it to this wave's `ORDER.md` section 6.

### WG3-gates-7. `commands.bench`: one key, two grammars (major)

Plans: `gate-release`, `gate-sweep`.

`gate-release` D13 and GR-3 make `commands.bench` "must name `{report}`" and write a JSON array, and
it fails `perf` otherwise. `gate-sweep` runs the same key as wave-checks' `command_row("bench",
"bench", due)`, whose `commands` is the key's text as is (wave-checks 3.4: no placeholder is
substituted) and passes on exit 0. With a configuration that satisfies the release gate, the sweep
hands `sh` a literal `{report}`: the tool writes a file of that name in `.worktrees/_integration`,
or fails, and the sweep's verdict says nothing about it. GS-7 names the condition ("if release's
`perf` judges `commands.bench`") and it holds.

Resolution: one grammar, one home. The sweep's `bench` row is built from `gate-release`'s
`reports.placed` (the `shell=` keyword of 3.7's `command_row`), still judged by exit status (D4
stands: a regression is release's), so `gate-sweep` is cut After `gate-release`. Do not reuse
`perf.CHECK`: the sweep's scope has `base == head`, so it would compare a run with itself. Update
`SP/commands/gate-sweep.md` sentence 3 and GS-7 to say so.

### WG3-gates-8. The maintain checkpoint takes none of what `gate-sweep` hands it (major)

Plans: `gate-sweep` (GS-1), `survey-build`, `delivery-governed`.

`gate-sweep` says a relayed gate result leaves no step record, so `GS.sweep_data` is the only
durable home of the measured sweeps' findings. It hands three things to the `maintain` checkpoint
(GS-1, to S4): read `sweep_data` for the report, open the `finding` decision for a critical
vulnerability that cannot be fixed mechanically (`SP/workflows/maintain.md`, "Fix stories, cycle,
ends"), and drop the evidence subject `sweep`. `survey-build` is that checkpoint's unit in this
wave and takes none of them: its maintain close is "a done record valid as `sweep-data`" and writes
`closure(c, "maintain")["report"]` from step records only, opens no `finding` decision, and drops
no `sweep` evidence. Consequences: the report leaves out the audit, the benchmarks, fidelity, spec
coherence, debt and collection; a critical vulnerability opens no human stop (silent); and
`ED/data/<run>/` grows without bound (GS-6).

Resolution: `survey-build` adds a maintain checkpoint row that reads `gate_sweep.sweep_data(root,
run)` (a same-wave promise with the cross test `X/test_gate_sweep__survey_build.py`), opens the
`finding` decision for a critical finding the triage step's record names and no `fixable` list
holds, and drops `sweep` after the report is written. If the close keeps it out of wave 3, GS-1
goes to a named later unit and the checkpoint says in its report that the measured sweeps are not
read yet.

### WG3-gates-9. A fix story's kind ignores the finding's owner (major)

Plans: `delivery-governed`, `gate-release`, `gate-sweep`.

`delivery-governed` D9: kind `docs` when the owner is `technical-writer`, else `fix`. The kinds in
`V/policy/artifacts.toml` also have `harness` (implement agent `verifier`) and `chore` (`devops`).
`gate-release` gives the missing-harness finding the owner `verifier`, and `SP/workflows/verify.md`
says it is "fixed by a `harness` story that the verifier builds": built as planned it becomes a
`fix` story that the implementer builds. `gate-sweep`'s `unmeasured` findings have the owner
`devops` and become `fix` too. Spec-level findings (`traceability`: `story-writer`; `coverage`:
`architect`) become implementer fix stories, although no story kind belongs to those owners.

Resolution: `newfix` maps owner to kind through the `[[story-kind]]` rows (the kind whose
`implement_agent` is the owner; read, never retyped), and a finding whose owner implements no kind
is not served, with a line naming it, so the verdict blocks for a person. `nf::docs_kind` becomes
a table over the seven kinds; the spec sentence of `story-new-fix.md` says so.

### WG3-gates-10. A fix story for a review finding has no criterion (G4B-5) (major)

Plans: `delivery-governed`; promise of `gate-wave` (wave 2).

`gate-wave` D8 writes one `### AC-<n>` per failing check, "`<command>` passes on the integration
head", and writes the story only when `check_text` returns nothing. `story new-fix --wave` and
`--verify` serve the verdict's blocking review findings, which name no command. `delivery-governed`
N3 says it needs "a criterion from its `expected`, else `title`", but asks for only the `kind`
hunk in `G/fixstories.py` and hands the criterion to G6a as G4B-5. G6a's unit is closed in wave 2
and no wave 3 unit owns `G/fixstories.py`. So `nf::wave` and `nf::verify` produce either no story
(refused by `check_text`) or a story with an empty command in its criterion.

Resolution: `delivery-governed` takes both hunks in `G/fixstories.py` (a `kind` keyword and a
`criterion(finding)` that uses the command when the finding names one, else `expected`, else
`title`), both named in `paths.txt`, held by gate-wave's `fix::*` tests unchanged.

### WG3-gates-11. `tests/team` in `testpaths` reaches every later unit's run (major)

Plans: `team-harness`, `team-sync` (State group); rules of `../SHARED-FILES.md` and
`../ORCHESTRATION.md` 3.

`team-harness` adds `"tests/team"` to `testpaths` in `next/pyproject.toml` (which
`../SHARED-FILES.md`, row "Cross tests", gives to seam 1 alone) and ignores it in the `unit` job.
From then on the whole-suite command that every builder, fixer, reviewer and confirmer runs
(`../ORCHESTRATION.md` 3: bare `pytest ... --ignore-glob='tests/cross/*'`) collects the sshd tests
(a missing sshd "is a failure, never a skip", D6), the loopback binds (platform item 80: a sandboxed
Bash cannot bind a loopback port), twenty-round push races and a 2,000-commit history. Every unit
cut after it then fails tests it did not write, which section 3's "whose failure it is" rule
blames on the unit. `team-sync` D6 makes the opposite choice for the same need: its floor facts
live in `tests/gitfloor/`, outside `testpaths`, run only by its own job `git-floor`. ci's T7 allows
that: its rule R2 is about `testpaths` directories, and its example E5 refuses only an
`--ignore-glob` of a directory outside `testpaths`.

Resolution: follow `team-sync`. `tests/team` stays out of `testpaths`; the job `team` runs `pytest
-q tests/team`; the `unit` line is not edited; `next/pyproject.toml` is not touched; finding (c)
to B0 is dropped; `tl:job` asserts "run by `team` alone, not in `testpaths`". If the close keeps
`testpaths`, it must add `--ignore-glob='tests/team/*'` to the commands of `../ORCHESTRATION.md` 3
and the two widen scripts first. See also WG3-gates-22.

### WG3-gates-12. `make_team` flushes a team clone that has no record (major)

Plans: `team-harness`, `team-sync`.

`make_team` sets `team.enabled` in A, then calls `commits.flush` and pushes, and writes no clone
record for A (left to T-SWITCH, wave 4). `team-sync` 3.2 changes `commits.flush` so that with team
use on, a clone with no record fails with M-NOREC before staging, and its D5 makes every survey on a
team refuse with M-CLAIMS until claims exist. Once `team-sync` lands, `make_team` raises
`flush_failed`, and `td:delivery` (a real `story deliver` from A, which flushes) fails. The plan
lists `team-sync` only as a seam about `S/gitrun.py`.

Resolution: `team-harness` is cut After `team-sync` and corrected for it. `make_team` turns
`team.enabled` on only after the flush and the push (or only when `team=True`, after B's join),
and any test that needs a flush from A with team use on calls the public record writer team-core
provides (the plan's `Team.require_records()` names the gap). The close adds `team-sync` to
`team-harness`'s After in `../ORDER.md`.

### WG3-gates-13. `perf` passes when it could not measure the reference (major)

Plan: `gate-release`.

5.1 (i): "The reference run fails or is killed: no reference, not judged", and D13 records a
benchmark with no reference without judging it. A base whose benchmark command fails, or a
reference run cut by the job's limit, therefore makes `perf` pass with nothing compared. That is
the plan's own rule broken (3.6: "A due row that cannot measure fails with a finding") and the
silent pass this review looks for.

Resolution: a reference run that fails or is killed fails `perf` with a finding (`performance`,
`implementer`; the base's last output line), nothing kept, so the next call measures it again. Only
a benchmark name absent from a reference that did run is "new, not judged". `perf::no_reference`
asserts the failure; `perf::kill_in_reference` keeps its "nothing kept".

### WG3-gates-14. BL-1 will not be built as planned, and brownfield mutation blocks on inherited scores (major)

Plans: `gate-release`; promise of `baseline` (wave 2).

`gate-release` adds the baseline's `mutation` part only in case (a) of N5 (the green gate names the
parts it takes). `baseline`'s own D3 already answers that: the green gate takes, at the story's
base, every "part that can rise under today's configuration". That is case (b), so the builder will
add nothing and report. Then the release baseline's `mutation` row judges every touched module's
kill rate with no baseline, and on an ingested or imported project an inherited low rate blocks
verify, against `SP/commands/gate-release.md` ("On a project with a baseline record these are
compared against it: only what is new blocks").

Resolution: decide it now rather than at the cut. `BL.PartRow` gains a field `story_gate: bool =
True`, a named hunk in `G/baseline.py` that the green gate's take reads; the `mutation` row sets it
false, so it is taken by `gate ingest` and survey-build's D6 `baseline_take` only. The release
`mutation` row reads the part (mode `ids`, the `<module> <detected>/<valid>` identities). BL-1 is
then `fixed`; `part::never_in_green` holds the field.

## Minors

### WG3-gates-15. Two homes for what each route requires of the release checks (minor)

Plans: `gate-release`, `survey-build`.

`gate-release` 3.3 has `ROUTES` and `required(route)`; `survey-build` D4 and 3.7 have
`VERIFY_REQUIRED` and `required_checks(route, kind, first_release)`, whose `baseline_parts`
(`suite`, `traceability` for `trivial`) are gate-release rows, which `--only` cannot select ("a
check, never a row"). They agree today. They are two tables of one fact, and the second also keys
on `kind`. Resolution: survey-build's `required_checks` reads `gate_release.required(route)` for the
gate's part (`baseline`, and `measured` when it holds a check other than baseline) and keeps only
the review steps; `baseline_parts` goes from `config.frame`.

### WG3-gates-16. A record that one `--only` call rewrites stands in for the whole gate (minor)

Plans: `gate-release`, `gate-sweep`; `R/step_results.py` at the base.

`step-results` accepts a relayed pass when the record at `(subject, gate, sha)` has `passed` true.
A release record's `passed` is "no recorded check failed", so after `--only baseline` passes, a
relayed pass of the whole `gate release` at that commit matches, though `formal`, `perf` and `ui`
never ran. A sweep's `--only audit` likewise replaces the full sweep's record at the same head.
Built as planned, a script that edits a result is not caught in these two cases, which is what the
rule is for. Resolution: the close decides one form. Either the record keeps the selection
(`only`) and a call without `--only` writes `passed` = `complete`, or an `--only` call records
under its own subject (`<C>.<check>`, a safe segment). Each plan says which, and a test relays the
forged pass and is blocked.

### WG3-gates-17. `--only` on a check that is not due: pass in one gate, failure in the other (minor)

Plans: `gate-release` (D8: passed, recorded), `gate-sweep` (3.2 path N: failed, no record). The two
scripts of wave 4 will meet both. Resolution: one rule, stated in `SP/topics/gates.md`. D8's reason
(step-results asks for a record of every relayed pass) applies to the sweep too.

### WG3-gates-18. Smaller seams of `delivery-governed` (minor)

- It assumes "`DP`'s `deliver.record` hands `extra` on"; `delivery-pr`'s plan promises no
  `deliver.record`. Read `D/pr.py` at the cut and add the keyword where the record is written.
- `gate_sweep.sweep_data` raises `StoreCorrupt`, which is a `StoreError`, not a `ValueError`.
  `delivery-governed` 5.1's catch list omits it, though 3.5 says only `Refuse` leaves `run`. Add
  `StoreCorrupt` to the catches of `newfix`.
- D1's "maintain's one batch `merge` decision" is opened by no plan (survey-build opens `merge.<s>`
  per story). D1 stands without it; strike the batch from 3.2 or give it an owner.

### WG3-gates-19. The sweep passes with no dependency audit (minor)

Plan: `gate-sweep`. `maintain.md` lists "the dependency audit" without the "(when configured)"
it gives the benchmarks, while D1 makes `audit` due only when `commands.audit` is set. In the
default configuration the sweep passes with the audit in `metrics.skipped`, and the triage step
("runs when the audit reported something") never runs. Resolution: keep the default, and have the
maintain report (WG3-gates-8) say "no dependency audit is configured" whenever `audit` was skipped.
Or ask the user whether an unset audit fails the sweep.

### WG3-gates-20. `harness.marker` and the `origin` of the caller marker (minor)

Plans: `team-harness`, `origin-verdict`. `origin-verdict` makes `write_marker` read `ctx.origin`.
A duck-typed context built with only `session_id`, `agent_id`, `agent_type` and `cwd` then raises
`AttributeError`. Resolution: `harness.marker` builds the real `vsdd.hooks.model.Ctx` (`origin`
defaults to `None`), or sets `origin=None`; `tr:who` asserts the marker passes its schema after
`origin-verdict` lands.

### WG3-gates-21. The Linux leg of the job `team` (minor)

Plan: `team-harness`. The leg runs as root in `ubuntu:22.04`. A test that makes a file or
directory unwritable to provoke a failure (`tg:cannot_record`, the `flush_failed` path) cannot fail
as root. `actions/checkout` runs before git is installed (G2 makes it the first step), so the tree
is downloaded without `.git`. And the clone's closed `PATH` has neither `uv` nor the interpreter's
directory, while `ubuntu:22.04` has no `python3`: a product command run from a clone finds no
Python. Resolution: the tests provoke unwritability without permissions (a path whose parent is a
regular file), the plan says no harness test reads the checkout's history, and `Clone.env` puts
`sys.executable`'s directory on `PATH`. P-TEAM-CI checks all three.

### WG3-gates-22. Two git-floor jobs in `ci.yml` from one wave (minor)

Plans: `team-harness` (job `team`, `ubuntu:22.04`), `team-sync` (job `git-floor`, `ubuntu:22.04`,
`tests/gitfloor`). Both are hunks below the marker of `next/.github/workflows/ci.yml`, and both
units are in this wave. Resolution: `paths.txt` names the two hunks and their order
(`team-sync` first, by WG3-gates-12). The close considers one floor job that runs both directories.
team-harness's remark that M1's facts run in `team` "if they live under `tests/team`" is struck.

### WG3-gates-23. `P3COV-04` part 7 falls between two units (minor)

Plans: `gate-release` (hands part 7, "the recorded service behaviour", to G7), `gate-sweep` ("None is
assigned ... `P3COV-04` is `gate-release`'s"). Neither builds it, and neither names a later taker.
Resolution: gate-release's outcome names the taker (`close-out`, or a wave 4 unit) and the ledger
text says so.

### WG3-gates-24. The perf reference ignores the command that made it (minor)

Plan: `gate-release` D13. `evidence_dir(root, "_base")/<base12>.bench` is keyed by the base commit
only, and nothing removes it (`_retain_old_base_reports` prunes `*.xml` only). After
`commands.bench` changes, the old reference is reused: a renamed benchmark "ran at the base and not
at the head" and fails. Resolution: key the file by the base and 16 hex digits of the command's
SHA-256, and prune it with the base reports.

### WG3-gates-25. Needs and After entries the close must write (minor)

Not in `../ORDER.md` section 6 or 4, each turned up by these plans or by this review:
- Inside the wave: `delivery-governed` from `gate-sweep` (`sweep_data`, N9;
  `X/test_gate_sweep__delivery_governed.py`). `delivery-governed` from `survey-build` (N7, the
  digest of WG3-gates-2; N8 moves to delivery-governed's own hunk by WG3-gates-4).
  `survey-build` from `gate-release` (`review_rounds`, WG3-gates-1). `gate-release` from
  `survey-build` (`target_of`, WG3-gates-6). `survey-build` from `delivery-governed`
  (`close_pull`, WG3-gates-3). `survey-build` from `gate-sweep` (`sweep_data`, WG3-gates-8).
- After: `gate-release` + `config-set`. `gate-sweep` + `gate-plan`, `wave-checks`, `config-set`,
  and `gate-release` (WG3-gates-7). `delivery-governed` + `gate-wave`, `verdicts-rest`, `cycles`,
  `team-core`, `schemas`. `team-harness` + `ci`, `config-set`, `team-sync` (WG3-gates-12).
- `paths.txt` hunks: `G/baseline.py` (gate-release: the `mutation` row and WG3-gates-14's field);
  `G/fixstories.py` (delivery-governed, two hunks, WG3-gates-10); `S/runs.py` (delivery-governed,
  WG3-gates-4); `next/.github/workflows/ci.yml` (team-harness and team-sync, ordered);
  `rewrite/spec/packaging/proof-team.md` (team-harness).

## What can be built at the same time, and what in order

**Files.** The four units write disjoint paths. `gate-release` writes `G/gate_release.py`,
`G/cmd_gate_release.py`, `G/checks/`, a hunk in `G/baseline.py`, and its tests. `gate-sweep` writes
`G/gate_sweep.py`, `G/cmd_gate_sweep.py`, `G/sweeps/`, and its tests. `delivery-governed` writes
`D/`, hunks in `G/fixstories.py` (and `S/runs.py` by WG3-gates-4), its tests and two cross tests.
`team-harness` writes `T/team/`, `T/lint/test_team_harness_ci.py`, a hunk in `ci.yml` and the spec
file. The one file two of them write is `TH/cases/ordinary-commands.toml`, which is additive
(`gate-release-1/2`, `gate-sweep-1/2`), and `unit.sh sync` keeps both sides' rows. `gate-sweep`
reads `K/__init__.py`'s `command_row`, whose new keywords in `gate-release` default to today's
behaviour.

**At the same time:** `gate-release`, `delivery-governed` and `team-harness`, each once its own
After units are on the trunk. `gate-sweep` too, if the close resolves WG3-gates-7 by a one-line row
change in a later fix round rather than by reuse.

**In order:**
- `gate-release` before `gate-sweep`: the sweep's `bench` row is built from `gate-release`'s
  `reports.placed` / `command_row(shell=)` (WG3-gates-7).
- `team-sync` (State group) before `team-harness`: `make_team` must be corrected for M-NOREC and
  M-CLAIMS (WG3-gates-12), and the two `ci.yml` hunks need an order (WG3-gates-22).
- Before `gate-release`: `gate-wave`, `wave-checks`, `baseline`, `config-set`. Before `gate-sweep`:
  `gate-wave`, `schemas`, `gate-plan`, `wave-checks`, `config-set`. Before `delivery-governed`:
  `delivery-pr`, `gate-wave`, `verdicts-rest`, `cycles`, `team-core`, `schemas`. Before
  `team-harness`: `team-core`, `delivery-pr`, `ci`, `config-set`.
- The same-wave promises (`sweep_data`, `review_rounds`, `target_of`, `close_pull`, the merge
  decision's digest) let both sides build at once. Each cross test first runs when both units are on
  the trunk.
- `delivery-governed` and `survey-build` change story-path code, so each is run through the real
  story run from its worktree before it lands (this wave's `ORDER.md` 1, rule 3).
  `delivery-governed` may be cut in two (governed delivery; `story new-fix`), which share only
  `D/__init__.py`.
