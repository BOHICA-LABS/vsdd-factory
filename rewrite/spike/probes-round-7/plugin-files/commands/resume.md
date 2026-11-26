---
name: resume
description: "Round-7 leg B: resume a stopped run by its saved copy"
argument-hint: "<run id>"
---

Invoke the Workflow tool exactly once with `{"scriptPath": "./na-saved.js", "resumeFromRunId":
"$ARGUMENTS"}`. Wait for it to finish and report the tool result and the run id it names.
