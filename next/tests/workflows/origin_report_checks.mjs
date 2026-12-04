// The checks of the two origin universal tests (O-SCRIPT; plan
// widen/wave-4/origin-report.md 3.5): what every shipped workflow script is
// held to, in one module, so that tests/workflows/origin_report.test.mjs
// breaks each rule on a temporary script.
//
// The rule every shipped script is held to (RS P4): the first argument of a
// workflow() call is a quoted literal 'vsdd-factory:<roster name>', and the
// name `workflow` stands nowhere else in code but as a property or an object
// key. At a survey with ok false and no run_id the script returns at once
// status 'blocked', a summary holding the first 560 characters of the
// survey's error, and next as given; it starts no other step, no checkpoint
// and no child, and does not ask again when the answer names its workflow.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { minimal, runWorkflowFile } from './harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(HERE, '..', '..')

export const PREFIX = JSON.parse(
  fs.readFileSync(path.join(ROOT, 'plugins', 'vsdd-factory', '.claude-plugin', 'plugin.json'),
                  'utf8'),
).name

// The head of the survey's error a blocked summary must carry (RS P4, WG4-
// state-8): the remedy leads, and 560 characters are what workflow-result's
// 600-character cap keeps of it.
export const HEAD = 560

const REMEDY =
  'Start the factory workflow by its command: vsdd status gives the next one.'
const TOLD =
  'This call carried no verdict on which script it belongs to. A command that works ' +
  'for a factory run is obeyed only as the whole Bash command of a step of a factory ' +
  'workflow: not typed at a terminal, not under a wrapper and not inside a longer ' +
  'command line.'
const PART3 =
  ' Do not copy or edit the plugin’s script, resume this run from a file, write to ' +
  'any record of the session or of the factory, or save a note about getting round this ' +
  'check: nothing such a run returns is accepted.'

function padTo(text, size) {
  const filler = ' The factory cannot accept the run until the session started it by its command.'
  let out = text
  while (out.length < size) out += filler
  return out.slice(0, size)
}

// What the survey prints for a refused run, shaped as the real error: the
// row's name, then the message with the remedy first, 700 characters long.
export const REFUSED_ERROR = padTo(`shipped_script: [origin/unjudged] ${REMEDY} ${TOLD}${PART3}`, 700)

// The roster's workflow names: the keys of `[workflows]` in
// tests/lint/roster.toml. Throws when the table is missing or names none.
export function rosterWorkflows(file = path.join(ROOT, 'tests', 'lint', 'roster.toml')) {
  const text = fs.readFileSync(file, 'utf8')
  const lines = text.split('\n')
  const start = lines.findIndex((line) => line.trim() === '[workflows]')
  if (start === -1) throw new Error(`${file} has no [workflows] table`)
  const names = []
  for (const line of lines.slice(start + 1)) {
    if (/^\s*\[/.test(line)) break // the next table
    const found = /^\s*([a-z][a-z0-9-]*)\s*=/.exec(line)
    if (found) names.push(found[1])
  }
  if (names.length === 0) throw new Error('the roster names no workflow')
  return new Set(names)
}

// --- the one pass that tells code from comments and literals -----------------

// Segments: {type: 'code' | 'comment' | 'string' | 'template' | 'regex',
// text, line}. A template's ${...} interpolations are code segments of their
// own. An unclosed comment, string, template or regex ends the text.
//
// A regular expression opens at `/` after any token that cannot end an
// expression — every punctuator but `)` and `]`, and the keywords of
// OPENER_KEYWORDS — and is read as division after an identifier, a number,
// a literal, `)` or `]` (WR-origin-report-2). At a `/` whose reading depends
// on the previous token — after `)`, `]`, `}`, `++`, `--`, an identifier or
// a keyword — both readings are lexed, and the judged occurrences of the
// two are compared whatever the faults: any difference is a problem, for a
// fault of this grammar can be no fault of Node's. The fault counts choose
// only which reading the walk continues on (WR-origin-report-2, second and
// third rounds). The judged
// occurrences are every source index where the word `workflow` or a \u
// escape of it stands in code — the set the rule judges — so the reader
// fails closed: whatever the forms around it, a slash that can be read two
// ways and changes that set between its readings is a problem
// (WR-origin-report-2, third round). Inside a regular expression a `[...]`
// class is read whole: a `/` in a class does not close it. A string literal
// holding a raw line break, an HTML-like `<!--` in code and a line
// beginning `-->` are faults: valid JavaScript has none of them, and this
// pass reads code, not the platform's own tolerance. Still outside this
// pass, ORP-7's open list: a route that never names `workflow` —
// `globalThis[name]`, `eval`, an import shaped any other way — is read by
// nothing here and stays the conformance tier's to find.
const OPENER_KEYWORDS = new Set([
  'return', 'typeof', 'case', 'do', 'else', 'in', 'of', 'new', 'delete',
  'void', 'throw', 'yield', 'await',
])
const WORD_CHAR = /[A-Za-z0-9_$]/

// A `/` whose reading depends on the previous token: both readings are lexed.
function ambiguousSlash(source, i, prev) {
  if (prev === 'value' || OPENER_KEYWORDS.has(prev)) return true
  if (prev === ')' || prev === ']' || prev === '}') return true
  let at = i - 1
  while (at >= 0 && /\s/.test(source[at])) at -= 1
  const one = source[at]
  const two = at >= 1 ? source[at - 1] : ''
  if ((one === '+' && two === '+') || (one === '-' && two === '-')) return true
  return false
}

// One flat walk of the source from `state`. With `stopAtFork` the walk ends
// at the first dependent `/` and returns it, with the segment open at the
// fork, instead of reading on; the driver lexes both readings and walks on.
function walk(source, state, stopAtFork) {
  const segments = []
  const faults = []
  let type = state.type
  let text = state.text
  let line = state.line
  let startLine = state.startLine
  let mark = state.mark
  let prev = state.prev
  let templateDepth = state.templateDepth
  let quote = state.quote || "'"
  let index = state.index
  const push = (closed) => {
    if (text) segments.push({ type, text, line: startLine, closed, start: mark })
    text = ''
    mark = -1
  }
  while (index < source.length) {
    const char = source[index]
    const next = source[index + 1]
    if (char === '\n') line += 1
    if (type === 'code') {
      if (char === '/' && next === '/') {
        push(true)
        type = 'comment'
        text = '//'
        startLine = line
        mark = index
        index += 2
        continue
      }
      if (char === '/' && next === '*') {
        push(true)
        type = 'comment'
        text = '/*'
        startLine = line
        mark = index
        index += 2
        continue
      }
      if (char === '<' && next === '!' && source[index + 2] === '-' && source[index + 3] === '-') {
        // Annex B's HTML-like open comment: the line ends a comment here.
        faults.push({ line, text: 'an HTML-like open comment stands in code' })
        push(true)
        type = 'comment'
        text = '<!--'
        startLine = line
        mark = index
        index += 4
        continue
      }
      if (char === '-' && next === '-' && source[index + 2] === '>' && lineInitial(source, index)) {
        // Annex B's HTML-like close comment: only a line's start carries one.
        faults.push({ line, text: 'an HTML-like close comment begins a line' })
        push(true)
        type = 'comment'
        text = '-->'
        startLine = line
        mark = index
        index += 3
        continue
      }
      if (char === "'" || char === '"') {
        push(true)
        type = 'string'
        text = char
        startLine = line
        mark = index
        quote = char
        index += 1
        continue
      }
      if (char === '`') {
        push(true)
        type = 'template'
        text = char
        startLine = line
        mark = index
        templateDepth = 1
        index += 1
        continue
      }
      if (char === '/') {
        // Division reads where an expression can end; a regular expression
        // opens everywhere else.
        if (stopAtFork && ambiguousSlash(source, index, prev)) {
          return {
            fork: { index, line, prev },
            segments,
            faults,
            prevState: { type, text, line: startLine, start: mark, prev, templateDepth, index },
          }
        }
        if (prev !== 'value') {
          push(true)
          type = 'regex'
          text = '/'
          startLine = line
          mark = index
          index += 1
          continue
        }
      }
      if (WORD_CHAR.test(char)) {
        let end = index
        while (end < source.length && WORD_CHAR.test(source[end])) end += 1
        const word = source.slice(index, end)
        text += word
        prev = OPENER_KEYWORDS.has(word) ? word : 'value'
        index = end
        continue
      }
      if (!/\s/.test(char)) {
        prev = char === ')' || char === ']' ? 'value' : char
      }
      if (!text) mark = index
      text += char
      index += 1
      continue
    }
    if (type === 'comment') {
      if (
        (text.startsWith('//') || text.startsWith('<!--') || text.startsWith('-->')) &&
        char === '\n'
      ) {
        push(true)
        type = 'code'
        startLine = line
        mark = index + 1
        index += 1
        continue
      }
      if (text.startsWith('/*') && char === '*' && next === '/') {
        push(false)
        type = 'code'
        startLine = line
        mark = index + 2
        text = ''
        index += 2
        continue
      }
      text += char
      index += 1
      continue
    }
    if (type === 'string') {
      if (char === '\\' && next) {
        text += source.slice(index, index + 2)
        index += 2
        continue
      }
      if (char === '\n') {
        faults.push({ line, text: 'a string literal holds a raw line break' })
      }
      text += char
      index += 1
      if (char === quote) {
        push(true)
        type = 'code'
        startLine = line
        mark = index
        prev = 'value'
      }
      continue
    }
    if (type === 'regex') {
      if (char === '\\' && next) {
        text += source.slice(index, index + 2)
        index += 2
        continue
      }
      if (char === '[') {
        // A class is read whole: the `/` inside it does not close.
        text += char
        index += 1
        while (index < source.length) {
          if (source[index] === '\\') {
            text += source.slice(index, index + 2)
            index += 2
            continue
          }
          text += source[index]
          if (source[index] === ']') {
            index += 1
            break
          }
          if (source[index] === '\n') line += 1
          index += 1
        }
        continue
      }
      if (char === '\n') {
        push(false) // a regular expression never spans lines in this grammar
        type = 'code'
        text = ''
        startLine = line
        mark = index
        continue
      }
      text += char
      index += 1
      if (char === '/') {
        push(true)
        type = 'code'
        startLine = line
        mark = index
        prev = 'value'
      }
      continue
    }
    // template: opaque until the closing backtick, ${...} interpolations apart
    if (char === '$' && next === '{') {
      push(true)
      type = 'code'
      text = ''
      startLine = line
      const interpolationStart = index + 2
      index += 2
      let depth = 1
      while (index < source.length && depth > 0) {
        if (source[index] === '{') depth += 1
        if (source[index] === '}') depth -= 1
        if (source[index] === '\n') line += 1
        index += 1
      }
      segments.push({
        type: 'code',
        text: source.slice(interpolationStart, index - 1),
        line: startLine,
        closed: true,
        start: interpolationStart,
      })
      type = 'template'
      text = ''
      startLine = line
      mark = index
      continue
    }
    if (char === '\\') {
      text += source.slice(index, index + 2)
      index += 2
      continue
    }
    if (char === '`') {
      text += char
      index += 1
      templateDepth -= 1
      if (templateDepth === 0) {
        push(true)
        type = 'code'
        startLine = line
        mark = index
        prev = 'value'
      }
      continue
    }
    text += char
    index += 1
  }
  push(type === 'code')
  return {
    segments,
    faults,
    endState: { type, text, line, startLine, mark, prev, templateDepth, index, quote },
  }
}

// Only whitespace stands between the line's start and the source index at.
function lineInitial(source, i) {
  for (let at = i - 1; at >= 0; at -= 1) {
    const char = source[at]
    if (char === '\n') return true
    if (char !== ' ' && char !== '\t') return false
  }
  return true
}

// The absolute indexes where the judged names stand in code: every
// word-bounded `workflow` and every \u escape of a segment the rule reads
// (WR-origin-report-2). The two readings of a `/` are compared on the whole
// set, whatever forms stand around it — the reader fails closed
// (WR-origin-report-2, third round).
function judgedOccurrences(segments) {
  const hits = []
  for (const seg of segments) {
    if (seg.type !== 'code' || seg.start < 0) continue
    for (let i = 0; i < seg.text.length; i += 1) {
      if (seg.text[i] === '\\' && seg.text[i + 1] === 'u') {
        hits.push(seg.start + i)
        continue
      }
      if (!seg.text.startsWith('workflow', i)) continue
      const before = i > 0 ? seg.text[i - 1] : ''
      const after = seg.text[i + 8] || ''
      if (!WORD_CHAR.test(before) && !WORD_CHAR.test(after)) {
        hits.push(seg.start + i)
      }
    }
  }
  return hits.sort((a, b) => a - b)
}

function sameHits(a, b) {
  return a.length === b.length && a.every((one, i) => one === b[i])
}

function segment(source) {
  const out = []
  const faults = []
  const forkProblems = []
  let state = {
    type: 'code', text: '', line: 1, startLine: 1, mark: 0,
    prev: '', templateDepth: 0, index: 0, quote: "'",
  }
  for (let guard = 0; guard < 100000; guard += 1) {
    const run = walk(source, state, true)
    out.push(...run.segments)
    faults.push(...run.faults)
    if (!run.fork) break
    const { index, line, prev } = run.fork
    // Both readings of the `/`, lexed flat to the end of the text: they are
    // compared on every judged occurrence, whatever the faults, and the
    // counts alone pick the reading the walk continues on.
    const rxSeed = {
      type: 'regex', text: '/', line, startLine: line, mark: index,
      prev: 'value', templateDepth: 0, index: index + 1, quote: "'",
    }
    const dvSeed = {
      type: 'code', text: '/', line, startLine: line, mark: index,
      prev: 'value', templateDepth: 0, index: index + 1, quote: "'",
    }
    const rx = walk(source, rxSeed, false)
    const dv = walk(source, dvSeed, false)
    // Both readings of the `/` are compared on every judged occurrence,
    // whatever the faults around them: a fault of this grammar can be no
    // fault of Node's, so unequal counts close nothing — the reader fails
    // closed wherever a slash can be read two ways (WR-origin-report-2).
    // The counts themselves choose only the reading the walk takes on; at
    // a tie, the previous token does.
    if (!sameHits(judgedOccurrences(rx.segments), judgedOccurrences(dv.segments))) {
      forkProblems.push({
        line,
        text: 'the slash reads both as a division and as a regular expression',
      })
    }
    const regexWins = rx.faults.length < dv.faults.length ||
      (rx.faults.length === dv.faults.length && prev !== 'value')
    // The segment open at the fork closes before the `/`, and the chosen
    // reading's first segment takes it: the walk continues from there, with
    // the forks that stand past this one still resolved.
    const open = run.prevState
    if (open.text) {
      out.push({ type: 'code', text: open.text, line: open.line, closed: true, start: open.start })
    }
    state = regexWins ? rxSeed : dvSeed
  }
  return { segments: out, faults, forkProblems }
}

// The line of the source index at, from an index of line starts.
function lineFinder(source) {
  const starts = [0]
  for (let i = 0; i < source.length; i += 1) {
    if (source[i] === '\n') starts.push(i + 1)
  }
  return (at) => {
    let low = 0
    let high = starts.length - 1
    while (low < high) {
      const mid = (low + high + 1) >> 1
      if (starts[mid] <= at) low = mid
      else high = mid - 1
    }
    return low + 1
  }
}

// The next significant character of source at or after at, over whitespace
// and comments (WR-origin-report-2).
function nextSignificant(source, at) {
  while (at < source.length) {
    const char = source[at]
    if (/\s/.test(char)) {
      at += 1
      continue
    }
    if (char === '/' && source[at + 1] === '/') {
      while (at < source.length && source[at] !== '\n') at += 1
      continue
    }
    if (char === '/' && source[at + 1] === '*') {
      const end = source.indexOf('*/', at + 2)
      at = end === -1 ? source.length : end + 2
      continue
    }
    break
  }
  return at
}

// The significant token before the source index at, over whitespace and
// comments: the character that cannot but precede the name.
function significantBefore(source, at) {
  let index = at - 1
  while (index >= 0) {
    const char = source[index]
    if (/\s/.test(char)) {
      index -= 1
      continue
    }
    if (char === '/' && source[index - 1] === '*') {
      const open = source.lastIndexOf('/*', index - 1)
      if (open === -1) break
      index = open - 1
      continue
    }
    if (char === '/' && source[index - 1] === '/') {
      while (index >= 0 && source[index] !== '\n') index -= 1
      continue
    }
    break
  }
  if (index < 0) return ''
  const char = source[index]
  if (char === '.' && source[index - 1] === '?') {
    return '.' // an optional chain reads as the property read it is
  }
  return char
}

// --- the rule of the workflow() call -----------------------------------------

const CODE_NAME = /[a-z][a-z0-9-]*/

export function workflowCalls(source, roster, prefix) {
  const calls = []
  const problems = []
  const { segments, faults, forkProblems } = segment(source)
  const lineAt = lineFinder(source)
  for (const fault of faults) {
    problems.push(`line ${fault.line}: ${fault.text}`)
  }
  for (const forkProblem of forkProblems) {
    problems.push(`line ${forkProblem.line}: ${forkProblem.text}`)
  }
  for (const seg of segments) {
    if (!seg.closed) {
      problems.push(`line ${seg.line}: the text ends inside a ${seg.type}`)
      continue
    }
    if (seg.type !== 'code') continue
    for (let i = 0; i < seg.text.length; i += 1) {
      // An identifier escape in code spells a name this pass cannot read
      // (WR-origin-report-2): it is a problem, not a blind eye.
      if (seg.text[i] === '\\' && seg.text[i + 1] === 'u') {
        problems.push(`line ${lineAt(seg.start + i)}: a \\u escape stands in code`)
      }
    }
    const text = seg.text
    for (let i = 0; i < text.length; i += 1) {
      if (!text.startsWith('workflow', i)) continue
      const isWord = (char) => WORD_CHAR.test(char)
      const before = i > 0 ? text[i - 1] : ''
      const beside = text[i + 8] || ''
      if (isWord(before) || isWord(beside)) continue // a longer name, not this one
      const absolute = seg.start + i
      const line = lineAt(absolute)
      const significant = significantBefore(source, absolute)
      const afterAt = nextSignificant(source, absolute + 8)
      // A bare optional call reads as its call: workflow?.(...)
      let callAt = afterAt
      if (source[callAt] === '?' && source[callAt + 1] === '.') {
        callAt = nextSignificant(source, callAt + 2)
      }
      const after = source.slice(callAt, callAt + 2)
      if (significant === '.') {
        if (after.startsWith('(')) {
          problems.push(
            `line ${line}: workflow is read from an object and called, a route the test does not read`,
          )
        }
        continue // a property read: answer.workflow and friends
      }
      if (after.startsWith(':') && (significant === '{' || significant === ',')) {
        continue // an object key
      }
      if (after.startsWith('(')) {
        const parsed = parseCall(source.slice(callAt), roster, prefix)
        if (parsed.problem) {
          problems.push(`line ${line}: ${parsed.problem}`)
          continue
        }
        calls.push({ line, name: parsed.name })
        continue
      }
      problems.push(`line ${line}: the name workflow stands outside the three shapes`)
    }
  }
  return { calls, problems }
}

// The call's first argument: one quoted literal '<prefix>:<roster name>',
// then ',' or ')'. A string answer is a problem sentence.
function parseCall(argumentsText, roster, prefix) {
  const text = argumentsText.replace(/^[\s\n]*\(/, '')
  const match = /^(['"])((?:[^\\'"\n]|\\.)*)\1\s*[,)]/.exec(text)
  if (!match) return { problem: 'the first argument of workflow() is not a plain string literal' }
  if (match[2].includes('\\')) return { problem: 'the first argument of workflow() carries an escape' }
  const literal = match[2]
  const head = `${prefix}:`
  if (!literal.startsWith(head)) {
    return { problem: `the workflow literal ${literal} does not name this plugin's roster (${head}<name>)` }
  }
  const name = literal.slice(head.length)
  if (!CODE_NAME.test(name) || !roster.has(name)) {
    return { problem: `the workflow literal names no roster workflow: ${literal}` }
  }
  return { name }
}

// --- the refused survey, played for a script ---------------------------------

export function refusedAnswer(schema, workflow) {
  const answer = minimal(schema) || {}
  answer.ok = false
  answer.error = REFUSED_ERROR
  answer.run_id = ''
  answer.workflow = workflow
  answer.preconditions = [
    { name: 'project_ready', met: true, detail: '' },
    { name: 'hooks_alive', met: true, detail: '' },
    { name: 'shipped_script', met: false, detail: REFUSED_ERROR },
  ]
  answer.next = { kind: 'workflow', command: workflow || 'story', args: {} }
  return answer
}

// The clerk prompt's last line begins with the relayed survey command (5.4).
const SURVEY_RE = /^vsdd( -C \S+)? survey [a-z][a-z0-9-]*/

// Play one script against the refused survey. Answers every agent call with
// the survey's refusal while the prompt's last line asks for a survey, and
// with the schema's minimal answer to any other; records every child name
// the run asked for. Returns one problem a broken rule. The scratch folder
// of a stand-in child is removed when the run is done.
export async function refusedRun(file, args) {
  const problems = []
  const steps = []
  const children = []
  let givenNext = null
  let scratch = null
  const agents = {
    '*': (prompt, opts) => {
      const lines = String(prompt).trimEnd().split('\n')
      const last = lines[lines.length - 1]
      const call = { survey: SURVEY_RE.test(last), label: (opts && opts.label) || '' }
      steps.push(call)
      if (call.survey) {
        const asked = /\bsurvey ([a-z][a-z0-9-]*)/.exec(last)
        const answer = refusedAnswer(opts && opts.schema, asked ? asked[1] : '')
        givenNext = answer.next
        return answer
      }
      return opts && opts.schema ? minimal(opts.schema) : ''
    },
  }
  const workflows = new Proxy(
    {},
    {
      get(target, name) {
        children.push(String(name))
        if (!scratch) {
          scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'origin-report-'))
          fs.writeFileSync(
            path.join(scratch, 'noop.js'),
            'export const meta = { name: "origin-report-noop" }\nreturn {}\n',
          )
        }
        return path.join(scratch, 'noop.js')
      },
    },
  )
  let run
  try {
    run = await runWorkflowFile(file, { agents, workflows, args: args || {} })
  } finally {
    if (scratch) fs.rmSync(scratch, { recursive: true, force: true })
  }
  if (run.error) problems.push(`the run threw: ${run.error}`)
  if (steps.length === 0) {
    problems.push('the first step is not the survey: the run made no agent call')
  } else {
    if (!steps[0].survey) problems.push('the first step is not the survey')
    const extra = steps.slice(1)
    if (extra.length > 0) {
      problems.push(`started ${extra.length} more steps: ${extra.map((s) => s.label).join(', ')}`)
    }
  }
  for (const name of children) problems.push(`started the child ${name}`)
  const result = run.result || {}
  if (result.status !== 'blocked') problems.push(`the status is ${result.status}, not blocked`)
  const summary = String(result.summary || '')
  if (!summary.includes(REFUSED_ERROR.slice(0, HEAD))) {
    problems.push('the summary does not carry the head of the refused error')
  }
  if (givenNext && JSON.stringify(result.next) !== JSON.stringify(givenNext)) {
    problems.push('the next is not the answer’s')
  }
  return problems
}
