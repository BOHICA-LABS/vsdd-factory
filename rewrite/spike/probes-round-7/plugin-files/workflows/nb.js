export const meta = {
  name: 'nb',
  description: 'Round-7 leg B run B: three slow typed steps, started while run A is going',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  'Run exactly one Bash command: sleep 12 && echo NB1-TICK. Return exactly its stdout as out.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NB1', phase: 'P' },
)
const b = await agent(
  'Run exactly one Bash command: sleep 12 && echo NB2-TICK. Return exactly its stdout as out.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NB2', phase: 'P' },
)
const c = await agent(
  'Run exactly one Bash command: sleep 12 && echo NB3-TICK. Return exactly its stdout as out.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NB3', phase: 'P' },
)
return { a, b, c }
