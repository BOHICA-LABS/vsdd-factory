// The release scenario harness: runs the shipped plugins/vsdd-factory/workflows/release.js with
// stubs, one scenario at a time, and holds every call to the step table
// (widen wave-5 wf-release.md 3.3). Node built-ins only; see release.test.mjs for the tests
// and the `dump` form's consumers.
//
//   import { RELEASE_FILE, survey, releaseAnswer, close, facts, SCENARIOS, runRelease } from './release_scenario.mjs'
//   const run = await runRelease({ ...SCENARIOS.clean })
//
// The clerk answers by the command in its prompt: the survey, the release relay
// and the close. The one agent step, retro, answers from its identity line by
// default done; steps['retro'] overrides it.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { runWorkflowFile, surveyConfig, DeadAgentError } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')
const PLUGIN = path.join(ROOT, 'plugins', 'vsdd-factory')
export const RELEASE_FILE = path.join(PLUGIN, 'workflows', 'release.js')

// ---------------------------------------------------------------- the shapes

// The canned config of a release survey: the seven required members of the
// typed survey.config, with the frame's own values beside them (wf-release 3.4).
// `released` empty means the release still runs; the universal profile fills it.
export const config = (extra = {}) => ({
  tier_override: null,
  review_rules: '',
  holdout: { mean_min: 0.85, must_pass_min: 0.6, stddev_max: 0.15 },
  notes: [],
  revise: {},
  guidance: '',
  frame: { released: { version: '', tag: '' }, retro: facts() },
  ...extra,
})

// The cycle's measured facts, the r6 example by hand (wf-release 3.5): two
// perimeters, an open spike beside a settled one, no decision, two steps of
// story that did not end done, and the runs source not measured. The story
// row's eight counts are pairwise distinct (WR-wf-release-6: units 3, passes
// 9, rounds 6, converged 1, open 2, advisory 4, dismissed 5, waived 7), so a
// count read under the wrong name fails. The rows module's facts() answers
// the same shape over the real project of tests/unit/test_wf_release_rows.py.
export function facts(extra = {}) {
  return {
    perimeters: [
      { perimeter: 'story', units: 3, passes: 9, rounds: 6, converged: 1, open: 2, advisory: 4, dismissed: 5, waived: 7 },
      { perimeter: 'verify', units: 1, passes: 1, rounds: 1, converged: 1, open: 0, advisory: 0, dismissed: 0, waived: 0 },
    ],
    runs: [],
    spikes: [ { verdict: 'confirmed', count: 1 }, { verdict: '', count: 1 } ],
    decisions: [],
    failures: [ { workflow: 'story', count: 2 } ],
    not_measured: ['runs'],
    ...extra,
  }
}

// A survey answer valid against schemas/survey.schema.json, release frame.
export const survey = (extra = {}) => ({
  ok: true, error: '', run_id: 'r1', workflow: 'release', subject: '', cycle: 'C-1', scope: 'full',
  project_dir: '/proj', plugin_root: '/plugin', head: 'b0', preconditions: [], done: [], units: [],
  config: config(), limits: {}, leftovers: [], spikes_used: 0, rounds_used: 0, decisions: [], waived: [],
  next: { kind: 'done', command: '', args: {} },
  ...extra,
})

// The published answer of `vsdd release --run <id> --json` (the promise of
// wave-4 ORDER.md 6.1, row 11).
export const releaseAnswer = (extra = {}) => ({
  ok: true, error: '', state: 'published', version: '1.2.3', tag: 'v1.2.3',
  ...extra,
})

// The wall test's marker (r9): the text of a fact, note or version that must
// reach no prompt, label or summary. Alphanumeric and hyphens only, so it
// survives a JSON round-trip byte for byte.
export const WALLED_MARKER = 'hs-release-wall-9'

// ---------------------------------------------------------------- the step table

const stepRows = [
  { re: /^survey$/, agent: 'clerk', relay: true, survey: true },
  { re: /^release$/, agent: 'clerk', relay: true },
  { re: /^retro(-retry\d+)?$/, agent: 'researcher', method: 'retrospective' },
  { re: /^close(-2)?$/, agent: 'clerk', relay: true },
]

const rowFor = (name) => {
  for (const row of stepRows) {
    const m = row.re.exec(name)
    if (m) return { ...row, name }
  }
  return null
}

export const BACKGROUND_SENTENCES =
  'If the call is moved to the background and your task says the command is a job, run the same command again: it re-attaches. ' +
  'Otherwise wait for it, as the notice says.'

// contract(run, override): every call the run made must match its row of 3.3 -
// agent type, method, tier - and a clerk relay carries the relay's prose.
export function contract(run, override = null) {
  const problems = []
  const calls = run.calls || []
  for (const call of calls) {
    const at = `call ${call.label}`
    if (/^spike /.test(call.label || '')) continue // the spike runner's label carries no step name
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
    const prompt = call.prompt || ''
    if (!row.relay) {
      const method = /^Method: (\S+)\./m.exec(prompt)?.[1]
      if (!method) problems.push(`${at}: the prompt names no method`)
      else if (row.method && method !== row.method) {
        problems.push(`${at}: step "${name}" runs method ${method}, not the row's ${row.method}`)
      }
      const methodFile = path.join(PLUGIN, 'methods', `${method}.md`)
      if (!fs.existsSync(methodFile)) problems.push(`${at}: methods/${method}.md is missing`)
      if (fs.existsSync(methodFile)) {
        const text = fs.readFileSync(agentFile, 'utf8')
        const section = text.split('## Method', 2)[1]?.split(/\n## /, 1)[0] || ''
        if (!section.includes(`\`${method}\``)) {
          problems.push(`${at}: agents/${agent}.md does not list the method \`${method}\``)
        }
      }
      // r6: the retrospective's task dictates no closing command.
      if (/Finish by running/.test(prompt)) problems.push(`${at}: the retro brief dictates a closing command`)
    }
    if (row.relay && !prompt.includes(BACKGROUND_SENTENCES)) {
      problems.push(`${at}: the clerk prompt lacks the relay's background sentences`)
    }
  }
  return problems
}

// ---------------------------------------------------------------- the stubs

const clerkAnswer = (sc) => (prompt) => {
  const tail = prompt.split('\n').pop()
  if (/vsdd survey release/.test(tail)) {
    const base = survey()
    return sc.survey ? sc.survey(base) : base
  }
  if (/checkpoint release/.test(tail)) {
    const list = sc.close && sc.close.length ? sc.close : [{ ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } }]
    const c = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' }, ...c }
  }
  if (/\brelease --run /.test(tail)) {
    const list = sc.releases && sc.releases.length ? sc.releases : [releaseAnswer()]
    const r = list.length > 1 ? list.shift() : list[0]
    return { ok: false, error: '', state: '', version: '', tag: '', ...r }
  }
  return { ok: false, error: 'the clerk was asked for an unknown command', state: '', version: '', tag: '', status: '', progress: false, decisions: [], next: { kind: '' } }
}

// ---------------------------------------------------------------- the run

// Run the shipped release.js once. Everything is optional; the defaults give
// the ordinary run: the survey answers unpublished, one release relay answers
// published, the retro step is done, and the close answers done.
// A scenario is never consumed by its run: the sequences are copied.
export async function runRelease(scenario = {}) {
  const sc = {
    ...scenario,
    releases: [...(scenario.releases || [])],
    close: [...(scenario.close || [])],
  }
  const clerk = sc.clerk || clerkAnswer(sc)
  const agents = {
    '*': async (prompt, opts) => {
      if (/^Method: spike\./.test(prompt)) {
        return { ledger_id: 'L1', question: 'why did the wave stall?', verdict: 'confirmed',
          answer: 'the wave stalled in review', method: '', evidence: [], confidence: 1, cached: false }
      }
      const identity = /Return step = ({.*?}) unchanged\./.exec(prompt)
      if (identity) {
        const name = JSON.parse(identity[1]).name
        const over = (sc.steps || {})[name]
        const base = {
          step: JSON.parse(identity[1]), status: 'done', summary: '',
          head: '', gates: [], data: {},
        }
        if (over === undefined) return base
        return typeof over === 'function' ? over(base, prompt) : { ...base, ...over }
      }
      return clerk(prompt)
    },
  }
  const run = await runWorkflowFile(RELEASE_FILE, {
    args: sc.args === undefined ? { cycle: 'C-1' } : sc.args,
    agents,
    maxAgents: sc.maxAgents || 200,
  })
  run.problems = contract(run)
  return run
}

export const scenarioNames = () => Object.keys(SCENARIOS)

// ---------------------------------------------------------------- the scenarios

const CLOSED = (status) => [{ ok: true, error: '', status, progress: true, decisions: [], next: { kind: 'done' } }]
const FAILED_CLOSE = [{ ok: true, error: '', status: 'failed', progress: true, decisions: [], next: { kind: '' } }]
const BLOCKED_CLOSE = [{ ok: true, error: '', status: 'blocked', progress: true, decisions: [], next: { kind: '' } }]
// ORCH-120: a refusing close: ok false, no status, the reason said. Two
// answers of the same refusal, so a script that asks the close again finds the
// refusal again, not an answer.
export const REFUSED_CLOSE = (error) => [
  { ok: false, error, status: '', progress: false, decisions: [], next: { kind: '' } },
  { ok: false, error, status: '', progress: false, decisions: [], next: { kind: '' } },
]

export const SCENARIOS = {
  // r1: row 1: survey, one release relay, the retro step, the close, in order;
  // the close answers done.
  clean: {},
  // r1 (WR-wf-release-6 part 11): row 1 with no argument at all: the survey
  // command of corpus entry wf-release-1, no --cycle on it.
  noArgs: { args: {} },
  // r1: a tier override rides every step after the survey.
  tierOverride: {
    survey: (s) => ({ ...s, config: config({ tier_override: { model: 'opus', effort: 'low' } }) }),
  },
  // r2 row 2: retro=false runs one survey with --cycle and no retro step.
  retroFalse: { args: { retro: 'false', cycle: 'hotfix-1.2.1' } },
  // r3: --repo rides the survey command only when the run was given one.
  repoGiven: { args: { repo: 'api' } },
  // r2: the refusals of 3.1, one per scenario; each accepted twin above or below.
  badRest: { args: 'release the thing', close: BLOCKED_CLOSE },
  // r2 (WR-wf-release-1): a rest of 700 characters, against the 600 cut of M1.
  badRestLong: { args: `release ${'x'.repeat(700)}`, close: BLOCKED_CLOSE },
  badRetro: { args: { retro: 'maybe' }, close: BLOCKED_CLOSE },
  badCycle: { args: { cycle: '../x' }, close: BLOCKED_CLOSE },
  badRepo: { args: { repo: '-x' }, close: BLOCKED_CLOSE },
  // r3: a refused survey is the run's answer, at once, nothing started.
  refusedSurvey: {
    survey: (s) => ({ ...s, ok: false, error: 'decision release@C-1 is open: vsdd decide release@C-1 approve', run_id: '', workflow: 'release' }),
  },
  refusedSurveyLong: {
    survey: (s) => ({ ...s, ok: false, error: 'x'.repeat(900), run_id: '', workflow: 'release' }),
  },
  silentSurvey: {
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'the terminal printed nothing', run_id: '' }),
  },
  surveyNotOnPath: {
    survey: (s) => ({ ...s, ok: false, workflow: '', error: 'vsdd_not_on_path', run_id: '' }),
  },
  unmetNoRun: {
    survey: (s) => ({ ...s, ok: true, run_id: '', preconditions: [{ name: 'release_approved', met: false, detail: 'not approved' }] }),
  },
  openedRunFailure: {
    close: FAILED_CLOSE,
    survey: (s) => ({ ...s, ok: false, error: 'the checkout is dirty mid-run' }),
  },
  unknownLimit: {
    close: FAILED_CLOSE,
    survey: (s) => ({ ...s, limits: { ...s.limits, bogus_limit: 7 } }),
  },
  // noDoneList and badTier have no scenario: the survey schema refuses their
  // stub answers (done is an array of strings, tier_override null or an
  // object with model and effort), so the harness's schema check refuses
  // them before release.js's own guards could (WR-wf-release-6 part 10).
  frameMissing: { close: FAILED_CLOSE, survey: (s) => ({ ...s, config: surveyConfig({}) }) },
  releasedNoObject: { close: FAILED_CLOSE, survey: (s) => ({ ...s, config: config({ frame: { released: 'yes' } }) }) },
  versionNoString: {
    close: FAILED_CLOSE,
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: 3, tag: '' }, retro: {} } }) }),
  },
  // r4: the survey names the release published: no relay, the retro runs.
  published: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: '9.9.9', tag: 'v9.9.9' }, retro: facts() } }) }),
  },
  // r4: done holds retro: survey and close alone.
  retroAlreadyDone: {
    survey: (s) => ({ ...s, done: ['retro'], config: config({ frame: { released: { version: '9.9.9', tag: 'v9.9.9' }, retro: facts() } }) }),
  },
  // r5: ok false with a hub member's line, whole; and the tool missing.
  okFalse: {
    close: BLOCKED_CLOSE,
    releases: [releaseAnswer({ ok: false, error: 'web: the tag v1.2.3 already exists', state: '', version: '', tag: '' })],
  },
  okFalseNoError: {
    close: BLOCKED_CLOSE,
    releases: [releaseAnswer({ ok: false, error: '', state: '', version: '', tag: '' })],
  },
  releaseNotOnPath: {
    close: BLOCKED_CLOSE,
    releases: [releaseAnswer({ ok: false, error: 'vsdd_not_on_path', state: '', version: '', tag: '' })],
  },
  awaitingMerge: {
    close: CLOSED('partial'),
    releases: [releaseAnswer({ state: 'awaiting_merge', version: '', tag: '' })],
  },
  stateEmpty: { close: FAILED_CLOSE, releases: [releaseAnswer({ state: '', version: '', tag: '' })] },
  stateWeird: { close: FAILED_CLOSE, releases: [releaseAnswer({ state: 'weird', version: '', tag: '' })] },
  clerkDeadTwice: {
    close: BLOCKED_CLOSE,
    // A dead clerk twice: relay() answers the schema's empty object, the
    // failure said (u14 of universal.test.mjs).
    clerk: () => { throw new DeadAgentError() },
  },
  // r7: the retro step cannot write: blocked, yet the cycle closes done.
  retroNotWritten: {
    steps: { retro: (r) => ({ ...r, status: 'blocked', summary: 'no research directory' }) },
  },
  // r7 (WR-wf-release-8): the researcher dead twice: the step answers the
  // agent limit's own failure, and its summary's full stop is not doubled.
  retroAgentDead: {
    steps: { retro: () => null },
  },
  // r7 (WR-wf-release-6 part 11): the agent limit spent before the retro
  // starts: the survey and the release relay have spent the two agents.
  agentBudget: {
    survey: (s) => ({ ...s, limits: { ...s.limits, agents: 2 } }),
  },
  retroThrows: {
    close: FAILED_CLOSE,
    steps: { retro: () => { throw new Error('the researcher exploded') } },
  },
  spikeAsked: {
    steps: {
      retro: (r) => r.step.attempt === 1
        ? { ...r, status: 'needs_spike', summary: 'need an experiment',
            spike_request: { question: 'why did the wave stall?', why_blocking: 'blocks the retro', kind: 'experiment' } }
        : r,
    },
  },
  // r10: the close answered partial; and silent twice.
  closePartial: { close: CLOSED('partial') },
  // r10 (WR-wf-release-1): M6 with the checkpoint's error of 800 characters,
  // against the 600 cut.
  closePartialLongError: {
    close: [{ ok: true, error: 'y'.repeat(800), status: 'partial', progress: true, decisions: [], next: { kind: '' } }],
  },
  // r10 (WR-wf-release-6 part 8): the close answers needs_human, the person's
  // stop: no M6 is said over it.
  closeNeedsHuman: { close: CLOSED('needs_human') },
  // r10 (ORCH-120): the close silent twice, in the two true shapes of silence:
  // an empty error, and the stamped relay's own lost-answer sentence. The
  // former 'nothing'/'still nothing' were refusals by their shape and are
  // re-spelled here; the assertions over them stand unchanged.
  closeSilentAlways: {
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'The clerk step returned nothing, twice.', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  closeSilentOnce: {
    close: [
      { ok: false, error: 'The clerk step returned nothing, twice.', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } },
    ],
  },
  // r10 (ORCH-120): the close refuses: the measured overlay of the round, a
  // real fault of the checkpoint (a record over its cap), twice over.
  closeRefused: {
    close: REFUSED_CLOSE('the release checkpoint could not finish: release.json is 8088 bytes; the cap is 4000'),
  },
  // r10 (ORCH-120): a refusal whose reason is 700 characters, against the 600 cut.
  closeRefusedLong: { close: REFUSED_CLOSE('z'.repeat(700)) },
  // r10 (ORCH-120): silent once, then a refusal: the refusal is what is kept.
  closeSilentThenRefused: {
    close: [
      { ok: false, error: '', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: false, error: 'checkpoint refused: the lock is held', status: '', progress: false, decisions: [], next: { kind: '' } },
    ],
  },
  // r10 (ORCH-120): the close's tool missing: no second ask, the one remedy.
  closeNotOnPath: {
    close: [
      { ok: false, error: 'vsdd_not_on_path', status: '', progress: false, decisions: [], next: { kind: '' } },
      { ok: true, error: '', status: 'done', progress: true, decisions: [], next: { kind: 'done' } },
    ],
  },
  // r11: the words of 5.4 by hand: a hub's two members, and the unusable forms.
  hubWords: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: 'api-1.3.0 web-2.0.1', tag: 'api-v1.3.0 web-v2.0.1' }, retro: facts() } }) }),
  },
  // r11 (WR-wf-release-6 part 11): the same members' words, from the relay's
  // answer rather than the survey's frame.
  hubWordsRelay: {
    releases: [releaseAnswer({ version: 'api-1.3.0 web-2.0.1', tag: 'api-v1.3.0 web-v2.0.1' })],
  },
  badWords: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: 'a  b', tag: 'v1;2' }, retro: facts() } }) }),
  },
  sixtyFiveWords: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: Array.from({ length: 65 }, (_x, i) => `w${i}`).join(' '), tag: 'v1' }, retro: facts() } }) }),
  },
  // r8: the facts grammar by hand.
  factsOdd: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: '', tag: '' }, retro: {
      perimeters: 'no list',
      runs: [{ workflow: 'story', count: 1 }],
      spikes: [{ verdict: 'confirmed', count: -1 }, { verdict: 'a b', count: 1 }, { verdict: 'confirmed', count: 1.5 },
        { verdict: 'confirmed', count: 2000000 }, { verdict: 'confirmed', count: 1 }],
      decisions: [{ kind: 'release', count: 1 }],
      failures: [{ workflow: 'story', count: 1 }, 'an entry that is no object'],
      not_measured: ['runs', 'hs-release-wall-8', 'decisions'],
    } } }) }),
  },
  factsNoObject: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: '', tag: '' }, retro: 'yesterday' } }) }),
  },
  factsThirteen: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: '', tag: '' }, retro: {
      perimeters: [], runs: [], decisions: [], failures: [],
      spikes: Array.from({ length: 13 }, (_x, i) => ({ verdict: 'confirmed', count: i })),
      not_measured: [],
    } } }) }),
  },
  // r8 (WR-wf-release-6 part 7): a name over 5.4's 40 characters is left out
  // and counted.
  factsNameTooLong: {
    survey: (s) => ({ ...s, config: config({ frame: { released: { version: '', tag: '' }, retro: {
      perimeters: [
        { perimeter: 'a'.repeat(41), units: 1, passes: 1, rounds: 1, converged: 1, open: 0, advisory: 0, dismissed: 0, waived: 0 },
        { perimeter: 'ok', units: 1, passes: 1, rounds: 1, converged: 1, open: 0, advisory: 0, dismissed: 0, waived: 0 },
      ],
      runs: [], spikes: [], decisions: [], failures: [], not_measured: [],
    } } }) }),
  },
  // r9: the wall test's scenario: a marker in every text the script reads but
  // must not repeat - an extra key of retro, a perimeter's name, not_measured,
  // released.version (in a form that is not words) and the survey's notes.
  walledFacts: {
    survey: (s) => ({ ...s, config: config({
      notes: [`${WALLED_MARKER} in the notes`],
      frame: {
        released: { version: `${WALLED_MARKER}; drop`, tag: 'v9.0.0' },
        retro: {
          perimeters: [{ perimeter: 'story', units: 1, passes: 1, rounds: 1, converged: 1, open: 0, advisory: 0, dismissed: 0, waived: 0 },
            { perimeter: `${WALLED_MARKER} x`, units: 1, passes: 1, rounds: 1, converged: 1, open: 0, advisory: 0, dismissed: 0, waived: 0 }],
          runs: [{ workflow: 'story', count: 1 }],
          spikes: [{ verdict: 'confirmed', count: 1 }],
          decisions: [],
          failures: [{ workflow: 'story', count: 1 }],
          not_measured: ['runs', WALLED_MARKER],
          extra_key: `${WALLED_MARKER} in an extra key`,
        },
      },
    }) }),
  },
  awkwardIds: {
    // A cycle id with awkward characters in the survey's answer rides as text
    // only where a person's word already was; the answer's cycle is printed
    // 'not shown', and no command grows one.
    survey: (s) => ({ ...s, cycle: "C café *l'atest", config: config({ frame: { released: { version: '1.0.0', tag: 'v1.0.0' }, retro: facts() } }) }),
  },
  noNext: {
    survey: (s) => ({ ...s, next: undefined }),
  },
}

// The common run of the universal tests: the documented text and object give
// the same survey command (u12), and the survey names the release published, so
// the universal run is survey, retro, close (RW P1).
export const UNIVERSAL = {
  args: { cycle: 'c-1' },
  text: 'cycle=c-1',
  survey: (s) => ({ ...s, config: config({ frame: { released: { version: '1.0.0', tag: 'v1.0.0' }, retro: facts() } }) }),
}

// ---------------------------------------------------------------- the dump form

// dump <name> [<overlay file>]: run one scenario and print on stdout the
// object the cross tests and the lint's p3 feed to their readers: {result,
// error, calls, prompts}. Calls carry agent_type and the step result. The
// optional file is read, never written: a JSON object holding any of
// `survey`, `release` and `close` (wf-release.md 3.6), with `survey` laid
// over the scenario's survey answer, `release` over the one answer the
// release relay reads, and `close` as the close list.
const dump = async (name, overlayFile) => {
  const overlay = overlayFile ? JSON.parse(fs.readFileSync(overlayFile, 'utf8')) : {}
  const base = SCENARIOS[name] || {}
  const scenario = {
    ...base,
    survey: (s) => ({ ...(base.survey ? base.survey(s) : s), ...(overlay.survey || {}) }),
    releases: overlay.release ? [...(base.releases || []), releaseAnswer(overlay.release)] : [...(base.releases || [])],
    close: overlay.close || base.close,
  }
  const run = await runRelease(scenario)
  const payload = {
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
    calls: (run.calls || []).filter((c) => c.result && c.result.step).map((c) => ({ agent_type: c.agentType, result: c.result })),
    prompts: (run.calls || []).map((c) => c.prompt || ''),
  }
  process.stdout.write(`${JSON.stringify(payload)}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const name = process.argv[2] === 'dump' ? process.argv[3] : null
  const overlay = process.argv[2] === 'dump' ? process.argv[4] : null
  if (!name) {
    process.stderr.write('usage: node release_scenario.mjs dump <scenario name> [<overlay file>]\n')
    process.exit(2)
  }
  await dump(name, overlay)
}
