export const meta = {
  name: 'clearA',
  description: 'P10-9 arm A: one slow step so the clear lands while its Bash call is in flight',
  phases: [{ title: 'A' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('A')
const a = await agent(
  "Run exactly one Bash command, exactly: sleep 45; echo ARM-A-STEP1-SLEPT — from the project directory. Return exactly its stdout as out.",
  { agentType: 'p10:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'SA1', phase: 'A' },
)
return { a }
