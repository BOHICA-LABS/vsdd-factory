---
kind: packaging
id: ci
package: B7
sources: [packaging.md#2.7, BLUEPRINT.md#2.3]
---

# Continuous integration

Decision D26 in `BLUEPRINT.md#2.3`: pay for end-to-end tests in CI — the smoke tier on pull requests that touch the
plugin, the story tier at each release and weekly.

`ci.yml` runs on pushes to the integration branch (`main`, and `develop` until cutover step X6) and on pull requests. All jobs except the last need no secret.

| Job | Runner | Does | Time |
|---|---|---|---|
| `static` | Ubuntu | Node from `.nvmrc` (the lint suite starts it), then `uv sync --frozen` and `uv run --no-sync python tools/check.py static`; the command and what its tiers run [[packaging:check-command]] holds. | under 1 min |
| `unit` | Ubuntu and macOS, each on the Python floor and the newest stable CPython | `uv run --frozen --python <v> pytest -q --ignore-glob='tests/lint/*'`, described below. | 3 to 10 min |
| `workflows` | Ubuntu, Node from `.nvmrc` | `node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs` under `failglob`: Node 24 fails on a directory argument and passes a pattern that matches nothing. | under 1 min |
| `validate` | Ubuntu, Claude Code at the floor and at latest | `claude plugin validate --strict plugins/vsdd-factory`, then the roster comparison described below. `--profile directory` runs as a non-blocking report. | under 1 min |
| `e2e-smoke` | Ubuntu, after the four above, only when the changed paths call for it | The smoke tier ([[packaging:tests-e2e]]). Needs the `ANTHROPIC_API_KEY` secret. On a fork, where there is no secret, it is skipped with a visible notice. In this repository a missing secret fails the job. | 5 to 10 min |

The `unit` job's pytest runs every directory of `testpaths` but the lint suite, so the conformance and cross
tests run here. A step before it fails the leg unless the launcher's own flags select the leg's Python. The
newest stable CPython is written in the matrix and moved by hand.

The comparison of the `validate` job runs `tests/lint/test_ci_validate.py <report>` on what the validator says
the plugin provides (`--json`): nothing the plugin provides is missing from the roster ([[table:roster]]);
`--complete` adds the other half when every package is built. The floor is installed by version and checked.

`e2e.yml` holds the story and conformance tiers, on a weekly schedule and on manual dispatch, and is callable from
the release workflow ([[packaging:e2e-story-tier]], [[packaging:plugin-release]]). It runs the story tier as one
job a leg, `story (<leg>)`, with the secret `ANTHROPIC_API_KEY`; each uploads `e2e-story-<leg>`.

`semgrep.yml` is kept as it is, with the branch names updated; it now scans Python, JavaScript and shell.

The macOS leg of `unit` matters: the two `sh` files run under a different shell there.

Every job starts from a fresh checkout, so a file git ignores and does not track fails the job that reads it;
`tests/lint/test_ci_fixtures_tracked.py` fails the same way before the push. A later unit adds its job below
the marker line, under the rules of `tests/lint/test_ci_workflow.py`.

Two jobs stand below the marker line, each added when its package is built (`git-floor` with M1, `team`
with M5). Neither needs a secret, and each runs a directory of `tests/` that is outside `testpaths`
([[packaging:tests-python]]):

| Job | Runner | Does | Time |
|---|---|---|---|
| `git-floor` | `ubuntu:22.04` in a container, git 2.34.1 | `uv run pytest -q tests/gitfloor` | under 2 min |
| `team` | Ubuntu with git 2.34 in a container, and macOS, on both Pythons | `pytest tests/team` | 2 to 6 min |

A human step at cutover: if branch protection names the old jobs as required checks, the required list must be
changed to the eight check names `static`; `unit (<os>, py<v>)` for each OS and Python of the `unit` matrix;
`workflows`; and `validate (claude <v>)` for each version of the `validate` matrix — whose concrete values live
in `next/.github/workflows/ci.yml` (risk 13, [[topic:risks-packaging]]).
The job `team` adds four names to that list: `team (<leg>, py<v>)` for each leg and Python of the `team` matrix.

Delivered by package B7 with `static`, `unit`, `workflows` and `validate` jobs ([[package:B7]]). The rewrite
branch is itself watched by CI before the cutover (decision D39, answer 15, [[doc:decisions-later-2]]): after
this unit lands, the orchestrating session adds a workflow at the repository root that runs the jobs of
`next/.github/workflows/ci.yml` on every push of the rewrite branch. It is the one file the rewrite creates
outside `next/`, and cutover step X3 deletes it ([[packaging:cutover-steps]]).
