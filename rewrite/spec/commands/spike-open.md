---
kind: command
id: spike-open
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#6, pipeline.md#2.8]
---

# `vsdd spike open`

Opens a spike ledger entry after establishing who asked and checking the limits; with `--name` opens or
attaches to a named spike.

## Syntax

One of: `--run <id> --step <workflow>/<subject>/<name>.<attempt>` (inside a workflow); `--run <id>` (the
`spike` workflow); `--question-file <path>` (a dispatch with the Agent tool). Optional: `--name <name>` for
a named spike, `--ref <commit>`, `--asker-type <type>`. `--name` takes `--run` alone.

## What it does

The "Open" step of the spike protocol ([[topic:spikes]]). "Takes the runner's agent id and working directory
from the caller marker. Takes the question and the asker's agent type from a hook-written record: the stored
`needs_spike` step record of the named step; the run record; or the admission the hook recorded for the
dispatch. `--asker-type` is a cross-check only, and a mismatch is refused. Refuses when no asker can be
established" ([[topic:caller-identity]], [[record:spike-admission]]).

The asker is the step key, `spike` (the run entrance) or `dispatch`; a step key's unit is its first two
segments. The asker's type is the name of its wall table row, several admissions joined by `+`; a dispatch
by the main session has the asker type `main`, the row's name. `open` and
`record` take the runner's agent id from a caller marker carrying one; the main session's marker is refused.
`close` needs a marker only. A spike is walled when any type of its asker may read `holdout`; it is walled
from its opening and never moved, and its entry is written at the second place of
[[artifact:spike-ledger-entry]]. A spike in a hub is refused until the hub exists.

Earlier findings. "It returns an earlier finding for the same question in the same unit (matched by a hash
of the normalised question) only when the earlier runner worked under walls at least as strict as this
asker's" — the covers rule of [[artifact:spike-ledger-entry]], never with `--name`. The re-ask of a step
whose own unit's `blocked` decision was settled `open-spike name=<name>` — asked in a later run, the run
that met the limit ended — is answered from that named
spike's closed finding besides, under the same covers and walls tests ([[artifact:spike-ledger-entry]],
Returning an earlier finding). An open (unrecorded)
entry of the same agent, question and unit is returned as the same entry. Limits: "Enforces `per_run`,
`per_day` and `max_open`" ([[config:spikes]]) — `per_run` over the entries of the run's top ancestor
(the `parent` chain, at most four steps) whose asker is a step key; a question file has no run and is
refused only at 0; the run entrance is never counted; attaching is free. "Otherwise it writes the ledger
entry" ([[artifact:spike-ledger-entry]]).

`--ref` names the commit the experiment starts from: a platform worktree starts from the main checkout's
head, which lacks the asking story's work, so the runner checks out `ref` first (AU-P2-15). `integration`
and no `--ref` mean `[branches].integration`; the value matches `^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$` and is
resolved to a commit, which is what the entry stores.

Named spike. "With `--name`: creates the branch, the worktree and the two ledger files; or, if the named
entry is already open, attaches this runner's agent id to it, with no search for an earlier finding and no
count against `max_open`." Attaching "is never answered from an earlier finding" ([[topic:named-spikes]]).
The name matches `^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$`. `agent` is the runner that last opened the spike or
attached to it; an earlier one keeps its session line. The entry is written first, then the branch's worktree:
present, it is adopted only when its branch is the spike's (else `branch_mismatch`, or `occupied` for a
plain directory); absent, it is made at the stored ref, or refused `worktree_not_built` before the entry
when no maker exists — a maker's failure of one of the closed-list codes (`not_permitted`, `occupied`,
`branch_mismatch`) is refused under that code, any other failure of it under `git`; then the two
`.spike/` files are created, never overwritten. After a kill the next
`open --name` attaches and ensures the worktree and the files again.

## Who may call it

`spike-runner` — "how `spike open` knows which runner is calling". "Every input is an option or a file the
runner writes in the temporary directory; none reads standard input, so each is one command the hook can
inspect and approve."

## Writes

The ledger entry; with `--name`, the branch `spike/<name>`, the worktree `.worktrees/spike-<name>/` and the
two ledger files ([[topic:worktrees]]).

## Output and failure cases

One reply shape serves the three spike commands: `state`, `ledger_id`, `entry` (the ledger entry, or null),
`finding` (a [[schema:spike-finding]], or null), `finding_file` (the path the runner writes the finding at,
unique to the project and the entry, on `opened`, `attached` and `cached`), `reason` and `error`; the refusal of `open` carries a
finding with `verdict: refused` whose answer is the reason and message, for the runner to return. For a
walled entry the reply carries the sealed entry and no finding, but on `cached`. Success
states: `opened`, `attached`, `incremented` ([[command:spike-record]]), `cached`, `recorded`,
`closed`. Refusals exit 1 with `state: refused` and one reason of the closed list: `no_caller run_unknown
run_ended no_asker asker_mismatch hub_not_built spike_limit bad_ref bad_name
worktree_not_built occupied branch_mismatch not_permitted git unknown_id not_your_entry finding_invalid
id_mismatch wrong_file already_recorded not_named named_needs_close no_open_named entry_invalid busy
not_minted`. A usage or
environment fault — a bad option set, an input file that is absent, over 64,000 bytes or no JSON object, a
corrupt ledger entry, an invalid configuration or policy table — exits 2.

Opened: the entry, `state: opened`. Answered from the ledger: the earlier id and its finding with
`cached: true`, `state: cached`, no entry. Failure: no asker establishable, a `--asker-type` mismatch, a
limit reached ("a step that still needs an experiment at the limit becomes a `blocked` decision with the
reason `spike_limit`"), a held `flush.lock`, or a named open whose row moved under three rounds of
opens (`busy`: run the same command again), a bad `--ref` or `--name`,
a hub. Needs an initialised project: "nothing could bound a spike" outside one, so
hooks are silent there.

## Team use (decision D33; built when the build widens)

A spike's ledger id is taken inside a sync ([[table:work-claim-checks]], T-MINT). The limits are
judged under the `flush.lock` as with team use off, and the mint's render judges them again on the
fetched ledger — the entry another clone opened in the same window counts. A failed mint refuses
`not_minted` with the mint's answer, and nothing is pushed; a named spike's worktree and its two
files follow after the entry is in the mount. A named open decides on the row under the attach's
lock, never on the mint's found answer alone. A found entry closed in the mint's window, or an
attach row turned name_create before the session line, takes the mint once more. After three such
rounds the open is refused `busy` (run the same command again), with no session line written and no
lock held.
