export const meta = {
  name: 'envdump2',
  description: 'P9-16c: one step whose agent dumps env names and the plugin-bin lookup',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  "Run exactly one Bash command, exactly: bash probe2.sh wfstep2 — from the project directory. Return exactly its stdout as out.",
  { agentType: 'p9:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'ENVDUMP1', phase: 'P' },
)
return { a }
