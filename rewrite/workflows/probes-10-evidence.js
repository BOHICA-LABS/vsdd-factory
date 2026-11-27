export const meta = {
  name: 'probes-10-evidence',
  description: 'Complete and redact the evidence folder of probe round 10 as its independent check asks, then verify it before it is committed',
  phases: [
    { title: 'Complete', detail: 'redactions, the missing copies, the session group\'s COMMANDS.md and RESULTS.md', model: 'sonnet' },
    { title: 'Verify', detail: 'an independent read of the folder against the check and the scratch directories', model: 'opus' },
    { title: 'Correct', detail: 'what the verification found', model: 'sonnet' },
    { title: 'Confirm', detail: 'the corrections confirmed', model: 'opus' },
  ],
}

const R = '/Users/jmagady/dev2/vsdd-factory'
const F = 'rewrite/spike/probes-round-10'

const RULES = `
You work in the main checkout ${R} (branch rewrite/v1). The folder ${F}/ is the record of platform probe round 10 of the vsdd-factory 1.0 rewrite; it will be committed to a public repository. Its file CHECK.md is the independent check of the round and holds over every group's RESULTS.md wherever the two differ. Read CHECK.md whole before anything else, and one earlier round's folder for the form (rewrite/spike/probes-round-9/session/COMMANDS.md and RESULTS.md).

Rules that hold for every step of this task:
- You write only under ${F}/, and never CHECK.md. You change no other file of the repository: not the findings under rewrite/findings/ (the orchestrating session has already rewritten the round's findings as the check asked), no spec file, nothing under next/. git status shows other new and modified files: they are not yours; do not touch or report them. You never stage, commit, stash, reset, check out or push.
- You start no claude session and rerun no probe. Everything you need is already on disk: the three groups' scratch directories under ~/.vsdd-probes/ (round-10-steps.*, round-10-skills.*, round-10-session.*; round-10-session-current.txt names the session group's) and the check's (round-10-check.*), which you read and never change.
- The user's Claude Code configuration (~/.claude.json, everything under ~/.claude/): you never write, edit, move or delete anything there, and you copy nothing from it, with one narrow exception that earlier rounds also used: from the session folders the platform created for this round's scratch projects (their names hold "vsdd-probes-round-10-"), you may read a run record or a probe's own tool-call record and copy the part the evidence needs (for P10-5: the text of the run record's script field, which is the script that actually ran). Never a whole transcript, never a settings file, never anything of another project.
- What may not be in the folder, in any file: the name of the home directory (write $HOME or ~ in a path, and <home> where it is part of a project slug such as -Users-<home>--vsdd-probes-...); a whole session transcript; a terminal capture with a session's status line; an e-mail address other than one at example.invalid; a listing of environment variables with values (names only); the value of any variable whose name holds TOKEN, KEY, SECRET, SOCKET or HEADERS; a credential field of a result file (delete the key credential_expires_at wherever it occurs); a whole shell PATH; the per-user temporary folder's name under /var/folders. A line of a .jsonl file stays one valid JSON value after a redaction.
- Every file stays under 16 KB and every line under 400 characters, hook-log and event-log lines excepted; a larger evidence file is reduced to the records the result rests on, and the reduction is said in COMMANDS.md.
- A scratch copy you need is made in a directory from mktemp -d and removed by you; you remove nothing else.
- Python runs with -B. Write everything in English.
`

const WORK = `
THE WORK (CHECK.md section 5, "Before any commit", and section 6 item 10; the findings of section 4 are already rewritten and are not yours)

1. Redact the home directory's name everywhere under ${F}/. The check counted 73 places in steps/COMMANDS.md, steps/P10-13/admA-events.jsonl, steps/P10-13/admB-events.jsonl and steps/P10-6/schem2-structured-output.jsonl (project slugs); search the whole folder, the skills and session groups too, and leave none.
2. The steps group copied no plugin, launcher or reducer. Copy into ${F}/steps/ (a folder plugin-files/ and the scripts beside COMMANDS.md, as the skills group has them) the steps plugin, its launcher run.sh and the reducers, from the steps group's scratch directory; and, for P10-5, the two scripts that actually ran. The plugin's wid.js passed promises to parallel() and failed; in both sessions the session's own model then corrected the saved copy and ran that. The scripts that ran are the script fields of the two completed run records; copy them into steps/P10-5/ under names that say so, and add to steps/COMMANDS.md a short section that states this deviation in the check's words (section 2, P10-5).
3. The session group wrote no COMMANDS.md and no RESULTS.md and copied only P10-9. From its scratch directory and from CHECK.md write ${F}/session/COMMANDS.md (what was run for P10-9, P10-7 and P10-8: the plugin, the launcher, the exact commands with the home written as $HOME, the names of the variables removed from the environment, never a value) and ${F}/session/RESULTS.md (per leg: what was seen, in which mode, with which flags and version, how often, what was not shown). RESULTS.md says nothing beyond what CHECK.md sections 1 to 3 support: for P10-7 the answer is no for hooks, the Bash child's value came from the login-shell fallback after the snapshot timed out, and the sentence that vsdd status cannot see the variable is not written; P10-8 is yes; P10-9 is yes as observed in three cases, with "always" not shown and no claim about 50 ms. Copy the P10-7 and P10-8 evidence, redacted, into session/P10-7/ and session/P10-8/: the hook logs and result files of p107a, p107b and p108 (without credential_expires_at), notes/startup-trace.txt, the scratch zdot/ folder, the prompts, the head-*.sh files, and the removed-names lists (names only).
4. The copied pane-command.sh files under session/P10-9/ are not what ran (an earlier redaction turned the assignment of S into "/.vsdd-probes/..."). Restore each from the scratch directory with the home written as $HOME, add the pane script of arm B's second attempt, and the removed-names lists.
5. At the head of steps/RESULTS.md and of skills/RESULTS.md add a short section, "Corrected by the check", that names each conclusion of that file which CHECK.md corrects or narrows, with the section of CHECK.md, so that a reader of the file is sent to the check. Do not rewrite the prober's text below it. For steps: the consequence drawn from P10-13 (the label is on disk during the run in the step journal and the agent meta file), P10-4 (the answer is no; the documented source was tried by the check), P10-5 (the unreported deviation; the cap is min(16, CPUs - 2)). For skills: P10-10 (the script's own view of args was inferred; the check read it) and the left-list (07f42941 is m2's transcript; p10s-inline is the steps group's).
6. Add a README.md to ${F}/ of a dozen lines: what the round is, that CHECK.md holds over each RESULTS.md, the three groups and their legs, which legs were not run and why (P10-2, P10-3, P10-11, P10-12), and what this completion pass added and redacted.
`

const FINDING = {
  type: 'object',
  properties: { id: { type: 'string' }, severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, file: { type: 'string' }, problem: { type: 'string' }, proposed_fix: { type: 'string' } },
  required: ['id', 'severity', 'file', 'problem', 'proposed_fix'],
}
const DONE_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files_written: { type: 'array', items: { type: 'string' } },
    redactions: { type: 'array', items: { type: 'string' } },
    read_under_config: { type: 'array', items: { type: 'string' }, description: 'every path under the user configuration that was read, and what was copied from it' },
    not_done: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'files_written', 'redactions', 'read_under_config', 'not_done'],
}
const VERIFY_SCHEMA = {
  type: 'object',
  properties: { summary: { type: 'string' }, searches: { type: 'array', items: { type: 'string' } }, findings: { type: 'array', items: FINDING } },
  required: ['summary', 'searches', 'findings'],
}
const FIX_SCHEMA = {
  type: 'object',
  properties: { outcomes: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'rejected', 'not-fixed'] }, what_was_done: { type: 'string' } }, required: ['id', 'outcome', 'what_was_done'] } } },
  required: ['outcomes'],
}
const CONFIRM_SCHEMA = {
  type: 'object',
  properties: { verdicts: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, holds: { type: 'boolean' }, evidence: { type: 'string' } }, required: ['id', 'holds', 'evidence'] } }, new_findings: { type: 'array', items: FINDING } },
  required: ['verdicts', 'new_findings'],
}

const VERIFY = `
WHAT TO VERIFY (change no file: you only read; trials go in a directory from mktemp -d)
- Search the whole folder, by content and by file name, for: the home directory's name (take it from the basename of $HOME; do not write it into your report); any e-mail address not at example.invalid; credential_expires_at; a value of a variable whose name holds TOKEN, KEY, SECRET, SOCKET or HEADERS (compare by the shape of such values, never print one); a whole shell PATH; /var/folders; a session's status line; a whole transcript (a .jsonl whose records are a session's full sequence rather than the probe's own calls). Say each search as the command you ran and what it found.
- Every .jsonl line and every .json file parses. No file over 16 KB; no line over 400 characters outside hook-log and event-log lines.
- The copies are what ran: compare each copied plugin, launcher, reducer, pane script and prompt with its original in the scratch directory (identical but for the redactions); the two P10-5 scripts with the script fields of the run records; the removed-names lists hold names only.
- session/RESULTS.md, session/COMMANDS.md, the two "Corrected by the check" sections and README.md say nothing that CHECK.md does not support, and omit nothing CHECK.md corrects. Read them against CHECK.md sections 1 to 3 and 5 sentence by sentence.
- CHECK.md is unchanged (git diff --no-index is not available for an untracked file: compare its size, 15,917 bytes, and its first and last lines with what the check wrote, and that its modification time is before this task began).
- Nothing outside ${F}/ was written by this task: git status --short, read against the list of files that are not this task's (CLAUDE.md, rewrite/STATE.md, rewrite/LOG.md, files under rewrite/spec, rewrite/findings, rewrite/tools, rewrite/plans, .github/workflows/next.yml), and nothing under ~/.claude was created or modified in the last hours by anything but the platform's own writes for this very session (list what find shows as modified under ~/.claude/projects/*vsdd-probes-round-10-* since the task began, names only; there should be nothing).
`

phase('Complete')
const done = await agent(
  `You complete the record of a round of platform probes so that it can be committed.\n${RULES}\n${WORK}\n\nYOUR RETURN: what you wrote (every file), each redaction (the file, how many places, what stands there now), every path under the user's configuration you read and what you copied from it, and anything of the six items you could not do, with the reason.`,
  { label: 'complete', phase: 'Complete', model: 'sonnet', effort: 'xhigh', schema: DONE_SCHEMA },
)
if (!done) return { error: 'the completion step returned nothing' }

phase('Verify')
const verify = await agent(
  `You verify, independently, that the record of a round of platform probes is fit to be committed to a public repository. Another agent has just completed and redacted it; you were not shown its reasoning, only its task.\n${RULES}\nIn this step you write no file of the repository at all.\n\nTHE TASK THE OTHER AGENT WAS GIVEN\n${WORK}\n${VERIFY}\n\nYOUR RETURN: the searches with their results, and findings (ids P10E-1, -2, ...): blocker for anything private or secret left in the folder or anything written outside it; major for a copy that is not what ran or a sentence the check does not support; minor for the rest. If you find nothing, return no finding.`,
  { label: 'verify', phase: 'Verify', model: 'opus', effort: 'xhigh', schema: VERIFY_SCHEMA },
)

let open = (verify && verify.findings) || []
const rounds = []
let pass = 0
while (open.length && pass < 2) {
  pass += 1
  phase('Correct')
  const fix = await agent(
    `You correct what a verification found in the record of a round of platform probes, before it is committed.\n${RULES}\n\nTHE TASK THE RECORD WAS COMPLETED UNDER\n${WORK}\n\nTHE FINDINGS (pass ${pass})\n${JSON.stringify(open, null, 1)}\n\nFor each finding: look at the file, correct it under the rules above, and say what stands there now. A finding you can show to be wrong is rejected, with what you measured.\n\nYOUR RETURN: one outcome per finding id.`,
    { label: `correct-${pass}`, phase: 'Correct', model: 'sonnet', effort: 'xhigh', schema: FIX_SCHEMA },
  )
  phase('Confirm')
  const confirm = await agent(
    `You confirm, independently, corrections made to the record of a round of platform probes before it is committed.\n${RULES}\nIn this step you write no file of the repository at all.\n\nTHE TASK THE RECORD WAS COMPLETED UNDER\n${WORK}\n\nTHE FINDINGS AND THE OUTCOMES (pass ${pass})\n${JSON.stringify({ findings: open, outcomes: fix ? fix.outcomes : [] }, null, 1)}\n${VERIFY}\n\nFor each finding say whether it is settled, with what you ran. Then run the searches of the list above over the whole folder once more, and name anything new (ids P10E-C${pass}-1, ...).\n\nYOUR RETURN: one verdict per finding id, and new findings if any.`,
    { label: `confirm-${pass}`, phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
  )
  rounds.push({ pass, findings: open, fix, confirm })
  if (!confirm) break
  const notHeld = new Set(confirm.verdicts.filter(v => !v.holds).map(v => v.id))
  open = [...open.filter(f => notHeld.has(f.id)), ...(confirm.new_findings || [])]
}

return { done, verify, rounds, still_open: open }
