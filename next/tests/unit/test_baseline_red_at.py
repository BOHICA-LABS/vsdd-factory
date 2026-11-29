"""Red at a recorded commit (the widen plan's 3.6, D10, R4; 5.2 (1))."""

from pathlib import Path

from tests.unit import gate_project
from tests.unit.gate_project import STORY
from tests.unit.test_gate_green import green_ready
from vsdd.gates.gate_red import measure
from vsdd.gates.jobs import job_key
from vsdd.state.gate_evidence import evidence_read, evidence_dir


def _red(tmp_path, *, name="proj"):
    root, run, env, red = green_ready(tmp_path, name=name)
    head = red["sha"]
    return root, run, env, head


def test_at_restores(tmp_path):
    """O6: a red record lost after implementation commits is restored by a
    measure at its commit (D10)."""
    root, run, env, red_head = _red(tmp_path)
    record = evidence_read(root, STORY, "red", red_head)
    assert record is not None and record["passed"] is True
    gate_project.commit_story(root, {"notes/moved.txt": "the head moves\n"}, "the fix")
    evidence_dir(root, STORY).joinpath(f"red.{red_head[:12]}.json").unlink()

    result = measure(root, STORY, run, wait=180, at=red_head)
    assert result["ok"] is True and result["passed"] is True, result.get("failures")
    assert result["sha"] == red_head
    restored = evidence_read(root, STORY, "red", red_head)
    assert restored is not None and restored["passed"] is True
    assert restored.get("frozen"), "the restored record freezes the new tests"


def test_at_cached(tmp_path):
    """A passing record at the commit is returned unmeasured (3.6)."""
    root, run, env, red_head = _red(tmp_path)
    first = measure(root, STORY, run, wait=180, at=red_head)
    assert first["passed"] is True and first["sha"] == red_head
    stamp = evidence_dir(root, STORY) / f"red.{red_head[:12]}.json"
    before = stamp.read_text()
    gate_project.commit_story(root, {"notes/moved.txt": "the head moves\n"}, "the fix")
    second = measure(root, STORY, run, wait=180, at=red_head)
    assert second["passed"] is True and second["sha"] == red_head
    assert stamp.read_text() == before  # returned unmeasured: the record stands


def test_at_refused(tmp_path):
    """R4: a commit not between the base and the head; `--at` with
    `--refreeze`; a name that names no commit."""
    root, run, env, red_head = _red(tmp_path)
    base = (closure_base(root))
    gate_project.commit_story(root, {"notes/moved.txt": "the head moves\n"}, "the fix")
    head = gate_project.worktree_of(root, STORY)
    head_sha = _git(head, "rev-parse", "HEAD")

    result = measure(root, STORY, run, wait=60, at="../x")
    assert result["ok"] is False and "names no commit" in result["error"]

    result = measure(root, STORY, run, wait=60, at=red_head, refreeze=True)
    assert result["ok"] is False and "refreeze" in result["error"]

    result = measure(root, STORY, run, wait=60, at="develop")
    assert result["ok"] is False and "not between" in result["error"]

    result = measure(root, STORY, run, wait=60, at=base)
    assert result["ok"] is False and "not between" in result["error"]

    result = measure(root, STORY, run, wait=60, at=head_sha[:12])
    assert result["ok"] is True and result["sha"] == head_sha  # the head: as built

    # a commit before the base, and one on another branch, are refused (R4)
    before_base = _git(root, "rev-parse", f"{base}~1")
    result = measure(root, STORY, run, wait=60, at=before_base)
    assert result["ok"] is False and "not between" in result["error"]

    _git(root, "checkout", "-q", "-b", "side-branch")
    _git(root, "commit", "-q", "--allow-empty", "-m", "off the story's branch")
    side = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-q", "develop")
    result = measure(root, STORY, run, wait=60, at=side)
    assert result["ok"] is False and "not between" in result["error"]


def closure_base(root):
    from vsdd.state.cycles import closures_list, cycles_open
    for cycle in [r["id"] for r in cycles_open(root)]:
        for closure in closures_list(root, cycle):
            if closure.get("subject") == STORY:
                return closure["delivery"]["base"]
    raise AssertionError("no story closure")


def test_at_refreeze_commit(tmp_path):
    """D10: at a commit whose tests pass the red rule fails and nothing is
    written."""
    root, run, env, red_head = _red(tmp_path)
    gate_project.commit_story(root, {"notes/moved.txt": "the head moves\n"}, "the fix")
    fixed = gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED + "\n"},
                                      "another commit, tests still passing")
    result = measure(root, STORY, run, wait=180, at=fixed)
    assert result["ok"] is True and result["passed"] is False
    written = evidence_read(root, STORY, "red", fixed)
    assert written is not None and written["passed"] is False
    assert not written.get("frozen")  # nothing was frozen at the passing commit


def test_at_red_gate_only(tmp_path):
    """`at` restores a red record: another gate refuses it, and the pending
    answer names no command line a caller cannot run (the review's
    finding 16 parts 1 and 3)."""
    root, run, env, red_head = _red(tmp_path)
    from vsdd.gates import gatelib
    from vsdd.gates.gatelib import _measure_at
    import inspect

    result = gatelib.measure(root, STORY, run, gate="green", wait=60, at=red_head)
    assert result["ok"] is False and "--at" in result["error"]

    # the retry text of a measure at a commit names no unregistered command
    source = inspect.getsource(_measure_at)
    assert "vsdd gate red --at" not in source


def test_killed(tmp_path):
    """5.2 (1): a kill while measuring leaves `.worktrees/_tmp-red-<key>`;
    the next measure at that key removes it first."""
    root, run, env, red_head = _red(tmp_path)
    key = job_key(f"gate red --at {red_head}", STORY, red_head)
    stale = Path(root) / ".worktrees" / f"_tmp-red-{key}"
    _git(root, "worktree", "add", "--detach", str(stale), red_head)

    gate_project.commit_story(root, {"notes/moved.txt": "the head moves\n"}, "the fix")
    evidence_dir(root, STORY).joinpath(f"red.{red_head[:12]}.json").unlink()
    result = measure(root, STORY, run, wait=180, at=red_head)
    assert result["ok"] is True and result["passed"] is True, result.get("failures")
    assert not stale.exists()


def _git(tree, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()
