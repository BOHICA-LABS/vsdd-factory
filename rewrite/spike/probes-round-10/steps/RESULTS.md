# Results of the steps group, round 10

2026-11-27, Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64), load 454 to 556, permission
mode `default` throughout, flags as `COMMANDS.md` records. Four legs, each with the repetitions the
load warrants; eight sessions, $2.01.

## Corrected by the check

The independent check (`../CHECK.md`) holds over this file. What it corrects or narrows, with its
section, so the reader is sent there:

- **P10-13 (CHECK.md sections 1–3):** the three answers stand (no, no, no — rerun), but the
  consequence drawn below is wrong: the label is on disk during the run — the step journal
  `subagents/workflows/<run id>/journal.jsonl` gains a `started` line (`agentId`, `label`) and
  `agent-<agent id>.meta.json` holds the label as `description`, both present at each step's first
  `PreToolUse` (4 of 4); at `SubagentStart` the first step's line was not yet written (2 of 2). The
  record file itself still appears only at the run's end (22 to 112 ms after the last `SubagentStop`).
- **P10-4 (CHECK.md sections 1–3):** the answer is no, not "partly": the platform's documented source
  (`budget.total`, the turn's `+500k`-style target) was tried by the check and is null on 2.1.332
  whatever the input; the runner launches every run with `total: null`.
- **P10-5 (CHECK.md section 2):** both completed runs ran a script copy the session's model had edited
  after `wid.js` failed — a deviation the runs did not report; and the cap is
  `min(16, available CPUs - 2)` per workflow (the Workflow tool's description), not an observation of
  twenty queued steps alone.
- **P10-6 (CHECK.md sections 1–3):** one valid run (`schem2`; the first `schem` prompt is voided in
  `COMMANDS.md`), and the two keys came from the prompt, not a method file — "the repetitions the load
  warrants" above covers P10-13, P10-4 and P10-5 only.

## Answers owed first: P10-13 (two runs, each two steps)

**No, on all three questions, in both runs.** A workflow step's run record is not readable when the
step runs, and the `SubagentStart` payload carries no label.

- **Is the step's entry (`agentId`, `label`) in `workflows/wf_<run id>.json` at its `SubagentStart`?**
  No — the file does not exist yet. Log line (admA-events.jsonl, 18:59:25.842Z, event
  `SubagentStart`, `agent_id a3ef448a…`): `"runrec_at_event": {"workflows_dir_entries": ["scripts"],
  "records": []}` — the session folder's `workflows/` holds only `scripts/`, no `wf_*.json`.
- **Is it there at the step's first `PreToolUse`?** No. Log line (admA-events.jsonl, 18:59:29.214Z,
  `PreToolUse` `Bash` `echo ADM-STEP-ONE-OK`, `agent_id a3ef448a…`):
  `"runrec_at_event": {"workflows_dir_entries": ["scripts"], "records": []}`. Every sampled instant
  through the run says the same: `PostToolUse`, the `StructuredOutput` `PreToolUse`, and `SubagentStop`
  all saw `["scripts"]` only, in both steps of both sessions.
- **Does the `SubagentStart` payload itself carry the label?** No. Payload keys, logged whole
  (admA-events.jsonl 18:59:25.842Z): `session_id, transcript_path, cwd, prompt_id, agent_id,
  agent_type, hook_event_name` — no label, and no value in the payload equals the step's label
  (`spike 7: probeKey` / `controlLabel two`).

The entries the mechanism orders 9.3 wants to read do exist — after the run. Both sessions' folders
hold their `wf_*.json` once the run ended (`run-records-after.json`): `agentId a3ef448a…, label
"spike 7: probeKey"`, `agentId af6ca502…, label "controlLabel two"`, states `done`. Bracket: admA's
last in-run sample is 18:59:41.047Z (still `["scripts"]`), the file's mtime is 18:59:41.073Z, and the
record's own `timestamp`/`durationMs` put the run's end at 18:59:41.071Z — the record is written
once, at the run's end, about 26 ms after the last `SubagentStop`. During the run the only
label-bearing file is the saved script under `workflows/scripts/`, present from before the first
`SubagentStart`; it binds no `agentId` to a label.

Unnumbered text for the platform record (item after 99 of platform-proven-7): "Inside a running
workflow the session folder's `workflows/` holds only the saved scripts; the run record
`workflows/wf_<run id>.json` is written once at the run's end — observed 26 ms after the run's last
`SubagentStop` — and does not exist while any step runs. A step's `SubagentStart` payload carries
`session_id`, `transcript_path`, `cwd`, `prompt_id`, `agent_id`, `agent_type` and nothing else: no
label. Two runs, two steps each (probes-round-10/steps/P10-13/)."

Consequence for order 9.3 (as its probe line asks): the hook-side mechanism it defines — read the
label of the entry whose `agentId` is the payload's agent id in the run record, at the
`SubagentStart` or at the first `PreToolUse` — cannot be built on this platform version: the record
does not exist while the admitting hook runs. The row's no-side follows: the step key reaches
`spike-admission` only the other way (a clerk step recording the admission from the script's own
text, a new command, for the user to decide). One refinement the evidence adds: not even a
SubagentStop- or run-end-time reader of the run record can serve the design's `spike open` ordering,
because a runner opens its spike while the run is still going — the record appears after every step
has stopped.

## P10-4 — does a workflow script see `budget` with `total` and `remaining()`? (two runs)

**The object exists with those members; with session-level caps its values are null and Infinity, so
a token floor read from it never fires.** Facts string, from both runs' run records
(P10-4/bud-bud2-run-records.json), verbatim: `"OP=object TOT=null REM=Infinity KEYS=[\"budget\"]"` —
`typeof budget` is `object`; `budget.remaining()` is a function that returned `Infinity`;
`budget.total` is `null`; of `globalThis`'s own names, `budget` is the only one matching
`budget|credit|token|usage`. Run 1 carried `--max-budget-usd 1`; run 2 `--max-budget-usd 0.05` and
its session envelope is `error_max_budget_usd` — a cap that demonstrably governed the session still
left the script's `budget` at null/Infinity.

Unnumbered text: "A workflow script sees a global `budget`; `typeof budget` is `object`,
`budget.total` was `null` and `budget.remaining()` returned `Infinity` in runs whose sessions carried
`--max-budget-usd 1` and `0.05` (the latter stopping the session on the cap). Not shown: a source of
finite values — no Workflow-call or script-level budget key was varied (probes-round-10/steps/P10-4/)."

## P10-5 — how many steps does one `parallel()` run at once; are twenty writing steps refused?

**Twenty steps in one `parallel()` all ran, none refused; peak concurrency 14, in both runs.** From
the run records' own per-entry stamps (P10-5/wid-run-record-progress.json; each entry's `startedAt`,
`durationMs`): run 1 twenty entries, max overlap 14, all `done`, returned count 20, span 79.8 s; run
2 the same, max overlap 14, span 56.4 s. Twenty files `wid-1.txt` to `wid-20.txt` with
`WID-CONTENT-<i>` sat in the project root afterwards. No refusal, no error, no batching message
anywhere in the hook log.

Unnumbered text: "One `parallel()` over twenty agent steps that each write a file ran with peak
concurrency fourteen, all twenty `done`, nothing refused and no batch message, twice (probes-
round-10/steps/P10-5/). Not shown: a wider pool's ceiling — the platform may hold more than twenty;
fourteen is what twenty queued steps drew."

## P10-6 — does a step whose schema leaves `data` an open object return the keys its prompt names?

**Yes.** With the result schema constraining `data` only to `{type: "object"}`, the step's
`StructuredOutput` call carried, logged at `PreToolUse` (P10-6/schem2-structured-output.jsonl,
19:05:27.122Z): `"data": {"key_alpha": "ALPHA-MARKER-310", "key_bravo": "BRAVO-MARKER-310"}` — both
prompt-named fields, verbatim. The run record's returned result holds the same object
(P10-6/schem2-run-record.json): nothing stripped the unnamed keys and nothing refused the call. D13
stands: `feasibility`, `clones_required`, `port_candidates` can stay untyped and be read with a type
test. Not shown: a schema that narrows `data` to named properties (no leg needed it).

Unnumbered text: "A step whose schema leaves `data` an open object returns the fields its prompt
names: the `StructuredOutput` call and the run record's result both held the two named keys with
their verbatim values; the open object neither strips nor refuses them (probes-round-10/steps/P10-6/)."

## What was not shown, per leg

- P10-13: a run with more than two steps (the one-write bracket rests on a two-step run, twice); a
  resumed run's record behaviour.
- P10-4: every source of a finite `budget` (session `--max-budget-usd` was shown not to feed it; a
  Workflow-call budget key was not varied because none is documented).
- P10-5: pools above twenty steps; whether the width ceiling of fourteen is a constant, a machine
  artefact, or elastic (two runs agreeing on fourteen is the whole observation).
- P10-6: narrower `data` schemas; a step whose prompt names a field the schema also names (out of the
  row's question).
