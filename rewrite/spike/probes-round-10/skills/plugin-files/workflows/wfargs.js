export const meta = {
  name: 'wfargs',
  description: 'P10-10: one step that confirms the run; args travel in the run record',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  "Reply with the string DONE-10 as out. Make no tool calls.",
  { agentType: 'p10:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'WFARGS1', phase: 'P' },
)
return { a }
