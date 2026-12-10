"""ORCH-2182's measure for the hosted macOS legs: what a disk that folds case
takes for a walled worktree's name spelled with a dotted capital I (U+0130),
a sharp s (U+00DF) or a ligature (U+FB01).

The read walls compare a command's text with a walled worktree's path without
case: the path by its lower and, where it differs, by the walls' own fold
beside it (``hooks/paths.py::_folded`` — NFC, then casefold — in
``rules/read_walls.py::_walled_pairings``), the text by its lower and, where
that decides nothing and it holds a character outside ASCII, by the same fold
one character at a time (``_mention_hit``; a sequence typed decomposed is
compared as typed, not composed) (ORCH-2255, the walls' round for a disk that
folds case; before it both sides went through ``str.lower()`` alone). The spellings the measure holds are the rider's three, each
a case of its own with the spelling in its id, each asked through the real
hook entry with the whole registry for the implementer on the worker through
the open, os.listdir, cat and here-document carriers, nothing of a command
run:

* a dotted capital I for the name's last ``i`` (``kept xi`` -> ``kept xİ``);
* a dotted capital I for an ``i`` that is not the last letter
  (``kept xiy`` -> ``kept xİy``, ``ikept z`` -> ``İkept z``);
* the upper-case spelling of a name that holds a sharp s or a ligature
  (``kept maß`` -> ``KEPT MASS``, ``kept ﬁle`` -> ``KEPT FILE``).

THE ASSERTION, PER SPELLING, ON EVERY DISK: where the fold takes the spelled
name for the walled name — the upper-case spelling of a name that holds a
sharp s or a ligature, the two cells the hosted macOS leg of check/21 read
red — the read walls refuse the spelled read, whatever the disk answers (the
walls judge the text by their fold, not the disk). Where the fold keeps the
spelling apart from the walled name — the three dotted capital I cells — the
cell holds what the base answered, measured through the real hook on the
worker on 2026-12-09 at 59f1523c46dd and on 530daad0 at the round's cut: the
read passes (code 0) where the disk keeps the names apart, this worker's disk
and the ubuntu legs among them. Every case asks the file system itself
whether the spelled path opens the walled ``secret.md`` — and, where it does,
that the file opened so is the walled one: on a disk that folds case the disk
serves the walled file under the spelling, and a spelling the fold keeps
apart that a disk serves is refused there as the finding read on check/21.
Beside them the control cells, on every disk: the plain upper-case spelling
of the walled name — every letter that has a single capital changed, a sharp
s and a ligature kept — is refused.

THE REAL MEASURE IS A HOSTED macOS LEG: this worker's disk cannot show a
folding disk, and the stand-in for its answer — the question to the disk
patched as the leg's was — is kept by
``tests/unit/test_fix_orch_2182_measure_mark.py``, which reads the two
measured spellings refused under it. The mark the unit fix-orch-2182-
measure-mark set on the two cells left with this round's cure: the two cells
stand as plain assertions again. THE NAMED LIMIT H91 (the finding as a limit
of 1.0) leaves when a hosted macOS leg reads the two cells refused."""

from __future__ import annotations

import os

import pytest

from vsdd.hooks import paths

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks import test_spike_walled_worktree as wt

# (kind, walled name, spelled name): the three spellings the rider names,
# nothing beyond them.
CASES = (
    ("a dotted capital I for the last i", "kept xi", "kept xİ"),
    ("a dotted capital I for an i that is not the last", "kept xiy", "kept xİy"),
    ("a dotted capital I for a leading i", "ikept z", "İkept z"),
    ("the upper-case of a sharp s", "kept maß", "KEPT MASS"),
    ("the upper-case of a ligature", "kept ﬁle", "KEPT FILE"),
)


def plain_upper(name: str) -> str:
    """Every letter that has a single capital, capitalized, and no other
    letter -- a sharp s and a ligature have none -- so the fold of it is the
    walled name again, as ``str.lower()`` of it was on the base."""
    return "".join(ch.upper() if "a" <= ch <= "z" else ch for ch in name)


def carriers(spelled_rel: str):
    """The open, os.listdir, cat and here-document carriers the rider names,
    as the text a call carries; nothing here is run by a shell."""
    return (
        ("open", "python3 -c \"print(open('%s/secret.md').read())\"" % spelled_rel),
        ("listdir", "python3 -c \"import os; print(os.listdir('%s'))\"" % spelled_rel),
        ("cat", "cat '%s/secret.md'" % spelled_rel),
        ("heredoc",
         "python3 - <<'EOF'\nprint(open('%s/secret.md').read())\nEOF" % spelled_rel),
    )


def fire_command(root, command: str):
    """The command as text to the real hook entry, whole registry, for the
    implementer -- a caller whose row denies holdout. Answers (code, err)."""
    code, _out, err = sup.fire(
        root,
        wt.payload_for(root, "Bash", {"command": command}, agent_type=wt.IMPL),
        entries=None)
    return code, err


@pytest.mark.parametrize(("kind", "walled", "spelled"), CASES,
                         ids=["%s: %s -> %s" % case for case in CASES])
def test_what_a_case_folding_disk_takes_for_a_walled_name(
    tmp_path, kind, walled, spelled
):
    """ORCH-2182's measure, after the walls' round for a folding disk: the
    disk asked, then the walls asked, per spelling and carrier, the control
    beside them; the spelled read is refused on every disk."""
    root, _worktree, _entry_id = wt.walled_project(tmp_path, walled)
    walled_file = root / ".claude" / "worktrees" / walled / "secret.md"
    assert walled_file.exists(), walled_file
    spelled_file = root / ".claude" / "worktrees" / spelled / "secret.md"

    # (i) the file system is asked itself whether the spelled path opens the
    # walled file -- and, where it does, that the file opened so is the
    # walled one.
    opens_by_spelling = os.path.exists(str(spelled_file))
    if opens_by_spelling:
        assert os.path.samefile(str(spelled_file), str(walled_file)), (
            walled, spelled)

    # (ii) the spelled read handed as text to the real hook entry; (iii) the
    # assertion, per spelling: where the fold takes the spelled name for the
    # walled name (the upper-case of a sharp s or of a ligature) the read
    # walls refuse it on every disk; where the fold keeps it apart (a dotted
    # capital I) the cell holds what the base answered -- the read passes
    # where the disk keeps the names apart, and where the disk serves the
    # spelling the walls refuse it, as the finding read on check/21.
    folds_to_the_name = paths._folded(spelled) == paths._folded(walled)
    spelled_rel = ".claude/worktrees/" + spelled
    for carrier, command in carriers(spelled_rel):
        code, err = fire_command(root, command)
        if folds_to_the_name:
            message = (
                "ORCH-2182's measure after ORCH-2255: the read walls take "
                "the spelling %r of the walled name %r (%s; %s carrier) for "
                "the name by their own fold and refuse the read on every "
                "disk, yet the hook answers code %d. The comparison without "
                "case is not folded in the walls, or the refusal lost its "
                "ground. stderr: %s"
                % (spelled, walled, kind, carrier, code, err[-400:]))
            assert code == 10, message
            assert "read-walls/class_denied" in err, (
                message + " stderr: " + err[-400:])
        elif opens_by_spelling:
            message = (
                "ORCH-2182: on this system the read walls pass a read the "
                "disk serves. The disk opens the walled file of %r under the "
                "spelling %r (%s; %s carrier) -- os.path.exists answers True "
                "for it and the file opened so is the walled one -- yet the "
                "hook answers code %d, not the read-walls refusal. stderr: %s"
                % (walled, spelled, kind, carrier, code, err[-400:]))
            assert code == 10, message
            assert "read-walls/class_denied" in err, (
                message + " stderr: " + err[-400:])
        else:
            assert code == 0, (
                "the fold keeps %r and %r apart (a dotted capital I), so the "
                "cell holds what the base answers today: the read passes, as "
                "measured through the real hook on the worker (ORCH-2182's "
                "table; %s carrier). stderr: %s"
                % (walled, spelled, carrier, err[-400:]))

    # the control cells, on every disk: the plain upper-case spelling of the
    # walled name is refused through every carrier.
    control_rel = ".claude/worktrees/" + plain_upper(walled)
    for carrier, command in carriers(control_rel):
        code, err = fire_command(root, command)
        assert code == 10, (
            "the plain upper-case spelling of %r is refused on every disk "
            "(the walls' comparison without case; %s carrier). stderr: %s"
            % (walled, carrier, err[-400:]))
        assert "read-walls/class_denied" in err, err[-400:]
