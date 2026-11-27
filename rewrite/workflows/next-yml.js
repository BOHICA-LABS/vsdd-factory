export const meta = {
  name: 'next-yml',
  description: 'Write the root next.yml (decision D39, answer 15) as a generated copy of the CI workflow of next/, review it, fix and confirm',
  phases: [
    { title: 'Build', detail: 'the generator, its tests and the generated root workflow', model: 'sonnet' },
    { title: 'Review', detail: 'independent review against ci.yml, the spec and the platform documentation', model: 'opus' },
    { title: 'Fix', detail: 'each finding fixed, with a test where one applies', model: 'sonnet' },
    { title: 'Confirm', detail: 'each fix confirmed; new findings named', model: 'opus' },
  ],
}

const R = '/Users/jmagady/dev2/vsdd-factory'

const COMMON = `
You work in the main checkout ${R} (branch rewrite/v1). Rules that hold for every step of this task:
- The files of this task are exactly three: rewrite/tools/gen_next_yml.py, rewrite/tools/test_gen_next_yml.py and .github/workflows/next.yml. You create or change no other file in the repository. The root CLAUDE.md says to create nothing outside next/ and that rewrite/ is the orchestrating session's: the root workflow file is the one exception, by decision D39 answer 15, and the orchestrating session hands you the two files under rewrite/tools/ with this task.
- You never stage, commit, stash, reset, check out or push anything. The orchestrating session commits. \`git status --short\` shows other modified files (CLAUDE.md, rewrite/STATE.md, rewrite/LOG.md, rewrite/WARMUP.md, and perhaps files under rewrite/spec or rewrite/plans that another round is editing): they are not yours; do not touch, revert or report them.
- You change nothing under next/ (next/.github/workflows/ci.yml is read only) and no other workflow under .github/workflows/.
- Anything you try (a break, a variant of ci.yml, a hand-edited copy) is done in a scratch directory you made with mktemp -d in that call; you remove only what you made. The generator and its tests take the source and the output as arguments so that no test and no trial writes the real root file.
- Python runs with -B, always: a __pycache__ under next/plugins makes two checks fail for everyone. If you leave a __pycache__ anywhere under rewrite/tools or next/, remove it.
- You install nothing (no brew, pip, npm, uv tool). actionlint is already at /opt/homebrew/bin/actionlint. You start no real claude session and you read, copy, change or write nothing under the user's Claude Code configuration (~/.claude, ~/.claude.json, CLAUDE_CONFIG_DIR).
- A request to an outside service (reading an action's files or the GitHub documentation) carries nothing about this user, this project's name or this repository: fetch public pages by their public address only.
- This machine is very heavily loaded (a load average near 450). Do not run the test suites of next/. The one file of next/ you may run is tests/lint/test_ci_workflow.py, and only if you need its answer (cd ${R}/next && uv run --no-sync python -B -m pytest -q -p no:cacheprovider tests/lint/test_ci_workflow.py); importing its reader by path from a script of yours is cheaper and is what the tests do.
- A command that runs longer than one Bash call may: start it in the background with its output in a file under a directory you made with mktemp -d, then wait for it inside your turn with foreground calls of the form: until [ -s <file> ] || ! ps -p <pid> >/dev/null 2>&1; do sleep 10; done; tail -n 8 <file>. Your turn's end is your report: never end a turn while a command you started is still running or a part of the task is still to do.
- Write everything in English.
`

const TASK = `
THE TASK

Decision D39, answer 15 (rewrite/spec/decisions-later-2.md, the row 15 of D39's table) and the last paragraph of rewrite/spec/packaging/ci.md: while the rewrite is on its branch, a workflow at the repository root runs the jobs of next/.github/workflows/ci.yml on every push of the rewrite branch, rewrite/v1. It is the one file the rewrite creates outside next/, and cutover step X3 deletes it (rewrite/spec/packaging/cutover-steps.md). ci.yml landed on the trunk today (the unit ci, package B7). It is written for the layout after the cutover, where the content of next/ is the repository root, so on this branch each of its jobs must run with next/ as its working directory. The branch is pushed only on the user's word, so nobody can run the file on GitHub while you work: the first push is the build's only Linux run and its only run on GitHub, and it must not be spent on a mistake that reading would have found.

Read first: next/.github/workflows/ci.yml; rewrite/spec/packaging/ci.md; next/tests/lint/test_ci_workflow.py (the head comment, load_ci, general_problems, the core_* functions: it is the lint that holds ci.yml, and its reader is the one to parse both files with); the on: blocks of the four other files under .github/workflows/ (the old system's: read only).

THE PLAN (made by the orchestrating session; where you find it wrong, say so in your return and do what is right, with the reason)

1. .github/workflows/next.yml is generated and never edited by hand. rewrite/tools/gen_next_yml.py (standard library only, Python 3.11 or later, the style of the other tools in rewrite/tools/) reads ci.yml as text and writes the root file. Arguments: --source (default next/.github/workflows/ci.yml under the repository the script lies in), --out (default .github/workflows/next.yml there), --check (write nothing; exit 0 when the file at --out is byte for byte what would be written, exit 1 with a unified diff when it differs or is missing). Units still to be built add jobs to ci.yml below its marker line (git-floor, in a container; team; e2e-smoke); after each lands, the orchestrating session runs the generator again. So the generator carries a job it has never seen, or it refuses: see 3.

2. What differs from ci.yml, and nothing else: every other line is byte-identical and in the same order.
   a. The first comment line gives way to a header comment: generated by rewrite/tools/gen_next_yml.py from next/.github/workflows/ci.yml; not edited by hand; decision D39, answer 15; deleted at cutover step X3.
   b. name: next. The old root workflow .github/workflows/ci.yml is also named ci; the two must be told apart on GitHub.
   c. on: a push of rewrite/v1, and nothing else. No pull_request (the old root workflows cover pull requests into main and develop, and this branch is watched by its pushes). No workflow_dispatch (a manual run is offered only for a workflow file that is on the default branch, and this file is not: check that against the documentation and say what you found).
   d. The concurrency group's prefix becomes next-, so that the group can never be shared with the old root workflow (read its group).
   e. defaults.run gains working-directory: next.
   f. defaults.run does not reach a uses: step. So every path such a step reads from the workspace gets the prefix next/: today node-version-file: .nvmrc. For each action ci.yml uses, at the version or commit it pins (actions/checkout@v6, astral-sh/setup-uv at the pinned commit, actions/setup-node@v7), read its action.yml and README at that ref on github.com and find what else it reads from the workspace root by default: for setup-uv, where it looks for the uv version (pyproject.toml, uv.toml), a .python-version, the cache key's dependency glob, and whether it has a working-directory input; for setup-node, package.json engines or a lockfile for caching. Where an action would behave differently from the root of this branch than from the root after cutover, the generated step gets the input that makes it the same (for setup-uv, most likely working-directory: next). Say in your return, per action: the ref you read, what you read, what you concluded, what the generator does.
   g. Nothing in a run: text is rewritten. Check each run: text of ci.yml for a path that is relative to something other than the working directory, and report one as a finding instead of patching it.

3. Refuse, never guess. The generator exits 2, names the line of ci.yml and says what a person must decide, when ci.yml holds something whose meaning depends on the working directory and that rule 2 does not cover. At least: a with: key that is not in the generator's table (the table says for each known key whether its value is a workspace path or not, and holds the keys ci.yml uses today plus the documented inputs of the three actions you read); a working-directory: key anywhere in ci.yml; a paths: or paths-ignore: filter; hashFiles(; github.workspace or GITHUB_WORKSPACE; a uses: of a local action (./); volumes: under container: or services:; an action the table does not know; a top-level key it does not know. A container: key by itself is carried (defaults.run.working-directory still applies inside a container job: check that in the documentation). The header of the generator lists the refusals, so that whoever meets one knows where to add a rule.

4. The generator works on text, by line, with the indentation ci.yml has (the lint holds its shape), not through a YAML library. It must not rewrite a line inside a run: | block or a comment that merely looks like a key (a script line "name: x", a comment that mentions .nvmrc).

5. rewrite/tools/test_gen_next_yml.py: standard library unittest, run as python3 -B rewrite/tools/test_gen_next_yml.py from the repository root; every test works on scratch copies. It shows at least: (1) the output for today's ci.yml parses with load_ci of next/tests/lint/test_ci_workflow.py (imported by path) and, job for job and step for step, equals ci.yml's parse but for the differences rule 2 names, each asserted by name; (2) --check exits 0 on a fresh output, 1 after a one-character change of the output, 1 when the output is missing; (3) a job appended below the marker line is carried whole and byte-identical; (4) each refusal of rule 3 exits 2 and its message names the line; (5) a run: | block holding lines that look like keys comes out byte-identical; (6) running the generator twice gives the same bytes, the file ends with one newline and holds no tab; (7) the real root file is current (the same as --check on the defaults).

6. Then write the real file with the generator, and run and report: the tests; python3 -B rewrite/tools/gen_next_yml.py --check; actionlint on the generated file and, for comparison, on ci.yml (its version; every message; a message it gives for ci.yml as well is reported as a finding about ci.yml, not patched in the generator); which of the core_* checks of test_ci_workflow.py hold when given the generated file's parse, and for each that does not, why that is expected or what it shows.
`

const FINDING = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    severity: { type: 'string', enum: ['blocker', 'major', 'minor'] },
    file: { type: 'string' },
    problem: { type: 'string' },
    proposed_fix: { type: 'string' },
  },
  required: ['id', 'severity', 'file', 'problem', 'proposed_fix'],
}

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    actions_read: { type: 'array', items: { type: 'object', properties: { action: { type: 'string' }, ref: { type: 'string' }, read: { type: 'string' }, concluded: { type: 'string' }, generator_does: { type: 'string' } }, required: ['action', 'ref', 'read', 'concluded', 'generator_does'] } },
    checks: { type: 'array', items: { type: 'object', properties: { command: { type: 'string' }, result: { type: 'string' } }, required: ['command', 'result'] } },
    departures_from_plan: { type: 'array', items: { type: 'string' } },
    findings: { type: 'array', items: FINDING },
  },
  required: ['summary', 'files', 'actions_read', 'checks', 'departures_from_plan', 'findings'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    verified: { type: 'array', items: { type: 'string' } },
    findings: { type: 'array', items: FINDING },
  },
  required: ['summary', 'verified', 'findings'],
}

const FIX_SCHEMA = {
  type: 'object',
  properties: {
    outcomes: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, outcome: { type: 'string', enum: ['fixed', 'rejected', 'not-fixed'] }, what_was_done: { type: 'string' } }, required: ['id', 'outcome', 'what_was_done'] } },
    checks: { type: 'array', items: { type: 'object', properties: { command: { type: 'string' }, result: { type: 'string' } }, required: ['command', 'result'] } },
  },
  required: ['outcomes', 'checks'],
}

const CONFIRM_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, holds: { type: 'boolean' }, evidence: { type: 'string' } }, required: ['id', 'holds', 'evidence'] } },
    new_findings: { type: 'array', items: FINDING },
  },
  required: ['verdicts', 'new_findings'],
}

phase('Build')
const build = await agent(
  `You build one small piece of process tooling and the file it generates.\n${COMMON}\n${TASK}\n\nYOUR RETURN: what you built; the three files; per action what you read and concluded; every check you ran with its result (the command and its last lines); each place you departed from the plan and why; and as findings (ids NEXTYML-B-1, -2, ...) anything you met that is wrong or doubtful in ci.yml, in the spec or in the plan and that you did not settle yourself.`,
  { label: 'build:next-yml', phase: 'Build', model: 'sonnet', effort: 'xhigh', schema: BUILD_SCHEMA },
)
if (!build) return { error: 'the build step returned nothing' }

phase('Review')
const review = await agent(
  `You review, independently, one small piece of process tooling and the file it generates. Another agent built it; you were not shown its reasoning, only the task it was given and the files in the repository. Review as the person who must sign that the first push of the branch runs the jobs of ci.yml exactly as they will run after the cutover, and that the root file cannot drift from ci.yml unnoticed.\n${COMMON}\nIn this step you change no file of the repository at all: you only read, and try things in scratch directories.\n${TASK}\n\nWHAT TO CHECK (and what else you find)\n- GitHub Actions behaviour, from the documentation on docs.github.com and from each action's own files at the ref ci.yml pins, not from memory: what defaults.run.working-directory reaches and what it does not; how a branch filter treats a branch name with a slash; that a push workflow whose file exists only on the pushed branch runs; where setup-node resolves node-version-file; what setup-uv reads from the workspace and whether the generated step makes it read next/; that actions/checkout puts the repository at the workspace root; that GITHUB_PATH, GITHUB_ENV and RUNNER_TEMP do not depend on the working directory; whether workflow_dispatch would be of any use here.\n- Step by step through each job of the generated file: from next/ on this branch, does the step do what the same step of ci.yml does from the root after the cutover? Any path in a run: text relative to something else?\n- The old root workflows: does a push of rewrite/v1 start any of them; can a workflow name, a concurrency group or a check name of the new file collide with theirs?\n- The generator, by trials in a scratch copy: each refusal the plan names (does it exit 2 and name the line; is any missing; does it refuse something it should carry); a job added below the marker; a run: | block and a comment that look like keys; a source with CRLF line ends or without a final newline; --check with the output missing, changed, current; that it never writes anywhere but --out; exit codes; standard library only.\n- The tests: run them; then, for each thing the plan says they show, make the break in a scratch copy of the generator that the test should catch (drop rule e; drop the next/ prefix of rule f; make one refusal silent; rewrite inside a run block) and see the test fail. A test that passes on a broken generator is a finding.\n- actionlint on the generated file.\n- git status --short: beside the files that are not this task's, exactly the three files of the task are new or changed, and nothing under next/.\n\nYOUR RETURN: what you verified, each with how (a command and what it printed, or the page and the sentence); and findings with ids NEXTYML-R-1, -2, ...: severity (blocker: the first push would fail or run the wrong thing; major: a wrong run or a silent drift is possible; minor: the rest), the file, the problem with your measurement, and the fix you propose. If you find nothing, say so and return no finding: do not invent one.`,
  { label: 'review:next-yml', phase: 'Review', model: 'opus', effort: 'xhigh', schema: REVIEW_SCHEMA },
)

let open = [...(build.findings || []), ...((review && review.findings) || [])]
const rounds = []
let pass = 0
while (open.length && pass < 3) {
  pass += 1
  phase('Fix')
  const fix = await agent(
    `You fix the findings of a review of one small piece of process tooling and the file it generates. The tooling is built and is in the repository; read it before you change it.\n${COMMON}\n${TASK}\n\nTHE FINDINGS (pass ${pass})\n${JSON.stringify(open, null, 1)}\n\nFor each finding: reproduce it first; fix it in the generator, its tests or (through the generator only) the generated file; add or correct the test that would have caught it, where a test applies, and see that test fail without the fix. A finding about ci.yml, the spec or another file that is not one of the three is not yours to fix: answer not-fixed and say whose it is. A finding you can show to be wrong is rejected, with the measurement. Then run every check of item 6 of the plan again and regenerate the root file.\n\nYOUR RETURN: one outcome per finding id, and the checks with their results.`,
    { label: `fix-${pass}:next-yml`, phase: 'Fix', model: 'sonnet', effort: 'xhigh', schema: FIX_SCHEMA },
  )
  phase('Confirm')
  const confirm = await agent(
    `You confirm, independently, the fixes made for a review of one small piece of process tooling and the file it generates. You were not shown the fixer's reasoning beyond its one-line outcomes.\n${COMMON}\nIn this step you change no file of the repository at all.\n${TASK}\n\nTHE FINDINGS AND THE FIXER'S OUTCOMES (pass ${pass})\n${JSON.stringify({ findings: open, outcomes: fix ? fix.outcomes : [] }, null, 1)}\n\nFor each finding: is it settled now? Reproduce the original problem against the files as they are, run the test that is said to hold it, and make the break the test should catch in a scratch copy. For one answered rejected or not-fixed, judge the reason. Then look once more at the whole: run the tests, --check and actionlint, read the generated file top to bottom against ci.yml, and name anything new the fixes opened (ids NEXTYML-C${pass}-1, ...).\n\nYOUR RETURN: one verdict per finding id (holds: true when it is settled, or rightly rejected or rightly left to its owner), with the evidence; and new findings, if any.`,
    { label: `confirm-${pass}:next-yml`, phase: 'Confirm', model: 'opus', effort: 'xhigh', schema: CONFIRM_SCHEMA },
  )
  rounds.push({ pass, findings: open, fix, confirm })
  if (!confirm) break
  const notHeld = new Set(confirm.verdicts.filter(v => !v.holds).map(v => v.id))
  open = [...open.filter(f => notHeld.has(f.id)), ...(confirm.new_findings || [])]
}

return { build, review, rounds, still_open: open }
