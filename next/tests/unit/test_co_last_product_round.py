"""The round co-last-product: the cutover's ``plan`` leaves every index of
the project as it was (ORCH-321), and the import's emitter refuses a string
holding a line break instead of writing a block its own reader refuses
(co-spec-late-C1-9). The projects here are scratch repositories built with
real git under the test's own tmp_path; the installs record is a scratch
``CLAUDE_CONFIG_DIR``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit.test_release_tools_cutover import CU, project_of, record_of
from vsdd.frontmatter import split as fm_split
from vsdd.state.imports.emit import render


# ------------------------------------------------------------------ ORCH-321


def _snapshot(path):
    """The bytes and the mtime of one index file, both compared after."""
    return path.read_bytes(), path.stat().st_mtime_ns


def _linked_index(mount: Path) -> Path:
    """The index of a linked worktree, from the worktree's own ``.git``
    file: its ``gitdir: `` line names the administrative directory under
    the project's ``.git``, and the index sits beside it. Found this way,
    by what the mount itself says, and not by the worktree's name
    (co-last-product-C1-1)."""
    text = (mount / ".git").read_text(encoding="utf-8")
    line = next(line for line in text.splitlines() if line.startswith("gitdir: "))
    directory = Path(line[len("gitdir: "):].strip())
    if not directory.is_absolute():
        directory = mount / directory
    return directory / "index"


def test_plan_over_a_touched_project_leaves_the_indexes_as_they_were(
    tmp_path, monkeypatch, capsys
):
    """A ``plan`` over a project whose tracked file was touched, and over a
    story worktree whose tracked file was touched, leaves the bytes and the
    time of ``.git/index`` as they were, in the project and in the worktree
    (ORCH-321): the status reads take ``GIT_OPTIONAL_LOCKS=0`` and rewrite no
    index, so a session at work in the project never meets a taken
    ``index.lock`` from a read. The indexes the tool's status calls could
    refresh are the old state's mount ``.factory`` -- a linked worktree -- and
    each story worktree's; ``plan`` runs no status at the project's root, so
    the assertion on the project's own ``.git/index`` holds an index the tool
    never reads (co-last-product-C1-1)."""
    project = project_of(tmp_path, worktrees=("clean",))
    record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))

    project_index = project / ".git" / "index"
    worktree_index = project / ".git" / "worktrees" / "clean" / "index"
    mount_index = _linked_index(project / ".factory")
    before_project = _snapshot(project_index)
    before_worktree = _snapshot(worktree_index)
    before_mount = _snapshot(mount_index)

    # The tracked files' times change; the contents, and so the trees, do not.
    (project / "README.md").write_text("# scratch\n", encoding="utf-8")
    (project / ".worktrees" / "clean" / "started.md").write_text("# begun\n", encoding="utf-8")
    mount_state = project / ".factory" / "STATE.md"
    mount_state.write_text(mount_state.read_text(encoding="utf-8"), encoding="utf-8")

    assert CU.plan(as_json=True) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 1
    assert rows[0]["problems"] == []

    assert _snapshot(project_index) == before_project, (
        "plan's status reads rewrite the project's .git/index (ORCH-321)"
    )
    assert _snapshot(worktree_index) == before_worktree, (
        "plan's status reads rewrite the story worktree's index (ORCH-321)"
    )
    assert _snapshot(mount_index) == before_mount, (
        "plan's status reads rewrite the old state's mount's index (ORCH-321)"
    )


# -------------------------------------------------------- co-spec-late-C1-9


def test_render_refuses_a_string_holding_a_line_break():
    """A differential over the code points 0 to 0x2FFF, with 0xFEFF and
    0xFFFE, each in the three shapes ``c``, ``a+c+b`` and ``x+c``
    (co-spec-late-C1-9): ``render`` either refuses the value with
    ``ValueError`` or the block reads back to the value through
    ``vsdd.frontmatter.split``. Each of the ten boundaries of
    ``str.splitlines``, the reader's own splitter, must raise -- beside the
    line feed and the carriage return those are U+000B, U+000C, U+001C,
    U+001D, U+001E, U+0085, U+2028 and U+2029 -- and a plain string must
    still render."""
    boundaries = frozenset((0x0A, 0x0D, 0x0B, 0x0C, 0x1C, 0x1D, 0x1E, 0x85, 0x2028, 0x2029))
    for cp in (*range(0x2FFF + 1), 0xFEFF, 0xFFFE):
        for shape in (chr(cp), "a" + chr(cp) + "b", "x" + chr(cp)):
            if cp in boundaries:
                with pytest.raises(ValueError, match="line break"):
                    render({"k": shape}, ["k"])
            else:
                rendered = render({"k": shape}, ["k"])
                assert fm_split(rendered)[0] == {"k": shape}
    assert render({"k": "ab"}, ["k"]) == '---\nk: "ab"\n---\n'
