// The discover scenario harness: runs the shipped plugins/vsdd-factory/workflows/discover.js
// with stubs, one scenario at a time, and holds every call to the plan's step table
// (widen/wave-3/wf-spike-discover.md 3.2). Node built-ins only; see discover.test.mjs for the
// tests and the dump/replay forms' consumers.
//
//   import { runDiscover, SCENARIOS, contract } from './discover_scenario.mjs'
//   const run = await runDiscover({ ...SCENARIOS.scan })

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const DISCOVER_FILE = path.join(PLUGIN, 'workflows', 'discover.js')

// The universal profile (RW P1): the subject is the free argument; the default run is a scan.
export const UNIVERSAL = {
  args: {},
  text: '',
  free: 'subject',
}

// ---------------------------------------------------------------- the step table

const stepRows = () => [
  { key: 'survey', re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { key: 'collect', re: /^collect$/, agent: 'clerk', relay: true },
  { key: 'register', re: /^register$/, agent: 'clerk', relay: true },
  { key: 'close', re: /^close(-2)?$/, agent: 'clerk', relay: true },
  { key: 'research-lane', re: /^research-(market|competitors|feedback|usage)$/, agent: 'researcher', lane: true },
  { key: 'synthesize', re: /^synthesize$/, agent: 'researcher', method: 'discovery', candidatesData: true },
  { key: 'research', re: /^research$/, agent: 'researcher', method: 'market-intel' },
  { key: 'score', re: /^score-(product-owner|architect|adversary)$/, scoresData: true },
  { key: 'brief', re: /^brief-ID-\d+$/, agent: 'researcher', method: 'discovery' },
  { key: 'runner', re: /^spike( (open|close))? /, agent: 'spike-runner', runner: true, method: 'spike' },
]


const METHOD_BY_LANE = (name) => (name === 'research-market' || name === 'research-competitors' ? 'market-intel' : 'discovery')

const rowFor = (call) => {
  const label = call && call.label ? call.label : ''
  const prompt = call && call.prompt ? call.prompt : ''
  if (/^spike( (open|close))? /.test(label)) return { key: 'runner', agent: 'spike-runner', runner: true, method: 'spike' }
  for (const row of stepRows()) {
    const name = /^([^·]*) · ([A-Za-z0-9-]+)/.exec(label)?.[2] || ''
    if (row.key === 'score') {
      const m = row.re.exec(name)
      if (m) return { ...row, name, agent: m[1], method: 'score-ideas' }
      continue
    }
    if (row.key === 'synthesize' && name === 'synthesize') {
      // The assess synthesis runs market-intel; the scan's runs discovery (3.2). The assess
      // prompt carries the assessment line the script gives only there.
      const method = /Write the assessment: go, caution or stop/.test(prompt) ? 'market-intel' : 'discovery'
      return { ...row, name, method }
    }
    if (row.re.test(name)) {
      if (row.lane) return { ...row, name, method: METHOD_BY_LANE(name) }
      return { ...row, name }
    }
  }
  return null
}

// The relay's two background sentences, read from the shipped clerk agent file (RW P1).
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

export function contract(run) {
  const { tiers, agents } = tierTable()
  const problems = []
  for (const call of run.calls || []) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const row = rowFor(call)
    if (!row) {
      problems.push(`${at}: label "${call.label}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    if (row.relay) {
      if (!(call.prompt || '').includes(BACKGROUND_SENTENCES)) {
        problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      }
      continue
    }
    const method = /^Method: (\S+)\./m.exec(call.prompt || '')?.[1]
    if (!method) problems.push(`${at}: the prompt names no method`)
    else if (row.method && method !== row.method) problems.push(`${at}: step "${row.name}" runs ${method}, not the row's ${row.method}`)
    const want = tiers[agents[agent]]
    if (want && (call.model !== want.model || call.effort !== want.effort)) {
      problems.push(`${at}: ${call.model}/${call.effort} is not the tier ${want.model}/${want.effort}`)
    }
    if (fs.existsSync(agentFile) && method) {
      const text = fs.readFileSync(agentFile, 'utf8')
      const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
      if (!section.includes(`\`${method}\``)) {
        problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
      }
    }
  }
  return problems
}

const tierTable = () => {
  const text = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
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
  ok: true, error: '', run_id: sc.runId || 'r1', workflow: 'discover',
  subject: sc.subject ?? '', cycle: '_standing', scope: '',
  project_dir: '/proj', plugin_root: '/plugin', head: 'h0',
  preconditions: [], done: sc.done || [], units: [],
  config: surveyConfig({
    ...(sc.config || {}),
    frame: ('frame' in sc ? sc.frame : { sources: [], ideas_dir: '.factory/ideas' }) ?? {},
  }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: 0,
  decisions: [], waived: [], next: sc.surveyNext || { kind: 'workflow', command: 'vsdd-factory:discover', args: {} },
})

const collectAnswer = (sc) => {
  if (sc.collect) return sc.collect
  const sources = (sc.sources || []).map((s, i) => ({
    name: s.name, ok: s.ok !== false, code: s.code || (s.ok === false ? 'exit_1' : ''),
    path: s.path || `/proj/.factory/research/inputs/${s.name}/2026-12-01.txt`, bytes: 40 + i,
  }))
  const allOk = sources.every((s) => s.ok)
  return {
    ok: allOk, state: sc.collectState || (allOk ? 'collected' : 'failed'),
    files: sources.filter((s) => s.ok).map((s) => s.path), sources, error: '',
  }
}

// The register reply, parsed from the command itself: one --idea-uri is one candidate, best
// score first; the tool answers one row a candidate, in candidate order.
const registerReply = (sc, line) => {
  const uris = [...line.matchAll(/--idea-uri (\S+)/g)].map((m) => decodeURIComponent(m[1]))
  const outcomes = sc.registerOutcomes || {}
  const rows = uris.map((text, i) => {
    const candidate = JSON.parse(text)
    const id = `ID-${String(i + 1).padStart(3, '0')}`
    const outcome = outcomes[candidate.title] || 'registered'
    const status = outcome === 'registered' || outcome === 'duplicate' ? 'proposed' : outcome === 'cooldown' ? 'rejected' : 'proposed'
    return { title: candidate.title, id, status, outcome, path: `/proj/.factory/ideas/${id}.md` }
  })
  return {
    ok: true, code: '', ideas: rows,
    registered: rows.filter((r) => r.outcome === 'registered').length,
    duplicates: rows.filter((r) => r.outcome === 'duplicate').length,
    cooldown: rows.filter((r) => r.outcome === 'cooldown').length,
    problems: [], error: '',
  }
}

const closeAnswerOf = (sc) => {
  const list = sc.close && sc.close.length ? [...sc.close] : []
  return (prompt) => {
    if (list.length) {
      const c = list.length > 1 ? list.shift() : list[0]
      if (c === null || c === undefined) return c // a clerk that answers nothing at all
      if (c.throws) throw new Error(String(c.throws)) // the platform dropped the close's own call
      return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...c }
    }
    const failed = /--outcome failed/.test(prompt || '')
    return {
      ok: true, error: '', status: failed ? 'failed' : 'needs_human', progress: !failed,
      decisions: [], next: failed ? { kind: '' } : { kind: 'human', command: 'vsdd decide', args: {} },
    }
  }
}

const defaultStubs = (sc) => {
  let surveyUsed = 0
  let spikeAsked = 0
  const closeAnswer = closeAnswerOf(sc)
  const clerk = (prompt) => {
    const line = prompt.split('\n').pop()
    if (/survey discover/.test(line)) {
      surveyUsed++
      const base = surveyAnswer(sc)
      return sc.survey ? sc.survey(base, surveyUsed) : base
    }
    if (/discover collect/.test(line)) return collectAnswer(sc)
    if (/idea register/.test(line)) return sc.register || registerReply(sc, line)
    if (/checkpoint discover/.test(line)) return closeAnswer(line)
    throw new Error(`the clerk was asked an unknown command: ${line}`)
  }
  const stepStub = (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const over = (sc.steps || {})[identity.name]
    const base = {
      step: { ...identity }, status: 'done', summary: 'Sources: 2. Tools: none.', head: '', gates: [], artifacts: [], data: {},
    }
    const need = ((((opts || {}).schema || {}).properties || {}).data || {}).required || []
    if (need.includes('candidates')) base.data = { candidates: sc.candidates ?? [{ title: 'Idea one', summary: 's' }] }
    if (need.includes('scores')) {
      const keys = (sc.candidates ?? [{ title: 'Idea one', summary: 's' }]).map((c, i) => 'C' + (i + 1))
      const dims = { 'product-owner': ['value', 'alignment', 'urgency'], 'architect': ['feasibility', 'effort'], 'adversary': ['novelty', 'challenge'] }[identity.name.replace('score-', '')] || []
      const value = (sc.scoreValues || {})[identity.name] ?? 7
      base.data = { scores: keys.flatMap((k) => dims.map((d) => ({ idea: k, dimension: d, evidence: 'e', value: (sc.scoreOverrides || {})[k]?.[identity.name] ?? value }))) }
    }
    if (sc.needsSpike && !spikeAsked) {
      spikeAsked++
      base.status = 'needs_spike'
      base.spike_request = { question: 'why does the lane stall?', why_blocking: 'the step cannot go on', kind: 'experiment' }
    }
    if (sc.rawScores && /^score-/.test(identity.name)) {
      // The one way past the harness's validator (WR-wf-spike-discover-C2-2), in the unit's own
      // scenario file: the score step's data schema is relaxed for this one call, after the
      // answer is built against the real schema, so an out-of-range value reaches the script's
      // scoring loop whatever the platform's schema check enforces.
      opts.schema = { ...opts.schema, properties: { ...opts.schema.properties, data: { type: 'object', properties: {} } } }
    }
    if (over === undefined) return base
    return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
  }
  return { clerk, stepStub }
}

// ---------------------------------------------------------------- the run

// Run the shipped discover.js once. The defaults give a scan whose collect answers two stored
// sources, whose lanes run, whose synthesis proposes one candidate scored 7 everywhere, whose
// register registers it, whose brief runs, and whose close answers needs_human.
export async function runDiscover(scenario = {}) {
  const sc = { ...scenario, close: [...(scenario.close || [])] }
  const { clerk, stepStub } = defaultStubs(sc)
  const run = await runWorkflowFile(DISCOVER_FILE, {
    args: scenario.args ?? {},
    agents: {
      '*': (prompt, opts) => {
        if (/Return step = /.test(prompt)) return stepStub(prompt, opts)
        if (/^Method: spike\./.test(prompt)) {
          return { ledger_id: 'SP-001', question: '', verdict: 'confirmed', answer: 'it holds', method: 'read', evidence: ['e'], confidence: 0.9, cached: false }
        }
        return clerk(prompt)
      },
    },
    maxAgents: scenario.maxAgents || 120,
  })
  run.problems = contract(run)
  return run
}

export const DEFAULT_CANDIDATE = { title: 'Idea one', summary: 's' }

// Twelve ids the script's own safe shape refuses (a climb, and far past any usable length):
// the register answers one row a candidate, every id unusable, so the run's 'Left out' note
// holds twelve items and runs past 600 characters (the ruling on ORCH-1144, 2026-12-07). The
// note's whole text is what the long-note tests measure the cut against.
export const longUnusableIds = Array.from({ length: 12 }, (_, i) =>
  '../far-too-long-an-idea-row-to-ever-be-usable-number-' + i + '-padded-with-words-of-household-furniture')
export const longNoteText = 'Left out: ' +
  longUnusableIds.map((id) => 'an idea whose id is not usable: ' + id).join('; ') + '.'
const longUnusableRegister = {
  ok: true, code: '',
  ideas: longUnusableIds.map((id, i) => ({ title: 'Idea ' + i, id, status: 'proposed', outcome: 'registered', path: '' })),
  registered: 12, duplicates: 0, cooldown: 0, problems: [], error: '',
}

export const SCENARIOS = {
  scan: {},
  assessIdea: { args: { mode: 'assess', subject: 'ID-007' }, candidates: undefined, frame: { sources: [], ideas_dir: '.factory/ideas' } },
  assessText: { args: { mode: 'assess', subject: 'should we build a scheduler' }, candidates: undefined },
  assessBrief: { args: { subject: 'brief.md' }, candidates: undefined },
  lanes: {
    sources: [
      { name: 'usage-posthog' }, { name: 'usagex' }, { name: 'market.csv' }, { name: 'dead-source', ok: false },
    ],
  },
  noSources: { collectState: 'nothing_configured' },
  collectFailed: { collect: { ok: false, state: 'failed', files: [], sources: [], error: '1 of 2 sources failed (dead: exit_1)' } },
  collectBroken: { collect: { ok: false, state: '', files: [], sources: [], error: 'the collector printed nothing' } },
  briefs: { registerOutcomes: { 'Idea one': 'duplicate' } },
  cooldown: { registerOutcomes: { 'Idea one': 'cooldown' } },
  registerNotOk: { register: { ok: false, code: 'busy', ideas: [], registered: 0, duplicates: 0, cooldown: 0, problems: [], error: 'the registry is locked' } },
  registerShort: {
    candidates: [{ title: 'A', summary: 's' }, { title: 'B', summary: 't' }],
    register: { ok: true, code: '', ideas: [{ title: 'A', id: 'ID-001', status: 'proposed', outcome: 'registered', path: '/p/ID-001.md' }], registered: 1, duplicates: 0, cooldown: 0, problems: [], error: '' },
  },
  registerBadId: {
    register: { ok: true, code: '', ideas: [{ title: 'A', id: '../escape', status: 'proposed', outcome: 'registered', path: '' }], registered: 1, duplicates: 0, cooldown: 0, problems: [], error: '' },
  },
  noCandidates: { candidates: [] },
  untitledCandidate: { candidates: [{ summary: 'no title here' }] },
  // D9 by hand: the architect answered one dimension only; the idea is scored incompletely.
  scorePartial: { steps: { 'score-architect': (r) => ({ ...r, data: { scores: [{ idea: 'C1', dimension: 'feasibility', evidence: 'e', value: 7 }] } }) } },
  needsSpike: { needsSpike: true },
  doneThroughRegister: { done: ['research-market', 'research-competitors'] },
  assessDone: { args: { mode: 'assess', subject: 'ID-007' }, done: ['research', 'synthesize'], candidates: undefined },
  surveySilent: { survey: (s) => ({ ...s, ok: false, error: 'printed nothing', run_id: '', workflow: '' }) },
  surveyNotOnPath: { survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' }) },
  // A tier_override the harness's validator lets through but the guard refuses: the key
  // arrives undefined (the schema's oneOf admits null and the typed object, so the value
  // the guard can still catch is one the answer does not carry).
  badTierOverride: { config: { tier_override: undefined } },
  unknownLimit: { limits: { bogus_limit: 7 } },
  usageScanWithSubject: { args: { mode: 'scan', subject: 'ID-007' } },
  usageAssessWithoutSubject: { args: { mode: 'assess' } },
  usageBadMode: { args: { mode: 'rank', subject: 'ID-007' } },
  // The close silent twice: no ok, no status and no error either time.
  closeSilentTwice: { close: [{}, {}] },
  // A clerk that answers nothing at all, twice: the relay's own lost answer comes back.
  closeLostNull: { close: [null, null] },
  // The close answers vsdd_not_on_path: the remedy whole, the run failed.
  closeNotOnPathDiscover: { close: [{ ok: false, error: 'vsdd_not_on_path', status: '' }] },
  // The measured pair of the review round (WR-wf-spike-discover-5): a refusal with a real
  // error and no status, then ok with a status. The refusal is an answer: asked once, its
  // reason kept, the run failed (the pair's status never rides).
  closeRefused: { close: [
    { ok: false, error: 'the brief .factory/specs/product/brief.md is not readable: missing', status: '' },
    { ok: true, error: '', status: 'partial' },
  ] },
  // The same refusal twice: still one close, the reason said, the status failed.
  closeRefusedTwice: { close: [
    { ok: false, error: 'the assessment opens no cycle: the brief is missing', status: '' },
  ] },
  // The review round's other measurement: an assessment with no brief closes with a status
  // and a refusal — the status is taken, the reason rides after the summary.
  closeRefusedPartial: { close: [
    { ok: false, error: 'no brief stands for ID-007', status: 'partial', progress: false, decisions: [], next: { kind: '' } },
  ] },
  // The reviewer's wide case (WR-wf-spike-discover-C2-1): market.csv plus twenty failed
  // sources push the scan summary past 450 characters before its 'Left out' note, and a
  // refusing close then cuts the summary inside the note; the reason must still ride whole.
  closeFitLeftOut: {
    sources: [{ name: 'market.csv' }].concat(
      Array.from({ length: 20 }, (_, i) => ({ name: 'a-failed-source-number-' + (i + 1), ok: false })),
    ),
    candidates: [{ title: 'Live one', summary: 's' }, { title: 'Cut one', summary: 's' }],
    rawScores: true,
    scoreOverrides: { C2: { 'score-architect': 0 } },
  },
  // A run that ends before any 'Left out' note was due — a blank-title candidate named (the
  // schema takes a blank string; the script leaves it out), a scorer dropped — leaves the note
  // uncomposed, and the close composes it itself, marker and all. The dropped scorer's own
  // summary holds the note's words ('Left out the evidence'), which must not read as the run's
  // note (co-final-product-167-C1-1).
  noteNeverComposed: {
    candidates: [{ title: ' ', summary: 'blank' }, { title: 'Sound one', summary: 's' }],
    steps: { 'score-architect': (r) => ({ ...r, status: 'failed', summary: 'Left out the evidence' }) },
  },
  // The close's own call dropped after the note was composed (co-final-product-167-C2-1): the
  // scan composes its 'Left out' note for the blank-title candidate, the first close throws
  // inside end(), and the script's catch closes again with its own sentence as the summary.
  closeThrowsAfterNote: {
    candidates: [{ title: ' ', summary: 'blank' }, { title: 'Sound one', summary: 's' }],
    close: [{ throws: 'the platform dropped the close' }, { ok: true, error: '', status: 'failed' }],
  },
  // A 'Left out' note itself longer than the result's 600 characters (the ruling on ORCH-1144
  // of 2026-12-07): twelve candidates whose ids the script's safe shape refuses, so the run's
  // note of unusable ids runs past 600 characters. longNoteAtScan composes it at the scan's
  // summary; longNoteOwedAtClose drops the close's own call after it, the script's catch
  // closes again with its own sentence as the summary, and the note is owed at end().
  longNoteAtScan: {
    candidates: longUnusableIds.map((_, i) => ({ title: 'Idea ' + i, summary: 's' })),
    register: longUnusableRegister,
  },
  longNoteOwedAtClose: {
    candidates: longUnusableIds.map((_, i) => ({ title: 'Idea ' + i, summary: 's' })),
    register: longUnusableRegister,
    close: [{ throws: 'the platform dropped the close' }, { ok: true, error: '', status: 'failed' }],
  },
  // The survey refused and opened nothing (R2): one clerk call, its next passed on.
  surveyRefused: { survey: (s) => ({ ...s, ok: false, error: 'the subject is over the cap', run_id: '' }), surveyNext: { kind: 'human', command: 'vsdd decide', args: {} } },
  // 5.1: no frame, or an idea subject with no ideas_dir.
  frameAbsent: { frame: {} },
  // A stage the platform dropped: the step's call throws, parallel answers null.
  laneThrown: {
    steps: { 'research-market': () => { throw new Error('the lane exploded') } },
  },
  // A repo the tool would not take, dropped silently before the review round.
  repoUnsafe: { args: { repo: '../other' } },
  repoDotDot: { args: { repo: 'x/..' } },
  briefPathSpaced: { args: { mode: 'assess', subject: 'docs/my brief.md' } },
  briefPathShelled: { args: { mode: 'assess', subject: '$(touch x)/brief.md' } },
  laneLost: {
    steps: { 'research-market': (r) => ({ ...r, status: 'blocked', summary: 'no search server' }) },
  },
  briefLost: {
    steps: { 'brief-ID-001': (r) => ({ ...r, status: 'failed', summary: 'the brief fell over' }) },
  },
  synthLost: {
    steps: { synthesize: (r) => ({ ...r, status: 'failed', summary: 'the synthesis fell over' }) },
  },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the forms

const commandsOf = (prompt) => (prompt || '').split('\n').flatMap((line) => {
  const at = line.indexOf('vsdd ')
  return at >= 0 ? [line.slice(at).trim()] : []
})

// dump <name>: run one scenario and print the result and every call with the vsdd commands of
// its prompt in order (plan 3.4). A pytest consumer feeds the commands to the real tool.
const dump = async (name) => {
  const run = await runDiscover(SCENARIOS[name] || {})
  const calls = (run.calls || []).map((c) => ({
    agent_type: c.agentType,
    label: c.label,
    result: c.result,
    commands: commandsOf(c.prompt),
  }))
  process.stdout.write(`${JSON.stringify({
    args: (SCENARIOS[name] && SCENARIOS[name].args) || {},
    result: run.result,
    calls,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// replay <file>: run once with every relay answer read from the JSON file, in order. The file
// holds {"answers": [...], "args": {...}}; an answer whose command is a substring of the
// relay's last line is consumed for that relay, and an answer that names a step ("step":
// "<name>") is consumed for that step's call, whose identity the prompt carries.
const replay = async (file) => {
  const parsed = JSON.parse(fs.readFileSync(file, 'utf8'))
  const savedAnswers = [...(parsed.answers || [])]
  const silence = () => ({ ok: false, error: 'the replay answers ran out', status: '', progress: false, decisions: [], next: { kind: '' } })
  const stub = (prompt) => {
    const identity = /Return step = (\{.*?\}) unchanged\./.exec(prompt || '')
    if (identity) {
      const step = JSON.parse(identity[1])
      const answer = savedAnswers.find((a) => !a.used && a.step && a.step === step.name)
      if (answer) {
        answer.used = true
        return answer.result
      }
      return silence()
    }
    const line = prompt.split('\n').pop()
    const answer = savedAnswers.find((a) => !a.used && a.command && line.includes(a.command))
    if (answer) {
      answer.used = true
      return answer.result
    }
    return silence()
  }
  const run = await runWorkflowFile(DISCOVER_FILE, {
    args: parsed.args || {},
    agents: { '*': stub },
    maxAgents: 120,
  })
  const calls = (run.calls || []).map((c) => ({
    agent_type: c.agentType,
    label: c.label,
    prompt: c.prompt,
    result: c.result,
    commands: commandsOf(c.prompt),
  }))
  process.stdout.write(`${JSON.stringify({
    result: run.result,
    calls,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const form = process.argv[2]
  if (form === 'dump') await dump(process.argv[3])
  else if (form === 'replay') await replay(process.argv[3])
  else {
    process.stderr.write('usage: node discover_scenario.mjs dump <scenario> | replay <file>\n')
    process.exit(2)
  }
}
