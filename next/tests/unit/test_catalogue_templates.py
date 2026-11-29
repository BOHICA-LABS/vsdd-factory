"""The skeletons against the registry rows (test 38; D11, topics/templates).

``skeleton_problems`` is empty while every skeleton lists its row's keys in
order, status first allowed, every other key empty, the required headings
each with one line under it, in at most 40 lines; and while no file in
``templates/`` is without a row.
"""

from __future__ import annotations

import shutil

from vsdd.policy import load as load_policy
from vsdd.state.catalogue import _plugin_root, skeleton_problems


def test_n38_the_skeletons_agree_with_the_rows():
    assert skeleton_problems() == []
    shipped = {
        row["template"]
        for row in load_policy("artifacts").values()
        if isinstance(row, dict) and row.get("template")
    }
    files = {p.name for p in (_plugin_root() / "templates").iterdir() if p.is_file()}
    assert shipped == files and len(shipped) == 26  # the flag's skeleton joined


def test_n38_a_deleted_key_is_named(tmp_path):
    scratch = tmp_path / "templates"
    scratch.mkdir()
    for path in (_plugin_root() / "templates").iterdir():
        if path.is_file():
            shutil.copy(path, scratch / path.name)
    story = scratch / "story.md"
    lines = story.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if not line.startswith("title:")]
    assert len(kept) < len(lines)
    story.write_text("\n".join(kept) + "\n", encoding="utf-8")
    problems = skeleton_problems(scratch)
    assert any("story" in problem and "title" in problem for problem in problems), problems


def test_n38_an_unowned_skeleton_file_is_named(tmp_path):
    scratch = tmp_path / "templates"
    scratch.mkdir()
    (scratch / "stranger.md").write_text("---\nx: 1\n---\n", encoding="utf-8")
    problems = skeleton_problems(scratch)
    assert any("stranger.md" in problem for problem in problems)


def test_n38_a_status_that_is_not_the_first_allowed_value(tmp_path):
    """D11: the skeleton's status holds the first allowed value of the row's
    list, or is empty for an untyped cell (a widening finding: contract.md
    with `status: retired` passed unnoticed)."""
    scratch = tmp_path / "templates"
    scratch.mkdir()
    for path in (_plugin_root() / "templates").iterdir():
        if path.is_file():
            shutil.copy(path, scratch / path.name)
    contract = scratch / "contract.md"
    contract.write_text(
        contract.read_text(encoding="utf-8").replace("status: draft", "status: retired"),
        encoding="utf-8",
    )
    problems = skeleton_problems(scratch)
    assert any("contract" in problem and "retired" in problem for problem in problems), problems
    # an untyped status cell holds no value either
    prd = scratch / "prd.md"
    prd.write_text(
        prd.read_text(encoding="utf-8").replace("status: ", "status: draft", 1),
        encoding="utf-8",
    )
    problems = skeleton_problems(scratch)
    assert any("prd" in problem and "draft" in problem for problem in problems), problems
