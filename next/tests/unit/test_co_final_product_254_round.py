"""The product's git runner strips the caller's ``GIT_NAMESPACE`` and
``GIT_REPLACE_REF_BASE`` beside the six repository-locating variables
(finding ORCH-1104, part (2); ruling (V2)(2) of 18:07 on 2026-12-07, way (a)).

Measured on the base 67243256 (git 2.43.0 of this machine, 2026-12-07)
before the fix, through the raw child of a scratch repository, the caller's
variable in the child's own environment alone:

- ``GIT_REPLACE_REF_BASE=refs/evil/`` with a replacement parked under
  ``refs/evil/`` only moves three cells the product reads: a staged change
  vanishes from ``status --porcelain=v1 -z -uall`` (the reader of
  ``vsdd.state.artifacts.changed_paths``, the ``git status --porcelain=v1
  -z -uall`` of ``cmd_validate._run -> artifact_lock.tree_problems ->
  artifacts.changed_paths -> gitrun.git``), ``show -s --format=%s HEAD``
  answers the replacement's subject (the ``git show`` of
  ``delivery/dependencies.py::_show``), and a history walk answers the
  replacement's message (the ``log``/``cat-file`` readers of
  ``vsdd.state.commits``).
- a base that ends without a trailing slash aborts no child of the product
  on this git: ``show``, ``status`` and ``cat-file commit HEAD`` all answer
  (the rider's abort was read under git 2.56.1, on a test's own commit).
- ``GIT_NAMESPACE`` moves no verb of the product's vocabulary on this git:
  ``show``, ``status``, ``log``, ``cat-file``, ``for-each-ref``,
  ``show-ref``, ``rev-parse``, ``update-ref``, ``branch`` and ``tag``
  answer identically with it set and unset (measured). The namespace cell
  is therefore pinned where it can be seen on this machine: the environment
  the runner passes to its children.
- a set-but-empty ``GIT_NAMESPACE`` answers as an unset one on every
  reader above. A set-but-empty ``GIT_REPLACE_REF_BASE`` does not: on
  git 2.43.0 the empty base honours every ref whose last component is an
  object id, so it moves the same cells a named base moves - measured on
  the base's gitrun with ``refs/evil/<HEAD>`` naming a commit of the
  index's tree, ``show -s --format=%s HEAD`` answered ``index-state``
  (unset: ``second``), ``status --porcelain=v1 -z -uall`` answered
  nothing (unset: the staged change) and ``artifacts.changed_paths``
  answered ``[]`` (unset: the changed path). The runner strips the key
  whatever its value, and the parametrized case
  ``('GIT_REPLACE_REF_BASE', '')`` pins the spelling red on the base
  tuple, where ``show`` answers ``alternate`` in ``_world``.

With neither variable set every answer of the runner is the base's byte for
byte (the environment it builds equals the base's construction), and a
caller who names a base in ``env`` wins over the strip: both are guarded
here as the bound of the ruling.

Breaks are applied to a scratch copy of the tree; the break of the table
next to this file takes the two names out of ``_REPO_LOCATING_KEYS``.
Named here so the sentence says what the row now measures: with the
runner's ``GIT_NO_REPLACE_OBJECTS=1`` standing (ORCH-1429, ruling (P0)),
a caller's replacement base moves no object read even when it reaches the
child, so not every ``test_the_callers`` and ``test_a_replace`` test
fails on the break any more — the two that still do are
``test_the_runners_environment_strips_the_callers_two_beside_the_six``
(the strip's own listing) and
``test_the_callers_namespace_appears_in_no_child_of_the_runner`` (the
namespace keeps a place in the built environment); the other seven of
the nine listed pass on the mark they are run against, the reads now
covered by the setting (measured on the mark a8036245 of
co-final-product-277, 2026-12-08: 2 failed, 7 passed).
"""

from __future__ import annotations

import os
import subprocess

import pytest

from vsdd.state import gitrun

#: The eight repository-choosing variables the runner strips after the
#: fix: the six of the base and the two of this round.
STRIPPED = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
    "GIT_REPLACE_REF_BASE",
)

IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@t")


def _git(proj, *args, env_extra=None):
    env = dict(gitrun._environment(None))
    if env_extra:
        env.update(env_extra)
    done = subprocess.run(
        ["git", *args], cwd=str(proj), capture_output=True, text=True, check=True, env=env
    )
    return done.stdout.strip()


def _world(tmp_path):
    """A repository of two commits: the second says ``second``; an
    alternate commit of the same tree says ``alternate`` and is parked
    under ``refs/evil/<second>`` only - the caller's replacement base
    ``refs/evil/`` moves every reader that honours the base, ``refs/replace``
    (the default) holds nothing."""
    proj = tmp_path / "proj"
    proj.mkdir()
    _git(proj, "init", "-q", "-b", "main")
    (proj / "c.json").write_text('{"v":1}\n')
    _git(proj, "add", "-A")
    _git(proj, *IDENTITY, "commit", "-q", "-m", "first")
    first = _git(proj, "rev-parse", "HEAD")
    (proj / "c.json").write_text('{"v":2}\n')
    _git(proj, "add", "-A")
    _git(proj, *IDENTITY, "commit", "-q", "-m", "second")
    second = _git(proj, "rev-parse", "HEAD")
    tree = _git(proj, "rev-parse", "HEAD^{tree}")
    alternate = _git(proj, *IDENTITY, "commit-tree", tree, "-p", first, "-m", "alternate")
    _git(proj, "update-ref", f"refs/evil/{second}", alternate)
    return proj


def _stage_a_change(proj):
    (proj / "c.json").write_text('{"v":2, "dirty":true}\n')
    _git(proj, "add", "c.json")


# ---------------------------------------------------------------- tests ---


def test_the_runners_environment_strips_the_callers_two_beside_the_six(monkeypatch):
    """``_environment`` takes all eight names out of the caller's
    environment: the six repository-locating variables of the base and the
    caller's ``GIT_NAMESPACE`` and ``GIT_REPLACE_REF_BASE`` (ORCH-1104);
    everything else, ``LC_ALL`` and ``GIT_TERMINAL_PROMPT`` stay as they
    were, and ``extra`` wins over the strip."""
    for name in STRIPPED:
        monkeypatch.setenv(name, "refs/evil/" if "REPLACE" in name else "evil/ns")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    env = gitrun._environment(None)
    for name in STRIPPED:
        assert name not in env
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["LC_ALL"] == "C"
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    extra = gitrun._environment({"GIT_WORK_TREE": "/elsewhere"})
    assert extra["GIT_WORK_TREE"] == "/elsewhere"  # a caller's extra wins


def test_the_callers_replace_ref_base_does_not_move_the_products_show(
    monkeypatch, tmp_path
):
    """With ``GIT_REPLACE_REF_BASE`` set, ``show -s --format=%s HEAD``
    answers as it does with the variable unset: the committed subject, not
    the replacement parked under the caller's base."""
    proj = _world(tmp_path)
    monkeypatch.setenv("GIT_REPLACE_REF_BASE", "refs/evil/")
    assert gitrun.git(proj, "show", "-s", "--format=%s", "HEAD") == "second"


def test_the_callers_replace_ref_base_does_not_move_changed_paths_status(
    monkeypatch, tmp_path
):
    """With ``GIT_REPLACE_REF_BASE`` set the staged change still shows in
    the ``status --porcelain=v1 -z -uall`` of ``changed_paths``: on the
    base the replacement of HEAD's tree by the index's tree, parked under
    the caller's base, hid it (the cell the landed measure read - the
    staged change vanished from the answer)."""
    proj = _world(tmp_path)
    _stage_a_change(proj)
    second = _git(proj, "rev-parse", "HEAD")
    first = _git(proj, "rev-parse", "HEAD~1")
    index_tree = _git(proj, "write-tree")
    index_state = _git(
        proj, *IDENTITY, "commit-tree", index_tree, "-p", first, "-m", "index-state"
    )
    _git(proj, "update-ref", f"refs/evil/{second}", index_state)
    monkeypatch.setenv("GIT_REPLACE_REF_BASE", "refs/evil/")
    assert gitrun.git(proj, "status", "--porcelain=v1", "-z", "-uall") == (
        "M  c.json\x00"
    )


def test_a_replace_ref_base_without_a_trailing_slash_aborts_no_child(
    monkeypatch, tmp_path
):
    """A base that ends without a slash answers like a trailing one and
    aborts no child of the runner (git 2.43.0 measured): with the variable
    set the runner answers as with it unset."""
    proj = _world(tmp_path)
    _stage_a_change(proj)
    monkeypatch.setenv("GIT_REPLACE_REF_BASE", "refs/evil")
    unset_show = "second"
    unset_status = "M  c.json\x00"
    assert gitrun.git(proj, "show", "-s", "--format=%s", "HEAD") == unset_show
    assert (
        gitrun.git(proj, "status", "--porcelain=v1", "-z", "-uall") == unset_status
    )


def test_the_callers_namespace_appears_in_no_child_of_the_runner(monkeypatch, tmp_path):
    """With ``GIT_NAMESPACE`` set, no child of the runner sees it: on this
    git the variable moves no answer (measured, 2.43.0), so the answers of
    ``branch`` and ``show-ref`` equal their unset answers byte for byte and
    the environment the runner builds carries no ``GIT_NAMESPACE``."""
    proj = _world(tmp_path)
    monkeypatch.setenv("GIT_NAMESPACE", "evil/ns")
    env = gitrun._environment(None)
    assert "GIT_NAMESPACE" not in env
    assert gitrun.git(proj, "branch") == _git_raw_with_os_environ(proj, "branch")
    assert gitrun.git(proj, "show-ref") == _git_raw_with_os_environ(proj, "show-ref")


def _git_raw_with_os_environ(proj, *args):
    """The same command run through the base's environment construction: the
    caller's environment with the six keys of the base stripped. It is the
    base's answer, byte for byte."""
    base_keys = STRIPPED[:6]
    env = {k: v for k, v in os.environ.items() if k not in base_keys}
    env["LC_ALL"] = "C"
    env["GIT_TERMINAL_PROMPT"] = "0"
    done = subprocess.run(
        ["git", *args], cwd=str(proj), capture_output=True, text=True, check=True, env=env
    )
    return done.stdout.rstrip("\n")


def test_with_neither_variable_set_the_runners_answers_equal_the_bases(tmp_path):
    """The bound of the ruling: with neither variable set, every answer of
    the runner equals the base's byte for byte - the environment it builds
    is the base's own construction."""
    proj = _world(tmp_path)
    _stage_a_change(proj)
    for args in (
        ("show", "-s", "--format=%s", "HEAD"),
        ("status", "--porcelain=v1", "-z", "-uall"),
        ("branch",),
    ):
        assert gitrun.git(proj, *args) == _git_raw_with_os_environ(proj, *args)


def test_a_caller_who_names_a_base_wins_over_the_strip(tmp_path):
    """The strip is never wider than its ruling: a caller that really wants
    a replacement base passes it in ``env`` and it wins. The runner also
    sets ``GIT_NO_REPLACE_OBJECTS=1`` of its own (ORCH-1429, ruling (P0)),
    so the caller that names a base hands ``GIT_NO_REPLACE_OBJECTS: "0"``
    too, by ruling (P2) of 2026-12-07; the assertion stands word for word."""
    proj = _world(tmp_path)
    answer = gitrun.git(
        proj, "show", "-s", "--format=%s", "HEAD",
        env={"GIT_REPLACE_REF_BASE": "refs/evil/", "GIT_NO_REPLACE_OBJECTS": "0"},
    )
    assert answer == "alternate"


@pytest.mark.parametrize(
    "name,value",
    [
        ("GIT_NAMESPACE", "evil/ns"),
        ("GIT_REPLACE_REF_BASE", "refs/evil/"),
        ("GIT_REPLACE_REF_BASE", ""),
    ],
)
def test_the_two_variables_change_no_answer_when_set(monkeypatch, tmp_path, name, value):
    """Per the ruling, with one variable set the product answers as it does
    with it unset: each reader above under both spellings of the
    replacement base and under the set-but-empty base - the empty spelling
    moves the readers on the base tuple, where ``show`` answers
    ``alternate`` - and the namespace under this git's inert surface."""
    proj = _world(tmp_path)
    _stage_a_change(proj)
    unset_answers = (
        gitrun.git(proj, "show", "-s", "--format=%s", "HEAD"),
        gitrun.git(proj, "status", "--porcelain=v1", "-z", "-uall"),
    )
    monkeypatch.setenv(name, value)
    assert gitrun.git(proj, "show", "-s", "--format=%s", "HEAD") == unset_answers[0]
    assert (
        gitrun.git(proj, "status", "--porcelain=v1", "-z", "-uall") == unset_answers[1]
    )
