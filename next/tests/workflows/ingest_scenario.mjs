// The ingest scenario harness: runs the shipped plugins/vsdd-factory/workflows/ingest.js with
// stubs, one scenario at a time, and holds every call to the plan's step table
// (SP/workflows/ingest.md, the step names). Node built-ins only; see ingest.test.mjs for the
// tests and the dump/replay/refs forms' consumers.
//
//   import { runIngest, SCENARIOS, contract } from './ingest_scenario.mjs'
//   const run = await runIngest({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt: survey ingest, gate ingest and checkpoint
// ingest, each from its scenario list. A step answers from its identity line, done with the data
// its schema requires; findings, resolutions, coverage answers and step overrides come from the
// scenario. No ingest step closes a gate: the coverage gate is the clerk's relay.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const INGEST_FILE = path.join(PLUGIN, 'workflows', 'ingest.js')
const ROSTER_FILE = path.join(ROOT, 'tests', 'lint', 'roster.toml')

// The universal profile (RW P1): the guidance is the free argument; the survey seed names the
// frame a project ingest carries, so a run under the universal stubs reaches past it. The head
// stays the common answer's: the universal step stubs echo their own heads, and the reviewed_sha
// check binds a run's reviews to the head the run's survey named.
export const UNIVERSAL = {
  args: { guidance: 'g' },
  text: 'g',
  free: 'guidance',
  survey: (s) => ({
    ...s,
    config: surveyConfig({
      frame: { mode: 'project', source: '/proj', inventory: [{ dir: 'src', files: 3, languages: ['py'] }] },
    }),
  }),
}

// ---------------------------------------------------------------- the shapes

// One module of the map, valid against the module-map data schema.
export const modRow = (extra = {}) => ({
  name: 'Core', language: 'python', paths: ['src/core/**'], files: 3, ...extra,
})

// A finding valid against schemas/finding.schema.json.
export const finding = (extra = {}) => ({
  key: 'code:m-core:x', title: 'A defect', severity: 'high', category: 'code', scope: 'unit',
  owner: 'codebase-analyzer', location: { path: 'src/core/stats.py', line_start: 1, line_end: 2 },
  spec_ref: '', repro: 'read it', observed: 'wrong', expected: 'right',
  ...extra,
})

// ---------------------------------------------------------------- the step table (the plan's 3.3)

// One row per step the script may dispatch. relays answer from their command; analysis rows name
// the stage whose OVERRIDE tier (builder) applies; review rows carry loop 1 and the pass; the
// validate and correct rows of a chain carry neither.
const stepRows = () => [
  { key: 'survey', re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { key: 'map', re: /^map(-retry1)?$/, agent: 'codebase-analyzer', method: 'ingest-broad', stage: 'map', builder: true, modulesData: true },
  { key: 'analyze', re: /^analyze-(m-[a-z0-9-]+|g-r\d+-c\d+)$/, agent: 'codebase-analyzer', method: 'ingest-deepen', stage: 'analyze', builder: true },
  { key: 'validate', re: /^review-(m-[a-z0-9-]+|g-r\d+-c\d+)-l1-p\d+$/, agent: 'adversary', method: 'review-extraction', reviewData: true, nopass: true },
  { key: 'correct', re: /^fix-(m-[a-z0-9-]+|g-r\d+-c\d+)-l1-p\d+$/, agent: 'codebase-analyzer', method: 'ingest-deepen', fixData: true, nopass: true },
  { key: 'coverage', re: /^coverage(-[23])?$/, agent: 'clerk', relay: true, gate: true },
  { key: 'synthesis', re: /^synthesis$/, agent: 'codebase-analyzer', method: 'ingest-synthesis' },
  { key: 'architecture', re: /^architecture$/, agent: 'architect', method: 'architecture' },
  { key: 'verification', re: /^verification$/, agent: 'architect', method: 'verification-assessment' },
  { key: 'contracts', re: /^contracts$/, agent: 'product-owner', method: 'recover-contracts' },
  { key: 'security', re: /^security$/, agent: 'security-reviewer', method: 'security-review', reviewData: true },
  { key: 'synthesize', re: /^synthesize$/, agent: 'product-owner', method: 'domain-spec' },
  { key: 'review', re: /^review-adversary-l1-p\d+$/, agent: 'adversary', method: 'review-specs', reviewData: true, loop: 1 },
  { key: 'fix', re: /^fix-([a-z-]+)-l1-p\d+$/, ownerCapture: true, fixData: true, loop: 1, fixer: true },
  { key: 'disposition', re: /^disposition$/, agent: 'codebase-analyzer', method: 'disposition' },
  { key: 'port-analysis', re: /^port-analysis$/, agent: 'codebase-analyzer', method: 'port-analysis' },
  { key: 'close', re: /^close(-2)?$/, agent: 'clerk', relay: true },
]

const rowFor = (name) => {
  for (const row of stepRows()) {
    const m = row.re.exec(name)
    if (m) {
      if (row.ownerCapture) return { ...row, agent: m[1], name }
      return { ...row, name }
    }
  }
  return null
}

// The relay's two background sentences, read from the shipped clerk agent file (RW P1: the fact
// has one home); a missing or reshaped file is a problem of the tie, not of this copy.
const clerkFile = (() => {
  try {
    return fs.readFileSync(path.join(PLUGIN, 'agents', 'clerk.md'), 'utf8')
  } catch {
    return ''
  }
})()
const clerkSentence = /^- (If the call is moved to the background and your task says the command is a job.*)$/m.exec(clerkFile)
export const BACKGROUND_SENTENCES = clerkSentence
  ? clerkSentence[1].trim()
  : 'the clerk agent file carries no background sentence'

// contract(run): every call the run made must match its row of the step table - agent, method,
// tier, files, data keys - and a clerk's prompt must carry the relay text. A call the step table
// does not know is a problem; so is a review row whose identity carries no loop 1 and pass, and a
// chain row whose identity carries either.
export function contract(run) {
  const { tiers, agents } = tierTable()
  const problems = []
  const calls = run.calls || []
  for (const call of calls) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    const row = rowFor(name)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
    const identity = /Return step = ({.*?}) unchanged\./.exec(call.prompt || '')?.[1]
    const id = identity ? JSON.parse(identity) : null
    if (row.relay) {
      if (!(call.prompt || '').includes(BACKGROUND_SENTENCES)) {
        problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      }
      continue
    }
    if (!method) problems.push(`${at}: the prompt names no method`)
    else if (row.method && method !== row.method) {
      problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
    }
    // Tier: the override's builder tier for the two analysis stages, else the roster's own.
    const want = row.builder ? tiers.builder : tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    if (!row.nopass && id && (id.loop !== (row.loop || undefined) || id.pass === undefined) && row.loop) {
      problems.push(`${at}: the review row's identity carries no loop 1 and pass`)
    }
    if (row.nopass && id && (id.loop !== undefined || id.pass !== undefined)) {
      problems.push(`${at}: a chain row's identity carries a loop or a pass`)
    }
    if (row.fixer && id && !rowFor(name.replace(/-p\d+$/, '-p1'))) {
      problems.push(`${at}: the fixer name is not of the row's shape`)
    }
    if (fs.existsSync(agentFile) && method) {
      const text = fs.readFileSync(agentFile, 'utf8')
      const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
      if (!section.includes(`\`${method}\``)) {
        problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
      }
    }
    if (method) {
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      else if (call.schema?.properties?.data?.required) {
        const resultSection = fs.readFileSync(methodFile, 'utf8').split('## Result', 2)[1] || ''
        for (const field of call.schema.properties.data.required) {
          if (!resultSection.includes(`\`${field}\``)) {
            problems.push(`${at}: methods/${method}.md does not name \`data.${field}\` in its Result`)
          }
        }
      }
    }
  }
  return problems
}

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

// ---------------------------------------------------------------- the stubs

const surveyAnswer = (sc) => ({
  ok: true, error: '', run_id: sc.runId || 'r1', workflow: 'ingest',
  subject: sc.ref || '', cycle: '_standing', scope: '',
  project_dir: '/proj', plugin_root: '/plugin', head: sc.head ?? 'h0',
  preconditions: [], done: sc.done || [], units: [],
  config: surveyConfig({
    ...(sc.config || {}),
    // The real survey's frame names a reference by its bare name (state/surveys/ingest.py
    // frame_config): source is the subject, never an absolute path.
    // A scenario's `frame: undefined` is the frame silent: the schema requires
    // the member, so the survey prints the empty object (ORCH-205).
    frame: ('frame' in sc ? sc.frame : { mode: sc.ref ? 'reference' : 'project', source: sc.ref || sc.src || '/proj', inventory: [] }) ?? {},
  }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: sc.rounds_used ?? 0,
  elsewhere: [], hand_commits: [], decisions: [], waived: sc.waived || [], next: { kind: 'workflow', command: 'vsdd-factory:ingest', args: {} },
})

// The relay answer builders. The sequences are made once per run and consumed in order; the last
// entry repeats, so one scenario may back a run that asks twice.
const gateAnswerOf = (sc) => {
  const list = sc.gates && sc.gates.length ? [...sc.gates]
    : [{ ok: true, error: '', gate: 'ingest', subject: 'ingest', passed: true, sha: 'h0', evidence: 'e',
         failures: [], metrics: { share: 1.0, threshold: 0.8, uncited: [], uncited_total: 0, baseline: { parts: {} } } }]
  return () => {
    const g = list.length > 1 ? list.shift() : list[0]
    return { ok: true, error: '', gate: 'ingest', subject: 'ingest', passed: false, sha: '', evidence: '', failures: [], metrics: undefined, ...g }
  }
}

const closeAnswerOf = (sc) => {
  const list = sc.close && sc.close.length ? [...sc.close] : []
  return (prompt) => {
    if (list.length) {
      const c = list.length > 1 ? list.shift() : list[0]
      return { ok: false, error: '', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' }, ...c }
    }
    // No canned word: the close answers by the --outcome the script sent, so a stop test reads
    // the script's own word, not the stub's. failed is failed; every other word leaves the
    // decision the close opens.
    const failed = /--outcome failed/.test(prompt || '')
    return {
      ok: true, error: '', status: failed ? 'failed' : 'needs_human', progress: true, decisions: [],
      next: failed ? { kind: '' } : { kind: 'human', command: 'vsdd decide', args: {} },
      sync: null, not_pushed: [], uncommitted: [],
    }
  }
}

const defaultStep = (sc) => {
  let surveyUsed = false
  const gateAnswer = gateAnswerOf(sc)
  const closeAnswer = closeAnswerOf(sc)
  const clerk = (prompt) => {
    const line = prompt.split('\n').pop()
    if (/survey ingest/.test(line)) {
      surveyUsed++
      const base = surveyAnswer(sc)
      return sc.survey ? sc.survey(base, surveyUsed) : base
    }
    if (/gate ingest/.test(line)) return gateAnswer()
    if (/checkpoint ingest/.test(line)) return closeAnswer(line)
    throw new Error(`the clerk was asked an unknown command: ${line}`)
  }
  const step = (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const over = (sc.steps || {})[identity.name]
    const base = {
      step: { ...identity }, status: 'done', summary: '', head: '', gates: [], artifacts: [], data: {},
    }
    // The data shape is the call's own schema: the module map, a review's findings and claims, or
    // a fix's resolutions. The commit a review accounts to is copied from the task's own line
    // (Copy into reviewed_sha: <sha>. / The commit reviewed: <sha>.), never guessed; reviews
    // resolve every claim the prompt carries, and the items to account for are marked checked
    // unless the scenario names the step's own coverage.
    const need = ((((opts || {}).schema || {}).properties || {}).data || {}).required || []
    const claimed = /Claims to verify from the last pass: (\[[\s\S]*?\])\./.exec(prompt)
    const items = /Account for each of: (.*?)\. Copy into/.exec(prompt)?.[1]
    const headAsked = /(?:Copy into reviewed_sha|The commit reviewed): (\S+)\./.exec(prompt)
    if (need.includes('modules')) {
      base.data = { modules: sc.mapModules ?? [modRow()] }
    } else if (need.includes('reviewed_sha')) {
      base.data = {
        // The commit a review accounts to is copied from the task's own line only: a task that
        // names no commit (the line broke, WR-wf-ingest-2) is answered with a value that is
        // never the head, so the script's own check fails the chain or the review.
        reviewed_sha: headAsked ? headAsked[1] : '',
        findings: (sc.findings && sc.findings[identity.name]) || [],
        claim_checks: (sc.claims && sc.claims[identity.name]) ||
          (claimed ? JSON.parse(claimed[1]).map((c) => ({ key: c.key, outcome: 'resolved' })) : []),
        coverage: (sc.coverage && sc.coverage[identity.name]) ??
          (items && items !== 'nothing' ? items.split(', ').map((item) => ({ item, state: 'checked', note: 'shown' })) : []),
      }
    } else if (need.includes('resolutions')) {
      base.data = { resolutions: (sc.resolutions && sc.resolutions[identity.name]) || [] }
    }
    if (over === undefined) return base
    return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
  }
  return { clerk, step }
}

// ---------------------------------------------------------------- the run

// Run the shipped ingest.js once. Everything is optional; the defaults give a project run whose
// map holds one module, whose coverage passes at the first measure, whose review converges on
// the first pass and whose close answers needs_human (the spec decision opens at the close).
// A scenario is never consumed by its run: sequences are copied, so one scenario backs many tests.
export async function runIngest(scenario = {}) {
  const sc = {
    ...scenario,
    gates: [...(scenario.gates || [])],
    close: [...(scenario.close || [])],
  }
  if (sc.replay && sc.head === undefined) {
    // A replayed run's steps echo the head of the survey answer the file carries.
    const survey = (sc.replay.answers || []).find((a) => (a.command || '').includes('survey'))
    sc.head = (survey && survey.result && survey.result.head) ?? 'h0'
  }
  const { clerk, step } = defaultStep(sc)
  const relayOf = sc.replay
    ? (prompt) => {
        const line = prompt.split('\n').pop()
        const answer = (sc.replay.answers || []).find((a) => !a.used && a.command && line.includes(a.command))
        if (answer) {
          answer.used = true
          return answer.result
        }
        const next = (sc.replay.answers || []).find((a) => !a.used)
        if (next) {
          next.used = true
          return next.result
        }
        return { ok: false, error: 'the replay answers ran out', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }
      }
    : null
  // Width tracking: every step stub parks on a timer slice before answering, so the highest
  // number of step calls in flight at once is observable. It is the proof of the batching of
  // the script's chain runners (at most WIDTH = 8 at a time).
  let inFlight = 0
  const widthMax = { n: 0 }
  const agents = {
    '*': async (prompt, opts) => {
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (!identity) return relayOf ? relayOf(prompt) : clerk(prompt)
      if (!sc.trackWidth) return step(prompt, opts)
      inFlight++
      widthMax.n = Math.max(widthMax.n, inFlight)
      try {
        await new Promise((resolve) => setImmediate(resolve))
        return await step(prompt, opts)
      } finally {
        inFlight--
      }
    },
  }
  const run = await runWorkflowFile(INGEST_FILE, {
    args: scenario.args ?? (scenario.ref
      ? { as: 'reference', source: scenario.ref, guidance: 'Bring the codebase in.' }
      : { guidance: 'Bring the codebase in.' }),
    agents,
    maxAgents: scenario.maxAgents || 600,
  })
  run.widthMax = widthMax.n
  run.problems = contract(run)
  return run
}

// ---------------------------------------------------------------- the scenarios

export const SCENARIOS = {
  // The clean project run: one module of the map, coverage passed at the first measure, the
  // review converged on the first pass, the close answers needs_human (decision spec).
  clean: {},
  // A close list is given only where the close's own behaviour is the subject (a word of its
  // own, silence, a lost tool): every stop scenario lets the close answer by the --outcome the
  // script sent, so a test reads the script's word and never a canned one.
  reference: { ref: 'libfoo', close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } }] },
  // The map gate (D4).
  mapEmpty: {
    steps: { map: (r) => ({ ...r, data: { modules: [] } }), 'map-retry1': (r) => ({ ...r, data: { modules: [] } }) },
  },
  mapThirtyOne: {
    steps: {
      map: (r) => ({ ...r, data: { modules: Array.from({ length: 31 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })) } }),
      'map-retry1': (r) => ({ ...r, data: { modules: Array.from({ length: 31 }, (_, i) => modRow({ name: `M${i}`, paths: [`p${i}/**`] })) } }),
    },
  },
  mapDuplicateSlug: {
    steps: {
      map: (r) => ({ ...r, data: { modules: [modRow({ name: 'Foo Bar' }), modRow({ name: 'foo-bar', paths: ['x/**'] })] } }),
      'map-retry1': (r) => ({ ...r, data: { modules: [modRow({ name: 'Foo Bar' }), modRow({ name: 'foo-bar', paths: ['x/**'] })] } }),
    },
  },
  mapNoName: {
    steps: { map: (r) => ({ ...r, data: { modules: [modRow({ name: 'Core Çalc' }), modRow({ name: '', paths: [] })] } }), 'map-retry1': (r) => ({ ...r, data: { modules: [modRow({ name: 'ÇÇ' }), modRow({ name: 'Core' })] } }) },
  },
  mapRetryThenDone: {
    steps: { map: (r) => ({ ...r, data: { modules: [] } }), 'map-retry1': (r) => r },
  },
  // Coverage rounds (D6): under the share twice, then passed; and the spent rounds.
  coverageTwoRounds: {
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(41), uncited_total: 41, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
      { passed: false, metrics: { share: 0.6, threshold: 0.8, uncited: uncitedOf(1), uncited_total: 1, baseline: { parts: {} } }, failures: ['the cited share is 0.6'] },
      { passed: true, metrics: { share: 1.0, threshold: 0.8, uncited: [], uncited_total: 0, baseline: { parts: {} } }, failures: [] },
    ],
  },
  coverageSpent: {
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(200), uncited_total: 300, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
      { passed: false, metrics: { share: 0.5, threshold: 0.8, uncited: uncitedOf(5), uncited_total: 5, baseline: { parts: {} } }, failures: ['the cited share is 0.5'] },
      { passed: false, metrics: { share: 0.5, threshold: 0.8, uncited: uncitedOf(5), uncited_total: 5, baseline: { parts: {} } }, failures: ['the cited share is 0.5'] },
    ],
  },
  coverageNothingUncited: {
    gates: [{ passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: [], uncited_total: 0, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] }],
  },
  gateNotUsable: {
    gates: [{ passed: false, metrics: {}, failures: [] }],
  },
  gateNotOk: {
    gates: [{ ok: false, error: 'the baseline job died' }],
  },
  // A gap chunk whose chain fails or stays contradicted stops the run (D6 with D5).
  gapChainFailed: {
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(41), uncited_total: 41, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
    ],
    steps: { 'analyze-g-r1-c1': (r) => ({ ...r, status: 'failed', summary: 'the analyzer fell over' }) },
  },
  gapChainContradicted: {
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(41), uncited_total: 41, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
    ],
    findings: {
      'review-g-r1-c1-l1-p1': [finding({ key: 'code:g1:x' })],
      'review-g-r1-c1-l1-p2': [finding({ key: 'code:g1:x' })],
      'review-g-r1-c1-l1-p3': [finding({ key: 'code:g1:x' })],
    },
    resolutions: {
      'fix-g-r1-c1-l1-p1': [{ key: 'code:g1:x', resolution: 'disputed', commit: '', note: 'as written' }],
      'fix-g-r1-c1-l1-p2': [{ key: 'code:g1:x', resolution: 'disputed', commit: '', note: 'as written' }],
      'fix-g-r1-c1-l1-p3': [{ key: 'code:g1:x', resolution: 'disputed', commit: '', note: 'as written' }],
    },
  },
  // The gap chain's review accounts for the files the analyze step wrote (its artifacts).
  gapArtifacts: {
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(2), uncited_total: 2, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
      { passed: true, metrics: { share: 1.0, threshold: 0.8, uncited: [], uncited_total: 0, baseline: { parts: {} } }, failures: [] },
    ],
    steps: {
      'analyze-g-r1-c1': (r) => ({ ...r, artifacts: ['.factory/analysis/codebase/module-core.md', '.factory/analysis/codebase/module-edge.md'] }),
    },
  },
  // The review loop (D8) and its routing.
  reviewFixThenClean: {
    findings: { 'review-adversary-l1-p1': [finding({ owner: 'architect' })] },
  },
  reviewAtCap: {
    findings: {
      'review-adversary-l1-p1': [finding({ key: 'code:k1' })],
      'review-adversary-l1-p2': [finding({ key: 'code:k1' })],
    },
    resolutions: {
      'fix-codebase-analyzer-l1-p1': [{ key: 'code:k1', resolution: 'disputed', commit: 'c1', note: 'checked' }],
      'fix-codebase-analyzer-l1-p2': [{ key: 'code:k1', resolution: 'disputed', commit: 'c1', note: 'checked' }],
    },
  },
  reviewBlockedFixer: {
    findings: { 'review-adversary-l1-p1': [finding()] },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'no compiler', data: { resolutions: [] } }) },
  },
  // A fixer that fails outright fails the run (WR-wf-ingest-C2-1); a blocked one blocks it.
  reviewFailedFixer: {
    findings: { 'review-adversary-l1-p1': [finding()] },
    steps: { 'fix-codebase-analyzer-l1-p1': (r) => ({ ...r, status: 'failed', summary: 'the fixer fell over', data: { resolutions: [] } }) },
  },
  reviewBlockedReviewer: {
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the tree' }) },
  },
  reviewFailedReviewer: {
    steps: { 'review-adversary-l1-p1': (r) => ({ ...r, status: 'failed', summary: 'the reviewer fell over' }) },
  },
  reviewForeignSha: {
    head: 'h0',
    // The reviewer's own summary is non-empty on purpose (WR-wf-ingest-12): the stop the run
    // ends with must name the foreign commit, never speak the step's free words.
    steps: {
      'review-adversary-l1-p1': (r) => ({
        ...r, summary: 'Reviewed the recovered specs; two findings hold.',
        data: { ...r.data, reviewed_sha: 'elsewhere' },
      }),
    },
  },
  // The chain loop (D5): the extraction review open after three passes stops the run.
  chainContradicted: {
    findings: {
      'review-m-core-l1-p1': [finding()],
      'review-m-core-l1-p2': [finding()],
      'review-m-core-l1-p3': [finding()],
    },
    resolutions: {
      'fix-m-core-l1-p1': [{ key: 'code:m-core:x', resolution: 'disputed', commit: '', note: 'as written' }],
      'fix-m-core-l1-p2': [{ key: 'code:m-core:x', resolution: 'disputed', commit: '', note: 'as written' }],
      'fix-m-core-l1-p3': [{ key: 'code:m-core:x', resolution: 'disputed', commit: '', note: 'as written' }],
    },
  },
  chainAnalyzeFailed: {
    steps: { 'analyze-m-core': (r) => ({ ...r, status: 'failed', summary: 'the analyzer fell over' }) },
  },
  chainReviewerBlocked: {
    steps: { 'review-m-core-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the tree' }) },
  },
  chainForeignSha: {
    head: 'h0',
    // The reviewer's own summary is non-empty on purpose (WR-wf-ingest-12): the stop the run
    // ends with must name the foreign commit, never speak the step's free words.
    steps: {
      'review-m-core-l1-p1': (r) => ({
        ...r, summary: 'Reviewed the analysis; two claims hold.',
        data: { ...r.data, reviewed_sha: 'elsewhere' },
      }),
    },
  },
  // A chain whose analysis step throws: the run stops failed and the sibling chains still run
  // (WR-wf-ingest-C1-2).
  chainThrowing: {
    steps: { 'analyze-m-core': () => { throw new Error('exploded') } },
  },
  // Resume rows (5.2): killed inside the synthesis batch, after the synthesize step.
  resumedMidSynthesize: {
    done: ['map', 'analyze-m-core', 'coverage', 'synthesis', 'architecture'],
  },
  // A resume past the gap rounds whose gate no longer passes stops with the share (WR-wf-ingest-9).
  resumedPastGapRounds: {
    done: ['map', 'analyze-m-core', 'coverage', 'synthesis', 'architecture'],
    gates: [
      { passed: false, metrics: { share: 0.4, threshold: 0.8, uncited: uncitedOf(41), uncited_total: 41, baseline: { parts: {} } }, failures: ['the cited share is 0.4'] },
    ],
  },
  // Walls (RW P1's plants): a walled finding in a chain and in the review, beside one plain
  // finding whose fixer runs and disputes it. Each loop is clean on pass 2, so the claims travel.
  // The fixer's and the audit's own summaries carry the marker too: no prompt of another step
  // may echo them.
  walled: {
    findings: {
      'review-m-core-l1-p1': walledPlants().concat([finding({ key: 'code:m-core:plain', owner: 'codebase-analyzer' })]),
      'review-adversary-l1-p1': walledPlants(),
    },
    resolutions: {
      'fix-m-core-l1-p1': [{ key: 'code:m-core:plain', resolution: 'disputed', commit: '', note: 'the fixer note marker HS-007-note-marker' }],
    },
    steps: {
      'fix-m-core-l1-p1': (r) => ({ ...r, summary: 'done, see HS-007-walled-scenario-text-marker' }),
      security: (r) => ({ ...r, summary: 'the audit is written, see HS-007-walled-scenario-text-marker' }),
    },
  },
  // Ends and errors.
  closeSilent: {
    close: [
      { ok: false, error: 'printed nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: 'done' } },
    ],
  },
  closeSilentTwice: {
    close: [
      { ok: false, error: 'printed nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: false, error: 'still nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
    ],
  },
  closeNotOnPath: {
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
    ],
  },
  surveySilent: {
    // The clerk's dictated answer for a call that printed no JSON: ok false, workflow empty.
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '' }),
  },
  surveyRefused: { survey: (s) => ({ ...s, ok: false, error: 'unmet: reference_present', run_id: '' }) },
  surveyUnmet: {
    survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'reference_present', met: false, detail: '.reference/libfoo is not there' }] }),
  },
  surveyNotOnPath: {
    survey: (s, n) => (n === 1 ? { ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' } : s),
  },
  surveyOpenedRun: {
    survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run' }),
  },
  surveyForeignFrame: {
    frame: { mode: 'reference', source: '/elsewhere', inventory: 'not-an-array' },
  },
  frameAbsent: {
    frame: {},
  },
  // A project survey that names no project directory, its frame silent too: no codebase root
  // (WR-wf-ingest-C1-4; the guard is the project run's alone).
  projectDirEmpty: {
    survey: (s) => ({ ...s, project_dir: '' }),
    frame: undefined,
  },
  inventoryShaped: {
    frame: { mode: 'project', source: '/proj', inventory: 'not-an-array' },
  },
  badTierOverride: {
    // A survey config whose tier_override is not usable: the schema's oneOf admits null and the
    // typed object, so the value the guard can still catch is one the answer does not carry. The
    // key arrives undefined, and the harness's validator leaves an undefined value unjudged.
    config: { tier_override: undefined },
  },
  unknownLimit: {
    limits: { bogus_limit: 7 },
  },
  throwingStep: {
    steps: { map: () => { throw new Error('exploded') } },
  },
  agentBudget: {
    limits: { agents: 5 },
  },
}

function uncitedOf(n) {
  return Array.from({ length: n }, (_, i) => `src/file${i}.py`)
}

// The two plants of RW P1's u10, adapted to the plan: one of category holdout, one located under
// a .factory/holdout tree, the marker in the title and observed of both.
function walledPlants() {
  const MARK = 'HS-007-walled-scenario-text-marker'
  return [
    {
      key: 'holdout:m-core:clause', title: MARK, severity: 'high', category: 'holdout', scope: 'unit',
      owner: 'codebase-analyzer', location: { path: '' }, spec_ref: '', repro: 'HS-007', observed: MARK, expected: 'fine',
    },
    {
      key: 'code:m-core:walled-path', title: MARK, severity: 'high', category: 'code', scope: 'unit',
      owner: 'codebase-analyzer', location: { path: '.factory/specs/../holdout/HS-007.md' },
      spec_ref: '', repro: 'HS-007', observed: MARK, expected: 'fine',
    },
  ]
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the table form

// table: print the step table as JSON, one row per step the script may dispatch: {key, step,
// agent, method, data}. This module is the one home of the table (WR-wf-ingest-14); the lint and
// the seam tests read it from here instead of keeping a second copy of the rows. data is the
// kind of the data schema the row's step is given ('' when none).
const table = async () => {
  const rows = stepRows().map((row) => ({
    key: row.key,
    step: row.re.source,
    agent: row.ownerCapture ? '' : row.agent,
    method: row.fixer ? 'FIXERS' : (row.method || ''),
    data: row.modulesData ? 'modules' : row.reviewData ? 'review' : row.fixData ? 'fix' : '',
  }))
  process.stdout.write(`${JSON.stringify(rows)}\n`)
}

// ---------------------------------------------------------------- the dump form

// dump <name>: run one scenario and print what a pytest consumer feeds to the tool's stores.
const dump = async (name) => {
  const run = await runIngest(SCENARIOS[name] || {})
  const calls = (run.calls || [])
    .filter((c) => c.result && c.result.step)
    .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))
  process.stdout.write(`${JSON.stringify({
    subject: run.result ? run.result.subject : '',
    calls,
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// replay <file>: run once with every relay answer read from the JSON file, in order. The file
// holds {"answers": [{"command": "survey ingest", "result": {...}}, ...]}; an answer whose
// command is a substring of the relay's last line is consumed for that relay. An "args" object
// beside the answers is the run's argument object (a reference replay passes as and source).
const replay = async (file) => {
  const parsed = JSON.parse(fs.readFileSync(file, 'utf8'))
  const answers = parsed.answers || []
  const seeded = { replay: { answers } }
  if (parsed.args) seeded.args = parsed.args
  const run = await runIngest(seeded)
  const calls = (run.calls || [])
    .filter((c) => c.result && c.result.step)
    .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))
  process.stdout.write(`${JSON.stringify({
    subject: run.result ? run.result.subject : '',
    calls,
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// refs: the name rule of D1 over names on standard input, one verdict per line: 1 taken, 0
// refused. The rule is the shipped script's own: the character class is read out of ingest.js,
// and the climbing guard the script pairs with it must be there.
const refs = async () => {
  const source = fs.readFileSync(INGEST_FILE, 'utf8')
  const rx = /const REF_RE = \/(.+?)\/([a-z]*)\/?/.exec(source)
  const guard = source.includes(`!String(name).includes('..')`)
  if (!rx || !guard) {
    process.stderr.write('the ingest script names no readable REF_RE and climbing guard\n')
    process.exit(2)
  }
  const rule = new RegExp(rx[1], rx[2])
  const ok = (name) => Boolean(name) && rule.test(name) && !name.includes('..')
  const text = fs.readFileSync(0, 'utf8')
  const lines = text.split('\n')
  if (lines.length && lines[lines.length - 1] === '') lines.pop() // the trailing newline
  const out = lines.map((line) => (ok(line) ? '1' : '0'))
  process.stdout.write(`${out.join('\n')}${out.length ? '\n' : ''}`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const form = process.argv[2]
  if (form === 'dump') await dump(process.argv[3])
  else if (form === 'replay') await replay(process.argv[3])
  else if (form === 'refs') await refs()
  else if (form === 'table') await table()
  else {
    process.stderr.write('usage: node ingest_scenario.mjs dump <scenario> | replay <file> | refs < names | table\n')
    process.exit(2)
  }
}
