"""The listing of ``tests.unit.test_skills_control_commands.\
test_hub_scan_stops`` (the helper ``_project_files``, ORCH-623) holds the
project's own tree and, of ``.git``, only what git does not change by itself
while a test runs: the directory, ``HEAD``, the names directly under
``worktrees/`` and every ref by name and pointed-at value, its line loose
under ``refs/`` or packed in ``packed-refs`` — git's own repacking of a ref
(``gc``, ``pack-refs``) moves no listing. Here the helper stands alone, on
scratch git repositories: git's own transient files (``objects/`` with the
maintenance lock, ``gc.pid``, ``index.lock``, logs, ``ORIG_HEAD``) move no
listing, the project's own tree and every ref move do, and ``.factory/local/``
and the hook's own event log (``VSDD_EVENTS_DIR``, ``<project>/events`` by
``tests/hooks/test_runner.py::base_env``) stay out as they are in the test the
helper serves."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.unit.test_skills_control_commands import _project_files

IDENTITY = ("-c", "user.email=factory@example.test", "-c", "user.name=Factory Test")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    )


def _scratch_repo(tmp_path: Path, *config: str) -> Path:
    """`git init`, one file, one commit with the identity given by -c, as the
    tree's other tests do; no remote, no hook. ``config`` is more ``-c`` words
    for the seed commit."""
    root = tmp_path / "a project"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    (root / "keep.txt").write_text("kept\n", encoding="utf-8")
    _git(root, *IDENTITY, "add", "-A")
    _git(root, *IDENTITY, *config, "commit", "-qm", "seed")
    return root


def _write(root: Path, rel: str, text: str = "") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _unlink(root: Path, rel: str) -> None:
    # git itself may have taken the transient away already: a newer git (seen
    # with 2.56.1, its key `maintenance.autoDetach`; not with 2.43.0) leaves a
    # detached run of its own behind `git commit`, which holds
    # `.git/objects/maintenance.lock` and removes it when it ends, after the
    # commit has returned.
    (root / rel).unlink(missing_ok=True)


def _mkdir(root: Path, rel: str) -> None:
    (root / rel).mkdir(parents=True, exist_ok=True)


def _rmdir(root: Path, rel: str) -> None:
    try:
        (root / rel).rmdir()
    except FileNotFoundError:
        pass  # as in `_unlink`: git itself took it away first


_LOG_LINE = "0" * 40 + " " + "1" * 40 + " commit: a line of the log\n"


def _append_log(root: Path) -> None:
    with (root / ".git" / "logs" / "HEAD").open("a", encoding="utf-8") as handle:
        handle.write(_LOG_LINE)


def _shorten_log(root: Path) -> None:
    path = root / ".git" / "logs" / "HEAD"
    lines = path.read_text(encoding="utf-8").splitlines(True)
    assert len(lines) >= 2, lines
    path.write_text("".join(lines[:-1]), encoding="utf-8")


def _second_commit(root: Path) -> None:
    _write(root, "more.txt", "more\n")
    _git(root, *IDENTITY, "add", "-A")
    _git(root, *IDENTITY, "commit", "-qm", "second")


# git's own transient and maintenance files, each written and removed by git
# itself while a test runs, and git's own maintenance runs, which repack the
# refs and the objects while no ref has moved: between the two listings they
# move no listing (ORCH-623's red, one path of it, and git 2.43's `git gc`,
# `git maintenance run` and `git pack-refs --all` on a scratch repository).
TRANSIENT_CASES = [
    ("created-maintenance-lock", None,
     lambda r: _write(r, ".git/objects/maintenance.lock")),
    ("removed-maintenance-lock",
     lambda r: _write(r, ".git/objects/maintenance.lock"),
     lambda r: _unlink(r, ".git/objects/maintenance.lock")),
    ("created-gc-pid", None, lambda r: _write(r, ".git/gc.pid", "4242\n")),
    ("removed-gc-pid", lambda r: _write(r, ".git/gc.pid", "4242\n"),
     lambda r: _unlink(r, ".git/gc.pid")),
    ("created-index-lock", None, lambda r: _write(r, ".git/index.lock")),
    ("removed-index-lock", lambda r: _write(r, ".git/index.lock"),
     lambda r: _unlink(r, ".git/index.lock")),
    ("created-tmp-pack", None,
     lambda r: _write(r, ".git/objects/pack/tmp_pack_x")),
    ("removed-tmp-pack", lambda r: _write(r, ".git/objects/pack/tmp_pack_x"),
     lambda r: _unlink(r, ".git/objects/pack/tmp_pack_x")),
    ("created-loose-object-folder", None,
     lambda r: _mkdir(r, ".git/objects/ab/cd")),
    ("removed-loose-object-folder",
     lambda r: _mkdir(r, ".git/objects/ab/cd"),
     lambda r: _rmdir(r, ".git/objects/ab/cd")),
    ("appended-a-log-line", None, _append_log),
    ("removed-a-log-line", _append_log, _shorten_log),
    ("created-orig-head", None, lambda r: _write(r, ".git/ORIG_HEAD", "0" * 40 + "\n")),
    ("removed-orig-head", lambda r: _write(r, ".git/ORIG_HEAD", "0" * 40 + "\n"),
     lambda r: _unlink(r, ".git/ORIG_HEAD")),
    ("git-gc", None, lambda r: _git(r, "gc", "-q")),
    ("pack-refs-all", None, lambda r: _git(r, "pack-refs", "--all")),
    # an annotated tag's peeled line ('^<oid>') is packed by the same gc: the
    # parser of packed-refs must skip it as it skips the comments
    ("git-gc-with-an-annotated-tag",
     lambda r: _git(r, *IDENTITY, "tag", "-a", "-m", "annotated", "t2"),
     lambda r: _git(r, "gc", "-q")),
    # git's own lock files under refs/ (a gc's or reflog expire's writes):
    # no part of a ref's name may end '.lock', so the helper lists no lock
    ("created-ref-lock", None, lambda r: _write(r, ".git/refs/heads/main.lock")),
    ("removed-ref-lock", lambda r: _write(r, ".git/refs/heads/main.lock"),
     lambda r: _unlink(r, ".git/refs/heads/main.lock")),
    # the hook's own event log (runner.slow under load) is not the scan's
    # doing: the test environment (tests/hooks/test_runner.py::base_env) points
    # VSDD_EVENTS_DIR at <project>/events, inside the walked tree, and the gate
    # hook writes a dated .jsonl line there during the scan itself
    ("hook-event-log-written", None, lambda r: _write(r, "events/2026-12-08.jsonl", "{}\n")),
]


@pytest.mark.parametrize("case", TRANSIENT_CASES, ids=[one[0] for one in TRANSIENT_CASES])
def test_git_transients_leave_the_listing(tmp_path, case):
    _name, prepare, mutate = case
    root = _scratch_repo(tmp_path)
    if prepare is not None:
        prepare(root)
    before = _project_files(root)
    mutate(root)
    assert _project_files(root) == before, _name


# the hosted shape of check/8's red (fix-hosted-14-T1): git itself may take the
# transient away before the mutate step. The seed commit here starts no run of
# git's own (``maintenance.auto=false``), so the test is the only remover: the
# first mutate runs on the path that stands — the case's own removal is the
# stand-in for the end of git's detached run — and leaves the second mutate the
# already-gone path the hosted runner sees.
GIT_TOOK_IT_CASES = [
    ("removed-maintenance-lock", ".git/objects/maintenance.lock"),
    ("removed-gc-pid", ".git/gc.pid"),
    ("removed-index-lock", ".git/index.lock"),
    ("removed-tmp-pack", ".git/objects/pack/tmp_pack_x"),
    ("removed-loose-object-folder", ".git/objects/ab/cd"),
    ("removed-orig-head", ".git/ORIG_HEAD"),
    ("removed-ref-lock", ".git/refs/heads/main.lock"),
]


@pytest.mark.parametrize("name, rel", GIT_TOOK_IT_CASES, ids=[one[0] for one in GIT_TOOK_IT_CASES])
def test_a_transient_git_took_away_itself_leaves_the_listing(tmp_path, name, rel):
    _name, prepare, mutate = {one[0]: one for one in TRANSIENT_CASES}[name]
    root = _scratch_repo(tmp_path, "-c", "maintenance.auto=false")
    prepare(root)
    path = root / rel
    assert path.exists(), name
    before = _project_files(root)
    # each removal case's mutate step removes a path that stands: with
    # `missing_ok=True` (and `_rmdir`'s caught FileNotFoundError) a later
    # mismatch between a case's prepare path and its mutate path would
    # otherwise pass silently (ORCH-1058).
    mutate(root)
    assert not path.exists(), name
    # the path now already gone, the second mutate meets it as on the hosted
    # runner, where git itself took the transient away before the step, and
    # raises nothing and moves no listing.
    mutate(root)
    assert _project_files(root) == before, name


def test_every_removal_case_is_played_with_git_taking_it_first():
    removed = {one[0] for one in TRANSIENT_CASES if one[0].startswith("removed-")}
    # "removed-a-log-line" shortens a file and takes no path away.
    assert removed - {"removed-a-log-line"} == {one[0] for one in GIT_TOOK_IT_CASES}


# the project's own tree, outside `.git`, `.factory/local/` and the hook's
# event log: every move of it shows, files and directories alike — below the
# top level as well as on it, and beside the names of .git's own siblings
# (.gitignore, .github).
TREE_CASES = [
    ("a-file-at-the-root-added", None, lambda r: _write(r, "new.txt", "new\n")),
    ("a-file-in-a-new-directory-added", None,
     lambda r: _write(r, "deeper/new.txt", "new\n")),
    ("a-file-in-an-existing-directory-added",
     lambda r: _write(r, "sub/a.txt", "first\n"),
     lambda r: _write(r, "sub/b.txt", "second\n")),
    ("a-file-in-an-existing-directory-removed",
     lambda r: _write(r, "sub/a.txt", "first\n"),
     lambda r: _unlink(r, "sub/a.txt")),
    ("an-empty-directory-added", None, lambda r: _mkdir(r, "empty-dir")),
    ("a-file-under-factory-added",
     lambda r: (_mkdir(r, ".factory"), _mkdir(r, ".factory/local")),
     lambda r: _write(r, ".factory/not-local.txt", "x\n")),
    ("a-gitignore-added", None, lambda r: _write(r, ".gitignore", "*.log\n")),
    ("a-github-workflow-added", None,
     lambda r: _write(r, ".github/workflows/x.yml", "on: push\n")),
    ("a-file-removed", None, lambda r: _unlink(r, "keep.txt")),
]


@pytest.mark.parametrize("case", TREE_CASES, ids=[one[0] for one in TREE_CASES])
def test_the_projects_own_tree_moves_the_listing(tmp_path, case):
    _name, prepare, mutate = case
    root = _scratch_repo(tmp_path)
    if prepare is not None:
        prepare(root)
    before = _project_files(root)
    mutate(root)
    assert _project_files(root) != before, _name


# of `.git`, what the listing keeps has teeth: every one of these moves a ref,
# a name of it or the text of it.
REF_CASES = [
    ("a-branch-added", None, lambda r: _git(r, "branch", "peer")),
    ("a-branch-moved",
     lambda r: (_second_commit(r), _git(r, "branch", "moved", "HEAD")),
     lambda r: _git(r, "branch", "-f", "moved", "HEAD~1")),
    ("head-moved-to-another-branch", lambda r: _git(r, "branch", "side"),
     lambda r: _git(r, "symbolic-ref", "HEAD", "refs/heads/side")),
    ("a-tag-added", None, lambda r: _git(r, "tag", "v1")),
    ("a-worktree-name-added", None, lambda r: _mkdir(r, ".git/worktrees/wt-one")),
    ("a-line-added-to-packed-refs", None,
     lambda r: _write(r, ".git/packed-refs",
                      _git(r, "rev-parse", "HEAD").stdout.strip()
                      + " refs/heads/packed\n")),
]


@pytest.mark.parametrize("case", REF_CASES, ids=[one[0] for one in REF_CASES])
def test_a_ref_moves_the_listing(tmp_path, case):
    _name, prepare, mutate = case
    root = _scratch_repo(tmp_path)
    if prepare is not None:
        prepare(root)
    before = _project_files(root)
    mutate(root)
    assert _project_files(root) != before, _name


def test_factory_local_stays_out(tmp_path):
    """.factory/local/ stays out of the listing, as today: the hook's own
    caller-marker store is not the scan's doing."""
    root = _scratch_repo(tmp_path)
    _mkdir(root, ".factory/local")
    before = _project_files(root)
    _write(root, ".factory/local/store.json", "{}\n")
    assert _project_files(root) == before


def test_an_event_log_outside_the_project_skips_nothing(tmp_path, monkeypatch):
    """A base_env that points VSDD_EVENTS_DIR outside the project takes the
    helper's other branch (``except ValueError: events_rel = ""``): nothing is
    skipped, so a file written under ``events/`` moves the listing as any move
    of the tree does. The test environment's own ``base_env`` never leaves the
    project, so no other test reaches this branch (co-final-product-328-C2-1)."""
    import tests.unit.test_skills_control_commands as helper

    monkeypatch.setattr(
        helper, "base_env",
        lambda root: {"VSDD_EVENTS_DIR": str(tmp_path / "elsewhere" / "events")},
    )
    root = _scratch_repo(tmp_path)
    before = _project_files(root)
    _write(root, "events/2026-12-08.jsonl", "{}\n")
    assert _project_files(root) != before
