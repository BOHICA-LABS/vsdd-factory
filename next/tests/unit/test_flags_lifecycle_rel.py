"""The release section (D8), the change log's lines and H5: the rows by
hand, the caps, the unmeasured forms, and the change log through the
release reader of ``RF.SECTIONS``."""

from __future__ import annotations

from . import flags_lifecycle_project as FL
from .state_fixtures import CYCLE, make_project
from .test_flags_lifecycle_pr import _on, _write_record


def _on_config(root):
    _on(root)


def _closed_story(root, sid: str, **front):
    """A delivered story of the cycle, its frontmatter naming the flag."""
    from pathlib import Path

    from .flags_project import TEXT_STORY, deliver as _deliver_story

    epic = sid.split("-", 1)[1].split(".", 1)[0]  # S-2.00 lives in E-2
    rel = f".factory/stories/E-{epic}/{sid}.md"
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    text = TEXT_STORY.format(sid=sid, flag=front.get("flag", "''"),
                             flag_change=front.get("flag_change", "''")
                             ).replace("cycle: c1", f"cycle: {CYCLE}")
    extras = {k: v for k, v in front.items()
              if k not in ("flag", "flag_change")}
    if extras:
        lines = text.splitlines()
        at = lines.index("---", 1)
        text = "\n".join(lines[:at] + [f"{k}: {v}" for k, v in extras.items()]
                         + lines[at:]) + "\n"
    path.write_text(text, encoding="utf-8")
    _deliver_story(root, sid)


def test_section_and_rows(tmp_path):
    """rel::section, ::rows — the section on, one row a source, the state
    requested its one line (D8)."""
    from vsdd.flags.lifecycle import packet_release

    root = make_project(tmp_path)
    _on_config(root)
    _write_record(root)
    _closed_story(root, "S-1.01", flag="checkout-v2", flag_change="enable")
    _closed_story(root, "S-1.02", flag="checkout-v2", flag_change="remove")
    _closed_story(root, "S-1.03", flag="legacy", flag_change="withdraw")
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    assert lines[0] == "### Feature flags"
    text = "\n".join(lines)
    assert "the flag checkout-v2 is turned on (S-1.01)" in text
    assert "the flag checkout-v2 is removed by S-1.02" in text
    assert "the definitions of legacy are changed by S-1.03" in text

    # requested: the state's one line
    requested = FL.project(tmp_path / "req", flags=False)
    rtext = (requested / ".factory" / "factory.toml").read_text(encoding="utf-8")
    (requested / ".factory" / "factory.toml").write_text(
        rtext + "\n[flags]\nenabled = true\n[flags.approved]\nsource = \"named\"\n",
        encoding="utf-8")
    lines = packet_release(requested, CYCLE, {"_kind": "release"})
    assert lines == ["### Feature flags",
                     "- flags requested, flag system not chosen"]

    # off: nothing
    off = FL.project(tmp_path / "off", flags=False)
    text = (off / ".factory" / "factory.toml").read_text(encoding="utf-8")
    (off / ".factory" / "factory.toml").write_text(
        text.replace("[flags.approved]\ndecision = \"ADR-007\"\n", ""),
        encoding="utf-8")
    assert packet_release(off, CYCLE, {"_kind": "release"}) == []


def test_rows_exact(tmp_path):
    """rel::rows — TOP's rows by hand, the exact line each: the turned-on
    row with the runbook, the seconds and the default; the removed row
    with the merge's sha; the permanent flag with its because; the due
    row's words over the met rows, ``due`` and ``not-on`` only, a held or
    removing flag in its own words, the measure named
    (WR-flags-lifecycle-4)."""
    from vsdd.flags import lifecycle as LC
    from vsdd.flags.lifecycle import packet_release

    root = make_project(tmp_path)
    _on_config(root)
    _write_record(root)
    (root / ".factory" / "stories/flags/steady.md").write_text(
        "---\nid: \"steady\"\ntitle: Steady\nstatus: active\ntype: boolean\n"
        "default: \"false\"\norigin: inherited\nstory: \"S-7.01\"\n"
        "lifetime: permanent\npermanent_because: it guards the data\n"
        "---\n\nSteady.\n", encoding="utf-8")
    _closed_story(root, "S-1.01", flag="checkout-v2", flag_change="enable")
    _closed_story(root, "S-1.02", flag="checkout-v2", flag_change="remove")
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    text = "\n".join(lines)
    assert ('- the flag checkout-v2 is turned on (S-1.01); roll it back as '
            'docs/runbook.md describes under "Kill switch" (within 45 '
            'seconds), the product falls back to false') in text, text
    assert ('- the flag checkout-v2 is removed by S-1.02: the default stays; '
            'a rollback reverts ' + "0" * 40) in text, text
    assert "- the flag steady is permanent (it guards the data)" in text, text

    # the due row: the met rows in the states due and not-on, each with
    # its on state and measure; a held and a removing flag are no man's
    # "due for removal"
    view = {"removal": [
        {"key": "dueme", "state": "due", "met": True, "on": True,
         "measured": True},
        {"key": "offme", "state": "not-on", "met": True, "on": False,
         "measured": False},
        {"key": "heldme", "state": "held", "met": True, "on": True,
         "measured": True},
        {"key": "goingme", "state": "removing", "met": True, "on": True,
         "measured": True},
    ]}
    assert LC._view_due(view) == [
        "the flag dueme is due for removal",
        "the flag offme is due for removal (not on) (not measured)",
    ]


def test_records_fault(tmp_path):
    """rel — the flag records cannot be read: the unmeasured row names the
    fault, the section stands (WR-flags-lifecycle-8)."""
    from vsdd.flags.lifecycle import packet_release

    root = make_project(tmp_path)
    _on_config(root)
    _closed_story(root, "S-1.01", flag="checkout-v2", flag_change="enable")
    broken = root / ".factory" / "stories/flags/broken.md"
    broken.parent.mkdir(parents=True, exist_ok=True)
    broken.write_text("---\nnope\n", encoding="utf-8")
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    assert lines[0] == "### Feature flags"
    text = "\n".join(lines)
    assert "the flag records cannot be read" in text


def test_caps(tmp_path):
    """rel::caps — 12 flags a row: 8 lines, "(and 4 more)"."""
    from vsdd.flags.lifecycle import packet_release

    root = make_project(tmp_path)
    _on_config(root)
    for i in range(12):
        _write_record(root, f"flag{i:02d}")
    for i in range(12):
        _closed_story(root, f"S-2.{i:02d}", flag=f"flag{i:02d}",
                      flag_change="enable")
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    turned = [line for line in lines if "is turned on" in line]
    assert len(turned) == 8
    assert "- (and 4 more)" in lines


def test_unmeasured(tmp_path):
    """rel::unmeasured — no green record: "not recorded"; no integration
    worktree: a "not measured" line; a memory that cannot be read: the
    line names it, the section stands."""
    from vsdd.flags.lifecycle import packet_release
    from vsdd.flags.tree_checks import mem_path

    root = make_project(tmp_path)
    _on_config(root)
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    text = "\n".join(lines)
    assert "not recorded" in text

    mem_path(root).parent.mkdir(parents=True, exist_ok=True)
    mem_path(root).write_text("{broken", encoding="utf-8")
    lines = packet_release(root, CYCLE, {"_kind": "release"})
    text = "\n".join(lines)
    assert lines[0] == "### Feature flags"
    assert "not measured: the last flags check cannot be read" in text


def test_not_on_row(tmp_path):
    """rel::rows — the due row takes the ``met`` rows, ``due`` and
    ``not-on`` alike, each with its on state (TOP's sixth row)."""
    from tests.unit import flags_jobs_project as F
    from tests.unit.test_flags_jobs_m import _enable
    from vsdd.flags.lifecycle import packet_release

    t = F.tree(tmp_path, gate="sweep", records={
        "dueme": {"story": "S-9.01", "remove_when": "date:2026-01-01"},
        "offme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t.root, "dueme")
    t.commit({"defs/flags.toml": F.DEFS_BODY + 'dueme = "true"\n'})
    # the tree the removal rows read stands: the integration worktree at
    # the head the test built (the definitions cannot be listed without it)
    from vsdd.state import worktrees

    # before the worktree stands, the packet names the way on, not git's
    # complaint at a path that is not there (r2-C1-1)
    early = "\n".join(packet_release(t.root, "c-1", {"_kind": "release"}))
    assert "the integration worktree is not there yet" in early, early
    assert "git is not available" not in early, early

    worktrees.set_integration(t.root, t.head)
    lines = packet_release(t.root, "c-1", {"_kind": "release"})
    text = "\n".join(lines)
    assert "- the flag dueme is due for removal" in text
    assert "- the flag offme is due for removal (not on)" in text
    assert "- the flag offme is due for removal\n" not in text


def test_new_rows(tmp_path):
    """rel::rows — the new row lists the records whose owning story this
    cycle delivered, and no other (TOP's first row)."""
    from tests.unit import flags_jobs_project as F
    from vsdd.flags.lifecycle import packet_release

    t = F.tree(tmp_path, gate="sweep", records={
        "shipped-a": {"story": "S-9.01"},
        "unshipped-b": {"story": "S-9.77"}})
    lines = packet_release(t.root, "c-1", {"_kind": "release"})
    text = "\n".join(lines)
    assert "- the flag shipped-a ships new, off" in text
    assert "unshipped-b ships new" not in text


def test_changelog(tmp_path):
    """rel::changelog — H5: the row in ``RF.SECTIONS``, read through the
    release's own reader, one line a flag turned on and removed."""
    root = make_project(tmp_path)
    _on_config(root)
    _write_record(root)
    _closed_story(root, "S-1.01", flag="checkout-v2", flag_change="enable")
    _closed_story(root, "S-1.02", flag="checkout-v2", flag_change="remove")

    from vsdd.gates import release_files

    # the flags section by name: the sections' order is not this test's
    # (a hand-commit section stands last on this tree, ORCH-1069 e3)
    flags = next(one for one in release_files.SECTIONS if one.name == "flags")
    assert flags.work == "vsdd.flags.lifecycle:changelog"
    lines = release_files.section_lines(root, CYCLE)
    assert "- Flag checkout-v2 turned on (S-1.01)" in lines
    assert "- Flag checkout-v2 removed (S-1.02)" in lines

    # a repo filter keeps that member's lines alone (RR P5)
    from vsdd.flags.lifecycle import changelog

    assert changelog(root, CYCLE, repo="api") == []
    assert "- Flag checkout-v2 turned on (S-1.01)" in changelog(root, CYCLE)

    # a story the reader cannot read: the line names it
    # (WR-flags-lifecycle-8), the other lines stand
    _closed_story(root, "S-1.04", flag="held", flag_change="enable")
    story = root / ".factory" / "stories/E-1/S-1.04.md"
    story.write_text("---\nnope\n", encoding="utf-8")
    lines = release_files.section_lines(root, CYCLE)
    assert any(line.startswith("- not measured: the story S-1.04 cannot be ")
               for line in lines), lines
    assert "- Flag checkout-v2 turned on (S-1.01)" in lines
