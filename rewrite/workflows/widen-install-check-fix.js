export const meta = {
  name: 'vsdd-1-0-widen-install-check-fix',
  description: 'Package R0, follow-up: correct the record of the marketplace install-check trial and harden the workflow file as its independent check asked (Sonnet), then confirm in a true clean room (Opus); pushes nothing and opens no pull request',
  whenToUse: 'After widen-install-check.js, when its check left findings. Pass args {findings: [{id, severity, where, problem, proposed_resolution}], notes?, round?} (round: 2 for a second pass, which then names its record files apart). Writes rewrite/spike/install-check/ and two record files; works otherwise only in scratch clones outside the repository.',
  phases: [
    { title: 'Fix', detail: 'the record corrected and the workflow file hardened, each change tried in a true clean room', model: 'sonnet' },
    { title: 'Confirm', detail: 'each correction confirmed against a rerun in a fresh clean room', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const MARKET = 'https://github.com/bohica-labs/claude-mp'
const OUT = 'rewrite/spike/install-check'
const A = args || {}
if (!Array.isArray(A.findings) || !A.findings.length) throw new Error('args.findings must be a non-empty array')
const NOTES = A.notes || ''
// A second pass names its record files apart from the first: pass round: 2.
const SUFFIX = A.round && String(A.round) !== '1' ? `-${A.round}` : ''
const EARLIER = SUFFIX ? ` The confirming read of the first correction pass is ${OUT}/CONFIRM.md; it holds over RESULTS.md and COMMANDS.md too, and its own runs are in the scratch directory it names. Do not edit it.` : ''

const WHAT = `Package R0 is the install check of the marketplace repository, ${MARKET}: a workflow file that runs there on every pull request and push. What it does is fixed by rewrite/spec/packaging/install-check.md. A builder wrote the workflow file and tried it in a scratch clone; an independent check then reran the trial in a true clean room and found the record partly wrong. Everything is in ${OUT}/: the workflow file (mirrored at .github/workflows/install-check.yml), PATCH.diff (the workflow file only, against the marketplace's main), COMMANDS.md, RESULTS.md, and CHECK.md, the independent check, which holds over the other two wherever they differ and records its own reruns.

A true clean room, as the check ran it: env -i with only PATH and a fake, empty HOME, CLAUDE_CONFIG_DIR set to a fresh directory, and git's system and global configuration switched off (GIT_CONFIG_NOSYSTEM=1, GIT_CONFIG_GLOBAL=/dev/null), so that no credential helper and no user setting can be reached. The builder's wrapper kept the real HOME; that is the mistake not to repeat.

Bounds. You may create or edit only: files in ${OUT}/, the record files this task names under rewrite/findings/, and scratch directories under "$HOME/.vsdd-installs" (mkdir -p "$HOME/.vsdd-installs" && mktemp -d "$HOME/.vsdd-installs/<name>.XXXXXX") with the clones inside them. Push nothing, open or comment on no pull request and no issue, and run no gh or git command that writes anywhere but your own scratch clone. Never touch the user's own CLAUDE_CONFIG_DIR or home configuration, and never print or copy a credential. Do not edit anything under next/, rewrite/spec/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Do not commit in this repository, never use git here to discard or restore files, and do not run rewrite/tools/findings.py. Copy no transcript into the repository. Keep every file under 16 KB.`

const FIX_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    scratch_dir: { type: 'string' },
    resolutions: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          outcome: { type: 'string', enum: ['fixed', 'rejected', 'not-fixed'] },
          what_was_done: { type: 'string' },
          shown_by: { type: 'string' },
        },
        required: ['id', 'outcome', 'what_was_done', 'shown_by'],
      },
    },
    workflow_run: { type: 'string', description: 'what the workflow check step printed when run verbatim in a true clean room, last lines, and its exit code' },
    patch_is_workflow_only: { type: 'boolean' },
  },
  required: ['summary', 'scratch_dir', 'resolutions', 'workflow_run', 'patch_is_workflow_only'],
}

const CONFIRM_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    checked: { type: 'number' },
    confirmed: { type: 'number' },
    still_open: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          where: { type: 'string' },
          problem: { type: 'string' },
          proposed_resolution: { type: 'string' },
        },
        required: ['id', 'severity', 'where', 'problem', 'proposed_resolution'],
      },
    },
    for_the_user: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'checked', 'confirmed', 'still_open', 'for_the_user'],
}

phase('Fix')
const fixed = await agent(
  `You are correcting the record of a trial and hardening one workflow file for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHAT AND WHY
${WHAT}
${NOTES ? `\n${NOTES}\n` : ''}
Read ${OUT}/CHECK.md in full first, then the other files of ${OUT}/ and rewrite/spec/packaging/install-check.md.${EARLIER} Then deal with every one of these findings:
${JSON.stringify(A.findings)}

How to work:
- A change to the workflow file is made in a fresh scratch clone of ${MARKET} with PATCH.diff applied, on a branch of that clone (commits there are yours), and is shown by running the workflow's check step verbatim in a true clean room: what passes, what fails and why. Where a finding asks for an assertion, show it both ways: it passes on a correct entry and fails, loudly, on a wrong one (a trial edit of the scratch clone's marketplace.json, never part of the patch; a file:// mirror of this repository made with git clone --mirror file://${ROOT} serves as a source, as COMMANDS.md describes). Lint the file with actionlint and shellcheck if they are installed; say so if they are not.
- Then mirror the workflow file into ${OUT}/.github/workflows/install-check.yml and regenerate ${OUT}/PATCH.diff as the git diff from the marketplace's cloned commit to your branch: the workflow file only.
- Correct RESULTS.md and COMMANDS.md so that each says what the commands printed and no more. Where a claim was wrong, replace it with what a check's rerun or your own rerun shows, and say which run shows it; a sentence that explains a result without a run behind it is marked as an inference. Do not edit CHECK.md or any CONFIRM file.
- One finding of the check is not yours to settle: the source of the marketplace entry secops-factory is private, so the check fails at that install with no credential. The user decides what to do about it. Leave the workflow failing there, loudly, as it does; state the fact plainly in RESULTS.md; and build no token step, no skip and no allow-list for it.
- Every claim that something works must come from a command you ran, with its output kept in your scratch directory and the lines that matter quoted in RESULTS.md.

Write rewrite/findings/outcomes/widen-install-check-fix${SUFFIX}.json with the Write tool: a JSON array with one object per finding above, {"id": "...", "outcome": "fixed" | "rejected" | "not-fixed", "what_was_done": "...", "where": "the file and the run that shows it"}. Check that it parses as an array. Return the structured result with one resolution per finding.`,
  { label: 'fix:install-check', phase: 'Fix', model: 'sonnet', effort: 'xhigh', schema: FIX_SCHEMA },
)

phase('Confirm')
let confirm = null
if (fixed) {
  confirm = await agent(
    `You are confirming corrections to the record of a trial and to one workflow file for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHAT AND WHY
${WHAT}

A fixer was given these findings:
${JSON.stringify(A.findings)}

It says it dealt with them like this (its scratch directory was ${fixed.scratch_dir}):
${JSON.stringify(fixed.resolutions)}

What it says the workflow step printed in a true clean room: ${fixed.workflow_run}

You did not make these corrections and should not trust the account. In a fresh scratch directory of your own, clone ${MARKET} with no credentials, apply ${OUT}/PATCH.diff, and run the workflow's check step verbatim in a true clean room. Confirm that PATCH.diff holds the workflow file and nothing else and is identical to the mirrored copy. For each assertion the fixer added, show it both ways yourself: passing on a correct entry and failing on a wrong one. Then read RESULTS.md and COMMANDS.md against CHECK.md, any earlier CONFIRM file in ${OUT}/ and your own runs, sentence by sentence where a finding named a claim: a claim of success the commands do not show is the very failure this check exists to catch. Confirm that nothing was built to get past the private source: the workflow still fails there with no credential, and the record says so plainly.

List under still_open every finding that is not properly dealt with, keeping its id, with what is still wrong and what to do; a new problem a correction introduced gets a new id (INST-C${SUFFIX || '-1'}-1, ...) that no earlier file under rewrite/findings/sources/ uses. Write rewrite/findings/outcomes/widen-install-check-confirm${SUFFIX}.json with the Write tool: a JSON array with one object per finding in still_open that kept its id, {"id": "...", "outcome": "not-fixed", "what_was_done": "what the check found still wrong", "where": "the file"}; an empty array if all are dealt with. If you added new problems, also write them to rewrite/findings/sources/extra-install-check-confirm${SUFFIX}.json as a JSON array of {"id": "...", "origin": "marketplace install check, confirmation", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "packages": ["R0"], "on_slice_path": false}. Write your report to ${OUT}/CONFIRM${SUFFIX}.md. Those four are the only files in the repository you may create or change. In for_the_user say, in plain words, what opening the pull request still takes. Return the structured result.`,
    { label: 'confirm:install-check', phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
  )
}

return { given: A.findings.length, fixed, confirm, still_open: confirm ? confirm.still_open : A.findings }
