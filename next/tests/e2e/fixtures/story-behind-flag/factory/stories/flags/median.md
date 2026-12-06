---
id: median
title: Which median the tally package serves
status: active
type: boolean
default: "false"
origin: new
story: S-1.01
lifetime: permanent
permanent_because: the sample keeps the old statistics surface readable while the median is rolled out
default_because: the off value serves the pre-median behaviour, NotImplementedError at the call, which every caller handles
---

The flag `median` is boolean: it decides whether `tally.stats.median`
serves the contract BC-1.01.001 (flag on) or raises
`NotImplementedError` (flag off). Reads go through `tally.flags.value`,
the one interface; the override variable `TALLY_FLAGS` carries a test's or
an operator's values, the definitions file `tally/flags.json` the applied
ones. Turning the flag off without a code change is the runbook's subject
(README.md, "Kill switch").
