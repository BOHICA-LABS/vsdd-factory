// The wave scenario harness: runs the shipped plugins/vsdd-factory/workflows/wave.js with
// stubs, one scenario at a time, and holds every call to the plan's step table (the wave plan's
// 3.4). Node built-ins only; see wave.test.mjs for the tests and the dump/commands/batch forms.
//
//   import { SCENARIOS, runWave } from './wave_scenario.mjs'
//   const run = await runWave({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt (survey wave, gate wave, story new-fix,
// checkpoint wave, and the children's story deliver). The reviewers and the evaluator answer by
// pass. The children are the real story.js, one per story id: its tests, implement, review and
// deliver calls are shaped here from the gate entries the closing lines name.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, stampedTempWorkflow, surveyConfig } from './harness.mjs'
import { gateEntry, spikeFinding, unit as storyUnit } from './story_scenario.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
export const WAVE_FILE = path.join(ROOT, 'plugins', 'vsdd-factory', 'workflows', 'wave.js')
const STORY_FILE = path.join(ROOT, 'plugins', 'vsdd-factory', 'workflows', 'story.js')

let counter = 0
const nextHead = () => `h${++counter}`

// ---------------------------------------------------------------- the shapes

// A wave gate answer: every required key of the prelude's S_WAVE_GATE, shaped as the gate prints
// it for a passed round; `extra` amends. A scenario's gate answers may be plain objects over this.
export const gate = (sha, extra = {}) => ({
  ok: true, error: '', gate: 'wave', subject: 'W-1', passed: true, sha,
  evidence: `ev-wave-${sha}`, metrics: {}, failures: [], flaky: [], findings: [], unit: {},
  pending: [], worktree: '/proj/.worktrees/_integration', base: 'b000', stories: [],
  needs: { security: false, ui: false }, holdout_batches: [], fix_units: [],
  holdout: {}, test_output: `log-${sha}`, changed_files: [], diff_patch: `patch-${sha}`,
  ...extra,
})

// A fix unit: a story unit whose fixes name the keys its story settles.
export const fixUnit = (id, fixes, extra = {}) =>
  storyUnit({ id, fixes, ...extra })

const DELIVERY = (extra = {}) => ({
  ok: true, error: '', state: 'merged', pr: '', merged_sha: 'm1', detail: '', reviewed_sha: '',
  changed_files: [], diff_patch: '', needs_person: '', hand_items: [], ...extra,
})

export const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' }, sync: null, not_pushed: [], uncommitted: [] }]

// The survey's answer at the run the arguments name, shaped as the real survey prints it
// (ORCH-1231): a run whose arguments name a repo is a hub member's, and the answer's subject is
// the part `<wave>.<repo>` with the frame's wave the plain id and the repo the member; a run
// with no repo is a single project's, the subject the wave id and repo ''. A case that says
// otherwise overrides the answer through its survey or config keys.
const memberShape = (sc) => {
  const args = sc.args || { wave: 'W-1' }
  const words = typeof args === 'string' ? args.split(/\s+/).filter(Boolean) : []
  const wave = String((typeof args === 'string' ? words.find((w) => !w.includes('=')) : args.wave) || 'W-1')
  const pair = typeof args === 'string' ? words.find((w) => w.startsWith('repo=')) : ''
  const repo = String(pair ? pair.slice('repo='.length) : (typeof args === 'string' ? '' : args.repo || ''))
  return { subject: repo ? `${wave}.${repo}` : wave, frame: { wave, repo, fix_stories: [] } }
}

// The survey's answer: every required key of the prelude's S_SURVEY, the wave's units folded in.
const surveyAnswer = (sc) => {
  const at = memberShape(sc)
  return {
    ok: true, error: '', run_id: 'r1', workflow: 'wave', subject: at.subject,
    cycle: 'C-1', scope: 'full', project_dir: '/proj', plugin_root: '/plugin', head: 'b000',
    // The wave frame always carries fix_stories (ORCH-597), and the wave id and repo of the run
    // (ORCH-1231): the survey hands the empty list where there is none, and the script asks once
    // more when a yes answer lost a key the script gates with.
    preconditions: [], done: [], units: [], config: surveyConfig({ frame: { ...at.frame }, ...(sc.config || {}) }),
    limits: { ...(sc.limits || {}) }, leftovers: [], spikes_used: 0, rounds_used: 0, decisions: [], waived: [],
    next: { kind: 'workflow', command: 'vsdd-factory:verify', args: {} },
    elsewhere: [], hand_commits: [],
    ...(sc.survey || {}),
    units: (sc.units || []).map((u) => storyUnit(u)),
  }
}

// A reviewer finding, valid against the prelude's finding shape (S_WAVE_GATE.findings items).
export const waveFinding = (key, extra = {}) => ({
  key, title: `A defect: ${key}`, severity: 'high', category: 'integration', scope: 'integration',
  owner: 'implementer', location: { path: 'tally/stats.py', line_start: 1, line_end: 2 },
  spec_ref: 'BC-1.01.001', repro: 'run the suite', observed: 'wrong', expected: 'right',
  ...extra,
})

// ---------------------------------------------------------------- the stubs

// The step answer for one identity: the identity echoed, a moving head on a committing step, and
// a passing entry of the gate the closing line names. A reviewer answers claims resolved and
// every item checked; the wave's reviewers answer the gate's sha. A scenario's `steps` may
// amend or replace any answer by the step's name. Modeled on story_scenario.
const makeStepStub = (sc, state) => (prompt, opts = {}) => {
  const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
  const base = buildAnswer(sc, state, prompt, opts, identity)
  const over = (sc.steps || {})[identity.name]
  if (over !== undefined) return typeof over === 'function' ? over(base) : { ...base, ...over }
  return base
}

function buildAnswer(sc, state, prompt, opts, identity) {
  const isWave = identity.subject === state.subject
  const commits = /^(tests|implement|implement-2|fix-|test-defects|repair-)/.test(identity.name)
  const head = commits ? nextHead() : (state.heads.get(identity.subject) || 'h0')
  state.heads.set(identity.subject, head)
  const sha = isWave ? state.gateSha : head
  // The data shape is the call's own schema: resolutions for a fix, rulings for the arbiter,
  // test_defects for an implement step of any kind.
  const dataOf = () => {
    const needed = (((opts.schema || {}).properties || {}).data || {}).required || []
    const data = {}
    for (const key of needed) {
      data[key] = []
    }
    return data
  }
  const out = {
    step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
    head: isWave ? state.gateSha : head, gates: [], data: dataOf(),
  }
  if (identity.method === 'holdout-eval') {
    state.evalCalls++
    const list = (sc.scores && sc.scores.length) ? sc.scores : [{ scores: [], symptoms: [] }]
    const answer = list.length > 1 ? list.shift() : list[0]
    out.data = { scores: answer.scores || [], symptoms: answer.symptoms || [] }
    out.head = state.gateSha
    return out
  }
  if (/^review-/.test(identity.name)) {
    const pass = Number(identity.pass) || 1
    const byPass = ((sc.review || {})[pass]) || {}
    const methodFindings = byPass.findings || {}
    // The wave's own review prompt ends its claims line differently from the story's.
    const claimed = isWave
      ? /Claims to verify: (\[[\s\S]*?\])\./.exec(prompt)
      : /Claims to verify from the last pass: (\[[\s\S]*?\])\. Not yet covered/.exec(prompt)
    const checks = claimed ? JSON.parse(claimed[1]).map((c) => ({ key: c.key, outcome: 'resolved' })) : []
    const itemsLine = /Account for each of: (.*?)\./.exec(prompt)?.[1] || ''
    const items = itemsLine === 'nothing' ? [] : itemsLine.split(', ')
    out.data = {
      reviewed_sha: sha,
      findings: methodFindings[identity.method] || [],
      claim_checks: Array.isArray(byPass.claims) ? byPass.claims : checks,
      coverage: (byPass.coverage || {})[identity.method] ||
        items.map((item) => ({ item, state: 'checked', note: 'shown' })),
    }
    return out
  }
  const closing = /Finish by running: vsdd -C (?:'[^']*'|\S+) ([^]*?) --wait 540 --json/.exec(prompt)?.[1] || ''
  const gateName = /\bgate (red|green|demo)\b/.exec(closing)?.[1]
  if (gateName) {
    const entry = gateEntry(gateName, head)
    if (gateName === 'green') {
      entry.diff_patch = `patch-${head}`
      entry.test_output = `log-${head}`
    }
    out.gates.push(entry)
  }
  return out
}

// The clerk: one answer per command family, sequences consumed to their last entry. The relay
// prefixes `vsdd -C <dir>` to every command, so the family is matched by its tail.
const makeClerk = (sc, state) => (prompt) => {
  const line = prompt.split('\n').pop()
  if (/survey wave/.test(line)) {
    const base = surveyAnswer(sc)
    return sc.surveyOverride ? sc.surveyOverride(base) : base
  }
  if (/gate wave/.test(line)) {
    const sha = nextHead()
    const answer = sc.gate
      ? (sc.gate.length > 1 ? sc.gate.shift() : sc.gate[0])
      : {}
    state.gateSha = answer.sha || sha
    return { ...gate(sha, { subject: state.subject }), ...answer, sha: answer.sha || sha }
  }
  if (/story new-fix/.test(line)) {
    const nf = sc.newFix.length > 1 ? sc.newFix.shift() : (sc.newFix[0] || { ok: true, error: '', units: [] })
    // The relay validates the answer against S_SURVEY: a full survey-shaped object, the units replaced.
    return { ...surveyAnswer(sc), ok: nf.ok !== false, error: nf.error || '', units: nf.units || [] }
  }
  if (/story deliver/.test(line)) {
    const subject = /--story (\S+)/.exec(line)?.[1] || ''
    const byStory = sc.deliveriesByStory || {}
    if (byStory[subject] && byStory[subject].length) {
      const answer = byStory[subject].shift()
      if (Array.isArray(byStory[subject]) && byStory[subject].length === 0) {
        byStory[subject] = [DELIVERY()]
      }
      return answer
    }
    return DELIVERY()
  }
  if (/checkpoint wave/.test(line)) {
    const answer = sc.close.length > 1 ? sc.close.shift() : (sc.close[0] || CLOSED('done')[0])
    return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...answer }
  }
  // A child's checkpoint story: answered done, the default of its own harness.
  if (/checkpoint story/.test(line)) {
    return { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }
  }
  return { ok: false, error: 'the scenario named no answer for this command' }
}

// ---------------------------------------------------------------- the run

// Run the shipped wave.js once. The defaults: two clean stories, a passing gate on the first
// round, a done checkpoint. A scenario is never consumed by its run: sequences are copied.
export async function runWave(scenario = {}) {
  const sc = {
    ...scenario,
    gate: scenario.gate ? [...scenario.gate] : undefined,
    close: [...(scenario.close || [])],
    newFix: [...(scenario.newFix || [])],
    // Copied: the evaluator stub consumes an entry a pass, and a scenario is never consumed
    // by its run — the scores array is the scenario's own, not this run's scratch pad.
    scores: scenario.scores ? scenario.scores.map((entry) => structuredClone(entry)) : undefined,
  }
  counter = 0
  const state = { subject: sc.survey?.subject || memberShape(sc).subject, gateSha: 'gw0', heads: new Map(), evalCalls: 0 }
  const clerk = makeClerk(sc, state)
  const stepStub = makeStepStub(sc, state)
  const run = await runWorkflowFile(WAVE_FILE, {
    args: sc.args || { wave: 'W-1' },
    agents: {
      'vsdd-factory:spike-runner': (prompt) =>
        spikeFinding({ question: /^Question: (.+)$/m.exec(prompt)?.[1] || 'the question was not stated' }),
      '*': (prompt, opts) => {
        if (/Return step = /.test(prompt)) return stepStub(prompt, opts)
        return clerk(prompt)
      },
    },
    workflows: { 'vsdd-factory:story': sc.storyFile || STORY_FILE },
    maxAgents: sc.maxAgents || 400,
  })
  // The stories a child run touched: any step's subject, or the id of a child's delivery relay,
  // in the order the calls first named them.
  const seenOrder = []
  const seen = new Set()
  for (const call of run.calls || []) {
    const step = call.result && call.result.step
    let subject = step ? step.subject : null
    if (!subject) {
      const line = call.prompt.split('\n').pop()
      const m = /story deliver --story (\S+)/.exec(line)
      if (m) subject = m[1]
    }
    if (subject && subject !== state.subject && !seen.has(subject)) {
      seen.add(subject)
      seenOrder.push(subject)
    }
  }
  const ordered = (sc.units || []).map((u) => u.id).filter((id) => seen.has(id))
  for (const id of seenOrder) if (!ordered.includes(id)) ordered.push(id)
  run.started = ordered
  return run
}

// ---------------------------------------------------------------- the scenarios

// A kept code finding: blocking at the wave perimeter, never walled.
const KEPT = waveFinding('code:integration:w1')

// The gate of a round that failed, carrying the fix units it admitted.
const FAILED_ROUND = (sha, findings, fixUnits) =>
  gate(sha, { passed: false, findings, fix_units: fixUnits, test_output: `log-${sha}` })

export const SCENARIOS = {
  // Two open stories, a clean gate, the security and UI reviews both needed, two holdout
  // batches: five review steps in one parallel, 16 agent calls on this shape.
  clean: {
    units: [{ id: 'S-1.01' }, { id: 'S-1.02' }],
    gate: [gate('gw1', { needs: { security: true, ui: true }, holdout_batches: [['HS-1', 'HS-2'], ['HS-3']] })],
    scores: [
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.9, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.95, must_pass: true, ran: true },
      ], symptoms: [] },
      { scores: [{ scenario: 'HS-3', satisfaction: 0.8, must_pass: false, ran: true }], symptoms: [] },
    ],
  },
  // No second lens, no batches: one review step, 12 agent calls (2 x 4, survey, gate, review, close).
  plain: {
    units: [{ id: 'S-1.01' }, { id: 'S-1.02' }],
    gate: [gate('gw1')],
  },
  // A reviewer finds a defect; the measured gate failed and already carries the admitted fix
  // units; round 2 reviews the fix commits and converges on the delivered fix's sha.
  fixed: {
    units: [{ id: 'S-1.01' }],
    gate: [
      FAILED_ROUND('gw1', [structuredClone(KEPT)], [fixUnit('S-1.01-F1', [KEPT.key])]),
      gate('gw2'),
    ],
    review: { 1: { findings: { 'review-wave': [] } } },
  },
  // The gate failed and gives no fix units: the script asks `story new-fix`.
  gateFailed: {
    units: [{ id: 'S-1.01' }],
    gate: [
      FAILED_ROUND('gw1', [structuredClone(KEPT)], []),
      gate('gw2'),
    ],
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', [KEPT.key])] }],
  },
  // A finding kept through every pass: three passes, the arbiter at pass 3 with the plain
  // findings only, a fourth pass, then the cap.
  theCap: {
    units: [{ id: 'S-1.01' }],
    gate: [gate('gw1'), gate('gw2'), gate('gw3'), gate('gw4')],
    review: {
      1: { findings: { 'review-wave': [structuredClone(KEPT)] } },
      2: { findings: { 'review-wave': [structuredClone(KEPT)] } },
      3: { findings: { 'review-wave': [structuredClone(KEPT)] } },
      4: { findings: { 'review-wave': [structuredClone(KEPT)] } },
    },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', [KEPT.key])] }],
  },
  // D10, resolved: a holdout finding claimed fixed, its scenario passing in the next passed
  // round: the measurement resolves the claim (the reviewers say nothing), converged in 2.
  // Four scenarios so the mean and the spread stay over and under their thresholds.
  holdoutFixed: {
    units: [{ id: 'S-1.01' }],
    config: { holdout: { mean_min: 0.9, must_pass_min: 0.7, stddev_max: 0.2 } },
    gate: [gate('gw1', { holdout_batches: [['HS-1', 'HS-2', 'HS-3', 'HS-4']] }), gate('gw2', { holdout_batches: [['HS-1', 'HS-2', 'HS-3', 'HS-4']] })],
    scores: [
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.65, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.7, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
    ],
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['holdout:HS-1'])] }],
    review: { 2: { claims: [] } },
  },
  // D10, raised again: the scenario under its floor once more: the pass's own measurement
  // raises it (its batch runs), the claim stays open to the cap, and (every open finding
  // walled) no arbitrate step at all.
  holdoutAgain: {
    units: [{ id: 'S-1.01' }],
    config: { holdout: { mean_min: 0.9, must_pass_min: 0.7, stddev_max: 0.2 } },
    gate: [gate('gw1', { holdout_batches: [['HS-1', 'HS-2', 'HS-3', 'HS-4']] }), gate('gw2', { holdout_batches: [['HS-1', 'HS-2', 'HS-3', 'HS-4']] })],
    scores: [
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.65, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
      { scores: [
        { scenario: 'HS-1', satisfaction: 0.5, must_pass: true, ran: true },
        { scenario: 'HS-2', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-3', satisfaction: 0.99, must_pass: true, ran: true },
        { scenario: 'HS-4', satisfaction: 0.99, must_pass: true, ran: true },
      ], symptoms: [] },
    ],
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['holdout:HS-1'])] }],
    review: { 2: { claims: [] }, 3: { claims: [] }, 4: { claims: [] } },
  },
  // D10, disputed: the failed round's finding is claimed fixed, but pass 2's reviewer answers
  // not_resolved: the reviewer's word stands over the measurement's resolved (the checks are
  // read last-wins, the reviewers' last), so the claim comes back and the wave converges on
  // pass 3, never on pass 2.
  measuredDisputed: {
    units: [{ id: 'S-1.01' }],
    gate: [
      FAILED_ROUND('gw1', [structuredClone(KEPT)], [fixUnit('S-1.01-F1', [KEPT.key])]),
      gate('gw2'),
      gate('gw3'),
    ],
    review: {
      1: { findings: { 'review-wave': [] } },
      2: { claims: [{ key: 'code:integration:w1', outcome: 'not_resolved' }] },
    },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', [KEPT.key])] }],
  },
  // A revise note stands and rounds_used 2 of a cap of 3: pass 1's finding reaches the cap
  // check at once, the arbiter is skipped (direct), a fix runs, pass 2 converges (gl::direct).
  // The evaluator also asks for an experiment on its first answer, and is served a spike.
  spiked: {
    units: [{ id: 'S-1.01' }],
    gate: [gate('gw1', { holdout_batches: [['HS-1']] }), gate('gw2')],
    scores: [
      { scores: [{ scenario: 'HS-1', satisfaction: 0.99, must_pass: true, ran: true }], symptoms: [] },
      { scores: [{ scenario: 'HS-1', satisfaction: 0.99, must_pass: true, ran: true }], symptoms: [] },
    ],
    review: { 1: { findings: { 'review-wave': [waveFinding('code:integration:w1')] } } },
    newFix: [{ ok: true, error: '', units: [fixUnit('S-1.01-F1', ['code:integration:w1'])] }],
    steps: {
      'review-holdout-b1-l1-p1': (r) => (r.step && r.step.attempt <= 1 ? {
        ...r, status: 'needs_spike', summary: 'an experiment is needed first', gates: [], head: '',
        spike_request: { question: 'Does the wave need one? walled marker: MARKER', why_blocking: 'blocks the review', kind: 'experiment' },
      } : r),
    },
    close: CLOSED('done'),
    surveyOverride: (s) => ({ ...s, config: { ...s.config, revise: { stage: 'finding', note: 'aim at the tallies' } }, rounds_used: 2 }),
  },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the universal profile

// One stamped temporary child with one step and no phase() call (D7: the harness records a
// child's phase titles as the parent's, and the wave's meta has none of the story's).
const CHILD_BODY = `
RUN.wf = 'story'
const a = parseArgs(args, 'story', [])
if (a.run_id) RUN.id = a.run_id
if (a.project_dir) RUN.dir = a.project_dir
if (a.plugin_root) RUN.root = a.plugin_root
RUN.tier = a.tier || null
if (a.limits) applyLimits(a.limits)
const u = a.position || {}
const id = safe(u.id) || 'S-1.01'
try {
  const work = await step(u.impl_agent || 'implementer', 'child-work', id, 'One step of the universal child.',
    { method: u.impl_method || 'tdd' })
  return {
    workflow: 'story', subject: id, status: work.status,
    summary: work.summary || '', merged_sha: work.status === 'done' ? (work.head || '') : '',
    deferred: [], agents: RUN.agents, spikes: RUN.spikes, counts: { agents: RUN.agents, spikes: RUN.spikes },
  }
} catch (e) {
  // A thrown step fails the child, which closes failed like any story run (u7 by profile).
  await relay('close', id, 'vsdd checkpoint story --run ' + RUN.id + ' --outcome failed --json', S_CLOSE, 'Close')
  return {
    workflow: 'story', subject: id, status: 'failed', summary: String(e && e.message || e).slice(0, 300),
    merged_sha: '', deferred: [], agents: RUN.agents, spikes: RUN.spikes,
    counts: { agents: RUN.agents, spikes: RUN.spikes },
  }
}
`
const CHILD_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'wave-child-'))
const CHILD_FILE = stampedTempWorkflow(CHILD_DIR, 'wave-child', CHILD_BODY)
const FIXTURE_DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'wave-child-'))
process.on('exit', () => {
  for (const dir of [CHILD_DIR, FIXTURE_DIR]) {
    try {
      fs.rmSync(dir, { recursive: true, force: true })
    } catch {
      // best effort: the directory is one this process's own mktemp call made
    }
  }
})

// A stamped child workflow whose `return` the test shapes: the body reads the unit through
// `a.position` and answers whatever the scenario needs of a child result (a disputed row,
// WR-wf-wave-5; a merged_sha of the wrong type, WR-wf-wave-9). The path is cleaned up with the
// process; the file is one this module's own mktemp call made.
export const stampedChild = (name, body) => stampedTempWorkflow(FIXTURE_DIR, name, body)

// The wave profile of RX P1: the documented argument text and object, and the stamped,
// phase-free child (D7). The wave script reads config.frame.fix_stories of a yes answer
// (ORCH-597), so the universal answer carries the key, the empty list where there is none.
export const UNIVERSAL = {
  args: { wave: 'W-1' },
  text: 'W-1',
  children: { 'vsdd-factory:story': CHILD_FILE },
  survey: (s) => ({
    ...s,
    config: { ...s.config, frame: { ...(s.config || {}).frame, fix_stories: ((s.config || {}).frame || {}).fix_stories || [] } },
  }),
}

// ---------------------------------------------------------------- the forms

// dump <name> [<file>]: run one scenario and print what the lint's rebuild test
// (tests/lint/test_wave_workflow.py) feeds to vsdd.state.verdicts.rebuild: the gate rounds, the
// step records, the script's verdicts and the holdout thresholds.
const dump = async (name, overlayFile) => {
  const overlay = overlayFile ? JSON.parse(fs.readFileSync(overlayFile, 'utf8')) : {}
  const scenario = { ...SCENARIOS[name], ...overlay }
  const run = await runWave(scenario)
  const calls = (run.calls || [])
    .map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result }))
  const rounds = []
  for (const call of calls) {
    const line = call.prompt.split('\n').pop()
    if (call.agent_type === 'vsdd-factory:clerk' && /gate wave/.test(line)) {
      rounds.push({
        run: 'r1',
        round: rounds.length + 1,
        sha: call.result.sha || '',
        passed: Boolean(call.result.passed),
        findings: call.result.findings || [],
        needs: call.result.needs || {},
        batches: (call.result.holdout_batches || []).length,
        holdout: { seed: (call.result.holdout || {}).seed || '', contracts: (call.result.holdout || {}).contracts || {} },
      })
    }
  }
  process.stdout.write(`${JSON.stringify({
    subject: scenario.survey?.subject || 'W-1',
    cap: (scenario.surveyOverride ? {} : {}).rounds ?? 3,
    waived: scenario.waived || [],
    acs: [],
    holdout: (scenario.config || surveyConfig()).holdout,
    rounds,
    calls,
    verdicts: run.result ? run.result.verdicts : [],
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// commands: the relay commands of recorded runs (clean, gateFailed and a run whose gate fails,
// all with repo=api, so the survey line carries --repo and the gate lines do not), with the
// wave id and the run id as tokens the seam test replaces. The lines are the script's own
// dictated commands, read off the run, never a hand-typed list (WR-wf-wave-3).
const commands = async () => {
  const lines = []
  const gateGone = { gate: [{ ...gate('gw1'), ok: false, error: 'the integration worktree is gone' }], close: CLOSED('failed') }
  for (const base of [SCENARIOS.clean, SCENARIOS.gateFailed, gateGone]) {
    const run = await runWave({ ...structuredClone(base), args: 'W-1 repo=api' })
    for (const call of run.calls || []) {
      if (call.agentType !== 'vsdd-factory:clerk') continue
      const line = (call.prompt.split('\n').pop() || '').trim()
      if (!line.startsWith('vsdd')) continue
      if (!/(survey wave|gate wave|story new-fix|checkpoint wave)/.test(line)) continue // a child's delivery relay
      lines.push(line
        .replace(/^vsdd -C \S+ /, 'vsdd ')
        .replaceAll('W-1', '__WAVE__')
        .replaceAll('r1', '__RUN__'))
    }
  }
  const unique = [...new Set(lines)]
  process.stdout.write(`${JSON.stringify(unique)}\n`)
}

// batch <file>: the team-claims cross test (RX P7). The file holds {unit_cases: [{name, units,
// limits, args}]} (ORCH-264: the team-claims batch fixture's one shape): for each case the form
// prints the story ids the first runStories() call started, in the order the call was given
// them, under `started`.
const batch = async (file) => {
  const cases = JSON.parse(fs.readFileSync(file, 'utf8')).unit_cases || []
  const out = []
  for (const one of cases) {
    const subject = (one.survey || {}).subject || 'W-1'
    const run = await runWave({
      units: one.units,
      limits: one.limits || {},
      args: one.args || { wave: 'W-1' },
      gate: [gate('gb1')],
      survey: { subject },
    })
    const started = []
    for (const call of run.calls || []) {
      const step = call.result && call.result.step
      if (step && step.subject !== subject && !started.includes(step.subject)) started.push(step.subject)
    }
    out.push({ name: one.name, started })
  }
  process.stdout.write(`${JSON.stringify(out)}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const form = process.argv[2]
  if (form === 'dump') await dump(process.argv[3], process.argv[4])
  else if (form === 'commands') await commands()
  else if (form === 'batch') await batch(process.argv[3])
  else {
    process.stderr.write('usage: node wave_scenario.mjs dump <name> [<file>] | commands | batch <file>\n')
    process.exit(2)
  }
}
