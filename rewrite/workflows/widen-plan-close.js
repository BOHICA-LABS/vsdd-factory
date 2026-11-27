export const meta = {
  name: 'vsdd-1-0-widen-plan-close',
  description: 'Close the planning of a widening wave: an Opus review across the planning groups, then a Fable integrator that corrects the plans, writes the wave ORDER.md, paths.txt and RESOLUTIONS.md, and returns the next wave triage assignments',
  whenToUse: 'Once, after every planning group of the wave has returned. Pass args {wave, groups, notes?}; an entry of groups is a group return with its group name, or {group, result_file} naming the saved result of its widen-plan-wave run. Reads the plans and rewrite/plans/widen/; writes only the wave directory and the master ORDER.md (only to move a unit), and returns the next wave triage assignments for the orchestrating session to write.',
  phases: [
    { title: 'Review', detail: 'an Opus reviewer reads the plans and the group returns across the groups', model: 'opus' },
    { title: 'Integrate', detail: 'a Fable integrator corrects the plans and writes the wave record', model: 'fable' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'

if (typeof args !== 'object' || args === null) throw new Error('widen-plan-close requires arguments: wave, groups')
if (args.wave === undefined) throw new Error('widen-plan-close is missing the argument wave: the number of the wave being closed')
if (args.groups === undefined) throw new Error('widen-plan-close is missing the argument groups: one entry per planning group, as its widen-plan-wave run returned it')
if (!Array.isArray(args.groups) || args.groups.length === 0) throw new Error('widen-plan-close needs groups as a non-empty array of group returns')
if (args.groups.some((g) => typeof g !== 'object' || g === null || !g.group)) throw new Error('widen-plan-close: every entry of groups needs a group name')

const WAVE = String(args.wave)
const NEXT_WAVE = String(Number(WAVE) + 1)
const DIR = 'rewrite/plans/widen/wave-' + WAVE
const TRIAGE = 'rewrite/findings/triage/widen-wave' + WAVE + '.json'
const GROUPS = args.groups
// What the orchestrating session knows that the group returns do not: answers the user gave after a
// group reported, corrections already made outside the wave directory.
const NOTES = args.notes === undefined ? '' : Array.isArray(args.notes) ? args.notes.map((n) => `- ${n}`).join('\n') : String(args.notes)
const NOTES_TEXT = NOTES ? `\n\nFrom the orchestrating session, settled since the groups reported; take each as decided and do not list it as open:\n${NOTES}` : ''

const CONTEXT = `Your working directory is the repository at ${ROOT}, on branch rewrite/v1. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin, in its second milestone, the widening. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

The design is rewrite/spec/, one small file per thing, introduced by rewrite/spec/README.md. The widening is ordered in rewrite/plans/widen/ORDER.md; the rule for every file that many units touch is rewrite/plans/widen/SHARED-FILES.md; the form of a unit plan and the sixteen kinds of defect it prevents are rewrite/plans/widen/UNIT-TEMPLATE.md; the ledger is rewrite/findings/. The thin slice is complete and on the trunk; the units of the wave before this one are being built in git worktrees outside this checkout and reach the trunk one by one as each lands, so what a unit that has not landed provides is the promise of its plan, not code you can read. Fixed constraints: macOS and Linux only; Python standard library only at run time, floor 3.11, through uv; POSIX sh; product code under next/. A Sonnet builder writes each unit from its plan alone, and an Opus reviewer checks the result by rewrite/plans/widen/REVIEW-CHECKLIST.md.

Do not commit, branch, stash or push, and never use git to discard or restore files: other people's uncommitted work is in this tree.`

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    path: { type: 'string' },
    verdict: { type: 'string' },
    can_build_in_parallel: { type: 'array', items: { type: 'string' } },
    must_build_in_order: { type: 'array', items: { type: 'string' } },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          plans: { type: 'array', items: { type: 'string' } },
          problem: { type: 'string' },
          proposed_resolution: { type: 'string' },
        },
        required: ['id', 'severity', 'plans', 'problem', 'proposed_resolution'],
      },
    },
  },
  required: ['path', 'verdict', 'can_build_in_parallel', 'must_build_in_order', 'findings'],
}

phase('Review')
const review = await agent(
  `You are reviewing the plans of one wave of the widening across its planning groups, before any code is written from them. ${CONTEXT}

Wave ${WAVE} was planned in groups, one workflow a group: one plan a unit, a seam review a group, and a correcting integrator, which returned what the group shares with the others. The group returns:
${JSON.stringify(GROUPS)}
${GROUPS.some((g) => g.result_file) ? 'Where an entry names a result_file, the group return is the object at result.integrated of that JSON file (result.review beside it gives the seam review\'s counts): read each such file whole, with a short script if that is easier, before anything else.\n' : ''}
${NOTES_TEXT ? NOTES_TEXT.trim() + '\n\n' : ''}The plans of the wave are in ${DIR}/, one file a unit, named for the unit's key. One reviewer cannot read 26 plans of 28 KB, so read the returns first and collect from them the interfaces that cross groups: each line of provides_other_groups and needs_other_groups. Then read only the plans those entries cite or name, and in them the sections 3 and 4 that carry the crossing interface; do not read every plan in full. Read with them: rewrite/plans/widen/ORDER.md (the wave table, section 2 and section 6), rewrite/plans/widen/SHARED-FILES.md, and ${DIR}/paths.txt and ${DIR}/ORDER.md as far as they exist. Each entry of units[] also carries findings_claimed, the ids of the ledger findings that unit's plan claims to resolve; shared_rows, the rows the plan adds to files other units also touch; and edits, the files the plan changes but does not own, each with its hunk: the three stand in for the plan sections you do not read, and they are complete lists.

Find what crosses the groups, which the group reviews could not see:
- an interface one plan needs that no plan of the wave provides, or that is provided with a different name, signature, result shape or refusal case; a promise one group returned that the providing plan does not state in the same words;
- the same new shared name, constant, table, parser or helper defined by two plans, or a plan that violates a shared-file rule;
- from the returns' units[].shared_rows, and units[].files read together with units[].edits, two plans that both add rows to, or both edit, the same file without one owner and a stated division; a plan whose unit writes inside the fence, or inside another unit's lines in the wave's paths.txt;
- from shared_rows, commands registered in the dispatcher, and rows in the policy tables, that two plans each add, or that contradict; the wave's ORDER.md names where this matters;
- a need inside the wave with no exact promise, no provider, no cross test, or a provider that another wave builds, where the plan treats it as same-wave;
- from the returns' units[].findings_claimed, checked against ${TRIAGE}, the file that says which findings this wave takes and which unit takes each (a package can be split across waves, so the ledger's packages alone do not say): a finding that file assigns to a unit of this wave but that unit's findings_claimed lacks; a claimed finding the file assigns to no unit or to another unit; and a finding two plans both claim. Only if that file does not exist, fall back to the ledger: a finding whose package is built in this wave but that no plan claims;
- a failure that would be silent: a gate, a rule or a check that would pass or allow when it could not measure.
Then say which units can be built at the same time and which must be built in order, across the whole wave.

Write your report to ${DIR}/REVIEW-cross-groups.md with the Write tool. You may create or edit only that file. Return the structured result. Severity: "blocker" means the units would not fit together or a unit cannot be built from its plan; "major" means a real mismatch or gap that would cost a rebuild; "minor" is anything else. Give each finding an id (WC${WAVE}-1, and so on).`,
  { label: 'review:cross-groups', phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

const INTEGRATE_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    resolutions: {
      type: 'array',
      items: {
        type: 'object',
        properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'rejected', 'needs-a-person'] }, what_was_done: { type: 'string' } },
        required: ['id', 'outcome', 'what_was_done'],
      },
    },
    units_moved: { type: 'array', items: { type: 'string' } },
    needs_inside_wave: { type: 'array', items: { type: 'string' } },
    wave_seam: { type: 'string' },
    plan_files: { type: 'array', items: { type: 'string' } },
    next_triage: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, unit: { type: 'string' } }, required: ['id', 'unit'] } },
    needs_owner: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'resolutions', 'units_moved', 'needs_inside_wave', 'wave_seam', 'plan_files', 'next_triage', 'needs_owner'],
}

phase('Integrate')
let integrated = null
if (review) {
  integrated = await agent(
    `You are closing the planning of wave ${WAVE} of the widening: correcting the plans of every group so that the units they describe fit together, and writing the wave's planning record. ${CONTEXT}

The group returns, one per planning group: ${JSON.stringify(GROUPS)}${GROUPS.some((g) => g.result_file) ? ' — where an entry names a result_file, the return is the object at result.integrated of that JSON file: read each whole.' : ''}

A reviewer read the plans across the groups and wrote ${DIR}/REVIEW-cross-groups.md. Its findings:
${JSON.stringify(review.findings)}

Its view of the build order: can be built at the same time: ${JSON.stringify(review.can_build_in_parallel)}; must be built in order: ${JSON.stringify(review.must_build_in_order)}.${NOTES_TEXT}

First decide every finding and correct the plans with the Edit tool, keeping each plan under 28 KB and in its eight sections. Where two plans disagree about an interface, choose one form, taking it from the spec where the spec gives it, and make both plans state it identically. Where two plans write the same file, give the file one owner and say what the other unit hands to it. Every need of a unit built at the same time is stated twice, in the consumer's plan and in the provider's, as the exact promise the consumer codes against, with its signature, and names its cross test.

Then write the wave's record:
- Correct ${DIR}/ORDER.md (as far as it exists; else create it): the units of the wave and what each builds, each need inside the wave with its exact promise and the form it takes (promise, row, or after), and the text of the wave's seam, the mechanical change a widen-fix-open run builds in the worktree seam-<n> before the units that need it are cut.
- Correct ${DIR}/paths.txt in the same spirit (else create it): exact and disjoint within the wave; each unit's own lines, each sanctioned hunk in a file another unit or the slice owns, and each unit's spec files; keep the header and the format that rewrite/tools/unit_scope.py reads.
- Write ${DIR}/RESOLUTIONS.md: one line per finding of the cross review, and one line per finding of a group review that the group integrator did not settle. Each group return carries the ids it left open as open_findings, and what was done for each is in ${DIR}/RESOLUTIONS-<group>.md: take the line from there — its id, fixed, rejected or needs-a-person, and what was done.

Then return the assignments for wave ${NEXT_WAVE}'s triage file as next_triage: one entry per open or left-for-builder finding of the packages wave ${NEXT_WAVE} builds, and wave ${NEXT_WAVE} only, not the waves after it. Each entry is {"id": "<finding id>", "unit": "<unit key>"}: the unit of wave ${NEXT_WAVE} that takes it, chosen from the wave table of rewrite/plans/widen/ORDER.md; take hand-offs a plan states too. A finding whose ledger entry has no packages: do not invent an owner — list its id and its problem under needs_owner in your return instead, for the orchestrating session to triage. Return an empty array when nothing is assigned to wave ${NEXT_WAVE}. The orchestrating session writes the file itself.

You may create or edit only: the files of ${DIR}/, and rewrite/plans/widen/ORDER.md. The master ORDER.md you change only to move a unit to another wave or to change what waits for it, and you say so on its line in RESOLUTIONS.md and in your return as units_moved. Never edit under next/, rewrite/spec/, rewrite/history/ or rewrite/tools/, and never run rewrite/tools/findings.py, gen_packages.py or sections.py: the ledger and the generated files are the orchestrating session's. Return the structured result with one resolution per finding.`,
    { label: 'integrate:close', phase: 'Integrate', model: 'fable', effort: 'xhigh', schema: INTEGRATE_SCHEMA },
  )
}

return {
  wave: WAVE,
  groups: GROUPS.map((g) => g.group),
  review: review ? { path: review.path, verdict: review.verdict, findings: review.findings.length, blockers: review.findings.filter((f) => f.severity === 'blocker').length, majors: review.findings.filter((f) => f.severity === 'major').length } : null,
  integrated,
}
