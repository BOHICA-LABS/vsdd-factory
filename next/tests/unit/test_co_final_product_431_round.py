"""ORCH-2182's measure for the hosted macOS legs: what a disk that folds case
takes for a walled worktree's name spelled with a dotted capital I (U+0130),
a sharp s (U+00DF) or a ligature (U+FB01).

The read walls compare a command's text with a walled worktree's path without
case: both sides of the comparison in ``rules/read_walls.py::_mention_hit``
go through ``str.lower()`` (the prefixes come out of ``_walled_prefix`` and
``_mention_pairings`` lowered). Three spellings of a walled worktree's name
are no mention for that comparison, each measured through the real hook entry
with the whole registry for the implementer on the worker (the kept sets d
and e of the pass co-final-product-416-r2):

* a dotted capital I for the name's last ``i`` (``kept xi`` -> ``kept xİ``);
* a dotted capital I for an ``i`` that is not the last letter
  (``kept xiy`` -> ``kept xİy``, ``ikept z`` -> ``İkept z``);
* the upper-case spelling of a name that holds a sharp s or a ligature
  (``kept maß`` -> ``KEPT MASS``, ``kept ﬁle`` -> ``KEPT FILE``).

On the worker's disk each spelling names another folder; Python's full case
folding tells the first two apart from the walled name and makes the third
equal to it. What a disk that folds case takes for the same name is what this
test measures, one test, the three spellings the rider names and no other,
each a case of its own with the spelling in its id. Every case asks the file
system itself whether the spelled path opens the walled ``secret.md`` -- and,
where it does, that the file opened so is the walled one; the read of that
spelled path is then handed as text to the real hook entry with the whole
registry for a caller the walls deny, through the open, os.listdir, cat and
here-document carriers, nothing of a command run. The assertion: where the
disk opens the walled file by that spelling, the read walls refuse it -- a
failure says in plain words that on this system the read walls pass a read
the disk serves, with the spelling and ORCH-2182 named; where the disk does
not open it, the cell holds what the base answers today, measured through the
real hook on the worker on 2026-12-09 at 59f1523c46dd: every spelled cell
answers 0 (the read passes) and every control 10. Beside them the control
cells, on every disk: the plain upper-case spelling of the walled name --
every letter that has a single capital changed, a sharp s and a ligature
kept, so ``str.lower()`` gives the walled name back -- is refused.

THE TEST IS GREEN ON THIS WORKER AND ON THE UBUNTU LEGS BY CONSTRUCTION: the
disks keep the names apart, so every spelled cell holds today's answer. ON A
HOSTED macOS LEG A RED WAS THE FINDING ITSELF until the mark said below
(check/21 read it so). SINCE THE MARK the finding reads there as an expected
failure, and a red on such a leg is something else: the cure showing as an
unexpected pass, or another fault; it is read from the job's log. No line of
the product moves (ORCH-2182, tests alone).

MEASURED ON 2026-12-10 (the hosted run 48478930774 of check/21, the leg unit
(macos-latest, py3.11, unit-8): 2 failed, 3611 passed): THE THIRD SPELLING IS
THE FINDING ON A DISK THAT FOLDS CASE: the disk opens the walled file of
``kept maß`` under ``KEPT MASS`` and of ``kept ﬁle`` under ``KEPT FILE`` and
the hook answers code 0 for the read through the open carrier, the first one
asked (the log shows no further carrier: the test stopped there); the three
cases of the dotted capital I read green there.
ORCH-2182 stays open (a named limit of 1.0; the walls' round for a folding
disk cures it). UNTIL THAT ROUND LANDS THE MEASURE STAYS A MEASURE AND THE LEG
READS GREEN (fix-orch-2182-measure-mark, tests alone): for those two cases,
and only where the disk itself opens the walled file by the spelling, the cell
carries at run time a STRICT EXPECTED FAILURE that names ORCH-2182 and takes
``Orch2182Shown`` alone -- the error this test raises at its end where the
hook answered CODE 0 for a spelled read the disk serves. THE MARK TAKES THAT
ONE ANSWER AND NO OTHER: all four carriers of a marked cell are asked; a
carrier the read walls refuse passes its two assertions; a carrier answered
with code 0 is the finding, kept for the end; ANY OTHER ANSWER -- code 10
under another id than the walls' own (a crashed rule's fail-closed word, a
deadline, another rule's block) or any other code -- fails the cell at once
by the assertion's own error, a plain failure. Strict: the day the walls
refuse every such read on such a disk the cell reads as an unexpected pass
and the leg is red until the mark leaves this file. Where the disk keeps the
names apart nothing is marked and the cell holds what it held; a dotted
capital I that a disk serves is still a plain failure; the samefile question
and the controls stay plain on every disk and run before that error is
raised, so a red control is never covered by the mark."""

from __future__ import annotations

import os

import pytest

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

#: the two cases the hosted macOS leg of check/21 read red (run 48478930774,
#: unit-8): the kinds of CASES whose spelling a disk that folds case serves
#: and the read walls pass (ORCH-2182, open). Where the disk opens the walled
#: file by the spelling, the cell of such a case is a strict expected failure.
SHOWN_ON_A_FOLDING_DISK = frozenset((
    "the upper-case of a sharp s",
    "the upper-case of a ligature",
))


class Orch2182Shown(AssertionError):
    """ORCH-2182 as the measure shows it: the disk opens the walled file by
    the spelling and the hook answered code 0 for that read. Raised by the
    test at its end, behind the controls, for a case of
    SHOWN_ON_A_FOLDING_DISK alone and for that one answer alone; the one
    error the strict expected failure takes."""


def plain_upper(name: str) -> str:
    """Every letter that has a single capital, capitalized, and no other
    letter -- a sharp s and a ligature have none -- so ``str.lower()`` of it
    is the walled name again: what the walls' comparison without case
    assumes."""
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
    tmp_path, request, kind, walled, spelled
):
    """ORCH-2182's measure: the disk asked, then the walls asked, per
    spelling and carrier, the control beside them."""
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

    # the mark, at run time: the disk serves the spelling of a case the macOS
    # leg of check/21 read red -- ORCH-2182 is open, so the cell is a strict
    # expected failure of Orch2182Shown and of nothing else.
    marked = opens_by_spelling and kind in SHOWN_ON_A_FOLDING_DISK
    if marked:
        request.node.add_marker(pytest.mark.xfail(
            strict=True, raises=Orch2182Shown,
            reason="ORCH-2182 (open, a named limit of 1.0): this disk "
                   "serves the walled file of %r under the spelling %r and "
                   "the hook answers code 0 for that read; the mark takes "
                   "that answer alone and leaves with the walls' round for a "
                   "folding disk" % (walled, spelled)))
    shown = None

    # (ii) the spelled read handed as text to the real hook entry; (iii) the
    # assertion: where the disk opens the walled file by that spelling, the
    # read walls refuse it; where it does not, the cell holds what the base
    # answers today.
    spelled_rel = ".claude/worktrees/" + spelled
    for carrier, command in carriers(spelled_rel):
        code, err = fire_command(root, command)
        if opens_by_spelling:
            message = (
                "ORCH-2182: on this system the read walls pass a read the "
                "disk serves. The disk opens the walled file of %r under the "
                "spelling %r (%s; %s carrier) -- os.path.exists answers True "
                "for it and the file opened so is the walled one -- yet the "
                "hook answers code %d, not the read-walls refusal. The "
                "comparison without case does not take for the same name "
                "what this disk takes; the spelling is the finding's."
                % (walled, spelled, kind, carrier, code))
            try:
                assert code == 10, message + " stderr: " + err[-400:]
                assert "read-walls/class_denied" in err, message + " stderr: " + err[-400:]
            except AssertionError as error:
                if not marked or code != 0:
                    raise
                # code 0 for a marked cell, the finding itself: kept for the
                # end; the other carriers and the controls are still asked,
                # plainly, and any other answer has failed the cell above
                shown = shown or error
        else:
            assert code == 0, (
                "the disk keeps %r and %r apart (os.path.exists is False for "
                "the spelled path), so the cell holds what the base answers "
                "today: the read passes, as measured through the real hook "
                "on the worker (ORCH-2182's table; %s carrier). stderr: %s"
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

    # the finding itself, behind the controls: the one error the mark takes.
    if shown is not None:
        raise Orch2182Shown(str(shown)) from shown
