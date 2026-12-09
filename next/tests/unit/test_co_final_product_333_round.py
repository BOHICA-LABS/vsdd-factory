"""The round co-final-product-333 (ORCH-735, with its rider's ORCH-736 and ORCH-737 shares):
the three hand-overs of the specification loop's fix and review tasks laid in the feature cycle's
and the ingest's own scripts. The behavioral cases stand in the round's node file,
tests/workflows/feature_ingest_handovers.test.mjs; this file holds the ones a Python lint reads:
the sentence constants the two scripts copied from workflows/spec.js word for word, the order
constant's agreement with the feature script's fix table, and the two pages' one sentence each.

Measured on the round's base 3f9b52d4 (2026-12-08): without the round's edits the sentence
constants stand in workflows/spec.js alone and neither page carries a hand-over sentence."""

from __future__ import annotations

import re
from pathlib import Path

from tests.design import design_path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"

SCRIPTS = {
    name: (PLUGIN / "workflows" / name).read_text(encoding="utf-8")
    for name in ("spec.js", "feature.js", "ingest.js")
}

# Distinctive middles of the three sentences the specification loop's script carries and the
# other two scripts copy word for word: each stands exactly once per script (its definition).
# The apostrophes the JS sources escape (claim\'s) stay out of the fragments.
SENTENCE_FRAGMENTS = (
    "A fix that changes a rule other files restate (a contract clause, an error entry, a decision): ",
    "Changed in this round before you: ",
    "are the paths its fix wrote: read them with the claim",
)


def test_the_sentences_stand_in_each_script_whole():
    for fragment in SENTENCE_FRAGMENTS:
        for name, text in SCRIPTS.items():
            assert text.count(fragment) == 1, f"{name} carries the sentence fragment {fragment[:40]!r} not exactly once"


def test_the_other_two_scripts_use_the_changers_sentence_in_a_task():
    # The definition and the one use in the tell of the loop's fix callback.
    for name in ("feature.js", "ingest.js"):
        assert SCRIPTS[name].count("CHANGER_SENTENCE") == 2, f"{name} names CHANGER_SENTENCE neither defined once nor used once"
    assert SCRIPTS["spec.js"].count("CHANGER_SENTENCE") >= 2


def test_feature_order_constant_agrees_with_its_fix_table():
    text = SCRIPTS["feature.js"]
    row = re.search(r"^const FIX_ORDER = (\[.*\])$", text, flags=re.M)
    assert row, "feature.js holds no FIX_ORDER constant"
    order = row.group(1)
    # The FIXES table's own block, read by its head so no other list of the file joins in
    # (the stamped prelude carries lists of its own).
    at = text.index("const FIXES = [")
    block = text[at:text.index("\n]", at)]
    methods = re.findall(r"', '([a-z-]+)',", block)
    assert methods, "feature.js's FIXES table read no method"
    # Every method of FIXES stands in the order exactly once, and no other name does.
    names = re.findall(r"'([a-z-]+)'", order)
    assert sorted(set(names)) == sorted(set(methods))
    assert len(names) == len(set(names)), "the order names a method twice"


def _flatten(page: str) -> str:
    # The pages wrap their lines: every phrase is read over collapsed whitespace.
    return " ".join(page.split())


def test_the_pages_carry_the_hand_over_sentence():
    feature_page = _flatten(design_path("workflows/feature.md").read_text(encoding="utf-8"))
    ingest_page = _flatten(design_path("workflows/ingest.md").read_text(encoding="utf-8"))
    # The ingest page's sentence covers the mechanism its loops carry: the order-of rule is the
    # feature loop's alone, and the changed-before-you paths, the claim's files, the changer's
    # duty and the last fix round. The mechanism's five points stand on workflows/spec.md too,
    # which owns the mechanism, and are not said twice on the feature page: that page carries
    # the specification loop's one sentence, and the page is byte-capped (the unit's whole
    # addition to it stays at most 260 bytes over its base, so the joined tree keeps the page
    # under the lint's limit).
    for page, name in ((ingest_page, "ingest.md"),):
        assert "[[workflow:spec]]" in page, f"{name} references no specification loop's rule"
        assert "no advisory finding" in page, f"{name} carries no last-fix-round rule"
        assert "paths its fix wrote" in page, f"{name} carries no claim-files rule"
        assert "earlier fix steps wrote" in page, f"{name} carries no changed-before rule"
        assert "changer's duty" in page, f"{name} carries no changer's-duty rule"
    # The feature page's sentence names the loop whose fix rounds hand the fixers over, the
    # holdout-wall clause and the two last-round rules, and nothing more.
    assert "[[workflow:spec]]" in feature_page, "feature.md references no specification loop's rule"
    assert "no advisory finding" in feature_page, "feature.md carries no last-fix-round rule"
    assert "holdout wall" in feature_page, "feature.md carries no holdout-wall rule"
    # The scenario loop's fix rounds carry the last-round rule alone (C1-5 b): the page says it
    # of the specification loop, and of the scenario loop the last round only.
    assert "The specification loop's fix rounds" in feature_page
    assert "The scenario loop's last fix round" in feature_page
    # The ingest page's sentence covers both loops.
    assert "cap of three" in ingest_page and "cap of two" in ingest_page
    # No path inside the holdout wall is named to a later fixer or a reviewer (C1-1).
    assert "holdout wall" in ingest_page


def test_ingest_loops_count_their_last_round_by_their_converge_cap():
    # Each loop's cap and its fix round's "last" test read the same constant (C1-4): a cap
    # changed in the converge() call alone counts the last round wrongly, with every test green.
    text = SCRIPTS["ingest.js"]
    for name in ("CHAIN_CAP", "REVIEW_CAP"):
        assert text.count(f"const {name} = ") == 1, f"ingest.js holds no single {name}"
        assert text.count(f"cap: {name},") == 1, f"no converge() of ingest.js takes its cap from {name}"
    assert re.search(r"const lastRound = pass \+ 1 >= CHAIN_CAP\b", text), "the chain's last-round test reads not its converge cap"
    assert re.search(r"const lastRound = reviewUsed \+ pass \+ 1 >= REVIEW_CAP\b", text), "the review's last-round test reads not its converge cap"
