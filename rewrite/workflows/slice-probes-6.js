export const meta = {
  name: 'vsdd-1-0-slice-probes-6',
  description: 'Platform probes, round 6: can a hook tell which workflow script a step belongs to? Needed before the rule "only a shipped workflow script can deliver a story" is designed',
  whenToUse: 'After the user adopted the shipped-script decision and before it is designed. Writes rewrite/spike/probes-round-6/, the platform files of rewrite/spec/ and one ledger source file. Changes no code.',
  phases: [
    { title: 'Probe', detail: 'run each leg headless and record what the platform does', model: 'sonnet' },
    { title: 'Check', detail: 'an independent check of the evidence, with a rerun of the main leg', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'

const WHY = `The user has decided that a story may be delivered only by a run of a workflow script that ships with the plugin: if the model, or anyone, runs an improvised script that dispatches the factory's agents, the tool must not accept what that run produces. The chosen form is to refuse early: vsdd survey, the first command every factory workflow has its clerk step run, refuses to open a run unless it is called from a step of a shipped script, matched byte for byte against the plugin's own file. Storing results with a mark and ignoring them later is the fallback. Nothing is designed yet, because it rests on a platform question nobody has answered: at the moment a step's tool call reaches a hook, what can the hook know about the workflow run that step belongs to, and about the script that run is executing?

What is already known (rewrite/spec/topics/platform-proven-2.md and platform-proven-3.md, items 36 to 55): a typed step's PreToolUse payload carries agent_type <plugin>:<agent>, one agent_id for all its calls, a transcript_path and the step's effort; the platform keeps a session folder (item 55) with workflows/wf_<id>.json holding script, scriptPath, status, result, agentCount and workflowProgress (per agent: agentId, agentType, model, state), a saved copy of the script under workflows/scripts/, and subagents/workflows/<wf>/agent-<id>.jsonl per step; for a workflow started by name, script and the file at scriptPath equal the plugin's file byte for byte (item 50); PreToolUse and PostToolUse fire for the Workflow tool in the main session (seen in the round-5 hook log).`

const LEGS = `Leg A (one headless session). A scratch plugin with a logging hook that writes every payload whole, a typed agent "worker" with the tools Bash, Read, Glob, Grep, and a workflow "named" of two typed steps, each of which runs one Bash command. Start it by the typed command, with the round-5 flags (rewrite/spike/probes-round-5/COMMANDS.md). The logging hook, on every PreToolUse of a step, also records what exists on disk at that instant: the listing of the session folder's workflows/ and subagents/workflows/ directories, and the whole content of every workflows/wf_*.json found.
  A1. What in a step's PreToolUse payload identifies the workflow run it belongs to? List every key that does (a run id, a path that holds wf_<id>, the agent_id) and say exactly how the run's id is derived from it.
  A2. Timing. When the FIRST tool call of the FIRST step reaches the hook, does workflows/wf_<id>.json already exist? Does it already hold script and scriptPath? Does its workflowProgress already list that step's agentId? If the record is written late, at which point does each of these appear (first call of the second step; end of the run)? If the run record is not there in time, is the saved script copy under workflows/scripts/ there, and can the step be tied to it?
  A3. From inside the hook process alone (no network, standard library, well under a second): starting from the payload of a step's call, find the script text of the run that step belongs to, and compare it byte for byte with the plugin's workflow file. Do it in the hook and log the result for every call. Record how long it takes.
Leg B (a second session). The same two steps, but the main session is told to start a Workflow with an inline script (the prompt gives the script text and tells the model to pass it as the Workflow tool's script argument; the script dispatches the same plugin agent type). Record the same things. Does the hook's comparison of leg A3 now say "not the plugin's file"? What do script, scriptPath and any name field hold for an inline run? Also log the PreToolUse payload of the Workflow call itself in both legs: does tool_input carry a name, a script, a scriptPath, and can the two kinds of call be told apart there?
Leg C (a third session, or folded into B if cheap). A named plugin workflow that calls a second plugin workflow through workflow() (one level of nesting is allowed). For a step of the child: which run record does it belong to, the parent's or its own, and does the comparison of A3 still find the right script?
Leg D. In leg A's setup, a PreToolUse hook on the step's Bash call answers exit 2 with a message when the comparison says "not the plugin's file" (force that by editing the plugin's workflow file after the run has started, or by using leg B). Does the step see the message and stop, and does the run end cleanly? This is the refusal the early form would make, one layer down from vsdd survey.
Leg E (no session). Read the evidence of legs A to C and say what an improvised script could do to look like a shipped one from the hook's point of view (reuse the shipped file's name; start a named run and then a second inline run in the same session; a scriptPath argument that points at a file the model wrote), and for each whether the comparison of A3 would catch it. Try the ones that can be tried headless.`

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
    spec_files_changed: { type: 'array', items: { type: 'string' } },
    cost_note: { type: 'string' },
  },
  required: ['summary', 'claude_version', 'scratch_dir', 'results', 'evidence_dir', 'spec_files_changed', 'cost_note'],
}

phase('Probe')
const probes = await agent(
  `You are running platform probes for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHY THIS ROUND
${WHY}

THE LEGS
${LEGS}

How to run them. Five rounds of probes have been run; read rewrite/spike/probes-round-5/COMMANDS.md, RESULTS.md and CHECK.md first: they give the method that works (a scratch copy of the probe plugin with its logging hook, a scratch git project, headless claude -p started by the typed workflow command with the exact flags, the sandbox off for the child session, the scratch directory under the home directory: mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-6.XXXXXX") and what the checker faulted (the prober of round 5 concluded more than a log line showed, and tested an easier case than one question asked). Put nothing about this user or this repository into a prompt you send. Give every probe agent an explicit tool list and low effort. Record claude --version.

A result must rest on something a command printed or a file that existed at a recorded instant: a hook log line, a run record's content as the hook saw it, the result JSON. Do not conclude from what an agent says about itself. For the timing question the instant matters: log a timestamp and the directory listing from inside the hook, not afterwards. If a leg is inconclusive, say so; do not infer.

When you finish:
1. Copy the probe files you added, the exact commands, the result files and the hook logs into rewrite/spike/probes-round-6/, one folder per leg, with a COMMANDS.md and a RESULTS.md. Do not copy session transcripts whole: a whole transcript carries the text of the user's own user-level CLAUDE.md, and this folder is tracked in a public repository; copy only the records that hold the probe's own tool calls, as rewrite/spike/probes-round-5/step-transcripts/ does, and check with grep that nothing of that file's text is in what you copy.
2. Record each settled behaviour as a new numbered platform item, continuing the numbering of rewrite/spec/topics/platform-proven-3.md, saying what was observed, in which permission mode, with which flags and platform version. Keep every file under 16 KB and lines under 400 characters: if platform-proven-3.md would pass 16 KB, start platform-proven-4.md, register it in rewrite/spec/registry.d/probes.toml as platform-proven-3 is registered, and link it from rewrite/spec/platform.md, which is within a hundred bytes of its limit and must lose as much as it gains. Then run python3 rewrite/tools/spec_lint.py and python3 rewrite/tools/sections.py coverage and fix what they report in your files.
3. Write rewrite/findings/sources/extra-probes-6.json (a JSON array; empty if there is nothing): one entry for anything the legs showed that a plan or the design assumes otherwise, as {"id": "PR6-<n>", "origin": "platform probes, round 6", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "on_slice_path": false}. Then run python3 rewrite/tools/findings.py build.

Do not edit anything under next/, plugins/, crates/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Builders are working under next/ right now. Do not commit, branch, stash or push, and never use git in this repository to discard or restore files. Return the structured result, one entry per leg and sub-leg, including any you could not run.`,
  { label: 'probes', phase: 'Probe', model: 'sonnet', effort: 'xhigh', schema: PROBE_SCHEMA },
)

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    hook_can_identify_the_script: { type: 'string', enum: ['yes', 'yes-with-limits', 'no'] },
    how: { type: 'string' },
    limits: { type: 'array', items: { type: 'string' } },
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
    for_the_designer: { type: 'array', items: { type: 'string' } },
    reruns: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'hook_can_identify_the_script', 'how', 'limits', 'checked', 'supported', 'problems', 'for_the_designer', 'reruns'],
}

phase('Check')
let check = null
if (probes) {
  check = await agent(
    `You are checking the evidence behind a set of platform probe results for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHY THE ROUND WAS RUN
${WHY}

An agent has just run the legs below and recorded the results in the platform files of rewrite/spec/ and in rewrite/findings/sources/extra-probes-6.json. Its evidence should be in rewrite/spike/probes-round-6/. Its scratch directory was ${probes.scratch_dir}.

THE LEGS
${LEGS}

What it reports (platform version ${probes.claude_version}):
${JSON.stringify(probes.results)}

For each result, open the evidence and decide whether the result follows from what was actually recorded. A result is supported only if a hook log line, a run record as the hook saw it at a logged instant, or a result file shows it directly. Look for: a timing claim that rests on a file read after the run instead of from inside the hook; a comparison done by the prober afterwards and reported as done by the hook; a leg that tested something easier than the question (a skill where the question is the typed workflow command; a named run where the question is an inline one; the main session where the question is a step); a pass claimed with a flag missing; a result the evidence contradicts. Rerun leg A whole yourself, with the hook doing the comparison in process, in a fresh scratch directory under the home directory (mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-6-check.XXXXXX"); rerun leg B if its evidence leaves doubt about what an inline run records. Then spend real effort on leg E: try to make an improvised script pass the hook's comparison, by every route you can think of that can be tried headless, and say which routes work. Put nothing about this user or this repository into a prompt you send. Check that the spec files say what the evidence supports and no more.

Then answer the question the round was run for. hook_can_identify_the_script: yes, yes-with-limits or no. how: the exact procedure a hook follows from a step's payload to the script text, with the keys and paths, and how long it takes. limits: each case in which it cannot tell, or can be fooled. for_the_designer: what the design of the rule must take into account (where the check can sit: at the Workflow call in the main session, at the step's vsdd survey call, at the storing of a step's result; what each can and cannot see; what a refusal looks like to the model at each place).

Do not modify any file except rewrite/spike/probes-round-6/CHECK.md, where you write your report, and files in your own scratch directory. Do not commit, branch or push. Return the structured result.`,
    { label: 'check', phase: 'Check', model: 'opus', effort: 'xhigh', schema: CHECK_SCHEMA },
  )
}

return { probes, check }
