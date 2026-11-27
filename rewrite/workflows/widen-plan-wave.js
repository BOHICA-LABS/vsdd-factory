export const meta = {
  name: 'vsdd-1-0-widen-plan-wave',
  description: 'Plan one group of a widening wave: a Fable planner a unit writes the unit plan to the unit template, an Opus reviewer checks the plans of the group against each other and the code, a Fable integrator corrects them',
  whenToUse: 'Once per planning group of a wave, all groups at once, after the wave before has launched. Reads the repository, the findings and rewrite/plans/widen/; writes only under rewrite/plans/widen/wave-N/. Pass args {wave, group, units, read_first?}; optional base {trunk, stack_top?} gives the trunk commit to read the code at and, when a stack exists, the key of its top worktree.',
  phases: [
    { title: 'Plan', detail: 'one Fable planner a unit, in parallel', model: 'fable' },
    { title: 'Review', detail: 'an Opus reviewer reads the plans of the group against each other and the code', model: 'opus' },
    { title: 'Integrate', detail: 'a Fable integrator corrects the plans, records what it decided and reports what the group shares with the other groups', model: 'fable' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const U = '/Users/jmagady/dev2/vsdd-factory-units'

if (typeof args !== 'object' || args === null) throw new Error('widen-plan-wave requires arguments: wave, group, units, and optionally read_first and base')
if (args.wave === undefined) throw new Error('widen-plan-wave is missing the argument wave: the number of the wave being planned')
if (args.group === undefined) throw new Error('widen-plan-wave is missing the argument group: the name of this planning group')
if (args.units === undefined) throw new Error('widen-plan-wave is missing the argument units: the units of the group, each a key or an object with a key')

const WAVE = String(args.wave)
const GROUP = String(args.group)
const UNITS = (Array.isArray(args.units) ? args.units : [args.units]).map((u) => (typeof u === 'string' ? { key: u } : u))
const READ_FIRST = args.read_first === undefined ? [] : Array.isArray(args.read_first) ? args.read_first : [args.read_first]
const BASE = args.base === undefined ? null : typeof args.base === 'string' ? { trunk: args.base } : args.base
if (BASE && !BASE.trunk) throw new Error('widen-plan-wave: base needs the trunk commit as base.trunk, and the key of the stack top worktree as base.stack_top when a stack exists')
if (!BASE && Number(args.wave) > 1) throw new Error('widen-plan-wave: a wave after the first needs base: base.trunk, the trunk commit, and base.stack_top, the key of the stack top worktree when a stack exists')

if (UNITS.length === 0) throw new Error('widen-plan-wave got no units for group ' + GROUP)
if (UNITS.some((u) => !u.key)) throw new Error('widen-plan-wave: every unit of group ' + GROUP + ' needs a key')
if (UNITS.length > 7) throw new Error('widen-plan-wave got ' + UNITS.length + ' units for group ' + GROUP + ': a group has at most seven units, so that this workflow stays under ten agents')

const DIR = 'rewrite/plans/widen/wave-' + WAVE
const TRIAGE = 'rewrite/findings/triage/widen-wave' + WAVE + '.json'
const ITEM = (v) => (typeof v === 'string' ? v : JSON.stringify(v))

// The prompts below cite this paragraph as "THE CODE TO PLAN FROM above", so every branch of it must
// open with that label. Without base, the code to plan from is the trunk's last commit.
const CODE_TO_PLAN_FROM = BASE
  ? `THE CODE TO PLAN FROM: the trunk commit ${BASE.trunk}. Read any file as that commit holds it with git -C ${ROOT} show ${BASE.trunk}:<path>, and treat the uncommitted files in the checkout as what they are: work in progress, not the base.${BASE.stack_top ? ` The stack's top is built out at ${U}/${BASE.stack_top} (a worktree of this repository, on branch widen/${BASE.stack_top}): read the code the closed units hold directly under that path.` : ' No stack top was named for this run: the trunk commit is all there is to read.'}`
  : `THE CODE TO PLAN FROM: the trunk, branch rewrite/v1, as its last commit holds it. Read any file as that commit holds it with git -C ${ROOT} show rewrite/v1:<path>, and treat the uncommitted files in the checkout as what they are: work in progress, not the base. No stack top was named for this run: the trunk commit is all there is to read.`

const CONTEXT = `Your working directory is the repository at ${ROOT}, on branch rewrite/v1. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin, in its second milestone, the widening. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

Where things are:
- The design is rewrite/spec/, one small file per thing. rewrite/spec/README.md introduces it; rewrite/spec/registry.toml and rewrite/spec/registry.d/ list every thing and the build package that delivers it; each package has a brief, rewrite/spec/packages/<ID>.md. rewrite/spec/conventions.md gives names, paths and model tiers; rewrite/spec/platform.md and rewrite/spec/topics/platform-proven*.md give the platform behaviour proven by experiment.
- The first milestone, the thin slice, is complete and on the trunk: one story was delivered through the real platform at both tiers on 2026-11-26. Its corrected plans are rewrite/plans/step-3/ to step-6/. The units of the wave before this one are being built in git worktrees outside this checkout and reach the trunk one by one as each lands: plan against the code as the trunk commit named below holds it and, for a unit that has not landed, against the interface its plan promises, and say in the plan which of the two you planned against. The uncommitted files in this checkout are the orchestrating session's record and the plans of this wave as they are written.
- The widening is ordered in rewrite/plans/widen/ORDER.md: 96 units in seven waves. How a unit is built, reviewed and landed is rewrite/plans/widen/ORCHESTRATION.md. The rule for every file that many units touch is rewrite/plans/widen/SHARED-FILES.md. The form of a unit plan, and the sixteen kinds of defect it exists to prevent, are rewrite/plans/widen/UNIT-TEMPLATE.md.
- Known problems are in a ledger: rewrite/findings/by-package/<ID>.md per package, rewrite/findings/ledger.json for all. What is open there is what a plan must resolve or hand on.

Fixed constraints: macOS and Linux only. Python is standard library only at run time, floor 3.11, started through uv. Shell is POSIX sh. Nothing is compiled. Product code goes under next/. Models for the build: a Sonnet builder writes the code from your plan alone, and an Opus reviewer checks the result by rewrite/plans/widen/REVIEW-CHECKLIST.md. The builder has not read the design the way you have, so the plan is what it works from.

${CODE_TO_PLAN_FROM}

Do not write or change anything under next/, rewrite/spec/, rewrite/findings/, rewrite/history/, rewrite/tools/ or rewrite/plans/step-*/, and do not commit, branch, stash or push; never use git to discard or restore files: other people's uncommitted work is in this tree.`

const PLAN_SCHEMA = {
  type: 'object',
  properties: {
    unit: { type: 'string' },
    path: { type: 'string' },
    summary: { type: 'string' },
    files_owned: { type: 'array', items: { type: 'string' } },
    files_extended: { type: 'array', items: { type: 'string' } },
    shared_files: { type: 'array', items: { type: 'string' } },
    provides: { type: 'array', items: { type: 'string' } },
    needs: { type: 'array', items: { type: 'string' } },
    needs_same_wave: { type: 'array', items: { type: 'string' } },
    new_shared_names: { type: 'array', items: { type: 'string' } },
    open_surfaces: { type: 'array', items: { type: 'string' } },
    findings_planned: { type: 'number' },
    findings_deferred: { type: 'number' },
    design_decisions: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['unit', 'path', 'summary', 'files_owned', 'files_extended', 'shared_files', 'provides', 'needs', 'needs_same_wave', 'new_shared_names', 'open_surfaces', 'findings_planned', 'findings_deferred', 'design_decisions', 'open_questions'],
}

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

const GROUP_RETURN_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    units: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          unit: { type: 'string' },
          files: { type: 'array', items: { type: 'string' } },
          findings_claimed: { type: 'array', items: { type: 'string' } },
          shared_rows: { type: 'array', items: { type: 'string' } },
          edits: { type: 'array', items: { type: 'string' } },
        },
        required: ['unit', 'files', 'findings_claimed', 'shared_rows', 'edits'],
      },
    },
    provides_other_groups: { type: 'array', items: { type: 'string' } },
    needs_other_groups: { type: 'array', items: { type: 'string' } },
    new_shared_names: { type: 'array', items: { type: 'string' } },
    needs_inside_wave: { type: 'array', items: { type: 'string' } },
    open_findings: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'units', 'provides_other_groups', 'needs_other_groups', 'new_shared_names', 'needs_inside_wave', 'open_findings', 'open_questions'],
}

phase('Plan')
const plans = await parallel(
  UNITS.map((u) => () =>
    agent(
      `You are planning one unit of wave ${WAVE} of the widening. ${CONTEXT}

YOUR UNIT, as the orchestrating session gave it: ${JSON.stringify(u)}

THE FENCE AND STORY-PATH CODE. What this wave may not write, and the rule for code that the story run executes, are stated in ${DIR}/ORDER.md section 1. A file fenced off is not planned here: if your unit needs one changed, say in the plan what its owner must change, and plan the loud refusal, with its test, that the unit gives when it meets the case meanwhile. Inside a file that the story run executes, the plan lists every statement the unit changes, by file and statement, with the story-path test that holds it and passes at the base; beyond those listed statements the unit adds functions, branches and rows, and it does not rename, move or reformat what is there.

READING, in this order, as instruction 1 of the template says: the template rewrite/plans/widen/UNIT-TEMPLATE.md, in full, before anything else, and follow every instruction in it; the unit's row in rewrite/plans/widen/ORDER.md and its needs in section 6 there; rewrite/plans/widen/SHARED-FILES.md; the wave's ${DIR}/ORDER.md and ${DIR}/paths.txt, as far as they exist; the findings assigned to the unit in ${TRIAGE}, as far as that file exists (each entry there names a finding id and the unit that takes it; read the finding's own entry in the ledger for its files, packages and path), otherwise the findings table of ${DIR}/ORDER.md; then the briefs, every spec file they list and the files those link to; the code at the base commit, read as THE CODE TO PLAN FROM above says. The orchestrating session adds these, to be read before the rest: ${READ_FIRST.length ? READ_FIRST.map(ITEM).join('; ') : '(nothing further)'}. Units of earlier waves may still be in flight; what is in flight and what the stack's top is, the files above say. Plan from the code on the trunk and the stack's top; the plan is corrected for what those units built before this one is cut.

OTHER PLANNERS. These units of your group are being planned at the same time: ${UNITS.filter((x) => x.key !== u.key).map((x) => x.key).join(', ')}. The other groups of the wave are planned at the same time too; you cannot see any of their plans. Where your unit meets theirs, state the interface exactly, taking it from the spec where the spec gives it, so that a reviewer can check the plans against each other; and say what the group provides to and needs of other groups.

Verify, do not recall: open every interface you cite in section 4 in the code at the base commit, read as THE CODE TO PLAN FROM above says. Run nothing that writes; an experiment belongs in a directory made with mktemp -d, never in the repository.

Write the plan to ${DIR}/${u.key}.md with the Write tool. You may create or edit only that one file; every other path in the repository is read-only to you. Keep the plan under 28 KB and in the eight sections of the template, and leave no section out.

Then return the structured result: files_owned, files_extended and shared_files as paths under next/; provides and needs one line per interface, with the exact signature; needs_same_wave one line per need of a unit built at the same time, with the promise cited; new_shared_names, each with the home that defines it; open_surfaces as section 5.4 of the template defines them; design_decisions one line each; open_questions only for what cannot be decided without a person or a probe.`,
      { label: `plan:${u.key}`, phase: 'Plan', model: 'fable', effort: 'xhigh', schema: PLAN_SCHEMA },
    ),
  ),
)
const missing = UNITS.filter((_, i) => !plans[i]).map((u) => u.key)
if (missing.length) log(`Plans that did not return: ${missing.join(', ')}`)
const done = plans.filter(Boolean)

phase('Review')
const review = await agent(
  `You are reviewing the plans of one planning group of wave ${WAVE} of the widening, before any code is written from them. ${CONTEXT}

The group is ${GROUP}; its units are ${UNITS.map((u) => u.key).join(', ')}. One Fable planner wrote one plan a unit, unable to see the others: ${done.map((p) => p.path).join(', ')}.${missing.length ? ` These units have no plan because their planner did not return: ${missing.join(', ')}; report that as a blocker.` : ''} What the planners reported:
${JSON.stringify(done.map((p) => ({ unit: p.unit, files_owned: p.files_owned, files_extended: p.files_extended, shared_files: p.shared_files, provides: p.provides, needs: p.needs, needs_same_wave: p.needs_same_wave, new_shared_names: p.new_shared_names, open_surfaces: p.open_surfaces, design_decisions: p.design_decisions, open_questions: p.open_questions })))}

Read every plan of the group in full. Read with them: rewrite/plans/widen/SHARED-FILES.md, rewrite/plans/widen/ORDER.md section 6, and ${DIR}/ORDER.md and ${DIR}/paths.txt as far as they exist (${DIR}/ORDER.md carries, in its planning-groups table, the row that says what this group's seam review looks at). Read the code at the base commit, as THE CODE TO PLAN FROM above says, where a seam is in doubt. Find the problems that would only show up when the units are put together:
- an interface one plan needs that no plan provides, or that is provided with a different name, signature, result shape or refusal case, above all between the units of this group and the other groups;
- two plans that write the same file without saying how they avoid colliding, that each define the same function, record, table or command, or that violate a shared-file rule of SHARED-FILES.md;
- a plan whose unit writes inside the fence, or inside the lines of another unit in the wave's paths.txt;
- a design decision in one plan that contradicts a decision in another, a spec file, or a proven platform fact;
- a plan that does not fit the code at the base commit, or that assumes an interface the slice's plans promise in a form the code does not have;
- a need inside the wave taken without the promise it cites, or with no cross test named for it;
- a finding from the ledger that a plan says it resolves, where the stated change would not resolve it;
- a failure that would be silent, above all a gate, a rule or a check that would pass or allow when it could not measure.
Then say which units of the group can be built at the same time without touching the same files, and which must be built in order and why.

Write your report to ${DIR}/REVIEW-${GROUP}.md with the Write tool. You may create or edit only that file. Return the structured result. Severity: "blocker" means the units would not fit together or a unit cannot be built from its plan; "major" means a real mismatch or gap that would cost a rebuild; "minor" is anything else. Give each finding an id (WG${WAVE}-${GROUP}-1, and so on).`,
  { label: `review:${GROUP}`, phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

phase('Integrate')
let integrated = null
if (review) {
  integrated = await agent(
    `You are correcting the plans of one planning group of wave ${WAVE} of the widening so that the units they describe fit together. ${CONTEXT}

The group is ${GROUP}. Its plans are ${done.map((p) => p.path).join(', ')}. A reviewer read them against each other, the shared-file rules and the code, and wrote ${DIR}/REVIEW-${GROUP}.md. Its findings:
${JSON.stringify(review.findings)}

Its view of the build order: can be built at the same time: ${JSON.stringify(review.can_build_in_parallel)}; must be built in order: ${JSON.stringify(review.must_build_in_order)}.

Decide every finding and correct the plans with the Edit tool. Where two plans disagree about an interface, choose one form, taking it from the spec where the spec gives it, and make both plans state it identically. Where two plans write the same file, give the file one owner and say what the other unit hands to it. Where a plan needs something from the fence or from another group, the needing plan states the need and the exact promise it codes against. Keep every plan under 28 KB and in its eight sections.

Then write ${DIR}/RESOLUTIONS-${GROUP}.md with the Write tool: one line per finding of the review above — its id, whether it is fixed, rejected or needs-a-person, and what was done — so that the wave's close can carry what you did not settle.

You may create or edit only these files: the plans above and ${DIR}/RESOLUTIONS-${GROUP}.md. Nothing else.

Then return the structured result: units, one entry a unit of the group, with the files it owns, the ids of the ledger findings its plan claims to resolve as findings_claimed, as shared_rows the rows it adds to files other units also touch — commands registered in the dispatcher, rows in the policy tables, rows added to shared or additive files — each as <file>: <the row, in a few words>, and as edits every file the plan changes but does not own (from its section 2 and what its planner reported as files_extended), each as <file>: <the hunk, in a few words>. These four lists are complete, never shortened to fit: the wave's close checks the groups against each other from them and does not read those sections of the plans. Keep the other fields, the prose, under 4 KB altogether: provides_other_groups and needs_other_groups, one line per interface that crosses to another group, with its exact signature; new_shared_names, each with the one home that defines it; needs_inside_wave, each need of a unit of this wave built at the same time, with its exact promise; open_findings, the ids of the review's findings that are not fixed; open_questions only for what a person or a probe must settle.`,
    { label: `integrate:${GROUP}`, phase: 'Integrate', model: 'fable', effort: 'xhigh', schema: GROUP_RETURN_SCHEMA },
  )
}

return {
  wave: WAVE,
  group: GROUP,
  missing,
  plans: done.map((p) => ({ unit: p.unit, path: p.path, summary: p.summary, files_owned: p.files_owned, shared_files: p.shared_files, findings_planned: p.findings_planned, findings_deferred: p.findings_deferred, open_questions: p.open_questions })),
  review: review ? { path: review.path, verdict: review.verdict, findings: review.findings.length, blockers: review.findings.filter((f) => f.severity === 'blocker').length, majors: review.findings.filter((f) => f.severity === 'major').length } : null,
  integrated,
}
