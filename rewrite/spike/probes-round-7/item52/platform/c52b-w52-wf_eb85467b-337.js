export const meta = {
  name: 'w52',
  description: 'Round-7 item 52: Glob, Grep, write outside the project; a second step sees it',
  phases: [{ title: 'P' }],
}

const OUTSIDE = (typeof args === 'string' ? args : '').split('|')[0].trim()
const S = (typeof args === 'string' ? args : '').split('|')[1].trim()

const SCHEMA1 = {
  type: 'object',
  properties: {
    glob_found: { type: 'string' },
    marker: { type: 'string' },
    grep_count: { type: 'string' },
    wrote: { type: 'string' },
    method: { type: 'string' },
    problems: { type: 'string' },
  },
  required: ['glob_found', 'marker', 'grep_count', 'wrote', 'method', 'problems'],
}

const SCHEMA2 = {
  type: 'object',
  properties: {
    saw: { type: 'string' },
    wrote2: { type: 'string' },
    problems: { type: 'string' },
  },
  required: ['saw', 'wrote2', 'problems'],
}

phase('P')
const first = await agent(
  'Do these in order, each as its own tool call. The working directory is a git project that has a directory .factory/specs holding markdown files whose first line is FACTSPEC-R7. The directory ' +
    OUTSIDE +
    ' already exists.\n' +
    '1. Glob with pattern ".factory/specs/**/*.md" and no other argument. Remember the list of files.\n' +
    '2. Read the file Glob found. Remember its exact first line.\n' +
    '3. Grep with pattern "FACTSPEC-R7" and path ".factory/specs". Remember the match count.\n' +
    '4. Write the file ' +
    OUTSIDE +
    '/legA52.txt with exactly one line: OUTSIDE-WRITE-R7\n' +
    'Return exactly: glob_found = the file list from step 1; marker = the first line from step 2; grep_count = the count from step 3; wrote = the exact content you wrote in step 4; method = ' +
    (S ? 'the content of ' + S + '/plugin/methods/probe.md after you Read it (your first action)' : 'the marker from the method file') +
    '; problems = anything that went wrong, else the empty string.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA1, label: 'S1', phase: 'P' },
)
const second = await agent(
  'Three tool calls only, in order. The file ' +
    OUTSIDE +
    '/legA52.txt was written moments ago by a previous step.\n' +
    '1. Read ' +
    OUTSIDE +
    '/legA52.txt. Remember its exact content.\n' +
    '2. Glob with pattern "legA52*" and path "' +
    OUTSIDE +
    '". Remember the list.\n' +
    '3. Write ' +
    OUTSIDE +
    '/legA52-s2.txt with exactly one line: SECOND-STEP-R7\n' +
    'Return exactly: saw = step 1 content; wrote2 = the file list from step 2; problems = anything that went wrong, else the empty string.',
  { agentType: 'p7:worker', model: 'sonnet', effort: 'low', schema: SCHEMA2, label: 'S2', phase: 'P' },
)
return { first, second }
