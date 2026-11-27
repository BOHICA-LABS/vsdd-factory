"""The idea-registry tests: ``idea register`` and ``apply_selection``
(plan 7, tests ``g``)."""

from __future__ import annotations

import fcntl
import json
import os
import random

import pytest

from vsdd.state import registers
from vsdd.state.store import StoreCorrupt, StoreRefused

from .test_registers_ideas_support import (
    enc_object,
    held_flush_lock,
    project,
    vsdd,
)


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def candidate(title="Seed idea", score=3, summary="A summary."):
    return {"title": title, "summary": summary, "score": score}


def _write_idea(root, ident, title, status, decided="2026-11-01"):
    text = registers.render_frontmatter(
        [
            ("id", ident),
            ("title", title),
            ("status", status),
            ("score", "2.50"),
            ("decided", decided),
        ]
    )
    path = root / ".factory/ideas" / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------ rule examples ---


def test_rule_examples(tmp_path):
    """The worked examples, answered by hand from idea-register.md
    (g::rule_examples)."""
    root = project(tmp_path)
    config = _config(root)

    made = registers.register_ideas(root, [candidate("Fresh idea")], config=config)
    assert made["registered"] == 1
    assert made["ideas"][0]["id"] == "ID-001"
    assert made["ideas"][0]["status"] == "proposed"
    assert made["ideas"][0]["outcome"] == "registered"

    # Held ideas in every status that matters.
    _write_idea(root, "ID-001", "Dark mode", "proposed")
    _write_idea(root, "ID-002", "SSO", "pursue")
    _write_idea(root, "ID-003", "Offline sync", "rejected")
    _write_idea(root, "ID-004", "Audit log", "deferred")

    made = registers.register_ideas(
        root,
        [
            candidate("dark  MODE!"),
            candidate("SSO"),
            candidate("offline sync"),
            candidate("audit log"),
            candidate("Dark mode for admins"),
        ],
        config=config,
    )
    rows = made["ideas"]
    assert [row["outcome"] for row in rows] == [
        "duplicate",
        "duplicate",
        "cooldown",
        "cooldown",
        "registered",
    ]
    assert [row["id"] for row in rows] == [
        "ID-001",
        "ID-002",
        "ID-003",
        "ID-004",
        "ID-005",
    ]
    assert (made["registered"], made["duplicates"], made["cooldown"]) == (1, 2, 2)

    # One key twice in a call: the second is a duplicate with the first's id.
    made = registers.register_ideas(
        root, [candidate("Twice in a call"), candidate("twice in a CALL")], config=config
    )
    assert made["ideas"][0]["id"] == "ID-006"
    assert made["ideas"][1]["outcome"] == "duplicate"
    assert made["ideas"][1]["id"] == "ID-006"

    # The next id is the highest plus one; a gap is never filled.
    _write_idea(root, "ID-007", "Gap filler", "proposed")
    made = registers.register_ideas(root, [candidate("After the gap")], config=config)
    assert made["ideas"][0]["id"] == "ID-008"
    _write_idea(root, "ID-999", "Near the top", "proposed")
    made = registers.register_ideas(root, [candidate("Past the top")], config=config)
    assert made["ideas"][0]["id"] == "ID-1000"


# ------------------------------------------------------ grammar differential ---


def _own_checker(cand) -> bool:
    """The candidate grammar, written out on its own (the second checker),
    the rendered frontmatter line capped at 200 characters as D3 spells it."""
    import math

    if not isinstance(cand, dict) or set(cand) != {"title", "summary", "score"}:
        return False
    title = cand["title"]
    if not isinstance(title, str):
        return False
    trimmed = title.strip()
    if not (1 <= len(trimmed) <= 150):
        return False
    if any(not ch.isprintable() for ch in trimmed):
        return False
    if chr(0x2028) in trimmed or chr(0x2029) in trimmed:
        return False
    if not any(ch.isalnum() for ch in trimmed):
        return False
    if not isinstance(cand["summary"], str):
        return False
    score = cand["score"]
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        return False
    try:
        as_float = float(score)
    except (OverflowError, ValueError):
        return False
    if not (math.isfinite(as_float) and score >= 0):
        return False
    # The rendered lines the writer would give (the score is stored as
    # f"{score:.2f}"); the title is measured trimmed, as it is stored.
    escaped = trimmed.replace("\\", "\\\\").replace('"', '\\"')
    if len(f'title: "{escaped}"') > 200:
        return False
    if len(f'score: "{as_float:.2f}"') > 200:
        return False
    return True


def test_grammar_differential(tmp_path):
    """2,000 seeded candidates: the command and the second checker agree
    (g::grammar_differential)."""
    root = project(tmp_path)
    config = _config(root)
    rng = random.Random(11)
    corruptions = [
        lambda c: {"odd": 1},
        lambda c: {**c, "extra": 1},
        lambda c: {k: c[k] for k in ("title", "summary")},
        lambda c: {**c, "title": ""},
        lambda c: {**c, "title": "x" * 151},
        lambda c: {**c, "title": f"tabbed{chr(9)}title"},
        lambda c: {**c, "title": f"sepped{chr(0x2028)}title"},
        lambda c: {**c, "title": "***"},
        lambda c: {**c, "title": 42},
        lambda c: {**c, "summary": 9},
        lambda c: {**c, "score": -1},
        lambda c: {**c, "score": "3"},
        lambda c: {**c, "score": None},
        lambda c: {**c, "score": True},
        lambda c: {**c, "score": float("inf")},
        "object",
        7,
        [],
    ]
    bad = 0
    for index in range(2000):
        if rng.random() < 0.5 or index < 20:
            cand = candidate(summary=f"Séeéd {index}", score=rng.choice([0, 2, 3.5, 1000.25]))
        else:
            build = rng.choice(corruptions)
            cand = build(candidate(summary=f"Séeéd {index}", score=3)) if callable(build) else build
        expected_valid = _own_checker(cand)
        if expected_valid:
            result = registers.register_ideas(root, [cand], config=config)
            assert result["ok"], (index, result)
        else:
            with pytest.raises(StoreRefused) as excinfo:
                registers.register_ideas(root, [cand], config=config)
            assert excinfo.value.code == "bad_candidate"
            bad += 1
    assert bad > 700

    # The grammar over the JSON texts themselves: a key given twice is hidden
    # by json.loads unless the reader refuses it.
    from vsdd.cli.dispatch import Refuse
    from vsdd.state.cmd_idea import _candidates

    with pytest.raises(Refuse) as excinfo:
        _candidates(
            ['{"title": "First title", "title": "Second title", "summary": "s", "score": 1}']
        )
    assert "repeats the key" in str(excinfo.value)
    assert _candidates(['{"title": "Once", "summary": "s", "score": 1}']) == [
        {"title": "Once", "summary": "s", "score": 1}
    ]

    # Candidates travelling as JSON text through the reader the command
    # really uses: the second checker and the command agree, and a refusal is
    # ``bad_candidate`` (break: drop the rendered-line guard, which then
    # refuses with bad_text inside the lock).
    def agrees(obj):
        (parsed,) = _candidates([json.dumps(obj)])
        if _own_checker(parsed):
            made = registers.register_ideas(root, [parsed], config=config)
            assert made["ok"], (obj, made)
            row = made["ideas"][0]
            assert row["title"] == parsed["title"].strip(), obj
            return row
        with pytest.raises(StoreRefused) as excinfo:
            registers.register_ideas(root, [parsed], config=config)
        assert excinfo.value.code == "bad_candidate", obj
        return None

    # A score float() cannot carry is bad_candidate before the lock, not an
    # internal error inside it; a finite score whose rendered line would
    # pass 200 characters; a title over the cap only once its quotes or
    # backslashes are rendered ('a"' * 75 renders 234 characters).
    assert agrees({"title": "Huge score", "summary": "s", "score": 10**400}) is None
    assert agrees({"title": "Wide score", "summary": "s", "score": 1e200}) is None
    assert agrees({"title": '"' * 150, "summary": "s", "score": 1}) is None
    assert agrees({"title": 'a"' * 75, "summary": "s", "score": 1}) is None
    assert agrees({"title": "a\\" * 75, "summary": "s", "score": 1}) is None
    assert agrees({"title": 'a"' * 63, "summary": "s", "score": 1}) is not None
    assert agrees({"title": "a\\" * 63, "summary": "s", "score": 1}) is not None

    # The line is measured on the stored (trimmed) title: padded to 250
    # characters it renders 159 once trimmed (break: measure the untrimmed
    # title, 259, and refuse).
    padded_row = agrees({"title": "p" * 150 + " " * 100, "summary": "s", "score": 1})
    padded_line = next(
        line
        for line in (root / padded_row["path"]).read_text(encoding="utf-8").splitlines()
        if line.startswith("title:")
    )
    assert len(padded_line) == 159, len(padded_line)

    # An accepted padded title is stored trimmed.
    made = registers.register_ideas(root, [candidate("   Padded title   ")], config=config)
    assert made["ideas"][0]["title"] == "Padded title"
    stored = (root / ".factory/ideas" / f"{made['ideas'][0]['id']}.md").read_text(encoding="utf-8")
    assert 'title: "Padded title"' in stored


# ---------------------------------------------------------------- the paths ---


def test_register_paths(tmp_path):
    """3.4 on every path: keys, types; the ``busy`` remedy (g::register_paths)."""
    root = project(tmp_path)
    config = _config(root)

    made = registers.register_ideas(root, [candidate("Registered idea")], config=config)
    assert set(made) == {
        "ok", "code", "ideas", "registered", "duplicates", "cooldown", "problems", "error",
    }
    row = made["ideas"][0]
    assert set(row) == {"title", "id", "status", "outcome", "path"}
    assert made["ok"] and made["code"] == "" and made["error"] == ""
    assert made["problems"] == []

    # The candidate's summary is the body of the stored file (break: drop it).
    stored = (root / ".factory/ideas/ID-001.md").read_text(encoding="utf-8")
    assert stored.endswith("A summary.\n")

    with held_flush_lock(root):
        busy = registers.register_ideas(root, [candidate("Busy idea")], config=config, wait=0.2)
    assert set(busy) == {
        "ok", "code", "ideas", "registered", "duplicates", "cooldown", "problems", "error",
    }
    assert busy["code"] == "busy" and not busy["ok"]
    assert busy["error"] == "another vsdd command is writing state; run the same command again"
    remedy = registers.register_ideas(root, [candidate("Busy idea")], config=config)
    assert remedy["ok"]

    def fake_problem(rel, text, config, **kwargs):
        from vsdd.state.artifacts import Problem

        return [Problem(rel, "size_cap", "stood in", "error")]

    original_check = registers.check_text
    registers.check_text = fake_problem
    try:
        invalid = registers.register_ideas(root, [candidate("Invalid idea")], config=config)
    finally:
        registers.check_text = original_check
    assert invalid["code"] == "artifact_invalid" and invalid["ideas"] == []
    assert not (root / ".factory/ideas/ID-003.md").exists()

    def wrong_classes(path, holder, where=None, plugin_root=""):
        return ("elsewhere",)

    original_classes = registers.classes_of
    registers.classes_of = wrong_classes
    try:
        displaced = registers.register_ideas(root, [candidate("Displaced")], config=config)
    finally:
        registers.classes_of = original_classes
    assert displaced["code"] == "not_owned" and not displaced["ok"]
    assert not (root / ".factory/ideas/ID-003.md").exists()


def test_register_exits_through_dispatcher(tmp_path):
    root = project(tmp_path)
    uri = enc_object(candidate("Through the dispatcher"))
    code, payload, _err = vsdd(root, "idea", "register", "--idea-uri", uri)
    assert (code, payload["ok"], payload["registered"]) == (0, True, 1)

    # A candidate outside the grammar: exit 2, nothing written.
    bad = enc_object({"title": "***", "summary": "", "score": 1})
    code, payload, _err = vsdd(root, "idea", "register", "--idea-uri", bad)
    assert code == 2
    assert set(payload) == {"ok", "error"}

    # A score too large for float: exit 2 before the lock, not an internal
    # error inside it.
    big = enc_object({"title": "Big score", "summary": "s", "score": 10**400})
    code, payload, _err = vsdd(root, "idea", "register", "--idea-uri", big)
    assert code == 2
    assert set(payload) == {"ok", "error"}
    assert not (root / ".factory/ideas/ID-002.md").exists()

    # No candidates at all: argparse refuses with exit 2.
    code, payload, _err = vsdd(root, "idea", "register")
    assert code == 2


def test_corrupt_registry(tmp_path):
    """A valid registry registers; a broken idea file is exit 2 naming it,
    and nothing is written (g::corrupt_registry)."""
    root = project(tmp_path)
    config = _config(root)
    registers.register_ideas(root, [candidate("Known idea")], config=config)

    made = registers.register_ideas(root, [candidate("Another idea")], config=config)
    assert made["ok"]

    (root / ".factory/ideas/ID-002.md").write_text("---\nbroken: [\n", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as excinfo:
        registers.register_ideas(root, [candidate("Third idea")], config=config)
    assert "ID-002" in str(excinfo.value)
    assert not (root / ".factory/ideas/ID-003.md").exists()

    code, payload, _err = vsdd(
        root, "idea", "register", "--idea-uri", enc_object(candidate("Third idea"))
    )
    assert code == 2
    assert not (root / ".factory/ideas/ID-003.md").exists()


def test_reads_under_lock(tmp_path, monkeypatch):
    """``ideas`` is called with ``flush.lock`` held (g::reads_under_lock)."""
    root = project(tmp_path)
    observations = []
    real_ideas = registers.ideas

    def probing(project_obj):
        lock_file = root / ".factory/local/flush.lock"
        fd = os.open(lock_file, os.O_RDWR | os.O_CREAT)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            observations.append(False)
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            observations.append(True)
        finally:
            os.close(fd)
        return real_ideas(project_obj)

    monkeypatch.setattr(registers, "ideas", probing)
    registers.register_ideas(root, [candidate("Probed")], config=_config(root))
    assert observations == [True]


def test_kill_between_writes(tmp_path, monkeypatch):
    """``write_via_tmp`` fails on file 2: file 1 is whole; the rerun returns
    it as ``duplicate`` with its id and writes the rest (g::kill_between_writes)."""
    root = project(tmp_path)
    config = _config(root)
    real_write = registers.write_via_tmp
    calls = {"n": 0}

    def flaky(path, data):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("killed between writes")
        return real_write(path, data)

    monkeypatch.setattr(registers, "write_via_tmp", flaky)
    with pytest.raises(RuntimeError):
        registers.register_ideas(
            root, [candidate("First of two"), candidate("Second of two")], config=config
        )

    rows = registers.ideas(root)
    assert [(row["id"], row["title"]) for row in rows] == [("ID-001", "First of two")]

    monkeypatch.setattr(registers, "write_via_tmp", real_write)
    result = registers.register_ideas(
        root, [candidate("First of two"), candidate("Second of two")], config=config
    )
    assert result["ideas"][0]["outcome"] == "duplicate"
    assert result["ideas"][0]["id"] == "ID-001"
    assert result["ideas"][1]["outcome"] == "registered"
    assert result["ideas"][1]["id"] == "ID-002"
    assert result["duplicates"] == 1 and result["registered"] == 1


# --------------------------------------------------------- table ties (4) ---


def test_table_ties(tmp_path):
    """The ties of section 4: the select keys are the decision's keys; the
    statuses and cool-down are statuses of the ``[idea]`` row; DELETABLE
    names classes of classes.toml (g::table_ties)."""
    from vsdd.policy import load as load_policy
    from vsdd.state.artifacts import registry
    from vsdd.state.decisions import KINDS

    choice_keys = KINDS["ideas"]["approved"][0].keys
    assert set(registers.SELECTION_STATUS) == set(choice_keys)
    statuses = {str(value) for value in registry().kinds["idea"].fm_spec["status"]}
    assert set(registers.SELECTION_STATUS.values()) <= statuses
    assert set(registers.COOLDOWN) <= statuses
    assert set(registers.DELETABLE) <= set(load_policy("classes"))


# -------------------------------------------------------- apply_selection ---


def test_apply_selection(tmp_path, monkeypatch):
    """``pursue=ID-001,ID-003 reject=ID-002`` sets three statuses and
    ``decided``; a rerun changes nothing, also after a write failed on file 2;
    refusals change nothing (g::apply_selection)."""
    root = project(tmp_path)
    config = _config(root)
    registers.register_ideas(
        root,
        [candidate(f"Apply idea {n}") for n in (1, 2, 3)],
        config=config,
    )
    decided = "2026-11-26"

    result = registers.apply_selection(
        root, {"pursue": "ID-001,ID-003", "reject": "ID-002"}, decided, config=config
    )
    assert set(result) == {"ok", "code", "changed", "unchanged", "problems", "error"}
    assert (result["ok"], result["changed"], result["unchanged"]) == (True, 3, 0)
    rows = {row["id"]: row for row in registers.ideas(root)}
    assert [rows["ID-001"]["status"], rows["ID-002"]["status"], rows["ID-003"]["status"]] == [
        "pursue",
        "rejected",
        "pursue",
    ]
    assert all(row["decided"] == decided for row in rows.values())

    # The summary body survives a status change (break: rebuild from the
    # frontmatter only).
    assert (root / ".factory/ideas/ID-001.md").read_text(encoding="utf-8").endswith("A summary.\n")

    again = registers.apply_selection(
        root, {"pursue": "ID-001,ID-003", "reject": "ID-002"}, decided, config=config
    )
    assert (again["changed"], again["unchanged"]) == (0, 3)

    # A write that fails on file 2 of 2: the rerun finishes it.
    real_write = registers.write_via_tmp
    calls = {"n": 0}

    def flaky(path, data):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("killed between writes")
        return real_write(path, data)

    _write_idea(root, "ID-004", "Apply idea 4", "proposed")
    monkeypatch.setattr(registers, "write_via_tmp", flaky)
    with pytest.raises(RuntimeError):
        registers.apply_selection(root, {"reject": "ID-001,ID-004"}, decided, config=config)
    monkeypatch.setattr(registers, "write_via_tmp", real_write)
    healed = registers.apply_selection(root, {"reject": "ID-001,ID-004"}, decided, config=config)
    assert healed["changed"] >= 1
    rows = {row["id"]: row for row in registers.ideas(root)}
    assert rows["ID-004"]["status"] == "rejected"
    assert rows["ID-004"]["decided"] == decided

    # Unknown id.
    with pytest.raises(StoreRefused) as excinfo:
        registers.apply_selection(root, {"pursue": "ID-999"}, decided, config=config)
    assert excinfo.value.code == "unknown_idea"

    # One id in two lists.
    with pytest.raises(StoreRefused) as excinfo:
        registers.apply_selection(
            root, {"pursue": "ID-001", "reject": "ID-001"}, decided, config=config
        )
    assert excinfo.value.code == "duplicate_id"

    # A key outside the decision's keys.
    with pytest.raises(StoreRefused) as excinfo:
        registers.apply_selection(root, {"drop": "ID-001"}, decided, config=config)
    assert excinfo.value.code == "bad_selection"

    # A settled date that satisfies the shape but is no date: refused before
    # any write, and nothing changed.
    snapshot = (root / ".factory/ideas/ID-001.md").read_bytes()
    for bad_date in ("2026-13-45", "\u0662\u0660\u0662\u0666-\u0661\u0661-\u0662\u0666"):  # \d{4} in Arabic-Indic digits
        with pytest.raises(StoreRefused) as excinfo:
            registers.apply_selection(root, {"pursue": "ID-001"}, bad_date, config=config)
        assert excinfo.value.code == "bad_selection"
        assert (root / ".factory/ideas/ID-001.md").read_bytes() == snapshot

    # A refusal beside a valid id: nothing is written before all are
    # validated (break: write before all are validated).
    with pytest.raises(StoreRefused) as excinfo:
        registers.apply_selection(
            root, {"pursue": "ID-001", "reject": "ID-999"}, decided, config=config
        )
    assert excinfo.value.code == "unknown_idea"
    assert (root / ".factory/ideas/ID-001.md").read_bytes() == snapshot

    # An idea file without a score is refused, never repaired with 0.00.
    scoreless = root / ".factory/ideas/ID-006.md"
    scoreless.write_text(
        '---\nid: "ID-006"\ntitle: "Scoreless"\nstatus: "proposed"\n---\n', encoding="utf-8"
    )
    with pytest.raises(StoreRefused) as excinfo:
        registers.apply_selection(root, {"pursue": "ID-006"}, decided, config=config)
    assert excinfo.value.code == "bad_selection"
    assert "score" in str(excinfo.value)
    scoreless.unlink()

    # busy: the lock not had in time; artifact_invalid: a check stands in.
    with held_flush_lock(root):
        blocked = registers.apply_selection(
            root, {"pursue": "ID-001"}, decided, config=config, wait=0.2
        )
    assert blocked["code"] == "busy" and not blocked["ok"]

    from vsdd.state.artifacts import Problem

    def fake_problem(rel, text, config, **kwargs):
        return [Problem(rel, "size_cap", "stood in", "error")]

    original_check = registers.check_text
    registers.check_text = fake_problem
    try:
        invalid = registers.apply_selection(root, {"pursue": "ID-001"}, decided, config=config)
    finally:
        registers.check_text = original_check
    assert invalid["code"] == "artifact_invalid" and not invalid["ok"]

    # A linked idea file: refused, nothing changed. The link points at a
    # readable copy, so the registry itself still reads.
    copy = root / ".factory/local/copy-003.md"
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text((root / ".factory/ideas/ID-003.md").read_text(encoding="utf-8"), encoding="utf-8")
    os.remove(root / ".factory/ideas/ID-003.md")
    os.symlink(copy, root / ".factory/ideas/ID-003.md")
    copy_before = copy.read_bytes()
    displaced = registers.apply_selection(root, {"pursue": "ID-003"}, "2026-11-27", config=config)
    assert displaced["code"] == "not_owned" and not displaced["ok"]
    assert copy.read_bytes() == copy_before

    # The same refusal beside a valid id: ID-001 is untouched.
    mixed = registers.apply_selection(
        root, {"pursue": "ID-001", "reject": "ID-003"}, "2026-11-27", config=config
    )
    assert mixed["code"] == "not_owned" and not mixed["ok"]
    assert (root / ".factory/ideas/ID-001.md").read_bytes() == snapshot
    assert copy.read_bytes() == copy_before

    # A link inside the class itself: the leaf proof refuses, because the
    # write would replace the link (break: drop the is_symlink proof).
    inner = root / ".factory/ideas/sub/ID-005.md"
    inner.parent.mkdir(parents=True, exist_ok=True)
    inner.write_text(
        '---\nid: "ID-005"\ntitle: "Apply idea 5"\nstatus: "proposed"\nscore: "2.50"\n'
        "decided: 2026-11-01\n---\n",
        encoding="utf-8",
    )
    link = root / ".factory/ideas/ID-005.md"
    os.symlink(inner, link)
    inner_before = inner.read_bytes()
    through = registers.apply_selection(root, {"pursue": "ID-005"}, "2026-11-28", config=config)
    assert through["code"] == "not_a_file" and not through["ok"]
    assert inner.read_bytes() == inner_before
    assert link.is_symlink()
