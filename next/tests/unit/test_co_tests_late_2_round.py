"""The late close-out round co-tests-late-2's own tests: the mount repairs
through the real git calls with the answers plan widen/wave-2/status.md
section 7 gives (finding WR-status-10, tf::mount), the runs repair's
29-day case (B14), and the round's own table of breaks, whose ``old`` texts
stand exactly once in their files.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import cli  # noqa: E402

from tests.tree import tree_path  # noqa: E402
from vsdd.state import status_fix  # noqa: E402
from vsdd.state.mount import detect  # noqa: E402

_REMEDY = "mv .factory .factory.old && git worktree prune && vsdd init"


def _fix(root, *args):
    return cli(root, "status", "--fix", "--json", *args)


def test_pointer_deleted_is_mounted_again(tmp_path):
    """tf::mount, the pointer deleted: ``--fix`` answers ``ready`` with
    ``mount: done`` and the state directory is mounted again (plan section
    7; the old test patched ``mount_state`` instead of running git)."""
    import test_status_fix as tf

    root = tf._mounted(tmp_path, "pointer")
    (root / ".factory" / ".git").unlink()
    assert detect(root) == "partial"
    code, data, err = _fix(root)
    assert code == 0, err
    rows = {row["id"]: row for row in data["repairs"]}
    assert rows["mount"]["state"] == "done", rows["mount"]
    assert detect(root) == "ready"


def test_repository_moved_is_mounted_again(tmp_path):
    """tf::mount, the repository moved: the registration points at the old
    place; ``git worktree repair`` writes it back and ``--fix`` answers
    ``ready`` (plan section 7, project 4)."""
    import test_status_fix as tf

    home = tmp_path / "moved"
    root = tf._mounted(home, "proj")
    new_home = tmp_path / "relocated"
    shutil.move(str(home), str(new_home))
    root = new_home / "proj"
    assert detect(root) == "partial"
    code, data, err = _fix(root)
    assert code == 0, err
    rows = {row["id"]: row for row in data["repairs"]}
    assert rows["mount"]["state"] == "done", rows["mount"]
    assert detect(root) == "ready"


def test_interrupted_mount_is_mounted_again(tmp_path):
    """tf::mount, the interrupted mount: a ``.factory`` holding only its own
    ``.git`` pointer is cleared and mounted again — ``ready`` (plan section
    7; D11 sends the command's ``--fix`` to the unmounted refusal, so the
    repair is asked directly, as the unit's own test does)
    (B28: the exit code trusted fails this test)."""
    import test_status_fix as tf

    root = tf._mounted(tmp_path, "interrupted")
    state = root / ".factory"
    for entry in list(state.iterdir()):
        if entry.name == ".git":
            continue
        if entry.is_dir():
            shutil.rmtree(entry)
        else:
            entry.unlink()
    assert sorted(entry.name for entry in state.iterdir()) == [".git"]
    answer = status_fix.repair_mount(root, {"condition": "partial"})
    assert answer["state"] == "done", answer
    assert detect(root) == "ready"


def test_mount_on_another_branch_fails_with_the_printed_remedy(tmp_path):
    """tf::mount, another branch: ``failed`` with the terminal remedy of 3.2,
    the rest of the table skipped (D11, plan 5.2); the remedy run as printed
    brings the project back to ``ready`` and keeps this machine's run
    records (B28: the exit code trusted fails this test)."""
    import test_status_fix as tf

    root = tf._mounted(tmp_path, "other-branch")
    # a run record of this machine: the copy of the remedy keeps it
    run_id = tf._open_run(root)
    subprocess.run(
        ["git", "-C", ".factory", "checkout", "-qb", "someone-elses-work"],
        cwd=root, check=True, capture_output=True,
    )
    assert detect(root) == "partial"
    code, data, err = _fix(root)
    assert code == 1, err
    assert data["error"], data
    rows = {row["id"]: row for row in data["repairs"]}
    assert rows["mount"]["state"] == "failed", rows["mount"]
    assert _REMEDY in rows["mount"]["detail"], rows["mount"]
    assert "vsdd status --fix in your own terminal" in rows["mount"]["detail"]
    assert rows["lock"]["state"] == "skipped", rows["lock"]

    # the remedy of 3.2, run as printed: mv, prune, vsdd init, then the
    # copy that keeps this machine's run records
    subprocess.run(["mv", ".factory", ".factory.old"], cwd=root, check=True,
                   capture_output=True)
    subprocess.run(["git", "worktree", "prune"], cwd=root, check=True,
                   capture_output=True)
    init_code, _data, init_err = cli(root, "init")
    assert init_code == 0, init_err
    subprocess.run(["sh", "-c", "mkdir -p .factory/local && cp -a .factory.old/local/. .factory/local/"],
                   cwd=root, check=True, capture_output=True)
    assert detect(root) == "ready"
    assert (root / ".factory" / "local" / "runs" / run_id / "run.json").is_file()


def test_a_refused_repair_is_finished_by_status_fix_in_your_own_terminal(
    tmp_path, monkeypatch
):
    """tf::mount, the second remedy of 3.2: the Bash sandbox refuses the
    repair's write — ``--fix`` answers ``failed`` and its detail carries the
    sentence that sends the person to their own terminal; run there (the
    monkeypatch undone), the same command finishes the mount: ``done`` and
    ``ready`` (plan 7's tf::mount row: both remedies of 3.2 work as
    printed)."""
    import test_status_fix as tf
    from vsdd.state import gitrun
    from vsdd.state import mount as mount_module

    root = tf._mounted(tmp_path, "sandbox")
    (root / ".factory" / ".git").unlink()
    assert detect(root) == "partial"

    real_git = gitrun.git

    def refused_git(cwd, *args, **kwargs):
        if "worktree" in args:
            raise gitrun.GitError("Operation not permitted", 1, "Operation not permitted")
        return real_git(cwd, *args, **kwargs)

    def refused_mount_state(*_args, **_kwargs):
        raise gitrun.GitError("Operation not permitted", 1, "Operation not permitted")

    monkeypatch.setattr(gitrun, "git", refused_git)
    monkeypatch.setattr(mount_module, "mount_state", refused_mount_state)
    code, data, err = _fix(root)
    assert code == 1, err
    rows = {row["id"]: row for row in data["repairs"]}
    assert rows["mount"]["state"] == "failed", rows["mount"]
    assert ("if the Bash sandbox refused the write, run vsdd status --fix in "
            "your own terminal") in rows["mount"]["detail"], rows["mount"]

    monkeypatch.undo()  # the person's own terminal: the writes go through
    code, data, err = _fix(root)
    assert code == 0, err
    rows = {row["id"]: row for row in data["repairs"]}
    assert rows["mount"]["state"] == "done", rows["mount"]
    assert detect(root) == "ready"


def test_pointer_and_admin_entry_gone_answers_failed(tmp_path):
    """tf::mount, the pointer and the admin entry both gone: a mount whose
    pointer and admin entry are both gone
    — ``git worktree repair`` exits 1 there (unable to locate the
    repository; the .git file broken), so no remount can run either, and
    the repair is judged by ``detect``, never by an exit code: the answer
    is ``failed`` with the printed terminal remedy. (Measured product
    question, recorded for the owner: plan section 7 words the
    pointer-deleted case ``ready``, and this case answers ``failed`` — the
    round changes no product line.)"""
    import test_status_fix as tf

    root = tf._mounted(tmp_path, "no-admin")
    (root / ".factory" / ".git").unlink()
    shutil.rmtree(root / ".git" / "worktrees" / "-factory")
    answer = status_fix.repair_mount(root, {"condition": "partial"})
    assert answer["state"] == "failed", answer
    assert _REMEDY in answer["detail"], answer
    assert detect(root) == "partial"


def test_runs_repair_keeps_a_young_ended_run(tmp_path):
    """tf::repairs, the 29-day case: a run ended 29 days ago is younger than
    the retention window and is kept, one ended 31 days ago goes (finding
    WR-status-10, B14: the runs retention window dropped answered ``kept``
    for no test before this one)."""
    import test_status_fix as tf

    root = tf._mounted(tmp_path, "young-runs")
    young = tf._open_run(root, age_seconds=int(29 * 86400))
    older = tf._open_run(root, age_seconds=int(31 * 86400))
    answer = status_fix.repair_runs(root, {"locks": []})
    assert answer["state"] == "done", answer
    names = {entry.name for entry in (root / ".factory" / "local" / "runs").iterdir()}
    assert young in names, (answer, names)
    assert older not in names, names


def test_my_breaks_table_rows_stand_exactly_once():
    """Each row of the round's own table of breaks: its file exists and its
    ``old`` text stands exactly once in it, so the breaks tool can apply
    every row."""
    table = json.loads(
        (Path(__file__).resolve().parent / "co_tests_late_2_breaks.json")
        .read_text(encoding="utf-8")
    )
    assert table, "no rows"
    for row in table:
        text = tree_path(row["file"]).read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, row["id"]
