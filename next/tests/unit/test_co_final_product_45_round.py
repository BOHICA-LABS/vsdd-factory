"""The round's own tests (co-final-product-45, REL-3).

The release's landing (gates/release_land.py) calls ``local.move_branch``
with a context that holds no story among its arguments (gates/release.py
builds it from cycle, run and session), and its ``_with_again`` appends
``; then run /vsdd-factory:release again`` to what comes back. In a dirty
checkout that answer has to be the page's M-DIRTY text with the branch named
(rewrite/spec/commands/release.md): the story's text, whose subject is a
merge and whose remedy is the story again, is what a story's delivery
(delivery/deliver.py) answers with, and its line stays byte for byte.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from tests.unit import delivery_fixtures as fx

STORY = fx.STORY


def _rev(root, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()


def _context(root, args: dict):
    """A real ``JobContext`` carrying ``args`` as given: the round needs one
    without a story (delivery_fixtures.job_context always puts one in)."""
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    log = Path(root) / ".factory" / "local" / "jobs" / "delivery-test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    return JobContext(
        root=Path(root),
        key="delivertest",
        args=args,
        config=load(Path(root) / ".factory" / "factory.toml"),
        log=log,
        deadline=time.monotonic() + 600.0,
        guard={},
    )


def _story_context(root, run: str = ""):
    return _context(root, {"story": STORY, "run": run, "session": fx.story_ready.SESSION})


def _release_context(root, run: str = ""):
    """The release's context: cycle, run and session, and no story."""
    return _context(root, {"cycle": fx.CYCLE, "run": run, "session": fx.story_ready.SESSION})


def _merge_commit(ns, ctx, old: str) -> str:
    """A delivery-style merge commit in the integration worktree."""
    from vsdd.delivery import local
    from vsdd.state import worktrees

    integration = worktrees.set_integration(ns.root, old)
    code, line = local.merge_story(ctx, integration, "squash", ns.head)
    assert code == 0, line
    code, line = local.commit_staged(ctx, integration, STORY, "Sample story")
    assert code == 0, line
    return _rev(integration, "rev-parse", "HEAD")


def test_release_landing_dirty_answer_is_m_dirty(tmp_path):
    """Through the REAL move_branch in a dirty checkout: the release's call
    (no story among the arguments) answers the page's M-DIRTY text with the
    branch named, so the refusal a person reads ends ``: commit or stash
    them; then run /vsdd-factory:release again``."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    story_ctx = _story_context(ns.root, ns.run)
    release_ctx = _release_context(ns.root, ns.run)
    old = fx.target_head(ns.root)
    new = _merge_commit(ns, story_ctx, old)
    (ns.root / "src" / "module.py").write_text("value = 777\n", encoding="utf-8")

    status, value = local.move_branch(release_ctx, "develop", old, new)

    assert status == "dirty"
    assert value == (
        "the checkout that holds develop has changes the release would "
        "overwrite: commit or stash them"
    )
    assert fx.target_head(ns.root) == old  # nothing moved


def test_story_landing_dirty_answer_is_the_storys(tmp_path):
    """Through the REAL move_branch in a dirty checkout: a story's call keeps
    its own line byte for byte (the shape of
    test_delivery_local.test_move_branch_three_answers, case 2)."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import local

    ctx = _story_context(ns.root, ns.run)
    old = fx.target_head(ns.root)
    new = _merge_commit(ns, ctx, old)
    (ns.root / "src" / "module.py").write_text("value = 777\n", encoding="utf-8")

    status, value = local.move_branch(ctx, "develop", old, new)

    assert status == "dirty"
    assert value == (
        f"the merge of {STORY} would overwrite uncommitted changes in the main checkout: "
        "commit or stash them there, then run the story again"
    )
    assert fx.target_head(ns.root) == old  # nothing moved
