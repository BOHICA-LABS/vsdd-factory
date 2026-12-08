# Rolling story delivery: a proposal for release 1.1

**This folder is a proposal. It is no part of 1.0.** Nothing in it is built, nothing in `next/` or
`rewrite/spec/` is changed by it, and no builder, fixer or reviewer of 1.0 reads it as a rule.
`rewrite/BLUEPRINT.md` and `rewrite/design/` stay the design of 1.0.

Laid into the record by the orchestrating session at 01:59 on 2026-12-08, from the design work
of 2026-12-07 and 2026-12-08 (three review rounds, three revisions).

## What it is

The owner's text of 2026-12-07 asks for stories to be delivered as they become ready ("rolling, not
wave by wave"). The answer relayed for USER row 114 is: rolling delivery is the first release after
1.0, numbered 1.1, designed and specified in full now and built the moment 1.0 is published; nothing
of it enters 1.0. **Those relayed words are not yet confirmed by the owner**, and the thirteen
decisions of `OPEN-DECISIONS.md` are theirs; USER row 118 of `rewrite/STATE.md` puts them.

## The documents

| File | What it holds |
|---|---|
| `DESIGN.md` | The design, written under the recommendation of each open decision. |
| `SPEC-DELTA.md` | Every page, table and schema of `rewrite/spec/` that would change, as it would read. |
| `BUILD-PLAN.md` | The units, their worlds and break rows, the first slice, the proofs. |
| `OPEN-DECISIONS.md` | OD-1 to OD-13: the question, the ways, what each costs, the recommendation. |
| `SPEC-QUESTIONS.md` | Questions the specification of 1.0 left open that the design had to answer. |
| `REVIEW-RESPONSES.md` | What each review finding changed, revision by revision. |
| `maps/` | Six readings of 1.0 as built, which the design rests on. |
| `reviews/` | The three reviews of round 1 and the three independent confirmations. |

## Where it stands

- Revision 3 is **confirmed** by an independent reviewer (`reviews/confirm-3.md`): no blocker and no
  major is open; every claim about 1.0 that the design rests on was read again in the code.
- **Five minors are open** and are not yet worked in (C3-1 to C3-5 of `reviews/confirm-3.md`): the
  wait for a merge without its record has a bound and no pace; one break row of the route's unit
  predates revision 1; a team run whose wait ran out has two summaries; the rolling proof's fixture
  gives three stories no priority; the frontier's counts do not place the state `merging`.
- The design was read against the tree of 2026-12-08 before the close-out of 1.0 ended. It is read
  against the released tree again before a line of 1.1 is built.
