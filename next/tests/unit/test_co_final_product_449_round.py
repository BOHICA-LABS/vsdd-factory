"""ORCH-2255's round: the read walls' comparison is the walls' own fold.

The read walls took a walled worktree's name for a mention by ``str.lower()``
on both sides; a disk that folds case (macOS's default) takes more for the
same name — a disk opens the walled file of ``kept maß`` under ``KEPT MASS``
and of ``kept ﬁle`` under ``KEPT FILE``, and the walls passed that read
(ORCH-2182, the named limit H91). The round ties both sides of the mention
comparison to the walls' own fold, ``hooks/paths.py::_folded`` (NFC, then
casefold): the walled worktree's own path carries its lower and, beside it,
its fold in ``rules/read_walls.py::_walled_pairings`` — the lower keeps
every answer the base gave, the fold takes for the name what a disk that
folds case takes — the command's text is folded in ``_mention_hit``, one
character at a time, where its lower decides nothing and it holds a
character outside ASCII (a sequence typed decomposed is compared as typed,
not composed), and the worktree's own path is folded in ``_walled_spike``
for the refusal's sentence. These tests hold the two measured spellings of
the measure (``tests/unit/test_co_final_product_431_round.py``, no other
spelling is tried): the spelled upper-case read is refused, and so is the
walled name typed whole through the open carrier — the one carrier whose
answer the mention scan judges alone, a cat read of the walled file being
refused by the token judgment whatever the mention scan answers. That
witness guards the plain spelling and is no row's red: measured, it stays
refused under every row of the round's table, the pairing by the path's
lower reading the name typed whole on each of those trees. The fold pass
alone is held at function level by the ligature line of
``test_a_text_of_ascii_letters_alone_is_not_folded_again``, and the
whole-string lowering of the text by
``test_the_text_is_lowered_whole_for_the_pairing_by_its_lower``, with the
kept name and the kept cells of co-final-product-416's round.
A dotted capital I is kept apart by the fold (its fold is longer than the
plain i's and the boundary test reads the typed characters); that reading
is ORCH-2180's and the measure holds it. THE REAL MEASURE IS A HOSTED
macOS LEG: this worker's disk keeps the names apart, and H91 leaves only
when such a leg reads the two measured cells refused."""
import os
import unicodedata
from pathlib import Path

import pytest

from vsdd.hooks import paths
from vsdd.rules import read_walls

from tests.hooks import test_spike_walled_worktree as wt
from tests.unit import test_co_final_product_416_round as r416
from tests.unit.test_co_final_product_431_round import CASES, carriers, fire_command

#: the two kinds the hosted macOS leg read red (the measure's SHOWN kinds,
#: held here by their own words, not by a name of the measure's).
MEASURED = tuple(
    case for case in CASES if "sharp s" in case[0] or "ligature" in case[0]
)


@pytest.mark.parametrize(("kind", "walled", "spelled"), MEASURED,
                         ids=["%s: %s -> %s" % case for case in MEASURED])
def test_the_walls_refuse_the_measured_spellings(tmp_path, kind, walled, spelled):
    """The spelled upper-case read and the walled name typed whole are both
    refused through the real hook entry, on this worker's disk."""
    root, _worktree, _entry_id = wt.walled_project(tmp_path, walled)
    walled_file = root / ".claude" / "worktrees" / walled / "secret.md"
    assert walled_file.exists(), walled_file

    for carrier, command in carriers(".claude/worktrees/" + spelled):
        code, err = fire_command(root, command)
        assert code == 10, (
            "the read walls refuse the spelled read of %r under %r (%s; %s "
            "carrier): the walls' fold takes the spelling for the walled "
            "name (ORCH-2255). stderr: %s"
            % (walled, spelled, kind, carrier, err[-400:]))
        assert "read-walls/class_denied" in err, err[-400:]
        if carrier == "open":
            # the refusal's own sentence names the worktree the spelled read
            # reaches by the walls' fold -- the same sentence the plain
            # spellings and the controls get (_walled_spike reads the
            # command's text by the walls' fold, not by str.lower()).
            assert "kept worktree of walled spike" in err, (
                "the refusal of the spelled read of %r (%s carrier) names "
                "the walled worktree the walls' fold takes the spelling "
                "for. stderr: %s" % (walled, carrier, err[-400:]))

    # the walled name typed whole, through the open carrier: the one carrier
    # whose answer the mention scan judges alone (a cat read is refused by
    # the token judgment whatever the mention scan answers). Refused on the
    # base and here by the pairing the base read it by, the path by its
    # lower -- measured, it stays refused under every row of the round's
    # table: this witness guards the plain spelling and is no row's red.
    carrier, command = carriers(".claude/worktrees/" + walled)[0]
    code, err = fire_command(root, command)
    assert code == 10, (
        "the read walls refuse a read that spells the walled name %r as it "
        "is typed, through the carrier the mention scan judges (%s): the "
        "pairing by the path's lower reads the plain spelling, as on the "
        "base. stderr: %s" % (walled, carrier, err[-400:]))
    assert "read-walls/class_denied" in err, err[-400:]


H94_REASON = (
    "ORCH-2333, the named limit H94: the walls are handed the kept "
    "worktree's name in another form than it was stored in, so the stored "
    "spelling typed back is no mention of the class holdout")


class Orch2333Shown(AssertionError):
    """The finding's own answer on the marked branch: the read passes."""


def _points(text):
    return " ".join("U+%04X" % ord(char) for char in text)


def _the_limits_own_answer(code, as_handed):
    """What the strict mark takes: the read passes where the walls were
    handed the name in another form than it was stored in; nothing else."""
    return code == 0 and not as_handed


def _the_pairing_asked(monkeypatch, capsys, root, stored, command, cell):
    """The walls asked of the product (one real hook call, the product's own
    ``read_walls._walled_prefix`` recorded): the path it is HANDED for the
    kept worktree and the pairing it spells. Answers whether the handed path
    spells the name as stored, and ONE string a quiet run's log shows."""
    handed, spellings = [], []
    real = read_walls._walled_prefix

    def recorded(walled_root, project_root):
        handed.append(Path(walled_root))
        spellings.append(real(walled_root, project_root))
        return spellings[-1]
    with monkeypatch.context() as patch:
        patch.setattr(read_walls, "_walled_prefix", recorded)
        fire_command(root, command)
    given = sorted({path.name for path in handed if path.parent.name == "worktrees"})
    names = sorted({s.rsplit("/", 1)[-1] for s in spellings if "/worktrees/" in s})
    as_handed = stored in given
    said = ("ORCH-2333 %s: the branch %s; stored %s; the disk lists %s; the walls are handed %s; "
            "their pairing spells %s") % (
        cell, "AS STORED (asserted plainly)" if as_handed else "ANOTHER FORM (strict expected failure, H94)",
        _points(stored), " | ".join(map(_points, os.listdir(str(root / ".claude" / "worktrees")))),
        " | ".join(map(_points, given)), " | ".join(map(_points, names)))
    with capsys.disabled():
        print("\n" + said)
    assert given, "the walls were handed no kept worktree. " + said
    assert names == sorted({name.lower() for name in given}), (
        "the walls' pairing spells the kept worktree's name otherwise than "
        "the path they are handed (the product's own spelling moved). " + said)
    return as_handed, said


def _stored_decomposed_case(tmp_path, monkeypatch, capsys, request, cell, part=None):
    """The two tests' case; ``part`` lays a stand-in once the world stands."""
    stored = unicodedata.normalize("NFD", "kept café")
    root, _worktree, _entry_id = wt.walled_project(tmp_path, stored)
    walled_file = root / ".claude" / "worktrees" / stored / "secret.md"
    assert walled_file.exists(), walled_file
    assert os.path.exists(str(walled_file))

    typed = carriers(".claude/worktrees/" + stored)
    if part is not None:
        part()
    as_handed, said = _the_pairing_asked(
        monkeypatch, capsys, root, stored, typed[0][1], cell)
    assert part is None or not as_handed, "the stand-in parted nothing. " + said
    if not as_handed:
        request.applymarker(pytest.mark.xfail(
            strict=True, raises=Orch2333Shown, reason=H94_REASON + ". " + said))
    for carrier, command in typed:
        code, err = fire_command(root, command)
        if _the_limits_own_answer(code, as_handed):
            raise Orch2333Shown("the %s carrier answers 0. %s" % (carrier, said))
        assert code == 10, (
            "a walled name stored decomposed, typed as stored, is a mention "
            "of the class holdout (%s carrier): the walls' pairing keeps "
            "the path as the base spelled it. %s. stderr: %s"
            % (carrier, said, err[-400:]))
        assert "read-walls/class_denied" in err, err[-400:]


def test_a_walled_name_stored_decomposed_is_refused_when_typed_as_stored(
        tmp_path, monkeypatch, capsys, request):
    """A walled worktree whose name the disk stores decomposed (e plus a
    combining acute, as an HFS+ name comes back and as Linux keeps the name
    it was given), typed as stored, is a mention of the class: the base
    pairing -- the path as ``_walled_prefix`` spells it -- carries the read
    it carried on the base, where the fold alone spelled the pairing it was
    lost (the confirm of the round measured the read passing). Asserted
    plainly WHERE THE WALLS ARE HANDED THE NAME AS STORED; where the machine
    hands them another normal form (a hosted macOS leg, ORCH-2333) the
    refusal stands under a strict expected failure naming H94, on that branch
    alone; the pairing must spell the handed name on every branch."""
    _stored_decomposed_case(tmp_path, monkeypatch, capsys, request, "on this machine")


def test_the_stored_spelling_typed_back_where_the_walls_learn_the_name_composed(
        tmp_path, monkeypatch, capsys, request):
    """The other branch, played on any machine: ``paths.walled_roots``, the
    one function that hands the walls the kept worktrees' paths, is stood in
    so that each comes composed while the disk stores the name decomposed. A
    plain name is refused as ever (the control); a cure turns the cell red."""
    plain = CASES[0][1]
    plain_root, _worktree, _entry_id = wt.walled_project(tmp_path / "plain", plain)
    real = paths.walled_roots

    def part():
        monkeypatch.setattr(paths, "walled_roots", lambda project, where=None: tuple(
            (Path(unicodedata.normalize("NFC", str(path))), ident)
            for path, ident in real(project, where)))
        for carrier, command in carriers(".claude/worktrees/" + plain):
            code, err = fire_command(plain_root, command)
            assert code == 10 and "read-walls/class_denied" in err, (
                "a name of plain letters is refused as ever under the stand-in "
                "(%s carrier): code %d. stderr: %s" % (carrier, code, err[-400:]))
    _stored_decomposed_case(
        tmp_path / "decomposed", monkeypatch, capsys, request, "under the stand-in", part)


def test_the_strict_mark_takes_the_pass_alone():
    """The mark's one condition, every answer and both branches asked."""
    taken = [(code, as_handed) for code in (0, 2, 10) for as_handed in (True, False)
             if _the_limits_own_answer(code, as_handed)]
    assert taken == [(0, False)], taken


def test_a_cherokee_letter_typed_in_capitals_is_refused(tmp_path):
    """A walled name that holds a Cherokee letter, stored in the small form
    and typed in the capital (U+13D8 for U+ABA8 -- the fold of the small
    letter is the capital, and ``str.lower()`` of the capital is the small
    letter, so a disk that folds case takes the capital for the small), is
    a mention of the class: the walls' fold and the base's lower alike take
    the typed capital for the stored small letter."""
    small = chr(0xABA8)
    cap = chr(0x13D8)
    assert paths._folded(small) == cap and cap.lower() == small
    stored = "kept " + small + "z"
    spelled = "kept " + cap + "z"
    root, _worktree, _entry_id = wt.walled_project(tmp_path, stored)
    walled_file = root / ".claude" / "worktrees" / stored / "secret.md"
    assert walled_file.exists(), walled_file

    for carrier, command in carriers(".claude/worktrees/" + spelled):
        code, err = fire_command(root, command)
        assert code == 10, (
            "a walled name whose Cherokee letter is typed in capitals (%s) "
            "is a mention of the class holdout (%s carrier): the walls' "
            "fold takes the capital for the stored small letter. stderr: %s"
            % (spelled, carrier, err[-400:]))
        assert "read-walls/class_denied" in err, err[-400:]


def test_a_text_of_ascii_letters_alone_is_not_folded_again(monkeypatch):
    """The fold pass is skipped for a text of ASCII letters alone: its fold
    is its lower, and the base scan answers what the fold scan would answer,
    so the walls' fold is called for none of it. Measured at function level,
    the scan's own call counted through a stand-in for
    ``hooks.paths._folded`` (measured on the mark: an ASCII text of 50,000
    characters folded per character was a hundredfold slower than the base
    scan)."""
    calls = []
    real = paths._folded

    def counted(text):
        calls.append(text)
        return real(text)
    monkeypatch.setattr(paths, "_folded", counted)

    long_ascii = "Kept Mass of Written Files " * 5000
    assert read_walls._mention_hit(
        long_ascii, [("holdout", "kept mass", ())]) == "holdout"
    assert read_walls._mention_hit(
        long_ascii, [("holdout", "nothing/here", ())]) is None
    assert calls == [], calls[:3]

    # and where the fold decides -- a ligature typed for the plain letters
    # of the pairing's fold -- the fold is reached as before
    assert read_walls._mention_hit(
        "cat .claude/worktrees/kept ﬁle/secret.md",
        [("holdout", "kept file", ())]) == "holdout"
    assert len(calls) >= 1, calls[:3]


def test_the_text_is_lowered_whole_for_the_pairing_by_its_lower():
    """The mention scan lowers the command's text whole, as the pairing's
    path is lowered, so a capital sigma at a word's end answers the final
    small sigma on both sides. Held at function level against the pairing
    by the path's lower ALONE, with the kept name and the kept cells of
    co-final-product-416's round and no other spelling: through the hook
    the pairings' fold member answers the medial sigma of a text lowered one
    character at a time, so that round's own
    ``test_a_walled_worktree_whose_name_ends_in_sigma_is_refused`` stays
    green under that break (measured: it is red only where the fold
    member's append is taken out of ``_walled_pairings`` as well). The
    landed row cfp416-r2-the-whole-lowering-turned-per-character, which
    named that test, was retired by the orchestrating session's ruling on
    this round; the row orch-2255-the-text-lowered-one-character-at-a-time
    of this round's table holds its subject here."""
    root = Path("/project")
    worktree = root / ".claude" / "worktrees" / r416.SIGMA_NAME
    prefix = read_walls._walled_prefix(worktree, root)
    assert prefix != paths._folded(prefix), (
        "the kept name's lower and its fold part at the final sigma")
    cells = {
        key: command
        for key, command in r416._walled_cells(
            ".claude/worktrees/" + r416.SIGMA_NAME, worktree).items()
        if not key.startswith("adjacent")
    }
    assert cells
    for key, command in cells.items():
        assert read_walls._mention_hit(
            command, [("holdout", prefix, ())]) == "holdout", (
            "the scan lowers the text whole, so the word-final sigma of the "
            "kept name answers as in the pairing's lower (%s)" % key)
