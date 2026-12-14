// The story scenario harness: runs the shipped plugins/vsdd-factory/workflows/story.js with
// stubs, one scenario at a time, and holds every call to the plan's step table (story-workflow.md
// 3.4). Node built-ins only; see story.test.mjs for the tests and the `dump` form's consumer.
//
//   import { unit, finding, contract, SCENARIOS, runStory } from './story_scenario.mjs'
//   const run = await runStory({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt. A step answers from its identity line, by
// default done with a new head and a passing entry of its closing gate, shaped as the gate prints
// it: green with diff_patch and test_output, and after --since with changed_files and the range
// patch; steps[<name>] overrides one step.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, DeadAgentError, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const STORY_FILE = path.join(PLUGIN, 'workflows', 'story.js')
const ROSTER_FILE = path.join(ROOT, 'tests', 'lint', 'roster.toml')

// ---------------------------------------------------------------- the roster, from tests/lint/roster.toml

const tierTable = () => {
  const text = fs.readFileSync(ROSTER_FILE, 'utf8')
  const section = (name) => {
    const match = new RegExp(`^\\[${name}\\]([^[]*)`, 'm').exec(text)
    const out = {}
    for (const line of (match ? match[1] : '').split('\n')) {
      const m = /^\s*([\w-]+)\s*=\s*(\{[^}]*\}|"[^"]*")\s*(?:#.*)?$/.exec(line)
      if (!m) continue
      out[m[1]] = m[2].startsWith('{')
        ? Object.fromEntries([...m[2].matchAll(/(\w+)\s*=\s*"([^"]*)"/g)].map((x) => [x[1], x[2]]))
        : m[2].slice(1, -1)
    }
    return out
  }
  return { tiers: section('tiers'), agents: section('agents') }
}

// ---------------------------------------------------------------- the shapes

// A story unit carrying every required key of schemas/story-unit.schema.json.
export const unit = (extra = {}) => ({
  id: 'S-1.01', position: 'ready', worktree: '/proj/.wt/S-1.01', tree: '/proj/.wt/S-1.01',
  branch: 'story/S-1.01', base: 'b000', head: '', story_path: '/proj/.factory/stories/E-1/S-1.01.md',
  bcs: ['BC-1.01.001'], bc_paths: ['/proj/.factory/specs/product/contracts/1.01/BC-1.01.001.md'],
  acs: ['AC-1', 'AC-2'], conventions: '', demo_dir: '/proj/.factory/demo/C-1/S-1.01',
  criticality: 'medium', kind: 'feature', tests_agent: 'test-writer', tests_method: 'failing-tests',
  impl_agent: 'implementer', impl_method: 'tdd', red_gate: true, repo: '', security: false,
  ui: false, demo_required: false, waived: [], guidance: '', deferred: [], diff_patch: '',
  test_output: '', review_rules: '', dirty: false, open_pr: '', rounds_used: 0, blocked: {}, fixes: [],
  review_items: [], descope_notes: [],
  ...extra,
})

// A finding valid against schemas/finding.schema.json.
export const finding = (extra = {}) => ({
  key: 'code:S-1.01:x', title: 'A defect', severity: 'high', category: 'code', scope: 'unit',
  owner: 'implementer', location: { path: 'tally/stats.py', line_start: 1, line_end: 2 },
  spec_ref: 'BC-1.01.001', repro: 'run the tests', observed: 'wrong', expected: 'right',
  ...extra,
})

// A gate entry shaped as vsdd gate prints it; with since, the range's files and patch.
export const gateEntry = (name, sha, extra = {}) => ({
  ok: true, gate: name, subject: 'S-1.01', passed: true, sha, evidence: `ev-${name}-${sha}`,
  failures: [], ...extra,
})

// A complete spike finding, valid against the step schema's spike-finding (S_SPIKE_FINDING); the
// scenario's spike-runner stub returns it, with the question the prompt carries.
export const spikeFinding = (extra = {}) => ({
  ledger_id: 'SP-9001', question: 'the question was not stated', verdict: 'confirmed',
  answer: 'the experiment settles it', method: 'read and ran', evidence: ['one line of evidence'],
  confidence: 0.9, cached: false, ...extra,
})

// A step override that asks for a spike on the step's first `times` attempts and passes the
// default answer through afterwards: the asking side of the spike scenarios. Pure in the result's
// own attempt number, so one scenario backs many runs in one process (WR-story-rest-9).
export const askOnce = (times = 1, question = 'Which serialization holds?') => {
  return (r) => {
    if (!((r.step || {}).attempt <= times)) return r
    return {
      ...r, status: 'needs_spike', summary: 'an experiment is needed first',
      spike_request: { question, why_blocking: 'the step cannot go on undischarged', kind: 'experiment' },
      gates: [], head: '',
    }
  }
}

// ---------------------------------------------------------------- the step table of plan 3.4

// One row per step the script may dispatch: name pattern, agent and method. A clerk relay is a
// row too, but the tier check excepts the survey call (D20: the override is its answer).
const stepRows = (u) => [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^tests(-retry\d+)?$/, agent: u.tests_agent, method: u.tests_method, gate: 'red' },
  { re: /^implement(-retry\d+)?$/, agent: u.impl_agent, method: u.impl_method, gate: 'green' },
  { re: /^implement-2(-retry\d+)?$/, agent: u.impl_agent, method: u.impl_method, gate: 'green' },
  { re: /^test-defects(-retry\d+)?$/, agent: 'test-writer', method: 'test-fixes', gate: 'red', refreeze: true },
  { re: /^review-([a-z-]+)-l\d+-p\d+(-retry\d+)?$/, lens: true },
  { re: /^fix-test-writer-l\d+-p\d+(-retry\d+)?$/, agent: 'test-writer', method: 'test-fixes', gate: 'red', refreeze: true },
  { re: /^fix-([a-z-]+)-l\d+-p\d+(-retry\d+)?$/, ownerCapture: true, method: 'fix-findings', gate: 'green' },
  { re: /^arbitrate-l\d+$/, agent: 'architect', method: 'arbitrate' },
  { re: /^evidence(-\d+)?(-retry\d+)?$/, agent: 'demo-recorder', method: 'demo', gate: 'demo' },
  { re: /^repair-\d+(-retry\d+)?$/, agent: u.impl_agent, method: 'fix-findings', gate: 'green', since: true },
  { re: /^repair-\d+-again(-retry\d+)?$/, agent: u.impl_agent, method: 'fix-findings', gate: 'green', since: true },
  { re: /^test-defects-r\d+(-retry\d+)?$/, agent: 'test-writer', method: 'test-fixes', gate: 'red', refreeze: true },
  { re: /^deliver-\d+$/, agent: 'clerk', relay: true },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true },
]

// The spike runner's row (3.2): no closing command, the step key it was opened with rides in its
// label, and its call runs isolated in a worktree.
const SPIKE_ROW = { re: /^spike /, agent: 'spike-runner', method: 'spike', spike: true }

const rowFor = (u, name) => {
  for (const row of stepRows(u)) {
    const m = row.re.exec(name)
    if (m) {
      if (row.lens) {
        const lens = m[1]
        return { ...row, agent: lens, method: lens === 'adversary' ? 'review-story-diff' : 'security-review' }
      }
      if (row.ownerCapture) return { ...row, agent: m[1] }
      return { ...row, name }
    }
  }
  return null
}

// The relay's two background sentences, word for word; the clerk file carries them too.
export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

// contract(run, unit): every call the run made must match its row of 3.4 - agent type, method,
// tier, files, data keys, gate - and a clerk's prompt must carry the relay text. A third argument
// gives the tier override every step after the survey takes (the survey call excepted, D20).
export function contract(run, u, override = null) {
  const { tiers, agents } = tierTable()
  const problems = []
  const calls = run.calls || []
  let lastAsk = null // the last step result that returned needs_spike, in order (WR-story-rest-4)
  for (const call of calls) {
    const at = `call ${call.label}`
    if (call.result && call.result.status === 'needs_spike' && call.result.step) lastAsk = call.result.step
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    const spikeCall = call.agentType.endsWith(':spike-runner')
    const row = rowFor(u, name) || (spikeCall ? SPIKE_ROW : null)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    if (row.spike) {
      // 3.2: the runner runs isolated, its prompt begins with the method, and its opening line
      // names the run and the step key `story/<id>/<name>.<attempt>` of the step that asked just
      // before it (WR-story-rest-4). A runner no step asked for is a problem too.
      if (call.isolation !== 'worktree') problems.push(`${at}: the spike runner is not isolated in a worktree`)
      if (!(call.prompt || '').startsWith('Method: spike.')) problems.push(`${at}: the spike prompt does not begin with its method`)
      const opened = /spike open --run (\S+) --step (\S+)/.exec(call.prompt || '')
      if (!opened) problems.push(`${at}: the spike prompt names no step-keyed opening line`)
      else if (!lastAsk) problems.push(`${at}: the spike runner opened, but no step result before it asked for a spike`)
      else {
        const key = `story/${u.id}/${lastAsk.name}.${lastAsk.attempt}`
        if (opened[1] !== String(lastAsk.run)) {
          problems.push(`${at}: the spike opening names run ${opened[1]}, not the asking step's run ${lastAsk.run}`)
        }
        if (opened[2] !== key) {
          problems.push(`${at}: the spike opening names another step (${opened[2]}), not the asking step's ${key}`)
        }
      }
    }
    // Tier: the roster's, or the override for every step after the survey (D20 excepts the survey).
    const want = row.survey ? tiers[agents[agent]] || tiers.clerk : override || tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
    // The closing line the row demands, read the way the step itself reads it. The directory is
    // one quoted word or one bare word (WR-story-rest-1).
    const closing = /Finish by running: vsdd -C (?:'[^']*'|\S+) ([^]*?) --wait 540 --json/.exec(call.prompt || '')?.[1] || ''
    if (!row.relay) {
      if (!method) problems.push(`${at}: the prompt names no method`)
      else if (row.method && method !== row.method) {
        problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
      }
      if (row.gate) {
        const gateName = /\bgate ([a-z]+)/.exec(closing)?.[1]
        if (!gateName) problems.push(`${at}: step "${name}" closes without the row's gate ${row.gate}`)
        else if (gateName !== row.gate) {
          problems.push(`${at}: step "${name}" closes with gate ${gateName}, not the row's ${row.gate}`)
        }
      }
      if (row.refreeze && !closing.includes('--refreeze')) problems.push(`${at}: step "${name}" closes without --refreeze`)
      if (row.since && !closing.includes('--since')) problems.push(`${at}: step "${name}" closes without --since`)
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      if (fs.existsSync(agentFile)) {
        const text = fs.readFileSync(agentFile, 'utf8')
        const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
        if (!section.includes(`\`${method}\``)) {
          problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
        }
      }
      if (fs.existsSync(methodFile) && method) {
        const text = fs.readFileSync(methodFile, 'utf8')
        const wanted = (call.schema?.properties?.data?.required) || []
        const resultSection = text.split('## Result', 2)[1] || ''
        for (const field of wanted) {
          if (!resultSection.includes(`\`${field}\``)) {
            problems.push(`${at}: methods/${method}.md does not name \`data.${field}\` in its Result`)
          }
        }
        const gateName = /\bgate ([a-z]+)/.exec(closing)?.[1]
        if (gateName) {
          const finishSection = text.split('## Finish', 2)[1]?.split(/\n## /, 1)[0] || ''
          if (!finishSection.includes(`gate ${gateName}`)) {
            problems.push(`${at}: methods/${method}.md does not name gate ${gateName} in its Finish`)
          }
        }
      }
    }
    if (row.relay && !(call.prompt || '').includes(BACKGROUND_SENTENCES)) {
      problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

let counter = 0
const nextHead = () => `h${++counter}`

const surveyResult = ({ u, config, limits, run_id, project_dir, plugin_root }) => ({
  ok: true, error: '', run_id: run_id || 'r1', workflow: 'story', subject: u.id, cycle: 'C-1', scope: 'full',
  project_dir: project_dir || '/proj', plugin_root: plugin_root || '/plugin', head: 'b000', preconditions: [], done: [],
  units: [u], config: config || surveyConfig(), limits: limits || {}, leftovers: [], spikes_used: 0, rounds_used: 0,
  elsewhere: [], hand_commits: [],
  decisions: [], waived: [], next: { kind: 'workflow', command: 'vsdd-factory:story', args: {} },
})

// The default step answer: the identity echoed, a head, and a passing entry of the gate the
// prompt's closing line names. A step that commits (tests, implement, fixes, repairs) moves the
// worktree head; a reviewer or recorder answers with the commit it found (review-story-diff.md:
// head is the worktree's commit), so the script's head comparisons hold.
const defaultStep = (scenario) => {
  let current = (scenario.u && scenario.u.head) || 'h0'
  return (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const method = /^Method: (\S+)\./m.exec(prompt)?.[1] || ''
    const commits = /^(tests|implement|implement-2|fix-|repair-|test-defects)/.test(identity.name)
    const head = commits ? nextHead() : current
    current = head
  const closing = /Finish by running: vsdd -C (?:'[^']*'|\S+) ([^]*?) --wait 540 --json/.exec(prompt)?.[1] || ''
  const gateName = /\bgate (red|green|demo)\b/.exec(closing)?.[1]
  const since = /--since (\S+)/.exec(closing)?.[1]
  const need = { data: ((((opts || {}).schema || {}).properties || {}).data || {}).required?.[0] }
  const out = {
    step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
    head, gates: [], data: {},
  }
  if (method === 'review-story-diff' || method === 'security-review') {
    // Every claim the prompt carries is answered resolved, and every item the prompt asks the
    // reviewer to account for is marked checked, unless the scenario names the step's own answer:
    // an unanswered claim or an unmarked item keeps the loop open for ever.
    const claimed = /Claims to verify from the last pass: (\[[\s\S]*?\])\. Not yet covered/.exec(prompt)
    const checks = claimed ? JSON.parse(claimed[1]).map((c) => ({ key: c.key, outcome: 'resolved' })) : []
    const mustLine = /Account for each of: (.*?)\. Name the owner/.exec(prompt)?.[1] || ''
    const must = mustLine === 'nothing' ? [] : mustLine.split(', ')
    out.data = {
      reviewed_sha: head,
      findings: (scenario.findings && scenario.findings[identity.name]) || [],
      claim_checks: (scenario.claims && scenario.claims[identity.name]) || checks,
      coverage: (scenario.coverage && scenario.coverage[identity.name]) ||
        must.map((item) => ({ item, state: 'checked', note: 'shown' })),
    }
  } else {
    // The data shape is the call's own schema: resolutions for a fix, rulings for the arbiter,
    // test_defects for an implement step of any kind (its method may be the kind's own fix method).
    if (need.data === 'resolutions') out.data = { resolutions: (scenario.resolutions && scenario.resolutions[identity.name]) || [] }
    else if (need.data === 'rulings') out.data = { rulings: (scenario.rulings && scenario.rulings[identity.name]) || [] }
    else if (need.data === 'test_defects') out.data = { test_defects: (scenario.defects && scenario.defects[identity.name]) || [] }
  }
  if (gateName) {
    const entry = gateEntry(gateName, head)
    if (gateName === 'green') {
      entry.diff_patch = `patch-${since || 'full'}-${head}`
      entry.test_output = `log-${head}`
      if (since) {
        entry.changed_files = scenario.files || ['tally/stats.py']
        entry.range_patch = `patch-${since}..${head}`
      }
    }
    if (since) entry.since = since
    out.gates.push(entry)
  }
  // The test-writer's commanded green run after a re-freeze rides beside the red entry. The
  // reader is bound to its own line, so a commanded run that lost its --wait 540 --json tail is
  // no longer papered over by the red closing line's (WR-story-rest-C1-1).
  const extraGreen = /After the re-freeze below, also run: vsdd -C (?:'[^']*'|\S+) ([^\n]*?) --wait 540 --json/.exec(prompt)
  if (extraGreen) {
    const since2 = /--since (\S+)/.exec(extraGreen[1])?.[1]
    const green = gateEntry('green', head, {
      diff_patch: `patch-${since2 || 'full'}-${head}`, test_output: `log-${head}`,
    })
    if (since2) green.changed_files = scenario.files || ['tally/stats.py']
    out.gates.push(green)
  }
  return out
  }
}

const clerkAnswer = (scenario) => (prompt) => {
  // The command is the prompt's last line: the relay's prose above it names the other commands.
  const line = prompt.split('\n').pop()
  if (/vsdd survey story/.test(line)) {
    const base = surveyResult(scenario)
    return scenario.survey ? scenario.survey(base) : base
  }
  if (/story deliver/.test(line)) {
    const list = scenario.deliveries && scenario.deliveries.length
      ? scenario.deliveries : [{ ok: true, error: '', state: 'merged', pr: '', merged_sha: 'm1', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }]
    const d = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', state: '', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', ...d }
  }
  // The checkpoint. Asked once more when it printed nothing (D3); a sequence is consumed to its
  // last entry, which then repeats.
  const list = scenario.close && scenario.close.length ? scenario.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }]
  const answer = list.length > 1 ? list.shift() : list[0]
  return { ok: false, error: '', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' }, ...answer }
}

// ---------------------------------------------------------------- the run

// Run the shipped story.js once. Everything is optional; the defaults give a clean feature story
// whose review converges on the first pass and whose delivery merges on the first round.
// A scenario is never consumed by its run: the sequences are copied, so one scenario may back
// many tests.
export async function runStory(scenario = {}) {
  const sc = {
    ...scenario,
    deliveries: [...(scenario.deliveries || [])],
    close: [...(scenario.close || [])],
  }
  const u = sc.unit || unit()
  counter = 0
  const args = sc.args || { story: u.id }
  const stepStub = defaultStep({ ...sc, u })
  const clerk = sc.clerk || clerkAnswer({ ...sc, u })
  // The spike runner answers with one finding, worded from the question the prompt carries. A
  // scenario's spike word picks the verdict: undefined confirms, 'refused' refuses with the
  // ledger's answer, 'silent' returns nothing at all (a dead agent).
  const spikeStub = sc.spike === 'silent'
    ? () => {
      throw new DeadAgentError('the runner returned nothing')
    }
    : (prompt) => {
      const q = /^Question: (.+)$/m.exec(prompt || '')
      const base = { question: q ? q[1] : 'the question was not stated' }
      if (sc.spike === 'refused') return spikeFinding({ ...base, verdict: 'refused', ledger_id: '', answer: 'the survey limits refuse another spike' })
      return spikeFinding({ ...base, ...(sc.spikeFinding || {}) })
    }
  const agents = {
    'vsdd-factory:spike-runner': spikeStub,
    '*': (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) {
        const name = JSON.parse(identity[1]).name
        const over = (sc.steps || {})[name]
        if (over === undefined) return stepStub(prompt, opts)
        return typeof over === 'function' ? over(stepStub(prompt, opts), prompt) : { ...stepStub(prompt, opts), ...over }
      }
      return clerk(prompt)
    },
  }
  const run = await runWorkflowFile(STORY_FILE, {
    args,
    agents,
    maxAgents: sc.maxAgents || 200,
  })
  run.problems = contract(run, u, sc.override)
  return run
}

// ---------------------------------------------------------------- the scenarios

const DELIVERY = (extra = {}) => ({
  ok: true, error: '', state: 'merged', pr: '', merged_sha: 'm1', detail: '', reviewed_sha: 'rv1',
  changed_files: [], diff_patch: '', needs_person: '', hand_items: [], ...extra,
})

// What the checkpoint answers for a run whose word is `status`: it decides from disk, and the
// script returns its word (D1). A scenario whose run ends otherwise names its close.
const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }]

// A scenario whose review finds `f` on pass 1 and is clean on pass 2, so the fix ran.
export const SCENARIOS = {
  clean: {},
  deliveredStart: { unit: unit({ position: 'delivered' }) },
  dirty: { unit: unit({ dirty: true }) },
  securityHigh: { unit: unit({ criticality: 'high' }) },
  fixKind: { unit: unit({ kind: 'fix', tests_method: 'regression-test', impl_method: 'fix-findings' }) },
  redFailsOnce: {
    steps: {
      tests: (r) => ({ ...r, gates: [gateEntry('red', r.head, { passed: false, failures: ['expected: 2, got 3'] })] }),
      'tests-retry1': (r) => r,
    },
  },
  redFailsTwice: {
    close: CLOSED('blocked'),
    steps: {
      tests: (r) => ({ ...r, gates: [gateEntry('red', r.head, { passed: false, failures: ['nope'] })] }),
      'tests-retry1': (r) => ({ ...r, gates: [gateEntry('red', r.head, { passed: false, failures: ['still'] })] }),
    },
  },
  greenFailsOnce: {
    steps: {
      implement: (r) => ({ ...r, gates: [gateEntry('green', r.head, { passed: false, failures: ['lint'] })] }),
      'implement-retry1': (r) => r,
    },
  },
  frozenTestWrong: {
    steps: {
      implement: (r) => ({ ...r, status: 'blocked', summary: 'test_test_median assertion is wrong', data: { test_defects: [{ path: 'tests/test_stats.py', test: 'test_median', reason: 'asserts the bug' }] }, gates: [], head: '' }),
    },
  },
  frozenTestWrongTwice: {
    close: CLOSED('blocked'),
    steps: {
      implement: (r) => ({ ...r, status: 'blocked', summary: 'wrong again', data: { test_defects: [{ path: 'tests/test_stats.py', test: 'test_median', reason: 'x' }] }, gates: [], head: '' }),
      'implement-2': (r) => ({ ...r, status: 'blocked', summary: 'wrong once more', data: { test_defects: [{ path: 'tests/test_stats.py', test: 'test_median', reason: 'x' }] }, gates: [], head: '' }),
    },
  },
  oneCodeFinding: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:f1', owner: 'implementer' })] },
    coverage: { 'review-adversary-l1-p2': null },
  },
  codeThenClean: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:f1', owner: 'implementer' })] },
  },
  securitySkips: {
    unit: unit({ criticality: 'high' }),
    coverage: {
      'review-adversary-l1-p1': [{ item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'skipped', note: 'not mine' }],
    },
  },
  testFindingFirst: {
    findings: {
      'review-adversary-l1-p1': [
        finding({ key: 'code:f1', owner: 'implementer' }),
        finding({ key: 'test:f2', category: 'test', owner: 'test-writer', title: 'the test cannot fail' }),
      ],
    },
  },
  strengthenedTest: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'test:f2', category: 'test', owner: 'test-writer', title: 'weak test' })] },
    // The test-writer re-froze, and its commanded green run fails on the strengthened test: its
    // green entry is there but did not pass, so the builder must follow it.
    steps: {
      'fix-test-writer-l1-p1': (r) => ({ ...r, gates: r.gates.map((g) => (g.gate === 'green' ? { ...g, passed: false } : g)) }),
    },
  },
  strengthenedOtherSha: {
    // As strengthenedTest, but the test-writer's green entry passed at a commit that is not the
    // step's own head: it is not the evidence the builder follows, either.
    findings: { 'review-adversary-l1-p1': [finding({ key: 'test:f2', category: 'test', owner: 'test-writer', title: 'weak test' })] },
    steps: {
      'fix-test-writer-l1-p1': (r) => ({ ...r, gates: r.gates.map((g) => (g.gate === 'green' ? { ...g, sha: 'stale' } : g)) }),
    },
  },
  atTheCap: {
    // D16: rounds_used already at the cap, so no pass can run and the loop is blocked, cap.
    unit: unit({ rounds_used: 2 }),
    limits: { passes: 2 },
    close: CLOSED('blocked'),
  },
  theCap: {
    // The cap reached with passes run: blocked, cap, with every pass recorded (D19's cross test).
    limits: { passes: 2 },
    close: CLOSED('blocked'),
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:c1', owner: 'implementer' })],
      'review-adversary-l1-p2': [finding({ key: 'code:c1', owner: 'implementer' })],
      'review-adversary-l1-p3': [finding({ key: 'code:c1', owner: 'implementer' })],
    },
  },
  disputed: {
    limits: { passes: 2 },
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:d1' })] },
    claims: { 'review-adversary-l1-p2': [{ key: 'code:d1', outcome: 'not_resolved' }] },
    resolutions: { 'fix-implementer-l1-p1': [{ key: 'code:d1', resolution: 'disputed', commit: 'c1', note: 'the history says otherwise' }] },
    rulings: { 'arbitrate-l1': [{ key: 'code:d1', ruling: 'not_defect', reason: 'not a defect' }] },
  },
  coverageGap: {
    coverage: { 'review-adversary-l1-p1': [{ item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'skipped', note: 'unsure' }] },
  },
  blockedReviewer: {
    close: CLOSED('blocked'),
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot reach the tree', head: '', gates: [] }) },
  },
  foreignSha: {
    close: CLOSED('failed'),
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'elsewhere' } }) },
  },
  blockedFixer: {
    close: CLOSED('blocked'),
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:f1', owner: 'implementer' })] },
    steps: { 'fix-implementer-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'the environment has no compiler', gates: [], head: '' }) },
  },
  guidance: { unit: unit({ guidance: 'Keep the public API stable.' }) },
  demoStory: { unit: unit({ demo_required: true }) },
  demoAfterRepair: {
    unit: unit({ demo_required: true }),
    deliveries: [
      DELIVERY({ state: 'conflict', detail: 'the branch is behind', reviewed_sha: 'h2' }),
      DELIVERY({}),
    ],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
    files: ['tally/merge.py', 'tally/stats.py'],
  },
  conflictRepaired: {
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
    files: ['tally/merge.py'],
  },
  repairForeignSha: {
    // Path 6 in a repair loop: the repair's reviewer answers on another commit, so the run ends
    // failed, not blocked, and closes with --outcome failed.
    close: CLOSED('failed'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({})],
    steps: { 'review-adversary-l2-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'elsewhere' } }) },
  },
  repairFixerFailed: {
    // Path 6 in a repair loop: the repair loop's fixer returns failed, so the run ends failed.
    close: CLOSED('failed'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
    steps: { 'fix-implementer-l2-p1': (r) => ({ ...r, status: 'failed', summary: 'the fix could not run', gates: [], head: '' }) },
  },
  repairLoopAtCap: {
    // The repair loop's own cap of 2: a finding held on every pass reaches arbitrate-l2 after
    // pass 2, and one more pass ends the run blocked, cap.
    close: CLOSED('blocked'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({}), DELIVERY({}), DELIVERY({})],
    findings: {
      'review-adversary-l2-p1': [finding({ key: 'code:k1', owner: 'implementer' })],
      'review-adversary-l2-p2': [finding({ key: 'code:k1', owner: 'implementer' })],
      'review-adversary-l2-p3': [finding({ key: 'code:k1', owner: 'implementer' })],
    },
  },
  kindDocsRepaired: {
    // A repair of a kind whose implement agent is not the implementer: the repair goes to the
    // kind's own builder (S5P-N10).
    unit: unit({ kind: 'docs', tests_agent: '', tests_method: '', impl_agent: 'technical-writer', impl_method: 'docs', red_gate: false }),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'docs:f1', owner: 'technical-writer' })] },
  },
  blockedRecorder: {
    // The demo-recorder stops: the run ends through the checkpoint, once, and nothing follows.
    unit: unit({ demo_required: true }),
    steps: { evidence: (r) => ({ ...r, status: 'blocked', summary: 'the demo directory cannot be written', gates: [], head: '' }) },
  },
  blockedSecondRecorder: {
    // The second recording, after a repair, stops too (S6R-story-workflow-8): that caller ends the
    // run itself (D5) as well - one close, no second delivery, the recorder's summary kept.
    unit: unit({ demo_required: true }),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'the branch is behind', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
    files: ['tally/merge.py', 'tally/stats.py'],
    steps: { 'evidence-2': (r) => ({ ...r, status: 'blocked', summary: 'the demo directory cannot be written', gates: [], head: '' }) },
  },
  frozenTestBlocksRepair: {
    close: CLOSED('blocked'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' })],
    steps: {
      'repair-1': (r) => ({ ...r, gates: [gateEntry('green', r.head, { passed: false, failures: ['frozen tests changed: tests/test_stats.py'] })] }),
      'repair-1-retry1': (r) => ({ ...r, gates: [gateEntry('green', r.head, { passed: false, failures: ['frozen tests changed: tests/test_stats.py'] })] }),
    },
  },
  repairWithoutFiles: {
    close: CLOSED('failed'),
    deliveries: [DELIVERY({ state: 'ci_failed', detail: 'ci red', reviewed_sha: 'rv1' })],
    files: null, // the passing --since green entry then carries no changed_files
    steps: {
      'repair-1': (r) => {
        const g = r.gates.find((x) => x.gate === 'green')
        delete g.changed_files
        return r
      },
    },
  },
  laterLoopSince: {
    deliveries: [DELIVERY({ state: 'ci_failed', detail: 'ci red', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'test:f7', category: 'test', owner: 'test-writer' })] },
    files: ['tally/stats.py'],
  },
  staleReview: {
    deliveries: [DELIVERY({ state: 'review_stale', reviewed_sha: 'rv1', changed_files: ['tally/other.py'], diff_patch: 'patch-stale' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f8', owner: 'implementer' })] },
  },
  deliveryRefused: {
    close: CLOSED('blocked'), deliveries: [DELIVERY({ ok: false, state: 'refused', error: 'the checkout is dirty' })] },
  deliveryNeedsPerson: {
    close: CLOSED('blocked'), deliveries: [DELIVERY({ ok: false, state: 'refused', error: 'CHANGELOG.md is protected', needs_person: 'protected_path', hand_items: [] })] },
  deliveryRoundsBound: {
    close: CLOSED('blocked'),
    limits: { delivery_rounds: 2 },
    deliveries: [DELIVERY({ state: 'ci_failed', detail: '1', reviewed_sha: 'rv1' }), DELIVERY({ state: 'ci_failed', detail: '2', reviewed_sha: 'rv2' }), DELIVERY({ state: 'ci_failed', detail: '3', reviewed_sha: 'rv3' })],
  },
  awaitingMerge: {
    close: CLOSED('needs_human'), deliveries: [DELIVERY({ state: 'awaiting_merge', pr: 'https://example/pr/9' })] },
  ciFailed: {
    // Row 1: a failed CI with the link the check named. The repair reads the detail, loop 2 runs
    // over the repair's files, and the second delivery merges.
    deliveries: [DELIVERY({ state: 'ci_failed', detail: 'ci: the build is red', reviewed_sha: 'rv1', pr: 'https://example/pr/7' }), DELIVERY({ pr: 'https://example/pr/7' })],
    files: ['tally/stats.py'],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
  },
  awaitingMergeKind: {
    close: CLOSED('needs_human'), deliveries: [DELIVERY({ state: 'awaiting_merge', pr: 'https://example/pr/9', needs_person: 'protected_path', hand_items: [] })] },
  awaitingMergeLocal: {
    close: CLOSED('needs_human'), deliveries: [DELIVERY({ state: 'awaiting_merge', needs_person: 'configured', hand_items: [] })] },
  refreezeAfterRepair: {
    // Path 4 in a delivery round: the repair reports frozen tests, the test-writer re-freezes,
    // the repair runs again, loop 2 reviews the range and the delivery merges. The delivery's
    // reviewed_sha is the loop-1 verdict head (the stub's second head), as the tool answers it.
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'h2' }), DELIVERY({})],
    files: ['tests/test_blade.py'],
    steps: {
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'the frozen test asserts the old behaviour', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'asserts the old behaviour' }] },
      }),
    },
  },
  refreezeAgainBlocked: {
    // A second report of frozen tests in one round ends the run: one test-writer step, no review.
    close: CLOSED('blocked'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' })],
    steps: {
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'first report', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'asserts the old behaviour' }] },
      }),
      'repair-1-again': (r) => ({
        ...r, status: 'blocked', summary: 'second report', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'it still freezes the bug' }] },
      }),
    },
  },
  repairDefectsRedGate: {
    // A docs story can carry a red gate: its repair's report goes to the test-writer too.
    unit: unit({ kind: 'docs', tests_agent: '', tests_method: '', impl_agent: 'technical-writer', impl_method: 'docs', red_gate: true }),
    deliveries: [DELIVERY({ state: 'ci_failed', detail: 'docs: the check is red', reviewed_sha: 'rv1' }), DELIVERY({})],
    steps: {
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'the frozen test blocks the docs fix', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_docs.py', test: 'test_render', reason: 'asserts the old heading' }] },
      }),
    },
  },
  repairDefectsNoRedGate: {
    // A report from a kind without a red gate ends blocked: no test-writer, no review, no delivery.
    close: CLOSED('blocked'),
    unit: unit({ kind: 'docs', tests_agent: '', tests_method: '', impl_agent: 'technical-writer', impl_method: 'docs', red_gate: false }),
    deliveries: [DELIVERY({ state: 'ci_failed', detail: 'docs: the check is red', reviewed_sha: 'rv1' })],
    steps: {
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'the frozen test blocks the docs fix', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_docs.py', test: 'test_render', reason: 'asserts the old heading' }] },
      }),
    },
  },
  refreezeTwoRounds: {
    // An implement-stage test-defects, then two delivery rounds each reporting once: no step name
    // repeats, the round carried in the name (D2).
    limits: { delivery_rounds: 3 },
    deliveries: [DELIVERY({ state: 'ci_failed', detail: '1', reviewed_sha: 'rv1' }), DELIVERY({ state: 'ci_failed', detail: '2', reviewed_sha: 'rv2' }), DELIVERY({})],
    steps: {
      implement: (r) => ({
        ...r, status: 'blocked', summary: 'the frozen test is wrong', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_stats.py', test: 'test_median', reason: 'asserts the bug' }] },
      }),
      'repair-1': (r) => ({
        ...r, status: 'blocked', summary: 'round one reports', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_more.py', test: 'test_one', reason: 'freezes the old sum' }] },
      }),
      'repair-2': (r) => ({
        ...r, status: 'blocked', summary: 'round two reports', gates: [], head: '',
        data: { test_defects: [{ path: 'tests/test_more.py', test: 'test_two', reason: 'freezes the old sum' }] },
      }),
    },
  },
  guidedDirect: {
    // RW P4, worked: the person's direct, the rounds at the cap less one - one more round, no
    // arbiter. cap 3, rounds_used 2, a finding the reviewer keeps open.
    unit: unit({ guidance: 'fix the retry', blocked: { kind: 'finding' }, rounds_used: 2 }),
    limits: { passes: 3 },
    close: CLOSED('blocked'),
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:d1' })],
      'review-adversary-l1-p2': [finding({ key: 'code:d1' })],
    },
  },
  flagUnit: {
    // RW S4, worked: the unit names a flag item, the fix's green entry renews it, and only a
    // checked mark covers one. The uncovered item's finding routes to the test-writer.
    unit: unit({ review_items: ['flag-off:k'] }),
    coverage: {
      'review-adversary-l1-p1': [
        { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
        { item: 'flag-off:k', state: 'not_checkable', note: 'the flag is off here' },
      ],
      'review-adversary-l1-p2': [
        { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
        { item: 'not-a-flag', state: 'checked', note: 'the flag is off here' },
      ],
    },
    steps: {
      'fix-test-writer-l1-p1': (r) => ({
        ...r, gates: r.gates.map((g) => ({ ...g, metrics: { flags: { review_items: ['not-a-flag'] } } })),
      }),
    },
  },
  flagCheckedBySecurity: {
    // RW S4 with two lenses: only the security reviewer marks the flag item checked, and the loop
    // ends clean on the first pass.
    unit: unit({ criticality: 'high', review_items: ['flag-s:k'] }),
    coverage: {
      'review-adversary-l1-p1': [
        { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
      ],
      'review-security-reviewer-l1-p1': [
        { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
        { item: 'flag-s:k', state: 'checked', note: 'the threat model names it' },
      ],
    },
  },
  spikeServed: { steps: { tests: askOnce(1) } },
  spikeThenRedRetry: {
    // Row 4's carry after a gate retry: the spike is served, the step's own second attempt fails
    // its red gate once, and the retry's brief still carries the finding (plan 7, the stage row).
    steps: {
      tests: (r) => askOnce(1)(r.step.attempt === 2
        ? { ...r, gates: [gateEntry('red', r.head, { passed: false, failures: ['flaky'] })] }
        : r),
      'tests-retry1': (r) => r,
    },
  },
  spikeImplemented: { steps: { implement: askOnce(1) } },
  spikeLens: { steps: { 'review-adversary-l1-p1': askOnce(1) } },
  spikeFixed: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:f1', owner: 'implementer' })] },
    steps: { 'fix-implementer-l1-p1': askOnce(1) },
  },
  spikeWriterFixed: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'test:f2', category: 'test', owner: 'test-writer', title: 'weak test' })] },
    steps: { 'fix-test-writer-l1-p1': askOnce(1) },
  },
  spikeRecorded: { unit: unit({ demo_required: true }), steps: { evidence: askOnce(1) } },
  spikeRepaired: {
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' }), DELIVERY({})],
    steps: { 'repair-1': askOnce(1) },
  },
  spikePerStep: {
    // One spike per step: the second ask of the same step ends it blocked. One runner.
    close: CLOSED('blocked'),
    limits: { spikes_per_step: 1, spikes_per_run: 6 },
    steps: { tests: askOnce(2) },
  },
  spikePerRun: {
    // One spike per run: the second asking step ends blocked. One runner.
    close: CLOSED('blocked'),
    limits: { spikes_per_step: 6, spikes_per_run: 1 },
    steps: { tests: askOnce(1), implement: askOnce(1) },
  },
  spikeThreeAsks: {
    // Two per step: three asks give two runners, then blocked.
    close: CLOSED('blocked'),
    limits: { spikes_per_step: 2, spikes_per_run: 6 },
    steps: { tests: askOnce(3) },
  },
  spikeTwoAsks: {
    // Two per step: two asks give two runners, and the step then finishes.
    limits: { spikes_per_step: 2, spikes_per_run: 6 },
    steps: { tests: askOnce(2) },
  },
  spikeRefusedRunner: {
    // The tool refuses the spike: the step ends blocked with the refusal, no --outcome failed.
    close: CLOSED('blocked'),
    steps: { tests: askOnce(1) },
    spike: 'refused',
  },
  spikeSilentRunner: {
    // The runner returns nothing: the prelude's inconclusive finding, and the step again.
    steps: { tests: askOnce(1) },
    spike: 'silent',
  },
  walledLoop1: {
    // RW P1's two plants, in loop 1, beside one visible finding: a walled finding reaches no
    // fixer and no arbiter, and the run ends blocked.
    close: CLOSED('blocked'),
    findings: {
      'review-adversary-l1-p1': [
        finding({ key: 'code:v0', owner: 'implementer' }),
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
      'review-adversary-l1-p2': [
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
      'review-adversary-l1-p3': [
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
      'review-adversary-l1-p4': [
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
    },
  },
  walledLoop2: {
    // The same plants in a repair's loop.
    close: CLOSED('blocked'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' })],
    findings: {
      'review-adversary-l2-p1': [
        finding({ key: 'code:v0', owner: 'implementer' }),
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
      'review-adversary-l2-p2': [
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
      'review-adversary-l2-p3': [
        finding({ key: 'holdout:w1', category: 'holdout', title: 'walled HS-007', observed: 'HS-007 stays hidden' }),
        finding({ key: 'code:w2', title: 'walled HS-007', observed: 'HS-007 stays hidden', location: { path: '.factory/specs/../holdout/HS-007.md', line_start: 1, line_end: 2 } }),
      ],
    },
  },
  blockedStep: {
    close: CLOSED('blocked'),
    steps: { tests: (r) => ({ ...r, status: 'blocked', summary: 'the worktree is gone', gates: [], head: '' }) },
  },
  surveySilent: {
    // Twice nothing: the clerk's dictated answer is ok false, no run id, the error said.
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '', units: [] }),
  },
  surveyRefused: {
    survey: (s) => ({ ...s, ok: false, error: 'the specification is not approved', run_id: '', units: [] }),
  },
  surveyNotOnPath: {
    // The tool is on no Bash path (E2RUN-3): the clerk's dictated answer is ok false with the
    // error vsdd_not_on_path, no run is opened, and the run ends at the survey.
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '', units: [] }),
  },
  surveyOpenedRun: {
    // The failure shape survey.py itself prints: config and limits stay empty objects (D4).
    close: CLOSED('failed'),
    survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run', config: surveyConfig({ holdout: { mean_min: 0, must_pass_min: 0, stddev_max: 0 } }), limits: {} }),
  },
  surveyUnmetNoRun: {
    // Table 3.3 row 2's other case (S6R-story-workflow-10): an ok answer whose precondition is
    // unmet and that opened no run - blocked on the unmet rows, no close, for there is no lock.
    survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'spec', met: false, detail: 'not approved' }] }),
  },
  deliverSilent: {
    close: CLOSED('blocked'),
    deliveries: [{ ok: false, error: 'no JSON came out', state: '', pr: '', merged_sha: '', detail: '', reviewed_sha: '', changed_files: [], diff_patch: '', needs_person: '', hand_items: [] }],
  },
  closeSilentOnce: {
    close: [
      { ok: false, error: 'the terminal printed nothing', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] },
    ],
  },
  closeSilentAlways: {
    close: [
      { ok: false, error: 'nothing', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
      { ok: false, error: 'still nothing', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
    ],
  },
  closeNotOnPath: {
    // The tool went missing after the survey, as the first real run ended (E2RUN-3): the story runs
    // to its delivery, and both closes answer the clerk's dictated error vsdd_not_on_path.
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
    ],
  },
  closeNotOnPathPrinted: {
    // As closeNotOnPath, but the clerk appended the shell's printed line to the dictated name: the
    // name matched as a word anywhere in the error still brings the remedy summary (E2RUN-3).
    close: [
      { ok: false, error: 'vsdd_not_on_path (zsh: command not found: vsdd)', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
      { ok: false, error: 'vsdd_not_on_path (zsh: command not found: vsdd)', status: '', progress: false, decisions: [], next: { kind: '' }, sync: null, not_pushed: [], uncommitted: [] },
    ],
  },
  ungroundedFinding: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:g1', grounded: false, severity: 'critical' })] },
  },
  deadStep: {
    close: CLOSED('failed'),
    steps: { tests: () => { throw new DeadAgentError('the agent died') } },
  },
  deadImplement: {
    close: CLOSED('failed'),
    steps: { implement: () => { throw new DeadAgentError('the agent died') } },
  },
  deadTestDefects: {
    close: CLOSED('failed'),
    steps: {
      implement: (r) => ({ ...r, status: 'blocked', summary: 'the frozen test asserts the old behaviour', gates: [], head: '', data: { test_defects: [{ path: 'tests/test_stats.py', test: 'test_median', reason: 'asserts the old behaviour' }] } }),
      'test-defects': () => { throw new DeadAgentError('the agent died') },
    },
  },
  deadEvidence: {
    close: CLOSED('failed'),
    unit: unit({ demo_required: true }),
    steps: { evidence: () => { throw new DeadAgentError('the agent died') } },
  },
  deadRepair: {
    close: CLOSED('failed'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' })],
    steps: { 'repair-1': () => { throw new DeadAgentError('the agent died') } },
  },
  deadRepairTestDefects: {
    close: CLOSED('failed'),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'behind', reviewed_sha: 'rv1' })],
    steps: {
      'repair-1': (r) => ({ ...r, status: 'blocked', summary: 'the frozen test asserts the old behaviour', gates: [], head: '', data: { test_defects: [{ path: 'tests/test_blade.py', test: 'test_median', reason: 'asserts the old behaviour' }] } }),
      'test-defects-r1': () => { throw new DeadAgentError('the agent died') },
    },
  },
  deadSecondEvidence: {
    close: CLOSED('failed'),
    unit: unit({ demo_required: true }),
    deliveries: [DELIVERY({ state: 'conflict', detail: 'the branch is behind', reviewed_sha: 'h2' }), DELIVERY({})],
    findings: { 'review-adversary-l2-p1': [finding({ key: 'code:f9', owner: 'implementer' })] },
    files: ['tally/merge.py', 'tally/stats.py'],
    steps: { 'evidence-2': () => { throw new DeadAgentError('the agent died') } },
  },
  throwingStep: {
    close: CLOSED('failed'),
    steps: { implement: () => { throw new Error('the step exploded') } },
  },
  spikeLimit: {
    close: CLOSED('blocked'),
    limits: { spikes_per_step: 0, spikes_per_run: 0 },
    steps: {
      tests: (r) => ({
        ...r, status: 'needs_spike', summary: 'need an experiment',
        spike_request: { question: 'which format?', why_blocking: 'undocumented', kind: 'experiment' },
        gates: [], head: '',
      }),
    },
  },
  noUnit: {
    close: CLOSED('failed'), survey: (s) => ({ ...s, units: [] }) },
  badId: { args: { story: '-C oops' } },
  childForm: {
    args: null, // filled by the test: the child's position argument
  },
  kindDocs: {
    unit: unit({ kind: 'docs', tests_agent: '', tests_method: '', impl_agent: 'technical-writer', impl_method: 'docs', red_gate: false }),
  },
  kindChore: {
    unit: unit({ kind: 'chore', tests_agent: '', tests_method: '', impl_agent: 'devops', impl_method: 'repo-setup', red_gate: false }),
  },
  kindHarness: {
    unit: unit({ kind: 'harness', tests_agent: '', tests_method: '', impl_agent: 'verifier', impl_method: 'proofs', red_gate: false }),
  },
  kindFacade: {
    unit: unit({ kind: 'facade', tests_agent: '', tests_method: '', impl_agent: 'implementer', impl_method: 'service-clone', red_gate: false }),
  },
  kindPort: { unit: unit({ kind: 'port', tests_method: 'equivalence-tests', impl_method: 'port-translation' }) },
  tierOverride: {
    override: { model: 'opus', effort: 'low' },
    survey: (s) => ({ ...s, config: surveyConfig({ tier_override: { model: 'opus', effort: 'low' } }) }),
  },
  unknownLimit: {
    close: CLOSED('failed'),
    survey: (s) => ({ ...s, limits: { ...s.limits, bogus_limit: 7 } }),
  },
  smallBudget: {
    close: CLOSED('blocked'), limits: { agents: 900, story_agents: 3 } },
  startRed: { unit: unit({ position: 'red' }) },
  startGreen: { unit: unit({ position: 'green', head: 'gh1', diff_patch: 'patch-full-h0', test_output: 'log-h0', rounds_used: 1 }) },
  startReviewed: { unit: unit({ position: 'reviewed' }) },
  startEvidenced: { unit: unit({ position: 'evidenced' }) },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the dump form

// The dumped `changed` table: one row per --since green result, "<since>..<head>" to its files.
const changedTable = (calls) => {
  const table = {}
  for (const call of calls) {
    for (const g of (call.result && call.result.gates) || []) {
      if (g.gate === 'green' && g.passed && Array.isArray(g.changed_files) && g.since) {
        table[`${g.since}..${call.result.head}`] = g.changed_files
      }
    }
  }
  return table
}

// dump <name> [<file>]: run one scenario and print what the cross test (tests/lint/test_story_workflow.py)
// feeds to vsdd.state.verdicts.rebuild, and what a seam test replays against a real project. The
// optional file holds {unit, deliveries, run_id, project_dir, plugin_root}: its members are laid
// over the scenario, so the dumped relay and closing commands name a real project and run.
const dump = async (name, overlayFile) => {
  const overlay = overlayFile ? JSON.parse(fs.readFileSync(overlayFile, 'utf8')) : {}
  const scenario = { ...SCENARIOS[name], ...overlay }
  const u = scenario.unit || unit()
  const run = await runStory(scenario)
  const calls = (run.calls || [])
    .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))
  const spikes = (run.calls || [])
    .filter((c) => c.agentType === 'vsdd-factory:spike-runner')
    .map((c) => ({ prompt: c.prompt, result: c.result }))
  process.stdout.write(`${JSON.stringify({
    subject: u.id,
    cap: (scenario.limits || {}).passes || 3,
    waived: u.waived,
    acs: u.acs,
    changed: changedTable(run.calls || []),
    calls,
    spikes,
    verdicts: run.result ? run.result.verdicts : [],
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const name = process.argv[2] === 'dump' ? process.argv[3] : null
  if (!name) {
    process.stderr.write('usage: node story_scenario.mjs dump <scenario name> [<overlay file>]\n')
    process.exit(2)
  }
  await dump(name, process.argv[4])
}
