---
kind: packaging
id: check-command
package: B0
sources: [packaging.md#2.6]
---

# `tools/check.py`

One command runs everything that does not cost money:

```
uv run --no-sync python tools/check.py            # static + unit + workflows, about three minutes on a quiet machine
uv run --no-sync python tools/check.py static     # the check registry, ruff, the lint suite (pytest tests/lint), gen_reference --check
uv run --no-sync python tools/check.py e2e-smoke  # starts real model sessions; needs credentials
```

With no word the command runs all three tiers -- the static tier, the unit tier (the pytest suite but the
lint suite) and the workflow tier (`node --test` over the workflow and conformance suites). The tiers are
no words of the command: `unit` and `workflows` alone are refused with the usage line, like any unknown
word.

The static tier runs the check registry, then ruff over the shipped Python (`plugins/vsdd-factory/py`) and the two
tools, then the lint suite (`pytest -q -p no:cacheprovider tests/lint`, without the registry test that runs the
registry again), then `tools/gen_reference.py --check` once that file exists — until then the step prints
`SKIP gen_reference: tools/gen_reference.py is not built (package D2)`. The first sync needs the package index:
`uv sync --frozen`, with `UV_SYSTEM_CERTS=1` where uv does not trust the shell's certificates. A step that cannot
measure fails. Exit 0: all passed; 1: a failure; 2: usage, or a tier not built. Ruff reads the shipped Python and
`tools/`; while the build runs it tolerates what `RUFF_KNOWN` lists, file and code and count, and anything outside
the table fails the tier with the remedy printed.

The test layers it draws on:

- Layer 1, pytest for Python: [[packaging:tests-python]]
- Layer 2, the Node workflow harness: [[packaging:tests-workflows]]
- Layer 2b, conformance fixtures: [[packaging:tests-conformance]]
- Layer 3, lint over every shipped file: [[packaging:tests-lint]] and [[table:lint-checks]]
- Layer 4, headless end to end: [[packaging:tests-e2e]] (its smoke tier is what `check.py e2e-smoke` starts)

Package B0 delivers a first `tools/check.py` that runs and passes with nothing to check, so the command exists from
the start of the build ([[package:B0]]).
