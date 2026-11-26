export const meta = {
  name: 'resB',
  description: 'Round-9 P9-12: a 52000-byte step result through one typed step',
  phases: [{ title: 'P' }],
}

const SCHEMA = {
  type: 'object',
  properties: { payload: { type: 'string' } },
  required: ['payload'],
}

phase('P')
const a = await agent(
  'Step 1 of a platform probe. Do exactly this, nothing else.\n' +
  '1. Run exactly one Bash command: cat ~/.vsdd-probes/round-9-sizes.kin5Be/project/bigB.txt\n' +
  '2. Call StructuredOutput with payload set to the ENTIRE standard output of that cat, byte for byte, from the first character to the final newline. Change nothing, add nothing.',
  { agentType: 'p9s:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'MAKE', phase: 'P' },
)
const len = a.payload.length
let ck = 0
for (let i = 0; i < a.payload.length; i++) { ck = (ck * 31 + a.payload.charCodeAt(i)) % 99991 }
const b = await agent(
  'Step 2 of a platform probe. Between the markers BEGIN9 and END9 below stands a payload. ' +
  'Feed EXACTLY that payload (the lines between the marker lines, with their final newline) into the program ~/.vsdd-probes/round-9-sizes.kin5Be/plugin/bin/register in ONE Bash call, through a quoted heredoc, like:\n' +
  "cat <<'R9EOF' | ~/.vsdd-probes/round-9-sizes.kin5Be/plugin/bin/register\n" +
  '<the payload lines>\n' +
  'R9EOF\n' +
  'Begin markers:\n' +
  'BEGIN9\n' + a.payload + 'END9\n' +
  'End markers were reached. Report the register line verbatim.',
  { agentType: 'p9s:worker', model: 'sonnet', effort: 'low', schema: SCHEMA, label: 'RELAY', phase: 'P' },
)
return { recv_bytes: len, recv_ckpt_mod99991: ck, register_line: b.payload }
