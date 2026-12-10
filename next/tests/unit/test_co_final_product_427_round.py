"""Round co-final-product-427 (2026-12-09, a last round of the close-out):
what the record left to the close-out in product files and their tests.

The entries this round made live beside their landed homes — the count's
refusals, its cost and the id's ``--text`` reading in
``tests/unit/test_co_final_product_369_round.py``, the second seat's
reading in ``tests/unit/test_delivery_pr_update.py``. What has no home
there stands here: the seat's own primitive,
``delivery/pr.py::_home_id_of``, whose root-commit branch no rebase walk
reaches."""

from vsdd.delivery.pr import _EMPTY_TREE, _home_id_of
from vsdd.state.gate_evidence import patch_id


def _git(tree, *args: str) -> str:
    import subprocess

    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_the_second_seats_primitive_is_the_homes_tree_form(tmp_path):
    """ORCH-2162's primitive: ``_home_id_of`` answers the home's own
    tree-form id of one commit — :func:`state.gate_evidence.patch_id` of
    the commit against its parent — so a pair the seat reads equal is a
    pair the lookups' own id reads equal. A root commit diffs against the
    empty tree, and a commit whose parent diff is empty answers the empty
    id."""
    tree = tmp_path / "repo"
    tree.mkdir()
    _git(tree, "init", "-q", ".")
    (tree / "f.txt").write_text("one\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "root")
    root = _git(tree, "rev-parse", "HEAD")
    assert _home_id_of(tree, root) == patch_id(tree, _EMPTY_TREE, root), \
        "a root commit diffs against the empty tree"
    (tree / "f.txt").write_text("one\ntwo\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "change")
    head = _git(tree, "rev-parse", "HEAD")
    base = _git(tree, "rev-parse", "HEAD~1")
    assert _home_id_of(tree, head) == patch_id(tree, base, head), \
        "the seat's id is the home's tree-form id of the parent diff"
    # an empty commit: no diff, no id — the seat reads equal what the home
    # reads empty
    _git(tree, "commit", "-q", "--allow-empty", "-m", "an empty commit")
    empty = _git(tree, "rev-parse", "HEAD")
    assert _home_id_of(tree, empty) == ""
