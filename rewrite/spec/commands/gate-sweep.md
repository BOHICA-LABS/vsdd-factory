---
kind: command
id: gate-sweep
package: G7
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.10]
---

# `vsdd gate sweep`

Runs every measured maintenance sweep that is due as one job.

## Syntax

`vsdd gate sweep [--only <check>] [--repo <name>] --run <id>`. A job command ([[topic:long-commands]]).
At a hub `--repo <name>` names the member whose part of the sweep the gate measures, else the run's
repository; with neither the gate is refused, exit 2, `gate sweep at a hub needs --repo <name>
(members: <names>)`; a name that is no `[[repo]]` entry is refused, exit 2. In a single project
`--repo` is refused, exit 2, `--repo <name>: this project is not a hub`.

## What it does

The `maintain` workflow's measured sweeps: "One clerk running `vsdd gate sweep`, a single job that runs
every measured sweep that is due: the dependency audit, the benchmarks (when configured), clone fidelity
(when `commands.fidelity` is set), spec coherence (the full `spec` check), the debt report (waivers, advisories,
flaky inherited tests and the inherited baseline; this replaces the technical-debt register sweep) and the
collection of configured feedback sources. `--only <check>` selects one." Each sweep "returns sweep data:
its findings and which of them are mechanically fixable" ([[schema:sweep-data]]); the debt-report figure it
produces is the one [[command:report-debt]] also exposes.

## How it measures

The checks are `audit`, `bench`, `fidelity`, `spec`, `debt` and `collect` and, once built, `flags`;
`--only` takes one. A check that is not due is named with its reason in `metrics.skipped`; `--only` on
one passes with that reason and writes a record. `audit`, `bench`, `fidelity` are due when
`commands.audit`, `commands.bench`, `commands.fidelity` is set (the tool cannot tell which files are a
service clone's); `spec` when the project has specification files; `debt` always; `collect` when a
`[[discover.source]]` is configured.

With a command check due the sweep runs in the integration worktree at the integration head, under the
delivery lock; otherwise it takes neither. A command check passes on exit 0. The tool reads no audit
report: the triage step says which vulnerability is critical or fixable, and the `maintain` checkpoint,
not the gate, opens the `finding` decision. An audit tool that exits 0 while its report lists vulnerabilities passes the audit check: the sweep
reads only the exit status and cannot catch it; the triage step and the `maintain` checkpoint are
what catch such a tool. `commands.bench` names `{report}`, as the release gate asks,
and the sweep fills it; the report is not read, and `bench` is not compared with `perf.regression_pct`:
the release gate's `perf` is.

`spec` is `vsdd gate spec --full`, as a caller that may not read the holdout class; its findings keep
their owners and none is fixable, the set being locked. `debt` puts the counts of `vsdd report debt` in
`metrics.checks.debt` (`units_read`; `waivers`, `advisories`: the sums of their rows' counts; `flaky`:
distinct tests; `baselines`: records) and never fails on debt. `collect` is `vsdd discover collect` with
its default budget; a failed source fails it.

The job is keyed by the command with `--only`, the run and the integration head. A sweep answers for a
moment, not for a commit (advisories, feedback and records change under one head), so no stored record is
served: the run that asked gets its result, any other call measures again. A full sweep answers and
records under the subject `sweep` (`local/evidence/sweep/sweep.<sha12>.json`), an `--only` call under
`sweep.<check>`: one check's pass never stands for the sweep.

The result holds the checks' findings in table order, cut from the end to stay within 48,000 bytes
(`metrics.findings_total` counts all), and `metrics.fixable`, the keys a check called mechanically
fixable; a finding with no failure line fails nothing. When the first finding alone still leaves the
result over 48,000 bytes, its failure lines are cut from the end too, one `and <n> more` line counting
what went; the evidence record keeps its own lines. When even one failure character and the count
line cannot fit the room, the result says so: the record answers `the sweep could not be recorded:
the failure lines do not fit the record`, and the reply keeps its lines, the first line whole. Each
measured check's sweep data
([[schema:sweep-data]], with `run`, `sha`, `truncated`) is kept as
`local/evidence/sweep/data/<run>/<check>.json`, for `vsdd story new-fix --maintain` and the checkpoint,
and a command's output beside the record as `sweep.<sha12>.<check>.out`
(`metrics.checks.<check>.output`). Nothing removes a dead run's data files by itself: `drop_run` removes one run's data files and is the
`maintain` checkpoint's to call; until it is called, the run's directory under `local/evidence/sweep/data/`
stays, while the records and outputs, named by commit, are replaced by the next sweep of that head.

`maintain.sweeps` names the workflow's sweeps and is not read here.

Fixable findings become stories: "Then `vsdd story new-fix --maintain` writes fix stories for the fixable
findings, at most ten per run, admits each" ([[command:story-new-fix]]). "While a product cycle is open,
whether or not a run holds its lock, the workflow runs in `report_only` mode."

## Who may call it

`clerk` (the `measured sweeps` step).

## Writes

Evidence ([[record:evidence]]).

## Output and failure cases

"Gate result" ([[schema:gate-result]]); "A failing check is reported with the others"
([[topic:gates]]). "A critical vulnerability that cannot be fixed mechanically opens a `finding` decision."

## Feature flags (decision D31; built when the build widens)

The job gains one check, `flags`: the rows of [[table:flag-release-checks]] and of
[[table:flag-story-checks]] whose `form` names the sweep. F-CHOICE of [[table:flag-checks]] runs inside
the spec coherence check, where its findings are advisory.
