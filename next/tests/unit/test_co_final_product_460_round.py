"""The close-out round co-final-product-460's own tests (ORCH-2298).

The scripts' half of part (3) of ORCH-722: a close summary says what was
taken as advisory. Measured before the fix (base c1097616, 2026-12-11, the
scripts' scenario harnesses, node alone): a plan run whose review returned
two unanchored high findings answered done with ``The plan is scheduled and
reviewed. 2 stories in 2 waves, about 9 agents.``, no decision and no packet —
byte for byte the clean close's sentence; the same held for spec.js, feature.js,
story.js, wave.js and verify.js.

What this unit holds, after its third pass (r3) took the findings' names out of
the clause (a walled finding's own key could reach a close summary, which the
base never prints):

1. each of the six scripts carries the advisory clause at its close, and the
   clean sentence's words stand whole inside the template (a close with no
   advisory finding prints the base's sentence byte for byte — the node tests
   of tests/workflows hold that behaviorally; here the splice itself is held);
2. the two pages of the design the entry owns say the clause as built — its
   count and highest severity, and that it names no finding — and stand under
   the lint's cap of 16,384 bytes.

Not built, as the entry words it: that an unanchored severe finding blocks,
or that a close opens a decision over one — no status, decision or step
changes, and nothing here pins such a change.
"""

from __future__ import annotations

from pathlib import Path

from tests.design import design_path

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"
PRELUDE = NEXT / "workflow-lib" / "prelude.js"

#: The script splice the entry makes, per script: the clean sentence's words
#: stand whole in the template, the clause joined where the verdict has one.
SPLICES = [
    ("plan.js", "The plan is scheduled and reviewed${advice}. ${items.length} stories in ${waves} waves, about ${agentsEstimate} agents."),
    ("spec.js", "The specification is reviewed${advice}; the checkpoint opens the decision."),
    ("feature.js", "The amended specification is reviewed${advice}; the checkpoint opens the decision."),
    ("feature.js", "The specification is evolved and reviewed${advice}; the checkpoint opens the decision."),
    ("story.js", "Story ${sid} is merged at ${out.merged_sha}${advice}."),
    ("wave.js", "Wave ${W} passed its gate after ${v.passes} round(s)${advice}."),
    ("verify.js", "round(s)${advice}."),
]


#: The helper's call per script, as this pass words it: each caller hands the
#: very waivers it gave its loop (the survey's, the story's unit's).
CALLS = [
    ("plan.js", "advisoryWords(v.advisory, s.waived || [])", 1),
    ("spec.js", "advisoryWords(specAdvice.concat(sv.advisory), Array.isArray(s.waived) ? s.waived : [])", 1),
    ("feature.js", "advisoryWords(specAdvice.concat(sv.advisory), Array.isArray(s.waived) ? s.waived : [])", 1),
    ("story.js", "advisoryWords(advised, u.waived || [])", 2),
    ("wave.js", "advisoryWords(v.advisory, s.waived || [])", 1),
    ("verify.js", "advisoryWords(v.advisory, s.waived || [])", 1),
]


def test_each_scripts_close_carries_the_clause_and_keeps_the_clean_sentence():
    """The splice per script: the clause is joined at the verdict, the clean
    words stand whole, each caller hands its loop's own waivers, and the helper
    the clause words is the prelude's, with its list and its waivers."""
    for name, needle in SPLICES:
        text = (PLUGIN / "workflows" / name).read_text(encoding="utf-8")
        assert text.count(needle) == 1, f"{name}: the splice for ORCH-2298 stands once, word for word"
    for name, call, count in CALLS:
        text = (PLUGIN / "workflows" / name).read_text(encoding="utf-8")
        assert text.count(call) == count, f"{name}: the helper's call carries the loop's waivers"
    prelude = PRELUDE.read_text(encoding="utf-8")
    assert "const advisoryWords = (l, ws) =>" in prelude


def _page_words(text: str) -> None:
    flat = " ".join(text.split())
    assert "nothing blocking; <n> advisory, the highest <severity>" in flat
    assert "The clause names no finding" in flat
    assert "the first three and the count of the rest" not in flat
    assert "advisoryWords" in text


def test_the_plan_page_says_the_clause_and_stands_under_the_lints_cap():
    """The plan workflow's page carries the clause, under the lint's cap."""
    text = design_path("workflows/plan.md").read_text(encoding="utf-8")
    _page_words(text)
    assert len(text.encode("utf-8")) < 16_384, len(text.encode("utf-8"))


def test_the_prelude_loops_page_says_the_clause_and_stands_under_the_lints_cap():
    """The prelude loop's page carries the clause, under the lint's cap."""
    text = design_path("topics/prelude-converge.md").read_text(encoding="utf-8")
    _page_words(text)
    assert len(text.encode("utf-8")) < 16_384, len(text.encode("utf-8"))
