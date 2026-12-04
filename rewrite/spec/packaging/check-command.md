---
kind: packaging
id: check-command
package: B0
sources: [packaging.md#2.6]
---

# `tools/check.py`

One command runs everything that does not cost money:

```
uv run --no-sync python tools/check.py            # static + unit + workflows; the unit tier is the long one
uv run --no-sync python tools/check.py static     # the check registry, ruff, the lint suite (pytest tests/lint), gen_reference --check
uv run --no-sync python tools/check.py e2e-smoke  # starts real model sessions; needs credentials
```

With no word the command runs all three tiers -- the static tier, the unit tier (the pytest suite but the
lint suite) and the workflow tier (`node --test` over the workflow and conformance suites). The tiers are
no words of the command: `unit` and `workflows` alone are refused with the usage line, like any unknown
word. Measured on 2026-12-02 on the hosted runners, with the suite of that day (7,481 tests outside
`tests/lint`): the unit tier takes about three quarters of an hour on Linux and an hour and a half to an
hour and three quarters on macOS, the static tier about a minute; so the command with no word is run in
the background or left to the hosted workflow, and a change is checked as it is made with `static` and
the test files it touches.

The static tier runs the check registry, then ruff over the shipped Python (`plugins/vsdd-factory/py`) and the two
tools, then the lint suite (`pytest -q -p no:cacheprovider tests/lint`, without the registry test that runs the
registry again), then `tools/gen_reference.py --check` once that file exists — until then the step prints
`SKIP gen_reference: tools/gen_reference.py is not built (package D2)`. The first sync needs the package index:
`uv sync --frozen`, with `UV_SYSTEM_CERTS=1` where uv does not trust the shell's certificates. A step that cannot
measure fails. `e2e-smoke` runs `tests/e2e/smoke/run.py` as a child -- `-B`, closed standard input, the output
inherited, no argument and no time limit -- and answers with the runner's own exit: 0 `check: e2e-smoke passed`,
1 failed, 2 refused, 130 interrupted; a runner that is absent refuses with the remedy printed (`tests/e2e/smoke/
run.py is absent (package E1). Nothing was run.`), and an exit outside those codes, or a child that cannot start,
cannot measure (exit 1). Exit 0: all passed; 1: a failure; 2: usage, or a tier not built. Ruff reads the shipped
Python and `tools/`; it tolerates exactly what `RUFF_KNOWN` lists, file and code and count, the table held current
both ways, and anything outside the table fails the tier with the remedy printed.

The test layers it draws on:

- Layer 1, pytest for Python: [[packaging:tests-python]]
- Layer 2, the Node workflow harness: [[packaging:tests-workflows]]
- Layer 2b, conformance fixtures: [[packaging:tests-conformance]]
- Layer 3, lint over every shipped file: [[packaging:tests-lint]] and [[table:lint-checks]]
- Layer 4, headless end to end: [[packaging:tests-e2e]] (its smoke tier is what `check.py e2e-smoke` starts)

Package B0 delivers a first `tools/check.py` that runs and passes with nothing to check, so the command exists from
the start of the build ([[package:B0]]).
