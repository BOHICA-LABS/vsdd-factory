// The workflow that ran carried a 48500-byte payload constant between
// the markers R8BEGIN and R8END, as one single-quoted JS string. This
// copy folds that line (head and tail kept) to obey the file caps.
// Integrity proof: P8-10/relay/register-output.jsonl carries the
// register's own bytes=48500 sha256=91d4631f6defa04e65a86c5e5044591c3d079d440e84765aea00d7d6647110ea
// which equals the constant the workflow file was generated with.
export const meta = {
  name: 'relay',
  description: 'P8-10: one clerk step relaying a large payload',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { out: { type: 'string' } },
  required: ['out'],
}

phase('P')
const a = await agent(
'Between the markers R8BEGIN and R8END below is a payload. Relay it EXACTLY, character for character, with no additions and no omissions: make one single Bash call that feeds the payload text verbatim to "${CLAUDE_PLUGIN_ROOT}/bin/p8register" on standard input
// ... 48500-byte payload constant folded here ...
fghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij\nR8PAYLOAD L0498 abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij\nR8PAYLOAD L0499 abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij\nR8END',
  { agentType: 'p8:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'RELAY1', phase: 'P' },
)
return { a }
