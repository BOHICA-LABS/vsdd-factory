# tally

The sample project for the vsdd-factory end-to-end test tiers: a Python
package of one module with standard-library `unittest` tests. It needs
nothing from the network and nothing that is not on a stock macOS or Linux
developer machine with `uv`.

## Layout

```
tally/stats.py        the product: statistics helpers
tests/test_stats.py   the unittest suite
tools/junit_runner.py runs the suite, writes build/junit.xml (JUnit XML)
tools/lint.py         lint and format checks
.factory/factory.toml the project configuration for a factory project
```

## Commands

Declared in `.factory/factory.toml` under `[commands]`; each runs from the
project root.

```
uv run --no-project python tools/junit_runner.py     # test  -> build/junit.xml
uv run --no-project python tools/lint.py             # lint
uv run --no-project python tools/lint.py --format    # format_check
```

There is no build step, no runtime, no UI and no third-party dependency.

The runner collects every `unittest.TestCase` in `tests/` and in the
`test_*.py` files beside the `tally` package, and every module-level `test_*`
function of those modules; a test function with required parameters — or one
that is a coroutine, an async generator or a generator, which the runner
would call without awaiting or iterating — is reported as an error case, and
a test module that fails to import (whatever the failure: a missing module,
a syntax error, a name error) as an ImportError case, so `build/junit.xml`
holds every test of a run.

## Kill switch

The flags of the `tally` package (the interface `tally/flags.py`, the
definitions `tally/flags.json`) are turned off without a code change in one
of two ways:

1. Edit `tally/flags.json` and set the flag's entry to the value wanted —
   this is the applied change, and it survives a restart.
2. Export `TALLY_FLAGS` on the machine (a JSON object of key and value,
   `{}` meaning every flag off) — the override of tests and operators.

Either way the change takes effect at the next read, within 30 seconds
(`flags.kill_switch_seconds`), without a restart: no read is cached. The
runbook is validated by the same lint and format checks as the product
(`uv run --no-project python tools/lint.py`).
