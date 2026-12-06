"""The unit fix-hosted-13's own guard (ORCH-658): landed tests of the
origin proof built an expectation from the fixture ``plain_dir`` -- a
root made under /tmp, handed out UNRESOLVED -- and held it against what
the proof's command wrote or answered below the directory RESOLVED
(tests/e2e/origin/runner.py::_chosen_dir resolves ``--dir`` once,
WR-origin-proof-14). On macOS /tmp is a link to /private/tmp, so the two
differ there. The command was right; the expectation was not.

Two of them the hosted leg ``unit (macos-latest, py3.11, unit-4)`` of
the branch check/5 read red: ``test_the_drivers_edit_lands_once``
(tests/unit/test_origin_proof_legs.py: the pair ``os.replace`` was
called with) and ``test_a_symlinked_dir_resolves``
(tests/unit/test_origin_proof_runner.py: the row's ``dir``). Two more
have the same cause and never reach it on that runner, which has no
tmux, so they skip there: ``test_the_interactive_play_waits_for_the_
resumes_record`` and ``test_the_interactive_leg_plays_with_a_fresh_
home_and_zsh`` (tests/unit/test_origin_proof_legs.py) look for the
session's folder under a name made from the unresolved project path,
and the driver names it from the resolved one. They were found by
playing every landed test of the two files that takes ``plain_dir`` on
a root reached through a link (2026-12-05: twenty-three, these four the
only red ones). Each of the four now builds its expectation below the
directory resolved once, as the command does.

Linux's /tmp is no link, so no plain run here shows the fault, and the
fixture names /tmp itself, so a linked TMPDIR does not reach it either.
This file plays the four landed functions with a root that IS reached
through a link, the shape a macOS /tmp gives every path beneath it:
(a) the instrument is real -- the root's string and its resolved form
differ and name one directory; (b) each of the four passes on that
root, the command reached through the unresolved path. Every call plays
the landed function's own stand-in for claude and its own scratch home;
no real session is started. The two interactive ones skip, by their own
guard, where the machine has no tmux (and the zsh one where it has no
/usr/bin/zsh), and this file's case skips with them.

What this cannot show: the macOS file system itself (its /private
prefix, its case folding and normal form of names). The hosted macOS leg
stays the measure of those."""

from __future__ import annotations

import importlib
import os
import shutil
import tempfile
from pathlib import Path

import pytest

#: The landed functions of ORCH-658, with the order of the arguments they
#: take: the two the macOS leg read red, then the two it never reaches.
FOUR = (
    ("tests.unit.test_origin_proof_legs",
     "test_the_drivers_edit_lands_once",
     ("tmp_path", "plain_dir", "monkeypatch")),
    ("tests.unit.test_origin_proof_runner",
     "test_a_symlinked_dir_resolves",
     ("tmp_path", "monkeypatch", "plain_dir")),
    ("tests.unit.test_origin_proof_legs",
     "test_the_interactive_play_waits_for_the_resumes_record",
     ("tmp_path", "plain_dir", "monkeypatch")),
    ("tests.unit.test_origin_proof_legs",
     "test_the_interactive_leg_plays_with_a_fresh_home_and_zsh",
     ("tmp_path", "monkeypatch", "plain_dir")),
)


@pytest.fixture
def linked_root():
    """A root REACHED THROUGH A LINK, as every path under a macOS /tmp is:
    ``<base>/through`` is a link to ``<base>/real`` and the root handed
    out is ``<base>/through/root``. Like the landed ``plain_dir`` it is a
    plain ASCII path under /tmp that ignores TMPDIR (WR-origin-proof-14),
    and it is removed by its own path."""
    base = Path(tempfile.mkdtemp(prefix="fh13-", dir="/tmp"))
    (base / "real").mkdir()
    (base / "through").symlink_to(base / "real", target_is_directory=True)
    root = base / "through" / "root"
    root.mkdir()
    yield root
    shutil.rmtree(base, ignore_errors=True)


def test_the_root_is_reached_through_a_link(linked_root):
    """(a) the instrument is real: the root's own string is not its
    resolved form, and both name the one directory."""
    resolved = linked_root.resolve()
    assert linked_root.is_dir()
    assert str(resolved) != str(linked_root), linked_root
    assert os.path.samefile(linked_root, resolved)
    assert "through" in linked_root.parts and "through" not in resolved.parts


@pytest.mark.parametrize("module, name, order", FOUR, ids=[row[1] for row in FOUR])
def test_the_four_hold_on_a_root_reached_through_a_link(module, name, order, tmp_path,
                                                        monkeypatch, linked_root):
    """(b) each of the four landed functions passes when its root is
    reached through a link: the command is given the unresolved path, and
    the expectation is built below the directory resolved once."""
    given = {"tmp_path": tmp_path, "plain_dir": linked_root, "monkeypatch": monkeypatch}
    function = getattr(importlib.import_module(module), name)
    function(*[given[word] for word in order])
    # the play did run on the root: the command made its tree there.
    assert any(linked_root.iterdir()), "nothing was made under the linked root"
