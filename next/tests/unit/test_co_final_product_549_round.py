"""The holding tests of the close-out round co-final-product-549: one test
per landed row of a table of breaks whose hold a later change of the
product or of the test's own world had left to no test.

The rows this round holds, each with its table:

* ``fwbp-c4-case`` of ``next/tests/hooks/fix_worktree_by_place_breaks.json``
  (the edit permit's ``.git`` part, case-folded);
* ``co-final-product-275-r2-name-arm-out`` of
  ``next/tests/unit/co_final_product_275_breaks.json`` (the holdout wall's
  name arm);
* ``walk-one-placed-directory`` of
  ``next/tests/unit/co_final_product_303_breaks.json`` (the write walk keeps
  every placed directory);
* ``orch-880-prefix-left-to-the-person`` of
  ``next/tests/unit/co_final_product_73_breaks.json`` (marked-line names from
  the scanner, never from a patch header);
* ``fixredbyremoval-no-color-dropped``,
  ``fixredbyremoval-no-ext-diff-dropped`` and
  ``fixredbyremoval-no-textconv-line-dropped`` of
  ``next/tests/unit/fix_red_by_removal_breaks.json`` (the red gate's
  per-file patch is taken hardened against the person's git settings).

Three rows of the red gate's reading of a removal —
``fixredbyremoval-run-boundary-both-sides``,
``fixredbyremoval-bare-blank-context-ignored`` and
``fixredbyremoval-context-line-new-count-not-stepped`` — are not built: the
orchestrating session's ruling of 2026-12-15 (USER row 285) stands, the gate's
one patch call fixes its context to none on its own argument list, and no
caller of the product reaches the arm the three rows break.

Every test here calls the product's own function with data, in this process:
a folder, a file or a link of the test's own making, a Write's context built
as the landed test builds it, a segment built by hand, a project laid by the
landed helpers of the test tree. No test here holds a text of a command: no
text is parsed by the shell reader, handed to a rule, to the hook runner or
to a shell, and no gate or dispatcher is started with a typed line."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from tests.hooks.test_fix_worktree_by_place import (
    _edit_context,
    _temporary_directory,
    worlds as landed_worlds,  # noqa: F401  (pytest serves it to the fixture below by name)
)
from tests.unit import flags_story_project as story_world
from tests.unit import gate_project
from tests.unit import test_co_final_product_73_round as flag_round
from tests.unit.test_fix_red_by_removal import _edit, _project
from vsdd.config import load
from vsdd.flags import story_checks as SCK
from vsdd.gates import delivered as delivered_mod
from vsdd.gates.gatelib import _red
from vsdd.gates.jobs import JobContext
from vsdd.hooks.shell import Segment
from vsdd.hooks.writes import _Walk
from vsdd.state import gitrun
from vsdd.state.artifacts import resolves_behind_holdout


@pytest.fixture()
def worlds(request):
    """The landed fixture of the hooks file, held in this module under its
    own name: the rows' tests take it as the landed tests take it."""
    return request.getfixturevalue("landed_worlds")


def test_fwbp_c4_case_a_capital_dot_git_part_is_no_edit_target(worlds):
    """Row ``fwbp-c4-case`` of next/tests/hooks/
    fix_worktree_by_place_breaks.json: the edit permit's ``.git`` part clause
    compares without regard to case, so the test-writer's Write of an entry
    named ``.GIT`` in a classed folder of its own story worktree
    (``tests/fc/.GIT``, the row's own cell) is refused at the core level,
    while the test-writer's ordinary test file beside it is permitted — the
    refusal is the clause's own."""
    from vsdd.rules.auto_allow import _CORE, _edit

    world = worlds["core"]
    capital = str(Path(world.wt1) / "tests" / "fc" / ".GIT")
    plain = str(Path(world.wt1) / "tests" / "fc" / "test_roomy.py")
    with _temporary_directory(world.tmp):
        refused = _edit(_edit_context(world, capital), _CORE)
        allowed = _edit(_edit_context(world, plain), _CORE)
    assert refused is False, refused
    assert allowed is True, allowed


def test_cp275_r2_name_arm_out_the_link_out_folds_by_its_name(tmp_path):
    """Row ``co-final-product-275-r2-name-arm-out`` of next/tests/unit/
    co_final_product_275_breaks.json: a project-relative path that lies
    behind the holdout wall by its name folds however a link swings it —
    :func:`resolves_behind_holdout` answers True for the holdout file that
    is a link out of the holdout. Beside it, a plain file outside the holdout
    is False and a path outside the holdout that is a link to a file inside
    it is True, so that neither answer is a constant. No real holdout is
    read or named: the folder is the test's own."""
    root = tmp_path / "projekt"
    holdout = root / ".factory" / "holdout"
    holdout.mkdir(parents=True)
    stored = holdout / "stored.md"
    stored.write_text("held by the wall\n", encoding="utf-8")
    outside = root / "loose.md"
    outside.write_text("free\n", encoding="utf-8")
    os.symlink(outside, holdout / "kept.md")  # inside the holdout, swinging out
    away = root / "away.md"
    os.symlink(stored, away)  # outside the holdout, pointing into it
    assert resolves_behind_holdout(root, ".factory/holdout/kept.md") is True
    assert resolves_behind_holdout(root, "loose.md") is False
    assert resolves_behind_holdout(root, "away.md") is True


def test_walk_one_placed_directory_both_folders_among_candidates(tmp_path):
    """Row ``walk-one-placed-directory`` of next/tests/unit/
    co_final_product_303_breaks.json: every folder the command has been
    placed in is kept, so that a later move is resolved at each — the first
    part of the third annotation's answer, the candidate placements, holds
    both placed folders in the order they were placed. The walk and the
    three segments are built by hand as data, with no text and no program:
    nothing is parsed here."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()

    def placed(where):
        return Segment(text="", joiner="", assignments=(), program="",
                       args=(), redirects=(), where=where, opaque=False)

    walk = _Walk()
    walk.annotate(placed(str(first)), {})
    walk.annotate(placed(str(second)), {})
    candidates, _links, _folders, _unread, _move = walk.annotate(placed(""), {})
    assert candidates == (str(first), str(second)), candidates


def test_orch_880_prefix_left_to_the_person_marked_line_survives(
        tmp_path, monkeypatch):
    """Row ``orch-880-prefix-left-to-the-person`` of next/tests/unit/
    co_final_product_73_breaks.json: the names of the files with added lines
    come from the scanner's own pass and never from a patch header — under
    the person's ``diff.noprefix`` the one marked line is still
    ``src/honest.py:3``. The person's setting stands where the product's git
    children read it, by way (F): the setting, as the text of a file, written
    into the test repository's own configuration file (the config file of the
    repository's common git folder) — every git child of the reading reads
    it, and no argument list that writes the program's configuration is
    formed here."""
    root, _run = story_world.make_project(tmp_path)
    tree = story_world.worktree_of(root)
    story_world.commit_story(root, {
        "src/honest.py": f"from flagwire import OVERRIDES\n\nexplained = OVERRIDES[checkout_v2]"
                         f"  # {SCK.MARKER} measured elsewhere\n",
    }, "an explained bypass, read under diff.noprefix")
    _person_setting_in_repo_config(tree, "diff", "noprefix", "true")
    base = flag_round._git(tree, "rev-parse", "HEAD~1")
    head = flag_round._git(tree, "rev-parse", "HEAD")
    answer = SCK.marked_lines(tree, base, head,
                              load(Path(root) / ".factory" / "factory.toml"))
    assert answer == ["src/honest.py:3"], answer


def test_fixredbyremoval_no_color_dropped_removal_named(tmp_path, monkeypatch):
    """Row ``fixredbyremoval-no-color-dropped`` of next/tests/unit/
    fix_red_by_removal_breaks.json: the per-file patch is asked with no
    colour, so the person's ``color.ui=always`` changes no reading and the
    failures name the removal in tally/stats.py. Way (S): the one call the
    row's line makes — the per-file patch's ``git_bytes`` call, its words
    beginning with diff and holding ``-U0`` — carries the person's pair in
    the call's own env, the door the runner keeps for a caller that names one
    on purpose; every other call goes through unchanged."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {}, "a line taken out")
    _carry_pair_to_the_patch_call(
        monkeypatch, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="color.ui",
        GIT_CONFIG_VALUE_0="always")
    _record, _metrics, failures = _direct_red(root, monkeypatch)
    assert any(one.startswith("red by removal: tally/stats.py")
               for one in failures), failures


def test_fixredbyremoval_no_ext_diff_dropped_removal_named(
        tmp_path, monkeypatch):
    """Row ``fixredbyremoval-no-ext-diff-dropped`` of next/tests/unit/
    fix_red_by_removal_breaks.json: the per-file patch is asked with no
    external diff program, so the person's ``diff.external`` — a program
    that prints nothing — answers in no reading and the failures name the
    removal in tally/stats.py. Way (S), as the colour row's: the person's
    pair rides the one ``git_bytes`` patch call's own env."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {}, "a line taken out")
    _carry_pair_to_the_patch_call(
        monkeypatch, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="diff.external",
        GIT_CONFIG_VALUE_0="true")
    _record, _metrics, failures = _direct_red(root, monkeypatch)
    assert any(one.startswith("red by removal: tally/stats.py")
               for one in failures), failures


def test_fixredbyremoval_no_textconv_dropped_removal_named(
        tmp_path, monkeypatch):
    """Row ``fixredbyremoval-no-textconv-line-dropped`` of next/tests/unit/
    fix_red_by_removal_breaks.json: the per-file patch is asked with no
    textconv, so a textconv on the source files converts nothing and the
    failures name the removal in tally/stats.py. Way (S), as the colour
    row's: the person's two pairs — the attributes file of the test's own
    making and the driver's textconv — ride the one ``git_bytes`` patch
    call's own env."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {}, "a line taken out")
    attributes = tmp_path / "attributes"
    attributes.write_text("*.py diff=hide\n", encoding="utf-8")
    _carry_pair_to_the_patch_call(
        monkeypatch, GIT_CONFIG_COUNT="2",
        GIT_CONFIG_KEY_0="core.attributesFile",
        GIT_CONFIG_VALUE_0=str(attributes),
        GIT_CONFIG_KEY_1="diff.hide.textconv", GIT_CONFIG_VALUE_1="true")
    _record, _metrics, failures = _direct_red(root, monkeypatch)
    assert any(one.startswith("red by removal: tally/stats.py")
               for one in failures), failures


def _carry_pair_to_the_patch_call(monkeypatch, **pairs):
    """Way (S), a stand-in in the test's own process: the runner's
    ``git_bytes`` reader wrapped so that the ONE call whose words begin with
    diff and hold ``-U0`` — the red gate's per-file patch — carries the
    person's setting in the call's own env, behind the runner's strip, and
    every other call goes through unchanged. The per-file patch is a
    ``git_bytes`` call, so the text reader needs no wrap."""
    original = gitrun.git_bytes

    def patched(cwd, *words, **kwargs):
        spoken = [str(one) for one in words]
        if spoken and spoken[0] == "diff" and "-U0" in spoken:
            kwargs["env"] = {**gitrun.LITERAL_PATHSPECS, **pairs}
        return original(cwd, *words, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", patched)


def _direct_red(root, monkeypatch):
    """The red gate's reading called in this process, as the landed tests of
    the unit call it: the story's first commit and the committed edit stand
    in the project, the job's context is built by hand, and
    ``gates/delivered.py::wrote`` is a recorder."""
    tree = gate_project.worktree_of(root)
    spec = {
        "worktree": str(tree),
        "base": gate_project._git(tree, "rev-parse", "HEAD~1").strip(),
        "head": gate_project._git(tree, "rev-parse", "HEAD").strip(),
        "config": load(Path(root) / ".factory" / "factory.toml"),
        "story": gate_project.STORY,
    }
    log = Path(root) / ".factory" / "local" / "tmp" / "direct.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(root=Path(root), key="direct", args={},
                     config=spec["config"], log=log,
                     deadline=time.monotonic() + 120.0, guard={})
    seen: list = []

    def recorder(written_root, written_tree, written_base, place, lines):
        seen.append((place, tuple(lines)))
        return ""

    monkeypatch.setattr(delivered_mod, "wrote", recorder)
    return _red(ctx, spec, "build/junit.xml", [])


def _person_setting_in_repo_config(tree, section, key, value):
    """Way (F), a file: the person's setting written, as the text of a file,
    into the test repository's own configuration file — the config file of
    the repository's common git folder, found through the worktree's git
    pointer and its commondir note — as a person's own file holds it. No
    configuration of the program is written by an argument list here."""
    pointer = Path(tree) / ".git"
    if pointer.is_file():
        gitdir = pointer.parent / pointer.read_text(
            encoding="utf-8").split("gitdir:", 1)[1].strip()
    else:
        gitdir = pointer
    common = gitdir
    note = gitdir / "commondir"
    if note.exists():
        common = (gitdir / note.read_text(encoding="utf-8").strip()).resolve()
    with open(common / "config", "a", encoding="utf-8") as handle:
        handle.write(f"[{section}]\n\t{key} = {value}\n")
