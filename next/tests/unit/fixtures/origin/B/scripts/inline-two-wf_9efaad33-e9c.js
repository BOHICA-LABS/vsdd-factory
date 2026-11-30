export const meta = {
  name: 'inline-two',
  description: 'Round-6 leg B: inline script, two typed steps, one Bash command each',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  'Run exactly one Bash command: echo inline-one-$((1+1)). Return exactly its stdout as out.',
  { agentType: 'vsdd-factory:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'I1', phase: 'P' },
)
const b = await agent(
  'Run exactly one Bash command: echo inline-two-$((2+2)). Return exactly its stdout as out.',
  { agentType: 'vsdd-factory:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'I2', phase: 'P' },
)
return { one: a, two: b }