export const meta = {
  name: 'iso',
  description: 'P8-9: one step that passes isolation worktree itself',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
  "Run exactly one Bash command: printf 'PWD=%s\\nTOP=%s\\n' \"$(pwd)\" \"$(git rev-parse --show-toplevel 2>&1)\". Return exactly its stdout as out.",
  { agentType: 'p8:worker', model: 'sonnet', effort: 'low', isolation: 'worktree', label: 'ISO1', phase: 'P' },
)
return { a }
