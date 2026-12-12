"""The close-out round co-final-product-498 (2026-12-12): the status's
``uncommitted_state`` check — the printed listing of ``git status
--porcelain`` is split at the line feed alone (ORCH-2499), and the
hold-back of ORCH-2393 reads the path field with no strip, in the keep
list and in the ``changed`` list of ``_lost_claim_held`` (ORCH-2515).

The git-bound states themselves are held by the cells of the round in
``tests/unit/test_co_final_product_473_round.py`` (states (S1), (S2) and
(S3), measured on an export of the base 91dd23d5, red first on the base).
This file holds the one cell that has no home there: the split read at the
function's own boundary, the listing fed as git's text layer hands it over
(carriage returns already spelled as line feeds), no second git call
needed."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from tests.unit._repo import make_project

__all__: list[str] = []


def test_the_printed_listing_is_split_at_the_line_feed_alone(
        tmp_path: Path, monkeypatch):
    """A printed listing whose one entry's name holds a raw U+2028 — the
    form git prints a name under ``core.quotePath`` false — is parted at
    the line feed alone: one entry, laid to the record of its own paths,
    named once. On the base the listing is parted by ``str.splitlines``,
    which cuts the line at the character: two entries, the listings cannot
    be laid, and a folding caller reads the closed count of two. RED first
    on the base (measured on the export, worlds s1 and s2; the kept cell
    of co-final-product-491-r3 reads the same on the levelled mark)."""
    from vsdd.state import gitrun, status_checks

    root = make_project(tmp_path)
    name = "line hope.md"
    (root / ".factory" / name).write_text("a note\n", encoding="utf-8")
    asked: list = []

    def fake_git(_cwd, *args, **kwargs):
        asked.append(tuple(args))
        return "?? " + name + "\n"

    monkeypatch.setattr(gitrun, "git", fake_git)
    monkeypatch.setattr(status_checks, "_lost_claim_held",
                        lambda root_, lines: frozenset())
    monkeypatch.setattr(status_checks, "_porcelain_records",
                        lambda root_: [[".factory/" + name]])
    inv = SimpleNamespace(root=root, caller_key="", stdin_tty=False)
    problems = status_checks._check_uncommitted(
        root, {"locks": [], "next": {}}, inv)
    named = [p for p in problems if p.get("code") == "uncommitted_state"]
    assert len(named) == 1, named
    assert named[0]["text"] == (
        "the state directory holds uncommitted changes: ?? " + name), named[0]
    assert named[0]["fix"] == ("run /vsdd-factory:status --fix, or finish "
                               "the command that stopped midway"), named[0]
    assert ("status", "--porcelain") in asked, asked


def test_the_hold_back_asks_the_selection_under_the_true_name(
        tmp_path: Path, monkeypatch):
    """The state (S3) of ORCH-2515 read at the hold-back's ask (the cell
    in tests/unit/test_co_final_product_473_round.py holds the line the
    caller reads; this cell holds what the helper asks): in the team
    world with a lost claim standing and one untracked entry named as the
    covered record with a no-break space behind it, the flush's own
    lost-claim selection is asked under the name as git wrote it, the
    no-break space among it — never under the name with the blank taken
    away. On the base the ask strips the blank (measured on the export,
    world s3-nbsp). RED first on the base."""
    from tests.unit.test_co_final_product_473_round import (
        _raw_names_config, _team_project)
    from vsdd.state import commits, status_checks

    root, _unit = _team_project(tmp_path)
    _raw_names_config(root, tmp_path)
    name = "cycles/c-1/units/story.S-1.01.json\xa0"
    (root / ".factory" / name).write_text("{\"schema\": 1}\n",
                                          encoding="utf-8")
    real = commits._lost_claim_paths
    seen: dict = {}

    def spy(root_, base, changed):
        seen["changed"] = list(changed)
        return real(root_, base, changed)

    monkeypatch.setattr(commits, "_lost_claim_paths", spy)
    inv = SimpleNamespace(root=root, caller_key="", stdin_tty=False)
    problems = status_checks._check_uncommitted(
        root, {"locks": [], "next": {}}, inv)
    asked = seen["changed"]
    assert ".factory/" + name in asked, asked
    # the true name is asked beside the covered record's own, not instead
    # of it
    assert asked.count(".factory/"
                       + name.rstrip()) == 1, asked
    named = [p for p in problems if p.get("code") == "uncommitted_state"]
    assert len(named) == 1, (named, problems)
    assert named[0]["text"] == ("the state directory holds uncommitted "
                                "changes: ?? " + name.rstrip()), named[0]
