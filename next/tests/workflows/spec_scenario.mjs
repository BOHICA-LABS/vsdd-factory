// The spec scenario harness: runs the shipped plugins/vsdd-factory/workflows/spec.js with
// stubs, one scenario at a time, and holds every call to the plan's step table (wf-spec.md
// 3.3). Node built-ins only; see spec.test.mjs for the tests and the `dump` form's consumers.
//
//   import { contract, SCENARIOS, runSpec, tables } from './spec_scenario.mjs'
//   const run = await runSpec({ ...SCENARIOS.fresh })
//
// The clerk answers by the command in its prompt: the survey's answer is scenario.survey over
// the canned one; `vsdd gate spec` answers scenario.gates (a sequence, the last repeating),
// shaped as the gate prints it, with metrics.items of every part; the checkpoint answers
// scenario.close. steps[<name>] overrides one step's answer.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')

// The universal profile (RW P1): the free text rides `guidance`, and the canned survey says the
// product has no UI, so the ux stage rests on the profile alone.
export const UNIVERSAL = {
  args: { guidance: 'g' }, text: 'g', free: 'guidance',
  survey: (s) => ({ ...s, config: { ...s.config, frame: { ui: false } } }),
}
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const SPEC_FILE = path.join(PLUGIN, 'workflows', 'spec.js')

// ---------------------------------------------------------------- the tables, read from the script

// The three tables of plan 3.5 and the routing they decide have one home: the tables:spec
// block of the shipped script. This module evaluates that block from the script's own text,
// so a table retyped here is no table at all (WF wf-spec-8).
const SCRIPT_SOURCE = fs.readFileSync(SPEC_FILE, 'utf8')
const TABLES = (() => {
  const open = '// ' + '>>> tables:spec'
  const close = '// ' + '<<< tables:spec'
  const at = SCRIPT_SOURCE.indexOf(open)
  const to = SCRIPT_SOURCE.indexOf(close)
  if (at < 0 || to < 0 || to < at) throw new Error('spec.js lost its tables:spec markers')
  const block = SCRIPT_SOURCE.slice(at, to)
  return new Function(`${block}; return { STAGES, PARTS, FIXES, FIX_ORDER: typeof FIX_ORDER === 'undefined' ? undefined : FIX_ORDER, PART_OWNERS, partDirs, partOfPrefix, placeOf, shown, rowOf, groupsOf, itemsOf, normItems }`)()
})()

export const PARTS = TABLES.PARTS
export const FIXES = TABLES.FIXES
export const STAGES = TABLES.STAGES
// The fix groups' order of what decides what (ORCH-736 a), read from the script's own block.
export const FIX_ORDER = TABLES.FIX_ORDER

// The three tables, for `node spec_scenario.mjs tables` (plan 7).
export const tables = () => ({ PARTS, FIXES, STAGES })

// The opening lines, spelled as the script's W spells them, from the script's own table.
const dirsLine = (parts) => `Specification directories: ${parts.map((p) => `${p} .factory/${TABLES.partDirs[p]}`).join(', ')}; the brief at .factory/specs/product/brief.md.`
export const OPENER = dirsLine(['product', 'architecture', 'ux'])
export const OPENER_PRODUCT = dirsLine(['product'])

// ---------------------------------------------------------------- the shapes

// A finding valid against schemas/finding.schema.json; places under .factory by default.
export const finding = (extra = {}) => ({
  key: 'code:specs:y', title: 'A defect', severity: 'high', category: 'code', scope: 'spec',
  owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md', line_start: 1, line_end: 2 },
  spec_ref: 'BC-1', repro: 'read it', observed: 'wrong', expected: 'right',
  ...extra,
})

// A gate result shaped as vsdd gate spec prints it (WF wf-spec-4: the tool's items keep the
// .factory/ prefix), every part's items filled.
export const checkResult = (extra = {}) => ({
  ok: true, error: '', gate: 'spec', subject: 'spec', passed: true, sha: 'cs1', evidence: 'ev-cs1',
  failures: [], findings: [],
  metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0, items: {
    product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
    architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
    ux: [],
    scenarios: ['.factory/holdout/HS-001.md'],
  } },
  ...extra,
})

export const gateEntry = (extra = {}) => ({
  ok: true, gate: 'spec', subject: 'spec', passed: true, sha: 'h1', evidence: 'e', failures: [],
  ...extra,
})

// The wall line a walled check prints to a clerk that may not see the findings (D4 of the
// gate; _split_walled of gate_spec.py).
export const WALL_LINE = (n) => `${n} findings are inside the holdout wall; the product-owner runs: vsdd gate spec --only scenarios`

// ---------------------------------------------------------------- the step table of plan 3.3

// One row per step the script may dispatch: name pattern, agent, method, the opening the
// prompt must carry, the subject of the step, and whether it is a loop step. A clerk relay
// is a row too, with the command form its prompt must carry.
const stepRows = (sc) => [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^intake$/, agent: 'product-owner', method: 'intake', data: ['covers'] },
  { re: /^intake-retry1$/, agent: 'architect', method: 'intake', data: ['covers'] },
  { re: /^domain$/, agent: 'product-owner', method: 'domain-spec' },
  { re: /^contracts$/, agent: 'product-owner', method: 'requirements' },
  { re: /^architecture$/, agent: 'architect', method: 'architecture' },
  { re: /^properties$/, agent: 'architect', method: 'verification-properties' },
  { re: /^feasibility$/, agent: 'architect', method: 'feasibility' },
  { re: /^feasibility-retry\d+$/, agent: 'architect', method: 'feasibility' },
  { re: /^feasibility-contracts-r\d+$/, agent: 'product-owner', method: 'requirements' },
  { re: /^assessments$/, agent: 'architect', method: sc.assessMethod || null },
  { re: /^assessments-clones$/, agent: 'architect', method: 'clone-assessment' },
  { re: /^scenarios$/, agent: 'product-owner', method: 'holdout-scenarios', gatePart: 'scenarios' },
  { re: /^ux-spec$/, agent: 'ux-designer', method: 'ux-spec' },
  { re: /^ux-design-system$/, agent: 'ux-designer', method: 'design-system' },
  { re: /^ux$/, agent: 'ux-designer', method: 'design-variants' },
  { re: /^checks(-\d+)?$/, agent: 'clerk', relay: true, gateRelay: true },
  { re: /^checks-fix-([a-z-]+)-r\d+$/, fixRow: true, gatePart: true, loopStep: false },
  { re: /^review-ui-l\d+-p\d+$/, agent: 'ui-reviewer', method: 'ui-review', loopStep: true },
  { re: /^review-scenarios-l\d+-p\d+$/, agent: 'scenario-reviewer', method: 'review-scenarios', subject: 'scenarios', loopStep: true, opener: OPENER_PRODUCT },
  { re: /^review-([a-z]+)-l\d+-p\d+$/, agent: 'adversary', method: 'review-specs', loopStep: true },
  { re: /^scenarios-check$/, agent: 'product-owner', method: 'holdout-scenarios', gatePart: 'scenarios', subject: 'scenarios' },
  { re: /^fix-scenarios-l\d+-p\d+$/, agent: 'product-owner', method: 'holdout-scenarios', gatePart: 'scenarios', subject: 'scenarios', loopStep: true },
  { re: /^fix-([a-z-]+)-l\d+-p\d+$/, fixRow: true, gatePart: true, loopStep: true },
  { re: /^checks-l\d+-p\d+$/, agent: 'clerk', relay: true, gateRelay: true },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true, close: true },
]

const rowFor = (sc, name) => {
  for (const row of stepRows(sc)) {
    const m = row.re.exec(name)
    if (!m) continue
    if (row.fixRow) {
      const method = m[1]
      const fix = FIXES.find(([, meth]) => meth === method)
      const partOwns = fix ? PARTS.find(([p]) => p === TABLES.partOfPrefix(fix[0])) : null
      return {
        ...row, name, method,
        agent: partOwns ? partOwns[2] : '',
        part: fix ? TABLES.partOfPrefix(fix[0]) : '',
        opener: OPENER,
      }
    }
    if (row.re.source.startsWith('^review-([a-z]+)')) return { ...row, name, part: m[1] }
    if (row.re.source.startsWith('^assessments$')) return { ...row, name }
    return { ...row, name }
  }
  return null
}

// The relay's two background sentences, word for word; the clerk file carries them too.
export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

export const AMENDMENT = 'This run amends an approved specification: change what the brief and the direction ask; retire, never delete.'

// The tiers and the agents' roles, read from tests/lint/roster.toml itself — the file the
// lint holds every shipped agent to (never a transcription of the script's generated
// tables, which would make this tier check circular; C1-3).
const ROSTER = (() => {
  const text = fs.readFileSync(path.join(ROOT, 'tests', 'lint', 'roster.toml'), 'utf8')
  const tiers = {}, roleOf = {}
  let at = ''
  for (const raw of text.split('\n')) {
    const line = raw.replace(/#.*$/, '').trim()
    if (!line) continue
    const head = /^\[(\w+)\]$/.exec(line)
    if (head) { at = head[1]; continue }
    const row = /^([\w-]+)\s*=\s*(.+)$/.exec(line)
    if (!row || (at !== 'tiers' && at !== 'agents')) continue
    if (at === 'tiers') {
      const model = /model\s*=\s*"([^"]+)"/.exec(row[2])
      const effort = /effort\s*=\s*"([^"]+)"/.exec(row[2])
      if (!model || !effort) throw new Error(`roster.toml: tier ${row[1]} lacks model or effort`)
      tiers[row[1]] = { model: model[1], effort: effort[1] }
    } else {
      const tier = /^"([\w-]+)"$/.exec(row[2])
      if (!tier) throw new Error(`roster.toml: agent ${row[1]} is no tier word: ${row[2]}`)
      roleOf[row[1]] = tier[1]
    }
  }
  if (!Object.keys(tiers).length || !Object.keys(roleOf).length) throw new Error('roster.toml lost its tiers or its agents')
  return { tiers, roleOf }
})()
const tierOf = (run, agent, row = null) => {
  const sc = run._scenario || {}
  let ov = null
  if (typeof sc.config === 'function') {
    const cfg = sc.config(surveyConfig({ frame: { ui: false } }))
    ov = cfg && typeof cfg === 'object' ? cfg.tier_override : null
  }
  // The survey's relay runs before the run adopts the override, on the clerk's own tier.
  if (ov && typeof ov === 'object' && !(row && row.survey)) return ov
  return ROSTER.tiers[ROSTER.roleOf[agent]] || null
}

// contract(run): every call the run made must match its row of 3.3 - agent type, method,
// files, data keys, gate, identity (subject, loop, pass) and roster tier - and a clerk's
// prompt must carry the relay text and the command form. The opener is per row: the
// scenario-reviewer is told no directory but the product's (WF wf-spec-9, WF wf-spec-16).
export function contract(run) {
  const problems = []
  const calls = run.calls || []
  for (const call of calls) {
    const at = `call ${call.label}`
    if (!call.agentType.startsWith('vsdd-factory:')) {
      problems.push(`${at}: agent type ${call.agentType} is not a vsdd-factory agent`)
      continue
    }
    const name = /^([^·]*) · ([a-z0-9-]+)/.exec(call.label || '')?.[2] || ''
    const sc = run._scenario || {}
    const row = rowFor(sc, name)
    if (!row) {
      problems.push(`${at}: step name "${name}" matches no row of the step table`)
      continue
    }
    const agent = call.agentType.slice('vsdd-factory:'.length)
    if (agent !== row.agent) problems.push(`${at}: agent ${agent} is not the row's ${row.agent}`)
    const agentFile = path.join(PLUGIN, 'agents', `${agent}.md`)
    if (!fs.existsSync(agentFile)) problems.push(`${at}: agents/${agent}.md is missing`)
    const prompt = call.prompt || ''
    if (row.relay) {
      if (!prompt.includes(BACKGROUND_SENTENCES)) problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
      const line = prompt.split('\n').pop()
      if (row.survey && !/^vsdd (-C \S+ )?survey spec( --repo \S+)?( --guidance-uri \S+)? --wait 540 --json$/.test(line)) {
        problems.push(`${at}: the survey command is not the plan's form: ${line}`)
      }
      if (row.gateRelay && !/^vsdd (-C \S+ )?gate spec( --cycle \S+)? --wait 540 --json$/.test(line)) {
        problems.push(`${at}: the check command is not the plan's form: ${line}`)
      }
      if (row.close && !/^vsdd (-C \S+ )?checkpoint spec --run \S+( --outcome failed)? --json$/.test(line)) {
        problems.push(`${at}: the close command is not the plan's form: ${line}`)
      }
    } else {
      const method = /^Method: (\S+)\./m.exec(prompt)?.[1]
      const closing = /Finish by running: vsdd -C \S+ ([^]*?) --wait 540 --json/.exec(prompt)?.[1] || ''
      if (!method) problems.push(`${at}: the prompt names no method`)
      else if (row.method && method !== row.method) problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
      if (row.gatePart) {
        const part = /--only ([a-z]+)/.exec(closing)?.[1]
        const want = row.part || row.gatePart
        if (!part) problems.push(`${at}: step "${name}" closes without --only`)
        else if (part !== want) problems.push(`${at}: step "${name}" closes with --only ${part}, not the row's ${want}`)
      }
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      if (fs.existsSync(agentFile)) {
        const text = fs.readFileSync(agentFile, 'utf8')
        const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
        if (!section.includes(`\`${method}\``)) problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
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
      // W: the opener is the row's, word for word.
      if (row.opener || OPENER) {
        const want = row.opener || OPENER
        if (!prompt.includes(want)) problems.push(`${at}: the prompt lacks the row's opening (${want.slice(0, 60)}...)`)
      }
      // The identity the result declares: subject, loop and pass against the row (ORCH-31 a).
      // A call whose stub died carries no result at all; the run's own ends answer for it.
      const ident = (call.result && call.result.step) || null
      if (!ident && call.result !== null) problems.push(`${at}: the result carries no step identity`)
      else if (ident) {
        const wantSubject = row.subject || ''
        if (ident.subject !== wantSubject) problems.push(`${at}: the step's subject is ${JSON.stringify(ident.subject)}, not the row's ${JSON.stringify(wantSubject)}`)
        if (row.loopStep) {
          if (ident.loop !== 1 || !Number.isInteger(ident.pass)) problems.push(`${at}: the loop step carries loop ${JSON.stringify(ident.loop)}, pass ${JSON.stringify(ident.pass)}`)
          const named = /-p(\d+)$/.exec(name)
          if (named && Number(named[1]) !== ident.pass) problems.push(`${at}: the name's pass ${named[1]} is not the result's pass ${ident.pass}`)
        } else if ('loop' in ident || 'pass' in ident) {
          problems.push(`${at}: a non-loop step carries loop/pass`)
        }
      }
    }
    // The roster tier, or the run's adopted override, on every call (WF wf-spec-16).
    const tier = tierOf(run, row.agent, row)
    if (tier && (call.model !== tier.model || call.effort !== tier.effort)) {
      problems.push(`${at}: ${row.agent} ran ${call.model}/${call.effort}, not the tier's ${tier.model}/${tier.effort}`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

let counter = 0
const nextHead = () => `h${++counter}`
const nextSha = () => `cs${++counter}`

const surveyResult = ({ sc, config }) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'spec', subject: '', cycle: 'c-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b000', preconditions: [],
  done: sc.done || [], units: [], config: config || surveyConfig({ frame: { ui: false } }),
  limits: sc.limits || {}, leftovers: [], spikes_used: 0, rounds_used: sc.rounds_used || 0,
  elsewhere: [], hand_commits: [], decisions: [], waived: [], next: { kind: 'workflow', command: 'vsdd-factory:spec', args: {} },
})

// The default step answer: the identity echoed, a head, and a passing entry of the closing
// gate; review-shaped data for reviewers, resolutions for fixers, covers for intake; the
// architecture judges feasibility ok, as its method names.
const defaultStep = (sc) => {
  let current = 'h0'
  return (prompt, opts = {}) => {
    const identity = JSON.parse(/Return step = ({.*?}) unchanged\./.exec(prompt)[1])
    const method = /^Method: (\S+)\./m.exec(prompt)?.[1] || ''
    const closing = /Finish by running: vsdd -C \S+ ([^]*?) --wait 540 --json/.exec(prompt)?.[1] || ''
    const need = { data: ((((opts || {}).schema || {}).properties || {}).data || {}).required?.[0] }
    const underReview = /The commit under review: (\S+)\./.exec(prompt)?.[1] || ''
    const head = nextHead()

    const out = {
      step: { ...identity, attempt: Number(identity.attempt) || 1 }, status: 'done', summary: '',
      head, gates: [], data: {},
    }
    if (need.data === 'covers') out.data = { covers: (sc.covers && sc.covers[identity.name]) || [] }
    else if (need.data === 'resolutions') out.data = { resolutions: (sc.resolutions && sc.resolutions[identity.name]) || [] }
    else if (identity.name === 'architecture') out.data = { feasibility: { ok: true, issues: [] }, clones_required: [], port_candidates: [] }
    if (method === 'review-specs' || method === 'ui-review' || method === 'review-scenarios') {
      // Every item the prompt names is answered checked, unless the scenario names the rows.
      const itemsLine = /Review items: (.*?)\. The commit under review/.exec(prompt)?.[1] || ''
      const items = itemsLine === 'nothing' ? [] : itemsLine.split(', ')
      out.data = {
        reviewed_sha: underReview || head,
        findings: (sc.findings && sc.findings[identity.name]) || [],
        claim_checks: (sc.claims && sc.claims[identity.name]) || [],
        coverage: (sc.coverage && sc.coverage[identity.name]) ||
          items.map((item) => ({ item, state: 'checked', note: 'shown' })),
      }
    }
    if (closing) {
      const entry = gateEntry({ sha: underReview || head })
      const part = /--only ([a-z]+)/.exec(closing)?.[1] || ''
      if (part === 'scenarios') entry.metrics = { items: { scenarios: ['.factory/holdout/HS-001.md'] } }
      if (sc.gateEntries && sc.gateEntries[identity.name]) {
        out.gates.push({ ...entry, ...sc.gateEntries[identity.name] })
      } else {
        out.gates.push(entry)
      }
      void part
    }
    return out
  }
}

// The checks relay's answer: a sequence, the last entry repeating.
const checksList = (sc) => {
  const list = sc.checks && sc.checks.length ? sc.checks : [checkResult()]
  return list.map((one) => checkResult(one))
}

const clerkAnswer = (sc) => (prompt) => {
  const line = prompt.split('\n').pop()
  if (/vsdd survey spec/.test(line)) {
    if (sc.surveySilent) return null // the clerk invents nothing: relay's fallback answers
    const base = surveyResult({ sc, config: sc.config ? sc.config(surveyConfig({ frame: { ui: false } })) : undefined })
    return sc.surveyShape ? sc.surveyShape(base) : base
  }
  if (/\bgate spec\b/.test(line)) {
    if (!sc._queue) sc._queue = checksList(sc)
    const one = sc._queue.length > 1 ? sc._queue.shift() : sc._queue[0]
    const only = /--only ([a-z]+)/.exec(line)?.[1] || ''
    const answer = checkResult({ ...one })
    if (only) {
      answer.metrics = { ...answer.metrics, part: only, items: only === 'scenarios'
        ? { scenarios: ['.factory/holdout/HS-001.md'] }
        : { [only]: answer.metrics.items[only] || [] } }
    }
    answer.subject = 'spec'
    return answer
  }
  // The checkpoint spec.
  const list = sc.close && sc.close.length ? sc.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'the set' }], next: { kind: 'done' } }]
  const answer = list.length > 1 ? list.shift() : list[0]
  return { ok: false, error: '', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' }, ...answer }
}

// ---------------------------------------------------------------- the run

// Run the shipped spec.js once. The defaults give a fresh run whose check passes at once and
// whose both loops converge on the first pass. A scenario is copied before the run, so one
// scenario may back many tests.
export async function runSpec(scenario = {}) {
  const sc = {
    ...scenario,
    checks: [...(scenario.checks || [])],
    close: [...(scenario.close || [])],
  }
  counter = 0
  const stepStub = defaultStep(sc)
  const clerk = clerkAnswer(sc)
  const agents = {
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
  const run = await runWorkflowFile(SPEC_FILE, {
    args: sc.args || { guidance: 'g' },
    agents,
    maxAgents: sc.maxAgents || 300,
  })
  run._scenario = sc
  run.problems = contract(run)
  return run
}

// ---------------------------------------------------------------- the scenarios

const UX_ITEM = '.factory/specs/ux/U-1.md'
export { UX_ITEM }
const itemsWithUx = () => ({
  product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
  architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
  ux: [UX_ITEM],
  scenarios: ['.factory/holdout/HS-001.md'],
})

export const SCENARIOS = {
  // Row 1: a fresh run, a UI product and one without; every step of 3.3 in order.
  fresh: {},
  ui: { config: (c) => ({ ...c, frame: { ui: true, amendment: true } }) },
  noUi: { config: (c) => ({ ...c, frame: { ui: false } }) },
  amendment: { config: (c) => ({ ...c, frame: { amendment: true, ui: false }, review_rules: 'rr.md', guidance: 'mind the deadline', revise: { stage: 'review', note: 'tighten the contracts' } }) },
  sources: { args: { sources: 'docs/prd.md,docs/arch.md', guidance: 'g' }, covers: { intake: ['domain', 'contracts'], 'intake-retry1': ['architecture'] } },
  // Row 2: the typed forms.
  typedForms: { args: 'tighten the latency contracts only=review variant=B' },
  objectForms: { args: { guidance: 'tighten the latency contracts', only: 'review', variant: 'B' } },
  // Row 3: intake covers.
  covered: { args: { sources: 'docs/one.md', guidance: 'g' }, covers: { intake: ['domain', 'contracts', 'scenarios'], 'intake-retry1': ['architecture'] }, done: [], checks: [checkResult()] },
  overClaim: { args: { sources: 'docs/one.md', guidance: 'g' }, covers: { intake: ['ux'], 'intake-retry1': ['../x', 'assessments'] } },
  // Row 4: resume.
  resumeDone: { done: ['intake', 'domain', 'contracts', 'architecture', 'properties', 'assessments', 'scenarios'] },
  reviseReview: { config: (c) => ({ ...c, revise: { stage: 'review', note: 'tighten the contracts' } }) },
  onlyReview: { args: { only: 'review', guidance: 'g' } },
  onlyDomain: { args: { only: 'domain', guidance: 'g' } },
  // The pairs of steps a kill between (D2): properties alone, the assessments' first, the ux steps.
  resumeProps: { done: ['intake', 'domain', 'contracts', 'architecture', 'assessments', 'scenarios'] },
  resumeAssessments: { done: ['assessments-clones', 'intake', 'domain', 'contracts', 'architecture', 'scenarios'] },
  resumeUx: { done: ['ux-spec'], config: (c) => ({ ...c, frame: { ui: true } }) },
  // Row 5: feasibility. A canned architecture carries the two lists the data
  // schema requires (ORCH-204), empty in this profile.
  feasNotOk: {
    steps: {
      architecture: (r) => ({ ...r, data: { feasibility: { ok: false, issues: ['the latency budget cannot be met'] }, clones_required: [], port_candidates: [] } }),
      feasibility: (r) => ({ ...r, data: { feasibility: { ok: false, issues: ['the latency budget cannot be met'] } } }),
      'feasibility-retry1': (r) => ({ ...r, data: { feasibility: { ok: false, issues: ['still the latency budget'] } } }),
    },
  },
  feasOkRound1: {
    steps: {
      architecture: (r) => ({ ...r, data: { feasibility: { ok: false, issues: ['x'] }, clones_required: [], port_candidates: [] } }),
      'feasibility-contracts-r1': (r) => r,
      feasibility: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] } } }),
    },
  },
  feasNotAfter2: {
    steps: { architecture: (r) => ({ ...r, data: { feasibility: { ok: false, issues: ['x'] }, clones_required: [], port_candidates: [] } }) },
  },
  feasNamed: {
    config: (c) => ({ ...c, revise: { stage: 'feasibility', note: '' } }),
    steps: { architecture: (r) => ({ ...r, data: { clones_required: [], port_candidates: [] } }) },
  },
  feasNone: {
    config: (c) => ({ ...c, revise: { stage: 'feasibility', note: '' } }),
    steps: {
      architecture: (r) => ({ ...r, data: { clones_required: [], port_candidates: [] } }),
      feasibility: (r) => ({ ...r, data: {} }),
    },
  },
  // A fresh run with no judgement in hand asks the architect (D8); absent is not ok.
  feasFreshNone: {
    steps: { architecture: (r) => ({ ...r, data: { clones_required: [], port_candidates: [] } }), feasibility: (r) => ({ ...r, data: {} }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  onlyFeas: { args: { only: 'feasibility', guidance: 'g' }, close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] },
  // assessments and the ux decision.
  assessNone: { steps: { architecture: (r) => ({ ...r, data: { clones_required: [], port_candidates: [], feasibility: { ok: true, issues: [] } } }) } },
  assessClonesOnly: { steps: { architecture: (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: [], feasibility: { ok: true, issues: [] } } }) } },
  assessBoth: { steps: { architecture: (r) => ({ ...r, data: { clones_required: ['svc'], port_candidates: ['ref'], feasibility: { ok: true, issues: [] } } }) } },
  // The refused architecture (no lists) stops the run in an error, closed failed (ORCH-204).
  assessAbsent: {
    steps: { architecture: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] } } }) },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }],
  },
  // A resumed run after the architecture stage: the survey hands the stored
  // lists of the newest done record in the frame (D5; ORCH-204). Empty stored
  // lists skip both assessment steps, as a fresh empty pair does; a stored
  // record that holds no list is the frame's not-established form, and the
  // steps are told to establish the answer, never handed a missing input.
  assessResumeNone: {
    done: ['domain', 'contracts', 'architecture'],
    config: (c) => ({ ...c, frame: { ui: false, architecture: { clones_required: [], port_candidates: [] } } }),
  },
  assessResumeCloned: {
    done: ['domain', 'contracts', 'architecture'],
    config: (c) => ({ ...c, frame: { ui: false, architecture: { clones_required: ['svc'], port_candidates: [] } } }),
  },
  assessEstablish: {
    done: ['domain', 'contracts', 'architecture'],
    config: (c) => ({ ...c, frame: { ui: false, architecture: false } }),
  },
  // The resumed run's feasibility settles by itself (D8): the stored
  // architecture's judgement is an earlier run's word, so only the two lists
  // ride the frame, and the stage runs again only when a person names it.
  feasResumeNotOk: {
    done: ['domain', 'contracts', 'architecture'],
    config: (c) => ({ ...c, frame: { ui: false, architecture: { clones_required: [], port_candidates: [], feasibility: { ok: false, issues: ['an older run judged the contracts infeasible'] } } } }),
  },
  feasResumeOnly: {
    done: ['domain', 'contracts', 'architecture'],
    args: { only: 'feasibility', guidance: 'g' },
    config: (c) => ({ ...c, frame: { ui: false, architecture: { clones_required: [], port_candidates: [], feasibility: { ok: true, issues: [] } } } }),
    steps: { feasibility: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] } } }) },
  },
  feasResumeRevise: {
    done: ['domain', 'contracts', 'architecture'],
    config: (c) => ({ ...c, frame: { ui: false, architecture: { clones_required: [], port_candidates: [], feasibility: { ok: true, issues: [] } } }, revise: { stage: 'feasibility', note: '' } }),
    steps: { feasibility: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] } } }) },
  },
  uxTrue: { config: (c) => ({ ...c, frame: { ui: true } }) },
  uxFramesAbsent: { config: (c) => ({ ...c, frame: {} }) },
  // Row 6: the check and the loops.
  checksFixOnce: {
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:p1', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['BC-1 names no invariant'] }),
      checkResult(),
    ],
  },
  checksFailsThree: {
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f1'] }),
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f2'] }),
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f3'] }),
    ],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  checksOkFalse: { checks: [checkResult({ ok: false, error: 'the store is corrupt', passed: false })], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] },
  checksNoItems: { checks: [checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } })], close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] },
  // A check that neither passes nor names anything: R8 (WF wf-spec-11). A failing answer as the
  // tool prints it - metrics whole, the item lists absent - is taken on its first ask (ORCH-685:
  // only a passing answer without the items is asked once more).
  checksPrintsNothing: {
    checks: [checkResult({ passed: false, sha: '', findings: [], failures: [], metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0 } })],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // The walled check: no findings reach the clerk, the count and the wall line do (WF wf-spec-3).
  checksWalled: {
    checks: [
      checkResult({
        passed: false, sha: '', findings: [], failures: [WALL_LINE(1)],
        metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 1, items: {
          product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
          architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
          ux: [], scenarios: ['.factory/holdout/HS-001.md'],
        } },
      }),
      checkResult(),
    ],
  },
  // The walled count beside a held finding: one first-row group carrying both (C1-2).
  checksWalledAndHeld: {
    checks: [
      checkResult({
        passed: false, sha: '',
        findings: [finding({ key: 'code:specs:held1', title: 'HELD-1-marker', observed: 'HELD-1-marker', location: { path: '' } })],
        failures: ['HELD-1-marker', WALL_LINE(1)],
        metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 1, items: {
          product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
          architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
          ux: [], scenarios: ['.factory/holdout/HS-001.md'],
        } },
      }),
      checkResult(),
    ],
  },
  checkFixFailed: {
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f1'] }),
    ],
    steps: { 'checks-fix-requirements-r1': (r) => ({ ...r, status: 'blocked', summary: 'the store refuses writes', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // routing: held findings, owners, a coverage finding.
  routed: {
    checks: [
      checkResult({
        passed: false, sha: '',
        findings: [
          finding({ key: 'code:specs:h', location: { path: '.factory/research/2026-11-01-notes.md' }, owner: 'architect' }),
          finding({ key: 'code:specs:a', location: { path: '.factory/specs/architecture/A-1.md' }, owner: 'architect' }),
          finding({ key: 'code:specs:noPath', location: { path: '' }, owner: 'ux-designer' }),
        ],
        failures: ['h', 'a', 'noPath'],
      }),
      checkResult(),
    ],
  },
  // The walled marker, held findings and the prompts they reach (walls::prompts).
  walled: {
    checks: [
      checkResult({
        passed: false, sha: '', findings: [], failures: [WALL_LINE(1)],
        metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 1, items: {
          product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
          architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
          ux: [], scenarios: ['.factory/holdout/HS-001.md'],
        } },
      }),
      checkResult(),
    ],
    findings: { 'review-product-l1-p1': [finding({ key: 'code:specs:m1', title: 'HS-007-marker', observed: 'HS-007-marker', location: { path: '.factory/specs/../holdout/HS-007.md' }, owner: 'implementer' })] },
    coverage: { 'review-product-l1-p1': [{ item: '.factory/specs/product/domain/DC-1.md', state: 'checked', note: 'ok' }, { item: '.factory/specs/product/BC-1.md', state: 'checked', note: 'ok' }] },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // A UI product with ux items: the ui-reviewer joins under the heuristics lens (WF wf-spec-2).
  uiItems: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 0, items: itemsWithUx() } })],
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // An item the ui-reviewer marks skipped is not missing: only an adversary's row accounts (3.5).
  uiSkipped: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 5, warnings: 0, walled: 0, items: itemsWithUx() } })],
    coverage: { 'review-ui-l1-p1': [{ item: UX_ITEM, state: 'skipped', note: 'no lens' }] },
    close: [{ ok: true, error: '', status: 'needs_human', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // Loop paths: the caps, the stops.
  loopAtCap: {
    limits: { passes: 2 },
    findings: {
      'review-product-l1-p1': [finding()],
      'review-product-l1-p2': [finding()],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:y', outcome: 'not_resolved' }] },
    close: [{ ok: true, error: '', status: 'done', progress: true, decisions: [{ id: 'spec@c-1', kind: 'spec', summary: 'open issues' }], next: { kind: 'done' } }],
  },
  loopUsed2: { rounds_used: 2, limits: { passes: 3 } },
  loopUsed3: { rounds_used: 3, limits: { passes: 3 } },
  // The scenario loop's rounds_used rides the frame's count (N4; WF wf-spec-7).
  scenarioUsed2: {
    config: (c) => ({ ...c, frame: { ui: false, scenario_rounds_used: 2 } }),
    limits: { passes: 3 },
  },
  blockedReviewer: {
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'review-product-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the tree', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  foreignSha: {
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'review-product-l1-p1': (r) => ({ ...r, data: { ...r.data, reviewed_sha: 'elsewhere' } }) },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  blockedFixer: {
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'no writer for the store', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  failedFixer: {
    findings: { 'review-product-l1-p1': [finding()] },
    steps: { 'fix-requirements-l1-p1': (r) => ({ ...r, status: 'failed', summary: 'the step exploded', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // The loop's re-check fails after the fix round: R9 (WF wf-spec-7).
  loopCheckFails: {
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding()], failures: ['f1'] }),
      checkResult({ sha: 'cs2' }),
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:later', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['loop-f1'] }),
    ],
    findings: { 'review-product-l1-p1': [finding({ key: 'code:specs:r9', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })] },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // The fix round's re-check is not passed and names nothing at all: R9 with M1, no pass 2
  // (WF wf-spec-11).
  recheckNamesNothing: {
    checks: [
      checkResult(),
      checkResult({ passed: false, sha: '', findings: [], failures: [], metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0, items: {
        product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'],
        architecture: ['.factory/specs/architecture/A-1.md', '.factory/specs/architecture/properties/V-1.md'],
        ux: [], scenarios: ['.factory/holdout/HS-001.md'],
      } } }),
    ],
    findings: { 'review-product-l1-p1': [finding({ key: 'code:specs:r9b', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })] },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // A passing check whose items leave every specification part empty: no reviewer is
  // dispatched, the run ends blocked with M1 (WF wf-spec-11).
  reviewNoParts: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0, items: { product: [], architecture: [], ux: [], scenarios: ['.factory/holdout/HS-001.md'] } } })],
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // A blocked scenario-reviewer ends the run blocked (R9; WF wf-spec-6).
  scenarioReviewerBlocked: {
    steps: { 'review-scenarios-l1-p1': (r) => ({ ...r, status: 'blocked', summary: 'cannot read the holdout', gates: [], head: '' }) },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // A thrown parallel job is a failed run, never a done one (R3/R5; WF wf-spec-6).
  parallelThrow: {
    // Both lists carry an item, so the clone assessment's lane is the one that throws.
    steps: {
      architecture: (r) => ({ ...r, data: { feasibility: { ok: true, issues: [] }, clones_required: ['svc'], port_candidates: ['ref'] } }),
      'assessments-clones': () => { throw new Error('the assessments exploded') },
    },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // A converging loop whose re-check replaces the set, and whose fix receives the advisory list.
  loopRegate: {
    checks: [
      checkResult({ passed: false, sha: '', findings: [finding({ key: 'code:specs:r1', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } })], failures: ['f1'] }),
      checkResult({ sha: 'cs2' }),
      checkResult({ sha: 'cs3' }),
    ],
    findings: {
      'review-product-l1-p1': [
        finding({ key: 'code:specs:r2', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } }),
        finding({ key: 'code:specs:adv', severity: 'medium', owner: 'product-owner', location: { path: '.factory/specs/product/BC-1.md' } }),
      ],
    },
    claims: { 'review-product-l1-p2': [{ key: 'code:specs:r2', outcome: 'resolved' }] },
  },
  // A coverage gap of the product part: pass 2's architecture adversary hears no gap of it.
  gapSplit: {
    checks: [checkResult()],
    coverage: { 'review-product-l1-p1': [{ item: '.factory/specs/product/domain/DC-1.md', state: 'checked', note: 'ok' }] },
  },
  // The scenario loop's fix replaces scen with the passing gate entry's items (WF wf-spec-15).
  scenReplace: {
    checks: [checkResult()],
    findings: { 'review-scenarios-l1-p1': [finding({ key: 'holdout:hs1', category: 'holdout', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' })] },
    gateEntries: { 'fix-scenarios-l1-p1': { metrics: { items: { scenarios: ['.factory/holdout/HS-002.md'] } } } },
  },
  // The scenario fix's passing entry that printed no items at all: R8 with M1, no pass 2
  // (WF wf-spec-15).
  scenFixNoItems: {
    checks: [checkResult()],
    findings: { 'review-scenarios-l1-p1': [finding({ key: 'holdout:hs2', category: 'holdout', scope: 'integration', owner: 'product-owner', location: { path: '' }, spec_ref: 'HS-001' })] },
    gateEntries: { 'fix-scenarios-l1-p1': { metrics: { items: { product: [] } } } },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  freshSinglePart: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 2, warnings: 0, walled: 0, items: { product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'], architecture: [], ux: [], scenarios: ['.factory/holdout/HS-001.md'] } } })],
  },
  // One item left uncovered in pass 1, covered in pass 2 (seam::rebuild's coverage case).
  freshCoverage: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 2, warnings: 0, walled: 0, items: { product: ['.factory/specs/product/domain/DC-1.md', '.factory/specs/product/BC-1.md'], architecture: [], ux: [], scenarios: ['.factory/holdout/HS-001.md'] } } })],
    coverage: { 'review-product-l1-p1': [{ item: '.factory/specs/product/domain/DC-1.md', state: 'checked', note: 'ok' }] },
  },
  scenFromCheck: {
    done: ['scenarios'],
    checks: [checkResult()],
  },
  scenNoItems: {
    checks: [checkResult({ metrics: { scope: 'full', part: '', files: 4, warnings: 0, walled: 0, items: { product: [], architecture: [], ux: [], scenarios: [] } } })],
    gateEntries: { scenarios: { metrics: undefined } },
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // Ends (R2 to R11).
  badArg: { args: { only: 'nope' } },
  emptySources: { args: { guidance: 'g', sources: [] } },
  surveySilent: { surveySilent: true },
  surveyRefused: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: '', error: 'the brief is not approved', run_id: '', preconditions: [], done: [], units: [], head: '', cycle: '' }),
  },
  unmetNoRun: {
    surveyShape: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'brief', met: false, detail: 'not approved' }] }),
  },
  surveyNotOnPath: {
    surveyShape: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '', preconditions: [], done: [], units: [] }),
  },
  tierUnusable: {
    config: (c) => ({ ...c, tier_override: { model: 'fable', effort: 'low' } }),
    close: [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  unknownLimit: { limits: { bogus_limit: 7 }, close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }] },
  closeSilent: {
    close: [
      { ok: false, error: 'nothing', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
      { ok: false, error: 'nothing twice', status: '', progress: false, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } },
    ],
  },
  partialNoDecision: {
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  // M4 is the done path's word: a blocked run keeps its own summary (WF wf-spec-15).
  partialBlocked: {
    checks: [checkResult({ ok: false, error: 'the store is corrupt', passed: false })],
    close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
  throwingStep: {
    steps: { domain: () => { throw new Error('the step exploded') } },
    close: [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], sync: null, not_pushed: [], uncommitted: [], next: { kind: '' } }],
  },
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the dump form

// dump <name>: one run, each loop's {subject, cap, items, calls, verdict} — what the lint's
// seam::rebuild feeds to vsdd.state.verdicts.rebuild. The items are the tool's own printing
// (WF wf-spec-4), never the script's reading of it: the specification loop's set is the
// last passing clerk check's metrics.items, the scenario loop's the last passing
// scenarios entry's metrics.items.scenarios, both spelled as the gate prints them.
const dump = async (name) => {
  const sc = SCENARIOS[name]
  const run = await runSpec(sc)
  const calls = (run.calls || [])
    .filter((c) => c.result && c.result.step)
    .map((c) => ({ agent_type: c.agentType, result: c.result }))
  let specItems = []
  let scenItems = []
  for (const c of run.calls || []) {
    const res = c.result
    if (!res || typeof res !== 'object' || Array.isArray(res)) continue
    if (res.step) {
      for (const g of res.gates || []) {
        const xs = ((g.metrics || {}).items || {}).scenarios
        if (g.gate === 'spec' && g.passed && Array.isArray(xs)) scenItems = xs
      }
      continue
    }
    if (res.gate === 'spec' && res.passed) {
      const items = res.metrics && res.metrics.items
      if (items && typeof items === 'object' && !Array.isArray(items)) {
        specItems = ['product', 'architecture', 'ux'].flatMap((p) => (Array.isArray(items[p]) ? items[p] : []))
      }
    }
  }
  const loops = (run.result ? run.result.verdicts : []).map((v) => {
    const subjectOf = v.loop === 'scenarios' ? 'scenarios' : ''
    return {
      subject: subjectOf,
      cap: (sc.limits || {}).passes || 3,
      items: v.loop === 'scenarios' ? [...scenItems] : [...specItems],
      calls: calls.filter((c) => (c.result.step ? c.result.step.subject : '') === subjectOf),
      verdict: v,
    }
  })
  process.stdout.write(`${JSON.stringify({
    workflow: 'spec',
    waived: [],
    loops,
    checks: (sc.checks || []).length,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

// wall <path>...: the script's own shown() over each path — the lint's wall::differential
// runs the grammar itself, not a transcription of it (WF wf-spec-8).
const wall = (paths) => {
  const rows = paths.map((one) => ({ path: one, shown: TABLES.shown({ location: { path: one } }) }))
  process.stdout.write(`${JSON.stringify(rows)}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const mode = process.argv[2]
  if (mode === 'dump' && SCENARIOS[process.argv[3]]) await dump(process.argv[3])
  else if (mode === 'tables') process.stdout.write(`${JSON.stringify(tables())}\n`)
  else if (mode === 'wall' && process.argv.length > 3) wall(process.argv.slice(3))
  else {
    process.stderr.write('usage: node spec_scenario.mjs dump <scenario name> | tables | wall <path>...\n')
    process.exit(2)
  }
}
