---
kind: topic
id: prelude-converge
package: B4a
sources: [pipeline.md#2.11.1, pipeline.md#2.7, BLUEPRINT.md#4.14]
---

# Prelude judge() and converge()

`judge()` and `converge()`: the single source of the convergence rule as code. The rule in words is
[[topic:convergence]]; the tool's Python copy is held to this code by conformance fixtures, and the
tool's result is the one guards read. At the specification perimeter alone, a claim the review leaves
unresolved is open as the reviewer rates it now while it still blocks at its rating or a higher one.
A rating falls only at a lower severity, still blocking or out of the loop where it no longer blocks
(by that severity itself, or for want of an anchor, a place or its grounding), and then only with
the claim check's sentence, which names it with both ratings; without the sentence the earlier
rating stands and the finding stays open. A key raised again at the same or a higher severity that
no longer blocks has not fallen: the earlier rating stands and the finding stays open — a rating
never falls in silence. A note of blanks, controls or invisible characters alone is no sentence.

```js
const HARD = ['critical', 'high']

const REACH = {
  spec: ['unit', 'integration', 'system', 'spec'], plan: ['unit', 'integration', 'system', 'spec'],
  story: ['unit'], wave: ['unit', 'integration'], release: ['unit', 'integration', 'system'],
}

function judge(findings, perimeter, waived) {
  const v = { blocking: [], advisory: [], deferred: [], spec_gaps: [] }
  for (const f of findings || []) {
    // Holdout is exempt from the location and grounding conditions (blueprint 4.10).
    const placed = f.category === 'holdout' || Boolean(f.location && f.location.path)
    // grounded === false is the tool's own mark that a finding is not grounded (topics/verdicts.md):
    // not hard, whatever its severity. An absent mark leaves the judgement to the other conditions.
    const hard = HARD.includes(f.severity) && (f.category === 'holdout' || Boolean(f.spec_ref || f.repro)) && placed && f.grounded !== false
    if ((waived || []).includes(f.key)) v.advisory.push(f)
    else if (REACH[perimeter].includes(f.scope)) (hard ? v.blocking : v.advisory).push(f)
    else if (f.scope === 'spec') (hard ? v.spec_gaps : v.advisory).push(f)
    else v.deferred.push(f)
  }
  return v
}

async function converge(c) {
  const raised = new Map()
  const waived = (c.waived || []).slice()
  const dismissed = []
  const disputed = new Set()
  const notes = new Map() // the fixer's dispute notes, by key: the arbiter sees them, no one else does
  const used = c.used || 0
  let claims = [], open = [], advisory = [], deferred = [], gaps = [], head = '', pass = 0, extra = 0
  const verdict = (outcome, reason) => ({ perimeter: c.perimeter, subject: c.subject, head, passes: pass, rounds_used: used + pass, outcome, reason, blocking: open, advisory, deferred, dismissed, coverage_missing: gaps })
  // An item that no reviewer marked checked is itself a finding, so the fixer is called and the loop can end.
  const uncovered = (item) => ({ key: `coverage:${c.subject}:${item}`, title: `Not accounted for: ${item}`, severity: 'high', category: 'coverage', scope: REACH[c.perimeter][0], owner: 'test-writer', location: { path: '' }, spec_ref: item, repro: '', observed: 'No reviewer marked this item checked.', expected: 'A test or another evidence route covers it.' })
  while (used + pass < c.cap + extra) { // the cap counts across runs
    pass++
    const r = await c.review(pass, claims, gaps)
    if (r && r.blocked) return verdict('blocked', 'reviewer_blocked'); if (!r || !r.ok) return verdict('failed', 'no_result') // a decision opens at once; not a failed run
    head = r.head
    const j = judge(r.findings, c.perimeter, waived)
    const before = new Map(claims.map((k) => [k.key, raised.get(k.key)])); j.blocking.forEach((f) => raised.set(f.key, f))
    const checked = new Map((r.claim_checks || []).map((k) => [k.key, k.outcome])); const said = new Map((r.claim_checks || []).map((k) => [k.key, typeof k.note === 'string' ? k.note : '']))
    for (const k of claims) if (checked.get(k.key) === 'withdrawn') dismissed.push({ key: k.key, by: 'reviewer', reason: 'Withdrawn on re-review.' })
    // The small rule (topics/convergence.md, row 74 term ii; ORCH-737, ORCH-829): at the perimeter `spec`, a claim of the pass before that the review leaves unresolved is open as rated
    // now while it still blocks at its rating or a higher one (A); raised again at its rating or a higher one where it no longer blocks (no anchor, no place or no grounding), it has not fallen and stays open as the pass before rated it; a rating falls only at a lower severity, still
    // blocking (B) or out of the loop where it no longer blocks (D), and then only with the claim check's sentence, which carries fell_from and fell_note; without the sentence the pass before's rating stands (C, E); F, another perimeter, and `raised` in step with the rule (C holds `was`, B and D the stamped entry) answer as the row says.
    const calmed = new Set(), LEVELS = ['critical', 'high', 'medium', 'low'], rank = (s) => LEVELS.indexOf(s)
    if (c.perimeter === 'spec') for (const k of claims) { if (['resolved', 'withdrawn'].includes(checked.get(k.key))) continue
      const was = before.get(k.key), at = j.blocking.findIndex((f) => f.key === k.key), spot = at < 0 ? j.advisory.findIndex((f) => f.key === k.key) : -1
      const now = was && (at >= 0 || spot >= 0) ? (at >= 0 ? j.blocking[at] : j.advisory[spot]) : null, note = said.get(k.key) || ''
      if (!now || rank(now.severity) <= rank(was.severity)) continue // F, or A: at its rating or a higher one, blocking or not — a lost anchor is no fall (ORCH-829)
      if (!/[^\x00-\x20\x7f-\xa0\xad\u034f\u061c\u115f\u1160\u1680\u17b4\u17b5\u180b-\u180f\u2000-\u200f\u2028-\u202f\u205f-\u206f\u2800\u3000\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\u{1bca0}-\u{1bca3}\u{1d173}-\u{1d17a}\u{e0000}-\u{e0fff}]/u.test(note)) { if (at >= 0) { j.blocking[at] = was; raised.set(k.key, was) } continue } // C, E: no fall in silence; C holds the standing rating
      const stamped = { ...now, fell_from: was.severity, fell_note: note }; raised.set(k.key, stamped) // B, D: open as rated now, both ratings carried
      if (at >= 0) j.blocking[at] = stamped; else { j.advisory[spot] = stamped; calmed.add(k.key) } // D stands in the advisory list, not open
    }
    const still = claims.filter((k) => !['resolved', 'withdrawn'].includes(checked.get(k.key)) && !calmed.has(k.key)).map((k) => raised.get(k.key))
    gaps = (r.coverage_missing || []).filter((item) => !waived.includes(`coverage:${c.subject}:${item}`)); const cov = gaps.map(uncovered)
    cov.forEach((f) => raised.set(f.key, f))
    open = j.blocking.concat(still.filter((f) => f && f.category !== 'coverage' && !j.blocking.some((b) => b.key === f.key)), cov)
    advisory = j.advisory
    deferred = deferred.concat(j.deferred)
    if (j.spec_gaps.length) { open = j.spec_gaps; return verdict('blocked', 'spec_gap') }
    if (!open.length) return verdict('converged', 'clean')
    const shownOpen = c.holder ? open : open.filter((f) => !walled(f))
    if (used + pass >= c.cap + extra) {
      if (c.direct && !extra) extra = 1 // the arbiter is skipped; the extra round is the person's
      else if (extra || !c.arbitrate) break
      else if (!shownOpen.length) extra = 1 // nothing the arbiter may see: the walled findings hold, one more pass runs
      else {
        const a = await c.arbitrate(shownOpen, pass, notes)
        const ruled = new Map(((a && a.rulings) || []).map((x) => [x.key, x])); const upheld = []
        for (const f of shownOpen) {
          const x = ruled.get(f.key)
          if (x && x.ruling === 'spec_gap') { open = [f]; return verdict('blocked', 'spec_gap') }
          // Only a finding the builder disputed can be dismissed, and never a critical or security finding.
          if (x && x.ruling === 'not_defect' && disputed.has(f.key) && f.severity !== 'critical' && f.category !== 'security') {
            dismissed.push({ key: f.key, by: 'arbiter', reason: x.reason })
            waived.push(f.key)
          } else upheld.push(f)
        }
        open = c.holder ? upheld : upheld.concat(open.filter((f) => walled(f))) // the rulings left it; a walled finding stays open, never dismissed (and never left the holder's list)
        if (!open.length) return verdict('converged', 'clean')
        extra = 1
      }
    }
    const fixOpen = c.holder ? open : open.filter((f) => !walled(f)) // open as the rulings left it now, not the list before them
    const fx = fixOpen.length ? await c.fix(fixOpen, c.holder ? advisory : advisory.filter((f) => !walled(f)), pass) : { ok: true, resolutions: [] }
    if (!fx || !fx.ok) return verdict('failed', 'no_result')
    const how = new Map((fx.resolutions || []).map((x) => [x.key, x]))
    // A claim is structured data: no title, quote or fixer text; a holdout claim is the key alone. The disputed note travels only to the arbiter (P3SEAM-14), through c.arbitrate's notes map.
    claims = open.map((f) => {
      const h = how.get(f.key) || {}
      if (!c.holder && walled(f)) return { key: f.key, resolution: 'held', commit: '' } // held before any dispute: a walled key never enters disputed or notes (WR-prelude-C2-3)
      if (h.resolution === 'disputed') { disputed.add(f.key); notes.set(f.key, h.note || '') }
      if (f.category === 'holdout') return { key: f.key, resolution: h.resolution || 'fixed', commit: h.commit || '' }
      const where = f.location ? { path: f.location.path, line_start: f.location.line_start, line_end: f.location.line_end } : {}; return { key: f.key, ...where, resolution: h.resolution || 'fixed', commit: h.commit || '' }
    })
  }
  return verdict('blocked', 'cap')
}
```

The verdict is not a command and is not stored as a record of its own: after the checkpoint the verdict
is in the unit's closure record ([[record:closure]]). The tool computes the same object from the stored
passes, as a function that `vsdd gate demo`, `vsdd story deliver`, the survey and the checkpoint call,
from the records and by the rules of [[topic:verdicts]].


## The close's advisory words

The verdict carries `advisory` whole, and the close summary says what was taken as advisory (ORCH-2298).
The prelude's `advisoryWords(list, waived)` words the clause — `nothing blocking; <n> advisory, the
highest <severity>`, the severity picked critical before high before medium before low, and the empty
string for an empty list. The clause names no finding: nothing of any finding stands in it but that
count and severity word, and the findings themselves are read in the decision's packet where the close
opens a decision, and with `vsdd review show <unit>` at any close; both wall a walled finding
(topics/walled-findings.md). The helper takes the loop's waivers as its second argument and drops,
before it words anything, each finding whose key they hold: a finding the person waived is not counted
and lifts no highest severity, as the packet of the same close has it (ORCH-2313). A key that stands
twice in the list is counted once, at the more severe of its ratings. The
clause rides the plan's done summary and each of the judged scripts' own close sentences: in story.js
from the advisory findings of every loop of the run that converged, in spec.js and feature.js from the
specification loop's together with the scenario loop's, and only where every loop the run ran converged
— where a loop stopped at its cap the summary is the plain sentence byte for byte. A close with no
advisory finding prints its summary byte for byte as it would without the helper; no status, no
decision and no step changes.


## The callbacks

Every later workflow unit builds its `converge()` callbacks against these four contracts, which the
loop reads in this order:

- `c.review(pass, claims, gaps)` returns `{ ok, head, findings, claim_checks, coverage_missing }`,
  or `{ ok: false, blocked: true }` when a reviewer returned blocked (a decision opens at once; the
  verdict is `blocked`, `reviewer_blocked`). `claims` are the claims of the last pass's findings,
  `gaps` the coverage items still missing; the reviewer answers them through `claim_checks`.
- `c.fix(open, advisory, pass)` returns `{ ok, resolutions: [{ key, resolution: 'fixed' | 'disputed', commit, note }] }`.
  The `note` of a disputed resolution travels only to the arbiter, through `notes`.
- `c.arbitrate(open, pass, notes)` returns `{ rulings: [{ key, ruling: 'defect' | 'not_defect' | 'spec_gap', reason }] }`
  (optional: without it the loop breaks at the cap as `blocked`, `cap`). `notes` is a Map from key
  to the disputing builder's note, for the arbitration prompt only (P3SEAM-14).
- `c.used` is the passes or rounds this unit already used in earlier runs (from the survey): the cap
  counts across runs.


## `c.direct` and `c.holder`

`c.direct` (a person's `direct`; D1) is set by the script's caller: at the cap the arbiter is not
called and nothing is dismissed — one more fix and one more round run, and the verdict is `converged`
or `blocked, cap` as the findings go. `c.holder` says the loop's fixer and arbiter may read `holdout`
(RW P3): without it a finding that is `walled()` — the category `holdout`, or a location under a
`.factory/holdout/` tree, read the way a path is (backslashes are slashes, `..` collapses, an
absolute path too, and the reading never throws) — is withheld from both, the claim of a walled
finding is `{key, resolution: 'held', commit: ''}`, and the walled finding stays open and never
enters `disputed`. The verdict's keys, outcomes and reasons do not change.
