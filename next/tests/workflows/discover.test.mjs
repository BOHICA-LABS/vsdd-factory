// The discover workflow's own tests (plan widen/wave-3/wf-spike-discover.md 7, the `di::` rows).
// Run: node --test tests/workflows/discover.test.mjs

import fs from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'

import { runDiscover, SCENARIOS, DISCOVER_FILE, contract, DEFAULT_CANDIDATE } from './discover_scenario.mjs'

const run = (scenario) => runDiscover({ ...SCENARIOS.scan, ...scenario })

// A close that answers blocked: the run's word after the close is the checkpoint's (3.2).
const BLOCKED_CLOSE = { ok: true, error: '', status: 'blocked', progress: false, decisions: [], next: { kind: '' } }

const clerk = (r, command) => r.calls
  .filter((c) => c.agentType === 'vsdd-factory:clerk')
  .filter((c) => (command ? c.prompt.split('\n').pop().includes(command) : true))
  .map((c) => ({ label: c.label, line: c.prompt.split('\n').pop() }))

const stepCalls = (r, nameRe) => r.calls.filter((c) => nameRe.test(c.label || ''))

test('di::scan: the stages run in order with their agents, methods and tiers', async () => {
  const r = await run({})
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  const names = r.calls.map((c) => c.label)
  // The order of the clerks and the steps of a scan with no configured source.
  assert.match(names[0], /· survey$/)
  assert.ok(names.some((n) => n.includes('· collect')))
  assert.ok(names.some((n) => n.includes('· research-market')))
  assert.ok(names.some((n) => n.includes('· research-competitors')))
  assert.ok(!names.some((n) => n.includes('· research-feedback')), 'no input, no feedback lane')
  assert.ok(names.some((n) => n.includes('· synthesize')))
  assert.ok(names.some((n) => n.includes('· score-product-owner')))
  assert.ok(names.some((n) => n.includes('· score-architect')))
  assert.ok(names.some((n) => n.includes('· score-adversary')))
  assert.ok(names.some((n) => n.includes('· register')))
  assert.ok(names.some((n) => n.includes('· brief-ID-001')))
  // The synthesis runs discovery and asks for candidates; the scores run score-ideas.
  const synth = r.calls.find((c) => c.label.includes('· synthesize'))
  assert.ok(synth.prompt.startsWith('Method: discovery.'), synth.prompt)
  // The research directory is the [research-report] kind's own: under .factory.
  for (const lane of r.calls.filter((c) => c.label.includes('· research-'))) {
    assert.ok(lane.prompt.includes('Research directory: /proj/.factory/research.'), lane.prompt)
  }
  assert.ok(synth.prompt.includes('Write the report in /proj/.factory/research,'), synth.prompt)
  const score = r.calls.find((c) => c.label.includes('· score-product-owner'))
  assert.ok(score.prompt.startsWith('Method: score-ideas.'), score.prompt)
  assert.equal(score.model, 'fable')
  assert.equal(r.result.status, 'needs_human')
  assert.equal(r.result.summary, '1 registered, 0 duplicate, 0 in cool-down; 1 brief(s).')
  assert.equal(JSON.stringify(r.result.ideas), JSON.stringify([{ id: 'ID-001', title: 'Idea one', outcome: 'registered', score: 7 }]))
})

test('di::assess: the two market-intel steps and the recommendation line; D6 subjects', async () => {
  for (const [name, scenario, wantSurvey] of [
    ['di::assess id', SCENARIOS.assessIdea, 'vsdd survey discover --subject ID-007 --json'],
    ['di::assess brief', SCENARIOS.assessBrief, 'vsdd survey discover --subject brief --json'],
    ['di::assess text', SCENARIOS.assessText, 'vsdd survey discover --request-uri should%20we%20build%20a%20scheduler --json'],
  ]) {
    const r = await runDiscover(scenario)
    assert.equal(r.error, null, `${name}: ${r.error}`)
    assert.deepEqual(r.problems, [], r.problems)
    assert.equal(clerk(r, 'survey discover')[0].line, wantSurvey, name)
    const research = r.calls.find((c) => c.label.includes('· research #'))
    const synth = r.calls.find((c) => c.label.includes('· synthesize'))
    assert.ok(research.prompt.startsWith('Method: market-intel.'), research.prompt)
    assert.ok(synth.prompt.startsWith('Method: market-intel.'), synth.prompt)
    assert.ok(synth.prompt.includes('Begin your summary with the recommendation.'), synth.prompt)
    assert.equal(r.result.subject, wantSurvey.includes('ID-007') ? 'ID-007' : wantSurvey.includes('brief') ? 'brief.md' : '', name)
    // A3: the idea file rides the prompt as an absolute path.
    if (wantSurvey.includes('ID-007')) {
      assert.ok(research.prompt.includes('The idea file to read: /proj/.factory/ideas/ID-007.md.'), research.prompt)
    }
    // The sentence separators are one space (WR-wf-spike-discover-10): the head and the
    // demand sentence do not close up into 'ID-007.md.Establish'.
    assert.ok(research.prompt.includes('. Establish the demand evidence'), research.prompt)
  }
  // The text form: the request rides inline, its sentence separated the same way.
  const textForm = await runDiscover(SCENARIOS.assessText)
  assert.ok(
    textForm.calls.find((c) => c.label.includes('· research #')).prompt.includes('The request from the person: should we build a scheduler. Establish'),
    'the text form separates its sentences with one space',
  )
  // The assess text asks for a draft brief beside the recommendation.
  const textRun = await runDiscover(SCENARIOS.assessText)
  assert.ok(textRun.calls.find((c) => c.label.includes('· synthesize')).prompt.includes('Add a draft brief to the report.'))
})

test('di::brief_subject: a brief path rides the prompt alone, the command carries --subject brief', async () => {
  // 5.4: nothing raw on the clerk's command line; the real survey refuses a path as --subject.
  for (const scenario of [SCENARIOS.assessBrief, SCENARIOS.briefPathSpaced, SCENARIOS.briefPathShelled]) {
    const r = await runDiscover(scenario)
    assert.equal(r.error, null, String(r.error))
    assert.deepEqual(r.problems, [], r.problems)
    assert.equal(clerk(r, 'survey discover')[0].line, 'vsdd survey discover --subject brief --json', scenario.args.subject)
    const research = r.calls.find((c) => c.label.includes('· research #'))
    assert.ok(research.prompt.includes('The brief to read: ' + scenario.args.subject + '.'), research.prompt)
    // The raw path never rides the survey line (a space would split it, a substitution would run).
    assert.ok(!clerk(r, 'survey discover')[0].line.includes(scenario.args.subject), clerk(r, 'survey discover')[0].line)
  }
})

test('di::encoded: the request text rides percent-encoded; a text subject never --subject', async () => {
  const TEXT = 'build (a) scheduler; score=high!'
  const r = await runDiscover({ args: { mode: 'assess', subject: TEXT } })
  const line = clerk(r, 'survey discover')[0].line
  assert.match(line, /--request-uri /)
  assert.equal(decodeURIComponent(/--request-uri (\S+)/.exec(line)[1]), TEXT)
})

test('di::lanes: D7 by hand, the boundary is . _ - or the end, a failed source feeds none', async () => {
  const r = await runDiscover(SCENARIOS.lanes)
  assert.equal(r.error, null, String(r.error))
  const lanes = ['research-market', 'research-competitors', 'research-feedback', 'research-usage']
    .map((n) => r.calls.find((c) => c.label.includes(`· ${n}`)))
  assert.ok(lanes.every((c) => c), 'all four lanes ran')
  const laneOf = (name) => r.calls.find((c) => c.label.includes(`· research-${name}`))
  // usage-posthog is usage; usagex is feedback; market.csv feeds market; the failed dead-source
  // feeds none of the lanes its name would.
  const usagePrompt = laneOf('usage').prompt
  assert.ok(/usage-posthog/.test(usagePrompt), usagePrompt)
  assert.ok(!/usagex/.test(usagePrompt), 'usagex feeds feedback')
  const feedbackPrompt = laneOf('feedback').prompt
  assert.ok(/usagex/.test(feedbackPrompt), feedbackPrompt)
  assert.ok(!/usage-posthog/.test(feedbackPrompt))
  assert.ok(/market\.csv/.test(laneOf('market').prompt))
  // The failed source is named in the summary.
  assert.ok(r.result.summary.includes('dead-source'), r.result.summary)
  // The lane methods: market and competitors market-intel; feedback and usage discovery.
  assert.ok(laneOf('market').prompt.startsWith('Method: market-intel.'))
  assert.ok(laneOf('feedback').prompt.startsWith('Method: discovery.'))
})

test('di::mean: the geometric mean of the seven values, rounded to two decimals (D9)', async () => {
  // 9,9,9,4,4,9,9 gives 7.14; the register command carries the rounded score.
  const overrides = { C1: { 'score-product-owner': 9, 'score-architect': 4, 'score-adversary': 9 } }
  const values = { 'score-product-owner': 9, 'score-architect': 4, 'score-adversary': 9 }
  const scenario = {
    candidates: [{ title: 'Nine-heavy', summary: 's' }],
    scoreValues: { 'score-product-owner': 9, 'score-architect': 9, 'score-adversary': 9 },
    scoreOverrides: { C1: {
      'score-architect': 4,
    } },
  }
  const r = await runDiscover(scenario)
  assert.equal(r.error, null, String(r.error))
  const registerLine = clerk(r, 'idea register')[0].line
  const sent = JSON.parse(decodeURIComponent(/--idea-uri (\S+)/.exec(registerLine)[1]))
  // (9^5 * 4^2)^(1/7) = 7.139... rounded to 7.14; the unrounded 7.1391... would fail the equality.
  assert.equal(sent.score, 7.14)
  assert.deepEqual([sent.title, sent.summary], ['Nine-heavy', 's'])

  // Six 1s and a single 10 give 1.39: the adversary's novelty 10 against six 1s.
  const r2 = await runDiscover({
    candidates: [{ title: 'Ten vs ones', summary: 's' }],
    scoreValues: { 'score-product-owner': 1, 'score-architect': 1, 'score-adversary': 1 },
    steps: { 'score-adversary': (rr) => ({ ...rr, data: { scores: [
      { idea: 'C1', dimension: 'novelty', evidence: 'e', value: 10 },
      { idea: 'C1', dimension: 'challenge', evidence: 'e', value: 1 },
    ] } }) },
  })
  const sent2 = JSON.parse(decodeURIComponent(/--idea-uri (\S+)/.exec(clerk(r2, 'idea register')[0].line)[1]))
  assert.equal(sent2.score, 1.39)

  // Seven 4s give 4; the best score first ordering is asserted with two candidates below.
  const r3 = await runDiscover({ scoreValues: { 'score-product-owner': 4, 'score-architect': 4, 'score-adversary': 4 } })
  const sent3 = JSON.parse(decodeURIComponent(/--idea-uri (\S+)/.exec(clerk(r3, 'idea register')[0].line)[1]))
  assert.equal(sent3.score, 4)
})

test('di::candidates: no candidate, or one with an empty title, is dropped, counted and named', async () => {
  const none = await runDiscover(SCENARIOS.noCandidates)
  assert.equal(none.result.summary, 'The scan found no candidate idea.')
  assert.equal(JSON.stringify(none.result.ideas), '[]')
  assert.equal(clerk(none, 'idea register').length, 0, 'nothing is registered')
  // A candidate without a title cannot pass the synthesis schema at the agent (title required),
  // so the reachable loss is the empty candidate list; the script still filters defensively.
  const untitled = await runDiscover({ candidates: [{ title: ' ', summary: 'blank' }] })
  assert.ok(untitled.result.summary.includes('no candidate idea'), untitled.result.summary)
})

test('di::briefs: proposed above 6 gets one, 6.00 none, cooldown none, duplicate proposed one, done none', async () => {
  // A duplicate whose status is still proposed: one brief (D10, an undecided duplicate too).
  const dup = await runDiscover(SCENARIOS.briefs)
  assert.ok(dup.result.summary.includes('0 registered, 1 duplicate, 0 in cool-down; 1 brief(s).'), dup.result.summary)
  // Cool-down: rejected, never proposed again, no brief.
  const cool = await runDiscover(SCENARIOS.cooldown)
  assert.ok(cool.result.summary.includes('0 brief(s).'), cool.result.summary)
  assert.equal(cool.result.ideas[0].outcome, 'cooldown')
  // 6.00 exactly: proposed, registered, under the threshold, no brief.
  const six = await runDiscover({
    scoreValues: { 'score-product-owner': 6, 'score-architect': 6, 'score-adversary': 6 },
  })
  const sixSent = JSON.parse(decodeURIComponent(/--idea-uri (\S+)/.exec(clerk(six, 'idea register')[0].line)[1]))
  assert.equal(sixSent.score, 6)
  assert.ok(six.result.summary.includes('0 brief(s).'), six.result.summary)
  // 6.13: above the threshold, one brief (five 6s, a 6 and a 7 over seven dimensions).
  const over = await runDiscover({
    scoreValues: { 'score-product-owner': 6, 'score-architect': 6, 'score-adversary': 6 },
    steps: { 'score-adversary': (r) => ({ ...r, data: { scores: [
      { idea: 'C1', dimension: 'novelty', evidence: 'e', value: 7 },
      { idea: 'C1', dimension: 'challenge', evidence: 'e', value: 6 },
    ] } }) },
  })
  const overSent = JSON.parse(decodeURIComponent(/--idea-uri (\S+)/.exec(clerk(over, 'idea register')[0].line)[1]))
  assert.equal(overSent.score, 6.13)
  assert.ok(over.result.summary.includes('1 brief(s).'), over.result.summary)
  // A brief recorded by the run before the kill: none again.
  const doneRun = await runDiscover({ done: ['brief-ID-001'] })
  assert.ok(!doneRun.calls.some((c) => c.label.includes('· brief-ID-001')), 'the brief in done is skipped')
})

test('di::resume and D8: the synthesis of a scan always runs; the lanes in done are skipped', async () => {
  const r = await runDiscover({ done: ['research-market'] })
  assert.ok(r.calls.some((c) => c.label.includes('· synthesize')), 'the scan synthesis always runs (D8)')
  assert.ok(!r.calls.some((c) => c.label.includes('· research-market')), 'the lane in done is skipped')
  assert.ok(r.calls.some((c) => c.label.includes('· research-competitors')), 'the lane not in done runs')
  // Both desk lanes recorded by the run before the kill (SCENARIOS.doneThroughRegister):
  // neither runs again, the synthesis and the stages after it do.
  const both = await runDiscover(SCENARIOS.doneThroughRegister)
  assert.ok(!both.calls.some((c) => c.label.includes('· research-market')), 'the market lane in done is skipped')
  assert.ok(!both.calls.some((c) => c.label.includes('· research-competitors')), 'the competitors lane in done is skipped')
  assert.ok(both.calls.some((c) => c.label.includes('· synthesize')), 'the synthesis runs after the recorded lanes')
  // D8: the scan's synthesis runs even when the run before the kill recorded it, because its
  // candidates travel in the script; a `done` entry is no reason to skip it.
  const resumed = await runDiscover({ done: ['synthesize'] })
  assert.ok(resumed.calls.some((c) => c.label.includes('· synthesize')), 'the synthesis always runs')
  // A resumed assessment: no second research or synthesis runs, and the result still says
  // something (the record holds the summary).
  const assess = await runDiscover(SCENARIOS.assessDone)
  assert.ok(!assess.calls.some((c) => c.label.includes('· research #')), 'the research in done is skipped')
  assert.ok(!assess.calls.some((c) => c.label.includes('· synthesize')), 'the synthesis in done is skipped')
  assert.ok(assess.result.summary.length > 0, 'a resumed assessment names where the summary is')
  assert.equal(assess.result.status, 'needs_human')
})

test('di::spike_inside: a step that asks is served and restarted with the finding', async () => {
  const r = await runDiscover(SCENARIOS.needsSpike)
  assert.equal(r.error, null, String(r.error))
  const runner = r.calls.filter((c) => c.agentType === 'vsdd-factory:spike-runner')
  assert.ok(runner.length >= 1, 'no spike runner ran')
  assert.ok(runner[0].prompt.includes('--step discover//research-market.1'), runner[0].prompt)
  assert.ok(runner[0].label.includes('discover//research-market.1'), runner[0].label)
  assert.equal(runner[0].isolation, 'worktree')
  // The lane ran again with the finding served in its prompt.
  const lane = r.calls.filter((c) => c.label.includes('· research-market'))
  assert.ok(lane.length >= 2, 'the step did not restart after the spike')
  assert.ok(lane[1].prompt.includes('Spike findings already obtained'), lane[1].prompt)
})

// ---------------------------------------------------------------- register, collect, losses

test('di::register: best score first, and the tool replies one row a candidate', async () => {
  const r = await runDiscover({
    candidates: [
      { title: 'Low', summary: 's' },
      { title: 'High', summary: 't' },
    ],
    scoreValues: { 'score-product-owner': 3, 'score-architect': 3, 'score-adversary': 3 },
    scoreOverrides: { C2: { 'score-product-owner': 9, 'score-architect': 9, 'score-adversary': 9 } },
  })
  const line = clerk(r, 'idea register')[0].line
  const sent = [...line.matchAll(/--idea-uri (\S+)/g)].map((m) => JSON.parse(decodeURIComponent(m[1])))
  assert.deepEqual(sent.map((s) => s.title), ['High', 'Low'], 'best score first')
  assert.equal(sent[0].score, 9)
  assert.equal(sent[1].score, 3)
})

test('di::collect: failed is carried with the failed sources, broken is blocked', async () => {
  const failed = await runDiscover(SCENARIOS.collectFailed)
  assert.equal(failed.error, null)
  assert.equal(failed.result.status, 'needs_human')
  const broken = await runDiscover({ ...SCENARIOS.collectBroken, close: [BLOCKED_CLOSE] })
  assert.equal(broken.result.status, 'blocked')
  assert.equal(broken.result.summary, 'the collector printed nothing')
  const nothing = await runDiscover(SCENARIOS.noSources)
  assert.equal(nothing.result.status, 'needs_human')
  assert.ok(!nothing.calls.some((c) => c.label.includes('· research-feedback')), 'no input, no feedback lane')
})

test('di::lanes_lost and friends: a lane or brief or synthesis not done fails at the close', async () => {
  const lane = await runDiscover(SCENARIOS.laneLost)
  assert.equal(lane.result.status, 'failed')
  assert.ok(lane.result.summary.includes('research-market did not run to done'), lane.result.summary)
  const brief = await runDiscover(SCENARIOS.briefLost)
  assert.equal(brief.result.status, 'failed')
  const synth = await runDiscover(SCENARIOS.synthLost)
  assert.equal(synth.result.status, 'failed')
  for (const r of [lane, brief, synth]) {
    assert.match(clerk(r, 'checkpoint discover')[0].line, /--outcome failed/)
  }
})

test('di::register losses: not ok, fewer rows, an unusable id', async () => {
  const notOk = await runDiscover({ ...SCENARIOS.registerNotOk, close: [BLOCKED_CLOSE] })
  assert.equal(notOk.result.status, 'blocked')
  assert.equal(notOk.result.summary, 'the registry is locked')
  assert.ok(!notOk.calls.some((c) => c.label.includes('· brief-')), 'no brief after a refused register')
  const short = await runDiscover({ ...SCENARIOS.registerShort, close: [BLOCKED_CLOSE] })
  assert.equal(short.result.status, 'blocked')
  assert.ok(short.result.summary.includes('1 rows for 2 candidates'), short.result.summary)
  const badId = await runDiscover(SCENARIOS.registerBadId)
  assert.equal(badId.result.ideas.length, 0)
  assert.ok(badId.result.summary.includes('Left out:'), badId.result.summary)
})

test('di::tier: an unknown limit key fails the run through the close', async () => {
  const r = await runDiscover(SCENARIOS.unknownLimit)
  assert.equal(r.result.status, 'failed')
  assert.match(clerk(r, 'checkpoint discover')[0].line, /--outcome failed/)
})

test('di::tier: a misshapen tier_override is blocked with its message, before any step', async () => {
  // 5.1: a tier_override that is neither null nor an object with model and effort never
  // starts a lane, scorer or brief (WR-wf-spike-discover-6 part 5). The schema requires the
  // member, so the dropped one is lost twice at the relay and named (ORCH-205): the survey
  // refuses with the loss, and no step of the run did.
  // Guards this row no longer reaches, and why: (a) the script's own tier guard
  // (discover.js, 'The survey answered no usable tier_override; ...') heard the absent key
  // before the relay demanded the member; every value that would trip it now is one the
  // schema's oneOf (typed object or null) refuses at the clerk's own call, so no relayed
  // survey carries one, and the guard stands as defence. (b) The blocked close of the old
  // shape: this loss ends the run before any close, like a lost survey does; the close on a
  // blocked run is still held by the di::collect and di::register rows with BLOCKED_CLOSE.
  const r = await runDiscover({ ...SCENARIOS.badTierOverride, close: [BLOCKED_CLOSE] })
  assert.equal(r.result.status, 'blocked')
  assert.ok(
    r.result.summary.includes("The clerk's relay lost config.tier_override."),
    r.result.summary,
  )
  // Count measured on 2026-12-03: discover relays the survey on both of its
  // entries, the relay asks twice on each, and neither reaches a close.
  assert.equal(
    r.calls.filter((c) => c.agentType.endsWith(':clerk')).length,
    4,
    'the survey answered twice on both of its relays, and no close and no step of the run did',
  )
  assert.ok(!r.calls.some((c) => /· (research|synthesize|score|brief)/.test(c.label || '')), 'no step ran')
})

test('di::keys: the result carries the promised keys and types on every path', async () => {
  for (const name of ['scan', 'assessIdea', 'noCandidates', 'registerNotOk', 'closeSilentTwice', 'closeLostNull', 'closeRefused', 'closeRefusedTwice', 'laneLost']) {
    const r = await runDiscover(SCENARIOS[name])
    const x = r.result
    assert.equal(typeof x.workflow, 'string', name)
    assert.equal(typeof x.subject, 'string', name)
    assert.equal(typeof x.status, 'string', name)
    assert.ok(['done', 'blocked', 'failed', 'partial', 'needs_human', ''].includes(x.status), `${name}: ${x.status}`)
    assert.equal(typeof x.summary, 'string', name)
    assert.equal(typeof x.progress, 'boolean', name)
    assert.ok(Array.isArray(x.ideas), name)
    assert.equal(typeof x.counts.agents, 'number', name)
    assert.equal(typeof x.counts.spikes, 'number', name)
  }
})

test('di::usage: the four refusals, each beside its accepted form', async () => {
  const scanWithSubject = await runDiscover(SCENARIOS.usageScanWithSubject)
  assert.equal(scanWithSubject.result.status, 'blocked')
  assert.ok(scanWithSubject.result.summary.startsWith('A scan takes no subject:'), scanWithSubject.result.summary)
  const assessNone = await runDiscover(SCENARIOS.usageAssessWithoutSubject)
  assert.equal(assessNone.result.status, 'blocked')
  assert.ok(assessNone.result.summary.includes('An assessment takes one:'), assessNone.result.summary)
  const badMode = await runDiscover(SCENARIOS.usageBadMode)
  assert.equal(badMode.result.status, 'blocked')
  assert.equal(badMode.result.summary, 'mode is "scan" or "assess", not "rank".')
  // An unusable repo is refused at the door, before any agent runs.
  const badRepo = await runDiscover(SCENARIOS.repoUnsafe)
  assert.equal(badRepo.calls.length, 0, 'no agent runs on a refused repo')
  assert.equal(badRepo.result.status, 'blocked')
  assert.ok(badRepo.result.summary.startsWith("'repo' is a repository name:"), badRepo.result.summary)
  // A climb that passes the safe shape is refused still: the ingest.js rule (WR-wf-spike-discover-9).
  const dotDot = await runDiscover(SCENARIOS.repoDotDot)
  assert.equal(dotDot.calls.length, 0, 'no agent runs on a refused repo')
  assert.ok(dotDot.result.summary.startsWith("'repo' is a repository name:"), dotDot.result.summary)
  // And the accepted form beside them: a bare scan.
  const bare = await runDiscover({})
  assert.equal(bare.result.status, 'needs_human')
})

test('di::remedies: each command the messages name routes as far as the survey', async () => {
  const scan = await runDiscover({})
  assert.equal(clerk(scan, 'survey discover')[0].line, 'vsdd survey discover --json')
  const assess = await runDiscover({ args: { mode: 'assess', subject: 'ID-007' } })
  assert.equal(clerk(assess, 'survey discover')[0].line, 'vsdd survey discover --subject ID-007 --json')
})

const closeCalls = (r) => r.calls
  .filter((c) => c.agentType === 'vsdd-factory:clerk' && c.label.includes('· close'))
  .map((c) => c.label.replace(' (retry)', ''))
  .filter((label, i, all) => all.indexOf(label) === i)

test('di::close_refused: the measured pair is one close, its reason said, the run failed', async () => {
  // The reviewer's measured pair (WR-wf-spike-discover-5): a refusal with a real error and
  // no status, then ok with a status. The refusal is an answer: the close is asked exactly
  // once, its reason rides after the summary, and the run takes the checkpoint's status when
  // it gives none — 'failed' (3.2), never the script's own word.
  const r = await runDiscover(SCENARIOS.closeRefused)
  assert.equal(closeCalls(r).length, 1, 'an answered close is never asked again')
  assert.equal(r.result.status, 'failed')
  assert.ok(
    r.result.summary.includes('the brief .factory/specs/product/brief.md is not readable: missing'),
    r.result.summary,
  )
  assert.ok(!r.result.summary.includes('did not answer'), r.result.summary)
  // The same refusal twice: still one close, the reason said, the status failed.
  const twice = await runDiscover(SCENARIOS.closeRefusedTwice)
  assert.equal(closeCalls(twice).length, 1, 'an answered close is never asked again')
  assert.equal(twice.result.status, 'failed')
  assert.ok(twice.result.summary.includes('the assessment opens no cycle: the brief is missing'), twice.result.summary)
  // A refusal that carries a status: the close's word rides, the reason said after it.
  const partial = await runDiscover(SCENARIOS.closeRefusedPartial)
  assert.equal(partial.result.status, 'partial')
  assert.equal(closeCalls(partial).length, 1)
  assert.ok(partial.result.summary.includes('no brief stands for ID-007'), partial.result.summary)
  const silent = await runDiscover(SCENARIOS.closeSilentTwice)
  assert.equal(silent.result.status, 'failed')
})

test('di::close_classes: every class of close answer, through the real relay (C1-1)', async () => {
  // One classification governs the close (3.2): silence — the relay's own lost answer or an
  // empty error with no status — is asked once more, and the run fails with the lock sentence;
  // the missing tool gets its remedy whole; any other answer is terminal, its word after the
  // summary and the checkpoint's status taken when it gives one.
  const cases = [
    ['a clerk returning null', SCENARIOS.closeLostNull, { closes: 2, status: 'failed', said: 'The checkpoint did not answer for run r1; the run lock may still be held.' }],
    ['an empty json', SCENARIOS.closeSilentTwice, { closes: 2, status: 'failed', said: 'The checkpoint did not answer for run r1; the run lock may still be held.' }],
    ['a refusal with status ""', SCENARIOS.closeRefusedTwice, { closes: 1, status: 'failed', said: 'the assessment opens no cycle: the brief is missing', notSaid: 'did not answer' }],
    ['a refusal with a status', SCENARIOS.closeRefusedPartial, { closes: 1, status: 'partial', said: 'no brief stands for ID-007', notSaid: 'did not answer' }],
    ['ok', SCENARIOS.scan, { closes: 1, status: 'needs_human', notSaid: 'did not answer' }],
    ['the measured pair', SCENARIOS.closeRefused, { closes: 1, status: 'failed', said: 'is not readable: missing', notSaid: 'did not answer' }],
    ['not on path', SCENARIOS.closeNotOnPathDiscover, { closes: 1, status: 'failed', said: 'Start a new session and run the command again' }],
  ]
  for (const [name, scenario, want] of cases) {
    const r = await runDiscover(scenario)
    assert.equal(closeCalls(r).length, want.closes, `${name}: the close calls`)
    assert.equal(r.result.status, want.status, name)
    if (want.said) assert.ok(r.result.summary.includes(want.said), `${name}: ${r.result.summary}`)
    if (want.notSaid) assert.ok(!r.result.summary.includes(want.notSaid), `${name}: ${r.result.summary}`)
  }
})

test('di::scores: an idea scored incompletely, or out of range, is left out and named; none scored is blocked', async () => {
  // One dimension answered by one scorer: the idea is not registered, and named.
  const partial = await runDiscover({ ...SCENARIOS.scorePartial, close: [BLOCKED_CLOSE] })
  assert.equal(partial.result.status, 'blocked')
  assert.ok(partial.result.summary.includes('No idea scored on every dimension.'), partial.result.summary)
  assert.ok(partial.result.summary.includes('C1 scored incompletely'), partial.result.summary)
  assert.equal(clerk(partial, 'idea register').length, 0, 'nothing is registered')
  // A scorer's rows for a stray key are not this idea's scores: the idea is left
  // out, never registered (a value out of 1 to 10 cannot pass the score schema).
  const stray = await runDiscover({
    close: [BLOCKED_CLOSE],
    steps: { 'score-adversary': (r) => ({ ...r, data: { scores: [
      { idea: 'C9', dimension: 'novelty', evidence: 'e', value: 7 },
      { idea: 'C9', dimension: 'challenge', evidence: 'e', value: 7 },
    ] } }) },
  })
  assert.equal(stray.result.status, 'blocked')
  assert.ok(stray.result.summary.includes('C1 scored incompletely'), stray.result.summary)
  assert.equal(clerk(stray, 'idea register').length, 0, 'a stray key registers nothing')
  // A scorer not done: the run fails at the close, the scorer named.
  const lostScorer = await runDiscover({
    steps: { 'score-architect': (r) => ({ ...r, status: 'failed', summary: 'the architect stalled' }) },
  })
  assert.equal(lostScorer.result.status, 'failed')
  assert.ok(lostScorer.result.summary.includes('score-architect did not run to done'), lostScorer.result.summary)
})

test('di::throws: a dropped stage keeps its name at the close', async () => {
  const r = await runDiscover(SCENARIOS.laneThrown)
  assert.equal(r.result.status, 'failed')
  assert.ok(r.result.summary.includes('research-market did not run to done'), r.result.summary)
  assert.ok(!r.result.summary.includes('the lane did not run'), r.result.summary)
})

test('di::refused_survey: one clerk call, the reason and the survey next passed on', async () => {
  const r = await runDiscover(SCENARIOS.surveyRefused)
  assert.equal(r.calls.length, 1, 'a refused survey runs the close on nothing')
  assert.equal(r.result.status, 'blocked')
  assert.equal(r.result.summary, 'the subject is over the cap')
  assert.deepEqual(r.result.next, { kind: 'human', command: 'vsdd decide', args: {} })
})

test('di::lost_survey: silence is asked once more and the missing tool ends at once', async () => {
  const silent = await runDiscover(SCENARIOS.surveySilent)
  assert.equal(silent.result.status, 'blocked')
  assert.equal(clerk(silent, 'survey discover').length, 2, 'the survey is asked once more, then it ends')
  const notOnPath = await runDiscover(SCENARIOS.surveyNotOnPath)
  assert.equal(notOnPath.result.status, 'blocked')
  assert.equal(clerk(notOnPath, 'survey discover').length, 1, 'the missing tool is not asked again')
  assert.ok(notOnPath.result.summary.includes('vsdd_not_on_path'), notOnPath.result.summary)
  assert.match(notOnPath.result.summary, /Start a new session/)
})

test('di::lost_close: a checkpoint silent twice fails the run and says so', async () => {
  const r = await runDiscover(SCENARIOS.closeSilentTwice)
  assert.equal(r.result.status, 'failed')
  assert.ok(r.result.summary.includes('The checkpoint did not answer for run r1; the run lock may still be held.'), r.result.summary)
  assert.deepEqual(r.result.next, { kind: 'workflow', command: 'vsdd-factory:discover', args: {} })
})

test('di::no_frame: a scan runs the desk lanes without a frame; an idea subject is blocked', async () => {
  const scan = await runDiscover(SCENARIOS.frameAbsent)
  assert.equal(scan.error, null, String(scan.error))
  assert.ok(scan.calls.some((c) => c.label.includes('· research-market')), 'the market lane runs with no frame')
  assert.ok(scan.calls.some((c) => c.label.includes('· research-competitors')), 'the competitors lane runs with no frame')
  assert.ok(!scan.calls.some((c) => c.label.includes('· research-feedback')), 'no frame, no collected input, no feedback lane')
  const idea = await runDiscover({ ...SCENARIOS.assessIdea, frame: undefined, close: [BLOCKED_CLOSE] })
  assert.equal(idea.result.status, 'blocked')
  assert.ok(idea.result.summary.includes('the survey gave no ideas_dir'), idea.result.summary)
})

// ---------------------------------------------------------------- the walls (u10's exemption)

test("walls::discover: no review runs and no walled text travels under the universal profile", async () => {
  // Universal test 10 exempts a shipped script that reaches no review, held by this wall test:
  // the discover workflow dispatches no review at all — its adversarial scorer is a scorer, not
  // a reviewer — so no walled scenario text can travel out of any lane, score or brief.
  const r = await run({})
  assert.equal(r.error, null, String(r.error))
  const reviews = r.calls.filter((c) => !c.agentType.endsWith(':clerk') && !c.agentType.endsWith(':spike-runner'))
    .filter((c) => /Return step = /.test(c.prompt) && /review|Findings to verify/.test(c.prompt))
  assert.deepEqual(reviews, [], 'the discover workflow dispatches no review')
  for (const c of r.calls) {
    assert.ok(!(c.label || '').includes('HS-007'), `${c.label}: the label carries walled scenario text`)
  }
})

// ------------------------------------------------- the close's word kept whole (C2-1, C2-2)

// The missing tool's remedy, read from the script under test: the stamped constant is the
// word the not-on-path close answers with, and the assertion holds it whole at the summary's end.
const REMEDY_DISCOVER = (() => {
  const src = fs.readFileSync(DISCOVER_FILE, 'utf8')
  const at = src.indexOf('const NOT_ON_PATH_SUMMARY =')
  const chunk = src.slice(at, src.indexOf('const REACH', at))
  return [...chunk.matchAll(/'((?:[^'\\]|\\.)*)'/g)].map((m) => m[1].replace(/\\'/g, "'")).join('')
})()

const LOCK_SENTENCE = 'The checkpoint did not answer for run r1; the run lock may still be held.'
const REFUSED_20 = 'run r1 is not live'
const REFUSED_66 = 'the brief .factory/specs/product/brief.md is not readable: missing'
const REFUSED_200 = 'the close rule wants the ledger entry of this run, and reads no brief at' +
  ' docs/brief.md in the project as the run left it, so the close cannot speak its word'

const closeFitCases = () => [
  ['ok', [], ''],
  ['refusal 20', [{ ok: false, error: REFUSED_20, status: '' }], REFUSED_20],
  ['refusal 200', [{ ok: false, error: REFUSED_200, status: '' }], REFUSED_200],
  ['not on path', [{ ok: false, error: 'vsdd_not_on_path', status: '' }], REMEDY_DISCOVER],
  ['silent twice', [{}, {}], LOCK_SENTENCE],
]

const assertFitted = (summary, word, want, at) => {
  assert.ok(summary.length <= 600, `${at}: ${summary.length} characters: ${summary}`)
  if (word) assert.ok(summary.endsWith(word), `${at}: ...${JSON.stringify(summary.slice(-80))}`)
  else assert.equal(summary, want, at)
}

test('di::close_fit: the three measured cases, the word whole and the summary what is cut (C2-1)', async () => {
  // The measured case: a 564-character synthesis summary (S_STEP_RESULT allows 600) and a
  // refusing close: the run is failed and the reason rides whole at the summary's end.
  const r = await runDiscover({
    ...SCENARIOS.assessText,
    steps: { synthesize: (x) => ({ ...x, summary: 's'.repeat(564) }) },
    close: [{ ok: false, error: REFUSED_66, status: '' }],
  })
  assert.equal(r.result.status, 'failed')
  assertFitted(r.result.summary, REFUSED_66, '', 'assess@564')
  // Two words on one path (the ruling): the summary's own 'Left out' and the refusal's error —
  // composed in the order the script has today, the later one whole at the end.
  const scan = await runDiscover({
    ...SCENARIOS.scorePartial,
    close: [{ ok: false, error: REFUSED_200, status: '' }],
  })
  assert.ok(scan.result.summary.includes('No idea scored on every dimension.'), scan.result.summary)
  // The note the blocked none-scored site composed keeps its marker in front of the refusal —
  // the two-words order of the page (rewrite/spec/workflows/discover.md): the close's own
  // recomposition must not be needed to restore the marker.
  assert.ok(scan.result.summary.includes('Left out: '), scan.result.summary)
  assertFitted(scan.result.summary, REFUSED_200, '', 'leftout+refusal')
})

test('di::close_fit_table: every class of close and every summary length through end() (C2-1)', async () => {
  for (const length of [0, 1, 300, 564, 599, 600]) {
    for (const [name, close, word] of closeFitCases()) {
      const r = await runDiscover({
        ...SCENARIOS.assessText,
        steps: { synthesize: (x) => ({ ...x, summary: 's'.repeat(length) }) },
        close,
      })
      assertFitted(r.result.summary, word, 's'.repeat(length).slice(0, 600), `${name}@${length}`)
    }
  }
})

test('di::close_fit_leftout: the note is taken before the close composes, the refusal rides whole (C2-1)', async () => {
  // The reviewer's wide case: twenty failed sources push the scan summary past 450 characters
  // before its 'Left out' note, and the refusing close then cuts the summary inside the note.
  // The note is taken before the close composes (WR-wf-spike-discover-C2-1), so the close never
  // composes the note again over the refusal's reason: the reason rides whole at the end and
  // the summary — the failed sources' list — is what is cut.
  const refusal = 'the checkpoint refused the close: ' + 'x'.repeat(101) + 'END-OF-REASON.'
  const calm = await runDiscover(SCENARIOS.closeFitLeftOut)
  const at = calm.result.summary.indexOf('Left out')
  assert.ok(at > 450, `the note sits at character ${at}; the case is not the wide one`)
  const r = await runDiscover({ ...SCENARIOS.closeFitLeftOut, close: [{ ok: false, error: refusal, status: '' }] })
  assert.equal(r.result.status, 'failed')
  assertFitted(r.result.summary, refusal, '', 'twenty sources')
  // The note composed when it was never there: a titleless candidate and a dropped scorer end
  // the run before any note was composed, and the close composes the note itself, marker whole.
  const recomposed = await runDiscover(SCENARIOS.noteNeverComposed)
  assert.equal(recomposed.result.status, 'failed')
  assert.ok(recomposed.result.summary.includes('score-architect did not run to done'), recomposed.result.summary)
  assertFitted(recomposed.result.summary, 'Left out: a candidate without a usable title.', '', 'note recomposed')
  // The close's own recompose site under every summary length the schema admits: the score
  // failure's summary rides in as `why` (cut at 600 on entry), the close answers ok, and the
  // note is owed at the end. The composer keeps the note whole inside the 600 characters where
  // the plain append cuts its tail (WR-wf-spike-discover-C2-1); the case above doubles as the
  // recognition case, its step summary holding the words 'Left out' (co-final-product-167-C1-1).
  for (const length of [0, 300, 560, 599]) {
    const fitted = await runDiscover({
      ...SCENARIOS.noteNeverComposed,
      steps: { 'score-architect': (r) => ({ ...r, status: 'failed', summary: 's'.repeat(length) }) },
    })
    assert.equal(fitted.result.status, 'failed')
    assertFitted(fitted.result.summary, 'Left out: a candidate without a usable title.', '', `recompose@${length}`)
  }
  // The catch's close (co-final-product-167-C2-1). Without the dropped call the scan composes
  // the note into its summary; with the close's own call dropped inside end(), the script's
  // catch closes again with its own sentence as the summary. The note is recognised by the
  // summary it was composed into, never by having been composed once, so it is not read as
  // standing in the catch's sentence and is composed again, whole, at the end.
  const composed = await runDiscover({ ...SCENARIOS.closeThrowsAfterNote, close: [] })
  assert.equal(composed.result.status, 'needs_human')
  assertFitted(composed.result.summary, 'Left out: a candidate without a usable title.', '', 'the note composed at the scan')
  const dropped = await runDiscover(SCENARIOS.closeThrowsAfterNote)
  assert.equal(dropped.error, null, String(dropped.error))
  assert.equal(dropped.result.status, 'failed')
  assert.ok(dropped.result.summary.startsWith('The script stopped on an error: the platform dropped the close'), dropped.result.summary)
  assertFitted(dropped.result.summary, 'Left out: a candidate without a usable title.', '', 'the catch after the note')
})

test('di::score_range: a value out of 1 to 10 is left out by the script\'s own range (C2-2)', async () => {
  // The scores reach the loop past the step's schema check (the scenario's one relaxed call):
  // C1 carries an eleven, C3 a zero and C4 a 0.5 the later `score > 0` check does not refuse,
  // and whatever the platform's schema check enforces, a value out of 1 to 10 never registers
  // — the idea is left unregistered and named.
  const r = await runDiscover({
    rawScores: true,
    candidates: [
      { title: 'Over the top', summary: 's' },
      { title: 'Bounds', summary: 's' },
      { title: 'Zero sum', summary: 's' },
      { title: 'Low half', summary: 's' },
    ],
    scoreOverrides: {
      C1: { 'score-product-owner': 11 },
      C2: { 'score-product-owner': 1, 'score-architect': 10 },
      C3: { 'score-architect': 0 },
      C4: { 'score-product-owner': 0.5 },
    },
  })
  assert.equal(r.error, null, String(r.error))
  assert.deepEqual(r.problems, [], r.problems)
  // C1 (eleven), C3 (zero) and C4 (0.5, past `score > 0`, under the low bound) left out and
  // named; C2, bounded by one and ten, registered.
  assert.ok(r.result.summary.includes('C1 scored incompletely'), r.result.summary)
  assert.ok(r.result.summary.includes('C3 scored incompletely'), r.result.summary)
  assert.ok(r.result.summary.includes('C4 scored incompletely'), r.result.summary)
  assert.equal(clerk(r, 'idea register').length, 1, 'one register relay for the one bounded idea')
  assert.equal(JSON.stringify(r.result.ideas), JSON.stringify([
    { id: 'ID-001', title: 'Bounds', outcome: 'registered', score: 3.37 },
  ]), r.result.ideas)
})
