"""The round fix-hosted-11's own test of the landed flags-choice test
(ORCH-630).

``tests/unit/test_hub_gates.py::test_flag_choice_member_threading`` named
the flags proposal's runbook ``README.md`` and committed a ``README.md``
into the members of the hub, which
``tests/unit/hub_project.py::clone_member`` seeds with ``readme.md``. On a
case-folding file system (macOS APFS by default) a write under a name that
differs only by case from a file of the folder lands in that file and the
folder keeps the old spelling: the member's head held no ``README.md``, the
choice check rightly refused the runbook, the scan never reached the spied
readers, and the landed test failed on every macOS hosted leg while its
Linux legs stayed green (run 47558160325, leg unit (macos-latest, py3.11,
unit-3), 1 failed of 1382; both Linux legs of the same bin and commit
green). Measured on the pushed trunk d2626eba and on the stack's top
55b74781 by the fork's emulation: the landed test red with
``AssertionError: []``, the log asking ``README.md`` and keeping
``readme.md`` twice, once per member. The round's repair names the runbook
``CLAUDE.md`` — the other name of the member view's default docs class
(``vsdd/state/detection.py`` extends ``paths["docs"]`` with both), which
meets no file the fixture seeds by case.

Here the instance is held on a machine whose file system does not fold:
the stand-in below wraps ``builtins.open`` and ``io.open`` for the length
of a test, so that a write under a name that differs only by case from a
file of the folder is made to that file, and every such folded write is
kept in a list the test can read. The stand-in is a stand-in, not the
thing itself: the cases ask the file system first, and where the folder
folds by itself the stand-in has nothing to do and every case still holds.
"""

from __future__ import annotations

import ast
import builtins
import inspect
import io
import os
import subprocess
from pathlib import Path


def _folds_by_itself(folder: Path) -> bool:
    """Ask the file system, not the platform: does a write of a name leave a
    second name that differs only by case, or does the folder fold?"""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Probe").write_text("x", encoding="utf-8")
    return (folder / "probe").exists()


def _case_folding_writes(monkeypatch) -> list:
    """Lay the stand-in for a case-folding file system: a write, made in
    this process under a name that does not exist as asked and has a
    sibling equal under ``str.casefold``, is made to the sibling instead --
    what macOS APFS answers a writer by default. Every folded write is
    recorded in the returned list as ``(the name asked, the name kept)``."""
    folded: list = []
    real_open = io.open

    def opened(file, mode="r", *args, **kwargs):
        if any(letter in str(mode) for letter in "wxa+") and isinstance(
                file, (str, os.PathLike)):
            path = os.fspath(file)
            if isinstance(path, str) and not os.path.lexists(path):
                parent, name = os.path.split(path)
                try:
                    names = os.listdir(parent or ".")
                except OSError:
                    names = []
                for other in names:
                    if other != name and other.casefold() == name.casefold():
                        folded.append((name, other))
                        file = os.path.join(parent, other)
                        break
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(io, "open", opened)
    monkeypatch.setattr(builtins, "open", opened)
    return folded


def test_the_stand_in_folds_a_write_that_differs_only_by_case(
        tmp_path, monkeypatch):
    """The instrument itself: under the stand-in a write of ``README.md``
    into a folder that holds ``readme.md`` leaves one name holding the new
    text, a name with no case-fold sibling is made as asked, and the list
    keeps the one folded write -- while on a file system that folds by
    itself the stand-in has nothing to do and the list stays empty."""
    by_itself = _folds_by_itself(tmp_path / "probe")
    folder = tmp_path / "member"
    folder.mkdir()
    (folder / "readme.md").write_text("old\n", encoding="utf-8")

    folded = _case_folding_writes(monkeypatch)
    (folder / "README.md").write_text("new\n", encoding="utf-8")
    assert sorted(os.listdir(folder)) == ["readme.md"], os.listdir(folder)
    assert (folder / "readme.md").read_text(encoding="utf-8") == "new\n"

    (folder / "notes.txt").write_text("side\n", encoding="utf-8")
    assert sorted(os.listdir(folder)) == ["notes.txt", "readme.md"]
    assert folded == ([] if by_itself else [("README.md", "readme.md")]), folded


def test_the_landed_function_under_the_stand_in(tmp_path, monkeypatch):
    """The landed test's own function, called after the stand-in is laid:
    it passes, and no write of it is folded -- with the round's repair no
    name it writes differs only by case from a file the fixture seeded
    (the round's break, the runbook's name back to ``README.md`` in the
    landed test, is shown red here and by the next case; see
    ``tests/unit/fix_hosted_11_breaks.json``)."""
    from tests.unit.test_hub_gates import test_flag_choice_member_threading

    folded = _case_folding_writes(monkeypatch)
    test_flag_choice_member_threading(tmp_path, monkeypatch)
    assert folded == [], folded


def test_no_name_of_the_function_meets_a_seeded_name_by_case(tmp_path):
    """The instance held by its own names, with no stand-in, so that it
    holds on every leg: no string constant of the landed function equals,
    under ``str.casefold``, a top-level name ``git ls-files`` gives in a
    member of the hub fixture while differing from it as written."""
    from tests.unit import test_hub_gates
    from tests.unit.hub_project import MEMBERS, make_hub

    hub = make_hub(tmp_path)
    seeded: set = set()
    for _name, rel in MEMBERS:
        listing = subprocess.run(
            ["git", "-C", str(hub / rel), "ls-files", "-z"],
            capture_output=True, check=True)
        seeded |= {one.split("/")[0]
                   for one in listing.stdout.decode("utf-8").split("\0")
                   if one}
    assert "readme.md" in seeded, sorted(seeded)

    source = inspect.getsource(
        test_hub_gates.test_flag_choice_member_threading)
    constants = {node.value for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.Constant)
                 and isinstance(node.value, str)}
    met = sorted((text, name) for text in constants for name in seeded
                 if text != name and text.casefold() == name.casefold())
    assert not met, met
