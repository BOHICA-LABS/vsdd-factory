export const meta = {
  name: 'vsdd-1-0-widen-install-check',
  description: 'Package R0: build the install-check workflow for the marketplace repository, try it in a scratch clone with a clean-room CLAUDE_CONFIG_DIR, and leave a patch and the record of the trial; pushes nothing and opens no pull request',
  whenToUse: 'Beside the launch of wave 1, from the main checkout. Writes rewrite/spike/install-check/ and one findings source file; works otherwise only in a scratch clone outside the repository.',
  phases: [
    { title: 'Build', detail: 'a Sonnet builder clones the marketplace repository, writes the workflow file and runs the trial', model: 'sonnet' },
    { title: 'Check', detail: 'an Opus check reruns the trial in a fresh clean room and corrects the account', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const MARKET = 'https://github.com/bohica-labs/claude-mp'
const OUT = 'rewrite/spike/install-check'

const WHAT = `Package R0 is the install check of the marketplace repository, ${MARKET}: the check that runs there on every pull request and push, and that would have caught the five releases (rc.2 to rc.6) that installed nothing and reported success. What it does is fixed by rewrite/spec/packaging/install-check.md: with a clean-room CLAUDE_CONFIG_DIR, claude plugin validate on the repository, claude plugin marketplace add, then for every plugin entry of .claude-plugin/marketplace.json an install, a check that the install populated the cache, a validate of the installed plugin, and the assertion that the installed manifest's version equals the entry's version.

It rests on two assumptions of the packaging design (rewrite/spec/packaging/install-check.md and packaging-assumptions):
- N3, that claude plugin validate, marketplace add, install and tag run with no credentials and honour CLAUDE_CONFIG_DIR. This trial is the test.
- N4, that a git-subdir entry whose ref is a tag and which also sets sha installs correctly. It is tested in full on the X1 pull request; what can be tried of it locally is tried here, with the scratch clone's own tags.
The check needs no API key if N3 holds. If it does not, the record says so: install-check then runs with a key, or by hand before each marketplace merge.`

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    clone_commit: { type: 'string' },
    scratch_dir: { type: 'string' },
    clean_room: { type: 'string' },
    workflow_file: { type: 'string' },
    commands: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          step: { type: 'string' },
          command: { type: 'string' },
          outcome: { type: 'string', enum: ['passed', 'failed', 'not-run'] },
          output_note: { type: 'string' },
        },
        required: ['step', 'command', 'outcome', 'output_note'],
      },
    },
    n3: { type: 'string', enum: ['holds', 'fails', 'not-run'] },
    n4_local: { type: 'string', enum: ['holds', 'fails', 'not-run'] },
    patch_file: { type: 'string' },
    cost_note: { type: 'string' },
  },
  required: ['summary', 'clone_commit', 'scratch_dir', 'clean_room', 'workflow_file', 'commands', 'n3', 'n4_local', 'patch_file', 'cost_note'],
}

phase('Build')
const build = await agent(
  `You are building and trying the marketplace install check for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHAT AND WHY
${WHAT}

HOW TO RUN IT

1. Make a scratch directory outside the repository: mkdir -p "$HOME/.vsdd-installs" && mktemp -d "$HOME/.vsdd-installs/check.XXXXXX". Clone ${MARKET} into it (record the commit you cloned). If the clone cannot be fetched from your shell, record that and mark the affected steps not-run; never substitute a marketplace you made up for the real one.
2. In the clone, write the workflow file that runs the check of the spec on every pull request and push, exactly as rewrite/spec/packaging/install-check.md gives the commands, including the version assertion. Give the plugin commands no credentials and no network beyond what they ask for. Commit the file on a branch of the scratch clone; commits there are yours.
3. Run the commands of the spec by hand in the clone, each with CLAUDE_CONFIG_DIR set to a fresh directory, so that the runner's own state is untouched, and record every command and its full output, with claude --version. Test N3 by running them with no credentials anywhere in the environment. Then trial N4 as far as it can be tried locally. A git-subdir source names the plugin's own repository and the path of the plugin inside it, not the marketplace repository, so make the trial carry the real layout: in your scratch directory, clone this repository read-only with git clone --mirror file://${ROOT} plugin-repo.git; tag the commit you cloned with a scratch tag (git -C plugin-repo.git tag <scratch-tag> HEAD); and in the scratch clone's .claude-plugin/marketplace.json give the vsdd-factory entry a git-subdir source whose url is that mirror, whose path is the plugin's path in this repository, next/plugins/vsdd-factory, whose ref is the scratch tag, and whose sha is the sha of the commit the tag names (git -C plugin-repo.git rev-parse <tag>). Run the install again and record what happens. This edit is a trial, not part of the patch: the patch carries the workflow file only.
4. Deliver, into ${OUT}/: the workflow file, mirrored at the path it would have in the marketplace repository; PATCH.diff, the git diff from the cloned commit to your branch, workflow file only; COMMANDS.md, every command in order with its environment; RESULTS.md, what each printed, whether N3 held, what the N4 trial showed, and the platform version. Do not copy any transcript whole into the repository.
5. Write rewrite/findings/sources/extra-install-check.json (a JSON array; empty if there is nothing): one entry for anything the trial showed that a plan or the design assumes otherwise, as {"id": "INST-<n>", "origin": "marketplace install check", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "on_slice_path": false}. The orchestrating session builds the ledger from your file; do not run rewrite/tools/findings.py.

Bounds. You may create or edit only: files in ${OUT}/, rewrite/findings/sources/extra-install-check.json, your scratch directory and the clone inside it. Push nothing, open or comment on no pull request and no issue, and run no gh or git command that writes anywhere but your own scratch clone. Never touch the user's own CLAUDE_CONFIG_DIR or home configuration: every claude invocation uses the clean room. Do not edit anything under next/, rewrite/spec/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Do not commit in this repository, and never use git here to discard or restore files. Return the structured result.`,
  { label: 'build:install-check', phase: 'Build', model: 'sonnet', effort: 'xhigh', schema: BUILD_SCHEMA },
)

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    n3: { type: 'string', enum: ['holds', 'fails', 'not-run'] },
    n4_local: { type: 'string', enum: ['holds', 'fails', 'not-run'] },
    checked: { type: 'number' },
    supported: { type: 'number' },
    problems: {
      type: 'array',
      items: {
        type: 'object',
        properties: { step: { type: 'string' }, problem: { type: 'string' } },
        required: ['step', 'problem'],
      },
    },
    for_the_user: { type: 'array', items: { type: 'string' } },
    reruns: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'n3', 'n4_local', 'checked', 'supported', 'problems', 'for_the_user', 'reruns'],
}

phase('Check')
let check = null
if (build) {
  check = await agent(
    `You are checking the record of the marketplace install-check trial for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHAT AND WHY
${WHAT}

A builder has just tried the check in a scratch clone (commit ${build.clone_commit}, scratch ${build.scratch_dir}) and recorded it in ${OUT}/: the workflow file, PATCH.diff, COMMANDS.md, RESULTS.md. It reports:
${JSON.stringify(build.commands)}

Check the account against the thing itself. In a fresh scratch directory under the home directory (mkdir -p "$HOME/.vsdd-installs" && mktemp -d "$HOME/.vsdd-installs/check-check.XXXXXX"), clone ${MARKET} again, apply PATCH.diff to the fresh clone, and run the workflow's commands yourself, each with a fresh clean-room CLAUDE_CONFIG_DIR, recording what they print. Verify that RESULTS.md says no more and no less than the commands printed: a claim of success the commands do not show is the very failure this check exists to catch. Verify that PATCH.diff holds the workflow file and nothing else, that the trial edit of the N4 assumption is not inside it, and that the entries of rewrite/findings/sources/extra-install-check.json are each supported by the recorded output. Then rerun one leg of the N4 trial the way the builder ran it.

Bound yourself as the builder was bounded: you may create or edit only ${OUT}/CHECK.md, and your scratch directory and clone; push nothing; open no pull request; touch no configuration outside the clean rooms.

Write your report to ${OUT}/CHECK.md with the Write tool. Return the structured result; for_the_user says what turning this into the pull request takes, since the pull request waits for the user's word.`,
    { label: 'check:install-check', phase: 'Check', model: 'opus', effort: 'xhigh', schema: CHECK_SCHEMA },
  )
}

return { build, check }
