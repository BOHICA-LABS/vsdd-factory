---
kind: topic
id: status-report
sources: [state.md#2.7, BLUEPRINT.md#5.2]
---

# The status report: computed, not stored

There is no status file. `vsdd.state.status(root)` computes the object
below from the records each time it is asked: `factory.toml`, the lock, the driver flag, the open cycle's
`cycle.json`, its closure records and open decisions, the spike ledger's open named entries, `notes.json`,
and then the route ([[table:routes]]). That is tens of small file reads and no subprocess, a few
milliseconds, well inside the eight seconds the briefing is allowed. `vsdd status --json` ([[command:status]])
prints it, and the briefing ([[topic:briefing]]) renders it, so the two cannot disagree, and nothing can be
stale or missing. Notes, the one part that is not derived, live in the tracked `.factory/notes.json`
([[record:notes]]). `next` is the object `{kind, command, args}` of the pipeline design's workflow result.
The object holds only what the briefing prints and what the hook rules test.

```json
{
  "schema": 1,
  "updated": "2026-11-26T16:40:00Z",
  "project": "acme-api",
  "cycle": {
    "id": "auth-sso",
    "kind": "feature",
    "title": "Single sign-on for the admin console",
    "opened": "2026-11-23",
    "units": { "spec": "closed", "plan": "closed", "verify": "open" },
    "waves": { "W-01": "passed", "W-02": "open" },
    "wave": { "id": "W-02", "stories": 5, "delivered": 3, "blocked": 1 }
  },
  "decisions": [
    { "id": "finding.S-7.04", "kind": "finding", "question": "Waive or direct: lockout counter race",
      "packet": ".factory/cycles/auth-sso/decisions/finding.S-7.04.md" }
  ],
  "spikes": ["uv-startup"],
  "others": [],
  "requests_queued": 0,
  "driver": { "state": "on", "at": null },
  "next": { "kind": "workflow", "command": "wave", "args": {} },
  "notes": [ { "at": "2026-11-26T16:40:00Z", "text": "PR 41 needs the staging secret before it can merge." } ]
}
```

| Field | Meaning | Limit |
|---|---|---|
| `schema`, `updated`, `project` | Format version, when it was computed, project name | |
| `cycle` | The active cycle, or `null` | One |
| `cycle.units` | State of each non-story unit: `open`, `closed`, `blocked`, `failed` | One entry per workflow |
| `cycle.waves` | Gate status of each wave: `open`, `gating`, `passed`. A wave is `passed` when its wave closure is closed, `gating` while that closure stands open, `open` with none yet; `passed` is the only passing value. | 60 waves |
| `cycle.wave` | Counts for the open wave: a blocked story counts as delivered. A fix story the open wave admitted and delivered is counted only where this clone holds the admitting wave run's record (run records are local) | |
| `decisions` | Open decisions: identifier, kind, one line, packet path | 12 listed, then a count |
| `spikes` | Open named spikes | 8 |
| `others` | One line each for a second cycle in flight (a critical fix), with its qualified decision identifiers | 3 |
| `requests_queued` | How many change requests wait for the cycle to close | |
| `driver` | Whether the driver is `on`, `paused` (and at which decision) or `off`, and in which session | |
| `condition` | The project's condition, one of the five of [[topic:state-directory]] | |
| `running` | The live run the first non-stale lock entry holds: run, workflow, subject, started, session; `null` with none | One |
| `locks` | Every entry of the run lock, each with `stale` and `stale_at` computed | |
| `stories` | The open wave's stories with their positions from the story ladder | 30 listed, then a count |
| `problems` | What is wrong, each with the command that fixes it: an unreadable record, a section that raised (`section_failed`), a stored state push that is not quiet (`off`, `no_remote`, `synced`, `team`), and the checks' findings | Each carries `code`, `text`, `fix`; a problem may carry `detail` and `rule`; the spike_label_unread row also carries `labels` and `more` |
| `decisions_more`, `stories_more`, `problems_more` | The entries `_fit` dropped when the object passed its byte bound: stories first, then problems, then decisions | |
| `next` | The object `{kind, command, args}` from the route table. `kind` is `workflow`, `human` or `done`. For the second of two open cycles `args` carries `cycle`. An open story-less merge of the standing cycle is `human` naming it, its ids in `args.decisions` (ORCH-43). The briefing renders it as text | The rendered text is at most 200 characters |
| `notes` | Free text a person asked to keep, through `vsdd note` ([[command:note]]) | 5 entries of 200 characters; the oldest is dropped |

The lists are shortened so that the rendered object stays under 8,192 bytes.

A section's counted lists give first: while the object is over the bound, the longest list that stands
beside its own `<name>_more` counter — inside a section's object or at the top level — loses its last
entry and the counter rises; only when no such list holds an entry do `stories`, then `problems`, then
`decisions` shorten (a design ruling of wave 4, RESOLUTIONS-state P7; finding ORCH-415). The bound is the
printed object's: the keys the command adds (`error`, `repairs`, `wave`) are in the object when it is
fitted the last time.

## The problems the sections read

Three problems come from the section rows' file reads, each with its `code`, `text` and `fix`; a problem may
carry `detail` (a subprocess fault's full text) and `rule` (the rule-errors row's rule id), and the
`spike_label_unread` row carries `labels` (at most 5 printed labels) and `more` (the count behind them).

- `spec_stale`: the latest `spec` decision is stored `approved` and reads `stale` — the specification
  changed after the approval. The decision read is the one the next survey opens: with one cycle open,
  that cycle's own latest `spec` decision (the standing decision the cycle's own evolve left stale is
  the cycle's work, which the cycle's own decision approves — ORCH-198); with none open, the
  project's latest. "the specification changed after decision <id> approved it; the next survey opens
  that decision again, or undo the change", fix `vsdd survey feature` for a feature cycle, `vsdd
  survey spec` otherwise.
- `rule_errors`: a rule with `RULE_ERROR_REPEATS = 3` or more `rule.error` events in the two newest
  daily event files — one failure is the block's own message, three are a pattern. Each rule's events
  are ordered by `ts`: "the rule <id> failed <n> times since <the oldest counted day>: its last error
  was <the newest event's detail, control characters collapsed, 120 characters>". The problem carries
  `rule`, the rule id, beside `code`, `text` and `fix`, and the briefing reads it there (the one line
  naming the rules). The fix is the
  `rule_error` block's own Instead: line, from the one home in the hook runner
  ([[topic:hook-failure]]): "Code with VSDD_FACTORY_HOOKS_QUARANTINE=<rule> set and report the fault.
  Restart Claude Code afterwards." The briefing adds one line naming the rules. An event line that is
  no JSON object, a `rule.error` whose `rule` is no rule id and one whose `ts` is no event stamp
  ([[topic:event-log]], the one grammar) are skipped; only counted events' text, collapsed over the
  composed problem, reaches the briefing; the events feed a
  notice, no grant.
- `spike_label_unread`: a `spike.label_unread` event in the two newest daily event files carries a
  label of a form the spike-bounds rule cannot read. The text is "the spike-bounds rule cannot read
  <n> spike labels: " (<n> of 1 reads "1 spike label"), naming as many of the first five printed
  labels as fit, each in double quotes with an inner double quote printed as a single one, labels
  that print alike named once and counted once, a label of blanks alone said "(a label of blanks
  alone)", each cut at 120 characters with its length said, then "; and <k> more";
  `Problem: <text> Fix: <fix>` together is at most 400 characters as the briefing prints it, and the
  first label is always named, cut to no fewer than 24 characters with its length said; only an
  events path of about 125 characters or more beside a long first label passes 400, by that excess.
  The fix is "update the vsdd-factory plugin; until its label reader knows this form a spike runner
  is not held to the step and run it was sent for (events: <the directory>)". The row carries
  `labels` (the printed labels, at most 5, without the marks) and `more` (the count of the printed
  forms behind them). The briefing's one line for the row is its `Problem:` line.

## Who writes what the report is computed from

Nothing writes the report. The records it reads are written only by `vsdd`, at these points.

| Moment | Command | What it writes | Run by |
|---|---|---|---|
| A workflow starts | `vsdd survey` | The run record and the lock; a cycle record when a request starts a cycle | The clerk step that opens every workflow |
| A workflow ends | `vsdd checkpoint` | Closure records, decision records and packets | The clerk step that closes every workflow |
| A story merges, a wave gate is measured | `vsdd story deliver`, `vsdd gate wave` | The story's or the wave's closure record | A clerk step |
| A person settles a decision | `vsdd decide`, called by the hook runner when the person types `/vsdd-factory:decide`, or by the person in a terminal | The decision record, and nothing else | The hook runner or the person; never an agent |
| A cycle opens | `vsdd checkpoint brief`; the checkpoint of `discover` in assess mode (the same code); `vsdd survey feature`; `vsdd story new-fix --maintain` when it is about to write fix stories and no cycle is open | `cycle.json` | A clerk step, or the main session for the brief |
| A change request's route is derived | `vsdd feature route` | The `route` field of `cycle.json` | The architect, as the last act of its delta step |
| A cycle closes | The `release` checkpoint | The close fields of `cycle.json` | A clerk step |
| A named spike opens or closes | `vsdd spike open --name`, `vsdd spike close` | The ledger entry | The spike runner |
| A person leaves a note | `vsdd note '<text>'` | `notes.json` | The main session, on request |

The pipeline design runs one cycle at a time; a critical fix is the only second line of work, and the report
has room for it in `others` ([[topic:cycles]], [[topic:hotfix-cycle]]).

## Team use (decision D33; built when the build widens)

The status object gains `work_claims` and `sync`; what they hold is in [[command:status]].
