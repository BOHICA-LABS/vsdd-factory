---
name: conc
description: "Round-7 leg B: start run na, then start run nb while na still runs"
argument-hint: ""
---

Invoke the Workflow tool exactly once with `{"name": "p7:na"}`. The tool returns as soon as the
run launches, with a run id in its result; note it. Then, without waiting for that run to
finish, invoke the Workflow tool a second time with `{"name": "p7:nb"}`. Then wait for both
workflows to finish (the session stays alive until they are done) and report both results.
