"""The close-out's last docs round (co-final-product-97, 2026-12-06).

One sentence of the schedule recipe on next/docs/running-the-pipeline.md
(co-final-product-84-C1-1, ORCH-835's class) said session records are kept
"so the factory can judge the run against Claude Code's own record of it
afterwards". Nothing the plugin ships judges a run after it has ended: no
file under next/plugins/vsdd-factory reads a session's
``workflows/wf_*.json`` once the run is over, and the after-the-run check
(origin_driver) belongs to the factory's own test runs alone. The records
reason that holds is the origin check's: it reads them while the run goes,
and a session that keeps none is refused as
``origin/platform_unrecognised`` (next/docs/troubleshooting.md, that
entry). Measured on 163bb96f before the change; the sibling pages already
said it — configuration.md and architecture.md ("nothing checks a run of
yours again, headless or interactive") and troubleshooting.md ("nothing
measures a step's origin after a run has ended") — and the recipe's
sentence said the opposite. This file pins the corrected words, and
next/tests/unit/co_final_product_97_breaks.json puts the old clause back
so the pin must fail.

The page is read inside the tree next/ (the cutover promotes this tree to
the repository's root); no path is built above it.
"""

from __future__ import annotations

from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PAGE = NEXT / "docs" / "running-the-pipeline.md"

OLD_CLAUSE = "judge the run against Claude Code's own record of it afterwards"


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_schedule_recipe_gives_the_true_reason_for_session_records():
    """The paragraph that begins "The line rests on the project's
    settings" ends with the reason the run keeps its records: the origin
    check reads them while the run goes, and a session that keeps none is
    refused — not a judgement of the run after it has ended."""
    text = _flat(PAGE.read_text(encoding="utf-8"))
    assert text, "running-the-pipeline.md is read"
    assert OLD_CLAUSE not in text, (
        "the recipe must not promise a judgement of the run after it ends"
    )
    assert (
        "which the factory's origin check reads while the run goes"
    ) in text
    assert (
        "a session that keeps none is refused as "
        "`origin/platform_unrecognised`"
    ) in text


def test_nothing_checks_the_run_again_after_it_ends():
    """The page now agrees with configuration.md, architecture.md and
    troubleshooting.md: nothing checks a scheduled run again after it
    ends."""
    text = _flat(PAGE.read_text(encoding="utf-8"))
    assert (
        "Nothing checks a run of yours again after it ends"
    ) in text
