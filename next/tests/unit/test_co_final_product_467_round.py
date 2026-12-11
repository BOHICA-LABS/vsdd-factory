"""co-final-product-467's round: the pairings of a kept worktree's path carry
its composed and its decomposed spelling (ORCH-2333 with ORCH-2300, the named
limit H94).

The read walls pair a kept worktree's path by its lower and, since
co-final-product-449, by its fold (NFC, then casefold). On a machine that
hands the walls the name in the other Unicode normal form than it is stored
in — a hosted macOS leg lists a decomposed name composed (check/26's leg
unit-9: the disk lists the name composed, the walls are handed the composed
spelling and their pairing spells it so) — a mention typed whole in the
stored form met neither member. The cure pairs both spellings, each member
made as the base makes its own, by its lower and by its fold; the fold of
either spelling is the fold the base already carries (the fold's own
normalization composes first), so only the lowers are added, and a path whose
two spellings agree — plain ASCII among them — gains no pairing. The pairings
only add mentions: on the round's base, measured through the kept kit of
co-final-product-334 at 59bb3bf1 (2026-12-10), all 15,448 cells of the kit's
four sets answer alike with the pairings laid by hand — the own 2,454, the
classes 4,400, the 7,985 recorded commands, the remedy 609 — with the bound's
forbidden direction at 0 and the function-level fold cells read within their
kept order of time.

Every test here uses the carriers and the names the tests of
co-final-product-449 and its measure already hold — the open, os.listdir, cat
and here-document carriers of ``test_co_final_product_431_round``, the name
``kept café`` in both normal forms, and, where a machine must hand the walls
another form than it stored, the stand-in the repair's twin cell uses (a
patch of ``paths.walled_roots`` that hands each kept worktree's path
composed). No other name, spelling, carrier or command is tried, and a name
that mixes the two forms is not built and not typed: the page says it as not
read.
"""
import unicodedata
from pathlib import Path

from vsdd.hooks import paths
from vsdd.rules import read_walls

from tests.hooks import test_spike_walled_worktree as wt
from tests.unit.test_co_final_product_431_round import carriers, fire_command

#: the one name the round's tests hold, in its two normal forms: the name the
#: tests of co-final-product-449 store decomposed (NFD) and the disk of a
#: hosted macOS leg lists composed (NFC).
COMPOSED = unicodedata.normalize("NFC", "kept café")
DECOMPOSED = unicodedata.normalize("NFD", "kept café")


def _refused_through_every_carrier(root, spelled):
    for carrier, command in carriers(".claude/worktrees/" + spelled):
        code, err = fire_command(root, command)
        assert code == 10, (
            "the walled name typed %r is a mention of the class holdout (%s "
            "carrier): the pairings carry both normal forms of the kept "
            "worktree's path (ORCH-2333 with ORCH-2300). stderr: %s"
            % (spelled, carrier, err[-400:]))
        assert "read-walls/class_denied" in err, err[-400:]


def test_a_name_stored_composed_is_refused_when_typed_decomposed(tmp_path):
    """ORCH-2300's direction, red on the round's base: a kept worktree whose
    name is stored composed (this worker's disk keeps it as stored) read by a
    command that types the decomposed spelling — a base letter and its
    combining mark — met neither pairing on the base (the fold scan folds the
    text one character at a time and composes nothing), so the read passed on
    a disk that takes both forms for one name. The pairings carry both forms,
    and the read is refused."""
    root, _worktree, _entry_id = wt.walled_project(tmp_path, COMPOSED)
    assert (root / ".claude" / "worktrees" / COMPOSED / "secret.md").exists()
    _refused_through_every_carrier(root, DECOMPOSED)


def test_a_name_stored_decomposed_is_refused_when_typed_composed(tmp_path):
    """The direction read since co-final-product-449: a name stored
    decomposed, typed composed — the fold member is composed — stays refused
    under the cure (the pairings only add mentions)."""
    root, _worktree, _entry_id = wt.walled_project(tmp_path, DECOMPOSED)
    assert (root / ".claude" / "worktrees" / DECOMPOSED / "secret.md").exists()
    _refused_through_every_carrier(root, COMPOSED)


def test_each_normal_form_typed_as_stored_is_refused(tmp_path):
    """Each normal form typed as it is stored: the pairing the base read it
    by — the path by its lower — carries both cells, as on the base. Each
    spelling's project stands in a folder of its own, named in plain letters
    as the 449 round's cells name theirs: two folders named by the two
    spellings are one folder on a disk that takes both normal forms for one
    name (a hosted macOS leg's), and the second project could not be made
    there. The kept worktree's own name keeps its normal form."""
    for folder, stored in (("composed", COMPOSED), ("decomposed", DECOMPOSED)):
        root, _worktree, _entry_id = wt.walled_project(tmp_path / folder, stored)
        assert (root / ".claude" / "worktrees" / stored / "secret.md").exists()
        _refused_through_every_carrier(root, stored)


def test_the_walls_handed_another_form_than_stored_the_stored_typing_is_refused(
        tmp_path, monkeypatch):
    """The mechanism the hosted macOS leg of check/26 showed — the walls
    handed the composed spelling of a name stored decomposed — played on any
    machine by the stand-in the repair's twin cell uses, and no new one:
    ``paths.walled_roots`` patched to hand each kept worktree's path
    composed. A plain name is refused as ever under the stand-in (the
    control, as the twin reads it), and the stored spelling typed back is a
    mention of the class by the cure's decomposed member (red on the round's
    base, where the read passed)."""
    stored = DECOMPOSED
    root, _worktree, _entry_id = wt.walled_project(tmp_path, stored)
    assert (root / ".claude" / "worktrees" / stored / "secret.md").exists()
    real = paths.walled_roots

    def handed_composed(project, where=None):
        return tuple(
            (Path(unicodedata.normalize("NFC", str(path))), ident)
            for path, ident in real(project, where))

    monkeypatch.setattr(paths, "walled_roots", handed_composed)
    _refused_through_every_carrier(root, stored)


def _members_handed(monkeypatch, root, worktree):
    """The members ``_walled_pairings`` builds for one kept worktree, in
    their order: the stand-in of the two count tests below. The walls are
    handed the worktree's path by a patch of ``read_walls._walled`` and asked
    as a caller whose row denies holdout; no ledger and no disk is asked for
    the worktree."""
    monkeypatch.setattr(
        read_walls, "_walled", lambda ctx, row: ((worktree, "sid"),))

    class _Row:
        name = "implementer"
        spike = False
        data = {"read_deny": ["holdout"]}

        def get(self, key, default=None):
            return self.data.get(key, default)

    class _Project:
        pass

    _Project.root = root

    class _Ctx:
        pass

    _Ctx.project = _Project()
    _Ctx.cwd = str(root)

    return [
        member for _name, member, _nested in read_walls._walled_pairings(
            _Ctx(), _Row())]


def test_a_plain_ascii_path_gains_no_pairing(tmp_path, monkeypatch):
    """A path of plain ASCII letters gains no pairing more than on the base:
    both normal forms of such a path are its own, so the member set is the
    base's own — the prefix, and its fold when the fold spells it otherwise
    (never for a name of small ASCII letters alone). Counted at the pairing
    builder, the name ``kept xi`` of the 449 round's plain cells."""
    plain = "kept xi"
    root, _worktree, _entry_id = wt.walled_project(tmp_path, plain)
    worktree = root / ".claude" / "worktrees" / plain
    prefix = worktree.relative_to(root).as_posix().lower()
    members = _members_handed(monkeypatch, root, worktree)
    folded = paths._folded(prefix)
    expected = [prefix] if folded == prefix else [prefix, folded]
    assert members == expected, members


def test_the_held_name_gets_two_members_in_either_stored_form(
        tmp_path, monkeypatch):
    """The members counted for the held name at the pairing builder, through
    the stand-in of the plain-ASCII count (no folder is made for the kept
    worktree: the count asks no disk for it). A name stored composed gets its
    path as the base spelled it and, beside it, the decomposed lower — the
    cure's one added member, the fold of a composed path being the path
    itself. A name stored decomposed gets its path and its fold, which is the
    composed spelling: the base's own two members, and the cure adds none.
    Two members either way, each standing once.

    The loop's two guards keep a member that already stands from being
    appended a second time, and the name stored decomposed, whose path and
    fold part, reads each guard alone (the table's two rows): without
    ``lowered != prefix`` the path itself stands twice, without
    ``lowered != folded`` the fold stands twice. For the name stored composed
    the path is its own fold, so either guard alone still keeps the composed
    spelling out there. The loop's composed spelling is appended for neither
    form of the held name: it is the path itself where the name is stored
    composed and the fold where it is stored decomposed."""
    composed = ".claude/worktrees/" + COMPOSED
    decomposed = ".claude/worktrees/" + DECOMPOSED
    assert composed != decomposed
    # the walls' fold composes first: one fold for both spellings
    assert paths._folded(composed) == composed
    assert paths._folded(decomposed) == composed

    for said, stored, expected in (
            ("stored composed", COMPOSED, [composed, decomposed]),
            ("stored decomposed", DECOMPOSED, [decomposed, composed])):
        worktree = tmp_path / ".claude" / "worktrees" / stored
        members = _members_handed(monkeypatch, tmp_path, worktree)
        assert members == expected, (
            "the held name %s is paired by its path as the base spelled it "
            "and by its other normal form beside it, each member once: %r"
            % (said, members))
        assert len(members) == len(set(members)) == 2, members
