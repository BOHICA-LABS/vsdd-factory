export const meta = {
  name: 'na',
  description: 'Round-7 leg B run A: three slow typed steps',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  'Run exactly one Bash command: sleep 12 && echo NA1-TICK. Return exactly its stdout as out.',
  { agentType: 'general-purpose', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NA1', phase: 'P' },
)
const b = await agent(
  'Run exactly one Bash command: sleep 12 && echo NA2-TICK. Return exactly its stdout as out.',
  { agentType: 'general-purpose', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NA2', phase: 'P' },
)
const c = await agent(
  'Run exactly one Bash command: sleep 12 && echo NA3-TICK. Return exactly its stdout as out.',
  { agentType: 'general-purpose', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'NA3', phase: 'P' },
)
return { a, b, c }
