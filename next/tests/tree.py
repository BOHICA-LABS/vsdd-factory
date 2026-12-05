"""The tree's own place, for every test that builds a path (ORCH-317, CO2).

A test under ``tests/`` passes in two layouts: staged, the tree standing as
``next/`` beside the repository's other entries, and promoted, the tree moved
to the repository's root (cutover step X3). Path arithmetic that climbs from
a test's own place -- ``parents[3]``, ``NEXT.parent``, a join of a constant
``next`` -- answers in one layout and breaks in the other; this module is
the one reader of the tree's place, and the one resolver of a table row's
path. The lint of the staging paths (``tests/lint/test_staging_paths.py``)
walks every other test module by ``ast`` and holds it level with the helper.

Five names, and no more:

``ROOT``    the tree's root: the folder that holds ``tests/``, ``plugins/``
            and ``tools/`` -- ``next/`` staged, the repository's root
            promoted.
``tree_path(row)``  the path a row of a table of breaks names: a row
            ``next/<rest>``, as every table of breaks writes it, gives
            ``ROOT / <rest>``; a row ``rewrite/spec/<rel>`` gives the
            design's first home that holds it -- the spec beside the tree,
            or the copy under ``tests/design`` after cutover step X8
            (:func:`tests.design.design_path`); any other row is refused
            with an ``AssertionError`` that names it. The tables keep their
            rows; the staging part of a row is data, not arithmetic.
``repository()``    the pair: the top level of the git repository that
            holds the tree, and the tree's prefix in it -- ``next/``
            staged, the empty string promoted -- read from git, for the
            tests that run git over the tree.
``staged()``        whether that prefix is not empty.
``copy_tree(dest)`` every tracked and new file of the tree copied to
            ``dest``, then ``git init``, ``git add -A -f`` and one commit
            there, the template's environment kept: the model of the tree
            as a download leaves it, the reader of which is
            ``tests/unit/release_tools_layout.py``'s ``lay_out``.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from tests.design import design_path as _design_path

ROOT = Path(__file__).resolve().parents[1]


def tree_path(row: str) -> Path:
    """The path a row of a table of breaks names, in the layout of today.

    ``next/<rest>`` is the tree's own entry ``<rest>``; ``rewrite/spec/<rel>``
    is the design's first home that holds ``<rel>``; anything else is a row
    this module does not resolve, and is named by the refusal.
    """
    if row == "next" or row.startswith("next/"):
        return ROOT / row[len("next/"):]
    if row.startswith("rewrite/spec/"):
        return _design_path(row[len("rewrite/spec/"):])
    raise AssertionError(f"tree_path: a row this tree does not resolve: {row!r}")


def repository() -> tuple[Path, str]:
    """The repository that holds the tree, and the tree's prefix in it."""
    top = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    prefix = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--show-prefix"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return Path(top), prefix


def staged() -> bool:
    """Whether the tree stands as a staging folder (``next/``) in its
    repository, and not yet promoted."""
    return repository()[1] != ""


def _git(dest: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", *arguments], cwd=str(dest), check=True, capture_output=True, text=True,
    )


def copy_tree(dest: Path) -> Path:
    """Every tracked and new file of the tree, copied and committed at
    ``dest``: the tree as a download leaves it, a git repository of its
    own. Returns ``dest``."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    listing = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=str(ROOT), check=True, capture_output=True,
    ).stdout
    for name in (part.decode("utf-8") for part in listing.split(b"\0") if part):
        source = ROOT / name
        if not source.is_file():
            continue
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    _git(dest, "init", "-q")
    _git(dest, "-c", "user.name=layout", "-c", "user.email=layout@example.invalid",
         "add", "-A", "-f")
    _git(dest, "-c", "user.name=layout", "-c", "user.email=layout@example.invalid",
         "commit", "-q", "--no-gpg-sign", "-m", "the tree as a download leaves it")
    return dest
