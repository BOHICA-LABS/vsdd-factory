export const meta = {
  name: 'bud',
  description: 'Round-10 P10-4: what a workflow script sees of budget',
  phases: [{ title: 'P' }],
}

const facts = { op: [], tot: [], rem: [], keys: [] }
try { facts.op.push(String(typeof budget)) } catch (e) { facts.op.push('ERR:' + String(e)) }
try { facts.tot.push(String(budget.total)) } catch (e) { facts.tot.push('ERR:' + String(e)) }
try { facts.rem.push(String(budget.remaining())) } catch (e) { facts.rem.push('ERR:' + String(e)) }
try {
  facts.keys.push(JSON.stringify(
    Object.getOwnPropertyNames(globalThis).filter((k) => /budget|credit|token|usage/i.test(k))))
} catch (e) { facts.keys.push('ERR:' + String(e)) }

const F = 'OP=' + facts.op.join('|') + ' TOT=' + facts.tot.join('|')
  + ' REM=' + facts.rem.join('|') + ' KEYS=' + facts.keys.join('|')

phase('P')
const echoed = await agent(
  'Call StructuredOutput once and return: echo = this text verbatim: ' + F
  + ' Then end your turn.',
  {
    agentType: 'p10s:w',
    model: 'sonnet',
    effort: 'low',
    schema: { type: 'object', properties: { echo: { type: 'string' } }, required: ['echo'] },
    label: 'bud echo',
    phase: 'P',
  })
return { facts: F, echoed }
