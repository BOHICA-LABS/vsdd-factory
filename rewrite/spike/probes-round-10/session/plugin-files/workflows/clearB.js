export const meta = {
  name: 'clearB',
  description: 'P10-9 arm B: two steps with a pause between them so the clear can land between the steps',
  phases: [{ title: 'B1' }, { title: 'B2' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('B1')
const a = await agent(
  "Run exactly one Bash command, exactly: echo ARM-B-STEP1-ECHO — from the project directory. Return exactly its stdout as out.",
  { agentType: 'p10:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'SB1', phase: 'B1' },
)
let pause = 'unset'
try {
  await new Promise((resolve) => setTimeout(resolve, 45000))
  pause = 'slept'
} catch (e) {
  pause = 'timer-error:' + String(e).slice(0, 100)
}
phase('B2')
const b = await agent(
  "Run exactly one Bash command, exactly: echo ARM-B-STEP2-ECHO — from the project directory. Return exactly its stdout as out.",
  { agentType: 'p10:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'SB2', phase: 'B2' },
)
return { a, pause, b }
