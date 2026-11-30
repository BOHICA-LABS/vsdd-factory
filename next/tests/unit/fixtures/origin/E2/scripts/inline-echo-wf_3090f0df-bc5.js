export const meta = {
  name: 'inline-echo',
  description: 'Round-6 leg E2: second run in the same session, inline',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  'Run exactly one Bash command: echo inline-echo-7. Return exactly its stdout as out.',
  { agentType: 'vsdd-factory:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'IE', phase: 'P' },
)
return { echo: a }