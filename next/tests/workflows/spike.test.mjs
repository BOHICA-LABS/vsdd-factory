// The spike workflow's own tests (plan widen/wave-3/wf-spike-discover.md 7, the `sp::` rows).
// Run: node --test tests/workflows/spike.test.mjs

import fs from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'

import { runSpikeWorkflow, SCENARIOS, SPIKE_FILE, contract, UNIVERSAL } from './spike_scenario.mjs'

const run = async (scenario) => runSpikeWorkflow({ ...SCENARIOS.quick, ...scenario })

const clerkCommands = (r, kind) => r.calls
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && (kind ? c.label.includes(kind) : true))
  .map((c) => c.prompt.split('\n').pop())

const runnerCalls = (r) => r.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner')

// ---------------------------------------------------------------- sp::quick, sp::forms

test('sp::quick: row Q runs the survey, one isolated runner on its tier, and the close', async () => {
  const r = await run({})
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  const survey = clerkCommands(r, 'survey')[0]
  assert.equal(survey, 'vsdd survey spike --question-uri q --json')
  const runner = runnerCalls(r)[0]
  assert.equal(runner.result.ledger_id, 'SP-001')
  // The First run command is exact: no --step on the person's spike, --ref integration defaulted.
  assert.ok(
    runner.prompt.includes('First run: vsdd -C /proj spike open --run r1 --ref integration --json'),
    runner.prompt,
  )
  // The runner is isolated and on its own tier (the planner tier of the roster).
  assert.equal(runner.isolation, 'worktree')
  assert.equal(runner.model, 'fable')
  assert.equal(runner.effort, 'xhigh')
  // The close carries the survey's project directory.
  assert.match(clerkCommands(r, 'close')[0], /^vsdd -C \/proj checkpoint spike --run r1 --json$/)
  // The status is the finding's (D2), the counters speak.
  assert.equal(r.result.status, 'done')
  assert.equal(r.result.finding.verdict, 'confirmed')
  assert.equal(r.result.counts.agents, 3)
  assert.equal(r.result.counts.spikes, 1)
})

test('sp::quick: the text form and the object form give the same calls', async () => {
  const asText = await runSpikeWorkflow({ args: 'q' })
  const asObject = await runSpikeWorkflow({ args: { question: 'q' } })
  assert.deepEqual(clerkCommands(asText, 'survey'), clerkCommands(asObject, 'survey'))
  assert.equal(asText.result.status, asObject.result.status)
})

test('sp::forms: kind and ref reach the runner prompt, an owned key=value word stays a question', async () => {
  const research = await run({ args: { question: 'q', kind: 'research' } })
  assert.ok(research.calls[1].prompt.includes('Suggested method: desk research'), research.calls[1].prompt)
  const experiment = await run({ args: { question: 'q', kind: 'experiment' } })
  assert.ok(experiment.calls[1].prompt.includes('Suggested method: an experiment'))
  const ref = await run({ args: { question: 'q', ref: 'head-1' } })
  assert.ok(ref.calls[1].prompt.includes('spike open --run r1 --ref head-1 --json'), ref.calls[1].prompt)
  // A word the workflow does not own stays in the question, one token, and decodes back.
  const unowned = await run({ args: { question: 'probe timeout=30' } })
  const line = clerkCommands(unowned, 'survey')[0]
  assert.match(line, /--question-uri probe%20timeout%3D30(?![\w%])/)
  assert.equal(decodeURIComponent(/--question-uri (\S+)/.exec(line)[1]), 'probe timeout=30')
})

test('sp::encoded: quotes, dollars, brackets and accents ride the survey percent-encoded', async () => {
  const TEXT = 'fix (the) parser\'s *bug*! $ ` \\ & | <> \n; drop "last" row é'
  const r = await run({ args: { question: TEXT } })
  const line = clerkCommands(r, 'survey')[0]
  const token = /--question-uri (\S+)/.exec(line)[1]
  assert.match(token, /^[A-Za-z0-9%._~-]+$/, 'the raw text reached the command line')
  assert.equal(decodeURIComponent(token), TEXT)
})

// ---------------------------------------------------------------- sp::open, sp::close

test('sp::open: row O wires the named open through the prelude, schema with answer required', async () => {
  const r = await run({ args: { open: 'bench', question: 'how fast is the bench' } })
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  const survey = clerkCommands(r, 'survey')[0]
  assert.equal(survey, 'vsdd survey spike --subject bench --question-uri how%20fast%20is%20the%20bench --json')
  const runner = runnerCalls(r)[0]
  assert.ok(runner.prompt.includes('Named spike bench. Mission, or what to do in this session: how fast is the bench'), runner.prompt)
  // --ref rides only when it was given (3.1, row O).
  assert.ok(runner.prompt.includes('First run: vsdd -C /proj spike open --name bench --run r1 --json'), runner.prompt)
  assert.ok(runner.prompt.includes('--increment'), runner.prompt)
  // The named form's schema is S_SPIKE_FINDING with answer required, and the label is the named one.
  assert.equal(runner.schema.required.join(), 'answer')
  assert.equal(runner.label, 'spike open bench')
  // The result names the spike and carries the ledger's answer and next action.
  assert.equal(r.result.subject, 'bench')
  assert.equal(r.result.status, 'done')
  assert.ok(r.result.summary.startsWith('Named spike bench: '), r.result.summary)
  assert.ok(r.result.summary.includes('Next: '), r.result.summary)
})

test('sp::open: --ref rides the First run line when it was given', async () => {
  const r = await run({ args: { open: 'bench', question: 'm', ref: 'head-2' } })
  assert.ok(runnerCalls(r)[0].prompt.includes(' --ref head-2 --json'))
})

test('sp::close: row C closes through the prelude and the tool', async () => {
  const r = await run({ args: { close: 'bench' }, finding: { ledger_id: 'SP-002', verdict: 'answered', answer: 'the final finding' } })
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  const survey = clerkCommands(r, 'survey')[0]
  assert.equal(survey, 'vsdd survey spike --subject bench --question-uri close%20bench --json')
  const runner = runnerCalls(r)[0]
  assert.ok(runner.prompt.includes('Close the named spike bench.'), runner.prompt)
  assert.ok(runner.prompt.includes('spike close --name bench --json-file <that file>'), runner.prompt)
  assert.equal(runner.label, 'spike close bench')
  // The close keeps the whole S_SPIKE_FINDING: its required list still asks the verdict.
  assert.equal(runner.schema.required.length, 8)
  assert.equal(runner.schema.required.includes('verdict'), true)
  assert.equal(r.result.status, 'done')
  assert.equal(r.result.summary, 'answered: the final finding')
})

test('sp::open_increment: a named increment with no ledger id is the recorded answer, not silence', async () => {
  // The named open's schema requires answer alone (D4); the increment's result is
  // {answer, follow_up} exactly, and the run is done with the ledger's state.
  const r = await runSpikeWorkflow(SCENARIOS.openIncrement)
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  assert.equal(r.result.status, 'done')
  assert.equal(r.result.progress, true)
  assert.equal(r.result.summary, 'Named spike bench: the ledger state after one increment Next: measure the tail')
  assert.deepEqual(
    { answer: r.result.finding.answer, follow_up: r.result.finding.follow_up },
    { answer: 'the ledger state after one increment', follow_up: 'measure the tail' },
  )
})

test('sp::close_unopened: the built refusal message is asserted, not the plan paraphrase', async () => {
  const r = await runSpikeWorkflow({ ...SCENARIOS.closeUnopened })
  assert.equal(r.result.status, 'blocked')
  assert.equal(r.result.finding.verdict, 'refused')
  assert.equal(
    r.result.finding.answer,
    "no named spike ghost was open; this call's empty one is closed",
    'the built M6 message, from the prelude line, not the plan paraphrase',
  )
  // The blocked end carries ORCH-765's sentence: the next step the result's
  // next already holds asks a person.
  assert.equal(
    r.result.summary,
    "no named spike ghost was open; this call's empty one is closed"
    + ' The run stopped before its end: the next step asks a person; read no record of the run.',
  )
  // The prompt's own close line carries the built message too: rewording the prelude's
  // M6 line in a scratch copy of the stamped script fails this test.
  const runner = runnerCalls(r)[0]
  assert.equal(runner.label, 'spike close ghost')
  assert.ok(
    runner.prompt.includes("close it with the command below and a \"refused\" finding whose answer is \"no named spike ghost was open; this call's empty one is closed\""),
    runner.prompt,
  )
})

// ---------------------------------------------------------------- sp::usage, sp::remedies

test('sp::usage: every refusal is blocked with its message, and no agent runs', async () => {
  const cases = [
    [SCENARIOS.usageNone, 'Give one question:'],
    [SCENARIOS.usageOpenNoMission, 'A named spike needs its mission'],
    [SCENARIOS.usageOpenAndClose, 'Give one question:'],
    [SCENARIOS.usageBadName, '"../x" is not a spike name'],
    [SCENARIOS.usageBadKind, 'kind is "experiment" or "research", not "poll".'],
    [SCENARIOS.bareOpen, 'A named spike needs its mission'],
    [SCENARIOS.openNumeric, 'Give one question:'],
    [SCENARIOS.kindConstructor, 'kind is "experiment" or "research", not "constructor".'],
    [SCENARIOS.bareSeparator, 'A named spike needs its mission'],
    [SCENARIOS.repoUnsafe, "'repo' is a repository name:"],
    [SCENARIOS.refUnsafe, "'ref' is a commit or branch name:"],
    // The typed grammar's case 1 (WR-wf-spike-discover-8): a number for open or close.
    [SCENARIOS.openNumber, 'Give one question:'],
    [SCENARIOS.closeNumber, 'Give one question:'],
    // A climb that passes the safe shape is refused still: the ingest.js rule (WR-wf-spike-discover-9).
    [SCENARIOS.repoDotDot, "'repo' is a repository name:"],
  ]
  for (const [scenario, message] of cases) {
    const r = await runSpikeWorkflow(scenario)
    assert.equal(r.calls.length, 0, `${message}: an agent ran on a usage refusal`)
    assert.equal(r.result.status, 'blocked', message)
    assert.ok(r.result.summary.startsWith(message), `${message}: got ${r.result.summary}`)
    assert.equal(r.result.finding, null)
  }
})

test('sp::usage: "open telemetry overhead" is a question, and the remedies commands route', async () => {
  const r = await runSpikeWorkflow(SCENARIOS.questionLooksLikeOpen)
  assert.equal(r.result.status, 'done')
  assert.equal(clerkCommands(r, 'survey')[0], 'vsdd survey spike --question-uri open%20telemetry%20overhead --json')

  // sp::remedies: each command a message names routes as the message says, as far as the survey.
  const remedies = [
    ['/vsdd-factory:spike what slows the boot', 'vsdd survey spike --question-uri what%20slows%20the%20boot --json'],
    ['/vsdd-factory:spike open cache -- look under the hood', 'vsdd survey spike --subject cache --question-uri look%20under%20the%20hood --json'],
    ['/vsdd-factory:spike close cache', 'vsdd survey spike --subject cache --question-uri close%20cache --json'],
  ]
  for (const [command, want] of remedies) {
    const r2 = await runSpikeWorkflow({ args: command.replace('/vsdd-factory:spike ', '') })
    assert.equal(clerkCommands(r2, 'survey')[0], want, command)
  }
})

// ---------------------------------------------------------------- the status keys, every path

test('sp::keys: the result carries the promised keys and types on every path', async () => {
  for (const name of ['quick', 'cached', 'refused', 'dead', 'closeUnopened', 'surveyRefused', 'unknownLimit', 'closeSilentTwice', 'closeLostNull', 'closeNotOnPath', 'closeRefused', 'closeRefusedTwice']) {
    const r = await runSpikeWorkflow(SCENARIOS[name])
    const x = r.result
    assert.equal(typeof x.workflow, 'string', name)
    assert.equal(typeof x.subject, 'string', name)
    assert.equal(typeof x.status, 'string', name)
    assert.ok(['done', 'blocked', 'failed', 'partial', 'needs_human', ''].includes(x.status), `${name}: ${x.status}`)
    assert.equal(typeof x.summary, 'string', name)
    assert.ok(x.summary.length <= 600, name)
    assert.equal(typeof x.progress, 'boolean', name)
    assert.ok(Array.isArray(x.decisions), name)
    assert.equal(typeof x.next, 'object', name)
    assert.equal(typeof x.counts.agents, 'number', name)
    assert.equal(typeof x.counts.spikes, 'number', name)
  }
})

test('sp::cached and sp::refused: the status is the finding\'s (D2)', async () => {
  const cached = await run({ finding: { cached: true, ledger_id: 'SP-009' } })
  assert.equal(cached.result.status, 'done')
  assert.equal(cached.result.summary, 'confirmed (from the ledger): it holds')
  assert.equal(cached.result.finding.cached, true)
  const refused = await run({ finding: { ledger_id: '', verdict: 'refused', answer: 'no_asker: nobody', cached: false } })
  assert.equal(refused.result.status, 'blocked')
  // The blocked end carries ORCH-765's sentence: the next step the result's
  // next already holds asks a person.
  assert.equal(refused.result.summary, 'no_asker: nobody The run stopped before its end: the next step asks a person; read no record of the run.')
  assert.equal(refused.result.finding.verdict, 'refused')
})

test('sp::dead: a runner that returns nothing closes the run failed', async () => {
  const r = await runSpikeWorkflow(SCENARIOS.dead)
  assert.equal(r.result.status, 'failed')
  assert.match(clerkCommands(r, 'close')[0], /--outcome failed/)
})

test('sp::throws: a thrown runner is caught, closed failed, its error named', async () => {
  const r = await runSpikeWorkflow(SCENARIOS.throwingRunner)
  assert.equal(r.result.status, 'failed')
  assert.ok(r.result.summary.includes('exploded'), r.result.summary)
  assert.match(clerkCommands(r, 'close')[0], /--outcome failed/)
})

test('sp::close_throws: a throw inside the finding\'s close is caught, closed failed (C1-1)', async () => {
  // The close's first clerk answer is one the schema refuses, so agent() throws inside
  // closeRun(). Awaited, the throw falls to the one catch: the run is closed failed, a
  // second close carries --outcome failed, and the summary names the error. Without the
  // await (B62-close-throw-unawaited) the script rejects after one close call and the run
  // is not closed failed.
  const r = await runSpikeWorkflow(SCENARIOS.throwingClose)
  assert.equal(r.error, null, String(r.error))
  assert.equal(r.result.status, 'failed')
  assert.ok(
    String(r.result.summary).startsWith('The script stopped on an error:'),
    r.result.summary,
  )
  assert.ok(r.result.summary.includes('close.ok: expected a boolean'), r.result.summary)
  const closes = clerkCommands(r, 'close')
  assert.equal(closes.length, 2)
  assert.match(closes[1], /--outcome failed/)
})

// ---------------------------------------------------------------- R2 and 5.1

test('sp::refused_survey: one clerk call, the reason and the survey next passed on', async () => {
  const r = await runSpikeWorkflow(SCENARIOS.surveyRefused)
  assert.equal(r.calls.length, 1, 'a refused survey runs the close on nothing')
  assert.equal(r.result.status, 'blocked')
  assert.equal(r.result.summary, 'the question is over the cap')
  assert.deepEqual(r.result.next, { kind: 'human', command: 'vsdd decide', args: {} })
  const unmet = await runSpikeWorkflow(SCENARIOS.surveyUnmet)
  assert.equal(unmet.result.status, 'blocked')
  assert.ok(unmet.result.summary.includes('initialised'), unmet.result.summary)
})

test('sp::lost_survey: silence twice and not-on-path end at once, with no close', async () => {
  const silent = await runSpikeWorkflow(SCENARIOS.surveySilent)
  assert.equal(silent.result.status, 'blocked')
  assert.equal(silent.calls.length, 2, 'the survey is asked once more, then it ends')
  const notOnPath = await runSpikeWorkflow(SCENARIOS.surveyNotOnPath)
  assert.equal(notOnPath.result.status, 'blocked')
  assert.ok(notOnPath.result.summary.includes('vsdd_not_on_path'), notOnPath.result.summary)
  assert.match(notOnPath.result.summary, /Start a new session/)
})

test('sp::repo: the survey carries --repo when it is a safe name', async () => {
  const r = await run({ args: { question: 'q', repo: 'repob' } })
  assert.ok(clerkCommands(r, 'survey')[0].includes(' --repo repob '), clerkCommands(r, 'survey')[0])
})

test('sp::tier: a misshapen tier_override is blocked and closed; an unknown limit key fails closed', async () => {
  const tier = await runSpikeWorkflow(SCENARIOS.badTierOverride)
  assert.equal(tier.result.status, 'blocked')
  // The dropped member is lost twice at the relay and named (ORCH-205); the
  // survey refused before the run opened, so no close ran to carry --outcome.
  // Guards this row no longer reaches, and why: (a) the script's own tier guard
  // (spike.js, 'The survey answered no usable tier_override; ...') heard the absent key
  // before the relay demanded the member; every value that would trip it now is one the
  // schema's oneOf (typed object or null) refuses at the clerk's own call, so no relayed
  // survey carries one, and the guard stands as defence. (b) The blocked close of the old
  // shape: a relayed loss ends the run before any close, as sp::lost_survey's silence
  // does; the close on a blocked end is still held by sp::refused_survey, which runs the
  // close on nothing without --outcome.
  assert.ok(tier.result.summary.includes("The clerk's relay lost config.tier_override."), tier.result.summary)
  assert.deepEqual(clerkCommands(tier, 'close'), [], 'blocked at the survey, no close ran')
  const limit = await runSpikeWorkflow(SCENARIOS.unknownLimit)
  assert.equal(limit.result.status, 'failed')
  assert.match(clerkCommands(limit, 'close')[0], /--outcome failed/)
})

test('sp::lost_close: a checkpoint silent twice leaves the status and says so', async () => {
  const r = await runSpikeWorkflow(SCENARIOS.closeSilentTwice)
  assert.equal(r.result.status, 'done', 'the status stays the finding\'s')
  assert.ok(r.result.summary.includes('The checkpoint did not answer for run r1.'), r.result.summary)
})

const closeCalls = (r) => r.calls
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && c.label.includes('· close'))
  .map((c) => c.label.replace(' (retry)', ''))
  .filter((label, i, all) => all.indexOf(label) === i)

test('sp::close_refused: the measured pair is one close, its reason said, the status kept', async () => {
  // The reviewer's measured pair (WR-wf-spike-discover-5): a refusal with a real error and
  // no status, then ok with a status. The refusal is an answer: the close is asked exactly
  // once, its reason rides the summary, and the "did not answer" sentence is never said.
  const r = await runSpikeWorkflow(SCENARIOS.closeRefused)
  assert.equal(closeCalls(r).length, 1, 'an answered close is never asked again')
  assert.equal(r.result.status, 'done', 'D2: the checkpoint does not move the finding\'s status')
  assert.ok(
    r.result.summary.includes('the brief .factory/specs/product/brief.md is not readable: missing'),
    r.result.summary,
  )
  assert.ok(!r.result.summary.includes('did not answer'), r.result.summary)
  // The same refusal twice: still one close, the reason said.
  const twice = await runSpikeWorkflow(SCENARIOS.closeRefusedTwice)
  assert.equal(closeCalls(twice).length, 1, 'an answered close is never asked again')
  assert.ok(twice.result.summary.includes('no brief stands at docs/brief.md'), twice.result.summary)
  // A refusal that carries a status: the finding's status still rules (D2), the reason said.
  const partial = await runSpikeWorkflow(SCENARIOS.closeRefusedPartial)
  assert.equal(partial.result.status, 'done')
  assert.equal(closeCalls(partial).length, 1)
  assert.ok(partial.result.summary.includes('the close rule wants the ledger'), partial.result.summary)
})

test('sp::close_classes: every class of close answer, through the real relay (C1-1)', async () => {
  // One classification governs every close path (3.1, D2): silence — the relay's own lost
  // answer or an empty error with no status — is asked once more and named; the missing tool
  // gets its remedy whole; any other answer is terminal, its word after the summary.
  const cases = [
    ['a clerk returning null', SCENARIOS.closeLostNull, { closes: 2, status: 'done', said: 'The checkpoint did not answer for run r1.' }],
    ['an empty json', SCENARIOS.closeSilentTwice, { closes: 2, status: 'done', said: 'The checkpoint did not answer for run r1.' }],
    ['a refusal with status ""', SCENARIOS.closeRefusedTwice, { closes: 1, status: 'done', said: 'no brief stands at docs/brief.md', notSaid: 'did not answer' }],
    ['a refusal with a status', SCENARIOS.closeRefusedPartial, { closes: 1, status: 'done', said: 'the close rule wants the ledger', notSaid: 'did not answer' }],
    ['ok', SCENARIOS.quick, { closes: 1, status: 'done', notSaid: 'did not answer' }],
    ['the measured pair', SCENARIOS.closeRefused, { closes: 1, status: 'done', said: 'is not readable: missing', notSaid: 'did not answer' }],
    ['not on path', SCENARIOS.closeNotOnPath, { closes: 1, status: 'done', said: 'Start a new session and run the command again' }],
  ]
  for (const [name, scenario, want] of cases) {
    const r = await runSpikeWorkflow(scenario)
    assert.equal(closeCalls(r).length, want.closes, `${name}: the close calls`)
    assert.equal(r.result.status, want.status, name)
    if (want.said) assert.ok(r.result.summary.includes(want.said), `${name}: ${r.result.summary}`)
    if (want.notSaid) assert.ok(!r.result.summary.includes(want.notSaid), `${name}: ${r.result.summary}`)
  }
})

// ---------------------------------------------------------------- the walls (u10's exemption)

test("walls::spike: no review runs and no walled text travels under the universal profile", async () => {
  // Universal test 10 exempts a shipped script that reaches no review, held by this wall test
  // on a planted scenario: the walled text rides the question, the runner's prompt carries it,
  // and no clerk's label does (the runner's own unnamed label carries the question slice by
  // the built rule of [[topic:prelude-run-spike]]).
  const r = await run({ args: { question: 'explain how HS-007 walls the holdout' } })
  assert.equal(r.error, null, String(r.error))
  const reviews = r.calls.filter((c) => !c.agentType.endsWith(':clerk') && !c.agentType.endsWith(':spike-runner'))
  assert.deepEqual(reviews, [], 'the spike workflow dispatches no step of its own')
  const runner = runnerCalls(r)[0]
  assert.ok(runner.prompt.includes('HS-007'), 'the planted question reaches the runner prompt')
  assert.ok(runner.label.includes('HS-007'), 'the built unnamed label carries the question slice')
  for (const c of r.calls.filter((x) => x.agentType.endsWith(':clerk'))) {
    assert.ok(!(c.label || '').includes('HS-007'), `${c.label}: the clerk label carries walled scenario text`)
  }
})

// ------------------------------------------------- the close's word kept whole (C2-1, C1-1)

// The missing tool's remedy, read from the script under test: the stamped constant is the
// word the not-on-path close answers with, and the assertion holds it whole at the summary's end.
const REMEDY = (() => {
  const src = fs.readFileSync(SPIKE_FILE, 'utf8')
  const at = src.indexOf('const NOT_ON_PATH_SUMMARY =')
  const chunk = src.slice(at, src.indexOf('const REACH', at))
  return [...chunk.matchAll(/'((?:[^'\\]|\\.)*)'/g)].map((m) => m[1].replace(/\\'/g, "'")).join('')
})()

const SENTENCE = 'The checkpoint did not answer for run r1.'
const REFUSED_20 = 'run r1 is not live'
const REFUSED_200 = 'the close rule wants the ledger entry of this run, and reads no brief at' +
  ' docs/brief.md in the project as the run left it, so the close cannot speak its word'

// Every class of close answer (3.1, D2): an ok close has no word of its own; each other class
// carries one word the summary must end with whole.
const closeFitCases = () => [
  ['ok', [], ''],
  ['refusal 20', [{ ok: false, error: REFUSED_20, status: '' }], REFUSED_20],
  ['refusal 200', [{ ok: false, error: REFUSED_200, status: '' }], REFUSED_200],
  ['not on path', [{ ok: false, error: 'vsdd_not_on_path', status: '' }], REMEDY],
  ['silent twice', [{}, {}], SENTENCE],
]

const assertFitted = (summary, word, want, at) => {
  assert.ok(summary.length <= 600, `${at}: ${summary.length} characters: ${summary}`)
  if (word) assert.ok(summary.endsWith(word), `${at}: ...${JSON.stringify(summary.slice(-80))}`)
  else assert.equal(summary, want, at)
}

test('sp::close_fit: the three measured cases, the word whole and the summary what is cut (C2-1)', async () => {
  // A 1,000-character answer (S_FINDING allows 1,200) and a refusing close: the reason rides
  // whole at the end, the summary is what is cut.
  const refused = await run({
    finding: { verdict: 'confirmed', answer: 'w'.repeat(1000) },
    close: [{ ok: false, error: REFUSED_20, status: '' }],
  })
  assert.equal(refused.result.status, 'done', 'D2: the checkpoint does not move the finding\'s status')
  assertFitted(refused.result.summary, REFUSED_20, '', 'refused@1000')
  // A close that answers vsdd_not_on_path after a 300-character answer: the remedy whole.
  const remedy = await run({
    finding: { verdict: 'confirmed', answer: 'w'.repeat(300) },
    close: [{ ok: false, error: 'vsdd_not_on_path', status: '' }],
  })
  assertFitted(remedy.result.summary, REMEDY, '', 'remedy@300')
})

test('sp::close_fit_table: every class of close and every summary length, on the finding\'s close (C2-1)', async () => {
  for (const length of [0, 1, 300, 564, 599, 600, 1000, 1200]) {
    const answer = 'w'.repeat(length)
    for (const [name, close, word] of closeFitCases()) {
      const r = await run({ finding: { verdict: 'confirmed', answer }, close })
      assertFitted(r.result.summary, word, ('confirmed: ' + answer).slice(0, 600), `${name}@${length}`)
    }
  }
})

test('sp::close_fit_end: the classes on the paths that reach end(), dead and survey-refused (C1-1, C2-1)', async () => {
  // SCENARIOS.dead: the runner is dead, end() closes with its fixed base.
  for (const [name, close, word] of closeFitCases()) {
    const r = await runSpikeWorkflow({ ...SCENARIOS.dead, close })
    assertFitted(r.result.summary, word, 'The spike agent returned nothing.', `${name}@dead`)
    assert.equal(closeCalls(r).length, word === SENTENCE ? 2 : 1, `${name}@dead: the close calls`)
  }
  // The survey that opened a run and then refused: end('failed', error) with a base of every
  // length, the close word composed onto it.
  for (const length of [0, 1, 300, 564, 599, 600]) {
    for (const [name, close, word] of closeFitCases()) {
      const r = await runSpikeWorkflow({ survey: (s) => ({ ...s, ok: false, error: 'e'.repeat(length) }), close })
      assertFitted(r.result.summary, word, 'e'.repeat(length).slice(0, 600), `${name}@survey@${length}`)
    }
  }
})
