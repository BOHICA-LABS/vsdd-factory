export const meta = {
  name: 'vsdd-1-0-widen-probes-7',
  description: 'Platform probes, round 7: the items and findings still open before wave 1 of the widening is built, the sandbox allowance for git worktrees, and the two-workflow and resumed runs round 6 left',
  whenToUse: 'Beside the launch of wave 1, from the main checkout. Writes rewrite/spike/probes-round-7/ and one findings source file. Edits no spec file and no code.',
  phases: [
    { title: 'Probe', detail: 'run each leg by the method its open line needs — headless, or an interactive tmux pane for 46 — and record what the platform does', model: 'sonnet' },
    { title: 'Check', detail: 'an independent check of the evidence, with a rerun of what matters', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'

const WHY = `Wave 1 of the widening is being cut from the trunk while the slice finishes, and several of its plans rest on platform behaviour nobody has shown. Round 7 settles what is still open. Four kinds of question, one leg a kind:

Leg A (the open lines of the platform items). Items 36, 43, 46, 52 and 54 of the platform record (rewrite/spec/topics/platform-proven-2.md and platform-proven-3.md) each state what was seen and what remains open. Read each item whole and run only what its "Not shown" line and platform.md's remaining-leg section still ask, not what a settled half already proves: 36, the agent_type prefix a step of a marketplace-installed plugin carries, where a --plugin-dir copy carries '<plugin>:<agent>'; 43, only on Linux, if a Linux machine or container is within reach from your shell, otherwise recorded as still open rather than half-answered, that the detached job worker survives the kill of its starting call, sandbox off and on; 46, whether a running workflow survives /clear — a session end with reason clear, which headless -p cannot type: start a workflow in an interactive session in a tmux pane, type /clear, and watch what the step and the run record do; 52, that Glob, Grep and Agent are admitted under a bare name, that a write outside the project is admitted, and that a second step sees the same admissions; 54, how far a large step overshoots the --max-budget-usd cap. A leg's result says what its open line now says; re-proving the settled half is not the leg's work.

Leg B (the runs round 6 left). Two workflow runs at once in one session, and a resumed run. Start a named plugin workflow in a headless session and, while it runs, start a second: do both progress, what do the session's records (workflows/wf_*.json, workflows/scripts/, subagents/workflows/) show for each, and can a hook reading a step's payload tell a step of the first run from a step of the second? Then end a run abnormally (SIGTERM, per item 46) and relaunch it with the resume mechanism (resumeFromRunId): which steps return from the cache, what does the new run record carry, and what does a hook see differently.

Leg C (the sandbox allowance). With the Bash sandbox on, find the allowance that lets git write under .git/worktrees/, which the widening's units root needs (ORCHESTRATION.md section 2). In a scratch repository, and in scratch copies of the settings files, never the user's real settings: record what git worktree add prints with the sandbox on before any change, which permission or sandbox settings suffice, and what still fails. Give the exact JSON that works and the exact command that shows it.

Leg D (the findings assigned to this round). For each of S5P-N12, D33-20, P3OPS-18, P3OPS-20, P3COV-09, PR4C-15, PR4C-17 and PR4-3, and for what remains open of PR6C-1 to PR6C-6 after the round-6 apply (read their entries in rewrite/findings/ledger.json and rewrite/findings/sources/extra-probes-6.json): run the experiment that settles the question the finding asks, where the platform can show it headless. A finding whose answer needs a real project, a person or a paid run is recorded as left-for-builder with the package that must take it, never guessed.`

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
    findings_addressed: { type: 'array', items: { type: 'string' } },
    cost_note: { type: 'string' },
  },
  required: ['summary', 'claude_version', 'scratch_dir', 'results', 'evidence_dir', 'proposed_items', 'findings_addressed', 'cost_note'],
}

phase('Probe')
const probes = await agent(
  `You are running platform probes for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHY THIS ROUND
${WHY}

How to run the legs. Six rounds of probes have been run; read rewrite/spike/probes-round-5/COMMANDS.md, RESULTS.md and CHECK.md, and rewrite/spike/probes-round-6/COMMANDS.md, RESULTS.md and CHECK.md, first: they give the method that works (a scratch copy of the probe plugin with its logging hook, a scratch git project, headless claude -p started with the exact flags the round-5 COMMANDS.md records, the sandbox off for the child session, the scratch directory under the home directory: mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-7.XXXXXX") and what the checkers faulted (a prober concluding more than a log line showed, and testing an easier case than the question asked). One method is added this round: item 46's open line needs an interactive session, so run that leg in a tmux pane of your own, with the child session started there, so that /clear can be typed. Put nothing about this user or this repository into a prompt you send. Give every probe agent an explicit tool list and low effort. Record claude --version.

A result must rest on something a command printed or a file that existed at a recorded instant: a hook log line, a run record's content as the hook saw it, the result JSON. Do not conclude from what an agent says about itself. If a leg is inconclusive, say so; do not infer.

When you finish:
1. Copy the probe files you added, the exact commands, the result files and the hook logs into rewrite/spike/probes-round-7/, one folder per leg, with a COMMANDS.md and a RESULTS.md. Do not copy session transcripts whole: a whole transcript carries the text of the user's own user-level CLAUDE.md, and this folder is tracked in a public repository; copy only the records that hold the probe's own tool calls, as rewrite/spike/probes-round-5/step-transcripts/ does, and check with grep that nothing of that file's text is in what you copy. Keep every file under 16 KB and lines under 400 characters.
2. Into RESULTS.md, write the numbered text each settled behaviour would add to the platform record, continuing the numbering of rewrite/spec/topics/platform-proven-3.md (or of platform-proven-4.md if it exists by now), saying what was observed, in which permission mode, with which flags and platform version. Do not edit rewrite/spec/: the orchestrating session applies these proposed texts through spec-fix-open.js.
3. For each finding assigned to the round in leg D, write into RESULTS.md what the legs showed and whether it can be marked fixed or stays left-for-builder, with the package that keeps it.
4. Write rewrite/findings/sources/extra-probes-7.json (a JSON array; empty if there is nothing): one entry for anything the legs showed that a plan or the design assumes otherwise, as {"id": "PR7-<n>", "origin": "platform probes, round 7", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "on_slice_path": false}. The orchestrating session builds the ledger from your file; do not run rewrite/tools/findings.py.

You may create or edit only: files in rewrite/spike/probes-round-7/, rewrite/findings/sources/extra-probes-7.json, and your scratch directories. Do not edit anything under next/, plugins/, crates/, rewrite/spec/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Builders are working under next/ right now, and the units of the widening are built in worktrees; nothing of yours belongs anywhere else in the repository. Do not commit, branch, stash or push, and never use git in this repository to discard or restore files. Return the structured result, one entry per leg and sub-leg, including any you could not run.`,
  { label: 'probes', phase: 'Probe', model: 'sonnet', effort: 'xhigh', schema: PROBE_SCHEMA },
)

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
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
    findings_settled: { type: 'array', items: { type: 'string' } },
    for_the_orchestrator: { type: 'array', items: { type: 'string' } },
    reruns: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'checked', 'supported', 'problems', 'items_supported', 'findings_settled', 'for_the_orchestrator', 'reruns'],
}

phase('Check')
let check = null
if (probes) {
  check = await agent(
    `You are checking the evidence behind a set of platform probe results for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHY THE ROUND WAS RUN
${WHY}

An agent has just run the legs and recorded the results in rewrite/spike/probes-round-7/, with proposed platform-record texts in its RESULTS.md and findings in rewrite/findings/sources/extra-probes-7.json. Its scratch directory was ${probes.scratch_dir}.

What it reports (platform version ${probes.claude_version}):
${JSON.stringify(probes.results)}

For each result, open the evidence and decide whether the result follows from what was actually recorded. A result is supported only if a hook log line, a run record as the hook saw it at a logged instant, a command's printed output, or a result file shows it directly. Look for: a timing claim that rests on a file read after the run; a conclusion drawn from what an agent said about itself; a leg that tested something easier than the question; a pass claimed with a flag missing; a proposed platform-record text that says more than the evidence supports; a settings JSON in leg C whose allowance is not shown by a command that fails before it and succeeds after. Rerun leg B whole yourself, both the two-runs-at-once and the resumed run, in a fresh scratch directory under the home directory (mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-7-check.XXXXXX"); rerun one leg-A experiment of your choosing and one leg-C command the same way. For 46 you have the same allowance the prober had: an interactive tmux pane of your own, with the child session started there. Put nothing about this user or this repository into a prompt you send.

Then say what the round settled: items_supported, the item numbers whose proposed texts the evidence bears; findings_settled, the finding ids of leg D that the round answers and how, each as one line; for_the_orchestrator, what the session that launches wave 1 must do with the results (which proposed texts go to spec-fix-open.js, which findings change their outcome in the ledger, whether the sandbox allowance is ready for the units root, and what remains open for the next round).

You may create or edit only rewrite/spike/probes-round-7/CHECK.md and files in your own scratch directory. Do not commit, branch or push. Return the structured result.`,
    { label: 'check', phase: 'Check', model: 'opus', effort: 'xhigh', schema: CHECK_SCHEMA },
  )
}

return { probes, check }
