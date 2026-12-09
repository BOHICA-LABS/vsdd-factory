"""The round co-final-product-257's own witnesses.

The round's cases stand where their riders put them: the hub and the
under-root-skip cells in ``tests/hooks/test_fix_worktree_by_place_link.py``
(the landed table of breaks beside them), the class reader's odd value in
``tests/unit/test_project.py``. This file holds the cell of the round's
product lines that no landed file the riders name a home in: the under-root
skip's filesystem-root spelling, the cell the arm the round removed was
reached by alone (the finding co-final-product-117-C2-1). Behavioural
answers are the same with the arm and without it — ``os.path.join`` appends
the separator exactly where the conditional appended it, and after
``os.path.abspath`` only the filesystem root carries a trailing one — so
this witness pins the cell itself, measured on the base 841177c3,
2026-12-08; the behavioural guard of the region is the hook file's
``test_c2_a_link_beside_the_root_named_as_the_root_and_more_answers_alike``
under the break row ``fwbp-r2c2-skip-separator-dropped``."""

import os
from pathlib import Path

from vsdd.project import _under_root_spelling


def test_c2_1_the_under_root_skip_asks_no_arm_of_the_root(tmp_path):
    """The skip answers at once for a path under the root as spelled where
    the root's own ``abspath`` carries the trailing separator — the
    filesystem root — and still walks for a neighbour whose name begins
    with the root's name."""
    (tmp_path / "by-git").mkdir()
    root = tmp_path / "by-git"
    # a root of /: the cell the removed arm was reached by alone
    assert _under_root_spelling(tmp_path / "by-git" / "src" / "x.py",
                                os.sep) is None
    # a path under the root as spelled: answered, not spelled anew
    assert _under_root_spelling(root / "src" / "x.py", root) is None
    # a neighbour whose name begins with the root's name: spelled anew
    beside = tmp_path / "by-gitX"
    beside.symlink_to(Path("by-git"), target_is_directory=True)
    assert _under_root_spelling(beside / "src" / "x.py", root) == os.path.join(
        str(root), "src", "x.py")
