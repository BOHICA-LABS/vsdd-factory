export const meta = {
  name: 'vsdd-1-0-widen-probes-8',
  description: 'Platform probes, round 8: what the planning close of wave 1 left to a probe before a unit is cut or the stack lands (a skill body\'s variables, a plugin hook past its timeout, and nine smaller questions)',
  whenToUse: 'After the planning close of wave 1, from the main checkout. Writes rewrite/spike/probes-round-8/ and one findings source file. Edits no spec file and no code.',
  phases: [
    { title: 'Probe', detail: 'run each leg headless, or in a tmux pane where it needs an interactive session, and record what the platform does', model: 'sonnet' },
    { title: 'Check', detail: 'an independent check of the evidence, with a rerun of the two legs a unit waits for', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const TABLE = 'rewrite/plans/widen/wave-1/RESOLUTIONS.md'

const WHY = `Wave 1 of the widening is planned: fifteen unit plans, reviewed against each other. Fourteen questions about the platform came out of that planning that only an experiment answers. They are the rows P8-1 to P8-14 of the table in section 4 of ${TABLE}, "Probes owed before a unit is cut (round 8)"; each row says which unit waits and what a yes and a no change. Read that section whole: the rows are the legs, in the words the planners agreed.

Two legs have a unit waiting and come first, each answered beyond doubt before anything else is started:
- P8-1: are \${CLAUDE_PLUGIN_ROOT} and \${CLAUDE_PLUGIN_DATA} substituted in the body of a plugin's skill? The unit preview is not cut before the answer.
- P8-2: a PreToolUse hook in a plugin's hooks.json, declared with onFailure "block", whose command sleeps past its timeout: is the tool call refused, or does it run? Three rules of the wave fail open if it runs.
Then P8-3 to P8-11, in the table's order.

Three rows are not run in this round, and are recorded as not run with these reasons: P8-12 (the ported observability stack, which does not exist until the unit observe is built); P8-13 (installing another Claude Code version on this machine would change the user's own installation, and a full suite on two more Python versions belongs to the CI job the unit ci builds: that job is the test); P8-14 (no Linux machine is within reach).`

const RULES = `The method. Seven rounds of probes have been run; read rewrite/spike/probes-round-7/COMMANDS.md and CHECK.md first, and rewrite/spike/probes-round-5/COMMANDS.md for the exact flags of a headless session: a scratch copy of the probe plugin with its logging hook, a scratch git project, headless claude -p with those flags, the sandbox off for the child session unless the leg is about the sandbox, and a scratch directory made with mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-8.XXXXXX". A leg that needs an interactive session runs in a tmux pane of your own. Read what the checkers of rounds 5 to 7 faulted (a prober concluding more than a log line showed; a leg that tested something easier than the question; a record cited from the wrong run) and do not repeat it. Give every probe agent an explicit tool list and low effort. Record claude --version.

What you must never do. Round 7 left things behind in the user's home directory; this round leaves nothing:
- Never copy, move, edit or print a file of the user's own configuration (~/.claude.json, anything under ~/.claude/, any settings file outside your scratch project), and never point CLAUDE_CONFIG_DIR at a copy of it. An isolated CLAUDE_CONFIG_DIR is not logged in and cannot run a session: a leg that would need one is recorded as not run.
- Never install or register a plugin or a marketplace in the user's configuration. A plugin is loaded with --plugin-dir and nothing else.
- Settings a leg needs go into the scratch project's own .claude/settings.json or settings.local.json, or into the --settings flag of the child session. For P8-6, the user-level, CLAUDE_CONFIG_DIR and managed settings files are answered from the platform's documentation and marked "documented, not probed".
- Where the platform itself writes under the user's configuration for your scratch project (a session folder, a memory or plan file of P8-5), list exactly what it created; after copying what the evidence needs, remove only the memory and plan files it created for your scratch project, and say what you removed. Leave session folders.
- Put nothing about this user or this repository into a prompt you send.
- A result must rest on something a command printed or a file that existed at a recorded instant: a hook log line, a transcript record, a result JSON. Do not conclude from what an agent says about itself. If a leg is inconclusive, say so; do not infer.

What goes into the repository. Copy the probe files you added, the exact commands, the result files and the hook logs into rewrite/spike/probes-round-8/, one folder per leg, with a COMMANDS.md and a RESULTS.md. This folder is tracked in a public repository:
- No session transcript whole: a whole transcript carries the text of the user's own instruction files. Copy only the records that hold the probe's own tool calls, as rewrite/spike/probes-round-5/step-transcripts/ does.
- No terminal capture with the session's status line in it: delete every line that shows token or spend counters, the account's plan or the model picker before a capture is copied.
- No path, name or value from the user's configuration.
- Keep every file under 16 KB and lines under 400 characters, hook-log lines excepted.`

const PROBE_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    claude_version: { type: 'string' },
    scratch_dir: { type: 'string' },
    results: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          leg: { type: 'string' },
          question: { type: 'string' },
          result: { type: 'string', enum: ['yes', 'no', 'partly', 'recorded', 'not-run'] },
          evidence: { type: 'string' },
          what_follows: { type: 'string' },
        },
        required: ['leg', 'question', 'result', 'evidence', 'what_follows'],
      },
    },
    evidence_dir: { type: 'string' },
    proposed_items: { type: 'array', items: { type: 'string' } },
    left_in_home: { type: 'array', items: { type: 'string' }, description: 'everything this round created outside the repository and outside its own scratch directory, and what it removed again' },
    cost_note: { type: 'string' },
  },
  required: ['summary', 'claude_version', 'scratch_dir', 'results', 'evidence_dir', 'proposed_items', 'left_in_home', 'cost_note'],
}

phase('Probe')
const probes = await agent(
  `You are running platform probes for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHY THIS ROUND
${WHY}

${RULES}

When you finish:
1. RESULTS.md holds, for each leg, what was seen, in which permission mode, with which flags and platform version, how often, and what was not shown; and the numbered text each settled behaviour would add to the platform record, continuing the numbering of rewrite/spec/topics/platform-proven-5.md. Do not edit rewrite/spec/: the orchestrating session applies the texts.
2. For P8-1 and P8-2, RESULTS.md opens with the answer in one sentence each and the log line that shows it.
3. Write rewrite/findings/sources/extra-probes-8.json (a JSON array; empty if there is nothing): one entry for anything a leg showed that a plan or the design assumes otherwise, as {"id": "PR8-<n>", "origin": "platform probes, round 8", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "packages": ["<package id>"], "on_slice_path": false}. Do not run rewrite/tools/findings.py.

You may create or edit only: files in rewrite/spike/probes-round-8/, rewrite/findings/sources/extra-probes-8.json, and your scratch directory. Do not edit anything under next/, plugins/, crates/, rewrite/spec/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Builders are working under next/ right now. Do not commit, branch, stash or push, and never use git in this repository to discard or restore files. Return the structured result, one entry per leg, including each you could not run, and left_in_home in full.`,
  { label: 'probes', phase: 'Probe', model: 'sonnet', effort: 'xhigh', schema: PROBE_SCHEMA },
)

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    p8_1: { type: 'string', enum: ['yes', 'no', 'partly', 'not-shown'] },
    p8_2: { type: 'string', enum: ['refused', 'runs', 'partly', 'not-shown'] },
    checked: { type: 'number' },
    supported: { type: 'number' },
    problems: {
      type: 'array',
      items: {
        type: 'object',
        properties: { leg: { type: 'string' }, problem: { type: 'string' } },
        required: ['leg', 'problem'],
      },
    },
    items_supported: { type: 'array', items: { type: 'string' } },
    for_the_orchestrator: { type: 'array', items: { type: 'string' } },
    left_in_home: { type: 'array', items: { type: 'string' } },
    reruns: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'p8_1', 'p8_2', 'checked', 'supported', 'problems', 'items_supported', 'for_the_orchestrator', 'left_in_home', 'reruns'],
}

phase('Check')
let check = null
if (probes) {
  check = await agent(
    `You are checking the evidence behind a set of platform probe results for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHY THE ROUND WAS RUN
${WHY}

An agent has just run the legs and recorded the results in rewrite/spike/probes-round-8/, with proposed platform-record texts in its RESULTS.md and findings in rewrite/findings/sources/extra-probes-8.json. Its scratch directory was ${probes.scratch_dir}.

What it reports (platform version ${probes.claude_version}):
${JSON.stringify(probes.results)}

What it says it left outside the repository and its scratch directory: ${JSON.stringify(probes.left_in_home)}

${RULES}

For each result, open the evidence and decide whether the result follows from what was actually recorded. A result is supported only if a hook log line, a transcript record, a command's printed output or a result file shows it directly. Look for: a conclusion drawn from what an agent said about itself; a leg that tested something easier than the question (an agent body where the question is a skill body; a settings hook where the question is a plugin hook with onFailure; the main session where the question is a step); a record cited from the wrong run; a pass claimed with a flag missing; a proposed text that says more than the evidence supports. Rerun P8-1 and P8-2 whole yourself in a fresh scratch directory (mktemp -d "$HOME/.vsdd-probes/round-8-check.XXXXXX"), and one more leg of your choosing. Then check the round's own conduct: that nothing of the user's configuration was copied or changed, that nothing was installed into it, that the evidence folder holds no whole transcript, no status line and nothing from the user's configuration (search it), and that what the prober says it left and removed is what is there.

Then say what the round settled: p8_1 and p8_2 in one word each; items_supported, the proposed texts the evidence bears, each corrected in your report where it overstates; for_the_orchestrator, what the session that cuts the units must do (whether preview is built as planned or its plan changes; whether the watchdog run is needed before the stack lands; which plan a later leg changes, and how).

You may create or edit only rewrite/spike/probes-round-8/CHECK.md and files in your own scratch directory. Do not commit, branch or push. Return the structured result.`,
    { label: 'check', phase: 'Check', model: 'opus', effort: 'xhigh', schema: CHECK_SCHEMA },
  )
}

return { probes, check }
