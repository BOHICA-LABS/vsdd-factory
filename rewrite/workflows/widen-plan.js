export const meta = {
  name: 'vsdd-1-0-widen-plan',
  description: 'Plan the widening of the 1.0 build from the thin slice to all 86 packages: the waves and units, how units are built in isolated git worktrees and merged, and the unit plan template and review checklist drawn from what the slice taught',
  whenToUse: 'While the thin slice finishes. Reads rewrite/spec/, rewrite/plans/, rewrite/findings/, rewrite/STATE.md and next/; writes rewrite/plans/widen/ only.',
  phases: [
    { title: 'Plan', detail: 'three planners: the order of work; building in isolated worktrees; the unit template and review checklist', model: 'fable' },
    { title: 'Review', detail: 'one reviewer checks the three against the registry, the code and git itself', model: 'opus' },
    { title: 'Integrate', detail: 'one planner corrects them and names the units of the first wave', model: 'fable' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'

const CONTEXT = `Your working directory is the repository at ${ROOT}, on branch rewrite/v1. This is vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin that builds software from a specification. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

Where things are:
- rewrite/STATE.md is the record of the whole rewrite. Read it in full first: where each piece stands, the user's standing rules, what has been learned that changes how to work, how the work is done (the workflow scripts, the ledger, the checks).
- The design is rewrite/spec/, one small file per thing (rewrite/spec/README.md gives the layout). rewrite/spec/registry.toml and rewrite/spec/registry.d/ list every thing and the build package that delivers it. There are 86 build packages; each has a brief, rewrite/spec/packages/<ID>.md, with what it delivers, the files it implements and what it depends on. rewrite/spec/packaging/build-plan.md gives the order of work and the rules the order follows, and its section "The thin slice" says which packages the first milestone builds, and how deep.
- The thin slice is the first milestone: one story delivered on a sample project through the real platform. It is built in six steps from the plans in rewrite/plans/step-3/ to step-6/ (each has an ORDER.md). Steps 1 to 3 are built; step 4 is nearly built; steps 5 and 6 follow. A package on the slice is built only as deep as one story needs; the rest of it waits for the widening. The code is under next/ (the plugin is next/plugins/vsdd-factory/).
- Known problems are in a ledger: rewrite/findings/by-package/<ID>.md lists the findings a package must deal with, each with a status (open; left-for-builder, meaning the design is settled and the code must follow, usually with a concrete resolution). rewrite/findings/results/ holds the result of every build and fix run of the slice, including what each review found.
- rewrite/BACKLOG.md lists what the user put off until after 1.0.

What the user has said that shapes this plan:
- Models: Fable at extra-high effort plans, Sonnet at extra-high effort writes code, Opus at extra-high effort reviews; a workflow whenever one applies; under ten agents in one workflow, so several workflows run side by side.
- "we dnt have to worry to much about cost at this point, we need to get this done (and done correctlly) as fast as we can, while still delivering on quality and testing". Wall-clock time is the thing to cut. The independent review, the confirmation after each fix and the checks on a quiet tree are not.
- Local commits are now allowed at step boundaries (they were not while the slice was built, which is why every slice unit shared one working tree, two or three at a time, and met each other's half-written files). The branch rewrite/v1 is pushed; a push happens only when the user asks. No AI attribution or session trailer in a commit message, never --no-verify, never a force-push of main.
- Every finding gets a recorded outcome. The work must survive a compaction and a cold start: everything needed to continue is in files.
- The two-clone proof of team use (package M5) is a gate for cutover beside the greenfield and brownfield proofs (E3, E4). Team delivery supports GitHub only in 1.0.

Do not write or change anything under next/, rewrite/spec/, rewrite/findings/, rewrite/history/, rewrite/tools/, rewrite/workflows/ or the plans of steps 3 to 6. Do not commit, branch, stash or push in this repository, and never use git here to discard or restore files: builders are working in this tree. Experiments with git are made in a scratch clone (git clone --depth 1 file://${ROOT} into a directory made with mktemp -d), never here. Run Python with -B.`

const PARTS = [
  {
    key: 'order',
    out: 'rewrite/plans/widen/ORDER.md',
    title: 'the order of work: waves and units for every package',
    task: `Write rewrite/plans/widen/ORDER.md: the order in which the rest of 1.0 is built.

Read every package brief, the build plan, the by-package findings lists, and enough of next/ to know what is there. Then:
1. One table of all 86 packages: for each, what exists today (nothing; built to slice depth, with what is still missing; built whole), what it depends on, and the unit and wave that builds or finishes it. No package is left out and none is placed twice. A package the slice built in part is finished by a unit that says exactly which part remains (the briefs and the step plans' "left for when the build widens" lists say).
2. Units. A unit is what one builder and one reviewer carry in one run of three to four hours: one package, a part of a large one, or a few small related ones. Give each a key, a title, its packages, the directories and files it will own, the units it must come after, and the units it may be built beside because they own disjoint files. Size them from what the slice showed (rewrite/findings/results/step3-*.json and step4-*.json: a unit of about ten source files and ten test files took one build and two to four fix rounds). Be concrete about files that many units touch (the hook registry rows, the command registration, the schemas and the generated prelude, the roster, the lint tables, universal.test.mjs): name one owner or one rule for each, because those are where the slice's units collided.
3. Waves. A wave is a set of units that can be built at the same time, each in its own git worktree, and merged together at its end. Make the waves as wide as the dependencies allow: the aim is the fewest waves, not the fewest units per wave. Say for each wave what must be merged and green before it starts.
4. Wave 1 is special: it starts now, while the thin slice is still being finished (step 4's last unit, step 5 and step 6 are being built in the main working tree, then the first real run is made). Put in wave 1 every unit whose dependencies are already built and confirmed and that owns no file the remaining slice units own (rewrite/plans/step-4/ORDER.md, step-5/ORDER.md and step-6/ORDER.md give those). Say what each such unit must not touch, and what happens to it if the first real run changes something it built on.
5. The proofs and the end: where the greenfield proof (E3), the brownfield proof (E4) and the two-clone proof (M5) sit, what must be true before each starts, and that the three may run at the same time; then documents, release tooling and cutover. Feature-flag packages F1 to F6 and team packages M1 to M6 follow the order the build plan gives them, but place them in waves like everything else, as early as their dependencies allow.
6. The critical path: the longest chain of units, in order, with nothing that could be moved off it left on it; and an estimate of the number of waves.
Keep it under 30 KB; link to briefs and plans by path instead of copying them.`,
  },
  {
    key: 'orchestration',
    out: 'rewrite/plans/widen/ORCHESTRATION.md',
    title: 'how units are built in isolated git worktrees and merged',
    task: `Write rewrite/plans/widen/ORCHESTRATION.md: how many units are built at the same time without sharing a working tree, and how their work comes together.

The slice was built with every unit in one working tree, because nothing could be committed. rewrite/workflows/slice-build-unit.js and slice-fix-open.js show how a unit is run today (one Sonnet builder, one Opus reviewer, up to two Sonnet fix and Opus confirm passes, findings and outcomes written as files under rewrite/findings/), and rewrite/STATE.md says what that cost: units met each other's half-written files, a reviewer saw another unit's failures, and only two or three could run at once. Commits are now allowed, so each unit can have its own git worktree and branch. Design that, concretely enough that the orchestrating session can run it tomorrow:
1. Worktrees and branches: where a unit's worktree lives on disk (outside the repository directory), its branch name, the commit it is cut from, who creates and removes it (the orchestrating session, with plain git, before it launches the unit's workflow), and how the unit's agents are pointed at it (every path they are given is inside that worktree; say what a workflow step can and cannot do outside the session's own directory, and what must be probed first). The Bash sandbox of an agent refuses writes under .git/worktrees/ of the repository: say what that means for an agent that commits inside a linked worktree, and design around it (for example the agents never commit, and the orchestrating session commits the unit's worktree when the unit reports).
2. Running the checks in a worktree: the virtual environment is not tracked (next/.venv), uv may not reach the package index from a sandboxed shell, and a __pycache__ under next/plugins/ fails two checks. Say exactly how a builder and a reviewer run tools/check.py, the pytest suite, the node suites and tools/build.py in a unit's worktree.
3. The process record without merge conflicts: today every agent writes rewrite/findings/outcomes/<unit>.json and sources/extra-<unit>.json and runs rewrite/tools/findings.py build, which rewrites ledger.json, by-package/ and outcomes/ORDER. In parallel worktrees those generated files conflict on every merge. Decide what a unit writes (its own new files only), what only the orchestrating session regenerates after a merge, and whether the generated files should stop being tracked. The same for the other generated files (the stamped prelude regions, hooks/hooks.json, the package briefs, source-index.json): one rule, and who runs the generator when.
4. Merging a wave: the order in which unit branches are merged into rewrite/v1, what is checked after each merge and after the last (every check on a quiet tree), what happens on a conflict (who resolves it, and by what rule when two units changed a shared file such as the hook registry), and when the orchestrating session commits and takes a snapshot. A unit that finishes early may be merged early if the units still running are told; say when that is safe.
5. A unit that needs something another unit of the same wave is building, or finds a defect in a file it does not own: what it does (it never works around it with a copy), and how the orchestrating session routes it.
6. The workflow scripts: say what must change in slice-build-unit.js and slice-fix-open.js to make widen-build-unit.js and widen-fix-open.js (arguments, the worktree path, what the agents are told, what they return), and what the orchestrating session does before and after each. Do not write the scripts; give their arguments and the text that changes.
7. Resuming: what rewrite/STATE.md must hold so that a cold session can tell, for each unit in flight, whether its worktree exists, what state it is in, and how to carry on.
8. What must be tried before the first wave is launched, as a short list of probes with a pass condition each.
Try the git mechanics you propose in a scratch clone (two worktrees, a change to the same generated file in both, the merges, the checks from a worktree with the main checkout's virtual environment) and write down only what you saw. Keep it under 30 KB.`,
  },
  {
    key: 'template',
    out: 'rewrite/plans/widen/UNIT-TEMPLATE.md and rewrite/plans/widen/REVIEW-CHECKLIST.md',
    title: 'the unit plan template and the review checklist, from what the slice taught',
    task: `Write two files.

rewrite/plans/widen/UNIT-TEMPLATE.md: the form every widening unit's build plan takes, with the instructions to the planner who fills it in. Start from the eight sections the slice plans use (rewrite/plans/step-4/gates.md is a good example; rewrite/workflows/slice-step-4-plan.js gives the wording asked of the planners) and change it by what the slice showed. Read the results of every slice unit (rewrite/findings/results/*.json: the review's findings, what the confirmations reopened, what was left) and rewrite/STATE.md's section on what has been learned, and find the kinds of defect that came back unit after unit. Each such kind becomes something the plan must state up front, so that the builder does not make it and the first review does not have to find it. Kinds the orchestrating session has seen, which you check against the results and add to: a test that cannot fail (it passes with the code it tests removed); a ledger finding marked fixed when only part of it was built; a result promised by the plan that the code returns in another shape on one path (the cached path, the refusal path); a check that passes or allows when it cannot measure; a rule or parser that lists what to stop instead of what to allow, and is extended one spelling at a time; a helper that works only on the builder's machine (an untracked fixture; a path under a temporary tree); a fix that opens the next gap beside it; two units that each define the same thing; a spec sentence left saying what the code no longer does. For each kind say what the plan must contain to prevent it.

rewrite/plans/widen/REVIEW-CHECKLIST.md: what the reviewer of a widening unit does, in order, and what counts as a finding at each severity. It keeps what worked in the slice (rerun every check; check each promised interface against the code; break the code in a scratch copy and see that a test fails; check each ledger outcome the builder recorded) and adds a stop rule, because the slice showed that an adversarial search for new cases never ends on some kinds of code: say what a reviewer and a confirmer look for, what they record as a single minor entry for a later package instead of as a reason to keep the unit open, and when a unit is done. State the rule the orchestrating session now follows: a fix round runs two passes; after that only a blocker or major on the path of ordinary use gets another round, and the rest is assigned to the package that must settle it, with a concrete resolution.

Both files together under 30 KB. Write for a reader who has not seen the slice being built.`,
  },
]

const PART_SCHEMA = {
  type: 'object',
  properties: {
    part: { type: 'string' },
    paths: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
    decisions: { type: 'array', items: { type: 'string' } },
    assumes_of_the_other_parts: { type: 'array', items: { type: 'string' } },
    tried: { type: 'array', items: { type: 'string' } },
    open_questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['part', 'paths', 'summary', 'decisions', 'assumes_of_the_other_parts', 'tried', 'open_questions'],
}

phase('Plan')
const parts = await parallel(
  PARTS.map((p) => () =>
    agent(
      `You are planning how the rest of a large build is carried out. ${CONTEXT}

YOUR PART: ${p.title}. Two other planners are writing the other parts at the same time (${PARTS.filter((x) => x.key !== p.key).map((x) => x.title).join('; ')}); you cannot see their work, so state what you assume of it.

${p.task}

Write with the Write tool. Then return the structured result: paths of the files you wrote; decisions as one line each; assumes_of_the_other_parts as one line each; tried as what you ran and saw, if anything; open_questions only for what cannot be settled without the user or a probe.`,
      { label: `plan:${p.key}`, phase: 'Plan', model: 'fable', effort: 'xhigh', schema: PART_SCHEMA },
    ),
  ),
)
const missing = PARTS.filter((_, i) => !parts[i]).map((p) => p.key)
if (missing.length) log(`Parts that did not return: ${missing.join(', ')}`)
const done = parts.filter(Boolean)

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    path: { type: 'string' },
    verdict: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
          files: { type: 'array', items: { type: 'string' } },
          problem: { type: 'string' },
          proposed_resolution: { type: 'string' },
        },
        required: ['id', 'severity', 'files', 'problem', 'proposed_resolution'],
      },
    },
  },
  required: ['path', 'verdict', 'findings'],
}

phase('Review')
const review = await agent(
  `You are reviewing the plan for how the rest of a large build is carried out, before anything is built from it. ${CONTEXT}

Three planners, working at the same time and unable to see each other's work, wrote: rewrite/plans/widen/ORDER.md (waves and units for every package), rewrite/plans/widen/ORCHESTRATION.md (building units in isolated git worktrees and merging them), and rewrite/plans/widen/UNIT-TEMPLATE.md with REVIEW-CHECKLIST.md.${missing.length ? ` These parts are missing because their planner did not return: ${missing.join(', ')}; report that as a blocker.` : ''}

What the planners reported:
${JSON.stringify(done.map((p) => ({ part: p.part, decisions: p.decisions, assumes_of_the_other_parts: p.assumes_of_the_other_parts, tried: p.tried, open_questions: p.open_questions })))}

Read all of them in full, then check:
- The order. Every one of the 86 packages of the registry appears once and only once; no unit starts before a unit it depends on (check against the depends_on of each brief and the rules of build-plan.md); a package the slice built in part has its remainder named, and the remainder is what the briefs and the step plans say is left; units of one wave own disjoint files, and each file that many units touch has one owner or one rule; the waves are as wide as the dependencies allow (name a unit that could move earlier); wave 1 holds nothing that depends on an unbuilt slice unit and nothing that owns a file the remaining slice units own (rewrite/plans/step-4/ORDER.md, step-5/ORDER.md, step-6/ORDER.md); the critical path is right.
- The orchestration, by doing it. In a scratch clone (git clone --depth 1 file://${ROOT} into a directory made with mktemp -d; never in this repository) carry out the procedure as written: create two unit worktrees, make each change a tracked generated file and add files of its own under rewrite/findings/, run the checks from a worktree the way the document says, merge both, regenerate. Report every step that does not work as written, every conflict the rules do not resolve, and anything the document assumes of the platform (what an agent of a workflow can write outside the session's directory, what the sandbox refuses) that nothing has shown.
- The template and the checklist against the record: take three units of the slice whose reviews found the most (rewrite/findings/results/step4-rules.json, step4-gates.json, step3-survey.json) and ask of each major finding whether a plan written to the template would have prevented it, and whether a review run to the checklist would have found it and would have known when to stop. Report the kinds that would still get through.
- The three against each other: the same thing named or sized differently, a rule in one that another contradicts, a step nobody owns (who writes a wave's unit plans, who creates worktrees, who commits).
- Against the user's rules in rewrite/STATE.md: models and effort per role, under ten agents in a workflow, the git rules, a recorded outcome for every finding, surviving a cold start, the mirror rule for a new capability, the three proofs as the gate for cutover.

Write your report to rewrite/plans/widen/REVIEW.md with the Write tool. Do not modify any other file. Return the structured result. Severity: "blocker" means the widening could not be run from these documents, or would lose or corrupt work; "major" means a real mismatch or gap that would cost a wave or a rebuild; "minor" is anything else. Give each finding an id (WP-1, ...).`,
  { label: 'review', phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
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
    waves: { type: 'number' },
    units: { type: 'number' },
    wave_1: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          key: { type: 'string' },
          title: { type: 'string' },
          packages: { type: 'string' },
          owns: { type: 'string' },
          must_not_touch: { type: 'string' },
        },
        required: ['key', 'title', 'packages', 'owns', 'must_not_touch'],
      },
    },
    probes_before_wave_1: { type: 'array', items: { type: 'string' } },
    scripts_to_write: { type: 'array', items: { type: 'string' } },
    questions_for_the_person: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'resolutions', 'waves', 'units', 'wave_1', 'probes_before_wave_1', 'scripts_to_write', 'questions_for_the_person'],
}

phase('Integrate')
let integrated = null
if (review) {
  integrated = await agent(
    `You are correcting the plan for how the rest of a large build is carried out, so that the orchestrating session can run it. ${CONTEXT}

The documents are in rewrite/plans/widen/: ORDER.md, ORCHESTRATION.md, UNIT-TEMPLATE.md and REVIEW-CHECKLIST.md. A reviewer checked them against the registry, the code, each other and git itself, and wrote REVIEW.md. Its findings:
${JSON.stringify(review.findings)}

What the planners left open:
${JSON.stringify(done.map((p) => ({ part: p.part, open_questions: p.open_questions })))}

Decide every finding and correct the documents with the Edit tool. Where two documents disagree, choose one form and make both state it. Keep each under 30 KB. Then add to ORDER.md a last section, "For the orchestrating session", that says in order what it does next: the probes to run before wave 1, the scripts to write, how the unit plans of wave 1 are written (one planning workflow per group of units, on the model of rewrite/workflows/slice-step-4-plan.js, with the template), how wave 1 is launched, and what is asked of the user with the default that stands if they do not answer. Write rewrite/plans/widen/RESOLUTIONS.md with one line per review finding.

You may create or edit only files in rewrite/plans/widen/. Return the structured result: one resolution per finding; the number of waves and units; the units of wave 1 with what each owns and must not touch; the probes; the scripts to write; the questions.`,
    { label: 'integrate', phase: 'Integrate', model: 'fable', effort: 'xhigh', schema: INTEGRATE_SCHEMA },
  )
}

return {
  missing,
  parts: done.map((p) => ({ part: p.part, paths: p.paths, summary: p.summary, decisions: p.decisions, tried: p.tried, open_questions: p.open_questions })),
  review: review ? { path: review.path, verdict: review.verdict, findings: review.findings, blockers: review.findings.filter((f) => f.severity === 'blocker').length, majors: review.findings.filter((f) => f.severity === 'major').length } : null,
  integrated,
}
