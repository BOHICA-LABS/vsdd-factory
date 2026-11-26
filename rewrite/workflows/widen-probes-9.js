export const meta = {
  name: 'vsdd-1-0-widen-probes-9',
  description: 'Platform probes, round 9: the fifteen questions the planning close of wave 2 left to a probe, and which inherited variable keeps a plugin\'s bin directory off the path of a nested session; four probers side by side, one independent check',
  whenToUse: 'After the planning close of wave 2, from the main checkout. Writes rewrite/spike/probes-round-9/ and one findings source file a group. Edits no spec file and no code.',
  phases: [
    { title: 'Probe', detail: 'four groups of legs, each run headless by its own prober', model: 'sonnet' },
    { title: 'Check', detail: 'an independent check of the evidence, with a rerun of the legs a unit waits for', model: 'opus' },
  ],
}

const ROOT = '/Users/jmagady/dev2/vsdd-factory'
const TABLE = 'rewrite/plans/widen/wave-2/RESOLUTIONS.md'

// The legs are the rows 1 to 15 of the table in section 5 of TABLE, named P9-1 to P9-15, and P9-16,
// which the first real story run raised. A group is run by one prober.
const GROUPS = [
  { key: 'tools', legs: 'P9-3, P9-4, P9-7, P9-8', first: 'P9-3 (the unit artifacts-rule waits for it) and P9-7 (status waits for it)' },
  { key: 'agents', legs: 'P9-1, P9-5, P9-6, P9-15', first: 'P9-1 (the unit spike-bounds is not cut before the answer) and P9-5 (agents-product and agents-support wait for it)' },
  { key: 'session', legs: 'P9-16, P9-2, P9-9, P9-10, P9-14', first: 'P9-16 (every headless driver of the product rests on it) and P9-2 (agents-analysis and agents-architect wait for it)' },
  { key: 'sizes', legs: 'P9-11, P9-12, P9-13', first: 'P9-11 (the unit origin-manifest waits for it)' },
]

const P16 = `P9-16 is not in that table. The question: which of the variables that a running Claude Code session exports to the processes it starts keeps a --plugin-dir plugin's bin/ directory off the path of the Bash tool in a headless session started under them? What is known (measured by the orchestrating session on 2.1.332; ledger entry E2RUN-2 in rewrite/findings/sources/extra-first-run-real.json): a session started with claude -p from the main session's own shell, with that shell's variables inherited, does not find the plugin's bin tool by its bare name, and its path holds no entry of the plugin; started with every variable named CLAUDECODE or CLAUDE_* removed (env -u NAME ...), it finds the tool and the path holds <plugin>/bin. Round 5 found the tool although its sessions were started from a workflow step's shell. Find: (a) the smallest set of variables whose removal brings the tool back, by removing them in halves and then singly; (b) the names, and only the names, of the CLAUDECODE and CLAUDE_* variables present in the shell of a workflow step, of a subagent and of a main session, since your own shell is a step's; (c) whether the same holds for a plugin's hooks and workflows, or only for bin/. Print and record names only: some of these variables hold tokens, and no value of any of them may appear in a command you record, a file you write or your result.`

const WHY = `Wave 2 of the widening is planned: twenty-nine unit plans, reviewed against each other and across five groups. Fifteen questions about the platform came out of that planning that only an experiment answers. They are the rows 1 to 15 of the table in section 5 of ${TABLE}, "Probes owed before a unit is cut (round 9)", named P9-1 to P9-15 here; each row says which unit waits and what a yes and a no change. Read that section whole, with its first paragraph (what earlier rounds already answered) and its last (what is out of reach and is not run: a Linux machine, a scratch GitHub repository with two logins). The rows are the legs, in the words the planners agreed.

${P16}`

const RULES = `The method. Eight rounds of probes have been run; read rewrite/spike/probes-round-8/COMMANDS.md and CHECK.md first, and rewrite/spike/probes-round-5/COMMANDS.md for the exact flags of a headless session: a scratch copy of the probe plugin with its logging hook, a scratch git project, headless claude -p with those flags, the sandbox off for the child session unless the leg is about the sandbox, and a scratch directory made with mkdir -p "$HOME/.vsdd-probes" && mktemp -d "$HOME/.vsdd-probes/round-9-<your group>.XXXXXX". Keep nothing in the session's shared scratchpad or under /tmp: other agents clean there. A leg that needs an interactive session runs in a tmux pane of your own. Read what the checkers of rounds 5 to 8 faulted (a prober concluding more than a log line showed; a leg that tested something easier than the question; a record cited from the wrong run) and do not repeat it. Give every probe agent an explicit tool list and low effort. Record claude --version.

The environment of a probe session. Start every probe session with the launching session's own variables removed: env with -u for every variable of your shell named CLAUDECODE or CLAUDE_*, except a variable the leg itself studies and the ones the leg sets on purpose. Record the names removed (never a value) in COMMANDS.md. Without this a plugin's bin/ may be missing from the session's path (P9-16), and a result could be this session's and not the platform's.

This machine is heavily loaded (a load average of 150 to 300 on 16 cores): a hook call can take several hundred milliseconds and a session several minutes. Where a result could be the load's and not the platform's (a late hook, a timeout), run the leg again and say so.

What you must never do:
- Never copy, move, edit or print a file of the user's own configuration (~/.claude.json, anything under ~/.claude/, any settings file outside your scratch project), and never point CLAUDE_CONFIG_DIR at a copy of it. An isolated CLAUDE_CONFIG_DIR is not logged in and cannot run a session: a leg that would need one is recorded as not run.
- Never install or register a plugin, a marketplace or an MCP server in the user's configuration. A plugin is loaded with --plugin-dir and nothing else; an MCP server a leg needs is a stub you write, declared in the scratch plugin or the scratch project.
- Settings a leg needs go into the scratch project's own .claude/settings.json or settings.local.json, or into the --settings flag of the child session.
- Where the platform itself writes under the user's configuration for your scratch project (a session folder, a memory or plan file), list exactly what it created; after copying what the evidence needs, remove only the memory and plan files it created for your scratch project, and say what you removed. Leave session folders.
- Put nothing about this user or this repository into a prompt you send. Never print the value of an environment variable whose name holds TOKEN, KEY, SECRET, SOCKET or HEADERS.
- A result must rest on something a command printed or a file that existed at a recorded instant: a hook log line, a transcript record, a result JSON. Do not conclude from what an agent says about itself. If a leg is inconclusive, say so; do not infer.

What goes into the repository. Copy the probe files you added, the exact commands, the result files and the hook logs into your group's folder under rewrite/spike/probes-round-9/, one folder per leg, with a COMMANDS.md and a RESULTS.md. This folder is tracked in a public repository:
- No session transcript whole: a whole transcript carries the text of the user's own instruction files. Copy only the records that hold the probe's own tool calls, as rewrite/spike/probes-round-5/step-transcripts/ does.
- No terminal capture with the session's status line in it.
- No path, name or value from the user's configuration; no e-mail address; no listing of the environment with values; no field of a result file that names a credential or its expiry (delete credential_expires_at from every result file you copy).
- Keep every file under 16 KB and lines under 400 characters, hook-log lines excepted.

Waiting. A command that runs longer than one Bash call may: start it in the background with its output in a file, then wait for it inside your turn with foreground calls of the form until [ -s <file> ] || ! ps -p <pid> >/dev/null 2>&1; do sleep 10; done (each with a timeout of 600000). Your turn's end is your report: never end a turn while a command you started is still running or a leg is still to do.`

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
    left_in_home: { type: 'array', items: { type: 'string' }, description: 'everything this group created outside the repository and outside its own scratch directory, and what it removed again' },
    cost_note: { type: 'string' },
  },
  required: ['summary', 'claude_version', 'scratch_dir', 'results', 'evidence_dir', 'proposed_items', 'left_in_home', 'cost_note'],
}

phase('Probe')
const groups = await parallel(GROUPS.map((g) => () =>
  agent(
    `You are running platform probes for vsdd-factory 1.0, a from-scratch rewrite of a Claude Code plugin. Your working directory is the repository at ${ROOT}, on branch rewrite/v1. The repository CLAUDE.md in your context is the rewrite-mode one; follow it, except that this task names the files under rewrite/ that you write.

WHY THIS ROUND
${WHY}

YOUR GROUP is "${g.key}": the legs ${g.legs}, and no other. Three other probers run the other legs at the same time, each in its own scratch directory and its own folder; you do not touch theirs. Run first, and answer beyond doubt before anything else is started: ${g.first}.

${RULES}

When you finish:
1. rewrite/spike/probes-round-9/${g.key}/RESULTS.md holds, for each leg, what was seen, in which permission mode, with which flags and platform version, how often, and what was not shown; and the text each settled behaviour would add to the platform record, as an unnumbered item (the orchestrating session numbers them after rewrite/spec/topics/platform-proven-6.md). Do not edit rewrite/spec/.
2. RESULTS.md opens with the answer, in one sentence each with the log line that shows it, for the legs you were told to run first.
3. Write rewrite/findings/sources/extra-probes-9-${g.key}.json (a JSON array; empty if there is nothing): one entry for anything a leg showed that a plan or the design assumes otherwise, as {"id": "PR9-${g.key}-<n>", "origin": "platform probes, round 9", "severity": "blocker" | "major" | "minor", "where": "...", "problem": "...", "proposed_resolution": "...", "packages": ["<package id>"], "on_slice_path": false}. Do not run rewrite/tools/findings.py.

You may create or edit only: files in rewrite/spike/probes-round-9/${g.key}/, rewrite/findings/sources/extra-probes-9-${g.key}.json, and your scratch directory. Do not edit anything under next/, plugins/, crates/, rewrite/spec/, rewrite/history/, rewrite/tools/ or rewrite/plans/. Builders are working under next/ right now. Do not commit, branch, stash or push, and never use git in this repository to discard or restore files. Return the structured result, one entry per leg, including each you could not run, and left_in_home in full.`,
    { label: `probes:${g.key}`, phase: 'Probe', model: 'sonnet', effort: 'xhigh', schema: PROBE_SCHEMA },
  ).then((r) => (r ? { group: g.key, legs: g.legs, ...r } : null)),
))
const done = groups.filter(Boolean)
const missing = GROUPS.map((g) => g.key).filter((k) => !done.some((d) => d.group === k))
if (missing.length) log(`round 9: no result from the group(s) ${missing.join(', ')}; the check covers the others`)

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    answers: {
      type: 'array',
      items: {
        type: 'object',
        properties: { leg: { type: 'string' }, answer: { type: 'string', enum: ['yes', 'no', 'partly', 'not-shown', 'not-run'] }, in_one_sentence: { type: 'string' } },
        required: ['leg', 'answer', 'in_one_sentence'],
      },
    },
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
  required: ['verdict', 'answers', 'checked', 'supported', 'problems', 'items_supported', 'for_the_orchestrator', 'left_in_home', 'reruns'],
}

phase('Check')
let check = null
if (done.length) {
  check = await agent(
    `You are checking the evidence behind a set of platform probe results for vsdd-factory 1.0. Your working directory is the repository at ${ROOT}, on branch rewrite/v1.

WHY THE ROUND WAS RUN
${WHY}

Four probers ran the legs in groups and recorded the results in rewrite/spike/probes-round-9/<group>/, each with proposed platform-record texts in its RESULTS.md and findings in rewrite/findings/sources/extra-probes-9-<group>.json.${missing.length ? ` No result came back from the group(s) ${missing.join(', ')}: say which legs are therefore not run.` : ''}

What they report:
${done.map((d) => `GROUP ${d.group} (legs ${d.legs}; platform version ${d.claude_version}; scratch directory ${d.scratch_dir}):\n${JSON.stringify(d.results)}\nLeft outside the repository and the scratch directory, by its own account: ${JSON.stringify(d.left_in_home)}`).join('\n\n')}

${RULES}

For each result, open the evidence and decide whether the result follows from what was actually recorded. A result is supported only if a hook log line, a transcript record, a command's printed output or a result file shows it directly. Look for: a conclusion drawn from what an agent said about itself; a leg that tested something easier than the question (the main session where the question is a step or a dispatched agent; an agent body where the question is a forked skill; a settings hook where the question is a plugin hook); a record cited from the wrong run; a pass claimed with a flag missing; a session started with the launching session's variables still inherited; a result that could be this machine's load; a proposed text that says more than the evidence supports. Rerun whole yourself, in a fresh scratch directory (mktemp -d "$HOME/.vsdd-probes/round-9-check.XXXXXX"): P9-16's central claim (the smallest set of variables), P9-1, P9-3, and one more leg of your choosing. Then check the round's own conduct: that nothing of the user's configuration was copied or changed, that nothing was installed into it, that no value of a token-bearing variable was printed or recorded, that the evidence folders hold no whole transcript, no status line, no e-mail address, no credential field and nothing from the user's configuration (search them), and that what each prober says it left and removed is what is there.

Then say what the round settled: answers, one entry per leg P9-1 to P9-16 in one word and one sentence; items_supported, the proposed texts the evidence bears, each corrected in your report where it overstates; for_the_orchestrator, what the session that cuts the units must do, unit by unit, as the table's "A yes" and "A no" columns give it (which plan changes and how; which unit may be cut as planned).

You may create or edit only rewrite/spike/probes-round-9/CHECK.md and files in your own scratch directory. Do not commit, branch or push. Return the structured result.`,
    { label: 'check', phase: 'Check', model: 'opus', effort: 'xhigh', schema: CHECK_SCHEMA },
  )
}

return { groups: done, missing, check }
