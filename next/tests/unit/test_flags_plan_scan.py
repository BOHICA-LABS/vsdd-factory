"""The scanner at a commit (plan widen/wave-3/flags-plan.md 7, n1, n2):
``scan(rev=)`` reads what a checkout of that commit reads, over fact 1's
names and a non-UTF-8 file; a changed work tree file is read as committed;
the refusals of 5.1's last row. With ``rev`` the scan reads the commit's
files, never the checkout's tracked list (finding WR-flags-plan-F1-1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.unit import flags_plan_project as fp
from vsdd.flags import fill as FL
from vsdd.flags import scanner as SC
from vsdd.state.gitrun import GitError, git


def _repo(tmp_path: Path) -> tuple[Path, str, str]:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text('flag("a")\n', encoding="utf-8")
    (root / "src" / "sp ace" / "é").mkdir(parents=True)
    (root / "src" / "sp ace" / "é" / "b.py").write_text("x = 1\n", encoding="utf-8")
    (root / "src" / "link.py").symlink_to("a.py")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one")
    (root / "src" / "c.py").write_text('flag("b")\n', encoding="utf-8")
    (root / "tests" / "x.bin").parent.mkdir(parents=True, exist_ok=True)
    (root / "tests" / "x.bin").write_bytes(b"\xff\xfe flag raw \xff\n")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "two")
    head = git(root, "rev-parse", "HEAD")
    prev = git(root, "rev-parse", "HEAD~1")
    return root, head, prev


def test_n1_files_at_and_rev_scan(tmp_path):
    """``files_at`` answers the regular files of the commit, links none;
    ``scan(rev=)`` gives what a checkout of that commit gives."""
    root, head, prev = _repo(tmp_path)
    names = SC.files_at(root, head)
    assert "src/a.py" in names and "src/c.py" in names
    assert "src/sp ace/é/b.py" in names
    assert "src/link.py" not in names  # a link is no regular file
    assert SC.files_at(root, "") == []
    pattern = [r'flag\("(?P<key>\w+)"\)']
    found = SC.scan(root, names, pattern, rev=head)
    assert found.measured
    assert sorted((m.path, m.groups["key"]) for m in found.matches) == [
        ("src/a.py", "a"), ("src/c.py", "b")]
    # a file absent at the earlier commit is unreadable there, never silent
    earlier = SC.scan(root, ["src/a.py", "src/c.py"], pattern, rev=prev)
    assert ("src/c.py" in earlier.unreadable)
    assert [(m.path, m.groups["key"]) for m in earlier.matches] == [("src/a.py", "a")]


def test_n1_committed_bytes_not_the_work_tree(tmp_path):
    """A changed work tree file is read as committed."""
    root, head, _prev = _repo(tmp_path)
    (root / "src" / "a.py").write_text("flag(\"changed\")\n", encoding="utf-8")
    found = SC.scan(root, ["src/a.py"], [r'flag\("(?P<key>\w+)"\)'], rev=head)
    assert [(m.groups["key"]) for m in found.matches] == ["a"]


def test_n2_refusals(tmp_path):
    """5.1's last row: an unknown commit and no repository raise
    ``GitError`` from ``files_at`` and fail the scan unmeasured; a blob
    gone is one unreadable file."""
    root, head, _prev = _repo(tmp_path)
    with pytest.raises(GitError):
        SC.files_at(root, "nosuchrev")
    failed = SC.scan(root, ["src/a.py"], [r"x"], rev="nosuchrev")
    assert not failed.measured and failed.failed
    # a raw non-UTF-8 file at the commit scans as it stands
    found = SC.scan(root, ["tests/x.bin"], [r"flag"], rev=head)
    assert found.measured


def test_staged_file_leaves_the_fill_measured(tmp_path):
    """A source file staged but not committed is no fault of the scan at
    the head (finding WR-flags-plan-F1-1): the fill is not refused, and it
    records what the head holds."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # a source file staged in the checkout and absent at the head, before
    # the first fill: the scan runs and reads the head's files
    (root / "src" / "staged.py").write_text('x = flag("staged", 2)\n',
                                            encoding="utf-8")
    git(root, "add", "--", "src/staged.py")
    out = FL.fill(root)
    assert out["state"] == "filled", out
    assert "cannot measure" not in (out.get("error") or ""), out
    assert "wizard" in out["recorded"], out


def test_head_only_file_is_recorded(tmp_path):
    """A file the integration head holds and the parked checkout does not
    track is scanned all the same (finding WR-flags-plan-F1-1): its key is
    recorded, never silently short."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    assert fp.product(root, {"src/flags/base.py": 'x = flag("base", 0)\n'})
    head = fp.product(root, {"src/flags/late.py": 'x = flag("late", 1)\n'})
    assert head
    # park the checkout one commit back: ``late.py`` is neither in the
    # work tree nor in the checkout's ``ls-files`` any more, while the
    # integration head holds it
    git(root, "checkout", "-q", "HEAD~1")
    out = FL.fill(root)
    assert out["state"] == "filled", out
    assert "late" in out["recorded"], out


def test_choice_scan_fault_is_unmeasured(tmp_path, monkeypatch):
    """A fault of the scan the handler does not catch leaves F-CHOICE
    unmeasured with 'the scan cannot run' (widen-hub-gates-r2-C1-5):
    ``SCK.reads`` raising ``GitError`` answers the unmeasured finding, it
    does not escape the check."""
    from tests.unit.test_flags_plan_require import _root
    from vsdd.flags import plan_checks as PC
    from vsdd.flags import story_checks as SCK

    root = _root(tmp_path)
    assert fp.product(root, {"src/flags/base.py": 'x = flag("base", 0)\n'})

    def refusing(*args, **kwargs):
        raise GitError("the head does not read", 128, "stderr: no read")

    monkeypatch.setattr(SCK, "reads", refusing)
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:unmeasured")
               and "the scan cannot run" in str(one["title"])
               for one in outcome.findings), outcome.findings
    assert any("the scan cannot run" in str(line)
               for line in outcome.metrics["unmeasured"]), outcome.metrics
