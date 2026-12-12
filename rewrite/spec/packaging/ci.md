---
kind: packaging
id: ci
package: B7
sources: [packaging.md#2.7, decisions.md#D26]
---

# Continuous integration

Decision D26 in [[doc:decisions]]: pay for end-to-end tests in CI — the smoke tier on pull requests that touch the
plugin, the story tier at each release and weekly.

`ci.yml` runs on pushes to the integration branch (`main`, and `develop` until cutover step X6) and on pull requests. All jobs except the last need no secret.

| Job | Runner | Does | Time |
|---|---|---|---|
| `static` | Ubuntu | Node from `.nvmrc` (the lint suite starts it), then `uv sync --frozen` and `uv run --no-sync python tools/check.py static`; the command and what its tiers run [[packaging:check-command]] holds. | under 1 min |
| `unit` | Ubuntu on the floor Python and newest stable CPython, macOS on the floor | seventeen parts, their words under the table | fifty-one legs; ubuntu under 30 min, macOS 6.7 to 54.7 on run 48901719802 (check/32), 9 of its fifteen legs over 30, unit-9 the largest, the two new parts projected from run 48952535521's logs; limit 75 (a stopgap, ORCH-325) |
| `workflows` | Ubuntu, Node from `.nvmrc` | `node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs` under `failglob`: Node 24 fails on a directory argument and passes a pattern that matches nothing. | under 1 min |
| `validate` | Ubuntu, Claude Code at the floor and at latest | the validator runs once, `claude plugin validate --strict --json plugins/vsdd-factory`, its own exit kept in a file instead of ending the job, and the roster step judges the answer's content as described below. `--profile directory` runs as a non-blocking report. | under 1 min |
| `e2e-smoke` | Ubuntu, after the four above, only when the changed paths call for it | The smoke tier ([[packaging:tests-e2e]]). Needs the `ANTHROPIC_API_KEY` secret. On a fork, where there is no secret, it is skipped with a visible notice. In this repository a missing secret fails the job. | 5 to 10 min |

The leg's command is `uv run --frozen --python <v> pytest -q --durations=40 --durations-min=5.0 <the part's words>`: frozen,
on the leg's own interpreter; the two options name the forty slowest cases of five seconds or more. The `unit` job's pytest runs seventeen parts (`tests/unit/test_[!c-z]*.py tests/unit/test_c[!o]*.py tests/unit/test_co[!_]*.py tests/unit/test_co_[!f]*.py tests/unit/test_co_final_product_1*.py`,
`tests/unit/test_co_final_product_2*.py`, `tests/unit/test_co_final_product_3*.py`,
`tests/unit/test_co_final_product_[46-9r]*.py`,
`tests/unit/test_co_final_product_5*.py tests/unit/test_d*.py`,
`tests/unit/test_e*.py tests/unit/test_f[!i]*.py`, `tests/unit/test_fi*.py`,
`tests/unit/test_[g-i]*.py`, `tests/unit/test_[j-r]*.py`,
`tests/unit/test_s*.py tests/unit/test_team_[!e-z]*.py`,
`tests/unit/test_team_[e-z]*.py tests/unit/test_[u-z]*.py`,
`tests/hooks/test_[!f-z]*.py tests/hooks/test_f[!i]*.py tests/hooks/test_fi[!x]*.py`,
`tests/hooks/test_fix_s*.py`, `tests/hooks/test_[g-z]*.py`, `tests/conformance tests/cross`,
`tests/hooks/test_fix_c*.py`, and `tests/hooks/test_fix_[!cs]*.py`), so the legs together run every
directory of `testpaths` but the lint suite, and the conformance and cross tests run here. A part's words are
testpaths directories or patterns of file names in one, never a plain file name: a new `test_*.py` under a
directory a part runs falls in exactly one part by its name, with no edit of the workflow, while a new directory
of `testpaths` is run by no leg until a part gains a word
(`tests/lint/test_ci_legs_split.py` holds the split). The exception: `tests/unit/test_f.py`
(LEFT_IN_NO_PART in `tests/unit/test_fix_hosted_17.py`) and `tests/unit/test_.py` before it fall in
no part until a word is added; L1 turns red the day either appears.
The step sets `failglob`, so a pattern that matches nothing
fails its leg, and `LC_ALL=C`, so a character range has the same members on every runner. A step before the
pytest line fails the leg unless the launcher's own flags select the leg's Python. The newest stable CPython is
written in the matrix and moved by hand; macOS runs the floor Python only, by the matrix's one exclude row.
Should a run show a leg over 30 minutes, its part splits when its seconds pass the bar the split of
2026-12-07 ruled, one and a half times the largest part the split lays down: one more include row, one
more name in the part list and one changed range, nothing else; a part projected over the bound itself, as `hooks` was
at about 83 minutes on run 48047563029, splits into as many parts as its measure needs, each inside half
the bound (the order of 06:45 on 2026-12-08, ORCH-1634). The split of 2026-12-04 (ORCH-275) answered two macOS legs over the rule's
30 minutes: on that day's hosted runs the job `unit`'s `unit-2` part (e to i then) and its `unit-3` part
(j to z) ran 1,778 to 2,206 seconds of that day's limit of 2,700, `unit-1` and `hooks` at
1,232 to 1,370; the halves were measured on the worker by proportion only, whence the four new
macOS legs projected at about 17.4 to 19.3 minutes, the first part and `hooks` at 21 to 23. No hosted run of the
six-part shape had ended on 2026-12-04; check/10's run 47873764429 of 2026-12-07 then measured its macOS
legs at 33.8 (`unit-4`) to 43.3 (`hooks`) minutes, `unit-2` at 71.4 of the 75 — about twice every other
part there, the tree having grown, the part holding every `test_fi*.py`, the fix rounds' files. The split of 2026-12-07 (ORCH-1256) answered that leg. The cut stands at the letter behind `test_f`,
the cut nearest the halves that keeps every pattern live: `unit-2` keeps `test_e*.py` and
`test_f[!i]*.py`, the new part `unit-6` takes `test_fi*.py`, so a name with a character behind
`test_f` falls in exactly one part. On the worker the halves ran 49.1 and 50.9
per cent of the part's measured time, whence the hosted 71.4 minutes
project to about 35 and 36 minutes a new macOS leg, until the next hosted run measures them.
The split of 2026-12-08 (ORCH-1634) answered the part `hooks`: its hosted macOS leg of run
48047563029 filled the bound of 75 minutes and was cancelled at 92 per cent with no failure
printed, the whole part projecting to about 83 minutes on that system by the leg's progress
lines. Four parts, cut by the letter behind
`test_` and, inside the `test_fix_` names, by the letter behind `test_fix_`: `hooks-1` keeps
`test_[!f-z]*.py`, `test_f[!i]*.py`, `test_fi[!x]*.py` and `test_fix_[!s]*.py`, and `hooks-2` takes
`test_fix_s*.py`, so that the part holding `test_fix_session_link_attribution.py` holds little
else; `hooks-3` is the names from g to z by `test_[g-z]*.py`, and `hooks-4` the directories
`tests/conformance` and `tests/cross`. On the log of the leg's job 147412561648, read against the
collection order of the run's tree: `hooks-1` about 18.8 minutes of the leg,
`hooks-2` about 32.5 — the largest part, `test_fix_session_link_attribution.py` about 30.3 of it —
and `hooks-3` 22.5 for its first 3,447 of 3,817 cases; the rest of `hooks-3` and all of `hooks-4`
come after the cancel. The parts measured end inside half the bound
(37.5). A name that
ends inside a cut letter — `tests/hooks/test_f.py`, `test_fi.py`, `test_fix.py`, or a `test_fix`
word with no underscore such as `test_fixed.py` — falls in no part until a word is added, as
`tests/unit/test_f.py` does for the unit parts. The split of 2026-12-09 (ORCH-1969) answered
the part `unit-1`: its hosted macOS leg of run 48234731037 was cancelled at the bound of 75 at 96 per cent of its pytest line, the part projecting to about 79 minutes on
that system, the `test_c` names holding 56 of them and the `test_co_final_product` names 48.
Three parts, the cut by the digits behind `test_co_final_product_`: `unit-1` keeps
`test_[!c-z]*.py`, `test_c[!o]*.py`, `test_co[!_]*.py`, `test_co_[!f]*.py` and
`test_co_final_product_1*.py`; `unit-7` takes `test_co_final_product_2*.py`; `unit-8` the
`test_co_final_product_[3-9r]*.py` products (the `r` the seed `test_co_final_product_round.py`)
with `test_d*.py`. Measured on the run's log against the collection of the tree it built (3,422
cases in 235 files): `unit-1` about 24.2 minutes of the leg, `unit-7` about 22.5, `unit-8` about
32.6, each inside half the bound (37.5). A name that ends inside one of the new cuts —
`tests/unit/test_c.py`, `test_co.py`, `test_co_.py`, or a `test_co_f` name other than a
`test_co_final_product` word with a digit from 1 to 9 or an `r` behind `product_` (`test_co_f.py`,
`test_co_final_spec_27_round.py` and `test_co_final_product_0.py` among them) — falls in no part
until a word is added, as `test_f.py` is for the 2026-12-07 cut; L1 turns red the day such a
file appears. The split of 2026-12-10 (ORCH-2269) answered
the part `unit-8`: its hosted macOS leg of run 48513696398 (check/22) was cancelled at the
bound of 75 at 97 per cent of its pytest line, no failure printed, the same leg of run
48478930774 (check/21) having ended at 73.1 minutes. The cut stands at the first
digit behind `test_co_final_product_`: `unit-8` keeps the `test_co_final_product_3*.py`
products, and the new part `unit-9` takes `test_co_final_product_[4-9r]*.py` — the 4* to 9*
products and the seed r — with `test_d*.py`, so the two words take together what the one
word of the split of 2026-12-09 took. Measured on the two runs' progress lines: the 3* products
about 41 minutes of the leg, the 4* to 9* products about 16, the `test_d` names 17 or more —
`unit-8` about 41 and, estimated, `unit-9` about 33, which run 48901719802
measured at 54.7; in both runs one stretch of 1,214 seconds: a `unit-8` case that waits about twenty
minutes on macOS and passes. The split of 2026-12-11 (ORCH-2460) answered the part `hooks-1`: its
hosted macOS leg of run 48820006179 (job 150105978033) was cancelled at the bound of 75 with its
pytest line at 42 per cent, no failure printed. The cut stands behind the letter c in the `test_fix_`
names: `hooks-5` takes `test_fix_c*.py` and `hooks-6` the rest, `test_fix_[!cs]*.py`. Measured on macOS by run 48901719802 (check/32): `hooks-1` 21.5 minutes, `hooks-5` 37.6 (over half the
bound by one file, `test_fix_commit_trailer_spellings.py`, that no cut by file name goes inside),
`hooks-6` 25.7. The split of 2026-12-12 (ORCH-2543) answered the two parts
together: their macOS legs of run 48952535521 (check/34) took 62.3 (`unit-5`)
and 56.0 (`unit-9`) minutes of the bound of 75, and `unit-9` grows
with every round, each round's own test file a `test_co_final_product_`
file. The cut of `unit-5` stands at the letter behind `test_team_`, between
the delivery and the handoff names: `unit-5` keeps `test_s*.py` and
`test_team_[!e-z]*.py`; `unit-10` takes `test_team_[e-z]*.py`
with `test_[u-z]*.py`. The cut of `unit-9` stands at the digit behind
`test_co_final_product_` between 4 and 5: `unit-9` keeps
`test_co_final_product_[46-9r]*.py`, and the new part `unit-11` takes
`test_co_final_product_5*.py` with `test_d*.py`, so the part that grows with
every round starts at the smaller figure; the pair of `unit-9` takes together
exactly what its one word list took, each name once, and the pair of `unit-5`
does so on the tree's names. Projected on the two legs' own logs of that run, against
the collection order of the tree it built (1,982 cases in 134 files:
1,369 and 613; 2,351 in 136: 1,885 and 466), not measured until
a hosted run reads the new legs: `unit-5` 30.5 minutes, `unit-10` about
33.1, `unit-9` about 35.0, `unit-11` about 22.3, each inside half the bound
(37.5). The cut of `unit-5` leaves `tests/unit/test_t.py` and every `test_t`
name that does not go on with `eam_` and one more character — `test_tools.py`,
`test_team.py`, `test_team_.py` among them — in no part until a word is added, as `test_f.py`
is for the cut of 2026-12-07; L1 turns red the day such a file appears. The
matrix grew from twelve legs to
eighteen, macOS from four to six, the split of 2026-12-07 to twenty-one, macOS to seven,
the split of 2026-12-08 to thirty, macOS to ten, the split of 2026-12-09
to thirty-six, macOS to twelve, and the split of 2026-12-10 to
thirty-nine, macOS to thirteen, and the split of 2026-12-11 to forty-five,
macOS to fifteen, and the split of 2026-12-12 (ORCH-2543) to fifty-one legs,
macOS to seventeen. The stopgap of 2026-12-04 (ORCH-325) returns to what the
seventeen parts need once a hosted run has measured the macOS legs.

The comparison of the `validate` job runs `tests/lint/test_ci_validate.py <report> --exit <exit-file>` on what the validator says
the plugin provides (`--json`): nothing the plugin provides is missing from the roster ([[table:roster]]);
`--complete` adds the other half when every package is built. The leg's verdict is the answer's content, never the
validator's exit status alone: `--strict` treats every warning as an error, and since Claude Code 2.1.336 the tool
warns about the plugin's `bin` folder, so the exit of a clean-for-its-release run is the strict failure. The script
judges the answer — every `errors` list of it empty, every warning one of the dated rows of `KNOWN_WARNINGS` in that
file, a `success` of false explained by a warning of the answer — and an error, a warning on no row, an unexplained
`success` of false, an exit that is neither 0 nor the strict failure, or an answer that is no JSON fails the leg with
its words printed; a known warning that no longer comes is reported and does not fail, so the list cannot rot. A new
warning of a later release still fails the leg. The provides of a judged answer are compared whether `success` stood
true or the judge passed it. The floor is installed by version and checked.

`e2e.yml` holds the story and conformance tiers, the smoke tier's weekly job on macOS, `smoke-macos`,
on a weekly schedule and on manual dispatch, and is callable from
the release workflow ([[packaging:e2e-story-tier]], [[packaging:plugin-release]]). It runs the story tier as one
job a leg, `story (<leg>)`, with the secret `ANTHROPIC_API_KEY`; each uploads `e2e-story-<leg>`.

`semgrep.yml` is kept as it is, with the branch names updated; it now scans Python, JavaScript and shell.

The macOS legs of `unit`, on the floor Python, matter: the two `sh` files run under a different shell there.

Every job starts from a fresh checkout, so a file git ignores and does not track fails the job that reads it;
`tests/lint/test_ci_fixtures_tracked.py` fails the same way before the push. A later unit adds its job below
the marker line, under the rules of `tests/lint/test_ci_workflow.py`.

Two jobs stand below the marker line, each added when its package is built (`git-floor` with M1, `team`
with M5). Neither needs a secret, and each runs a directory of `tests/` that is outside `testpaths`
([[packaging:tests-python]]):

| Job | Runner | Does | Time |
|---|---|---|---|
| `git-floor` | `ubuntu:22.04` in a container, git 2.34.1 | `uv run pytest -q tests/gitfloor` | under 2 min |
| `team` | Ubuntu with git 2.34 in a container, and macOS, on both Pythons; Node from `.nvmrc` on every leg | `pytest tests/team` | 32 to 35 min on Linux, 58 to 62 on macOS (run 48901719802); limit 90 (ORCH-2432) |

A human step at cutover: if branch protection names the old jobs as required checks, the required list must be
changed to the check names `static`; `unit (<os>, py<v>, <part>)` for each leg of the `unit` matrix — its
operating systems, Pythons and parts less the exclude row; `workflows`; and `validate (claude <v>)` for
each version of the `validate` matrix — fifty-five names as the workflow stands, the count `check_names` of
`tests/lint/test_ci_workflow.py` computes over the four jobs of the package — whose concrete values live in
`next/.github/workflows/ci.yml` (risk 13, [[topic:risks-packaging]]).
The job `team` adds four names to that list: `team (<leg>, py<v>)` for each leg and Python of the `team` matrix.

Delivered by package B7 with `static`, `unit`, `workflows` and `validate` jobs ([[package:B7]]). The rewrite
branch is itself watched by CI before the cutover (decision D39, answer 15, [[doc:decisions-later-2]]): after
this unit lands, the orchestrating session adds a workflow at the repository root that runs the jobs of
`next/.github/workflows/ci.yml` on every push of the rewrite branch. It is the one file the rewrite creates
outside `next/`, and cutover step X3 deletes it ([[packaging:cutover-steps]]).
