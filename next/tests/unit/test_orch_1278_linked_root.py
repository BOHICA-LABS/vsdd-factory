"""ORCH-1278, a reading-first round (co-final-product-251): at a project root
spelled through a symbolic link that stands INSIDE the project and names it
(``<root>/inlink -> .``), a checkpoint's closing flush answers exit 1,
``ok: false``, ``flush failed unexpectedly: AttributeError("'Project' object
has no attribute 'config'")``, where the plain path and a link BESIDE the
project close the run.

Everything in this file is pinned AS MEASURED on the base commit ``da156b3c``
(2026-12-08, plays run through the test queue on the Linux worker), not as
right: the round changes no product line. What the plays named:

* The raising function is ``vsdd.hooks.paths._product_classes``
  (``hooks/paths.py``, the ``config=project.config`` argument), reached from
  the real command ``vsdd checkpoint ingest`` through
  ``state.checkpoint.run_checkpoint`` -> the frame machine's closing
  ``state.surveys.steps.checkpoint_flush`` -> ``state.commits.flush`` ->
  ``_flush_locked`` (``leftovers_candidates``, commits.py:185) ->
  ``state.surveys.row_leftovers.candidates`` -> ``_candidates`` ->
  ``_classified`` -> ``hooks.paths.classes_of`` -> ``_classify`` ->
  ``_product_classes``; ``state.commits.flush`` catches the AttributeError
  in its blanket handler (commits.py:134) and turns it into the message.
  Measured by a traceback play at a hub and in a single project alike: the
  frames are the same in both.
* The root is first handed on unresolved where the command takes ``-C``:
  ``cli.dispatch`` stores ``find_project_root(start)`` as the invocation's
  root, and ``find_project_root`` resolves no symlink by design, so every
  layer below reads the root spelled through the link.
* Why only the inside link: ``_classify`` resolves the project's root
  (``os.path.realpath``) while the classified path keeps its link
  component, so a state path spelled through ``inlink`` misses the state
  branch (``_under(abs_path, root / ".factory")``) and falls into the
  branch that reads ``project.config`` — and the ``Project`` that
  ``row_leftovers.candidates`` builds through ``vsdd.project.detect``
  carries no ``config`` attribute at all. By the plain spelling the same
  state file classes in the state branch (``('control',)``) and
  ``project.config`` is never read.

Measurements recorded by the plays this round ran (the r5 spell play of
co-final-product-63 replayed cell for cell, and this round's own traceback
and divergence plays), remeasured on this base on 2026-12-08 with the
file's own ``_open_spelled`` world through the real dispatcher, repeated:
at the closing worlds (a reference clone under ``.reference/``, a work
tree under it, a link out to a clone, a linked ``.reference``, a member's
folder moved out) the inlink spelling answers ``status: "done"`` — at the
hub and in the single project alike, in every run measured (an earlier
recording said ``partial`` in the single project; the remeasure answers
``done`` there, exactly the hub's answer). The status is pinned below as
measured on this base, not as right. The smallest
change this reading proposes (for the orchestrating session to rule; no
product line moves in this round) is either that the flush resolve the root
once where ``-C`` is taken, or that ``_product_classes`` read the
configuration tolerantly (``path_class`` already accepts ``config=None``
and loads it itself); either would move exactly the five closing worlds'
inlink cells from exit 1 to the plain spelling's close, and no cell of the
plain path or of a link beside the project.

Turned by the pass co-final-product-276-r2 (ruling E2 on ORCH-1525, one
rule at the selection, no line of the classifier): the leftovers' selection
classes each candidate by its real place, so the closing worlds' inlink
cells close as the plain spelling does and the pinned raising function is
no longer reached — its test below keeps pinning the raise it still makes
for a project with no configuration.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import survey_plan_project as spp
from tests.unit.test_co_final_product_63_round import (
    _open_reference_world, _store_stage)

_ATTRIBUTE_ERROR_TEXT = "'Project' object has no attribute 'config'"
_FLUSH_FAILED_PREFIX = "flush failed unexpectedly: AttributeError("

SPELLINGS = ("plain", "link", "inlink")


def _open_spelled(tmp_path: Path, name: str, spelling: str) -> tuple:
    """One approved single-project reference world, its inside link made,
    and the root spelled the way ``spelling`` names: answers ``(spelled,
    run id, key)``. The world is fresh per spelling: the first checkpoint
    that closes a run ends it."""
    root, run_id, head, key = _open_reference_world(tmp_path / name,
                                                    "world", approved=True)
    _store_stage(root, run_id, head, "port-analysis", "port-analysis")
    _store_stage(root, run_id, head, "disposition", "disposition")
    if spelling == "plain":
        spelled = root
    else:
        (root / "inlink").symlink_to(".")
        if spelling == "link":
            spelled = tmp_path / name / "beside"
            spelled.symlink_to(root)
        else:
            spelled = root / "inlink"
    return spelled, run_id, key


@pytest.mark.parametrize("spelling", SPELLINGS)
def test_checkpoint_close_by_the_three_spellings(tmp_path: Path,
                                                 spelling: str) -> None:
    """Through the real commands, one world per spelling (ORCH-1278, as
    measured on da156b3c at a hub by the r5 play and here in a single
    project, remeasured in a single project on 2026-12-08; the inlink cell
    turned by co-final-product-276-r2, ruling E2 on ORCH-1525): every
    spelling closes the checkpoint (exit 0, ``ok: true``, an empty error,
    ``status: done``) — the plain path, a link beside the project and the
    link INSIDE the project alike, the inside link by the selection's
    real-place classification."""
    spelled, run_id, key = _open_spelled(tmp_path, f"inlink-{spelling}",
                                         spelling)
    code, out, err = spp.vsdd(spelled, "checkpoint", "ingest", "--run",
                              run_id, "--wait", "0", "--json", key=key,
                              tmp=tmp_path)
    try:
        closed = json.loads(out)
    except ValueError:
        closed = {}
    assert code == 0, (code, out, err)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed


def test_the_raising_function_and_the_plain_contrast(tmp_path: Path) -> None:
    """The mechanism, asked directly (ORCH-1278, as measured): with the
    project detected from the inside-link spelling, ``classes_of`` of the
    state file raises ``AttributeError("'Project' object has no attribute
    'config'")`` — the exception ``_product_classes`` raises and the
    flush's blanket handler wraps; with the project detected from the
    plain spelling the same question answers ``('control',)`` without
    touching the attribute.

    Where the classifier's own question ``vsdd.hooks.paths._folds`` answers
    yes at the root, the classifier respells every form on disk below the
    root, re-rooting it at its first ancestor that is the same file as the
    resolved root, which ``<root>/inlink`` is: the link-spelled form
    becomes the plain one and the same question answers ``('control',)``
    with no raise. ORCH-1628: on the one hosted macOS leg that ran this
    file (unit-4, Python 3.11) this test read ``DID NOT RAISE`` and the
    inlink close completed, the two answers of such a disk; what the
    question answers on macOS is read from those two, not measured. Both
    answers are asked here on every disk: the one the disk gives, and the
    respelled one with that question staged to answer yes."""
    import os

    from vsdd.hooks import paths as hook_paths
    from vsdd.hooks.paths import classes_of
    from vsdd.project import detect

    root, _run_id, _key = _open_spelled(tmp_path, "raise-plain", "plain")
    record = root / ".factory" / "cycles" / "_standing" / "units"
    record.mkdir(parents=True, exist_ok=True)
    state_file = record / "ingest.libfoo.json"
    state_file.write_text("{}\n", encoding="utf-8")

    plain_project = detect(root)
    assert plain_project is not None
    assert classes_of(str(state_file), plain_project, where=str(root)) == (
        "control",
    )

    link = root / "inlink"
    link.symlink_to(".")
    link_project = detect(link)
    assert link_project is not None
    spelled = str(link / ".factory" / "cycles" / "_standing" / "units"
                  / "ingest.libfoo.json")
    if hook_paths._folds(Path(os.path.realpath(root))):
        # the question answers yes here: the respelled form is the plain one
        assert classes_of(spelled, link_project, where=str(link)) == (
            "control",
        )
    else:
        with pytest.raises(AttributeError) as exc_info:
            classes_of(spelled, link_project, where=str(link))
        assert _ATTRIBUTE_ERROR_TEXT in str(exc_info.value)

    # the respelled answer, asked on every disk: the classifier's own
    # question staged to answer yes (what the hosted macOS leg's two
    # answers show; the question's own answer was not measured there)
    with pytest.MonkeyPatch.context() as staged:
        staged.setattr(hook_paths, "_folds", lambda _root: True)
        assert classes_of(spelled, link_project, where=str(link)) == (
            "control",
        )


def test_the_root_is_handed_on_unresolved(tmp_path: Path) -> None:
    """Where the spelling enters (ORCH-1278, as measured): the CLI's
    ``find_project_root`` answers the spelled path unchanged — no link is
    resolved — and ``Project.detect`` on such a root builds no ``config``
    attribute at all, which is the attribute the flush's classifier reads
    through the link-spelled branch."""
    from vsdd.project import detect, find_project_root

    root = spp.make(tmp_path / "handon")
    link = root / "inlink"
    link.symlink_to(".")
    assert find_project_root(link) == link
    project = detect(link)
    assert project is not None
    assert Path(project.root) == link
    assert not hasattr(project, "config")
