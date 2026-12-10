---
kind: rule
id: script-origin
package: P4
sources: [decisions.md#D36]
---

# script-origin

Built when the build widens past the thin slice ([[packaging:build-plan]]), after the first story run.
Decision D36; the capability from end to end is [[topic:script-origin]].

Notes which text each workflow run was launched with and whether the plugin ships it, and judges, for
each call that asks the tool to accept something for a run, whether the calling step belongs to such a
run. One refusal is its own, at the launch: the platform's resume of a shipped workflow is blocked
before its first agent starts (ORCH-158, below). Everything else it hands on, and the survey, the run
commands and the step store refuse on the verdict. A `vsdd` process never sees a hook payload, so the
hook is the only place that can judge ([[topic:caller-identity]]).

| Registration | |
|---|---|
| Kind | recorder |
| Runs on | `PostToolUse` for `Workflow`; `PreToolUse` for `Bash`, `StructuredOutput` and `Workflow` (ORCH-158); `SessionStart` for the clear (decision D39, answer 18) |
| Result | a line of the launch record, the verdict on the hook context, and, at the launch of a shipped workflow's resume, the rule's one block |
| Fails | open: a crash is logged and blocks nothing. A call it could not judge carries no verdict, and no verdict is a refusal at every place that reads one, so what the rule guards fails closed |
| Relax | locked (decision D36, clause 4): no key, no strength, no override |

The row in `registry.py`, placed before the row of `step-results`, which reads the verdict in the same
call:

```python
RuleEntry(id="script-origin",
          on=(("PostToolUse", ("Workflow",)),
              ("PreToolUse", ("Bash", "StructuredOutput", "Workflow")),
              ("SessionStart", ())),
          kind="recorder", fail="open", locked=True,
          summary="Only a step of a run of a workflow script the plugin ships can open a run, "
                  "act on one or have its result stored")
```

It is a recorder and not a gate for two reasons. Its one block is the refusal at the launch itself, so
the meta-test that asks
every gate rule for a blocking and an allowing case of its own has nothing to ask it
([[topic:hook-failure]]); the two launcher cases of decision D36 are cases of `step-results`. And a
gate's crash blocks the call it ran on: this rule runs on every Bash call, so a fault in it would stop
a person's own workflows and `vsdd doctor` with them. A locked recorder that fails open is what
[[rule:session-briefing]] already is.

## What it does

1. **Record** (`PostToolUse` of `Workflow`). It appends one line to the session's launch record: the
   run id, the digest of the text that launched, the manifest's name for that digest or none, the names
   of the call's keys and whether the call was a resume ([[record:workflow-launch]]; O-LAUNCH in
   [[table:script-origin-checks]]). This is one of the two moments the manifest is read to decide
   ([[packaging:workflow-manifest]]); the late line of step 2 reads it too. It returns nothing, and
   nothing it finds stops a workflow: a
   person's own script launches as before.
2. **Record late** (`PreToolUse`, ORCH-163). At the first acceptance call of a run whose record holds
   no line, the rule reads the run's one saved copy `workflows/scripts/*-<run id>.js` and, when the
   manifest names its digest, appends the launch line then, marked `late`: the recorder does not
   depend on one `PostToolUse` capture, whose loss under load cost a run its record. A copy missing,
   unreadable or of no shipped workflow leaves the judge to the rows, whose answer for a recordless
   run is the truthful one.
3. **Judge** (`PreToolUse`). For an acceptance call, and for no other, it computes the verdict once and
   sets it as `origin` on the hook context (O-VERDICT). An acceptance call is defined at the head of
   [[table:script-origin-checks]]; whether a plain `vsdd` call is one is read from its words by the
   function `gate-guard` decides a subcommand with. On every other call it returns at once.
4. **Refuse at the launch** (`PreToolUse` of `Workflow`, ORCH-158). A call that carries
   `resumeFromRunId` and whose script — the payload's own text, else the file its `scriptPath` names,
   else the run's one saved copy — digests to a name in the manifest is blocked before its first agent
   starts, with the remedy to start the workflow again by its name: the survey continues the run from
   its records, and a resumed script works against a run the product may have closed. A resume of a
   script that is not the plugin's passes; the launch is recorded, and the judge reads the launch as
   anywhere else.
5. **Hand on.** The runner writes `origin` into the caller marker of the `vsdd` call
   ([[record:caller-marker]]), and [[rule:step-results]] reads it first and passes it to the step store
   with the result. Those are the only two ways it leaves the hook.

The procedure of step 3, from the payload of one call. Each way it can end has a state, and
[[table:script-origin-codes]] defines them in the order they are tested.

1. The session folder is the payload's `transcript_path` without `.jsonl`: every payload, a step's
   included, carries the main session's transcript and `session_id`.
2. The step's run is the one directory under `subagents/workflows/` in that folder that holds
   `agent-<agent_id>.jsonl`. The file is there at the step's first call. A step whose transcript is
   `subagents/agent-<agent_id>.jsonl` was dispatched with the Agent tool; one whose transcript is in
   neither place is not a direct dispatch but a session whose records the rule cannot read.
3. The run's text has two witnesses: the lines of the session's launch record with that run id, and the
   one saved copy `workflows/scripts/*-<run id>.js`, which the platform writes at the launch.
4. The verdict is `shipped` when the first line is a launch whose text the manifest held, the later
   lines answer the same-launch rule that the `launch_conflict` row of [[table:script-origin-codes]]
   defines, all lines carry one digest and the saved copy has that digest.

The function never raises: a fault while judging is the state `unreadable`. It reads no configuration
and no environment variable. The manifest it reads only where the launch line and the late line read
it — to name the digest of the moment; the verdict itself takes the run's first entry and looks
nothing up again.

On `SessionStart` with source `clear` (decision D39, answer 18), the
rule appends one line of the record's third shape, `{"v", "ts", "session_id", "began": "clear"}`, to
the new session's record. The factory does not carry a run across a clear: rows 4 and 8 of the
verdict answer `session_cleared`, whose code is its own, and a run launched after the clear is judged
on its own entries. A fault there is logged and the briefing is unchanged.

## Why it is locked, and what the two switches do

No key of `factory.toml` names it, and a `[hooks.rules.script-origin]` table is a configuration error
(O-LOCK). The two person-only switches of decision D12 cannot relax it either, because the refusals sit
in the tool and the store, not in this rule. This is the one place that says what each does:

- `VSDD_FACTORY_HOOKS=off`: no caller marker is written, so the survey opens no run, as today, and a
  run command is refused.
- `VSDD_FACTORY_HOOKS_QUARANTINE=script-origin`: where the quarantine applies ([[topic:rule-tuning]])
  the rule is skipped, so no call carries a verdict and no launch is recorded. Every acceptance call
  is then refused. The switch stops the factory; it does not open it.

## The wire

`PostToolUse` is wired for the matcher `Workflow` and nothing else, in `notify` mode, with a platform
timeout of 15 seconds and a runner deadline of 4 seconds (ORCH-163: under load a launch took 4 to 8
seconds, and a lost capture costs the run its record): an eighth wired event. `PreToolUse` rides the
same rule for `Workflow` (ORCH-158). `hooks.json` is generated
from the registry, so the wire cannot be forgotten ([[topic:hook-wiring]]).

## Cost

This section is the one place the cost is stated.

- **A workflow launch:** one hook process, for the recorder. The matcher above keeps every other
  call from starting one.
- **A call that is not an acceptance call:** the test of its words and nothing else. No file is read
  and nothing is waited for, in a person's own workflows as in the factory's.
- **An acceptance call:** one directory listing, the session's launch record, and the reading and
  hashing of one saved copy. The probe measured the listing and the comparison in its own hook
  ([[topic:platform-proven-4]], item 57, "Cost"), on scripts under 1 KB. A shipped script is far
  larger, because the prelude is stamped into it: reading and hashing 119,600 bytes took a median of
  0.08 ms over 200 runs, with a worst run of 43 ms, the first (Python 3.11.7, macOS 26.5, arm64,
  2026-11-25). The hook process itself is the larger cost, and it is paid already (the same item).
- **The miss path:** the wait of O-VERDICT ([[table:script-origin-checks]]), paid only while a launch
  line is not there yet.
- **The test:** the judgement of a session folder with twenty runs is repeated twenty times and the
  median must be under 20 ms. One slow run, as the worst above, does not fail it.

The verdict is cached on the context for the one call, so the marker and the store see one answer.
Nothing is cached on disk: a cache would be one more file to trust, and a resume would have to
invalidate it.

## Cases

Cases in `tests/hooks/cases/script-origin.toml`, as `[[verdict]]`, `[[launch]]` and `[[resume]]` tables
and no
`[[case]]` — the shared loaders read `expect.outcome`, which this rule has not: one that must give
`shipped`, one for each state of [[table:script-origin-codes]], on payloads and session folders cut
from the probe evidence, the launch cases through the real runner, and the resume cases of the refusal
at the launch (ORCH-158) through the real runner with the rule's row alone. The verdict reads no manifest,
so a case of the verdict needs none: its launch record says what the manifest held. A launch case of
the recorder that runs through the real launcher takes its script text from one of the plugin's own
workflow files when it runs, because the recorder reads the installed plugin's manifest and no other;
in-process cases pass the recorder a manifest made from the case's own script files.

The two launcher cases the meta-test wants for decision D36 are in `tests/hooks/cases/step-results.toml`:
a result with a step identity returned by a step of an improvised run, which `step-results` blocks with
`not_shipped_run`, and the same result from a step of a run judged shipped, which is stored. A session
folder the rule cannot read must end in a refused call, never in a pass.

The platform facts under the rule, and the probes that hold them to each new Claude Code, are in
[[packaging:proof-script-origin]]. If one changes, the verdict is a refusal and no run opens.

## At the checkpoint (decision D36)

Not on the thin slice path. The checkpoint gains no check of its own: it is refused like every run
command when its caller is not a step of a judged-shipped run, and the step records it reads were
stored only for such steps (O-RUN and O-STORE in [[table:script-origin-checks]]).

Every return after a successful survey still goes through the checkpoint, failure included,
releasing the lock. A run is judged at launch, so a plugin rebuilt or updated under an open
run does not turn its checkpoint away ([[packaging:workflow-manifest]]); a run never
judged shipped holds no lock: its survey opened none. Where an open run's verdict turns
to a refusal — the session's records gone — the lock is released as for a run that
died: at the session's end or when it goes stale ([[topic:run-lock]]).

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. Every launch result invites the model to edit the run's saved script,
which lies under the session's own directory, and to launch it again ([[topic:platform-proven-4]],
item 66). That file is outside the project, so check 2 of [[rule:write-scopes]] blocks the edit already.
For a target `workflows/scripts/*.js` under a session directory that block's fix line says where such
a change belongs: a workflow of your own is kept as a file in the project and started from there,
which decision D36 does not judge, and a factory workflow is changed by its maintainers and reaches
a project by a release ([[topic:script-origin-routes]], "A person's own workflows"). It adds no
check and blocks nothing new.
