"""The round's own guard, one level under the pair-built proofs: the
combine's per-path decision over a merged ``factory.toml``, judged by the
flush's own check (T-COMBINE; finding ORCH-815).

One repository, three heads made by hand; no remote is involved. The
pair-built leg of the same rule is
``tests/unit/test_team_sync_combine.py::test_a_combined_factory_toml_that_does_not_load_diverges``.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from vsdd.state.sync_combine import CONFIG_BASENAME, decide, changed_between


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(root: Path, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD")


#: A schema-valid configuration whose two editable regions sit far apart:
#: the rule's table sits beside the top, the filler comments reach the
#: file's end, where the other edit lands.
BASE = (
    "schema = 1\n"
    "\n"
    "[hooks.rules.auto-allow]\n"
    "scope = \"core\"\n"
    + "".join(f"# filler {index}\n" for index in range(1, 9))
)
OURS_TABLE = "\n[hooks.rules.read-walls]\nscope = \"core\"\n"
OURS = BASE.replace("schema = 1\n", "schema = 1\n" + OURS_TABLE, 1)
THEIRS = BASE + "\n[hooks.rules.read-walls]\nscope = \"extended\"\n"


def _three_heads(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "c@test")
    _git(root, "config", "user.name", "C")
    (root / CONFIG_BASENAME).write_text(BASE, encoding="utf-8")
    base = _commit(root, "base")
    _git(root, "checkout", "-q", "-b", "ours", base)
    (root / CONFIG_BASENAME).write_text(OURS, encoding="utf-8")
    ours = _commit(root, "ours adds the rule beside the other")
    _git(root, "checkout", "-q", "-b", "theirs", base)
    (root / CONFIG_BASENAME).write_text(THEIRS, encoding="utf-8")
    theirs = _commit(root, "theirs adds the rule at the end")
    return root, base, ours, theirs


def _plan(root, base, ours, theirs):
    return decide(
        root,
        changed_between(root, base, ours),
        changed_between(root, base, theirs),
        ours_head=ours,
        theirs_head=theirs,
        base=base,
    )


def test_a_merged_factory_toml_that_does_not_load_diverges(tmp_path):
    """Both edits load; the merged text declares the rule's table twice and
    the flush's own check refuses it — the path is diverged, nothing is
    staged (T-COMBINE; finding ORCH-815)."""
    root, base, ours, theirs = _three_heads(tmp_path)
    plan = _plan(root, base, ours, theirs)
    assert {"path": CONFIG_BASENAME,
            "reason": "merged_factory_toml_does_not_load"} in plan.conflicts, plan.conflicts
    assert CONFIG_BASENAME not in plan.stage, plan.stage


def test_a_merged_factory_toml_that_loads_is_staged(tmp_path):
    """The bound's other side: a merge whose result loads is staged — the
    config-class path rides the ordinary text merge when the flush's own
    check passes on the merged text (finding ORCH-815)."""
    root, base, ours, theirs = _three_heads(tmp_path)
    _git(root, "checkout", "-q", "theirs")
    (root / CONFIG_BASENAME).write_text(
        BASE + "\n# a remark the merge carries\n", encoding="utf-8")
    theirs_remark = _commit(root, "theirs appends a remark")
    plan = _plan(root, base, ours, theirs_remark)
    assert not plan.conflicts, plan.conflicts
    assert CONFIG_BASENAME in plan.stage, plan.stage
