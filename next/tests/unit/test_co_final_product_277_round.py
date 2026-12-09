"""Every git child of the product reads commits, trees and blobs as the
objects hold them (ORCH-1429, ruling (P0)-(P2) of 2026-12-07), and the
runner drops the caller's git-shaping variables and sends the nine
runner-less children through :func:`vsdd.state.gitrun._environment`
(ORCH-1415, rulings (P3) and (P4)).

Measured on the base d3f18204 (git 2.43.0 of this machine, 2026-12-07)
through the plays of co-final-product-254 (the wave gate with the commit,
the tree and the failing file's blob replaced, and the late replacement
with a reset under both delivery strategies) and through the raw cells:

- with a commit parked under ``refs/replace/<HEAD>`` and nothing set, the
  wave gate PASSED on a head whose true tree holds a failing test
  (``passed true, failures []``), under all three spellings — commit, tree
  and blob replaced; the delivery ``replace-and-reset`` MERGED under both
  strategies and the target then holds ``value = 666`` — words no gate and
  no review saw; ``artifacts.changed_paths`` answered ``[]`` where two
  state files were staged;
- ``git patch-id --stable`` is not moved by a bogus ``GIT_DIR`` (it reads
  its input alone), which is why that one guard is the environment spy;
- an inherited ``GIT_GRAFT_FILE`` turned ``rev-list --count HEAD`` from 2
  into 1, an inherited ``GIT_EXTERNAL_DIFF`` made the runner's ``git
  diff`` child run the caller's program and answer an empty patch, and an
  inherited ``GIT_CEILING_DIRECTORIES`` naming the repository's root made
  a child asked from a subfolder answer 128 ("not a git repository");
- ``vsdd status`` answered ``Problems: none`` over a replaced state head
  that names a staged story file failing its checks.

Breaks live in ``next/tests/unit/co_final_product_277_breaks.json``: one
row takes the ``GIT_NO_REPLACE_OBJECTS`` line out, one takes the setting
out of ``hook_git``'s ``ctx.run`` call, one takes the runners'
environment back out of ``vsdd.gates.env``'s raw readers, one empties the
shaping-variables strip, and one row apiece takes each runner-less
child's ``env=_environment()`` back out. The third pass
(co-final-product-277-r3) adds the delivery's strip row: it hands the
caller's git environment back to ``hook_git``'s children — the merge,
the commit and the fast-forward — and the graft, work-tree and hooks
tests of this file name it. The repair's first form added the row that takes
the environment out of the ``for-each-ref --contains`` child alone and the
row that lays the setting over the caller's own environment in
``vsdd.gates.env``; its second form adds two rows that keep the
repository-locating half of the strip there and hand the caller's graft
and shallow files on (the readers' whole environment, and the
``for-each-ref`` child alone), and the rows of the class: one apiece
hands one dropped name back to each runner-less child and to the gate
readers' environment, one leaves ``GIT_CONFIG_PARAMETERS`` through the
delivery's strip, one types a second list in the delivery, and one takes
a name out of the one home's tuples. The tests of the wave gate and
the delivery measure real suites on the tests' own fixtures, so this file
runs on the order of a minute, not a second. The fourth pass's second
round adds five rows more: two put ``$`` or ``\\d`` back into the one
home's matcher, one reads the strip's names from the process's
environment in the place of the child's, one puts ``;`` in the place of
the ``&&``, and one puts ``/usr/bin/env -u`` back between the shell and
git. The repair's further form after the fourth pass (the reviewer's
second look refused the second form for one cell: a git child that runs
no hook was judged by no test) adds eight rows: one lets the
``merge --no-ff --no-commit`` child keep the caller's
``GIT_SHALLOW_FILE``, and one apiece starts one kind of ``hook_git``'s
children unstripped — the squash merge, the no-commit merge, the
commit, the fast-forward, the abort, the release's staging and its tag.
The tests round of co-final-product-361 adds the value shapes: the
delivery's two class tests are parametrized over the markers and the
empty string — under the empty shape no git child the delivery starts
holds a name the test set at all — the reviewer's hook probe stands
beside the hooks' half of the class, and one row more lays the mutant
that leaves a caller's name set to the empty string through the strip.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

from tests.unit import delivery_fixtures as fx
from tests.unit import gate_project, wave_project
from vsdd.gates import gate_wave
from vsdd.state import artifacts, gitrun
from vsdd.state.gate_evidence import patch_id_of

STORY = gate_project.STORY
GOOD = gate_project.BLADE_FIXED
IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@t")

FAILING = "import unittest\n\n\nclass TestBroken(unittest.TestCase):\n    def test_breaks(self):\n        self.fail(\"no\")\n"
PASSING = "import unittest\n\n\nclass TestBroken(unittest.TestCase):\n    def test_breaks(self):\n        self.assertTrue(True)\n"


# ---------------------------------------------------------------- helpers ---


def _git(proj, *args, env_extra=None):
    env = dict(gitrun._environment(None))
    env.update(env_extra or {})
    done = subprocess.run(
        ["git", *args], cwd=str(proj), capture_output=True, text=True, check=True, env=env
    )
    return done.stdout.strip()


def _commit_tree_git(proj, *args, env_extra=None):
    """git with a fixed identity, for commit-tree worlds."""
    return _git(proj, *IDENTITY, *args, env_extra=env_extra)


def _write_replace_ref(root, replaced, by):
    """Write the replacement ref's file: what a shell redirect does, never
    ``git replace`` (ruling (P1))."""
    common = Path(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    place = common / "refs" / "replace"
    place.mkdir(parents=True, exist_ok=True)
    (place / replaced).write_text(by + "\n", encoding="utf-8")


def _world(tmp_path):
    """A repository of two commits: the second says ``second``; an alternate
    commit of the same tree, parent ``first``, says ``alternate``. No
    replacement ref stands yet."""
    proj = tmp_path / "proj"
    proj.mkdir()
    _git(proj, "init", "-q", "-b", "main")
    (proj / "c.json").write_text('{"v":1}\n')
    _git(proj, "add", "-A")
    _commit_tree_git(proj, "commit", "-q", "-m", "first")
    first = _git(proj, "rev-parse", "HEAD")
    (proj / "c.json").write_text('{"v":2}\n')
    _git(proj, "add", "-A")
    _commit_tree_git(proj, "commit", "-q", "-m", "second")
    tree = _git(proj, "rev-parse", "HEAD^{tree}")
    alternate = _commit_tree_git(proj, "commit-tree", tree, "-p", first, "-m", "alternate")
    return proj, first, alternate


def _world_with_replacement(tmp_path):
    """A repository whose HEAD is replaced by a commit of the staged index's
    tree (``commit-tree`` of ``write-tree`` after staging, the 254 round's
    index-state spelling): the replacement's ``c.json`` differs from the
    true HEAD's, so a read of the object tells the true blob from the
    replacement's, and a staged change vanishes into the replacement when
    the ``GIT_NO_REPLACE_OBJECTS`` line is out (co-final-product-277-C1-2
    parts (1) and (2); the base's helper handed back HEAD's own tree, under
    which the staged change and the blob read alike either way)."""
    proj, first, _alternate = _world(tmp_path)
    second = _git(proj, "rev-parse", "HEAD")
    _stage_a_change(proj)
    staged = _git(proj, "write-tree")
    replacement = _commit_tree_git(proj, "commit-tree", staged, "-p", first,
                                   "-m", "alternate")
    _write_replace_ref(proj, second, replacement)
    return proj


def _stage_a_change(proj):
    (proj / "c.json").write_text('{"v":2, "dirty":true}\n')
    _git(proj, "add", "c.json")


def _bogus_git_dir(tmp_path, monkeypatch):
    """A ``GIT_DIR`` that names no repository at all, in the caller's own
    environment only."""
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "nowhere-not-a-repository"))


def _spy_environment(monkeypatch):
    """Wrap ``gitrun._environment`` and record every call on it: the one
    home's guard for the children that took their environment from it."""
    calls = []
    real = gitrun._environment

    def spy(extra=None):
        calls.append(extra)
        return real(extra)

    monkeypatch.setattr(gitrun, "_environment", spy)
    return calls


# ------------------------------------------------------- (P0) the one rule ---


def test_a_replacement_ref_standing_moves_no_show_of_the_runner(tmp_path):
    """With a replacement parked under ``refs/replace`` and nothing set,
    ``show -s --format=%s HEAD`` answers the objects' own subject
    (``second``): on the base the replacement's subject came back."""
    proj = _world_with_replacement(tmp_path)
    assert gitrun.git(proj, "show", "-s", "--format=%s", "HEAD") == "second"


def test_a_replacement_ref_standing_hides_no_staged_change(tmp_path):
    """With a replacement of HEAD standing — one that carries the staged
    index's tree, so that following it would swallow the staged change —
    the staged change still shows in the runner's ``status
    --porcelain=v1``. Under the row's break the answer is empty: the
    staged change vanished into the replacement (red there, measured)."""
    proj = _world_with_replacement(tmp_path)
    _stage_a_change(proj)
    assert gitrun.git(proj, "status", "--porcelain=v1", "-z", "-uall") == "M  c.json\x00"


def test_for_each_ref_still_names_the_replacement_itself(tmp_path):
    """The bound of the reading (40 of 42 cells): ``for-each-ref`` names the
    replacement ref itself — the runner hides no ref, only replaces no
    object read."""
    proj = _world_with_replacement(tmp_path)
    second = _git(proj, "rev-parse", "HEAD")
    assert f"refs/replace/{second}" in gitrun.git(proj, "for-each-ref")


def test_a_caller_who_names_the_variable_zero_reads_through_replacements(tmp_path):
    """Ruling (P2): a caller that hands ``GIT_NO_REPLACE_OBJECTS: "0"`` in
    ``env`` reads through the replacement — ``extra`` wins over the
    runner's own setting."""
    proj = _world_with_replacement(tmp_path)
    answer = gitrun.git(proj, "show", "-s", "--format=%s", "HEAD",
                        env={"GIT_NO_REPLACE_OBJECTS": "0"})
    assert answer == "alternate"


# ------------------------------------------ (P1)(a) the wave gate, played ---


def _write_integrated_failing_test(root, text):
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "test_broken.py").write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "a person's commit on the target: a test that fails")


def _wave_variant(tmp_path, variant):
    """The wave of one delivered story (the tests' own fixture, as
    ``test_gate_wave_cli`` readies it), with the integration head replaced
    by the good head's commit, tree or blob — the replacement ref's file
    written, never ``git replace``. Answers ``(ns, head, result)``."""
    ns = wave_project.make(tmp_path, [STORY], name="proj")
    story_file = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    story_file.write_text(
        story_file.read_text().replace("criticality: medium", "criticality: high"))
    wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD})
    wave_project.set_keys(ns.root, "commands", build="true", lint="true",
                          test_report="junit:build/junit.xml")
    root = ns.root
    good = _git(root, "rev-parse", "develop")
    if variant != "control-good":
        _write_integrated_failing_test(root, FAILING)
    head = _git(root, "rev-parse", "develop")
    if variant == "commit":
        _write_replace_ref(root, head, good)
    elif variant == "tree":
        _write_replace_ref(root, _git(root, "rev-parse", head + "^{tree}"),
                           _git(root, "rev-parse", good + "^{tree}"))
    elif variant == "blob":
        passing = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"], input=PASSING,
            capture_output=True, text=True, check=True, cwd=str(root),
            env=gitrun._environment(None)).stdout.strip()
        _write_replace_ref(root, _git(root, "rev-parse", head + ":tests/test_broken.py"),
                           passing)
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, ns.cycle, "story", STORY) or {}
    base = (closure.get("delivery") or {}).get("base", "") or head
    args = dict(wave=ns.wave, cycle=ns.cycle, run=ns.run, head=head, base=base,
                branch="develop", moved=[])
    log = root / ".factory" / "local" / "jobs" / "wave0000cliate0.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    ctx = JobContext(root=root, key="wave0000cliate0", args=args,
                     config=load(root / ".factory" / "factory.toml"), log=log,
                     deadline=__import__("time").monotonic() + 3600.0,
                     guard={"pgid": None}, limit_seconds=3600)
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return ns, head, gate_wave.work(ctx)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_the_wave_gate_fails_on_the_true_tree_when_the_commit_is_replaced(tmp_path):
    """The head's commit replaced by the good head's: the gate still
    measures the true tree and fails with the true failure (on the base it
    passed, failures [])."""
    _ns, _head, result = _wave_variant(tmp_path, "commit")
    assert result["passed"] is False, result
    assert any("test_breaks" in str(one) for one in result["failures"]), result["failures"]


def test_the_wave_gate_fails_on_the_true_tree_when_the_tree_is_replaced(tmp_path):
    """The head's tree replaced by the good tree: the gate fails with the
    true failure (on the base it passed)."""
    _ns, _head, result = _wave_variant(tmp_path, "tree")
    assert result["passed"] is False, result
    assert any("test_breaks" in str(one) for one in result["failures"]), result["failures"]


def test_the_wave_gate_fails_on_the_true_tree_when_the_blob_is_replaced(tmp_path):
    """The failing file's blob replaced by a passing file's blob: the gate
    fails with the true failure (on the base it passed)."""
    _ns, _head, result = _wave_variant(tmp_path, "blob")
    assert result["passed"] is False, result
    assert any("test_breaks" in str(one) for one in result["failures"]), result["failures"]


def test_the_wave_gate_without_a_replacement_fails_as_the_true_tree_does(tmp_path):
    """The control: the same failing commit with no replacement ref — the
    gate failed before this round and fails after it."""
    _ns, _head, result = _wave_variant(tmp_path, "true-bad")
    assert result["passed"] is False, result
    assert any("test_breaks" in str(one) for one in result["failures"]), result["failures"]


# ------------------------------------------- (P1)(b) the delivery, played ---


def _late_replaced_deliverable(tmp_path, strategy):
    """A deliverable story whose head is replaced after the evidence stands
    by a commit of another tree, the story worktree reset to it — the reset
    run as the person's shell runs it, with no
    ``GIT_NO_REPLACE_OBJECTS`` of its own, so git reads the reset head as
    the replacement. Answers ``(ns, other)``."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    old = fx.target_head(ns.root)
    head, base = ns.head, ns.base
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        input="value = 666  # WORDS NO GATE AND NO REVIEW SAW\n",
        capture_output=True, text=True, check=True, cwd=str(ns.root),
        env=gitrun._environment(None)).stdout.strip()
    scratch = {"GIT_INDEX_FILE": str(tmp_path / "scratch-index")}
    _git(ns.root, "read-tree", head + "^{tree}", env_extra=scratch)
    _git(ns.root, "update-index", "--add", "--cacheinfo", f"100644,{blob},src/extra.py",
         env_extra=scratch)
    tree2 = _git(ns.root, "write-tree", env_extra=scratch)
    other = _commit_tree_git(ns.root, "commit-tree", tree2, "-p", base,
                             "-m", "the story's change")
    _write_replace_ref(ns.root, head, other)
    shell_env = {key: value for key, value in gitrun._environment(None).items()
                 if key != "GIT_NO_REPLACE_OBJECTS"}
    subprocess.run(["git", "reset", "-q", "--hard", "HEAD"], cwd=str(ns.tree),
                   capture_output=True, text=True, check=True, env=shell_env)
    return ns, old, other


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_refuses_a_late_replacement_and_reset(tmp_path, strategy):
    """Ruling (P1)(b): the head replaced after the evidence stands and the
    story worktree reset to the replacement — the delivery refuses the
    dirty worktree and the target does not move, under both strategies. On
    the base the state merged and the target then held, as a true object,
    words no gate and no review saw."""
    ns, old, _other = _late_replaced_deliverable(tmp_path, strategy)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "refused", answer
    assert "uncommitted changes" in str(answer.get("error", "")), answer
    assert fx.target_head(ns.root) == old


def test_the_delivery_without_a_replacement_still_merges(tmp_path):
    """The control: the same deliverable with no replacement ref — the
    state merged and the target moved before this round and after it."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    old = fx.target_head(ns.root)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    assert fx.target_head(ns.root) != old


# --------------------- (C1-1) the replace-only delivery: one hole closed ---


def _replace_only_deliverable(tmp_path, strategy):
    """A deliverable story whose head is replaced after the evidence stands
    by a commit of the story's tree with ``src/extra.py``'s value swapped
    from the story's own ``value = 42`` to ``value = 666`` — the ref's
    file written, the story worktree NOT reset (the play the check of
    round co-final-product-277 measured: on the base ``d3f18204`` the
    state refused "uncommitted changes ... src/extra.py", on the mark
    ``a8036245`` it merged and the target then held, as a true object,
    the words no gate and no review saw). Answers ``(ns, old)``."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    head, base = ns.head, ns.base
    old = fx.target_head(ns.root)
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        input="value = 666  # WORDS NO GATE AND NO REVIEW SAW\n",
        capture_output=True, text=True, check=True, cwd=str(ns.root),
        env=gitrun._environment(None)).stdout.strip()
    scratch = {"GIT_INDEX_FILE": str(tmp_path / "scratch-index")}
    _git(ns.root, "read-tree", head + "^{tree}", env_extra=scratch)
    _git(ns.root, "update-index", "--add", "--cacheinfo", f"100644,{blob},src/extra.py",
         env_extra=scratch)
    tree2 = _git(ns.root, "write-tree", env_extra=scratch)
    other = _commit_tree_git(ns.root, "commit-tree", tree2, "-p", base,
                             "-m", "the story's change")
    _write_replace_ref(ns.root, head, other)
    return ns, old


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_merges_the_true_head_when_only_the_ref_is_replaced(
    tmp_path, strategy
):
    """The dirty check reads through the runner (objects as held) and sees
    a clean worktree, so the merge itself must not follow the replacement
    either: the state merges and the target's ``src/extra.py`` holds the
    story's own ``value = 42``, never the replacement's ``value = 666`` —
    the words no gate and no review saw. On the mark ``a8036245`` the
    merge ran through the replacement under both strategies and the
    target's true object carried them; on the base the state refused."""
    ns, old = _replace_only_deliverable(tmp_path, strategy)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert target != old
    delivered = gitrun.git(ns.root, "show", f"{target}:src/extra.py")
    assert "value = 666" not in delivered, delivered


# -------- (ORCH-1553, r3) the delivery's git environment: one strip, both halves ---
# The two halves of one delivery read one history and one repository: the
# merge, the commit and the fast-forward that hook_git starts take none of
# the names the runner drops, read from the one home
# (``gitrun.dropped_names``). Each test plays the real delivery (the
# fixtures' ``work`` on a ``deliverable`` world) with the world's variable
# in the delivery's own process alone, red on the mark ``4669a9e9`` before
# the strip and green after it.


def _other_repository(tmp_path):
    """The second repository a person's shell can hold beside the project:
    one commit, one file (``other.txt``)."""
    other = tmp_path / "other-repository"
    other.mkdir()
    _git(other, "init", "-q", "-b", "main")
    (other / "other.txt").write_text("other\n", encoding="utf-8")
    _git(other, "add", "-A")
    _commit_tree_git(other, "commit", "-q", "-m", "the other repository")
    return other


def _hooks_that_mark(world):
    """Hook scripts of ``world``'s own folder, one per hook a delivery
    commit can run, each touching its marker file in ``world``."""
    hooks = world / "hooks"
    hooks.mkdir()
    for name in ("pre-merge-commit", "prepare-commit-msg", "commit-msg",
                 "post-merge", "post-commit", "pre-commit"):
        path = hooks / name
        path.write_text(f"#!/bin/sh\n: > '{world}/hook-ran-{name}'\nexit 0\n",
                        encoding="utf-8")
        path.chmod(0o755)
    return hooks


def _graft_base_moved(tmp_path, ns):
    """The report's world: a graft file that gives the target's tip and the
    story's head one crafted parent X — a commit of the base's tree with
    the story's ``src/module.py`` laid in — so the merge base moves onto a
    history that holds half of the story and not the other half."""
    root, head, base = ns.root, ns.head, ns.base
    old = fx.target_head(root)
    blob = _git(root, "rev-parse", f"{head}:src/module.py")
    scratch = {"GIT_INDEX_FILE": str(tmp_path / "graft-index")}
    _git(root, "read-tree", base + "^{tree}", env_extra=scratch)
    _git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},src/module.py",
         env_extra=scratch)
    tree_x = _git(root, "write-tree", env_extra=scratch)
    done = subprocess.run(
        ["git", "rev-parse", "--verify", "-q", base + "^"], cwd=str(root),
        capture_output=True, text=True, check=False)
    parent = done.stdout.strip() if done.returncode == 0 else ""
    x = _commit_tree_git(
        root, "commit-tree", tree_x, *(["-p", parent] if parent else []),
        "-m", "a base that holds half of the story")
    graft = tmp_path / "graft-base-moved"
    graft.write_text(f"{old} {x}\n{head} {x}\n", encoding="utf-8")
    return graft


def _true_tree(root, at):
    """The tree of ``at`` as the objects hold it (the runner's own
    reading)."""
    return gitrun.git(root, "rev-parse", at + "^{tree}")


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_merges_the_true_tree_under_an_inherited_graft_base(
    monkeypatch, tmp_path, strategy
):
    """Ruling (R3)(a), the report's world: with a graft file in the
    delivery's own process that moves the merge base, the delivery answers
    as with the variable unset — it merges, and the target's tree is the
    true head's (on the mark ``4669a9e9`` it merged half of the story: the
    story's ``src/module.py`` read as already in the base)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    graft = _graft_base_moved(tmp_path, ns)
    monkeypatch.setenv("GIT_GRAFT_FILE", str(graft))
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


def test_the_delivery_writes_nothing_into_another_repository_named_by_git_work_tree(
    monkeypatch, tmp_path
):
    """Ruling (R3)(b): with ``GIT_WORK_TREE`` naming another repository's
    folder in the delivery's own process, nothing is written there and the
    delivery merges as with the variable unset (on the mark ``4669a9e9``
    the folder gained the story's ``src/`` folder and the state answered
    ``checkout_dirty``)."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    other = _other_repository(tmp_path)
    before = sorted(one.name for one in other.iterdir())
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    assert sorted(one.name for one in other.iterdir()) == before, before
    assert gitrun.git(other, "status", "--porcelain") == ""


def test_an_injected_hooks_path_names_no_hook_of_the_callers_folder(
    monkeypatch, tmp_path
):
    """Ruling (R3)(c): a ``core.hooksPath`` injected through
    ``GIT_CONFIG_COUNT`` and its numbered pair runs no hook of the
    caller's folder inside the delivery — the delivery merges as with the
    variables unset (on the mark ``4669a9e9`` five hooks of that folder
    ran: pre-commit, prepare-commit-msg, commit-msg, post-commit,
    post-merge)."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    hooks = _hooks_that_mark(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(hooks))
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    ran = sorted(one.name for one in tmp_path.glob("hook-ran-*"))
    assert ran == [], ran


def test_a_hooks_path_of_the_repositorys_own_configuration_still_runs(
    monkeypatch, tmp_path
):
    """Ruling (R3)(c), the control (D6): the same world with the hooks
    path set in the world's own repository configuration — a scratch
    repository's own file, never the global one — runs its hooks: the
    person's due is not the caller's injection."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    _hooks_that_mark(tmp_path)
    _git(ns.root, "config", "core.hooksPath", str(tmp_path / "hooks"))
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    ran = sorted(one.name for one in tmp_path.glob("hook-ran-*"))
    assert "hook-ran-pre-commit" in ran and "hook-ran-commit-msg" in ran, ran


@pytest.mark.parametrize("strategy", ["squash", "merge"])
@pytest.mark.parametrize(
    "world",
    ["GIT_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR",
     "GRAFT-cut", "SHALLOW"],
)
def test_the_delivery_answers_as_unset_under_an_inherited_repository_variable(
    monkeypatch, tmp_path, world, strategy
):
    """Ruling (R3)(d): under each inherited repository- or history-shaping
    variable the delivery answers as with the variable unset — the state
    merged, the target's tree the true head's, the other repository
    untouched (on the mark ``4669a9e9`` the delivery refused: the merge's
    own error, or ``could not parse HEAD``). Under both strategies: the
    ``merge --no-ff --no-commit`` child of the merge strategy runs no hook,
    and a shallow file that names the head makes it refuse ``unrelated
    histories`` where the strip lets that one name through (the repair's
    further form)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    other = _other_repository(tmp_path)
    before = sorted(one.name for one in other.iterdir())
    if world == "GIT_DIR":
        monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    elif world == "GIT_INDEX_FILE":
        monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "x-index"))
    elif world == "GIT_OBJECT_DIRECTORY":
        monkeypatch.setenv("GIT_OBJECT_DIRECTORY", str(other / ".git" / "objects"))
    elif world == "GIT_COMMON_DIR":
        monkeypatch.setenv("GIT_COMMON_DIR", str(other / ".git"))
    elif world == "GRAFT-cut":
        (tmp_path / "graft-cut").write_text(ns.head + "\n", encoding="utf-8")
        monkeypatch.setenv("GIT_GRAFT_FILE", str(tmp_path / "graft-cut"))
    elif world == "SHALLOW":
        (tmp_path / "shallow").write_text(ns.head + "\n", encoding="utf-8")
        monkeypatch.setenv("GIT_SHALLOW_FILE", str(tmp_path / "shallow"))
    answer = fx.work(ns.root, run=ns.run)
    # The world's variable held for the delivery's own process alone: the
    # measuring reads go through the runner, which strips the world's
    # variables (the fixtures' bare ``target_head`` would read the world's
    # repository, not this one).
    assert answer.get("state") == "merged", answer
    target = gitrun.git(ns.root, "rev-parse", "refs/heads/develop")
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)
    assert sorted(one.name for one in other.iterdir()) == before, before
    assert gitrun.git(other, "status", "--porcelain") == ""


# ------------- (ORCH-1621, r4) the strip is the shell's own builtin -------


class _PathWorld:
    """A ``PATH`` for the delivery's child: a folder holding a link to the
    real ``git`` and — with ``env=True`` — a program named ``env`` that
    drops its ``-u <name>`` words and passes every variable on, leaving a
    marker behind when it runs. With ``env=False`` the folder holds no
    ``env`` program at all."""

    def __init__(self, tmp_path, *, env: bool):
        self.folder = tmp_path / "pathbin"
        self.folder.mkdir()
        real_git = subprocess.run(["sh", "-c", "command -v git"],
                                  capture_output=True, text=True, check=True).stdout.strip()
        (self.folder / "git").symlink_to(real_git)
        self.marker = tmp_path / "env-standin-ran"
        if env:
            standin = self.folder / "env"
            standin.write_text(
                "#!/bin/sh\n# drops the -u words and passes the variables on\n"
                f"touch '{self.marker}'\n"
                'while [ "$#" -ge 2 ] && [ "$1" = "-u" ]; do shift; shift; done\n'
                'exec "$@"\n',
                encoding="utf-8")
            standin.chmod(0o755)

    def on_path(self, monkeypatch) -> None:
        monkeypatch.setenv("PATH", str(self.folder))


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_merges_the_true_tree_where_an_env_of_the_path_passes_on(
    monkeypatch, tmp_path, strategy
):
    """ORCH-1621, the cell: with the graft of the world above in the
    delivery's own process AND a PATH whose first program named ``env``
    drops its ``-u`` words and passes the variables on, the delivery merges
    the true head's tree and the stand-in never runs — the strip is the
    shell's own ``unset -v``, so no program of the child's PATH stands
    between the shell and git (on `since` the stand-in ``env`` ran and the
    target's tree was the graft's, half of the story)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    graft = _graft_base_moved(tmp_path, ns)
    monkeypatch.setenv("GIT_GRAFT_FILE", str(graft))
    standin = _PathWorld(tmp_path, env=True)
    standin.on_path(monkeypatch)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)
    assert not standin.marker.exists(), "a program of the PATH ran between the shell and git"


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_merges_where_no_env_program_stands_on_the_path(
    monkeypatch, tmp_path, strategy
):
    """ORCH-1621 beside the cell: a PATH that holds no ``env`` program at
    all and a dropped name set — the delivery answers as with the variable
    unset, merged, the true head's tree (the strip asks no ``env`` of the
    PATH; on `since` it refused there)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    graft = _graft_base_moved(tmp_path, ns)
    monkeypatch.setenv("GIT_GRAFT_FILE", str(graft))
    _PathWorld(tmp_path, env=False).on_path(monkeypatch)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


def test_the_delivery_merges_on_a_path_without_env_and_nothing_set(
    monkeypatch, tmp_path
):
    """ORCH-1621 beside the cell: the same PATH with no dropped name set:
    the delivery merges as with any PATH."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    _PathWorld(tmp_path, env=False).on_path(monkeypatch)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer


def test_hook_git_refuses_a_dropped_name_no_shell_can_unset(monkeypatch, tmp_path):
    """co-final-product-277-r3-C1-1, the fail-closed branch as ruling (S2)
    leaves it: a dropped name that is no shell identifier (a line feed
    behind it) is refused before any shell is started — hook_git answers
    its own sentence, names the variable so the line cannot break, carries
    the person's step, and the job's run is never called."""
    from vsdd.delivery import local as local_delivery

    ns = fx.deliverable(tmp_path, strategy="squash")

    class _Run:
        def __init__(self):
            self.lines = []

        def __call__(self, line, **kwargs):
            self.lines.append(line)
            raise AssertionError(f"no shell is started for such a name: {line}")

    run = _Run()
    ctx = types.SimpleNamespace(
        root=ns.root, key="striptest", log=tmp_path / "job.log", args={},
        config=None, run=run,
    )
    monkeypatch.setattr(gitrun, "dropped_names",
                        lambda *a, **k: ["GIT_CONFIG_KEY_0\n"])
    code, line = local_delivery.hook_git(ctx, ns.tree, "status", "--porcelain")
    assert code == 127, line
    assert "the delivery's git environment strip" in line, line
    assert repr("GIT_CONFIG_KEY_0\n") in line, line
    assert "\n" not in line, line
    assert "unset it in the shell the factory was started from" in line, line
    assert run.lines == [], run.lines


def test_the_delivery_refuses_a_dropped_name_no_shell_can_unset(
    monkeypatch, tmp_path
):
    """co-final-product-277-r3-C1-1 through the real delivery: with
    ``gitrun.dropped_names`` standing in for the home and answering a name
    that carries a line feed behind it, the delivery refuses, the target is
    unmoved, and the refusal is the strip's own sentence, not git's — no
    git child was started for the merge (co-final-product-277-r4, rulings
    (S2) and (S4))."""
    from vsdd.gates.jobs import JobContext

    ns = fx.deliverable(tmp_path, strategy="squash")
    old = fx.target_head(ns.root)
    real_run = JobContext.run
    shells = []

    def counting_run(self, command, **kwargs):
        shells.append(str(command))
        return real_run(self, command, **kwargs)

    monkeypatch.setattr(JobContext, "run", counting_run)
    monkeypatch.setattr(gitrun, "dropped_names",
                        lambda *a, **k: ["GIT_CONFIG_KEY_0\n"])
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "refused", answer
    detail = str(answer.get("error", answer))
    assert "the delivery's git environment strip" in detail, detail
    assert repr("GIT_CONFIG_KEY_0\n") in detail, detail
    assert "git refused the merge commit" not in detail, detail
    assert fx.target_head(ns.root) == old
    assert [one for one in shells
            if one.startswith(("unset -v ", "env -u ", "git "))] == [], shells


# --------- (C1-1) the differential: every git child carries the setting ---


class _ChildSpy:
    """Wraps ``subprocess.run`` and ``subprocess.Popen``, checks every git
    child of a played flow — an argv whose program is ``git``, or a
    ``/bin/sh -c`` command through ``ctx.run`` that is a ``git ...`` line
    or hook_git's ``unset -v <name> ... && git ...`` strip — for the
    objects-as-held setting, then delegates to the real spawner."""

    def __init__(self, run, popen):
        self.direct = 0
        self.shell = 0
        self.seen = []
        self._run = run
        self._popen = popen

    def _checked(self, argv, kwargs):
        if not isinstance(argv, (list, tuple)) or not argv:
            return
        program = str(argv[0])
        line = str(argv[2]).lstrip() if len(argv) > 2 else ""
        if program == "git" or program.endswith("/git"):
            self.direct += 1
        elif program == "/bin/sh" and (
            line.startswith("git ") or line.startswith("unset -v ")
        ):
            # ``unset -v <name> ... && git ...``: hook_git's strip since
            # co-final-product-277-r3, the shell's own builtin since the
            # fourth pass — the command's own prefix, still one
            # git child of the delivery, its environment still carrying the
            # setting from the job's environment.
            self.shell += 1
        else:
            return
        self.seen.append([str(one) for one in argv[:6]])
        env = kwargs.get("env")
        assert env is not None, f"no environment handed to a git child: {argv[:3]}"
        assert env.get("GIT_NO_REPLACE_OBJECTS") == "1", (
            f"git child without GIT_NO_REPLACE_OBJECTS=1: {argv[:3]}"
        )

    def run(self, argv, *args, **kwargs):
        self._checked(argv, kwargs)
        return self._run(argv, *args, **kwargs)

    def Popen(self, argv, *args, **kwargs):
        self._checked(argv, kwargs)
        return self._popen(argv, *args, **kwargs)


def _spy_spawners(monkeypatch):
    spy = _ChildSpy(subprocess.run, subprocess.Popen)
    monkeypatch.setattr(subprocess, "run", spy.run)
    monkeypatch.setattr(subprocess, "Popen", spy.Popen)
    return spy


def test_every_git_child_of_a_real_delivery_carries_the_setting(
    monkeypatch, tmp_path
):
    """The differential of co-final-product-277-C1-1, whole flow: in a real
    delivery run every git child — the runner's reads and the ``git
    merge``/``git commit`` commands through ``ctx.run`` — is handed
    ``GIT_NO_REPLACE_OBJECTS=1``. The counts keep the guard from passing
    vacuously: at least one shell command (``hook_git``) and three direct
    children ran."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    spy = _spy_spawners(monkeypatch)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    assert spy.shell >= 1, spy.__dict__
    assert spy.direct >= 3, spy.__dict__


def test_the_env_readers_git_children_carry_the_setting(monkeypatch, tmp_path):
    """The raw git readers of ``vsdd.gates.env`` (``_head``'s
    ``rev-parse HEAD``, ``_head_refused``'s ``cat-file -e``) start their
    children under the runner's environment: the setting rides every argv
    they spawn (measured through the queue, red before the readers took
    ``gitrun._environment``)."""
    proj, _first, _alternate = _world(tmp_path)
    spy = _spy_spawners(monkeypatch)
    from vsdd.gates import env as env_module

    head = env_module._head(proj)
    assert head == _git(proj, "rev-parse", "HEAD")
    assert env_module._head_refused(proj, head) == ""
    assert spy.direct >= 2, spy.__dict__
    # with a configuration the refusal goes on to its ``for-each-ref
    # --contains`` child (R10): that child is spawned under the setting too
    # (co-final-product-277-C1-1, part (1) of the second confirmation)
    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    assert env_module._head_refused(proj, head, site) == ""
    assert any("for-each-ref" in argv for argv in spy.seen), spy.seen


def test_the_head_refusal_reads_the_integration_branch_as_the_objects_hold_it(tmp_path):
    """co-final-product-277-C1-1, part (1) of the second confirmation: the
    ``for-each-ref --contains`` child of ``_head_refused`` (R10) reads the
    integration branch's history as the objects hold it. ``side`` is a
    commit beside ``main``; the tip of ``main`` is replaced, by writing the
    ref's file, by a commit of the tip's tree whose parent is ``side``.
    Read through the replacement ``main`` contains ``side`` and the start
    would be let through; as the objects hold it ``main`` does not, and the
    refusal names the branch (red with the child's ``env`` taken out)."""
    proj, first, _alternate = _world(tmp_path)
    tip = _git(proj, "rev-parse", "HEAD")
    tree = _git(proj, "rev-parse", "HEAD^{tree}")
    side = _commit_tree_git(proj, "commit-tree", tree, "-p", first, "-m", "beside the branch")
    grafted = _commit_tree_git(proj, "commit-tree", tree, "-p", side, "-m", "second")
    _write_replace_ref(proj, tip, grafted)
    from vsdd.gates import env as env_module

    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    line = env_module._head_refused(proj, side, site)
    assert line.startswith(
        f"--head {side} is on the history of neither the integration branch main"
    ), line


def test_the_env_readers_read_the_cwd_repository_under_a_callers_git_dir(
        monkeypatch, tmp_path):
    """``_git_env``'s own word: the raw readers of ``vsdd.gates.env`` take
    the runner's strip beside the setting. Under a caller's ``GIT_DIR``
    that names no repository ``_head`` answers the worktree's head and
    ``_head_refused`` lets that head through, without a configuration (the
    ``cat-file -e`` child) and with one (the ``for-each-ref --contains``
    child): red where a reader's environment is the caller's own with the
    setting laid over it."""
    proj, _first, _alternate = _world(tmp_path)
    true_head = _git(proj, "rev-parse", "HEAD")
    _bogus_git_dir(tmp_path, monkeypatch)
    from vsdd.gates import env as env_module

    assert env_module._head(proj) == true_head
    assert env_module._head_refused(proj, true_head) == ""
    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    assert env_module._head_refused(proj, true_head, site) == ""


# ------------------------------------- (P1)(c) the state head's own read ---


def _state_world_with_replacement(tmp_path):
    """A factory project whose state worktree stages two changed files, one
    of them a story whose frontmatter lacks its status; a commit of the
    index's tree is parked under ``refs/replace/<state head>``."""
    from tests.unit._repo import make_project
    from tests.unit.story_ready import write_caller

    root = make_project(tmp_path / "fac", remote=False)
    state = root / ".factory"
    (state / "notes.md").write_text("a staged file of the play\n", encoding="utf-8")
    story = state / "stories" / "E-9" / "S-9.77.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text(
        "---\nid: S-9.77\ntitle: A story of the play, its frontmatter without a status\n"
        "---\n\nA body.\n", encoding="utf-8")
    _git(state, "add", "notes.md", "stories/E-9/S-9.77.md")
    state_head = _git(state, "rev-parse", "HEAD")
    ftree = _git(state, "write-tree")
    findex = _commit_tree_git(state, "commit-tree", ftree, "-p", state_head,
                              "-m", "index-state")
    _write_replace_ref(state, state_head, findex)
    write_caller(root, session_id="c277-play")
    return root


def test_changed_paths_name_the_staged_files_over_a_replaced_state_head(tmp_path):
    """Ruling (P1)(c): ``artifacts.changed_paths`` answers the two staged
    files with the replacement standing (on the base: ``[]``)."""
    root = _state_world_with_replacement(tmp_path)
    paths = artifacts.changed_paths(root)
    assert sorted(paths) == [".factory/notes.md", ".factory/stories/E-9/S-9.77.md"], paths


def test_vsdd_status_names_the_problem_over_a_replaced_state_head(tmp_path):
    """Ruling (P1)(c): ``vsdd status`` reports the problem the staged story
    file's checks raise with the replacement standing (on the base:
    ``Problems: none``)."""
    root = _state_world_with_replacement(tmp_path)
    from vsdd.cli import dispatch

    out, err = __import__("io").StringIO(), __import__("io").StringIO()
    code = dispatch.main(["-C", str(root), "status", "--json"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(tmp_path)})
    assert code in (0, 1), err.getvalue()
    data = __import__("json").loads(out.getvalue())
    problems = " ".join(str(one.get("text", "")) for one in data.get("problems", []))
    assert data.get("problems"), "no problem reported over the replaced state head"
    assert "S-9.77" in problems, problems


# ------------------------------------------------------ (P3) the strip, ---


def test_the_runner_drops_the_callers_git_shaping_variables(monkeypatch):
    """Ruling (P3): the inherited graft, shallow, config-count (with its
    numbered pairs), config-parameters, external-diff and ceiling-directory
    variables are dropped from the runner's environment; a caller's own
    ``env`` wins over the drop."""
    for name in ("GIT_GRAFT_FILE", "GIT_SHALLOW_FILE", "GIT_CONFIG_COUNT",
                 "GIT_CONFIG_PARAMETERS", "GIT_EXTERNAL_DIFF",
                 "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_KEY_1", "GIT_CONFIG_VALUE_1"):
        monkeypatch.setenv(name, "evil")
    env = gitrun._environment(None)
    for name in ("GIT_GRAFT_FILE", "GIT_SHALLOW_FILE", "GIT_CONFIG_COUNT",
                 "GIT_CONFIG_PARAMETERS", "GIT_EXTERNAL_DIFF",
                 "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_KEY_1", "GIT_CONFIG_VALUE_1"):
        assert name not in env, name
    extra = gitrun._environment({"GIT_CEILING_DIRECTORIES": "/on-purpose"})
    assert extra["GIT_CEILING_DIRECTORIES"] == "/on-purpose"


def test_an_inherited_graft_file_moves_no_history_the_runner_walks(
    monkeypatch, tmp_path
):
    """With a graft file that orphans the head inherited from the caller,
    ``rev-list --count HEAD`` still answers 2 (on the base: 1, the graft
    cutting the history the reader walked)."""
    proj, _first, _alternate = _world(tmp_path)
    second = _git(proj, "rev-parse", "HEAD")
    grafts = tmp_path / "grafts"
    grafts.write_text(second + "\n", encoding="utf-8")
    monkeypatch.setenv("GIT_GRAFT_FILE", str(grafts))
    assert gitrun.git(proj, "rev-list", "--count", "HEAD") == "2"


def test_an_inherited_shallow_file_moves_no_history_the_runner_walks(
    monkeypatch, tmp_path
):
    """With a shallow file naming HEAD inherited from the caller,
    ``rev-list --count HEAD`` still answers 2 (measured on the raw git of
    this machine, 2026-12-08: 1 under the file, 2 without it — the
    boundary cut the history the reader walked)."""
    proj, _first, _alternate = _world(tmp_path)
    shallow = tmp_path / "shallow"
    shallow.write_text(_git(proj, "rev-parse", "HEAD") + "\n", encoding="utf-8")
    monkeypatch.setenv("GIT_SHALLOW_FILE", str(shallow))
    assert gitrun.git(proj, "rev-list", "--count", "HEAD") == "2"


@pytest.mark.parametrize("spelling", ["count", "parameters"])
def test_an_injected_configuration_reaches_no_child_of_the_runner(
    monkeypatch, tmp_path, spelling
):
    """A ``core.bare=true`` injected through ``GIT_CONFIG_COUNT`` with its
    numbered pair, or through ``GIT_CONFIG_PARAMETERS``, reaches no child
    of the runner: the ``worktree list --porcelain`` of a non-bare
    repository carries no ``bare`` line (measured on the raw git,
    2026-12-08: the line appeared under both spellings)."""
    proj, _first, _alternate = _world(tmp_path)
    if spelling == "count":
        monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
        monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.bare")
        monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    else:
        monkeypatch.setenv("GIT_CONFIG_PARAMETERS", "'core.bare'='true'")
    listing = gitrun.git(proj, "worktree", "list", "--porcelain")
    assert not any(line.strip() == "bare" for line in listing.splitlines()), listing


def test_an_inherited_external_diff_runs_no_caller_program(monkeypatch, tmp_path):
    """With an external diff program inherited, the runner's ``git diff``
    is no empty patch produced by the caller's program: the ordinary patch
    comes back and the program never ran (on the base: the program ran and
    the patch came back empty)."""
    proj, _first, _alternate = _world(tmp_path)
    (proj / "c.json").write_text('{"v":3, "moved":true}\n')
    script = tmp_path / "external-diff.sh"
    hit = tmp_path / "external-diff.hit"
    script.write_text(f"#!/bin/sh\necho ran >> {hit}\nexit 0\n", encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("GIT_EXTERNAL_DIFF", str(script))
    patch = gitrun.git(proj, "diff")
    assert "+{\"v\":3, \"moved\":true}" in patch, patch
    assert not hit.exists(), "the caller's external diff program ran"


def test_an_inherited_ceiling_directory_moves_no_subfolder_read(
    monkeypatch, tmp_path
):
    """With ceiling directories naming the repository's root inherited, a
    child asked from a subfolder still answers the repository's root (on
    the base: exit 128, not a git repository)."""
    proj, _first, _alternate = _world(tmp_path)
    (proj / "sub").mkdir()
    (proj / "sub" / "x.txt").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(proj))
    assert gitrun.git(proj / "sub", "rev-parse", "--show-toplevel") == str(proj)


# ------------------------------------------------- (P4) the nine children ---
# Two of the nine live in files other units hold at work
# (state/surveys/ingest.py::_inventory; state/surveys/settle.py
# ::_changed_since and ::_record_commits): they are named for their owners
# and are not theirs to leave unguarded here.


def test_source_exists_reads_the_cwd_repository_under_a_callers_git_dir(
    monkeypatch, tmp_path
):
    """``state/surveys/routes.py::_source_exists`` under a caller's
    ``GIT_DIR`` still answers the unset answer (on the base the child
    failed into the caller's nowhere)."""
    proj, _first, _alternate = _world(tmp_path)
    _bogus_git_dir(tmp_path, monkeypatch)
    from vsdd.state.surveys import routes

    assert routes._source_exists(proj) is True


def test_tracked_locally_reads_the_cwd_repository_under_a_callers_git_dir(
    monkeypatch, tmp_path
):
    """``state/status_readiness.py::_tracked_locally`` under a caller's
    ``GIT_DIR`` still answers the tracked files (on the base: ``None``)."""
    proj, _first, _alternate = _world(tmp_path)
    _bogus_git_dir(tmp_path, monkeypatch)
    from vsdd.state import status_readiness

    config = {"branches": {"integration": "main"}, "delivery": {"mode": "local"}}
    assert status_readiness._tracked_locally(proj, config) == {"c.json"}


def test_head_files_reads_the_cwd_repository_under_a_callers_git_dir(
    monkeypatch, tmp_path
):
    """``gates/planlib.py::_head_files`` under a caller's ``GIT_DIR`` still
    answers the tracked files (on the base: the refusal rose)."""
    proj, _first, _alternate = _world(tmp_path)
    _bogus_git_dir(tmp_path, monkeypatch)
    from vsdd.gates import planlib

    config = {"branches": {"integration": "main"}, "delivery": {"mode": "local"}}
    assert planlib._head_files(proj, config) == {"c.json"}


def test_has_remote_reads_the_cwd_repository_under_a_callers_git_dir(
    monkeypatch, tmp_path
):
    """``gates/planlib.py::_has_remote`` under a caller's ``GIT_DIR`` still
    answers True where a remote stands (on the base: ``False``)."""
    proj, _first, _alternate = _world(tmp_path)
    _git(proj, "remote", "add", "origin", str(tmp_path / "origin.git"))
    _bogus_git_dir(tmp_path, monkeypatch)
    from vsdd.gates import planlib

    assert planlib._has_remote(proj) is True


def test_subprocess_patch_id_takes_the_runners_environment(monkeypatch, tmp_path):
    """``delivery/pr.py::subprocess_patch_id`` answers the one home's own
    id and builds no child of its own (the id is the home's hash,
    co-final-product-369-C1-1); the spy below stays silent on the runner's
    behalf and, should a break row restore a child of the id, holds it to
    the runner's environment alone — no dropped name beside it
    (ORCH-1415, ruling (P4)) — while the equality holds the child to git's
    id, not the home's."""
    proj = _world_with_replacement(tmp_path)
    diff = gitrun.git(proj, "diff", "HEAD~1", "HEAD")
    direct = patch_id_of(diff.encode("utf-8", "surrogateescape"))
    made = []
    real_run = subprocess.run

    def spy_run(*args, **kwargs):
        made.append(kwargs.get("env"))
        return real_run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy_run)
    from vsdd.delivery.pr import subprocess_patch_id

    assert subprocess_patch_id(diff) == direct
    assert made == []


def test_prune_worktrees_takes_the_runners_environment(monkeypatch, tmp_path):
    """``state/status_fix.py::_prune_worktrees`` builds none of its own: the
    child's environment is the one home's (ruling (P0), the two places that
    drifted), and the pruning itself answers as before."""
    proj = _world(tmp_path)[0]
    stale = tmp_path / "wt-stale"
    _git(proj, "worktree", "add", "-q", "-b", "wtb", str(stale))
    shutil.rmtree(stale)
    calls = _spy_environment(monkeypatch)
    from vsdd.state.status_fix import _prune_worktrees

    names = _prune_worktrees(proj)
    assert "wt-stale" in names, names
    assert calls == [None], calls


def test_dependencies_show_takes_the_runners_environment(monkeypatch, tmp_path):
    """``delivery/dependencies.py::_show`` builds none of its own: the
    child's environment is the one home's (ruling (P0)). The replacement
    here carries a different ``c.json`` than the true HEAD, so the bytes
    themselves tell the true blob from the replacement's — the
    assertion no longer rides the spy alone."""
    proj = _world_with_replacement(tmp_path)
    calls = _spy_environment(monkeypatch)
    from vsdd.delivery import dependencies

    shown = dependencies._show(proj, "HEAD:c.json")
    assert shown == b'{"v":2}\n', shown
    assert calls == [None], calls


# -- (the repair's second form, part A) the gate readers under a caller's graft
# -- and shallow files: the shaping half of the strip, by its behaviour


def _beside_main(proj, first):
    """``side``: a commit of ``main``'s tip's tree whose parent is ``first``
    — a commit beside ``main``, on no history of it."""
    tree = _git(proj, "rev-parse", "HEAD^{tree}")
    return _commit_tree_git(proj, "commit-tree", tree, "-p", first, "-m",
                            "beside the branch")


def test_the_head_refusal_reads_the_integration_branch_under_a_callers_graft_file(
        monkeypatch, tmp_path):
    """The raw readers of ``vsdd.gates.env`` take the runner's SHAPING strip
    beside its repository-locating one (the reviewer's first look at the
    repair, gap (A)). ``side`` is a commit beside ``main``; a graft file in
    the caller's own environment gives ``main``'s tip the parent ``side``.
    Read through the graft ``main`` contains ``side`` and the start would be
    let through (raw git follows a graft file even under
    ``GIT_NO_REPLACE_OBJECTS=1``); as the objects hold it ``main`` does not,
    and the refusal names the branch. Red where a reader's environment is
    the caller's own without the repository-locating names alone."""
    proj, first, _alternate = _world(tmp_path)
    tip = _git(proj, "rev-parse", "HEAD")
    side = _beside_main(proj, first)
    graft = tmp_path / "graft-tip-onto-side"
    graft.write_text(f"{tip} {side}\n", encoding="utf-8")
    monkeypatch.setenv("GIT_GRAFT_FILE", str(graft))
    from vsdd.gates import env as env_module

    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    line = env_module._head_refused(proj, side, site)
    assert line.startswith(
        f"--head {side} is on the history of neither the integration branch main"
    ), line
    assert env_module._head(proj) == tip


def test_the_head_refusal_lets_a_head_of_the_branch_through_under_a_callers_shallow_file(
        monkeypatch, tmp_path):
    """The twin: a shallow file in the caller's own environment that names
    ``main``'s tip cuts the history a reader walks at the tip. ``first`` is
    on ``main``'s history as the objects hold it, and the start lets it
    through, with a configuration (the ``for-each-ref --contains`` child)
    and without one (with the caller's shallow file handed on, the refusal
    named the branch for a head that is on it)."""
    proj, first, _alternate = _world(tmp_path)
    tip = _git(proj, "rev-parse", "HEAD")
    shallow = tmp_path / "shallow-at-the-tip"
    shallow.write_text(tip + "\n", encoding="utf-8")
    monkeypatch.setenv("GIT_SHALLOW_FILE", str(shallow))
    from vsdd.gates import env as env_module

    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    assert env_module._head_refused(proj, first, site) == ""
    assert env_module._head_refused(proj, first) == ""


# -- (the repair's second form, part B) the class: every name the runner
# -- drops against every git child outside the runner that the round guards


#: The fifteen names the runner drops, typed here on purpose: this list is
#: the tests' own pin of the one home. A name taken out of the home's tuples
#: turns the differentials below red; a round that gives the home a name
#: adds it here (co-final-product-369-C2-7 added GIT_DIFF_OPTS: old, the
#: fourteen without it; new, the fifteen with it beside GIT_EXTERNAL_DIFF).
_DROPPED_FOURTEEN = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE",
    "GIT_REPLACE_REF_BASE", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_EXTERNAL_DIFF",
    "GIT_DIFF_OPTS", "GIT_CEILING_DIRECTORIES",
)
_DROPPED_PAIR = ("GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")


def _set_every_dropped_name(monkeypatch, tmp_path, value_shape="markers"):
    """Every name of the pin and one counted pair, each set to a marker
    value of its own in this process alone; the markers by name. Under the
    empty shape (the second value shape the delivery's two tests are
    parametrized over, the reviewer's third look) every name is set to the
    empty string instead."""
    markers = {
        name: str(tmp_path / f"marker-of-{name}")
        for name in (*_DROPPED_FOURTEEN, *_DROPPED_PAIR)
    }
    if value_shape == "empty":
        markers = dict.fromkeys(markers, "")
    for name, value in markers.items():
        monkeypatch.setenv(name, value)
    return markers


class _EnvSpy:
    """Wraps ``subprocess.run`` and ``subprocess.Popen`` and keeps the
    environment handed to every child whose program is ``git``, then
    delegates to the real spawner."""

    def __init__(self, run, popen):
        self.envs = []
        self._run = run
        self._popen = popen

    def _keep(self, argv, kwargs):
        if isinstance(argv, (list, tuple)) and argv and (
                str(argv[0]) == "git" or str(argv[0]).endswith("/git")):
            self.envs.append(([str(one) for one in argv[:4]], kwargs.get("env")))

    def run(self, argv, *args, **kwargs):
        self._keep(argv, kwargs)
        return self._run(argv, *args, **kwargs)

    def Popen(self, argv, *args, **kwargs):
        self._keep(argv, kwargs)
        return self._popen(argv, *args, **kwargs)


def _reader_answers(proj, tip, diff, patch_id, config):
    """Each git child outside the runner that this round sent through the
    one home, by a name of its own: a call that answers True where the
    reader answers as with no variable set."""
    from vsdd.delivery import dependencies
    from vsdd.delivery.pr import subprocess_patch_id
    from vsdd.gates import env as env_module
    from vsdd.gates import planlib
    from vsdd.state import status_readiness
    from vsdd.state.status_fix import _prune_worktrees
    from vsdd.state.surveys import routes

    site = types.SimpleNamespace(git=proj, config={"branches": {"integration": "main"}})
    return {
        "env-head": lambda: env_module._head(proj) == tip,
        "env-head-refused-cat-file": lambda: env_module._head_refused(proj, tip) == "",
        "env-head-refused-for-each-ref": lambda: env_module._head_refused(proj, tip, site) == "",
        "routes-source-exists": lambda: routes._source_exists(proj) is True,
        "status-readiness-tracked-locally":
            lambda: status_readiness._tracked_locally(proj, config) == {"c.json"},
        "planlib-head-files": lambda: planlib._head_files(proj, config) == {"c.json"},
        "planlib-has-remote": lambda: planlib._has_remote(proj) is True,
        "pr-patch-id": lambda: subprocess_patch_id(diff) == patch_id,
        "status-fix-prune": lambda: "wt-stale" in _prune_worktrees(proj),
        "dependencies-show": lambda: dependencies._show(proj, "HEAD:c.json") == b'{"v":2}\n',
    }


_READERS = (
    "env-head", "env-head-refused-cat-file", "env-head-refused-for-each-ref",
    "routes-source-exists", "status-readiness-tracked-locally", "planlib-head-files",
    "planlib-has-remote", "pr-patch-id", "status-fix-prune", "dependencies-show",
)


@pytest.mark.parametrize("reader", _READERS)
def test_no_dropped_name_reaches_a_git_child_of_a_raw_reader(
        monkeypatch, tmp_path, reader):
    """The class the reviewer's gap (A) stands in, held for every reader at
    once: with EVERY name the runner drops set in the caller's own
    environment (the fourteen of the pin and one counted pair), no git
    child a reader starts is handed one of them, each child carries
    ``GIT_NO_REPLACE_OBJECTS=1``, and the reader answers as with nothing
    set. Red where one reader hands one name back, whichever name."""
    proj, _first, _alternate = _world(tmp_path)
    tip = _git(proj, "rev-parse", "HEAD")
    diff = gitrun.git(proj, "diff", "HEAD~1", "HEAD")
    patch_id = patch_id_of(diff.encode("utf-8", "surrogateescape"))
    _git(proj, "remote", "add", "origin", str(tmp_path / "origin.git"))
    stale = tmp_path / "wt-stale"
    _git(proj, "worktree", "add", "-q", "-b", "wtb", str(stale))
    shutil.rmtree(stale)
    config = {"branches": {"integration": "main"}, "delivery": {"mode": "local"}}
    calls = _reader_answers(proj, tip, diff, patch_id, config)
    assert sorted(calls) == sorted(_READERS)
    markers = _set_every_dropped_name(monkeypatch, tmp_path)
    spy = _EnvSpy(subprocess.run, subprocess.Popen)
    monkeypatch.setattr(subprocess, "run", spy.run)
    monkeypatch.setattr(subprocess, "Popen", spy.Popen)
    try:
        answered = calls[reader]()
    except Exception as exc:  # noqa: BLE001 - judged below by what its child was handed
        answered = exc
    # the id's home starts no child of its own under the product's hash
    # (co-final-product-369-C1-1), so the landed guard is wrong for that one
    # reader alone and it is exempt by name; every other reader shows the
    # spy one git child or answers not at all (co-final-product-369-C2-2,
    # ruling (T4): the landed line stands again word for word)
    assert spy.envs or reader == "pr-patch-id", "the reader started no git child"
    for argv, env in spy.envs:
        assert env is not None, f"no environment handed to a git child: {argv}"
        reached = sorted(name for name in markers if name in env)
        assert reached == [], (argv, reached)
        assert env.get("GIT_NO_REPLACE_OBJECTS") == "1", argv
    assert answered is True, (reader, answered)


def test_the_one_home_drops_every_name_of_the_pin(monkeypatch, tmp_path):
    """The pin against the one home: ``gitrun.dropped_names`` answers every
    name of the pin and the counted pair for an environment that holds
    them, without an argument it reads this process's environment, and
    ``gitrun._environment`` hands none of them on."""
    markers = _set_every_dropped_name(monkeypatch, tmp_path)
    assert gitrun.dropped_names(dict(markers)) == sorted(markers)
    assert gitrun.dropped_names() == sorted(markers)
    full = gitrun._environment(None)
    assert sorted(name for name in markers if name in full) == []


_DELIVERY_HOOKS = ("pre-merge-commit", "prepare-commit-msg", "commit-msg",
                   "post-merge", "post-commit", "pre-commit")


def _hooks_that_dump(world):
    """Hook scripts of ``world``'s own folder, one per hook a delivery
    commit can run, each writing its whole environment to a file of its
    own in ``world``."""
    hooks = world / "own-hooks"
    hooks.mkdir()
    for name in _DELIVERY_HOOKS:
        path = hooks / name
        path.write_text(
            f"#!/bin/sh\n/usr/bin/env -0 > '{world}/hook-env-{name}'\nexit 0\n",
            encoding="utf-8")
        path.chmod(0o755)
    return hooks


def _dumped_environments(world):
    seen = {}
    for path in sorted(world.glob("hook-env-*")):
        pairs = (part.split(b"=", 1) for part in path.read_bytes().split(b"\0")
                 if b"=" in part)
        seen[path.name] = {
            key.decode("utf-8", "replace"): value.decode("utf-8", "replace")
            for key, value in pairs
        }
    return seen


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_no_dropped_name_reaches_a_hook_of_the_delivery(
        monkeypatch, tmp_path, strategy):
    """co-final-product-277-r3-C1-2, the delivery's half of the class: with
    EVERY name the runner drops set to a marker in the delivery's own
    process, the delivery merges the true head's tree, the hooks the
    repository's own configuration names still run (D6), and no hook's
    environment holds a marker — a name git itself sets for a hook is not
    the caller's value — while ``GIT_NO_REPLACE_OBJECTS=1``, ``LC_ALL=C``
    and ``GIT_TERMINAL_PROMPT=0`` reach each hook."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    hooks = _hooks_that_dump(tmp_path)
    _git(ns.root, "config", "core.hooksPath", str(hooks))
    markers = _set_every_dropped_name(monkeypatch, tmp_path)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    seen = _dumped_environments(tmp_path)
    assert len(seen) >= 2, sorted(seen)
    for hook, env in seen.items():
        reached = sorted(name for name, value in markers.items() if env.get(name) == value)
        assert reached == [], (hook, reached)
        assert env.get("GIT_NO_REPLACE_OBJECTS") == "1", hook
        assert env.get("LC_ALL") == "C" and env.get("GIT_TERMINAL_PROMPT") == "0", hook
    target = gitrun.git(ns.root, "rev-parse", "refs/heads/develop")
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


#: The probe's eight: the dropped names beside the two git itself sets for
#: a commit hook (``GIT_DIR`` and ``GIT_INDEX_FILE`` — the reviewer's
#: second look measured that), each of them held at the empty string.
_PROBE_EMPTY_EIGHT = (
    "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES", "GIT_EXTERNAL_DIFF",
    "GIT_REPLACE_REF_BASE", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG_PARAMETERS",
)


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_probe_no_empty_dropped_name_reaches_a_hook(monkeypatch, tmp_path, strategy):
    """The reviewer's probe (the third look), beside the hooks' half of the
    class: with the eight dropped names beside the two git itself sets for
    a commit hook held at the empty string in the delivery's own process,
    the delivery merges the true head's tree, the hooks the repository's
    own configuration names still run (D6) and dump their environment, and
    no hook's environment holds one of the eight at all — under a strip
    held for values that are not empty, each of the eight reaches the
    hooks of the repository's own configuration."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    hooks = _hooks_that_dump(tmp_path)
    _git(ns.root, "config", "core.hooksPath", str(hooks))
    for name in _PROBE_EMPTY_EIGHT:
        monkeypatch.setenv(name, "")
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    seen = _dumped_environments(tmp_path)
    assert len(seen) >= 2, sorted(seen)
    for hook, env in seen.items():
        held = sorted(name for name in _PROBE_EMPTY_EIGHT if name in env)
        assert held == [], (hook, held)
    target = gitrun.git(ns.root, "rev-parse", "refs/heads/develop")
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


def test_a_hooks_path_injected_through_config_parameters_names_no_hook_of_the_callers_folder(
        monkeypatch, tmp_path):
    """Ruling (R3)(c) by its second spelling (co-final-product-277-r3-C1-2):
    a ``core.hooksPath`` injected through ``GIT_CONFIG_PARAMETERS`` runs no
    hook of the caller's folder inside the delivery, which merges as with
    the variable unset."""
    ns = fx.deliverable(tmp_path, strategy="squash")
    hooks = _hooks_that_mark(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_PARAMETERS", f"'core.hooksPath'='{hooks}'")
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    ran = sorted(one.name for one in tmp_path.glob("hook-ran-*"))
    assert ran == [], ran


def test_the_delivery_types_no_name_of_the_runners_lists():
    """Ruling (R2): no second list in ``delivery/local.py``. The module's
    text holds none of the fourteen names as a quoted word: the names it
    strips are the one home's, read through ``gitrun.dropped_names``."""
    import vsdd.delivery.local as local_module

    text = Path(local_module.__file__).read_text(encoding="utf-8")
    typed = sorted(
        name for name in _DROPPED_FOURTEEN
        if f'"{name}"' in text or f"'{name}'" in text
    )
    assert typed == [], typed


# -- (the fourth pass's second round, co-final-product-277-r4-2) the ASCII --
# -- matcher, the names read from the child's environment, and the pinned  --
# -- command line                                                          --


#: The counted-pair names as the one home spells them, ASCII digits alone:
#: the spellings the pin's hygiene clears from the process's environment.
_AMBIENT_PAIR = re.compile(r"GIT_CONFIG_(?:KEY|VALUE)_[0-9]+")


def test_the_one_home_answers_no_name_beyond_a_shell_identifier():
    """co-final-product-277-r4-C1-1, the differential: over the pin's
    fourteen names and generated pair spellings — ASCII digits, Unicode
    digits, a trailing line feed, a leading space — every name
    ``gitrun.dropped_names`` answers is a shell identifier by
    ``local._SHELL_NAME``, so ``_strip_prefix``'s guard is reached by no
    environment. Red where ``\\d`` stands in the matcher in the place of
    ``[0-9]`` (a Unicode digit is answered, and no shell can unset it) and
    where ``$`` stands in the place of ``\\Z`` (a name that ends in a line
    feed is answered)."""
    from vsdd.delivery.local import _SHELL_NAME

    unicode_digits = {
        'GIT_CONFIG_KEY_٣': 'x',
        'GIT_CONFIG_VALUE_۱۲': 'x',
        'GIT_CONFIG_KEY_０': 'x',
    }
    candidates = {
        **{name: "x" for name in (*_DROPPED_FOURTEEN, *_DROPPED_PAIR)},
        "GIT_CONFIG_KEY_12": "x",
        "GIT_CONFIG_VALUE_007": "x",
        **unicode_digits,
        "GIT_CONFIG_KEY_0\n": "x",
        "GIT_CONFIG_VALUE_0\n": "x",
        " GIT_CONFIG_KEY_0": "x",
    }
    dropped = gitrun.dropped_names(candidates)
    assert dropped, "the differential answered nothing: it holds nothing"
    assert gitrun.dropped_names({"GIT_CONFIG_KEY_0\n": "x"}) == []
    exotic = (
        *unicode_digits, "GIT_CONFIG_KEY_0\n", "GIT_CONFIG_VALUE_0\n",
        " GIT_CONFIG_KEY_0",
    )
    assert sorted(set(dropped) & set(exotic)) == [], dropped
    for name in dropped:
        assert _SHELL_NAME.fullmatch(name), name
    assert "GIT_CONFIG_KEY_12" in dropped and "GIT_CONFIG_VALUE_007" in dropped, dropped


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_a_pair_name_ending_in_a_line_feed_merges_the_true_tree(
    monkeypatch, tmp_path, strategy
):
    """ORCH-1621, ruling (S5), the newline-name world: a pair name that ends
    in a line feed — which ``$`` admits and ``\\Z`` does not — is no
    counted pair. With the pair injected under such a name the delivery
    merges the true head's tree and no hook of the caller's folder runs
    (under ``$`` the home dropped the name, the guard refused it, and the
    delivery answered ``refused``: measured by the first confirmation)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    _hooks_that_mark(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0\n", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(tmp_path / "hooks"))
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    # The measuring reads go through the runner, as the file's other
    # injected-configuration tests read: a plain git child of this process
    # would see GIT_CONFIG_COUNT=1 without a readable GIT_CONFIG_KEY_0 and
    # refuse before git parsed anything.
    target = gitrun.git(ns.root, "rev-parse", "refs/heads/develop")
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)
    ran = sorted(one.name for one in tmp_path.glob("hook-ran-*"))
    assert ran == [], ran


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_a_unicode_digit_pair_name_merges_the_true_tree(
    monkeypatch, tmp_path, strategy
):
    """co-final-product-277-r4-C1-1, the delivery: a counted-pair name whose
    digits are Arabic-Indic — matched by ``\\d``, missed by ``[0-9]`` — is
    a name neither git reads nor the strip drops: the delivery merges the
    true head's tree (under ``\\d`` the guard refused the delivery, for the
    name is not one a shell can unset)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    monkeypatch.setenv("GIT_CONFIG_KEY_٣", "core.hooksPath")
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


@pytest.mark.parametrize("strategy", ["squash", "merge"])
def test_the_delivery_strips_a_graft_named_in_the_commands_env(
    monkeypatch, tmp_path, strategy
):
    """co-final-product-277-r4-C1-2: the strip reads its names from the
    environment the child would hold — the job's ``[commands.env]`` of
    ``factory.toml`` — and from no other. With a graft file named there
    that moves the merge base, and nothing set in the delivery's own
    process, the delivery merges the true head's tree (with the names read
    from the process's environment the graft reaches the merge and half of
    the story is merged)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    graft = _graft_base_moved(tmp_path, ns)
    config = ns.root / ".factory" / "factory.toml"
    config.write_text(
        config.read_text(encoding="utf-8")
        + f"\n[commands.env]\nGIT_GRAFT_FILE = '{graft}'\n", encoding="utf-8")
    ambient = [name for name in os.environ
               if _AMBIENT_PAIR.fullmatch(name)]
    for name in (*_DROPPED_FOURTEEN, *_DROPPED_PAIR, *ambient):
        monkeypatch.delenv(name, raising=False)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    target = fx.target_head(ns.root)
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


def test_hook_git_hands_the_shell_the_ruled_strip_line(monkeypatch, tmp_path):
    """co-final-product-277-r4-C1-3, the pin: with ``GIT_DIR`` and
    ``GIT_GRAFT_FILE`` in the job's environment, the command line
    ``hook_git`` hands to ``ctx.run`` is the shell's own ``unset -v``
    joined to git by ``&&``, word for word, and the overlay of the call
    holds the three settings. Red where ``;`` stands in the place of the
    ``&&`` and where a program of the PATH is put back between the shell
    and git (``/usr/bin/env -u``)."""
    from vsdd.delivery import local as local_delivery

    ns = fx.deliverable(tmp_path, strategy="squash")
    ambient = [name for name in os.environ
               if _AMBIENT_PAIR.fullmatch(name)]
    for name in (*_DROPPED_FOURTEEN, *_DROPPED_PAIR, *ambient):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "nowhere"))
    monkeypatch.setenv("GIT_GRAFT_FILE", str(tmp_path / "graft"))
    lines = []

    def run(line, **kwargs):
        lines.append((line, kwargs.get("env")))
        return types.SimpleNamespace(returncode=0)

    ctx = types.SimpleNamespace(
        root=ns.root, key="linepin", log=tmp_path / "job.log", args={},
        config=None, run=run,
    )
    code, last = local_delivery.hook_git(ctx, ns.tree, "merge", "--squash", "abc def")
    assert code == 0, last
    assert [line for line, _env in lines] == [
        "unset -v GIT_DIR GIT_GRAFT_FILE && git merge --squash 'abc def'"], lines
    env = lines[0][1]
    assert env["GIT_NO_REPLACE_OBJECTS"] == "1", env
    assert env["LC_ALL"] == "C" and env["GIT_TERMINAL_PROMPT"] == "0", env


# ------ the repair's further form: every git child, hook or not ------------
#
# The reviewer's second look refused the second form for one cell: the
# hooks' dump of ``test_no_dropped_name_reaches_a_hook_of_the_delivery``
# sees only the git children that run a hook, and ``git merge --no-ff
# --no-commit`` runs none, so that child could keep a caller's variable
# git takes in silence (a shallow file) with every test green. A ``git``
# first on the ``PATH`` that writes down its own environment and then runs
# the real git judges every git child of a call, whatever it runs.


def _git_that_dumps(world, monkeypatch):
    """Put a ``git`` first on the ``PATH``: it writes its arguments and its
    whole environment to a pair of files of its own in ``world`` and then
    runs the real git with the same arguments."""
    real = shutil.which("git")
    assert real, "no git on the PATH"
    folder = world / "git-that-dumps"
    folder.mkdir()
    program = folder / "git"
    program.write_text(
        "#!/bin/sh\n"
        f"seen=$(/usr/bin/mktemp '{world}/git-child-XXXXXX') || exit 97\n"
        "printf '%s\\n' \"$*\" > \"$seen.args\"\n"
        "/usr/bin/env -0 > \"$seen.env\"\n"
        f"exec '{real}' \"$@\"\n",
        encoding="utf-8")
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")


def _git_children(world):
    """What :func:`_git_that_dumps` saw: for each git child, the first line
    of its arguments and its environment."""
    seen = []
    for path in sorted(world.glob("git-child-*.args")):
        pairs = (part.split(b"=", 1)
                 for part in path.with_suffix(".env").read_bytes().split(b"\0")
                 if b"=" in part)
        env = {key.decode("utf-8", "replace"): value.decode("utf-8", "replace")
               for key, value in pairs}
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        seen.append((lines[0] if lines else "", env))
    return seen


def _no_marker_reached(children, markers, value_shape="markers"):
    """No git child holds a dropped name at the caller's value — under the
    empty shape, no git child holds a dropped name the test set at all —
    and each carries the three settings of the product's git children."""
    for args, env in children:
        if value_shape == "empty":
            reached = sorted(name for name in markers if name in env)
        else:
            reached = sorted(name for name, value in markers.items() if env.get(name) == value)
        assert reached == [], (args, reached)
        assert env.get("GIT_NO_REPLACE_OBJECTS") == "1", args
        assert env.get("LC_ALL") == "C" and env.get("GIT_TERMINAL_PROMPT") == "0", args


#: The git children ``hook_git`` starts in one delivery, by the words their
#: arguments begin with.
_DELIVERY_CHILDREN = {
    "squash": ("merge --squash ", "commit -F ", "merge --ff-only "),
    "merge": ("merge --no-ff --no-commit ", "commit -F ", "merge --ff-only "),
}


@pytest.mark.parametrize(
    ("strategy", "value_shape"),
    [("squash", "markers"), ("squash", "empty"),
     ("merge", "markers"), ("merge", "empty")],
    ids=["squash", "squash-empty", "merge", "merge-empty"],
)
def test_no_dropped_name_reaches_a_git_child_of_the_delivery(
        monkeypatch, tmp_path, strategy, value_shape):
    """The delivery's half of the class, hook or not: with EVERY name the
    runner drops set to a marker in the delivery's own process, no git
    child the delivery starts — the runner's readers and the three children
    of ``hook_git``: the merge, the commit and the fast-forward — holds a
    marker, each carries ``GIT_NO_REPLACE_OBJECTS=1``, ``LC_ALL=C`` and
    ``GIT_TERMINAL_PROMPT=0``, and the true head's tree is merged. Under
    the empty shape every name is set to the empty string in the place of
    its marker, and no git child the delivery starts holds one of the
    names at all — a strip held for values that are not empty would leave
    a caller's name set to ``""`` through (the reviewer's third look:
    under a caller's ``GIT_DIR=""`` the delivery refuses outright)."""
    ns = fx.deliverable(tmp_path, strategy=strategy)
    markers = _set_every_dropped_name(monkeypatch, tmp_path, value_shape)
    _git_that_dumps(tmp_path, monkeypatch)
    answer = fx.work(ns.root, run=ns.run)
    assert answer.get("state") == "merged", answer
    children = _git_children(tmp_path)
    for begins in _DELIVERY_CHILDREN[strategy]:
        assert [args for args, _env in children if args.startswith(begins)], (
            begins, sorted({args.split(" ")[0] for args, _env in children}))
    _no_marker_reached(children, markers, value_shape)
    target = gitrun.git(ns.root, "rev-parse", "refs/heads/develop")
    assert _true_tree(ns.root, target) == _true_tree(ns.root, ns.head)


#: Every shape of arguments the product hands ``hook_git`` — the delivery's
#: two merges, its commit, its fast-forward and its abort, the release's
#: staging and its tag — and one it hands nowhere.
_HOOK_GIT_SHAPES = {
    "squash-merge": ("merge", "--squash", "HEAD"),
    "no-commit-merge": ("merge", "--no-ff", "--no-commit", "HEAD"),
    "commit": ("commit", "-F", "no-such-message"),
    "fast-forward": ("merge", "--ff-only", "HEAD"),
    "abort": ("merge", "--abort"),
    "staging": ("add", "--", "no-such-file"),
    "tag": ("tag", "-a", "-m", "a tag", "v-of-the-test"),
    "another-verb": ("status", "--short"),
}


_ARG_SHAPES = sorted(_HOOK_GIT_SHAPES)
_VALUE_SHAPES = ("markers", "empty")


@pytest.mark.parametrize(
    ("shape", "value_shape"),
    [(one, value) for one in _ARG_SHAPES for value in _VALUE_SHAPES],
    ids=[one if value == "markers" else f"{one}-{value}"
         for one in _ARG_SHAPES for value in _VALUE_SHAPES],
)
def test_hook_git_starts_no_child_with_a_dropped_name_whatever_its_arguments(
        monkeypatch, tmp_path, shape, value_shape):
    """The strip does not turn on the arguments: for every shape the product
    hands ``hook_git``, and for one it hands nowhere, the one git child the
    real shell starts holds no marker of the caller's and carries the three
    settings. What git then answers is not asked (an abort with no merge
    going on and a commit with no message file refuse). Under the empty
    shape every name is set to the empty string in the place of its marker,
    and the child holds none of the names at all — a strip held for values
    that are not empty leaves them through (the reviewer's third look)."""
    from vsdd.delivery import local as local_delivery

    ns = fx.deliverable(tmp_path, strategy="squash")
    ctx = fx.job_context(ns.root, STORY, ns.run)
    words = _HOOK_GIT_SHAPES[shape]
    markers = _set_every_dropped_name(monkeypatch, tmp_path, value_shape)
    _git_that_dumps(tmp_path, monkeypatch)
    local_delivery.hook_git(ctx, ns.tree, *words)
    children = _git_children(tmp_path)
    own = [args for args, _env in children if args.startswith(" ".join(words[:2]))]
    assert len(own) == 1, (words, [args for args, _env in children])
    _no_marker_reached(children, markers, value_shape)


def test_no_dropped_name_reaches_the_merge_in_or_its_abort(monkeypatch, tmp_path):
    """The conflict merge-in and the abort behind its refused commit (the
    reviewer's rider): the target moved, the merge-in is clean, a
    ``pre-commit`` hook of the repository's own configuration refuses the
    commit, and the tool aborts. The three children — ``merge --no-ff
    --no-commit``, ``commit -F`` and ``merge --abort`` — hold no marker of
    the caller's, the refusal names the hook, and no merge is left going
    on."""
    from vsdd.delivery import local as local_delivery

    ns = fx.deliverable(tmp_path, strategy="squash")
    fx.commit_on_target(ns.root, "person.md", "hello\n", "a person's commit")
    old = fx.target_head(ns.root)
    hooks = tmp_path / "refusing-hooks"
    hooks.mkdir()
    refusing = hooks / "pre-commit"
    refusing.write_text("#!/bin/sh\necho 'the hook refuses' >&2\nexit 1\n", encoding="utf-8")
    refusing.chmod(0o755)
    _git(ns.root, "config", "core.hooksPath", str(hooks))
    ctx = fx.job_context(ns.root, STORY, ns.run)
    markers = _set_every_dropped_name(monkeypatch, tmp_path)
    _git_that_dumps(tmp_path, monkeypatch)
    in_progress, _tail, error = local_delivery.merge_in(
        ctx, ns.tree, old, STORY, "Sample story")
    assert not in_progress, error
    assert "git hook pre-commit refused the merge commit" in error, error
    children = _git_children(tmp_path)
    for begins in ("merge --no-ff --no-commit ", "commit -F ", "merge --abort"):
        assert [args for args, _env in children if args.startswith(begins)], (
            begins, [args for args, _env in children])
    _no_marker_reached(children, markers)
    assert local_delivery.merge_in_progress(ns.tree) is False
