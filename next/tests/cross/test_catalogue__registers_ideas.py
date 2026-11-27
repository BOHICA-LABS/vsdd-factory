"""The seams between ``catalogue`` (S1) and ``registers-ideas`` (S6): the
registry keeps accepting the registers' files, the research inputs are
committed, and ``vsdd new`` hands deferred items to ``vsdd defer add``
(promise P5 of wave-1/ORDER.md 6.1). This test first runs when
``registers-ideas`` is stacked on ``catalogue`` above seam 1; it uses no
stand-in in product code.
"""

from __future__ import annotations

import json
import subprocess

from ..unit.test_registers_ideas_support import enc_object, launch, project


def _status_of_state_tree(root) -> str:
    return subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=root / ".factory",
        capture_output=True,
        text=True,
    ).stdout


def _put(root, rel: str, text: str):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _json_text(payload) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _populate(root) -> None:
    code, payload, err = launch(
        root, "defer", "add", "--title", "Slow export", "--severity", "minor"
    )
    assert (code, payload["ok"]) == (0, True), err
    code, payload, err = launch(
        root,
        "idea",
        "register",
        "--idea-uri",
        enc_object({"title": "Brighter idea", "summary": "s", "score": 2}),
    )
    assert (code, payload["ok"]) == (0, True), err
    assert payload["registered"] == 1


def test_validate_and_list_read_the_registers(tmp_path):
    """Seam (c): ``vsdd validate``, ``list idea`` and ``list deferred-item``
    read the files this unit writes."""
    root = project(tmp_path)
    _populate(root)

    code, payload, err = launch(root, "validate")
    assert (code, payload["ok"]) == (0, True), err

    listing = launch(root, "list", "idea")
    assert listing[0] == 0, listing
    assert ".factory/ideas/ID-001.md" in _json_text(listing[1])

    listing = launch(root, "list", "deferred-item")
    assert listing[0] == 0, listing
    assert ".factory/deferred/slow-export.md" in _json_text(listing[1])


def test_id_cell_tie(tmp_path):
    """Seam (a): the ``[idea]`` id cell is ``^ID-(\\d{3,})$`` — the sequence
    grows a fourth digit past 999 and ID-1000 validates, while two digits fall
    below the cell's lower bound and validate reports as an error."""
    root = project(tmp_path)
    _put(
        root,
        ".factory/ideas/ID-1000.md",
        '---\nid: "ID-1000"\ntitle: "Late idea"\nstatus: "proposed"\nscore: "1.00"\n---\n',
    )
    code, payload, err = launch(root, "validate")
    assert (code, payload["ok"]) == (0, True), err

    _put(
        root,
        ".factory/ideas/ID-01.md",
        '---\nid: "ID-01"\ntitle: "Short id"\nstatus: "proposed"\nscore: "1.00"\n---\n',
    )
    code, payload, err = launch(root, "validate")
    assert (code, payload["ok"]) == (1, False), err
    assert [
        problem
        for problem in payload.get("problems", [])
        if problem["path"].endswith("ID-01.md")
    ], payload


def test_new_names_defer_add(tmp_path):
    """Seam (d): ``vsdd new deferred-item`` exits 2 naming ``vsdd defer add``;
    the add it names then writes the item."""
    root = project(tmp_path)
    code, payload, err = launch(root, "new", "deferred-item")
    assert code == 2
    message = err if err else _json_text(payload)
    assert "vsdd defer add" in message

    code, payload, err = launch(root, "defer", "add", "--title", "Named by new")
    assert (code, payload["ok"]) == (0, True), err
    assert (root / ".factory/deferred/named-by-new.md").exists()


def test_inputs_are_committed(tmp_path):
    """Seam (b): ``_outside`` takes ``.factory/research/inputs/**``: the
    collector's file is committed by flush, with no kind and no walls row.
    Runs the collector through ``bin/vsdd`` and the flush in process."""
    from vsdd.state.commits import flush

    from ..unit._repo import set_keys

    root = project(tmp_path)
    set_keys(root, "discover", source=[{"name": "feed", "command": "printf 'feedback\\n'"}])
    code, payload, err = launch(root, "discover", "collect")
    assert (code, payload["ok"], payload["state"]) == (0, True, "collected"), err
    stored = root / payload["files"][0]
    assert stored.exists()

    before = _status_of_state_tree(root)
    assert before.strip() != ""
    flush(root, "cross: the collected input")
    assert _status_of_state_tree(root).strip() == ""
    assert stored.exists()
