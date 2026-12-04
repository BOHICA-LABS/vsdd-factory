"""The pull request's sections (D9): the four Rollback forms, the Feature
flags row's counts from a real green record, off, the unreadable record and
the trailer last."""

from __future__ import annotations

from .flags_project import KEY, write_story
from .state_fixtures import CYCLE, make_project


def _on(root):
    path = root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    text += ("\n[flags]\nenabled = true\n"
             "runbook = \"docs/runbook.md\"\nkill_switch_seconds = 45\n"
             "[flags.approved]\ndecision = \"ADR-007\"\nsource = \"named\"\n")
    path.write_text(text, encoding="utf-8")


def _write_record(root, key=KEY, **front):
    from .flags_project import TEXT_RECORD

    rel = f".factory/stories/flags/{key}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEXT_RECORD.format(key=key, title='"The flag"',
                                       origin="inherited", story="S-7.01",
                                       **{}) if not front else
                    TEXT_RECORD.format(key=key, title='"The flag"',
                                       origin="inherited", story="S-7.01"),
                    encoding="utf-8")
    return rel


def _body(root, story="S-7.01"):
    from vsdd.delivery.pr import body

    return body(root, story)


def test_forms(tmp_path):
    """pr::forms — D9's four Rollback forms: the flag's kill-switch step
    before the revert, the runbook path and the seconds the config keys
    carry; the irreversible line; the removal's revert and the
    no-way-back line; a plain story's revert alone."""
    root = make_project(tmp_path)
    write_story(root, "S-7.01", flag=KEY)
    _write_record(root)
    _on(root)
    text = _body(root)
    assert "## Rollback" in text
    assert "Turn the flag checkout-v2 off as docs/runbook.md describes" in text
    assert '"Kill switch"' in text
    assert "within 45 seconds" in text
    assert text.index("Turn the flag") < text.index(
        "Revert the commit this pull request merges as.")

    # irreversible
    write_story(root, "S-7.02", flag=KEY)
    rel = root / ".factory/stories/E-7/S-7.02.md"
    rel.write_text(rel.read_text(encoding="utf-8").replace(
        "flag_change: \n", "flag_irreversible: the state is gone\n")
        .replace("flag_change: \"\"\n", "flag_irreversible: the state is gone\n"))
    text = _body(root, "S-7.02")
    assert "flag_irreversible" not in text  # the line, not the key name
    assert "Turn the flag checkout-v2 off" in text
    assert "the state is gone" in text

    # removal: the revert, and the no-way-back line
    write_story(root, "S-7.03", flag=KEY, flag_change="remove")
    text = _body(root, "S-7.03")
    assert "checkout-v2 is removed: turning it off is no way back" in text
    assert "Turn the flag checkout-v2 off" not in text


def test_exempt(tmp_path):
    """pr::exempt — the section for a story with ``flag_exempt`` and no
    flag carries the reason; a story with neither key gets no heading."""
    root = make_project(tmp_path)
    _on(root)
    write_story(root, "S-7.04", flag="")
    rel = root / ".factory/stories/E-7/S-7.04.md"
    rel.write_text(rel.read_text(encoding="utf-8").replace(
        "flag_change: \n", "flag_exempt: the launcher's own wiring\n")
        .replace("flag_change: \"\"\n", "flag_exempt: the launcher's own wiring\n"))
    text = _body(root, "S-7.04")
    assert "## Feature flags" in text
    assert "the story is exempt: the launcher's own wiring" in text

    # a story with neither flag nor flag_exempt: no heading while on
    write_story(root, "S-7.05", flag="")
    text = _body(root, "S-7.05")
    assert "## Rollback" in text
    assert "## Feature flags" not in text


def test_green_counts(tmp_path):
    """pr::counts — the counts of a real green record's ``metrics.flags``,
    written through the store's evidence writer for the story's worktree:
    the three states' passing tests, the moved tests and the on run
    (WR-flags-lifecycle-12)."""
    from vsdd.state import worktrees
    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import evidence_write
    from vsdd.state.store import git as run_git
    from vsdd.state.worktrees import story_path

    root = make_project(tmp_path)
    write_story(root, "S-7.01", flag=KEY)
    _write_record(root)
    _on(root)

    # the story's worktree, its closure's base, the head the record names
    base = run_git(root, "rev-parse", "HEAD")
    worktrees.create_story(root, "S-7.01", "story-s7-01", base)
    head = run_git(story_path(root, "S-7.01"), "rev-parse", "HEAD")

    def _base(record):
        record.setdefault("delivery", {})["base"] = base

    closure_update(root, CYCLE, "story", "S-7.01", _base)
    evidence_write(root, {
        "gate": "green", "subject": "S-7.01", "sha": head,
        "passed": True,
        "metrics": {"flags": {"key": KEY, "change": "default", "states": 7,
                              "moved": ["TEST-One", "TEST-Two"],
                              "moved_n": 2, "on_suite": "12 passed"}},
    })
    text = _body(root, "S-7.01")
    assert "- checkout-v2: The flag (default false); " \
           "7 passing tests in the three states; moved: TEST-One, TEST-Two; " \
           "the run with the flag on: 12 passed" in text


def test_off_and_trailer(tmp_path):
    """pr::off — flags off: the Rollback section alone; ::trailer — the
    trailer last."""
    root = make_project(tmp_path)
    write_story(root, "S-7.01", flag=KEY)
    _write_record(root)
    text = _body(root)
    assert "## Rollback" in text and "## Feature flags" not in text
    assert text.rstrip().splitlines()[-1].startswith("Factory-Story:")
    on = make_project(tmp_path / "on")
    write_story(on, "S-7.01", flag=KEY)
    _write_record(on)
    _on(on)
    text = _body(on)
    assert text.rstrip().splitlines()[-1].startswith("Factory-Story:")
    assert "## Feature flags" in text


def test_no_record(tmp_path):
    """pr::no_record — no green record: the row says "not recorded"; a
    flag record that cannot be read blurs no section: the Rollback
    heading, the kill-switch place and the revert stand, the fault is the
    line where the blurred step was, and the Feature flags row names it
    (WR-flags-lifecycle-C1-2)."""
    root = make_project(tmp_path)
    write_story(root, "S-7.01", flag=KEY)
    _write_record(root)
    _on(root)
    text = _body(root)
    assert "not recorded" in text

    # the record corrupt: the sections stand, the fault is named
    rel = root / ".factory" / "stories/flags/checkout-v2.md"
    keep = rel.read_text(encoding="utf-8")
    rel.write_text("---\nnope\n", encoding="utf-8")
    try:
        text = _body(root)
    finally:
        rel.write_text(keep, encoding="utf-8")
    assert "## Rollback" in text
    assert "Revert the commit this pull request merges as." in text
    assert "Turn the flag checkout-v2 off" not in text
    assert "- not measured: the flag record cannot be read" in text
    assert "## Feature flags" in text
    assert "- not measured: the flag record cannot be read" in text

    # a removal story whose configuration breaks after the sections' reads:
    # the Rollback heading and the revert stand, and the Feature flags
    # section names the configuration's fault, no silent vanishing
    # (WR-flags-lifecycle-8)
    removal = root / ".factory" / "stories/E-1/S-1.02.md"
    removal.parent.mkdir(parents=True, exist_ok=True)
    removal.write_text(
        "---\nid: S-1.02\ntitle: Take it out\nstatus: draft\ncycle: c1\n"
        "kind: fix\nflag: checkout-v2\nflag_change: remove\n"
        "---\n\nTake the flag out.\n", encoding="utf-8")
    path = root / ".factory" / "factory.toml"
    keep_config = path.read_text(encoding="utf-8")
    path.write_text("[flags\nbroken", encoding="utf-8")
    try:
        text = _body(root, "S-1.02")
    finally:
        path.write_text(keep_config, encoding="utf-8")
    assert "## Rollback" in text
    assert "Revert the commit this pull request merges as." in text
    assert "## Feature flags" in text
    assert ("- not measured: the flags configuration cannot be read: "
            ) in text, text


def test_green_unmeasured(tmp_path, monkeypatch):
    """pr — the green record cannot be read: the row names the fault
    instead of saying "not recorded" (WR-flags-lifecycle-8)."""
    import vsdd.state.gate_evidence as gate_evidence

    root = make_project(tmp_path)
    write_story(root, "S-7.01", flag=KEY)
    _write_record(root)
    _on(root)

    def raises(*a, **kw):
        raise OSError("the green record's shelf is gone")

    monkeypatch.setattr(gate_evidence, "evidence", raises)
    text = _body(root, "S-7.01")
    assert "- checkout-v2: The flag (default false); " \
           "not measured: the green record's shelf is gone" in text
