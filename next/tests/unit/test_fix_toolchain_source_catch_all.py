"""The catch-all ``source = ["**"]`` ``vsdd init`` writes when it finds no
source folder, and the toolchain application's replacement of it (ORCH-440,
the director's answer on the owner's behalf, USER row 85 part (1)): the
clause's cells, the whole way through the real commands, the hook's
judgement before and after, a hub's member kept as the named limit, the
ingest frame's packet that prints the planned ``[paths]`` lines to the
person who approves a recovered baseline, and the design pages that say how
a person keeps the catch-all on purpose — the two pages under the
directories ``MANIFEST.toml`` lists; D39's dated amendment item is checked
by reading that page, not by a test of ``next/`` (a root page travels in no
listed directory).

The break rows of this round live beside this file, in
``fix_toolchain_source_catch_all_breaks.json``.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from ._repo import set_keys
from .survey_plan_project import step_record
from .test_packet_sections_units import (
    FIXTURES,
    _mounted,
    _run,
    _write_toolchain,
)

WHOLE = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
NAMED = WHOLE + 'source = ["tally/**"]\n'
COMMANDS_ONLY = (FIXTURES / "toolchain-commands.toml").read_text(encoding="utf-8")
REFUSED = (FIXTURES / "toolchain-recovered.toml").read_text(encoding="utf-8")

#: The note the plan's source row carries where the clause applies, and the
#: packet line the spec frame's own form gives it.
NOTE = "replaces the catch-all init wrote"

EVALUATOR = "vsdd-factory:holdout-evaluator"
SCENARIO = "vsdd-factory:scenario-reviewer"


def _source(root) -> object:
    data = tomllib.loads(
        (Path(root) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )
    return (data.get("paths") or {}).get("source", "<absent>")


def _line(root, key: str = "source") -> str:
    for row in (Path(root) / ".factory" / "factory.toml").read_text(
        encoding="utf-8"
    ).split("\n"):
        if row.strip().startswith(key + " ="):
            return row
    return "<no line>"


def _entry_sources(root) -> dict:
    data = tomllib.loads(
        (Path(root) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )
    return {
        str(entry.get("name")): (entry.get("paths") or {}).get("source", "<absent>")
        for entry in (data.get("repo") or [])
    }


def _fire(root, agent: str, command: str) -> dict:
    """One Bash call through the real hook, every rule loaded, for a caller
    whose wall row denies the class source. In process, no session."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env

    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Bash",
        "tool_input": {"command": command}, "agent_type": agent,
        "agent_id": "agent-7", "permission_mode": "default",
        "session_id": "sess_ftsc", "cwd": str(root),
    }
    env = base_env(root)
    env["HOME"] = str(Path(root).parent)
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    code, _out, err = helpers.run_hook(payload, "gate", env=env)
    first = (err.strip().split("\n") or [""])[0][:260]
    return {"exit": code, "first_line": first}


def _denied(result: dict) -> bool:
    return result["exit"] != 0 and "read-walls/class_denied" in result["first_line"]


def _close_catch_all(tmp_path, monkeypatch, toolchain: str):
    """A project where the real init found NO source folder (the catch-all
    world), driven to the specification's close through the real survey and
    checkpoint, the spec gate passed; the packet's decision open."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from .state_fixtures import open_cycle

    root = _mounted(tmp_path)
    open_cycle(root)
    spp.approve_brief(root)
    _write_toolchain(root, toolchain)

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    live = gate_spec.items(root, "spec", "") or []
    coverage = [
        {"item": one, "state": "checked", "note": "shown"}
        for one in live if isinstance(one, str)
    ]
    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": "spec", "subject": "", "method": "review-specs",
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": coverage}},
        "vsdd-factory:adversary", head)
    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    return root, json.loads(out)


def _apply_the_plan(root, tmp_path) -> None:
    """The person's approval and the plan survey that applies the approved
    file, through the real commands."""
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec@{spp.CYCLE}", "approve", [], "", spp.SESSION_ID)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)


def _sample_files(root) -> None:
    (Path(root) / "tally").mkdir(exist_ok=True)
    (Path(root) / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    (Path(root) / "notes.txt").write_text("n\n", encoding="utf-8")


# ------------------------------------------------------------- the whole way ---


def test_the_whole_way_through_the_real_commands(tmp_path, monkeypatch):
    """ORCH-440, the whole way: init finds no source folder and writes the
    catch-all; the specification's packet names the replacement and says so;
    a person's approval and the plan survey write `source = ["tally/**"]`
    in place; the plan reads current and `vsdd validate` exits 0."""
    root, data = _close_catch_all(tmp_path, monkeypatch, NAMED)
    _sample_files(root)
    assert data["ok"] is True and data["status"] == "needs_human", data
    assert _source(root) == ["**"], _line(root)
    assert _line(root) == 'source = ["**"]'
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert ("- [paths] source = ['tally/**'] (replaces the catch-all init "
            "wrote)") in packet, packet

    from vsdd.state.decisions import settle_decision
    from vsdd.state.toolchain import toolchain_plan

    settle_decision(root, f"spec@{spp.CYCLE}", "approve", [], "", spp.SESSION_ID)
    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert [row for row in plan["lines"] if row.get("key") == "source"] == [
        {"table": "paths", "key": "source", "value": ["tally/**"], "note": NOTE}
    ], plan["lines"]
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                              tmp=tmp_path)
    answer = json.loads(out) if out.strip().startswith("{") else {}
    assert code == 0 and answer.get("ok") is True, (out, err)
    assert _source(root) == ["tally/**"], _line(root)
    assert _line(root) == 'source = ["tally/**"]'
    again = toolchain_plan(root)
    assert again["state"] == "current", again
    code, out, err = spp.vsdd(root, "validate", "--json", key=key, tmp=tmp_path)
    payload = json.loads(out) if out.strip().startswith("{") else {}
    assert code == 0 and payload.get("ok") is True, (out, err, payload)


# ------------------------------------------------------------ the real hook ---


def test_the_hook_judges_by_the_configuration_alone(tmp_path, monkeypatch):
    """ORCH-440, the wall unchanged: for the holdout-evaluator and the
    scenario-reviewer, a word of a Bash call is judged as a path under the
    working directory — refused while the catch-all stands, passing once the
    application narrowed the class to the folders the scaffold made; a file
    of the class stays refused and a file of no class passes after."""
    root, _data = _close_catch_all(tmp_path, monkeypatch, NAMED)
    _sample_files(root)
    p = str(root)
    for agent in (EVALUATOR, SCENARIO):
        for command in ("echo hi", f"cat {p}/tally/stats.py",
                        f"cat {p}/notes.txt"):
            fired = _fire(root, agent, command)
            assert _denied(fired), (agent, command, fired)

    _apply_the_plan(root, tmp_path)
    assert _source(root) == ["tally/**"], _line(root)

    for agent in (EVALUATOR, SCENARIO):
        passed = _fire(root, agent, "echo hi")
        assert passed["exit"] == 0, (agent, passed)
        kept = _fire(root, agent, f"cat {p}/tally/stats.py")
        assert _denied(kept), (agent, kept)
        stranger = _fire(root, agent, f"cat {p}/notes.txt")
        assert stranger["exit"] == 0, (agent, stranger)


# ------------------------------------------------------- the clause's cells ---


def test_the_cells_of_the_clause(tmp_path):
    """ORCH-440, term (i), as the rider has it and no wider: the catch-all
    is replaced for the class `source` alone, the value `["**"]` exactly;
    every other set value stands; `[]` is the unset key, planned with no
    note; a file that names no source, and one whose own source is the
    catch-all, leave it; `docs = ["**"]` and `tests = ["**"]` are never
    replaced."""
    from .state_fixtures import approve_spec, open_cycle
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    cells = [
        # (name, the factory source set, the file's [paths] body, the
        #  planned source row as (value, note-or-None) or None for none,
        #  the source after the application)
        ("catch-all, the file names tally/**", None,
         '[paths]\nsource = ["tally/**"]\n',
         (["tally/**"], NOTE), ["tally/**"]),
        ('["**", "docs/**"] holds the catch-all', ["**", "docs/**"],
         '[paths]\nsource = ["tally/**"]\n', None, ["**", "docs/**"]),
        ('["src/**"] (a detection)', ["src/**"],
         '[paths]\nsource = ["tally/**"]\n', None, ["src/**"]),
        ('["src/**", "defs/**"] (two globs)', ["src/**", "defs/**"],
         '[paths]\nsource = ["tally/**"]\n', None, ["src/**", "defs/**"]),
        ('["**/*"] (a value of the person\'s own)', ["**/*"],
         '[paths]\nsource = ["tally/**"]\n', None, ["**/*"]),
        ('["./**"]', ["./**"],
         '[paths]\nsource = ["tally/**"]\n', None, ["./**"]),
        ("[] is the unset key, no note", [],
         '[paths]\nsource = ["tally/**"]\n',
         (["tally/**"], None), ["tally/**"]),
        ("the file names no source", None,
         '[paths]\ntests = ["tests/**"]\n', None, ["**"]),
        ('the file\'s own source is ["**"]', None,
         '[paths]\nsource = ["**"]\n', None, ["**"]),
        ('the file names ["**", "tally/**"]', None,
         '[paths]\nsource = ["**", "tally/**"]\n',
         (["**", "tally/**"], NOTE), ["**", "tally/**"]),
    ]
    for i, (name, given, paths_body, planned, after) in enumerate(cells):
        root = _mounted(tmp_path / f"c{i}", name=f"c{i}")
        if given is not None:
            set_keys(root, "paths", source=given)
        _write_toolchain(root, COMMANDS_ONLY + "\n" + paths_body)
        open_cycle(root)
        approve_spec(root)
        plan = toolchain_plan(root)
        rows = [(row["value"], row.get("note"))
                for row in plan["lines"] if row.get("key") == "source"]
        if planned is None:
            assert rows == [], (name, plan["lines"])
        else:
            assert rows == [planned], (name, rows, planned)
        applied = toolchain_apply(root)
        assert applied["state"] == "applied", (name, applied)
        assert _source(root) == after, (name, _line(root))
        again = toolchain_plan(root)
        assert again["state"] == "current", (name, again)

    # another class set to the catch-all is never replaced: the clause is
    # the class source alone
    root = _mounted(tmp_path / "docs", name="docs")
    set_keys(root, "paths", docs=["**"])
    _write_toolchain(
        root,
        COMMANDS_ONLY + '\n[paths]\ndocs = ["docs/**"]\n'
        'source = ["tally/**"]\n',
    )
    open_cycle(root)
    approve_spec(root)
    plan = toolchain_plan(root)
    # the person's docs = ["**"] is a set value of another class: no docs
    # row is planned, and the class source alone is replaced
    assert all(row.get("key") != "docs" for row in plan["lines"]), plan["lines"]
    assert [(row["value"], row.get("note")) for row in plan["lines"]
            if row.get("key") == "source"] == [(["tally/**"], NOTE)], plan["lines"]
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["tally/**"], _line(root)
    assert _line(root, "docs") == 'docs = ["**"]', _line(root, "docs")

    # and `tests = ["**"]` likewise: a set value of another class stands
    root = _mounted(tmp_path / "tests", name="tests")
    set_keys(root, "paths", tests=["**"])
    _write_toolchain(
        root,
        COMMANDS_ONLY + '\n[paths]\ntests = ["tests/**"]\n'
        'source = ["tally/**"]\n',
    )
    open_cycle(root)
    approve_spec(root)
    plan = toolchain_plan(root)
    assert all(row.get("key") != "tests" for row in plan["lines"]), plan["lines"]
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["tally/**"], _line(root)
    assert _line(root, "tests") == 'tests = ["**"]', _line(root, "tests")


def test_the_keeper_spelling_classes_the_same_files(tmp_path):
    """The way the pages tell a person to keep the catch-all on purpose,
    `source = ["**/*"]`, puts the same files into the class `source` as the
    catch-all `["**"]` does — README.md staying docs — so the spelling is
    a value of the person's own, never replaced."""
    from vsdd.config import load
    from vsdd.project import path_class

    samples = ("tally/stats.py", "notes.txt", "a/b/c.txt", "pyproject.toml",
               "README.md", ".gitignore")
    classes = {}
    for name, value in (("exact", ["**"]), ("keeper", ["**/*"])):
        root = _mounted(tmp_path / name, name=name)
        set_keys(root, "paths", source=value)
        config = load(root / ".factory" / "factory.toml")
        classes[name] = {
            sample: path_class(root / sample, root=root, config=config)
            for sample in samples
        }
    assert classes["exact"] == classes["keeper"], classes
    assert classes["exact"]["README.md"] == "docs", classes
    for sample in samples:
        assert sample == "README.md" or classes["exact"][sample] == "source", (
            sample, classes)


# ---------------------------------------------------------- the ingest frame ---


def _ingest_world(tmp_path, *, source, body):
    """The ingest frame's world: a recovered baseline's close with the
    configuration's source class set to `source` and the toolchain file's
    `body` written — a str, or a callable of the project root returning the
    file's text, for a body that names the project's own path. Returns
    ``(root, run_id, lines)``, the lines the row answers, asked in
    process."""
    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    root = sup.make(tmp_path)
    set_keys(root, "paths", source=source)
    run_id = _run(root)
    _write_toolchain(root, body(root) if callable(body) else body)
    return root, run_id, recovered_toolchain(root, "_standing", {})


def test_the_ingest_packet_prints_the_planned_paths_lines(tmp_path):
    """ORCH-440, term (ii): the packet of the recovered baseline's decision
    prints, after the [commands] lines it always printed, each [paths] line
    the approval will write, in the spec frame's own form with the plan's
    note — so the person who approves a recovered baseline reads the
    catch-all's replacement among the lines. The commands' lines stand
    word for word; where no [paths] line is planned the row answers the
    commands' lines alone, as before."""
    body = COMMANDS_ONLY.rstrip("\n") + \
        '\n\n[paths]\nsource = ["tally/**", "tools/**"]\n'
    root, run_id, lines = _ingest_world(tmp_path, source=["**"], body=body)
    assert lines == [
        "- lint = uv run --no-project python tools/lint_check.py",
        "- format_check = uv run --no-project python tools/format_check.py",
        "- [paths] source = ['tally/**', 'tools/**'] (replaces the "
        "catch-all init wrote)",
    ], lines

    # the packet carries the row's lines above the hand block, unchanged
    # where they were
    from vsdd.gates.baseline import create
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    create(root, "ingest", head=sup.sb.head_of(root))
    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    at = -1
    for text in (
        "- lint = uv run --no-project python tools/lint_check.py",
        "- format_check = uv run --no-project python tools/format_check.py",
        "- [paths] source = ['tally/**', 'tools/**'] (replaces the "
        "catch-all init wrote)",
        "Set these before you approve: the baseline is taken again at the "
        "next survey of a cycle.",
        "vsdd config set commands.lint ",
    ):
        found = packet.find(text, at + 1)
        assert found > at, (text, packet)
        at = found

    # a packet in which no [paths] line is planned is the base's: the
    # commands' lines alone, no note anywhere
    _other, _run_id, plain = _ingest_world(tmp_path / "plain", source=["**"],
                                           body=COMMANDS_ONLY)
    assert plain == [
        "- lint = uv run --no-project python tools/lint_check.py",
        "- format_check = uv run --no-project python tools/format_check.py",
    ], plain
    assert not any(NOTE in line for line in plain), plain


def test_the_ingest_row_for_a_file_that_names_only_source(tmp_path):
    """ORCH-440, term (ii), the row's silence taken: a recovered file that
    names only `[paths].source` — no command lacking — printed nothing
    before the round and prints the planned line now; a person approving
    the recovered baseline reads what the approval writes."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"], body='[paths]\nsource = ["tally/**"]\n')
    assert lines == [
        "- [paths] source = ['tally/**'] (replaces the catch-all init wrote)",
    ], lines


def test_the_ingest_paths_line_is_clipped_and_scrubbed(tmp_path):
    """C1-2: the planned [paths] lines reach the packet through the same
    clip and scrub as the row's other lines. Case one: a [paths].source
    that holds the project's absolute path reads root-relative in the
    packet, the machine's path out of the tracked text (D33-21). Case two:
    a source list past the line budget (state/packets.py ``_LINE_BYTES``,
    1,200 bytes — a 150-glob list measures 2,005 bytes unwritten) is cut at
    a word boundary and named with the ellipsis."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"],
        body=lambda root: f'[paths]\nsource = ["{root}/tally/**"]\n')
    assert lines == [
        "- [paths] source = ['tally/**'] (replaces the catch-all init wrote)",
    ], lines
    assert str(_root) not in lines[0], lines

    wide = '[paths]\nsource = [' + ", ".join(
        f'"g{n:03d}/**"' for n in range(150)) + ']\n'
    _more_root, _run_id_two, clipped = _ingest_world(
        tmp_path / "wide", source=["**"], body=wide)
    assert len(clipped) == 1, clipped
    line = clipped[0]
    assert line.endswith(" …"), line
    assert line.startswith("- [paths] source = ['g000/**'"), line
    # the budget holds: the prefix, the cut body and the ellipsis together
    # stay at the packet's line cap
    assert len(line.encode("utf-8")) <= 1_205, len(line.encode("utf-8"))
    # and the cut is a real cut: the whole planned line would be far longer
    values = ", ".join(f"'g{n:03d}/**'" for n in range(150))
    raw = f"- [paths] source = [{values}] (replaces the catch-all init wrote)"
    assert len(raw.encode("utf-8")) > 1_700, len(raw.encode("utf-8"))
    assert len(line.encode("utf-8")) < len(raw.encode("utf-8")), (line, raw)


def test_the_ingest_row_for_a_refused_file(tmp_path):
    """A toolchain file the apply would refuse prints its refusal's sentence
    and no line, as before the round (C1-1), the catch-all notwithstanding."""
    _root, _run_id, lines = _ingest_world(tmp_path, source=["**"],
                                          body=REFUSED)
    assert len(lines) == 1, lines
    expected_head = (
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: [paths].junit_report"
    )
    assert lines[0].startswith(expected_head), lines
    assert "[paths] source" not in lines[0], lines


def test_the_standing_approval_applies_the_recovered_source(tmp_path):
    """Under the standing approval a recovered file's source is applied
    over the catch-all, in place (the clause fix-packet-sections built)."""
    from .test_packet_sections_units import TOOLCHAIN_VALID
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    set_keys(root, "paths", source=["**"])
    _write_toolchain(
        root,
        TOOLCHAIN_VALID.rstrip("\n")
        + '\n\n[paths]\nsource = ["tally/**", "tools/**"]\n')
    spp.approve_spec(root, standing=True)
    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    rows = [(row["value"], row.get("note"))
            for row in plan["lines"] if row.get("key") == "source"]
    assert rows == [(["tally/**", "tools/**"], NOTE)], rows
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["tally/**", "tools/**"], _line(root)
    assert _line(root) == 'source = ["tally/**", "tools/**"]'


# ---------------------------------------------------------- a hub's member ---


def test_a_hub_member_keeps_its_catch_all(tmp_path):
    """The named limit, pinned: at a hub the clause is the top level's
    alone — an approved file whose `[[repo]]` table names a member's source
    replaces nothing of the member's, and the member's entry keeps
    `source = ["**"]` until a person names its folders."""
    from . import hub_project
    from .state_fixtures import approve_spec, open_cycle
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    hub = hub_project.make_hub(tmp_path)
    entries = _entry_sources(hub)
    assert entries, "no [[repo]] entries in the hub's factory.toml"
    for name, source in entries.items():
        assert source == ["**"], (name, source)
    _write_toolchain(
        hub, WHOLE + '\n[[repo]]\nname = "api"\n[repo.paths]\n'
        'source = ["app/**"]\n')
    open_cycle(hub)
    approve_spec(hub)
    plan = toolchain_plan(hub)
    assert plan["state"] == "pending", plan
    assert all(row.get("table") != "paths" or row.get("key") != "source"
               for row in plan["lines"]), plan["lines"]
    applied = toolchain_apply(hub)
    assert applied["state"] == "applied", applied
    after = _entry_sources(hub)
    for name, source in after.items():
        assert source == ["**"], (name, source,
                                  "a member's catch-all was replaced")


# ----------------------------------------------------------------- the pages ---


def test_the_pages_say_how_to_keep_the_catch_all():
    """Term (iii), the two design pages under the directories the manifest
    lists: the exception stated where D39's answer 2 stands, and the keeper
    spelling the cells prove — `source = ["**/*"]` — on each page; the
    hub's limit on the configuration page. D39's dated amendment item is
    checked by reading the page itself, not by a test of ``next/``: a root
    page travels in no directory ``MANIFEST.toml`` lists."""
    from tests.design import design_path

    toolchain_page = design_path("artifacts/toolchain.md").read_text(
        encoding="utf-8")
    assert "Unset in `factory.toml` means" in toolchain_page
    assert 'for the class `source` alone the value `["**"]` exactly' \
        in toolchain_page
    assert "counts as unset" in toolchain_page
    assert "the toolchain's line replaces it in place" in toolchain_page
    assert "names no `[paths].source` leaves it" in toolchain_page
    assert '`source = ["**/*"]`' in toolchain_page
    assert "(D39, answer 2, as amended)" in toolchain_page

    configuration = design_path("topics/project-configuration.md").read_text(
        encoding="utf-8")
    assert '(D39, answer 2, as amended)' in configuration
    assert '`source = ["**/*"]`' in configuration
    assert "At a hub the" in configuration
    assert ("exception is the top level's alone: a member's `[[repo]]` "
            "entry keeps its catch-all until a person names") in configuration
