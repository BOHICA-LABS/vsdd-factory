// The flag scenario harness: runs the eight scenarios of the brief (package F4; plan
// widen/wave-6/flags-duties-b.md 3.4) through the shipped workflow scripts, unedited. Node
// built-ins only; see flag.test.mjs for the `fs` tests and tests/unit/test_flags_duties_real.py
// for the `rl` measurements through the real tool.
//
//   import { FLAG_SCENARIOS, runFlag } from './flag_scenario.mjs'
//   const run = await runFlag('moved')
//
// A scenario is two halves tied by `dump` (plan D3): `fs` asserts the script's path on canned
// answers through the script's own scenario module (runStory, runPlan, runSpec, runFeature,
// runMaintain); `rl` shows the real tool prints those answers, feeding its output back as the
// overlay. A canned delivery answer is never written here in full: the script's own default
// answers the delivery, so `team-delivery`'s `hand_items` key costs this file no line.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { unit as storyUnit } from './story_scenario.mjs'
import { gate as planGate } from './plan_scenario.mjs'
import { routeResult, storyUnit as featureStoryUnit } from './feature_scenario.mjs'
import { newfix as maintainNewfix, unit as maintainUnit } from './maintain_scenario.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
export const ROOT = path.resolve(HERE, '..', '..')

// The readiness need of a routed child story, in the shape the route gate prints.
const need = (name, kind = 'chore', method = 'repo-setup') => ({ need: name, kind, method, repo: '', depends_on: [] })

// The finding key of the canned worlds' removal: the one the real sweep measures for
// checkout_v2 (rl::removalHuman measures the checkout_v2 world, whose flag is the
// scenario's own; rl::removal_auto measures the removeme world and spells the key for
// the scenario's, the checkout_v2 auto world itself waiting on the bare-key refusal of
// lifecycle's cleanup, co-final-product-168-C1-3). The key carries the raw key at its
// stem and no trailing colon — the colon of M4's line is the format's.
const REMOVAL_FINDING_KEY = 'code:.factory/stories/flags/checkout_v2.md:sweep/flags.remove-due'

// The runner of each script: the scenario module's own exported run function.
const RUNNERS = {
  story: () => import('./story_scenario.mjs'),
  plan: () => import('./plan_scenario.mjs'),
  spec: () => import('./spec_scenario.mjs'),
  feature: () => import('./feature_scenario.mjs'),
  maintain: () => import('./maintain_scenario.mjs'),
}

const DEFECT = { path: 'tests/test_checkout_flags.py', test: 'test_bill', reason: 'asserts the behaviour the on state replaces' }

// M4's line, as the real `story new-fix --maintain` prints it for the flag of the canned
// worlds (rl::removalHuman measures the checkout_v2 world; the shape is the finding's key,
// the person's remedy words and the maintain command, and the decision's stem keeps the
// key's underscore — lifecycle's unit_of).
const M4_REMOVAL = `finding ${REMOVAL_FINDING_KEY}:`
  + ' removing flag checkout_v2 waits for a person:'
  + ' vsdd decide merge.flag-checkout_v2 approve, then /vsdd-factory:maintain'

// ---------------------------------------------------------------- the eight scenarios

// Every entry names its `toolJson`: the canned answers that are the real tool's own JSON, which
// the `rl` half runs through `bin/vsdd`, feeds back as the overlay of `dump <name> <file>`, and
// ties key for key (plan D3; WR-flags-duties-b-4). An answer left out is the script's own word,
// and no `rl` test feeds a stand-in back for it. Every canned relay of a dictated vsdd command is
// named here or in `owed`, which names the unit whose landing settles the answer's shape
// (`approval`'s close: `flags-approve`; the feature survey's units: a unit still to come, or
// the close-out — a feature world whose survey can answer one). The story units' `blocked`
// and `dirty` cells are the tool's own, measured in the story worlds on 2026-12-07 at the
// state rl surveys them (the not-blocked shape `{ decision: '', kind: '', open: false }` and
// the dirty worktree after the gates), which the scenario's unit carries so rl's
// differential unit tie compares them. The relays are no hand list: `fs::names`
// (flag.test.mjs) derives them from the run itself — each top-level canned key but `steps` and
// `coverage` is deleted, the reduced run is laid beside the full run's, and a key whose deletion
// changes a clerk call's answer is the answer of that clerk's relay — and holds every relay key
// the scenario carries against `toolJson` and `owed` (WR-flags-duties-b-4, fourth round).
const toolJsonOf = (keys) => keys

export const FLAG_SCENARIOS = {
  // The moved test (d31-fix-2-C1-2's part, held by `flags-story`): the implementer stops on a
  // frozen test the on state breaks, the test-writer answers (the report rides in its prompt),
  // the second implement pass runs, and the review marks the flag item checked. A moved test
  // left `not_checkable` is never covered, so the run never reaches a delivery.
  moved: {
    script: 'story',
    // The survey's unit answer is the clerk relay of the dictated
    // `vsdd survey story`, and it is the real tool's own JSON: rl::moved
    // holds the canned unit equal to the real survey's unit (measured on
    // 2026-12-07: a fix story, medium, regression-test and fix-findings,
    // guidance empty, no fixes, these review items).
    toolJson: toolJsonOf(['unit']),
    scenario: {
      unit: storyUnit({ kind: 'fix', tests_method: 'regression-test',
                        impl_method: 'fix-findings',
                        blocked: { decision: '', kind: '', open: false },
                        dirty: true,
                        review_items: ['flag-off:checkout_v2'] }),
      steps: {
        implement: (r) => ({
          ...r, status: 'blocked', summary: 'the frozen test test_bill asserts the old total', gates: [], head: '',
          data: { test_defects: [DEFECT] },
        }),
      },
      coverage: {
        'review-adversary-l1-p1': [
          { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
          { item: 'flag-off:checkout_v2', state: 'checked', note: 'the off criterion is shown' },
        ],
      },
    },
  },

  // F-REQUIRE at the plan gate: the schedule fails on a story the flag setting wants behind a
  // flag, the story-writer's fix step carries what the gate printed, and the gate passes.
  required: {
    script: 'plan',
    toolJson: toolJsonOf(['schedules']),
    scenario: {
      schedules: [
        planGate(1, {
          passed: false,
          failures: ['S-1.01 must ship behind a flag (flags.require is high-risk): name one in flag, or give flag_exempt: <reason>'],
        }),
        planGate(2),
      ],
      steps: { 'schedule-fix-1': (r) => r },
    },
  },

  // F-APPROVE (a person's plain approval of the proposed flag system): the close answers
  // needs_human with the `spec` decision in it, as the script returns it. The close is a relay of
  // the dictated `checkpoint spec`, and it is the real tool's own JSON, measured at the meeting
  // where `flags-approve` landed (rl::approval ties it key for key).
  approval: {
    script: 'spec',
    toolJson: toolJsonOf(['close']),
    scenario: {
      close: [{
        ok: true, error: '', status: 'needs_human', progress: true,
        decisions: [{ id: 'spec', kind: 'spec', summary: 'the specification is ready to approve' }],
        sync: null, not_pushed: [], uncommitted: [],
        next: { kind: 'human', command: '', args: { reason: 'the decisions: spec', decisions: ['spec'] } },
      }],
    },
  },

  // The turn-on story: the route answers trivial, the one child story runs and delivers, and
  // the feature run is done. The route answer is the real `feature route --run`'s JSON, its
  // readiness the trivial row's own work (`need('story', ...)`, rl::enable measures it).
  enable: {
    script: 'feature',
    toolJson: toolJsonOf(['routes']),
    // The survey's units answer is the clerk relay of the dictated
    // `vsdd survey feature`; its shape stays owed — no unit measures it
    // yet: in this route world the dictated survey of the queued change
    // request answers the queue's word (measured 2026-12-07: `queued:
    // CR-001 starts when cycle c-1 closes`, rl::enable), and a feature
    // world whose survey can answer a unit is a unit still to come, or
    // the close-out.
    owed: { units: 'a feature world whose survey answers a unit (a unit still to come, or the close-out)' },
    scenario: {
      routes: [routeResult({
        route: 'trivial',
        readiness: [need('story', 'feature', '')],
      })],
      units: [featureStoryUnit('S-1.01', { review_items: ['flag-off:checkout_v2'] })],
    },
  },

  // The turn-on story refused while a `pending` test remains: the implementer stops with no
  // test defects of its own, so no review and no delivery run. The survey's unit answer and
  // the close are the clerk relays of the dictated `vsdd survey story` and `checkpoint story`,
  // and both are the real tool's own JSON: at this state the real checkpoint answers
  // `partial` with the wave's next and no decision (measured 2026-12-07), the run returns its
  // word (D1), and the survey's unit is the measured fix unit (WR-flags-duties-b-4).
  enablePending: {
    script: 'story',
    toolJson: toolJsonOf(['unit', 'close']),
    scenario: {
      unit: storyUnit({ kind: 'fix', tests_method: 'regression-test',
                        impl_method: 'fix-findings',
                        blocked: { decision: '', kind: '', open: false },
                        dirty: true,
                        review_items: ['flag-off:checkout_v2'] }),
      steps: {
        implement: (r) => ({
          ...r, status: 'blocked', summary: 'test_delay__flag_pending_checkout_v2 asserts behaviour the flag does not provide yet', gates: [], head: '',
        }),
      },
      close: [{
        ok: true, error: '', status: 'partial', progress: true, decisions: [],
        sync: null, not_pushed: [], uncommitted: [],
        next: { kind: 'workflow', command: 'wave', args: {} },
      }],
    },
  },

  // The removal that waits for a person: the real new-fix answers `ok: false` with M4's line
  // (`flags-lifecycle`'s removal finding, measured by rl::removalHuman), so the run blocks at
  // the Fixes stage with that line as its summary, and no child runs. The close is the relay of
  // the dictated `checkpoint maintain`, whose needs_human answer — measured the same way —
  // carries the merge.flag-<stem> decision with the summary the tool prints,
  // `remove flag <key>: ...` (flags-lifecycle's lifecycle.py).
  removalHuman: {
    script: 'maintain',
    toolJson: toolJsonOf(['fixes', 'close']),
    scenario: {
      fixes: [maintainNewfix({
        ok: false,
        error: M4_REMOVAL,
        units: [],
      })],
      close: [{
        ok: true, error: '', status: 'needs_human', progress: true,
        decisions: [{ id: 'merge.flag-checkout_v2', kind: 'merge', summary: 'remove flag checkout_v2: is it on for everyone?' }],
        next: { kind: '' },
      }],
    },
  },

  // The removal that does not wait: the new-fix answer carries the unit the tool's cleanup
  // writes for a removal — the review item, the finding key as the fixes array, the medium
  // criticality — one child runs, done. rl::removal_auto ties the unit key for key, the
  // key spelled from the removeme world to this scenario's flag — only the key: no
  // decision stem enters a cleanup unit (WR-flags-duties-b-4).
  removalAuto: {
    script: 'maintain',
    toolJson: toolJsonOf(['fixes']),
    scenario: {
      fixes: [maintainNewfix({ units: [maintainUnit('S-9.01', {
        review_items: ['flag-removed:checkout_v2'],
        fixes: [REMOVAL_FINDING_KEY],
        criticality: 'medium',
      })] })],
    },
  },

  // The withdrawal: a fix story with flag_change: withdraw, its `flag-removed:<k>` item marked
  // checked; an unmarked item is no delivery. The survey's unit answer is the clerk relay of
  // the dictated `vsdd survey story`, and it is the real tool's own JSON: rl::withdraw holds
  // the canned unit equal to the real survey's unit, measured in the world itself
  // (WR-flags-duties-b-4).
  withdraw: {
    script: 'story',
    toolJson: toolJsonOf(['unit']),
    scenario: {
      unit: storyUnit({ kind: 'fix', tests_method: 'regression-test', impl_method: 'fix-findings',
                        blocked: { decision: '', kind: '', open: false },
                        dirty: true,
                        review_items: ['flag-removed:checkout_v2'] }),
      coverage: {
        'review-adversary-l1-p1': [
          { item: 'AC-1', state: 'checked', note: 'ok' }, { item: 'AC-2', state: 'checked', note: 'ok' },
          { item: 'flag-removed:checkout_v2', state: 'checked', note: 'no read and no test is left' },
        ],
      },
    },
  },
}

export const scenarioNames = () => Object.keys(FLAG_SCENARIOS)

// ---------------------------------------------------------------- the run

// Run one scenario through its script's own scenario module. `overlay` is laid over the canned
// scenario: at the top level a key of the overlay replaces the canned key whole, but the
// `steps` and `coverage` keys are merged per row, so a test may name one step's answer or one
// pass's coverage and keep the rest of the canned shape; a name FLAG_SCENARIOS does not hold
// throws, naming the names (plan 5.1).
export async function runFlag(name, overlay = {}) {
  const row = FLAG_SCENARIOS[name]
  if (!row) {
    throw new Error(`no flag scenario "${name}"; the scenarios are: ${Object.keys(FLAG_SCENARIOS).join(', ')}`)
  }
  const load = RUNNERS[row.script]
  if (!load) throw new Error(`no scenario module for script "${row.script}"`)
  const mod = await load()
  const runFn = {
    story: mod.runStory, plan: mod.runPlan, spec: mod.runSpec,
    feature: mod.runFeature, maintain: mod.runMaintain,
  }[row.script]
  if (!runFn) throw new Error(`the ${row.script} scenario module exports no run function`)
  const scenario = { ...row.scenario }
  for (const [key, value] of Object.entries(overlay)) {
    const merged = (key === 'steps' || key === 'coverage')
      && scenario[key] && typeof scenario[key] === 'object'
      && value && typeof value === 'object'
    scenario[key] = merged ? { ...scenario[key], ...value } : value
  }
  return runFn(scenario)
}

// ---------------------------------------------------------------- the dump form

// dump <name> [<file>]: run one scenario and print `{script, calls, result, error}` - the shape
// `rl` ties its measurements to (plan D3). The optional file holds a JSON object laid over the
// scenario, as runFlag's overlay is.
const dump = async (name, overlayFile) => {
  const overlay = overlayFile ? JSON.parse(fs.readFileSync(overlayFile, 'utf8')) : {}
  const row = FLAG_SCENARIOS[name]
  const run = await runFlag(name, overlay)
  process.stdout.write(`${JSON.stringify({
    script: row ? row.script : '',
    calls: (run.calls || []).map((c) => ({ agent_type: c.agentType, label: c.label, prompt: c.prompt, result: c.result })),
    result: run.result,
    error: run.error ? String(run.error && run.error.message || run.error) : null,
  })}\n`)
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const name = process.argv[2] === 'dump' ? process.argv[3] : null
  if (!name) {
    process.stderr.write('usage: node flag_scenario.mjs dump <scenario name> [<overlay file>]\n')
    process.exit(2)
  }
  await dump(name, process.argv[4])
}
