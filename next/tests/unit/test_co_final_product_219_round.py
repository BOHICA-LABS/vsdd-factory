"""The round co-final-product-219's own tests (the close-out's last round:
the words the record left to the close-out in product files).

Words are pinned by reading the source itself, never a path built above
the tree ``next/`` — the tree is promoted to the repository's root at the
cutover, and nothing here climbs out of ``next/``.
"""

from __future__ import annotations

import inspect


def test_steps_list_docstring_says_the_order_within_one_second_is_undefined():
    """co-final-product-197-C2-1: ``steps_list``'s docstring carries the
    tie sentence in ``runs_list``'s words — arm (b) of ORCH-993's rider —
    so a reader that keeps the last record of a step name is told that
    two runs whose ``start`` is equal have no defined order."""
    from vsdd.state.steps import steps_list

    text = " ".join((inspect.getdoc(steps_list) or "").split())
    assert "Two runs whose ``start`` is equal" in text, text
    assert "have no defined order" in text, text
    assert "ORCH-993" in text, text
    assert "rewrite/spec/records/run.md" in text, text


def test_retry_number_docstring_names_its_twin():
    """co-final-product-219-C1-3: ``retry_number``'s docstring names its
    twin — ``state.verdicts._retry_rank``, the same helper over the same
    pattern, already on the base — instead of claiming that no caller
    parses the suffix a second time (the twin does)."""
    from vsdd.state.steps import retry_number

    text = " ".join((inspect.getdoc(retry_number) or "").split())
    assert "state.verdicts._retry_rank" in text, text
    assert "twin" in text, text
    assert "never parses the suffix" not in text, text


def test_run_findings_docstring_scopes_the_as_before_claim():
    """co-final-product-219-C1-3: ``run_findings``' 'answers as before' is
    scoped — a run with no retry AND each step name under one subject —
    because the kept play's cell c15 (one step name under two subjects)
    answers otherwise on the base ('subject other a2') and on the unit
    (['subject empty a1', 'subject other a2'])."""
    from vsdd.state.surveys.steps import run_findings

    text = " ".join((inspect.getdoc(run_findings) or "").split())
    assert ("a run with no retry, and each step name under one subject,"
            " answers as before") in text, text
    assert "a run with no retry answers as before" not in text, text
