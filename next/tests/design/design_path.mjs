// The node reader of the design's files (CI-F2, wave-5 release-tools): the
// exact twin of tools/check.py's `design_path`. A reading test imports
//
//     import { designPath } from '../design/design_path.mjs'
//
// and never builds a path from rewrite/spec. Homes, in order: the copies
// under tests/design/ (made by fill.py --write at cutover step X8), the
// spec beside the tree that stages next/ (before the promotion, X3), and
// the spec inside the promoted root (after it). Neither home: the checker's
// "cannot measure" sentence, word for word.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url)) // next/tests/design
const NEXT = path.resolve(HERE, '..', '..') // next/

const ROOTS = [
  HERE,
  path.resolve(NEXT, '..', 'rewrite', 'spec'),
  path.join(NEXT, 'rewrite', 'spec'),
]

export function designPath(rel) {
  for (const base of ROOTS) {
    const candidate = path.join(base, rel)
    if (fs.existsSync(candidate)) return candidate
  }
  throw new Error(
    `cannot measure: the design file ${rel} is in neither next/tests/design nor rewrite/spec`,
  )
}
