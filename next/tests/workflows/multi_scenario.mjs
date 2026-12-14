// The multi scenario harness: runs the shipped plugins/vsdd-factory/workflows/multi.js with
// stubs, one scenario at a time, and holds every call to the script's clerk commands and agent
// steps (plan widen/wave-5 hub-run.md 3.5). Node built-ins only; see multi.test.mjs for the
// tests and the `dump` form's consumer.
//
//   import { MULTI_FILE, survey, SCENARIOS, runMulti, UNIVERSAL } from './multi_scenario.mjs'
//   const run = await runMulti({ ...SCENARIOS.idle })
//
// The clerk answers by the command in its prompt: the survey, repos split, the two gates and
// the close. A step answers from its identity line, done by default; steps[<name>] overrides
// one step. The gate and close answers arrive whole in the scenario, sequences shift by one.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const MULTI_FILE = path.join(PLUGIN, 'workflows', 'multi.js')

// ------------------------------------------------------------------ the shapes

// The canned config of a multi survey: the three required members of the typed survey.config,
// the hub frame's own values beside them (hub-state 3.6, as built).
export const config = (extra = {}) => ({
  tier_override: null,
  review_rules: '',
  holdout: { mean_min: 0.85, must_pass_min: 0.6, stddev_max: 0.15 },
  guidance: '',
  revise: {},
  notes: [],
  ...extra,
})

// The hub frame the survey answers: the members with their state and the due stages (3.5).
export const frame = (extra = {}) => ({
  repos: [
    { name: 'api', path: 'repos/api', state: 'present', stories: 1, delivered: 0, part: '' },
    { name: 'web', path: 'repos/web é', state: 'present', stories: 1, delivered: 0, part: '' },
  ],
  order: ['api', 'web'],
  due: ['split', 'synthesize', 'contracts', 'integrate'],
  ...extra,
})

// A survey answer valid against schemas/survey.schema.json, multi frame.
export const survey = (extra = {}) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'multi', subject: '', cycle: 'C-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b0', preconditions: [], done: [], units: [],
  config: config({ frame: frame() }), limits: {}, spikes_used: 0, rounds_used: 0, elsewhere: [],
  hand_commits: [], decisions: [], waived: [], leftovers: [],
  next: { kind: 'workflow', command: 'vsdd-factory:multi', args: {} },
  ...extra,
})

// The whole 23-key wave-gate-data object the contracts gate answers, empty by type.
export const waveGate = (extra = {}) => ({
  ok: true, diff_patch: '', gate: 'contracts', subject: 'r1', passed: true, sha: 'hb0',
  evidence: 'e', metrics: { pairs: {}, skipped: {}, moving: [], recorded: true, seconds: 0 },
  failures: [], flaky: [], findings: [], unit: {}, error: '', pending: [], worktree: '',
  base: '', stories: [], needs: { security: false, ui: false }, holdout_batches: [],
  fix_units: [], holdout: {}, test_output: '', changed_files: [],
  ...extra,
})

// A gate-result object, the integration gate's shape.
export const gateResult = (extra = {}) => ({
  ok: true, gate: 'integration', subject: 'r1', passed: true, sha: 'hb0', evidence: 'e',
  failures: [], metrics: { members: ['api', 'web'], command: 'true', cwd: '/proj/.worktrees/_integration', seconds: 0 },
  findings: [], error: '', test_output: '', changed_files: [],
  ...extra,
})

// A checkpoint answer (the close's shape), done by default.
export const close = (extra = {}) => ({
  ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null,
  not_pushed: [], uncommitted: [], next: { kind: 'done' },
  ...extra,
})

// One admitted fix unit, as gate contracts' fix_units carry it.
export const fixUnit = (id, extra = {}) => ({
  id, position: 'ready', worktree: `/p/.wt/${id}`, tree: `/p/.wt/${id}`, branch: `feature/${id}`,
  base: 'b', head: '', story_path: `stories/${id}.md`, bcs: [], bc_paths: [], acs: [],
  conventions: '', demo_dir: '', criticality: 'high', kind: 'fix', tests_agent: 'test-writer',
  tests_method: 'failing-tests', impl_agent: 'implementer', impl_method: 'tdd', red_gate: true,
  repo: 'api', security: false, ui: false, demo_required: false, waived: [], guidance: '',
  deferred: [], diff_patch: '', test_output: '', review_rules: '', dirty: false, open_pr: '',
  rounds_used: 0, blocked: {}, fixes: [], review_items: [], descope_notes: [],
  ...extra,
})

// ------------------------------------------------------------------ the stubs

const memberDone = (r, seed) => r && r.status === 'done' && r.merged_sha
  ? r
  : { subject: seed, status: 'done', summary: '', merged_sha: 'm1', agents: 40, spikes: 0 }

// The clerk of one run: every relayed command answered by its identity, the sequences in the
// scenario shifting by one, the defaults giving a clean run.
const clerkAnswer = (sc) => (prompt) => {
  const tail = prompt.split('\n').pop()
  if (/vsdd (-C [\S']+ )?survey multi/.test(tail)) {
    const base = survey()
    const seeded = sc.limits ? { ...base, limits: { ...base.limits, ...sc.limits } } : base
    return sc.survey ? sc.survey(seeded) : seeded
  }
  if (/vsdd (-C [\S']+ )?repos split/.test(tail)) {
    const one = { ok: true, error: '', repos: sc.repos || [
      { name: 'api', path: 'repos/api' }, { name: 'web', path: 'repos/web é' },
    ] }
    return (sc.split && sc.split.length) ? sc.split.shift() : one
  }
  if (/vsdd (-C [\S']+ )?gate contracts/.test(tail)) {
    const list = sc.contracts && sc.contracts.length ? sc.contracts : [waveGate()]
    return list.length > 1 ? list.shift() : list[0]
  }
  if (/vsdd (-C [\S']+ )?gate integration/.test(tail)) {
    const list = sc.integration && sc.integration.length ? sc.integration : [gateResult()]
    return list.length > 1 ? list.shift() : list[0]
  }
  if (/checkpoint /.test(tail) && /-C |multi|toy-story/.test(tail)) {
    const list = sc.close && sc.close.length ? sc.close : [close()]
    return list.length > 1 ? list.shift() : list[0]
  }
  return { ok: false, error: 'the clerk was asked for an unknown command', status: '', progress: false, decisions: [], next: { kind: '' } }
}

// ------------------------------------------------------------------ the run

// Run the shipped multi.js once. Everything is optional; the defaults give a clean run: the
// survey answers a hub of two members with every stage due, both gates pass on the first
// relay, the stories deliver, and the close answers done.
export async function runMulti(scenario = {}) {
  const sc = { ...scenario }
  const clerk = clerkAnswer(sc)
  const agents = {
    '*': async (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) {
        const named = JSON.parse(identity[1]).name
        const over = (sc.steps || {})[named]
        const id = JSON.parse(identity[1])
        const base = {
          step: { ...id, attempt: Number(id.attempt) || 1 }, status: 'done', summary: '',
          head: 'h1',
          gates: [{ ok: true, gate: 'green', subject: id.subject || '', passed: true, sha: 'h1', evidence: 'e', failures: [] }],
          data: {},
        }
        if (over === undefined) return base
        return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
      }
      return clerk(prompt)
    },
    ...sc.agents,
  }
  return runWorkflowFile(MULTI_FILE, {
    args: sc.args ?? '',
    agents,
    workflows: sc.workflows ?? {
      'vsdd-factory:story': path.join(ROOT, 'tests', 'workflows', 'toys', 'toy-story.js'),
    },
    maxAgents: sc.maxAgents ?? 500,
  })
}

// The clerk calls of a run, as one line a call: the command the prompt carried.
export const commandsOf = (run) => (run.calls || [])
  .filter((c) => c.agentType === 'vsdd-factory:clerk')
  .map((c) => (c.prompt.split('\n').pop() || '').trim())

// The step names of a run, in call order.
export const stepsOf = (run) => (run.calls || [])
  .filter((c) => c.agentType && c.agentType !== 'vsdd-factory:clerk')
  .map((c) => /Return step = ({.*?}) unchanged\./.exec(c.prompt)?.[1])

// ------------------------------------------------------------------ the scenarios

export const SCENARIOS = {
  // m::idle: nothing due and the close answers done.
  idle: { survey: (s) => ({ ...s, config: config({ frame: frame({ due: [] }) }) }) },
  // m::split: the split made a member.
  split: { args: 'stage=split', split: [{ ok: true, error: '', repos: [
    { name: 'api', path: 'repos/api' }, { name: 'web', path: 'repos/web é' },
    { name: 'app', path: 'repos/app', url: '/proj/repos/app' }] }],
    close: [close({ status: 'partial' }), close()] },
  // m::synthesize: the amendment run's two steps, the spec opened at the close.
  synthesize: {
    args: 'stage=synthesize',
    close: [close({ status: 'needs_human', next: { kind: 'human', decision: 'spec' } })],
  },
  // m::contracts: the gate fails once with a fix unit, then passes in round 2.
  contracts: {
    args: 'stage=contracts',
    contracts: [waveGate({ passed: false, error: 'stale pair', failures: ['api.web: stale'],
      fix_units: [fixUnit('S-1.01')] }), waveGate()],
    close: [close({ status: 'partial' }), close()],
  },
  // m::integrate: the suite failed at the top level.
  integrate: {
    args: 'stage=integrate',
    integration: [gateResult({ passed: false, error: 'the integration command exited 1',
      failures: ['the integration command exited 1'], findings: [{
        key: 'integration:integration:command', title: 'the integration command failed',
        severity: 'high', category: 'integration', scope: 'spec', owner: 'devops',
        location: { path: '.worktrees/_integration' }, spec_ref: '',
        repro: 'the integration command', observed: 'the integration command failed', expected: '',
      }] })],
    close: [close({ status: 'partial' }), close()],
  },
  // m::args: repo alone runs contracts alone; the survey is asked with --repo.
  args: { args: { repo: 'api' } },
  // m::bad_arg: a stage that is none.
  bad_arg: { args: 'stage=nope', survey: (s) => ({ ...s, config: config({ frame: frame() }) }) },
  // m::locked: the close refuses (the lock holds a write): the run answers blocked.
  locked: { close: [close({ ok: false, error: 'the flush lock is busy', status: '' }),
                      close({ ok: false, error: 'the flush lock is busy', status: '' })] },
}

// The universal profile: no argument, the frame due synthesize, no child doubles (RW P1).
export const UNIVERSAL = {
  args: {},
  text: '',
  survey: (s) => ({ ...s, config: config({ frame: frame({ due: ['synthesize'] }) }) }),
  children: {},
}

// ------------------------------------------------------------------ the dump form

// dump <name>: run one scenario and print what a consumer feeds to the tool: the result beside
// the clerk commands, one JSON line. Used by the seams' records and by hand.
const dump = async (name) => {
  const run = await runMulti(SCENARIOS[name] || {})
  process.stdout.write(`${JSON.stringify({
    result: run.result,
    commands: commandsOf(run),
    steps: stepsOf(run),
    calls: (run.calls || []).length,
  }, null, 2)}\n`)
}

// The clerk's five commands the script dictates (3.5), in the stages' order; <run> is the run the
// script works in. The words are the script's own dictation: the survey is asked once, with no
// --stage and no --repo (the hub survey refuses both), every job with --wait 540 --json.
export const commands = [
  'vsdd survey multi --wait 540 --json',
  'vsdd repos split --wait 540 --json',
  'vsdd gate contracts --run <run> --wait 540 --json',
  'vsdd gate integration --run <run> --wait 540 --json',
  'vsdd checkpoint multi --run <run> --json',
]

const asked = process.argv[2]
if (asked === 'dump') await dump(process.argv[3] || 'idle')
if (asked === 'list') process.stdout.write(`${Object.keys(SCENARIOS).join(' ')}\n`)
if (asked === 'commands') process.stdout.write(`${commands.join('\n')}\n`)
