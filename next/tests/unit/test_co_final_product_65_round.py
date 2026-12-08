"""The round co-final-product-65: the lines a person approves by in the
ingest packet and the spec frame's packet (ORCH-836, ORCH-837,
fix-toolchain-source-catch-all-C1-3).

The helpers are the unit's own, imported from
``tests.unit.test_fix_toolchain_source_catch_all`` (and the packet tests'
module beneath it); one is a copy, ``_hub_spec_close`` of that module's
``_close_catch_all``: the root maker is changed, the toolchain file is
written before the cycle opens, the checkpoint's exit code is asserted and
the packet's text is returned; it stays until a round that holds that file
gives the helper a root maker (co-final-product-65-C1-2, part 7);
the hub is ``tests.unit.hub_project``'s.
Measured on the base e8c5f5a8 before the change, 2026-12-07: the cut line
ended `` …`` with no note (world f2), a hub's member lines printed without
the member's name and the member's command printed not at all (worlds e,
e2), a plan refused for a fault the file's own check does not see printed
the recovered ``[commands]`` lines (worlds j, d2). The second pass
(co-final-product-65-C1-1, C1-2; 2026-12-07) adds the guards of the noted
cut — the word boundary, the ellipsis's room, the un-noted branch's clip
and scrub, the in-cap threshold — and the store-error print of world d,
accepted to depart from the base's commands-alone print by the ruling (A)
of C1-1. The repair of co-final-product-65-C2-1 (tests alone) adds the tests
of the noted branch's two scrubs and of the cap counted in bytes. The round
co-final-product-272 (2026-12-07) routes the spec frame's own close through
the same helper (ORCH-1369); its worlds s3, s2m and s8m — the real close
printing a planned line with the project's own path in it, a noted line past
the cap, and a hub member's line — stand in the frame's section below."""

from __future__ import annotations

import json
import re

from .survey_plan_project import CYCLE
from .test_packet_sections_units import _run, _write_toolchain
from .test_fix_toolchain_source_catch_all import (
    COMMANDS_ONLY,
    _close_catch_all,
    _ingest_world,
)

NOTE = "replaces the catch-all init wrote"

WIDE = '[paths]\nsource = [' + ", ".join(
    f'"g{n:03d}/**"' for n in range(150)) + ']\n'


def test_the_cut_line_keeps_the_note(tmp_path):
    """ORCH-836: a planned [paths] line whose note would be lost to the
    line's cap keeps the note — the body is cut to the bytes the note's
    tail leaves, the ellipsis stands before the note, and the whole stays
    within the budget the unit's scrub test pins. Red on the base: the cut
    line ended `` …`` and the note was gone."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"], body=WIDE, plants=("g000/m000.py",))
    assert len(lines) == 1, lines
    line = lines[0]
    assert line.startswith("- [paths] source = ['g000/**'"), line
    assert line.endswith(f" … ({NOTE})"), line
    assert " … " in line, line
    assert len(line.encode("utf-8")) <= 1_205, len(line.encode("utf-8"))
    # the note is no second, uncut line: the row answers one line alone


def test_the_noted_cut_lands_on_a_whole_glob(tmp_path):
    """C1-2 (a): the noted cut stays at a word boundary — the text before
    the ellipsis ends with a whole glob of the list and the list's own
    separator, never inside one. Measured on the mark, 2026-12-07: the
    prefix ends ``'g102/**',``."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"], body=WIDE, plants=("g000/m000.py",))
    assert len(lines) == 1, lines
    line = lines[0]
    cut_at = line.find(" … (")
    assert cut_at > 0, line
    prefix = line[:cut_at]
    assert re.search(r"'g\d{3}/\*\*',$", prefix), prefix[-40:]
    assert line.endswith(f" … ({NOTE})"), line


def test_the_note_survives_a_space_free_glob(tmp_path):
    """C1-2 (b): a source value with no space near the cut — a single glob
    of seven 200-character segments — is cut hard, and the note still
    follows the ellipsis within the packet's cap. Measured on the mark,
    2026-12-07: 1,200 bytes."""
    from vsdd.state.surveys.row_ingest_packet import _planned_row_line

    glob = "/".join(["x" * 200] * 6 + ["x" * 197 + "/**"])
    row = {"table": "paths", "key": "source", "value": f"['{glob}']",
           "note": NOTE, "repo": ""}
    line = _planned_row_line(row, tmp_path)
    assert len(line.encode("utf-8")) <= 1_200, len(line.encode("utf-8"))
    assert line.endswith(f" … ({NOTE})"), line
    assert " … " in line, line


def test_a_noted_line_at_the_cap_prints_whole():
    """C1-2 (d): the in-cap threshold is the cap itself — a noted line of
    exactly ``_LINE_BYTES`` bytes without its ``- `` bullet prints byte for
    byte, and one byte more is cut. Measured on the mark, 2026-12-07."""
    from vsdd.state.packets import _LINE_BYTES
    from vsdd.state.surveys.row_ingest_packet import _planned_row_line

    def build(pad):
        value = "['" + "x" * pad + "/**']"
        body = f"[paths] source = {value}"
        return ({"table": "paths", "key": "source", "value": value,
                 "note": NOTE, "repo": ""}, body)

    pad = _LINE_BYTES - 36 - len(build(0)[1])
    row, body = build(pad)
    assert len(body) + len(f" ({NOTE})") == _LINE_BYTES, (len(body), pad)
    line = _planned_row_line(row, "/co-final-product-65-cap-world")
    assert line == f"{body} ({NOTE})", line

    row_over, body_over = build(pad + 1)
    cut = _planned_row_line(row_over, "/co-final-product-65-cap-world")
    assert cut != f"{body_over} ({NOTE})", cut
    assert cut.endswith(f" … ({NOTE})"), cut
    assert len(cut.encode("utf-8")) <= _LINE_BYTES, len(cut.encode("utf-8"))


def test_a_noted_line_prints_the_projects_own_path_scrubbed(tmp_path):
    """C2-1 (1), through the real row: a glob that holds the project's own
    path after a character is no absolute path for the file's own check, so
    it reaches the noted line, which prints it root-relative (D33-21)."""
    root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"],
        body=lambda root: f'[paths]\nsource = ["x{root}/**", "tally/**"]\n')
    assert lines == [f"- [paths] source = ['x**', 'tally/**'] ({NOTE})"], lines
    assert str(root) not in "".join(lines), lines


def test_every_planned_row_line_keeps_the_packet_rules(tmp_path):
    """C2-1: the packet's rules asked of the row's own function over
    generated rows (one seed): no line carries the project's path, from a
    value or from a note; a line whose whole form is within the cap in BYTES
    is that form; a cut line is a prefix of the form, the ellipsis, and the
    note whole where the row has one: within the cap where the row has a
    note; within the cap and the ellipsis's four bytes where it has none."""
    import random

    from vsdd.state.packets import _LINE_BYTES, _scrub
    from vsdd.state.surveys.row_ingest_packet import _planned_row_line
    from vsdd.state.surveys.spec import _planned_line
    from vsdd.state.toolchain import _WAITS_NOTE

    root = str(tmp_path / "proj")
    rng = random.Random(65)
    words = ["tally/**", "é" * 7, "€€€", "x" * 90, f"x{root}/**",
             f"{root}/src", "a b", "ü" * 40]
    notes = ["", NOTE, _WAITS_NOTE, f"kept beside {root}/notes ✓✓✓"]
    cut = 0
    for case in range(600):
        row = {"table": rng.choice(["paths", "commands"]), "key": "source",
               "value": " ".join(rng.choices(words, k=rng.randrange(70))),
               "note": rng.choice(notes), "repo": rng.choice(["", "api"])}
        line = _planned_row_line(row, root)
        body = _scrub(_planned_line(dict(row, note="")), root)
        tail = f" ({_scrub(row['note'], root)})" if row["note"] else ""
        assert root not in line, (case, line[:200])
        if len(f"{body}{tail}".encode("utf-8")) <= _LINE_BYTES:
            assert line == f"{body}{tail}", (case, line[-120:])
            continue
        cut += 1
        head, ellipsis, after = line.rpartition(" …")
        assert ellipsis and after == tail, (case, line[-120:])
        assert head and body.startswith(head), (case, head[-60:])
        room = _LINE_BYTES if tail else _LINE_BYTES + 4
        assert len(line.encode("utf-8")) <= room, (case, len(line))
    assert cut > 100, cut


def test_world_e_the_hub_ingest_names_the_member(tmp_path):
    """ORCH-837 world e with C1-3, the ingest frame: at a hub the packet
    prints the member's planned [commands] line, named, beside the member's
    [paths] line, named; the top level's [commands] and [paths] lines are
    word for word the base's."""
    from tests.unit import hub_project

    root = hub_project.make_hub(tmp_path / "e")
    _run(root)
    body = (COMMANDS_ONLY.rstrip("\n")
            + '\n\n[paths]\nsource = ["tally/**"]\ntests = ["tests/**"]\n'
            + '\n[[repo]]\nname = "api"\n[repo.paths]\nsource = ["app/**"]\n'
            'tests = ["t/**"]\n[repo.commands]\nlint = "ruff check ."\n')
    _write_toolchain(root, body)
    (root / "tally").mkdir(exist_ok=True)
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")

    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    lines = recovered_toolchain(root, "_standing", {})
    assert lines == [
        # the top level's [commands] lines, word for word as the base's
        "- test = uv run --no-project python -m pytest",
        "- test_report = junit:build/junit.xml",
        "- lint = uv run --no-project python tools/lint_check.py",
        "- format_check = uv run --no-project python tools/format_check.py",
        # the top level's [paths] lines, word for word as the base's
        f"- [paths] source = ['tally/**'] ({NOTE})",
        "- [paths] tests = ['tests/**']",
        # the member's planned rows, the member named
        "- [[repo]] api: [commands] lint = ruff check .",
        "- [[repo]] api: [paths] tests = ['t/**']",
    ], lines


def test_a_members_long_command_line_is_clipped_and_scrubbed(tmp_path):
    """C1-2 (c): the un-noted planned rows take the same clip and scrub as
    the noted ones — at a hub, a member's [repo.commands] lint past the cap
    is cut with the ellipsis, and a command naming the project's own path
    prints the path scrubbed (D33-21). Measured on the mark, 2026-12-07."""
    from tests.unit import hub_project

    root = hub_project.make_hub(tmp_path / "c")
    _run(root)
    long_command = f"ruff check {root}/tally " + "z" * 1_200
    body = (COMMANDS_ONLY.rstrip("\n")
            + '\n\n[paths]\nsource = ["tally/**"]\n'
            + '\n[[repo]]\nname = "api"\n[repo.commands]\n'
            + f'lint = "{long_command}"\n')
    _write_toolchain(root, body)
    (root / "tally").mkdir(exist_ok=True)
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")

    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    lines = recovered_toolchain(root, "_standing", {})
    member = [one for one in lines
              if one.startswith("- [[repo]] api: [commands] lint")]
    assert len(member) == 1, lines
    line = member[0]
    assert len(line.encode("utf-8")) <= 1_206, len(line.encode("utf-8"))
    assert line.endswith(" …"), line
    assert str(root) not in line, line
    assert "tally" in line, line


def test_world_j_the_plan_refused_where_the_file_check_is_silent(tmp_path):
    """ORCH-837 world j: a recovered file that names a [[repo]] table in a
    project that is no hub — the plan is refused for a reason the file's
    own check does not see, so the row answers the refusal's sentence in
    the place of the recovered [commands] lines. Red on the base: the row
    printed the [commands] lines and no word of the refusal."""
    body = (COMMANDS_ONLY.rstrip("\n")
            + '\n\n[[repo]]\nname = "api"\n[repo.commands]\n'
            'lint = "ruff check ."\n')
    _root, _run_id, lines = _ingest_world(tmp_path, source=["**"], body=body)
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: "), lines
    assert "[[repo]]" in lines[0], lines
    assert "lint = " not in lines[0], lines


def test_world_d2_a_configuration_that_does_not_load(tmp_path):
    """ORCH-837 world d2: a factory.toml that does not load refuses the
    plan with the loader's fault, and the row answers the refusal's
    sentence — not the four [commands] lines of the file, which the
    approval would not write. Red on the base."""
    _root, _run_id, lines = _ingest_world(tmp_path, source=["**"],
                                          body=COMMANDS_ONLY)
    path = _root / ".factory" / "factory.toml"
    path.write_text(path.read_text(encoding="utf-8")
                    + "\n[paths\nsource = \n", encoding="utf-8")

    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    lines = recovered_toolchain(_root, "_standing", {})
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: "), lines
    assert "lint = " not in lines[0], lines


def test_world_d_a_store_error_prints_the_refusal(tmp_path, monkeypatch):
    """C1-1, world d as the ruling (A) keeps it: where the plan's
    evaluation cannot read the store, the plan's reader folds the
    StoreError into its "refused" answer with the store's fault as the
    error, and the row prints the refusal's sentence alone — as the spec
    frame's packet does — instead of the base's recovered [commands]
    lines."""
    import vsdd.state.toolchain as toolchain

    _root, _run_id, _lines = _ingest_world(tmp_path, source=["**"],
                                           body=COMMANDS_ONLY)

    def raise_store(*args, **kwargs):
        raise toolchain.StoreError("the store could not be read (play)")

    monkeypatch.setattr(toolchain, "_evaluate", raise_store)
    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    lines = recovered_toolchain(_root, "_standing", {})
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: "), lines
    assert "the store could not be read (play)" in lines[0], lines
    assert "lint = " not in lines[0], lines


# ---------------------------------------------------------- the spec frame ---


def _hub_spec_close(tmp_path, monkeypatch, toolchain):
    """A real spec survey and checkpoint at a hub whose spec gate passes,
    the packet's toolchain lines read back from the decision. The records'
    shape is ``_spec_close``'s, rooted at a hub (a hub's cycle opens through
    the state fixtures, the brief approved as ``_close_catch_all`` approves
    it)."""
    from tests.unit import hub_project
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import open_cycle
    from tests.unit.test_fix_toolchain_source_catch_all import _sample_files

    hub = hub_project.make_hub(tmp_path / "hub")
    _sample_files(hub)
    _write_toolchain(hub, toolchain)
    open_cycle(hub)
    spp.approve_brief(hub)

    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    key = spp.caller_key(hub)
    code, out, err = spp.vsdd(hub, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(hub, run_id, "architecture", workflow="spec", subject="")
    live = gate_spec.items(hub, "spec", "") or []
    coverage = [
        {"item": one, "state": "checked", "note": "shown"}
        for one in live if isinstance(one, str)
    ]
    head = head_sha(hub)
    steps_store.store_step(hub, {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": "spec", "subject": "", "method": "review-specs",
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": coverage}},
        "vsdd-factory:adversary", head)
    code, out, err = spp.vsdd(hub, "checkpoint", "spec", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    packet = (hub / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    return packet


def test_the_spec_close_at_a_hub_names_the_member(tmp_path, monkeypatch):
    """C1-3, the spec frame's own form at a hub: the close's packet names
    the member on the member's planned lines — the top level's line is the
    base's word. Red on the base: the member's lines printed unnamed and
    the member's command printed not at all."""
    body = ('[paths]\nsource = ["tally/**"]\n'
            '\n[[repo]]\nname = "api"\n[repo.commands]\nlint = "ruff check ."\n'
            '[repo.paths]\ntests = ["t/**"]\n')
    packet = _hub_spec_close(tmp_path, monkeypatch, body)
    for word in (
        f"- [paths] source = ['tally/**'] ({NOTE})",
        "- [[repo]] api: [commands] lint = ruff check .",
        "- [[repo]] api: [paths] tests = ['t/**']",
    ):
        assert word in packet, (word, packet)
    assert "- [paths] tests = ['t/**']" not in packet, packet


# --------------------------------------------- the spec frame's own scrub ---
# Round co-final-product-272 (ORCH-1369): the close's planned lines print
# through _planned_row_line, the one helper of row_ingest_packet.py — the
# world replays are the report of this round's, through the real close.


def _spec_close_planned_lines(packet: str) -> list:
    """The packet's planned toolchain lines: the close detail's own
    sections (the rows' lines start ``- [[repo]]`` at a hub; the frame's
    list prints ``- [paths] ...`` and ``- [commands] ...``)."""
    return [line for line in packet.split("\n")
            if line.startswith(("- [paths] ", "- [commands] ",
                                "- [[repo]] "))]


def _toml_lines_of(globs) -> str:
    return "[\n" + "".join(f' "{g}",\n' for g in globs) + "]\n"


def _spec_close_packet(root) -> str:
    return (root / ".factory" / "cycles" / CYCLE / "decisions"
            / "spec.md").read_text(encoding="utf-8")


def test_the_spec_close_prints_the_planned_line_scrubbed(tmp_path, monkeypatch):
    """ORCH-1369 (1), world s3, the real close: a [paths] source holding
    the project's own path after a character — no absolute path for the
    file's own check — reaches the tracked packet root-relative, and
    nothing else on the line moves (the bound: a line within the cap that
    holds no machine path is byte for byte the base's)."""
    # the helper makes the project at tmp_path / "proj" (_mounted), so the
    # body is resolved before the helper is called, as the report's play did
    body = f'[paths]\nsource = ["x{tmp_path / "proj"}/**", "tally/**"]\n'
    root, _data = _close_catch_all(tmp_path, monkeypatch, body)
    lines = _spec_close_planned_lines(_spec_close_packet(root))
    assert lines == [f"- [paths] source = ['x**', 'tally/**'] ({NOTE})"], lines
    assert str(root) not in "\n".join(lines), lines


def test_the_spec_close_keeps_the_note_past_the_cap(tmp_path, monkeypatch):
    """ORCH-1369 (2), world s2m, the real close: a planned [paths] source
    of 151 globs over many TOML lines (the state validator refuses a body
    line over 1,000 characters) is cut by the packet's cap, and the cut
    keeps the plan's note — the ellipsis stands before it, as the ingest
    row's noted cut does. Red on the base: the packet line ended `` …``
    and the note was gone."""
    body = '[paths]\nsource = ' + _toml_lines_of(
        ["tally/**"] + [f"g{n:03d}/**" for n in range(150)])
    root, _data = _close_catch_all(tmp_path, monkeypatch, body)
    lines = _spec_close_planned_lines(_spec_close_packet(root))
    assert len(lines) == 1, lines
    line = lines[0]
    assert line.startswith("- [paths] source = ['tally/**', 'g000/**',"), line
    assert line.endswith(f" … ({NOTE})"), line
    # the packet line never passes 1,202 bytes (the fit's own cap plus the
    # bullet): the helper's byte cap leaves room for both
    assert len(line.encode("utf-8")) <= 1_202, len(line.encode("utf-8"))
    assert "g149/**" not in line, line[-120:]


def test_the_spec_close_at_a_hub_prints_the_members_line_root_relative(
        tmp_path, monkeypatch):
    """ORCH-1369 (1), world s8m, the real close at a hub: a member's
    [commands] lint naming the hub's own path (a multi-line TOML string,
    over the cap) and a member's [paths] list whose first glob holds the
    hub's path after a character print root-relative; the top level's
    noted [paths] line is the base's word."""
    long_command = "".join("z" * 60 + "\\\n" for _ in range(22))
    # the helper passes tmp_path / "hub" to make_hub, which nests the hub
    # at that folder's own "hub" (the helper's hub root), so the body is
    # resolved before the helper is called
    hub_root = tmp_path / "hub" / "hub"
    body = ('[paths]\nsource = ["tally/**"]\n\n[[repo]]\nname = "api"\n'
            "[repo.commands]\n"
            + f'lint = """ruff check {hub_root}/tally \\\n' + long_command
            + '"""\n[repo.paths]\ntests = ' + _toml_lines_of(
                [f"x{hub_root}/**"] + [f"t{n:03d}/**" for n in range(150)]))

    packet = _hub_spec_close(tmp_path, monkeypatch, body)
    lines = _spec_close_planned_lines(packet)
    joined = "\n".join(lines)
    member_command = [line for line in lines
                      if line.startswith("- [[repo]] api: [commands] lint")]
    member_paths = [line for line in lines
                    if line.startswith("- [[repo]] api: [paths] tests")]
    top = [line for line in lines
           if line.startswith("- [paths] source")]
    assert len(member_command) == 1, lines
    assert member_command[0].startswith(
        "- [[repo]] api: [commands] lint = ruff check tally "), lines
    assert len(member_paths) == 1, lines
    assert member_paths[0].startswith(
        "- [[repo]] api: [paths] tests = ['x**', 't000/**'"), lines
    assert top == [f"- [paths] source = ['tally/**'] ({NOTE})"], lines
    assert str(tmp_path) not in member_command[0], member_command[0]
    assert "tally" in member_command[0], member_command[0]
    assert str(hub_root) not in joined, joined
