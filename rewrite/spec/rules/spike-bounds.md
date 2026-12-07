---
kind: rule
id: spike-bounds
package: H8
sources: [hooks.md#2.10, hooks.md#2.11.6, hooks.md#2.3, BLUEPRINT.md#6, BLUEPRINT.md#5.4]
---

# spike-bounds

Bounds a spike runner ([[topic:spikes]]; the spike agent is [[agent:spike-runner]]): a spike runner
works only with an open ledger entry, inside its time box, starts no agent and does not finish
unrecorded. The admission store is [[record:spike-admission]]; containment is [[rule:write-scopes]]'
`own-worktree` (the [[table:path-classes]] computed class) and [[rule:read-walls]] under the asker's
walls. The ledger, the counts and the cached finding are the tool's ([[command:spike-open]],
[[command:spike-record]]).

| Registration | |
|---|---|
| Kind | gate |
| Runs on | any tool the hook matcher names called by a spike runner, its result call included; a file-writing tool or `Bash` by a caller whose row denies `holdout`; `Agent` and `Task` by any caller, to record who dispatched a spike runner; `SubagentStop`. A tool the matcher does not name is not seen |
| Result | `Block` |
| Fails | closed, except at stop — "a spike with no ledger entry or past its time box must not continue. A finish without a record is refused once; the second attempt is allowed and logged, so an agent is never trapped." |
| Relax | no — the rule does not tune; the time box's `minutes` is read from the ledger entry and defaults to the project configuration's `[spikes]` |

"The rule does not run on `SubagentStart`: a gate cannot be wired on an asynchronous hook, and
nothing orders it before the runner's first command." Pairing is made at `spike open`: a step's
runner carries a dispatched one's session id. Every check matches the runner by `agent_id`, never
by worktree; the worktree is recorded in the entry and is used for containment, not for identity.

## The bounds

### No work without an open ledger entry

Acts on every guarded tool call by a spike runner. The call's kind is read once: a `Bash` command
that is a `vsdd` call of one readable segment naming `spike open`, `spike close` or `spike record`;
a `Write` whose every form lies in the temporary region; a `Read` of the resolved target under the
plugin's `methods/` or `templates/`; the `StructuredOutput` result call; anything else is `other`.
The command is typed with the plain program name `vsdd` — an executable named `vsdd` at a path
(`/tmp/vsdd`, `./vsdd`) is `other`, since the grant would run whatever stands at that path.
Until the ledger holds an open entry for the runner, the passing calls are the opening command, a
`spike close`, the `Write` of the question or finding file — by the Write tool, every form of the
path in the temporary directory — the `Read` of its method file, and the result call, which a
runner whose `spike open` refused must be able to make. Everything else, `spike record` included,
is blocked `no_open_entry`: "the spike ledger holds no open entry for this runner." The grammar's
known forms outside are closed, for one ledger entry: the opening command spelled with a double
quote, `$`, a joiner or `sh -c` is `other`; a step's runner that types `--question-file` takes a
dispatch's admission.

### Time box (the `spikes.minutes` of the project configuration)

"The clock starts at the runner's first guarded call and runs for the `minutes` of its ledger
entry." The entry's `minutes` is the configuration key `spikes.minutes` at the opening
([[config:spikes]]); its row in [[table:limits]] names the hook as what enforces it, and
[[table:config-keys]] holds its default. The comparison is strict: more than `minutes` past the
first sight is over. Past the box,
the opening command, the method read and every other call are blocked `time_box_over` — "time box
over: record what you have", with the minutes and the hour the box ended; `spike record`, the
`Write` of the finding file and a `spike close` still pass, so the runner can comply, and the
result call is held by the finish bound below. `spike.timeout` is logged once, at the first
over-block.

### No nesting

"The rule blocks `Agent` and `Task` for the spike row", without reading the ledger: "a spike cannot
start a spike."

### Who asked

Acts on `PreToolUse` for `Agent` and `Task` by any caller whose row is not the spike row: a dispatch
of the spike row's agent records an admission — the session and the dispatching caller's agent type,
empty for the main session. A dispatch that starts no runner leaves its admission pending, and the
session's next spike runner is given that dispatcher's walls too. A dispatch another rule blocked
records nothing; that only spares a write, whatever the row order — by the pairing below a
dispatch recorded though another row blocks it only adds walls.

`vsdd spike open --question-file` pairs the runner: it takes the session's oldest unclaimed
admission and is given the dispatcher type of every admission that was unclaimed while that one
was, in file order, each once. A stale admission only adds walls. A third source is the run record
of a `spike` run, whose asker is the main session.

The asking step of a workflow step's runner is the hook's, never the runner's word (finding
`WR-registers-spikes-14`): once, at the runner's first guarded call, the rule reads the platform's
step journal. The payload carries the main session's transcript, and the session folder is that
path without `.jsonl`; the journal is the `journal.jsonl` of the one `subagents/workflows/<run
id>/` directory below it that holds the step's transcript `agent-<agent id>.jsonl` — none or
several name no run directory, and nothing is read. The line of type `started` whose `agentId` is the
payload's carries the label, in the shipped step form `spike <n> <run>: <step key or the
question's first 48 characters>` ([[topic:prelude-run-spike]] states the form once); read by
`^spike (\d+) (\S+): (.+)$`, a label whose key is a step key
(`<workflow>/<subject>/<name>.<attempt>`) records an admission of that agent with `step` set to
the key and `run` set to the label's run id. A question label records no admission. A label that
begins `spike ` and is neither the step form nor the named form `spike open|close <name>` is not
passed over in silence: `spike.label_unread` is logged, so a drift between the label's writer
and its reader is loud on the event log and named by a problem row of `vsdd status`; the
opening is not refused on it, because a legitimate
runner opens with the step and the run its own prompt gives.
`spike open --step <key>` naming another step than a recorded admission is refused
`asker_mismatch`, and an opening whose `--run` differs from an admission's run is refused too,
whether or not it names a `--step` — the label
carries vsdd's own run id, the prelude puts the same id in the label and in the opening's
`First run:` line, so a legitimate runner's two ids agree. The rule reads the opening's flags from
the command's words with its own reader, held to the parser vsdd runs the same words through by a
differential test: whenever that parser accepts an opening, the reader gives the same `run` and
`step` (finding ORCH-59).
The journal is an undocumented platform file: a missing or unreadable file, a
missing line or another shape is no error and no block; the runner then keeps today's reading, an
admission with no step.

### No finish without a finding

The finish is one function for the runner's result call and for its `SubagentStop`; the stop acts
only when the entry's asker is `dispatch` — a step's runner is held by its result call, which the
platform retries after a refusal, while a refused stop holds an agent that returns text. The entry
is recorded when its verdict is set, or when a named entry carries a `sessions` line of this agent
that `spike record --increment` wrote — the line carries the mark the increment writes, so it is
newer than this agent's open or attach. Every `vsdd spike open --name` writes this runner's sessions
line, the open that creates the entry and the attach to one another session opened alike, so a named
runner's first finish is refused `finish_unrecorded` until an increment is recorded.
An unrecorded finish is refused once — `finish_unrecorded`, "run `spike record` first" — and the
note is written before the block, so a kill between the two leaves the next finish passing. "Refused
once" is the record's own note or `stop_hook_active`; the second finish is let through and
`spike.stop_unrecorded` is logged with the ledger id, so a runner is never trapped. A fault of the
measurement at a stop is the same pass and the same event, with the error.

## Faults

The codes, and what each says: `no_open_entry` and the opening command as the remedy;
`time_box_over` and the record command, `--increment` for a named entry; `finish_unrecorded`;
`no_nesting`; `runner_unidentified` ("this call carries no agent id or no session id.");
`ledger_unreadable` ("the spike ledger cannot be read."; the entry's time box no integer of one
or more is unreadable too; for a write into a kept worktree while the walled place cannot be read,
"the spike ledger cannot be read, so every kept worktree is walled; <path> is in one.");
`store_unavailable` ("the spike admission store cannot be used.";
busy: make the same call again; corrupt: a person deletes the file; full: start a new session.);
`asker_mismatch` (the step journal names another step, or another run); `walled_worktree`
("<path> is in the kept
worktree of walled spike <id>; <row> is denied holdout.", "This wall is locked. Work from the
finding you were given, or return blocked and say what you need.").
A policy table that does not
load raises `policy_invalid` for this rule like for every rule.

## Exemption

`ctx.in_spike` is defined in [[topic:rule-model]]. Rules declared `spike_exempt` are skipped when it
is true: [[rule:tests-first]], [[rule:artifacts]] and [[rule:purity-advice]]. The safety rules, the
walls and [[rule:gate-guard]] still apply inside a spike.

## Containment

So that nothing leaves a spike except through the pipeline:

- **[[rule:write-scopes]]**: the spike runner may write only its own worktrees and `tmp`. Which
  worktrees those are is the computed `own-worktree` class of [[table:path-classes]] — the worktree
  that holds the caller's working directory and, for the spike row alone, the worktree its open
  ledger entry records and the linked worktree git's two pointer files name around the working
  directory — never the main checkout. A linked worktree is known by git's two pointer files,
  anywhere inside the project but the state directory. The agent file's `isolation: worktree` makes
  the normal case work.
- **[[rule:bash-git]]**: the spike runner's row grants no push, no merge and no pull request.
- **[[rule:read-walls]]**: the spike row's `read_deny` and the `read_deny` of the runner's ledger
  entry are one judgment. The entry's classes come from the hook-written record, never from an
  argument the runner types, so a spike cannot be used to read around a wall. The cached-finding
  rule completes it: `spike open` returns an earlier finding only to an asker whose deny set the
  earlier entry's `read_deny` covers.
- **The walled worktree.** For a caller whose row denies
  `holdout`, the worktree a walled spike's entry records is in the class `holdout`:
  [[rule:read-walls]] answers a path at, below or above it as it answers `.factory/holdout`, and
  names the spike by its id. What that page states as its limit for `Bash` holds here too. The
  spike's own runner keeps the worktree. A write there by such a caller is `walled_worktree`. While
  the ledger's walled place cannot be read, every directory of `.claude/worktrees/` and every spike
  worktree of `.worktrees/` is read so, but the caller's own. A story or integration worktree is
  never walled.
- **No relay.** Every agent except the spike runner and the clerk has the Agent tool, limited to
  the spike runner, and asks for itself; nobody runs a spike "on behalf of" a walled reviewer.

The spike protocol and its limits are [[topic:spikes]].
