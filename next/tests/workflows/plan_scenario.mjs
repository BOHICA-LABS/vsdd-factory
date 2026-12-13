// The plan scenario harness: runs the shipped plugins/vsdd-factory/workflows/plan.js with
// stubs, one scenario at a time, and holds every call to the plan's step table
// (plan widen/wave-3 wf-plan.md 3.4). Node built-ins only; see plan.test.mjs for the tests
// and the `dump` form's consumer.
//
//   import { PLAN_FILE, survey, gate, outline, finding, contract, SCENARIOS, runPlan } from './plan_scenario.mjs'
//   const run = await runPlan({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt: the survey, the schedule relays and the
// close. A step answers from its identity line, by default done with a passing result whose
// data keys the method's own schema requires; steps[<name>] overrides one step. A reviewing,
// fixing or arbitrating stub returns the step object exactly as its brief gave it, loop and
// pass included (ORCH-31).

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const PLAN_FILE = path.join(PLUGIN, 'workflows', 'plan.js')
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

// The canned config of a plan survey: the seven required members of the typed survey.config,
// the plan frame's own values beside them (survey-plan 3.2, as built).
export const config = (extra = {}) => ({
  tier_override: null,
  review_rules: '',
  holdout: { mean_min: 0.85, must_pass_min: 0.6, stddev_max: 0.15 },
  guidance: '',
  revise: {},
  notes: [],
  frame: {},
  ...extra,
})

// A survey answer valid against schemas/survey.schema.json, plan frame.
export const survey = (extra = {}) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'plan', subject: '', cycle: 'C-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b0', preconditions: [], done: [], units: [],
  config: config(), limits: {}, leftovers: [], spikes_used: 0, rounds_used: 0, elsewhere: [], hand_commits: [], decisions: [], waived: [],
  next: { kind: 'workflow', command: 'vsdd-factory:wave', args: {} },
  ...extra,
})

// A passing plan schedule relay, shaped as vsdd plan schedule prints it: the sha it measured,
// metrics.waves naming every story by identifier, and the estimate.
export const gate = (n, extra = {}) => ({
  ok: true, gate: 'plan', subject: 'plan', passed: true, sha: `sch${n}`, evidence: `ev-plan-sch${n}`,
  failures: [],
  metrics: {
    waves: { 'W-01': ['S-1.01'], 'W-02': ['S-1.02'] },
    estimate: { stories: 2, waves: 2, agents: 9 },
    lacks: [],
  },
  ...extra,
})

// Outline data valid against schemas/outline-data.schema.json: one epic, two stories.
export const outline = (extra = {}) => ({
  epics: [
    { id: 'E-1', title: 'The one epic', contracts: ['BC-1.01.001'], stories: [
      { id: 'S-1.01', title: 'The first story', depends_on: [] },
      { id: 'S-1.02', title: 'The second story', depends_on: ['S-1.01'] },
    ] },
  ],
  ...extra,
})

// The wall test's marker (WB-wf-plan-1, WR-wf-plan-F1-2): the text of a walled finding that
// must reach no prompt and label the plan's own test does not spare. Alphanumeric and hyphens
// only, so it survives a JSON round-trip byte for byte and an includes() never misses a leak.
export const WALLED_MARKER = 'hs-plan-wall-11'

// A finding valid against schemas/finding.schema.json.
export const finding = (extra = {}) => ({
  key: 'code:E-1:x', title: 'A defect', severity: 'high', category: 'code', scope: 'unit',
  owner: 'story-writer', location: { path: '.factory/stories/E-1/S-1.01.md', line_start: 1, line_end: 2 },
  spec_ref: 'BC-1.01.001', repro: 'read the story', observed: 'wrong', expected: 'right',
  ...extra,
})

// The plan gate's P-SCEN:uncovered finding (ORCH-482): the wave named in the
// subject has no hidden scenario, the owner is the product-owner, and the
// message names the wave's uncovered contracts by id, as gate_plan.py's
// _p_scen writes it — the ids a fixing product-owner writes a scenario for.
export const psenFinding = (wave) => finding({
  key: `P-SCEN:uncovered:.factory/holdout:${wave}`,
  title: `the wave ${wave} has no hidden scenario; the product-owner writes one for BC-1.01.003`,
  severity: 'high', category: 'coverage', scope: 'spec', owner: 'product-owner',
  location: { path: '.factory/holdout', line_start: 1, line_end: 1 },
  spec_ref: 'BC-1.01.003', repro: 'vsdd gate plan', expected: 'a scenario covers the wave',
  observed: `the wave ${wave} has no hidden scenario; the product-owner writes one for `
    + "BC-1.01.003 (no scenario covers the wave, and no later wave's scenario cites "
    + 'one of its contracts)',
})

// A failing plan schedule relay with ONE finding, the gate's P-SCEN:uncovered,
// owner product-owner, subject the wave (ORCH-482's measured finding).
export const psenGate = (n = 1, wave = 'W-04') => gate(n, {
  passed: false,
  failures: [`P-SCEN:uncovered: the wave ${wave} has no hidden scenario`],
  findings: [psenFinding(wave)],
})

// A failing plan schedule relay whose finding is a readiness lack, shaped as
// the schedule loop test's own leg builds it: the P-READY finding, owner
// story-writer, beside metrics.lacks.
const READY_METHOD = { scaffold: 'repo-setup', harness: 'toolchain' }
// The one home of the P-READY lack builders (C1-2): the cap-reported-once world
// below is built from them, and plan_schedule_loop.test.mjs holds its own
// builders (METHOD, lack, failing) against them on that world.
export const readyFinding = (word) => finding({
  key: `P-READY:no_chore:lack: ${word}`,
  title: `the project lacks ${word}: add a chore story in E-0 with impl_method: ${READY_METHOD[word]}`,
  severity: 'high', category: 'traceability', scope: 'spec', owner: 'story-writer',
  location: { path: `lack: ${word}` }, spec_ref: '', repro: '', expected: '',
  observed: `the project lacks ${word}: add a chore story in E-0 with impl_method: ${READY_METHOD[word]}`,
})
export const readyGate = (n, word) => gate(n, {
  passed: false,
  failures: [readyFinding(word).title],
  findings: [readyFinding(word)],
  metrics: { lacks: ['scaffold', 'harness'] },
})

// ---------------------------------------------------------------- the step table of plan 3.4

// One row per step the script may dispatch: name pattern, agent and method. A clerk relay is a
// row too; the survey call is excepted from the tier check (the override is its answer).
const stepRows = [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^readiness$/, agent: 'clerk', relay: true },
  { re: /^outline(-retry\d+)?$/, agent: 'story-writer', method: 'decompose' },
  { re: /^write-(\d+)(-retry\d+)?$/, agent: 'story-writer', method: 'story', gate: 'plan', each: true },
  { re: /^schedule-(\d+)$/, agent: 'clerk', relay: true },
  { re: /^schedule-fix-(\d+)(-retry\d+)?$/, agent: 'story-writer', method: 'story', gate: 'plan', each: true },
  // ORCH-482: the schedule's scenario fix, the product-owner's own step.
  { re: /^schedule-scenarios-(\d+)(-retry\d+)?$/, agent: 'product-owner', method: 'holdout-scenarios', gate: 'spec' },
  // ORCH-482: at the cap one reporting step goes to the first open finding's
  // owner for the blocked word, so the checkpoint opens its decision; the
  // owner rides in the name, and the method is the agent's own plan method.
  { re: /^schedule-report-([a-z-]+)$/, agent: (name) => /^schedule-report-([a-z-]+)$/.exec(name)[1] },
  { re: /^review-adversary-l(\d+)-p(\d+)(-retry\d+)?$/, agent: 'adversary', method: 'review-stories', review: true, looped: true, passFromName: true },
  { re: /^fix-story-writer-l(\d+)-p(\d+)(-retry\d+)?$/, agent: 'story-writer', method: 'story', gate: 'plan', each: true, looped: true, passFromName: true },
  { re: /^arbitrate-l1$/, agent: 'architect', method: 'arbitrate', looped: true, passFromName: false },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true },
]

const rowFor = (name) => {
  for (const row of stepRows) {
    const m = row.re.exec(name)
    if (m) return { ...row, name }
  }
  return null
}

// The relay's two background sentences, word for word; the clerk file carries them too.
export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

// contract(run, override): every call the run made must match its row of 3.4 - agent type,
// method, tier, the closing gate, the data keys - and a reviewing, fixing or arbitrating call
// must have its identity echoed with loop 1 and its pass. A reviewing or arbitrating prompt
// names no walled finding (RW P3); the scenes hold the plant keys to refuse.
export function contract(run, override = null) {
  const { tiers, agents } = tierTable()
  const problems = []
  const calls = run.calls || []
  for (const call of calls) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    if (/^spike /.test(call.label || '')) {
      if (call.agentType !== 'vsdd-factory:spike-runner') {
        problems.push(`${at}: the spike runner is not the spike-runner agent`)
      }
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    const row = rowFor(name)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    const rowAgent = typeof row.agent === 'function' ? row.agent(name) : row.agent
    if (agent !== rowAgent) problems.push(`${at}: agent ${agent} is not the row's ${rowAgent}`)
    // Tier: the roster's, or the override for every step after the survey (the survey excepted).
    const want = row.survey ? tiers[agents[agent]] || tiers.clerk : override || tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    const prompt = call.prompt || ''
    const method = /^Method: (\S+)\./m.exec(prompt)?.[1]
    const closing = /Finish by running[^:]*: vsdd -C \S+ ([^]*?) --wait 540 --json/.exec(prompt)?.[1] || ''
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
        if (row.each && !/once for each story you (wrote|changed)/.test(prompt)) {
          problems.push(`${at}: step "${name}" closes without "once for each story" in its brief`)
        }
      }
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
      }
      // ORCH-31: the echoed identity of a reviewing, fixing or arbitrating step carries the
      // loop and the pass its brief gave it.
      if (row.looped) {
        const echo = /Return step = ({.*?}) unchanged\./.exec(prompt)
        const identity = echo ? JSON.parse(echo[1]) : null
        const pass = row.passFromName ? Number(/-p(\d+)$/.exec(name)?.[1] || 1) : identity ? identity.pass : 0
        if (!identity) problems.push(`${at}: the prompt carries no identity to return`)
        else if (identity.loop !== 1 || identity.pass !== pass) {
          problems.push(`${at}: the identity carries loop ${identity.loop}, pass ${identity.pass}; loop 1, pass ${pass} expected`)
        }
      }
      if (row.review) {
        if (!/Commit reviewed: \S+\./.test(prompt)) problems.push(`${at}: the review prompt names no commit reviewed`)
        if (!/Review rules: /.test(prompt)) problems.push(`${at}: the review prompt names no review rules`)
        if (!/Account for each of: /.test(prompt)) problems.push(`${at}: the review prompt names no items`)
      }
      if (row.survey) {
        // The survey relay is the clerk's own call and takes the recorded config.
      }
    }
    if (row.relay && !prompt.includes(BACKGROUND_SENTENCES)) {
      problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

let counter = 0
const nextHead = () => `h${++counter}`

// The default step answer: the identity echoed unchanged, a head, and the data shape the
// method's Result names. The reviewer marks every item the prompt asks it to account for
// checked, and answers every claim resolved, unless the scenario names the step's own answer.
// A write step yields before it answers and records start/end on `events`, so a test can see
// every write step start before the first one returns.
const defaultStep = (sc) => {
  const state = { sha: 'sch0', current: 'h0' }
  const events = []
  return {
    sha: () => state.sha,
    setSha: (sha) => { state.sha = sha },
    events,
    fn: async (prompt, opts = {}) => {
      const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
      const method = /^Method: (\S+)\./m.exec(prompt)?.[1] || ''
      const need = ((((opts || {}).schema || {}).properties || {}).data || {}).required || []
      if (/^write-/.test(identity.name)) {
        events.push(`start:${identity.name}`)
        await Promise.resolve()
      }
      const out = {
        step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
        head: 'h1', gates: [], data: {},
      }
      if (method === 'decompose') {
        out.data = { epics: (sc.epics && sc.epics.epics) || outline().epics }
        out.data = sc.outlineUnusable ? { ...out.data, ...sc.outlineUnusable } : out.data
      } else if (method === 'review-stories') {
        const must = /Account for each of: (.*?)\. Claims to verify/.exec(prompt)?.[1] || ''
        const items = must === 'nothing' ? [] : must.split(', ')
        const claimed = /Claims to verify from the last pass: (\[[\s\S]*?\])\. Not yet covered/.exec(prompt)
        const checks = claimed ? JSON.parse(claimed[1]).map((c) => ({ key: c.key, outcome: 'resolved' })) : []
        out.head = state.sha
        out.data = {
          reviewed_sha: sc.foreignSha ? 'elsewhere' : state.sha,
          findings: (sc.findings && sc.findings[identity.name]) || [],
          claim_checks: (sc.claims && sc.claims[identity.name]) || checks,
          coverage: (sc.coverage && sc.coverage[identity.name]) ||
            items.map((item) => ({ item, state: 'checked', note: 'shown' })),
        }
      } else if (need[0] === 'resolutions') {
        out.data = { resolutions: (sc.resolutions && sc.resolutions[identity.name]) || [] }
      } else if (need[0] === 'rulings') {
        out.data = { rulings: (sc.rulings && sc.rulings[identity.name]) || [] }
      }
      if (/^write-/.test(identity.name)) events.push(`end:${identity.name}`)
      // ORCH-579: the reporting step answers the word it is asked for - blocked
      // (kind spec_gap), unless the scenario names that step's own answer. The
      // default reason names no round count: the world it answers in may have
      // spent none (C2-2).
      if (/^schedule-report-/.test(identity.name) && !((sc.steps || {})[identity.name])) {
        out.status = 'blocked'
        out.blocked = { kind: 'spec_gap', reason: 'the plan gate still fails at the cap' }
      }
      return out
    },
  }
}

const clerkAnswer = (sc, stepStub) => (prompt) => {
  // The command is the prompt's last line: the relay's prose above it names the other commands.
  const tail = prompt.split('\n').pop()
  if (/vsdd survey plan/.test(tail)) {
    const base = survey()
    const seeded = sc.limits ? { ...base, limits: { ...base.limits, ...sc.limits } } : base
    return sc.survey ? sc.survey(seeded) : seeded
  }
  // The readiness relay: vsdd gate plan with no --story answers the readiness lacks
  // (open question 2, answered by the gate as built).
  if (/ gate plan --json$/.test(tail.trim())) {
    const ready = { ok: true, gate: 'plan', subject: 'plan', passed: false, sha: '', evidence: '',
      failures: [], metrics: { lacks: sc.readinessLacks || ['harness'] } }
    // ORCH-577: the relay answer's own findings, absent by default, so every
    // landed scenario answers as today.
    if (sc.readinessFindings) ready.findings = sc.readinessFindings
    return ready
  }
  if (/plan schedule/.test(tail)) {
    const list = sc.schedules && sc.schedules.length ? sc.schedules : [gate(1)]
    const g = list.length > 1 ? list.shift() : list[0]
    if (g && g.passed && g.sha) stepStub.setSha(g.sha)
    return { ok: false, error: '', gate: 'plan', subject: 'plan', passed: false, sha: '', evidence: '', failures: [], metrics: {}, ...g }
  }
  if (/checkpoint plan/.test(tail)) {
    const list = sc.close && sc.close.length ? sc.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }]
    const c = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' }, ...c }
  }
  return { ok: false, error: 'the clerk was asked for an unknown command', gate: '', subject: '', passed: false, sha: '', evidence: '', failures: [], status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }
}

// ---------------------------------------------------------------- the run

// Run the shipped plan.js once. Everything is optional; the defaults give a clean run: the
// outline names one epic of two stories, the schedule passes on the first relay, the review
// converges on the first pass, and the close answers done.
// A scenario is never consumed by its run: the sequences are copied, so one scenario may back
// many tests.
export async function runPlan(scenario = {}) {
  const sc = {
    ...scenario,
    schedules: [...(scenario.schedules || [])],
    close: [...(scenario.close || [])],
  }
  counter = 0
  const stepStub = defaultStep(sc)
  const clerk = sc.clerk || clerkAnswer(sc, stepStub)
  const agents = {
    '*': async (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) {
        const name = JSON.parse(identity[1]).name
        const over = (sc.steps || {})[name]
        const base = await stepStub.fn(prompt, opts)
        if (over === undefined) return base
        return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
      }
      // A served spike runner answers a finding; the step that asked starts again with it.
      if (/^Method: spike\./.test(prompt)) {
        return { ledger_id: 'L1', question: 'which layering?', verdict: 'answered', answer: 'the layering is by hand', method: '', evidence: [], confidence: 1, cached: false }
      }
      return clerk(prompt)
    },
  }
  const run = await runWorkflowFile(PLAN_FILE, {
    args: sc.args || 'prepare the plan',
    agents,
    maxAgents: sc.maxAgents || 200,
  })
  run.events = stepStub.events
  run.problems = contract(run, sc.override)
  return run
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the scenarios

// A close answer: the tool decides from disk, and the script returns its word (D10).
const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }]

// The failed close, for a run that ends failed and closes with --outcome failed (3.3).
const FAILED_CLOSE = [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }]
const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }]

export const SCENARIOS = {
  // j1: row 1, every stage in order, the close answering done.
  clean: {},
  // ORCH-309: a delta scope whose survey's frame names the cycle's stored
  // change analysis; every planner task carries its path, and the outline
  // says it re-traces the stories the analysis names.
  deltaAnalysis: {
    survey: (s) => ({
      ...s, scope: 'delta',
      config: config({ frame: { change_analysis: '/proj/.factory/cycles/C-1/units/feature.json' } }),
    }),
  },
  // j6: three epics, so the write stage fans out over three steps in one parallel().
  threeEpics: {
    epics: { epics: [
      { id: 'E-1', title: 'one', contracts: [], stories: [ { id: 'S-1.01', title: 'a', depends_on: [] } ] },
      { id: 'E-2', title: 'two', contracts: [], stories: [ { id: 'S-1.02', title: 'b', depends_on: [] } ] },
      { id: 'E-3', title: 'three', contracts: [], stories: [ { id: 'S-1.03', title: 'c', depends_on: [] } ] },
    ] },
    schedules: [gate(1, { metrics: { waves: { 'W-01': ['S-1.01', 'S-1.02', 'S-1.03'] }, estimate: { stories: 3, waves: 1, agents: 12 } } })],
  },
  // j2: the free text and the object forms; the schedule relays twice to prove the counter.
  objectArgs: { args: { guidance: 'keep stories small; make it (fast) *now*!', repo: 'api' } },
  // j3: the survey's five shapes of 3.3.
  silentSurvey: {
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '' }),
  },
  refusedSurvey: {
    survey: (s) => ({ ...s, ok: false, error: 'the specification is not approved', run_id: '' }),
  },
  unmetNoRun: {
    survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'spec_approved', met: false, detail: 'not approved' }] }),
  },
  surveyNotOnPath: {
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' }),
  },
  openedRunFailure: {
    close: FAILED_CLOSE,
    survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run', config: config({ holdout: { mean_min: 0, must_pass_min: 0, stddev_max: 0 } }), limits: {} }),
  },
  unknownLimit: {
    close: FAILED_CLOSE,
    survey: (s) => ({ ...s, limits: { ...s.limits, bogus_limit: 7 } }),
  },
  badTier: {
    close: BLOCKED_CLOSE,
    survey: (s) => ({ ...s, config: config({ tier_override: { model: 'fable' } }) }),
  },
  // j4: the start table, by hand.
  startOutline: { survey: (s) => ({ ...s, done: ['outline'] }) },
  startSchedule: { survey: (s) => ({ ...s, done: ['schedule'] }) },
  startReview: { survey: (s) => ({ ...s, done: ['review'] }) },
  startBogus: { survey: (s) => ({ ...s, done: ['bogus'] }) },
  doneNoArray: { close: FAILED_CLOSE, survey: (s) => ({ ...s, done: 'outline' }) },
  // j5: the outline's rows of 5.1.
  outlineNoEpics: { close: BLOCKED_CLOSE, epics: { epics: [] } },
  outlineRepeatedEpic: {
    close: BLOCKED_CLOSE,
    epics: { epics: [ { id: 'E-1', title: 'a', contracts: [], stories: [ { id: 'S-1.01', title: 's', depends_on: [] } ] },
      { id: 'E-1', title: 'b', contracts: [], stories: [ { id: 'S-1.02', title: 't', depends_on: [] } ] } ] },
  },
  outlineEpicNoStory: {
    close: BLOCKED_CLOSE,
    epics: { epics: [ { id: 'E-1', title: 'a', contracts: [], stories: [] } ] },
  },
  outlineEpicNoId: {
    // An empty id: the outline schema requires the key, the script the text (5.1).
    close: BLOCKED_CLOSE,
    epics: { epics: [ { id: '', title: 'no id', contracts: [], stories: [ { id: 'S-1.01', title: 's', depends_on: [] } ] } ] },
  },
  outlineRepeatedStory: {
    close: BLOCKED_CLOSE,
    epics: { epics: [ { id: 'E-1', title: 'a', contracts: [], stories: [
      { id: 'S-1.01', title: 'one', depends_on: [] },
      { id: 'S-1.01', title: 'two', depends_on: [] },
    ] } ] },
  },
  outlineStoryNoId: {
    close: BLOCKED_CLOSE,
    epics: { epics: [ { id: 'E-1', title: 'a', contracts: [], stories: [ { id: '', title: 'no id', depends_on: [] } ] } ] },
  },
  outlineAwkwardIds: {
    // An id and a title with a space, an accent, a star and a quote ride in the prompt as
    // JSON: in no command and no step name (5.1).
    epics: { epics: [ { id: "E- café *l'atest", title: 'The "first" epic', contracts: [], stories: [ { id: 'S-1.01', title: 'a story', depends_on: [] } ] } ] },
  },
  // j6: the write stage's stops.
  writeBlocked: {
    close: BLOCKED_CLOSE,
    steps: { 'write-1': (r) => ({ ...r, status: 'blocked', summary: 'the specification moved', head: '', gates: [] }) },
  },
  writeDead: {
    close: FAILED_CLOSE,
    steps: { 'write-1': () => { throw new Error('the step exploded') } },
  },
  // j7: the plan gate's fix rounds and unusable passes.
  gateFailsOnce: {
    schedules: [gate(1, { passed: false, failures: ['P-COV: no criterion covers BC-1.01.001'] }), gate(2)],
    close: CLOSED('done'),
    resolutions: { 'schedule-fix-1': [ { key: 'code:x', resolution: 'fixed', commit: 'c1' } ] },
  },
  gateFailsThreeTimes: {
    close: BLOCKED_CLOSE,
    schedules: [
      gate(1, { passed: false, failures: ['f1'] }),
      gate(2, { passed: false, failures: ['f2'] }),
      gate(3, { passed: false, failures: ['f3'] }),
    ],
    resolutions: {
      'schedule-fix-1': [ { key: 'code:x', resolution: 'fixed', commit: 'c1' } ],
      'schedule-fix-2': [ { key: 'code:y', resolution: 'fixed', commit: 'c2' } ],
    },
  },
  scheduleOkFalse: {
    close: BLOCKED_CLOSE,
    schedules: [gate(1, { ok: false, error: 'the run record is unreadable', passed: false })],
  },
  scheduleNoSha: { close: FAILED_CLOSE, schedules: [gate(1, { sha: '' })] },
  scheduleNoWaves: { close: FAILED_CLOSE, schedules: [gate(1, { metrics: { estimate: { agents: 2 } } })] },
  scheduleUnsafeId: {
    close: FAILED_CLOSE,
    schedules: [gate(1, { metrics: { waves: { 'W-01': ['S-1.01'], 'W-02': ['a story with spaces'] }, estimate: { agents: 2 } } })],
  },
  // ORCH-482: every fix step answers done and the measure fails three times; the
  // run's report step answers blocked naming the finding and its owner, so the real
  // checkpoint opens spec-gap.plan (tests/unit/test_fix_plan_owner.py stores these
  // records through the real store_step and asks the real checkpoint).
  capReportBlocked: {
    close: BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3)],
    steps: {
      'schedule-report-product-owner': (r) => ({
        ...r, status: 'blocked', head: '', gates: [],
        summary: 'the wave W-04 still has no hidden scenario after 2 fix rounds',
        blocked: { kind: 'spec_gap', reason: 'P-SCEN:uncovered (owner product-owner): the wave W-04 has no hidden scenario' },
      }),
    },
  },
  // fix-plan-owner-C2-2: the architect-stranded world (one schedule failing with
  // the flag rows' unmeasured finding, owner architect; the reporting step
  // answers blocked as asked, the stand-ins' default of the harness), dumped for
  // the replay test in tests/unit/test_fix_plan_owner.py. It is the world of the
  // architect-stranded case in plan_owner.test.mjs.
  capReportArchitectBlocked: {
    close: BLOCKED_CLOSE,
    schedules: [(() => {
      const g = psenGate(1)
      g.findings = [finding({ key: 'F-REQUIRE:unmeasured:x', owner: 'architect' })]
      g.failures = ['F-REQUIRE:unmeasured:x the flag row is unmeasured']
      return g
    })()],
  },
  // The product-owner world with the report step answering done: no blocked
  // record stands, and the real checkpoint answers the base's partial close.
  capReportDone: {
    close: BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3)],
    steps: {
      'schedule-report-product-owner': (r) => ({
        ...r, status: 'done', summary: 'the stored scenario covers the wave now',
      }),
    },
  },
  // The later cap of a done report (C2-1): the report step answers done at the
  // first cap, the fourth measure passes, the review fixes one finding, and the
  // fifth measure fails at the second cap. No blocked record stands, and the
  // real checkpoint closes the run partial with no decision. Dumped for the
  // replay test in tests/unit/test_fix_plan_owner.py.
  capReportDoneLaterCap: {
    close: BLOCKED_CLOSE,
    schedules: [psenGate(1), psenGate(2), psenGate(3), gate(4), psenGate(5)],
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })] },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:r1', resolution: 'fixed', commit: 'c1' } ] },
    steps: {
      'schedule-report-product-owner': (r) => ({
        ...r, status: 'done', summary: 'the stored scenario covers the wave now',
      }),
    },
  },
  // The cap-reported-once world of the schedule loop test (C2-3): the report
  // step answers done at the first cap, the fourth measure passes, the review
  // fixes one finding, and the fifth measure fails at the later cap. Dumped for
  // the replay test in tests/unit/test_fix_plan_owner.py, which compares the
  // real checkpoint's close with the stand-in partial close.
  capReportedOnce: {
    close: BLOCKED_CLOSE,
    schedules: [readyGate(1, 'harness'), readyGate(2, 'scaffold'), readyGate(3, 'harness'), gate(4), readyGate(5, 'harness'), gate(6)],
    findings: { 'review-adversary-l1-p1': [finding()] },
    steps: { 'schedule-report-story-writer': { status: 'done', summary: 'cured: S-0.03 written' } },
  },
  // j8: the review fixes a story; the plan is measured again on the new sha and items.
  reviewFixed: {
    schedules: [gate(1, { metrics: { waves: { 'W-01': ['S-1.01'] }, estimate: { stories: 1, waves: 1, agents: 4 } } }),
      gate(2, { metrics: { waves: { 'W-01': ['S-1.01'], 'W-02': ['S-1.02'] }, estimate: { stories: 2, waves: 2, agents: 9 } } })],
    findings: { 'review-adversary-l1-p1': [finding()] },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: finding().key, resolution: 'fixed', commit: 'c1' } ] },
  },
  // j9: the cap by hand: a finding open on every pass reaches arbitration, then one more pass.
  theCap: {
    close: BLOCKED_CLOSE,
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:c1' })],
      'review-adversary-l1-p2': [finding({ key: 'code:c1' })],
      'review-adversary-l1-p3': [finding({ key: 'code:c1' })],
    },
    resolutions: {
      'fix-story-writer-l1-p1': [ { key: 'code:c1', resolution: 'fixed', commit: 'c1' } ],
      'fix-story-writer-l1-p2': [ { key: 'code:c1', resolution: 'fixed', commit: 'c2' } ],
      'fix-story-writer-l1-p3': [ { key: 'code:c1', resolution: 'fixed', commit: 'c3' } ],
    },
  },
  disputed: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:d1' })] },
    claims: { 'review-adversary-l1-p2': [ { key: 'code:d1', outcome: 'not_resolved' } ] },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:d1', resolution: 'disputed', commit: 'c1', note: 'the history says otherwise' } ] },
    rulings: { 'arbitrate-l1': [ { key: 'code:d1', ruling: 'not_defect', reason: 'not a defect' } ] },
  },
  roundsUsedOne: { survey: (s) => ({ ...s, rounds_used: 1, waived: [] }) },
  roundsSpent: {
    survey: (s) => ({ ...s, rounds_used: 2 }),
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:c9' })] },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:c9', resolution: 'fixed', commit: 'c9' } ] },
  },
  // j10: the reviewer's rows of 5.1.
  blockedReviewer: {
    close: BLOCKED_CLOSE,
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot reach the stories', head: '', gates: [] }) },
  },
  deadReviewer: {
    close: FAILED_CLOSE,
    steps: { 'review-adversary-l1-p1': () => { throw new Error('the reviewer died') } },
  },
  foreignSha: {
    close: FAILED_CLOSE,
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'elsewhere' } }) },
  },
  coverageGap: {
    coverage: { 'review-adversary-l1-p1': [ { item: 'S-1.01', state: 'checked', note: 'ok' }, { item: 'S-1.02', state: 'skipped', note: 'not mine' } ] },
    findings: { 'review-adversary-l1-p2': [finding({ key: 'coverage:x', category: 'coverage', severity: 'low' })] },
    resolutions: { 'fix-story-writer-l1-p1': [], 'fix-story-writer-l1-p2': [ { key: 'coverage:x', resolution: 'fixed', commit: 'c2' } ] },
  },
  ungroundedFinding: {
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:g1', grounded: false, severity: 'critical' })] },
  },
  walledFinding: {
    // A walled finding reaches neither the story-writer's nor the architect's prompt (RW P3).
    close: BLOCKED_CLOSE,
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:w1' }), finding({ key: 'holdout:h1', category: 'holdout', location: { path: '.factory/holdout/evaluations/x' } })],
    },
    resolutions: {
      'fix-story-writer-l1-p1': [ { key: 'code:w1', resolution: 'fixed', commit: 'c1' } ],
      'fix-story-writer-l1-p2': [ { key: 'code:w1', resolution: 'fixed', commit: 'c2' } ],
      'fix-story-writer-l1-p3': [ { key: 'code:w1', resolution: 'fixed', commit: 'c3' } ],
    },
    claims: {
      'review-adversary-l1-p2': [ { key: 'holdout:h1', outcome: 'not_resolved' } ],
      'review-adversary-l1-p3': [ { key: 'holdout:h1', outcome: 'not_resolved' } ],
    },
  },
  // The wall test's scenario (the `walls` test of plan.test.mjs): one open blocking finding
  // drives a fix, and two walled ones ride beside it - one walled by category, one by location
  // under a `.factory/holdout/` tree, as walled() reads it - each with the marker in its title
  // and observed text. plan.js passes converge no holder, so no step may see the walled text;
  // the claims of pass 2 carry the held keys alone. Converges clean on pass 2.
  walledReview: {
    findings: {
      'review-adversary-l1-p1': [
        finding({ key: 'code:p1' }),
        finding({ key: 'holdout:hs7', title: WALLED_MARKER, observed: WALLED_MARKER, category: 'holdout', location: { path: '.factory/holdout/evaluations/x' } }),
        finding({ key: 'code:pathwall', title: WALLED_MARKER, observed: WALLED_MARKER, location: { path: '.factory/specs/../holdout/HS-7.md' } }),
      ],
    },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:p1', resolution: 'fixed', commit: 'c1' } ] },
  },
  fixerBlocked: {
    close: BLOCKED_CLOSE,
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:f1' })] },
    steps: { 'fix-story-writer-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'the spec gap: no contract names it', head: '', gates: [] }) },
  },
  reMeasureFails: {
    // The re-measure after the review's fix fails the gate with the rounds spent: blocked (M3).
    close: BLOCKED_CLOSE,
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:r1' })] },
    schedules: [gate(1), gate(2, { passed: false, failures: ['P-FORM: a story is a placeholder'] })],
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:r1', resolution: 'fixed', commit: 'c1' } ] },
  },
  // j11: the close's rows.
  closePartial: { close: CLOSED('partial') },
  closeNeedsHuman: { close: CLOSED('needs_human') },
  closeSilentAlways: {
    close: [
      { ok: false, error: 'nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: false, error: 'still nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
    ],
  },
  closeNotOnPath: {
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
    ],
  },
  throwingStep: {
    close: FAILED_CLOSE,
    steps: { outline: () => { throw new Error('the outline exploded') } },
  },
  // The outline's own stop word: a blocked outline ends the run blocked, not failed (WR-wf-plan-1).
  outlineBlocked: {
    close: BLOCKED_CLOSE,
    steps: { outline: (r) => ({ ...r, status: 'blocked', summary: 'the outline stopped', head: '', gates: [] }) },
  },
  // The outline's other stop word: a failed outline (the step died without throwing) ends the
  // run failed (WR-wf-plan-1).
  outlineFailed: {
    close: FAILED_CLOSE,
    steps: { outline: (r) => ({ ...r, status: 'failed', summary: 'the outline cannot read the spec', head: '', gates: [] }) },
  },
  // The schedule-fix step's stop word, both directions (WR-wf-plan-1).
  scheduleFixStopBlocked: {
    close: BLOCKED_CLOSE,
    schedules: [gate(1, { passed: false, failures: ['f1'] })],
    steps: { 'schedule-fix-1': (r) => ({ ...r, status: 'blocked', summary: 'the gate is not mine to fix', head: '', gates: [] }) },
  },
  scheduleFixStopFailed: {
    close: FAILED_CLOSE,
    schedules: [gate(1, { passed: false, failures: ['f1'] })],
    steps: { 'schedule-fix-1': (r) => ({ ...r, status: 'failed', summary: 'the amend exploded', head: '', gates: [] }) },
  },
  // The schedule relay not on the path: blocked with the prelude's M1 sentence (WR-wf-plan-2).
  scheduleNotOnPath: {
    close: BLOCKED_CLOSE,
    schedules: [gate(1, { ok: false, error: 'vsdd_not_on_path', passed: false })],
  },
  // The close silent once, answered by close-2 (WR-wf-plan-2).
  closeSilentOnce: {
    close: [
      { ok: false, error: 'nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } },
    ],
  },
  // The gate's 20 failures ride whole (j7 deep-equals the whole list: any cut fails), and the
  // 22 findings are cut to 20 (WR-wf-plan-2, WR-wf-plan-7). The relay's answer is schema-bound
  // to at most 20 failures (S_GATE's maxItems), so 20 is the whole list a schedule can carry.
  manyGateFindings: {
    schedules: [
      gate(1, {
        passed: false,
        failures: Array.from({ length: 20 }, (_x, i) => `P-FORM: failure ${i + 1}`),
        findings: Array.from({ length: 22 }, (_x, i) => finding({ key: `code:k${i + 1}` })),
      }),
      gate(2),
    ],
    resolutions: { 'schedule-fix-1': [ { key: 'code:k1', resolution: 'fixed', commit: 'c1' } ] },
  },
  // Twelve advisory findings are cut to ten in the fix prompt (WR-wf-plan-2).
  manyAdvisory: {
    findings: {
      'review-adversary-l1-p1': [
        finding({ key: 'code:b1' }),
        ...Array.from({ length: 12 }, (_x, i) => finding({ key: `code:a${i + 1}`, grounded: false, severity: 'low' })),
      ],
    },
    resolutions: { 'fix-story-writer-l1-p1': [ { key: 'code:b1', resolution: 'fixed', commit: 'c1' } ] },
  },
  // A finding the survey waived never blocks: converged on the first pass (WR-wf-plan-2).
  waivedFinding: {
    survey: (s) => ({ ...s, waived: ['code:v1'] }),
    findings: { 'review-adversary-l1-p1': [finding({ key: 'code:v1' })] },
    resolutions: { 'fix-story-writer-l1-p1': [] },
  },
  // j12: the outline asks for an experiment; the step starts again, the same step key at the
  // next attempt, with the finding in its brief.
  spikeServed: {
    steps: {
      outline: (r) => r.step.attempt === 1
        ? {
          ...r, status: 'needs_spike', summary: 'need an experiment',
          spike_request: { question: 'which layering?', why_blocking: 'undocumented relation', kind: 'experiment' },
          gates: [], head: '',
        }
        : r,
    },
  },
  spikeLimit: {
    close: BLOCKED_CLOSE,
    limits: { spikes_per_step: 0, spikes_per_run: 0 },
    steps: {
      outline: (r) => ({
        ...r, status: 'needs_spike', summary: 'need an experiment',
        spike_request: { question: 'which layering?', why_blocking: 'undocumented relation', kind: 'experiment' },
        gates: [], head: '',
      }),
    },
  },
  // j13: the agent budget spent in the write stage; the verdict's uncovered list cut.
  smallBudget: { close: BLOCKED_CLOSE, limits: { agents: 3 } },
  tinyVerdict: {
    // Sixty uncovered items, and the result still under 2,000 bytes: the verdict's
    // coverage_missing is cut to 20 entries (3.3).
    close: BLOCKED_CLOSE,
    schedules: [gate(1, {
      metrics: {
        waves: { 'W-01': Array.from({ length: 60 }, (_, i) => `S-${i + 1}`) },
        estimate: { stories: 60, waves: 1, agents: 100 },
      },
    })],
    coverage: {
      'review-adversary-l1-p1': [],
      'review-adversary-l1-p2': [],
      'review-adversary-l1-p3': [],
    },
  },
  // j14: the tier override on every step after the survey.
  tierOverride: {
    override: { model: 'opus', effort: 'low' },
    survey: (s) => ({ ...s, config: config({ tier_override: { model: 'opus', effort: 'low' } }) }),
  },
  // j15: no prompt names a flag; unknown survey keys change nothing; the notes reach the summary.
  noted: {
    survey: (s) => ({ ...s, config: config({ notes: ['mind the freeze'], unknown_key: 7 }) }),
  },
}

// The common run of the universal tests: the plan takes the free text as its guidance, so the
// documented text and the documented object give the same survey command (u12), and its survey
// takes the common answer (RW P1).
export const UNIVERSAL = { args: { guidance: 'prepare the plan' }, text: 'prepare the plan', survey: (s) => s }

// ---------------------------------------------------------------- the dump form

// dump <name>: run one scenario and print what the cross test (tests/cross/test_verdicts_rest__wf_plan.py)
// feeds to vsdd.state.verdicts.rebuild: the items the passing schedule named, beside the records.
const dump = async (name) => {
  const scenario = SCENARIOS[name]
  const run = await runPlan(scenario)
  const calls = (run.calls || [])
    .filter((c) => c.result && c.result.step)
    .map((c) => ({ agent_type: c.agentType, result: c.result }))
  // The measured items: the sorted distinct ids of the last passing schedule's metrics.waves.
  let items = []
  for (const call of (run.calls || [])) {
    const waves = call.result && call.result.metrics && call.result.metrics.waves
    if (call.result && call.result.passed && waves && typeof waves === 'object') {
      const ids = new Set()
      for (const key of Object.keys(waves)) for (const id of waves[key]) ids.add(id)
      items = [...ids].sort()
    }
  }
  process.stdout.write(`${JSON.stringify({
    subject: '',
    cap: 2,
    waived: scenario.survey ? (scenario.survey(survey()).waived || []) : [],
    items,
    calls,
    prompts: (run.calls || []).map((c) => c.prompt || ''),
    verdicts: run.result ? run.result.verdicts : [],
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const name = process.argv[2] === 'dump' ? process.argv[3] : null
  if (!name) {
    process.stderr.write('usage: node plan_scenario.mjs dump <scenario name>\n')
    process.exit(2)
  }
  await dump(name)
}
