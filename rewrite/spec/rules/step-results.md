---
kind: rule
id: step-results
package: H7
sources: [hooks.md#2.10, hooks.md#2.11.7, BLUEPRINT.md#5.4, BLUEPRINT.md#4.10]
---

# step-results

Stores the step result when a workflow step returns. A workflow script cannot write a file, so the
hook does it (`pipeline.md` needs H1 and H2).

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse` for `StructuredOutput`. A call that carries no step identity passes untouched. |
| Result | `Block` (once per step on ungrounded findings; once per step on unanchored severe findings beside them; always on a gate result with no matching evidence), then stores |
| Fails | closed — "a step result that is not on disk breaks resume, and an ungrounded finding must go back to its author. The platform's retry limit bounds the loop." |
| Relax | locked (decision D12) |

## What it does

1. If the result carries no step identity (`step.run`), the rule returns nothing and the call passes.
2. **Sender.** A record is accepted only when `step.run` names a live run ([[topic:run-lock]]). The
   rule stores the payload's `agent_type`, and the worktree head (`worktree_head`, the commit the
   worktree's head was at when the result was stored, distinct from the result's `head`), with every
   record. It does not refuse by the step name or the method's owner; that check sits where the
   record is used: the tool counts a review pass only when the stored agent type owns the method in
   the record's identity ([[topic:verdicts]]).
3. **Pass identity.** A result whose step's method is one the verdict reader counts by pass — the
   review methods of the workflow's perimeter row, the row's arbiter, its scorer, and a done result
   of no owned method whose data validates against the fix schema while the step took part in a
   pass: its name spells the loop and the pass (`fix-<who>-l<loop>-p<pass>`, a retry adding
   `-retry<n>`) or the step itself carries either field; the reader's own sets, read from the state
   design's verdicts module and typed nowhere else (ORCH-31) — must carry `step.loop` and
   `step.pass`, each an integer of at least 1 and not a boolean; and where the step's name spells the
   numbers (`...-l<loop>-p<pass>`, and `arbitrate-l<loop>` for the loop), the numbers agree with the
   name. Anything else of a counted method is refused with the code `pass_identity_incomplete`,
   before the sender, gate-result and grounding checks — the refusal is answered where the agent can
   still return again, and its remedy is `Return the step object exactly as your brief gives it.` A
   result stored without the two fields would be counted by nothing (the reader skips a record whose
   `step.pass` is not such an integer), and the run would end partial under a clean review. Every
   other step — survey, tests, implement, deliver, close, the `repair-<n>` step of a failed delivery
   and the `test-defects` step of the implement stage, which carry data of that shape and are named
   without the numbers by design,
   and any method the reader does not count by pass — is accepted with or without the two fields.
4. **Gate results.** For each entry of `gates` with `passed: true`, the rule looks the evidence record
   up in the evidence store by the entry's subject, gate and commit — never by the path the entry
   carries, which an agent could forge — and blocks (`gate_result_mismatch`) unless the record exists
   and its gate, subject, commit and `passed` equal the entry's. The fix line says to run the step's
   closing command and return its output unchanged. A gate result an agent wrote itself is therefore
   never stored. Where the lookup finds a record of the same gate and subject under the returned
   id's first twelve characters and its commit is another, the block names both ids whole — `the sha
   you returned (<n> characters: <as returned>) is not the stored record's (<the record's sha>).`,
   with `, which is not forty hexadecimal characters` after the returned id when that is so, and the
   fix `Return the gate's output unchanged.` — so a copy slip in a repeated part of the id is seen
   (ORCH-725); every other mismatch keeps the sentence above word for word: no prefix is accepted.
5. **Grounding.** For each finding in a review result, the rule checks `location`. The path is relative
   to the root of the reviewed tree, which the rule gets from the state design's
   `unit_tree(project, workflow, subject)` ([[topic:state-api]]): the story's worktree, the
   integration worktree, or the project root for specifications. The path must exist; `line_start` and `line_end` must lie
   inside the file; a finding that gives only one is read as that one line; and the `quote`, if given, must stand within three lines of that range,
   whitespace normalised. Holdout symptoms have no location and are not checked, and neither is a
   finding of category `holdout`, which the tool builds from scenario scores
   (`pipeline.md` 2.7). A fault while the cited file is read is answered — never `""`, which would
   ground the finding by accident — with `location cannot be checked: <exception type>`.
   For a caller the read walls refuse a Read for the holdout class — the walls' judgment, asked
   through `deny_list`, `reads.denied` and the class table, reading nothing of the file — the file's
   every world answers `a finding of this step cannot cite a file inside the holdout wall`; the
   second return stores the finding advisory, as an ungrounded one; a caller the walls let read
   grounds as above.
   If any finding fails, the rule blocks the call once per step, one line a
   finding (`finding <key>: quote not found in <path>`, or, when the quote stands elsewhere in the
   cited file, `finding <key>: the quote stands at lines <n>-<m> of <path>, not at the lines cited`
   — `at line <n>` when the quote stands on one line — so the author can cite the file's own lines;
   on a cited file over 1,048,576 bytes the file is not searched beyond the window, and the reason
   is the first of the two, `quote not found in <path>`, however it stands),
   so the reviewer can correct it. On the next
   return it does not block again: it stores the result with each still-ungrounded finding marked
   `grounded: false`, which makes it advisory. One bad citation cannot spend the platform's
   retries and lose the pass. On that second return the rule also returns `updatedInput`,
   the same result with the mark, so the script judges what the tool stored
   ([[topic:verdicts]]). The platform honours the rewrite on a `StructuredOutput` call in a step, in the
   default mode, while the finding object stays open ([[topic:platform-proven-2]], items 37 and 38).
   "Once per step" is a marker file, `<hooks_dir>/steps/<32 hex of sha256("run/workflow/subject/name.attempt")>`,
   written before the block and removed at the store; a stale marker is `vsdd explain`'s (H9) to prune.
   An agent-supplied `grounded` key is never stored: it is stripped from every finding, and only the
   failing findings carry `grounded: false` in the stored record; the `updatedInput` is the agent's own
   result with those keys removed and the failing findings marked — not the stored record, which carries
   the runner's own fields (`agent_type`, `worktree_head`, `agent_id`) beside what the agent sent — and
   the rule returns it whenever it differs from the input, so an agent cannot declare its own finding
   grounded.

   A result of a review method of the workflow's perimeter row whose status is `done` is also asked
   once about anchoring (ORCH-722): where its findings carry a critical or high one — the convergence
   rule's own `HARD` — of a category other than `holdout`, and that finding carries neither a truthy
   `spec_ref` nor a truthy `repro` (the convergence rule's own test of an anchor, read from the state
   design's convergence module and typed nowhere else), the rule refuses the call once per step with
   the code `findings_unanchored`, beside the grounding block and every other block: one line a
   finding, ``finding <key> (<severity>) carries neither `spec_ref` nor `repro` ``, a walled finding
   named by its walled key alone, then the sentence that an unanchored critical or high one is
   read as advisory: it blocks nothing and starts no fix. The marker is the grounding's own and
   shared — one soft refusal a step, whatever the two blocks name — and on the next return the result
   is stored as it stands: an unanchored finding is stored untouched, with no mark and no new key, and
   the convergence rule decides, as its point 2 says: a severe finding with no anchor is advisory
   ([[topic:convergence]]; no reviewer is held in a loop).
6. **Storing.** The rule writes the step record through the state design's store function
   ([[topic:state-api]]), keyed by run, workflow, subject, name and attempt, before the call
   completes, logging `step.recorded`. The store validates the record against the step-result schema
   before it is written, and the tool honours the stored `grounded` mark when it counts the
   record toward a verdict — it does not ground the findings again ([[topic:verdicts]]).
7. **Walled findings.** A finding in a result from the `scenario-reviewer`, and any finding whose
   `location.path` lies under `.factory/holdout/`, quotes or names a hidden scenario. The store
   function writes its full form to the evaluation file in the `holdout-evaluations` class. The step
   record keeps it too, in `runs`, which no caller can read. Everything derived later (a decision
   packet, a closure record, a claim, the output of `vsdd review show`) carries its walled key (a hash
   of the key, `pipeline.md` 2.7) and severity only, unless the reader may read `holdout`. The rule
   refuses nothing here; in its own block lines and events a walled finding is named by its walled
   key, with no path and no quote. See
   [[topic:walled-findings]].
8. **Spike runners.** When the caller is a spike runner and the result is its spike finding,
   [[rule:spike-bounds]] runs on this same call.
9. **Artifacts of an earlier attempt.** For a caller whose row may only create the file — the
   create-only question of [[rule:write-scopes]], asked through the wall tables' own grant and class
   readers, never a copy of the tables — a result whose `artifacts` names a file the state repository
   holds tracked, unchanged in the working tree, and last committed at or before the run record's
   `start` (the reading of "before the run began": the file's last commit against the run's start) is
   refused `artifact_not_written`, naming the file and its case; the caller cannot have written it,
   and naming it would store an artifact the step did not produce (ORCH-182). The rule — not the
   agent, whose row reads no file under `.factory/local/runs` — works out which case holds and says
   it in the reason: a done record of a run that names the file, or a person who committed it by
   hand. For the done case the fix is: "The step was done before: the file stands from run <R>. Do
   not write or name it — give the result without the file, and say in the summary that the file
   stands from run <R>. A tracked file is never set aside." For the hand-committed case the fix is:
   "Write your own file at the task path, beside the file a person committed, and name yours. The
   tracked file the refusal names stays where it is — a tracked file is never set aside." A caller
   whose row may edit the file is not asked, and an entry that names no file of the state repository
   is not refused here. The refusal is logged `step.rejected` beside the other blocks. It is safe to land
   only beside the survey's set-aside of leftovers ([[command:survey]];
   [[topic:survey-leftovers]]; the survey's row moves an
   unrecorded file under `.factory/local/leftovers/` before the opening flush and lists the moves in
   the survey's `leftovers` key, and every whole flush — the opening flush, the closing checkpoint,
   the compaction flush, `status --fix`, the delivery, the cycle close, the brief's checkpoint and
   the team sync — leaves the row's candidates out of its commit, so no caller makes an attempt's
   file tracked before the next survey's row can set it aside). Without the set-aside the refusal
   would stop every second attempt of a create-only step for good — the wall refuses the write, and
   this refusal the result. When the run records cannot be read, a whole flush leaves out every
   untracked file of those classes, commits the rest and names the fault in its answer's error. The
   refusal's own record walk, meeting the same fault, says the step records could not be read and
   keeps the hand-committed fix (fix-run-leftovers-r3-C2-1). The promise covers an unrecorded file
   standing at its path when a survey
   runs; a file a done stage's record names, a file a live run holds, and a file a team's opening
   sync has already committed are not the survey's to move, and the fix does not promise them. With
   the flush's guarantee two cases alone still reach this refusal: a file a done record of an
   earlier run names — the step was done before — and a file a person committed by hand; the fix
   says what the agent does with each. Two faults refuse nothing here, said
   where they fall: a caller row whose grants do not parse leaves the create-only question unanswered
   (the wall rule names the fault its own way), and a git fault of the tracking read answers "not
   held" — the rule never refuses over a fault it cannot measure.

Cases in `tests/hooks/cases/step-results.toml` hold the gate check: a passing entry that names no
evidence record (blocked); one whose commit differs from its record's (blocked); one that matches
(stored); a failing entry with no record (stored).

The rule does not re-validate the whole result against its JSON Schema: the store validates the step
record it writes, and the rule surfaces the store's `schema_invalid` refusal when the result is
invalid — the hook sees the result before the platform's own schema check. Before it writes, the
store refuses a `done` result of a review method of the verdict rows' perimeter whose `data` fails
`review-data`, with the failing key named, so the agent answers again and no `done` review record
that the tool would judge invalid can stand; a `blocked` result is not held to it (ORCH-256). A store
refusal ends with one fix line for its cause, read from the store's own sentence: a summary over its
limit its figures, with the rest's remedy; another shape fault the sentence's remedy; a record past the cap its bytes and the
cap; a step another agent stored the standing record; a run not live and an identity not the prompt's
the answer again; an ended run the ended remedy; the store cuts no summary. It reads only the fields
it uses, whose names come from `<plugin>/schemas/step-result.schema.json` and
`finding.schema.json`.

The two platform facts under this rule were proven by the probe of 2026-11-23: the payload carries the
whole result as `tool_input`, and a block makes the agent correct the result and return again. There is
no `vsdd step record` command: the adversary, the code-reviewer, the security-reviewer and the
scenario-reviewer have no shell, so no fallback that needs a tool in the agent can stand in. If a
later platform release changes the behaviour, the fallback is one that
needs no tool in the agent: the runner stores the result at `SubagentStop` from the subagent's
transcript (`agent_transcript_path`), and ungrounded findings are marked advisory when the tool
computes the verdict. The weekly conformance tier re-checks the two facts.

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. For a result that carries a step identity the rule first reads the verdict
of [[rule:script-origin]], which runs before it in the same call. Unless that verdict is `shipped` it
blocks at once with the code `not_shipped_run`, before the sender, gate-result and grounding checks
above, so a step of a run that cannot count is not first asked to correct a citation. It passes the
verdict to the store function with the result, and the store makes the same test at its door (O-STORE
in [[table:script-origin-checks]]). A result with no step identity still passes untouched.
