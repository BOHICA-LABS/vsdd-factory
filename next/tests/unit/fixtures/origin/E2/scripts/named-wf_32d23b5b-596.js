export const meta = {
  name: 'named',
  description: 'Round-6 leg A: two typed steps, one Bash command each',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  'Run exactly one Bash command: echo named-one-$((1+1)). Return exactly its stdout as out.',
  { agentType: 'vsdd-factory:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'S1', phase: 'P' },
)
const b = await agent(
  'Run exactly one Bash command: echo named-two-$((2+2)). Return exactly its stdout as out.',
  { agentType: 'vsdd-factory:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'S2', phase: 'P' },
)
return { one: a, two: b }
