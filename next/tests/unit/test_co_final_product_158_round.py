"""The reason a person reads for an unconstrained dependency carries no
writer's blank (fix-first-manifest-C2-3, written again as
fix-entry-empty-spec-C1-1: one repair for both ids; the rider of the last
close-out round product, 2026-12-04).

``entry_text`` writes ``<ecosystem>:<name>``, one space, the ``spec`` to the
end, so an entry whose ``spec`` is empty — a dependency the manifest names
with no constraint: ``ruff``, or a first ``pyproject.toml``'s
``hatchling`` — has the entry text ``pypi:ruff ``. The join in
``governed.measure`` took that text as it stands, so on the base 51ab7404
(measured 2026-12-06, through ``fx.work``) the wait read ``dependency
pypi:ruff  (dependencies.toml is absent)`` — two spaces — and, the approved
list a valid ``dependencies.toml`` and no note, ``dependency pypi:ruff `` —
a trailing blank. The join writes each entry for the reason as
``entry_text(one).rstrip(" ")``; ``entries_text`` and the record's
``dependencies`` stay exactly ``entry_text`` (the decision record keeps the
text ``parse_entry`` reads back: ORCH-474).

The round trip of an empty spec and the approval half are landed on the
base in ``tests/unit/test_fix_entry_empty_spec.py`` and are not made twice
here. ``next/tests/unit/test_proof_green_checks.py`` pinned the writer's
blank as the product's words in its r7-C1-2 cases; this round moved those
five pins to the one-space shapes the join now writes (co-final-product-158-C1-1),
so the landing commit's own proof-green check stays green. Tests ``c158``.
"""

from __future__ import annotations

from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_governed_fixtures as gf

#: The one-space reason a person reads when the approved list is absent.
ABSENT_NOTE = "dependency pypi:ruff (dependencies.toml is absent)"


def _wait(tmp_path, manifest: str, rows=None):
    """One story whose manifest is ``manifest``, the story ready and its
    delivery measured through the delivery's own function, as the landed
    tests of the delivery's reasons play it (test_fix_first_manifest.py)."""
    ns = fx.deliverable(tmp_path)
    if rows is not None:
        gf.dependencies_toml(ns.root, rows)
    gf.worktree_write(ns.root, "requirements.txt", manifest)
    fx.refresh(ns.root, fx.STORY)
    return ns, fx.work(ns.root, run=ns.run)


def test_an_unconstrained_dependency_waits_with_one_space_before_the_note(tmp_path):
    """The absent list: the reason names the entry with one space before the
    note, and the record's ``dependencies`` keep ``entry_text`` whole."""
    ns, out = _wait(tmp_path, "ruff\n")
    assert out["state"] == "awaiting_merge", out
    assert out["needs_person"] == "dependency"
    assert ABSENT_NOTE in out["detail"], out["detail"]
    assert "dependency pypi:ruff  (dependencies.toml is absent)" not in out["detail"], \
        out["detail"]
    delivery = (fx.closure_of(ns.root, fx.STORY).get("delivery") or {})
    assert delivery["dependencies"] == ["pypi:ruff "], delivery


def test_an_unconstrained_dependency_waits_with_no_trailing_blank(tmp_path):
    """A valid ``dependencies.toml`` that does not hold the entry: the note
    is empty and the reason ends at the name — no writer's blank behind it —
    while the record still carries the text the parser reads back."""
    ns, out = _wait(tmp_path, "ruff\n", rows=[
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"}])
    assert out["state"] == "awaiting_merge", out
    assert "dependency pypi:ruff" in out["detail"], out["detail"]
    assert "dependency pypi:ruff " not in out["detail"], out["detail"]
    delivery = (fx.closure_of(ns.root, fx.STORY).get("delivery") or {})
    assert delivery["dependencies"] == ["pypi:ruff "], delivery


def test_two_unconstrained_entries_join_with_no_stray_blanks(tmp_path):
    """Two unconstrained entries: the comma is followed by one space and
    preceded by none, and the note rides the last name with one space, as
    the landed multi-entry reasons lay them."""
    ns, out = _wait(tmp_path, "ruff\nflask\n")
    assert out["state"] == "awaiting_merge", out
    assert "dependency pypi:ruff, pypi:flask (dependencies.toml is absent)" \
        in out["detail"], out["detail"]
    assert "pypi:ruff , pypi:flask" not in out["detail"], out["detail"]


def test_a_constrained_entrys_reason_is_the_bases_byte_for_byte(tmp_path):
    """An entry whose ``spec`` stands is written as the base wrote it: the
    whole wait line byte for byte the base's (measured on 51ab7404)."""
    ns, out = _wait(tmp_path, "ruff>=0.5\n")
    assert out["state"] == "awaiting_merge", out
    assert out["detail"] == ("waits for a person's merge decision: "
                             "dependency pypi:ruff >=0.5 (dependencies.toml is absent)"), \
        out["detail"]
