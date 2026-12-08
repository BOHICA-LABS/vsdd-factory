"""Round co-final-product-227 (a last round of the close-out): the words
the close-out left to say exactly. The could-not-be-read sentence names
read and search permission and a path the remedy can be carried out on
(co-final-product-140-r2-C2-3, way (1) of the second round: the member's
``.git`` for a link that names itself, the member folder where the read
wanted its search, the nearest unsearchable folder on the way for the
member's own read); the page and
:func:`vsdd.gates.repos._validate_free`'s docstring name what the refusal
answers — a link that leads back to itself or cannot be read, an object
directory that cannot be listed, a member folder or its ``.git`` that
cannot be stated, a place of the first commit in a folder of the hub that
cannot be searched, where the guard asks which repository holds it
(ORCH-1267) — and say that a place the guard cannot state for want
of a permission is judged by its path as spelled, as on the base
(co-final-product-140-r2-C2-5); the page says what a refusal of git's own
at the first commit can leave in the member's own git directory
(ORCH-1268). The behavior behind the words is the landed guard's: the
behavioral cells of this round stand in
``tests/unit/test_co_final_product_140_round.py``."""

from __future__ import annotations

from pathlib import Path

from tests.design import design_path


def test_the_unreadable_sentence_names_read_and_search():
    """The ruled words of co-final-product-140-r2-C2-3, whole: the
    could-not-be-read refusal's clause reads 'give it read and search
    permission or repair the link, then run the same command again' —
    the search wanted by every folder the read is asked through, where
    the words before this round offered read permission alone."""
    from vsdd.gates.repos import _unreadable

    refused = _unreadable(Path("/hub") / "x")
    assert refused.message == (
        "repos split: the path /hub/x could not be read: give it read and"
        " search permission or repair the link, then run the same command"
        " again"
    ), refused.message


def test_the_validations_docstring_names_what_is_refused():
    """The docstring says what the could-not-be-read refusal answers, no
    more than the code bears (co-final-product-140-r2-C2-5): the four
    kinds named, and the place that cannot be stated for want of a
    permission judged by its path as spelled, as on the base
    (co-final-product-227-C1-2)."""
    from vsdd.gates.repos import _validate_free

    doc = " ".join((_validate_free.__doc__ or "").split())
    assert "a link that leads back to itself or cannot be read" in doc, doc
    assert "an object directory that cannot be listed" in doc, doc
    assert "a member folder or its ``.git`` that cannot be stated" in doc, doc
    # the fourth kind (ORCH-1267): the unsearchable holder of a
    # first-commit place, asked as the repository question
    assert ("A place of the first commit in a folder of the hub that"
            " cannot be searched, where the guard asks which repository"
            " holds it") in doc, doc
    assert "judged by its path as spelled, as on the base" in doc, doc


def test_the_command_page_says_what_the_guard_refuses():
    """The page's sentence names what is refused and the ruled remedy's
    words, and says what a refusal of git's own at the first commit can
    leave (co-final-product-140-r2-C2-5; ORCH-1268; the fourth kind,
    co-final-product-227-C1-2). Read through
    :func:`tests.design.design_path`, never by a path built from
    ``rewrite/spec``."""
    page = design_path("commands/repos-split.md").read_text(encoding="utf-8")
    flat = " ".join(page.split())
    assert "a link that leads back to itself or cannot be read" in flat, flat
    assert "an object directory that cannot be listed" in flat, flat
    assert "a member folder or its `.git` that cannot be stated" in flat, flat
    # the fourth kind (ORCH-1267)
    assert ("a place of the first commit in a folder of the hub that"
            " cannot be searched") in flat, flat
    assert "where the guard asks which repository holds it" in flat, flat
    assert "give it read and search permission or repair the link" in flat
    assert "judged by its path as spelled, as on the base" in flat, flat
    # ORCH-1268: what a refused first commit leaves, said on the page
    assert "can leave the attempt's files" in flat, flat
    assert "nothing is written outside it" in flat, flat
    # the sentence says 'named' once (co-final-product-227-C1-2)
    assert "What the could-not-be-read refusal answers, the path named:" \
        in flat, flat
