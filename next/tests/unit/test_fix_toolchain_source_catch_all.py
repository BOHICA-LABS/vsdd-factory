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

import pytest

from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from ._repo import set_keys
from .survey_plan_project import step_record
from .test_packet_sections_units import (
    FIXTURES,
    _mounted,
    _run,
    _spec_close,
    _write_toolchain,
)

WHOLE = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
NAMED = WHOLE + 'source = ["tally/**"]\n'
COMMANDS_ONLY = (FIXTURES / "toolchain-commands.toml").read_text(encoding="utf-8")
REFUSED = (FIXTURES / "toolchain-recovered.toml").read_text(encoding="utf-8")

#: The note the plan's source row carries where the clause applies, and the
#: packet line the spec frame's own form gives it.
NOTE = "replaces the catch-all init wrote"

#: The matrix of the predicate (fix-toolchain-source-catch-all-C2-1, the
#: ruling of 07:07 on 2026-12-06): a value is ABSOLUTE when it begins with a
#: slash, with a backslash, with a tilde, or with a colon as its second
#: character (a drive letter's form, with either slash or no slash after it)
#: — the law ``state.sync._local_paths_of`` holds for a pushed
#: ``factory.toml``, a backslash root beside it — in every class and in a
#: member's entry. The one home of the list: the matrix test reads it, and
#: the loader pin in test_co_final_product_62_round.py reads it, so the
#: three cannot drift apart.
ABSOLUTE_MATRIX = (
    "/tally/**",
    "\\tally\\**",
    "~/tally/**",
    "~amy/tally/**",
    "C:/tally/**",
    "C:\\tally\\**",
    "C:x",
    "1:x",
)

#: The relative shapes the bound keeps taken: a plain glob, the catch-all,
#: its keeper spelling, and a leading ``./``.
RELATIVE_MATRIX = ("tally/**", "**", "**/*", "./tally/**")

#: The refused relative shape (C1-2 (4)): ORCH-915 (i) refuses any ``..``
#: segment, so ``../above/**`` keeps its place in the predicate matrix —
#: the three readers compared, the sync's law included — as a refused cell
#: beside the absolute matrices (on the base it was taken).
REFUSED_RELATIVE = ("../above/**",)

#: The file's refusal sentence for each refused matrix value, written out
#: word for word (C1-2 (3)): the expectation is pinned in the test's own
#: words, not computed from the product's own
#: ``path_class_fault``/``paths_sentence``, so a wording change is a
#: reading, not a pass.
FILE_SENTENCE_OF = {
    "/tally/**":
        "[paths].tests holds an absolute path: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "\\tally\\**":
        "[paths].tests holds an absolute path: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "~/tally/**":
        "[paths].tests holds a path that begins with a tilde: a path class "
        "holds globs relative to the project's root; the file is refused "
        "whole (D9)",
    "~amy/tally/**":
        "[paths].tests holds a path that begins with a tilde: a path class "
        "holds globs relative to the project's root; the file is refused "
        "whole (D9)",
    "C:/tally/**":
        "[paths].tests holds a drive letter: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "C:\\tally\\**":
        "[paths].tests holds a drive letter: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "C:x":
        "[paths].tests holds a drive letter: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "1:x":
        "[paths].tests holds a drive letter: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)",
    "../above/**":
        "[paths].tests holds a path that climbs out of the project: a path "
        "class holds globs relative to the project's root; the file is "
        "refused whole (D9)",
}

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
    # the class the file names holds a file of its own before the close
    # reads its packet (ORCH-915 (iii): a class that classes no file is
    # held back at the application)
    _sample_files(root)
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
    is replaced for the class `source` alone, the value `["**"]` and its
    `./` spelling (ORCH-915 (ii)); every other set value stands; `[]` is
    the unset key, planned with no note; a file that names no source, and
    one whose own source is the catch-all, leave it; `docs = ["**"]` and
    `tests = ["**"]` are never replaced."""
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
         '[paths]\nsource = ["tally/**"]\n', (["tally/**"], NOTE),
         ["tally/**"]),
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
        # each fixture gains one file of the class it names (ORCH-915 (iii))
        _sample_files(root)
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
    _sample_files(root)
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
    # row is planned. OLD: the class source alone was replaced. NEW
    # (ORCH-915 (iii)): docs = ["**"] claims the whole tree, so the planted
    # tally file classes docs and the source line WAITS — the catch-all
    # stands, the plan's waited line says so, and nothing is applied.
    assert all(row.get("key") != "docs" for row in plan["lines"]), plan["lines"]
    assert all(row.get("key") != "source" for row in plan["lines"]), plan["lines"]
    assert plan.get("waited"), plan
    applied = toolchain_apply(root)
    # the file's [commands] rows are pending and applied; the source line
    # waits (C1-2 (2): the state is named exactly, not as a tuple)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["**"], _line(root)
    assert _line(root, "docs") == 'docs = ["**"]', _line(root, "docs")

    # and `tests = ["**"]` likewise: a set value of another class stands,
    # and the source line waits while it claims the whole tree
    root = _mounted(tmp_path / "tests", name="tests")
    _sample_files(root)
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
    assert all(row.get("key") != "source" for row in plan["lines"]), plan["lines"]
    assert plan.get("waited"), plan
    applied = toolchain_apply(root)
    # the [commands] rows applied, the source line waits (C1-2 (2))
    assert applied["state"] == "applied", applied
    assert _source(root) == ["**"], _line(root)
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


def _ingest_world(tmp_path, *, source, body, plants=("tally/stats.py",
                                                     "tools/lint.py")):
    """The ingest frame's world: a recovered baseline's close with the
    configuration's source class set to `source` and the toolchain file's
    `body` written — a str, or a callable of the project root returning the
    file's text, for a body that names the project's own path. The fixture
    gains one file of the class the body names (ORCH-915 (iii): a class
    that classes no file is held back at the application). Returns
    ``(root, run_id, lines)``, the lines the row answers, asked in
    process."""
    from vsdd.state.surveys.row_ingest_packet import recovered_toolchain

    root = sup.make(tmp_path)
    set_keys(root, "paths", source=source)
    for rel in plants:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("X = 1\n", encoding="utf-8")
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
    """C1-2 and, since fix-toolchain-source-catch-all-C2-1, case one: a
    [paths].source that holds the project's absolute path is refused at the
    file's own check, so the row answers the refusal's sentence — scrubbed,
    the machine's path out of the tracked text (D33-21) — and no planned
    [paths] line. Case two: a source list past the line budget
    (state/packets.py ``_LINE_BYTES``, 1,200 bytes — a 150-glob list
    measures 2,005 bytes unwritten) is cut at a word boundary and named
    with the ellipsis."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"],
        body=lambda root: f'[paths]\nsource = ["{root}/tally/**"]\n')
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: [paths].source holds "
        "an absolute path"), lines
    assert ("a path class holds globs relative to the project's root"
            in lines[0]), lines
    assert str(_root) not in lines[0], lines
    assert "[paths] source" not in lines[0], lines

    wide = '[paths]\nsource = [' + ", ".join(
        f'"g{n:03d}/**"' for n in range(150)) + ']\n'
    _more_root, _run_id_two, clipped = _ingest_world(
        tmp_path / "wide", source=["**"], body=wide,
        plants=("g000/m000.py",))
    assert len(clipped) == 1, clipped
    line = clipped[0]
    assert line.endswith(" … (replaces the catch-all init wrote)"), line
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


def _whole_ingest_packet(tmp_path, name, body, *, corrupt_factory=False):
    """The whole packet of an ingest close over a world `_ingest_world`
    makes, built as
    :func:`test_the_ingest_packet_prints_the_planned_paths_lines` builds
    its: the closing steps stored, the baseline gate held, the decision
    opened through the real packet path. `corrupt_factory` breaks
    ``factory.toml`` before the close, world d2's fault. Returns the
    packet's text."""
    from vsdd.gates.baseline import create
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    root, run_id, _lines = _ingest_world(tmp_path / name, source=["**"],
                                         body=body)
    if corrupt_factory:
        path = root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8")
                        + "\nthis is not toml [[[\n", encoding="utf-8")
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    create(root, "ingest", head=sup.sb.head_of(root))
    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    return (root / ".factory" / "cycles" / "_standing" / "decisions"
            / "spec.md").read_text(encoding="utf-8")


def test_the_recovery_block_stands_down_where_the_plan_is_refused(tmp_path):
    """co-final-product-65-C1-3, world j: a `[[repo]]` table naming no
    entry of a project that is no hub refuses the plan at its application —
    a fault the file's own check (`recovered_commands`) does not see. The
    packet holds the refusal's sentence and no `vsdd config set commands.`
    line: the base printed the set lines under "Set these before you
    approve" beside the sentence, two rows of one packet in disagreement
    (workflows/ingest.md, the close: "no line to set")."""
    body = COMMANDS_ONLY.rstrip("\n") \
        + '\n\n[paths]\nsource = ["tally/**"]\n\n[[repo]]\nname = "api"\n'
    packet = _whole_ingest_packet(tmp_path, "j", body)
    assert ("the recovered toolchain would be refused at its application"
            ) in packet, packet
    assert "vsdd config set commands." not in packet, packet
    assert "Set these before you approve" not in packet, packet


def test_the_recovery_block_stands_down_where_the_factory_does_not_load(
        tmp_path):
    """co-final-product-65-C1-3, world d2: a `factory.toml` that does not
    load refuses the plan, while the recovered reader reads it as all-unset
    and the base printed four `vsdd config set` lines whose typing answers
    "factory.toml is not TOML" — a line the product then refuses. The
    packet holds the refusal's sentence and no line to set."""
    packet = _whole_ingest_packet(tmp_path, "d2", COMMANDS_ONLY,
                                  corrupt_factory=True)
    assert ("the recovered toolchain would be refused at its application"
            ) in packet, packet
    assert "vsdd config set commands." not in packet, packet
    assert "Set these before you approve" not in packet, packet


def test_the_standing_approval_applies_the_recovered_source(tmp_path):
    """Under the standing approval a recovered file's source is applied
    over the catch-all, in place (the clause fix-packet-sections built)."""
    from .test_packet_sections_units import TOOLCHAIN_VALID
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    set_keys(root, "paths", source=["**"])
    # the class the recovered file names holds its files (ORCH-915 (iii))
    (root / "tally").mkdir(exist_ok=True)
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    (root / "tools").mkdir(exist_ok=True)
    (root / "tools" / "lint.py").write_text("X = 1\n", encoding="utf-8")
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
    # OLD: 'for the class `source` alone the value `["**"]` exactly'; NEW
    # (ORCH-915 (b), the confirm's finding: the page names both values of
    # the catch-all, `./**` read away at the load, and the waits sentence)
    assert 'its values are `["**"]` and `["./**"]`' in toolchain_page
    assert "is the catch-all's own value" in toolchain_page
    assert ("say that it waits and why" in toolchain_page)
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


# ----------------------------------------------- the absolute [paths] wall ---
#
# fix-toolchain-source-catch-all-C2-1 (the ruling of 07:07 on 2026-12-06):
# a toolchain file whose [paths] table — top level or a [[repo]] entry —
# holds an absolute value is refused whole at the file's own check. Measured
# through the real hook on the base 09d01ebe, such a file, once approved and
# applied over init's catch-all, OPENS the source wall of the two callers
# denied source: the holdout-evaluator and the scenario-reviewer both read
# the source file, exit 0. The predicate's one home is vsdd.config; the
# loader's seat is a later round's (see the loader pin in
# test_co_final_product_62_round.py).

ABSOLUTE_REFUSAL = ("[paths].source holds an absolute path: a path class "
                    "holds globs relative to the project's root; the file "
                    "is refused whole (D9)")

MEMBER_REFUSAL = ("[[repo]] sub: [paths].source holds an absolute path: a "
                  "path class holds globs relative to the project's root; "
                  "the file is refused whole (D9)")


def test_an_absolute_source_is_refused_and_the_walls_stand(tmp_path):
    """The wall measured through the real hook: a recovered file naming the
    project's absolute path as [paths].source is refused at its check, so
    nothing is planned or applied, the catch-all stands, and the
    holdout-evaluator and the scenario-reviewer are still refused the source
    file (allowed on the base 09d01ebe, where the standing approval applied
    the absolute glob over the catch-all and both callers read it, exit 0 —
    the red-first measurement of this test)."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    set_keys(root, "paths", source=["**"])
    _sample_files(root)
    body = COMMANDS_ONLY + f'\n[paths]\nsource = ["{root}/tally/**"]\n'
    _write_toolchain(root, body)
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "refused", plan
    assert ABSOLUTE_REFUSAL in plan["error"], plan
    applied = toolchain_apply(root)
    assert applied["state"] == "refused", applied
    assert applied["error"] == ABSOLUTE_REFUSAL, applied
    assert _source(root) == ["**"], _line(root)

    where = str(root)
    for agent in (EVALUATOR, SCENARIO):
        fired = _fire(root, agent, f"cat {where}/tally/stats.py")
        assert _denied(fired), (agent, fired)


def test_the_refusal_reaches_every_reader(tmp_path):
    """The readers the ruling names: the file's own check, the write judge
    of the kind toolchain, toolchain_plan, `vsdd validate` and the ingest
    row each answer the refusal's sentence — the value never printed
    (D33-21) — and no [paths] line is planned."""
    from vsdd.state.artifacts import check_paths
    from vsdd.state.toolchain import file_refusal, toolchain_plan

    root = sup.make(tmp_path)
    body = COMMANDS_ONLY + '\n[paths]\nsource = ["/srv/tally/**"]\n'
    _write_toolchain(root, body)

    assert file_refusal(body) == ABSOLUTE_REFUSAL

    plan = toolchain_plan(root)
    assert plan["state"] == "refused", plan
    assert plan["error"] == ABSOLUTE_REFUSAL, plan
    assert plan["lines"] == [], plan

    rel = ".factory/specs/architecture/toolchain.toml"
    problems = [p for p in check_paths(root, [rel], config=None,
                                       references=False)
                if p.code == "toolchain_refused"]
    assert len(problems) == 1, [p.__dict__ for p in problems]
    assert ABSOLUTE_REFUSAL in problems[0].message, problems[0].__dict__

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "validate", "--json", key=key,
                               tmp=tmp_path)
    payload = json.loads(out) if out.strip().startswith("{") else {}
    named = [p for p in payload.get("problems", [])
             if p.get("code") == "toolchain_refused"]
    assert len(named) == 1, payload
    assert ABSOLUTE_REFUSAL in named[0]["message"], payload

    _other, _run_id, lines = _ingest_world(
        tmp_path / "row", source=["**"],
        body=COMMANDS_ONLY + '\n[paths]\nsource = ["/srv/tally/**"]\n')
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: [paths].source holds "
        "an absolute path"), lines
    assert "/srv/tally/**" not in lines[0], lines


def test_the_spec_frame_names_the_absolute_refusal(tmp_path, monkeypatch):
    """The spec frame's packet: a close whose toolchain file names an
    absolute [paths].source prints the refusal's sentence and no [paths]
    line, in the words of refused_at_application (the file is committed
    first: a state flush of it would refuse the survey, as the landed
    refused-file test arranges it)."""

    def _commit(root):
        import subprocess

        subprocess.run(["git", "add", "specs/architecture/toolchain.toml"],
                       cwd=root / ".factory", check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "test: the absolute glob"],
                       cwd=root / ".factory", check=True, capture_output=True)

    root, data = _spec_close(
        tmp_path, monkeypatch,
        toolchain=COMMANDS_ONLY + '\n[paths]\nsource = ["/srv/tally/**"]\n',
        ready=_commit)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert (
        "- the toolchain file would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: [paths].source holds "
        "an absolute path"
    ) in packet, packet
    assert "a path class holds globs relative to the project's root" in packet
    assert "- [paths]" not in packet, packet
    assert "/srv/tally/**" not in packet, packet


def _sync_refusal(root, value: str) -> str:
    """``state.sync._local_paths_of``'s answer for a pushed factory.toml
    whose ``[paths].tests`` holds ``value``: the message, ``""`` when fine."""
    import subprocess

    from vsdd.state.sync import _local_paths_of

    set_keys(root, "paths", tests=[value])
    repo = root / ".factory"
    subprocess.run(["git", "add", "-A", "--", "factory.toml"], cwd=repo,
                   check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "test: the pushed value"],
                   cwd=repo, check=True, capture_output=True)
    return _local_paths_of(repo, "HEAD")


@pytest.mark.parametrize("value", ABSOLUTE_MATRIX + REFUSED_RELATIVE
                         + RELATIVE_MATRIX)
def test_the_predicate_matrix(tmp_path, value):
    """Every matrix value through the three readers that must not drift
    apart: the predicate, the file's own check, and the sync's law for a
    pushed factory.toml (``_local_paths_of``). Refused where no glob
    relative to the project's root — the absolute shapes and, beside them,
    the refused relative cell ``../above/**`` (C1-2 (4): it keeps its
    three-reader comparison) — and taken where relative. The file's law is
    never weaker than the sync's law for the same value (the sync's law
    predates the backslash root, which the ruling adds for the file's check
    alone; the sync's own message names the value — D33-21 forbids that
    only for the toolchain file's sentence). OLD: the file's sentence was
    pinned to the words ``an absolute path``, then (ORCH-915 (i)) recomputed
    from the product's own ``path_class_fault``/``paths_sentence``; NEW
    (C1-2 (3)) it is written out word for word per value, the tilde and
    drive-letter cells with them, so the pinned words are the test's own."""
    from vsdd.config import absolute_path_faults, is_absolute_path
    from vsdd.state.toolchain import file_refusal

    in_absolute = value in ABSOLUTE_MATRIX
    refused = in_absolute or value in REFUSED_RELATIVE
    given = tomllib.loads(f"[paths]\ntests = ['{value}']\n")
    faults = absolute_path_faults(given)
    assert bool(faults) is refused, (value, faults)
    assert is_absolute_path(value) is in_absolute, value

    body = COMMANDS_ONLY + f"\n[paths]\ntests = ['{value}']\n"
    file_answer = file_refusal(body)
    if refused:
        assert file_answer == FILE_SENTENCE_OF[value], (value, file_answer)
    else:
        assert file_answer == "", (value, file_answer)

    sync = _sync_refusal(_mounted(tmp_path / value.replace("/", "_")
                                 .replace("\\", "_").replace(":", "_")
                                 .replace("~", "u")), value)
    if sync:
        assert in_absolute, (value, sync)
    if value in ("/tally/**", "~/tally/**", "C:/tally/**"):
        assert sync.startswith("paths.tests holds "), (value, sync)


def test_absolute_path_faults_on_the_shapes_the_file_check_refuses_first():
    """The two arms of ``absolute_path_faults`` the file's own check cannot
    reach — ``_check_table`` refuses a ``[paths]`` value that is a bare
    string and a ``[[repo]]`` member that is not a table before the file's
    check runs — called directly, as the later loader's seat reads them
    (co-final-product-62-C1-2 part (2))."""
    from vsdd.config import absolute_path_faults

    # a [paths] value that is a bare string, not a list
    assert absolute_path_faults({"paths": {"source": "/x"}}) == [("", "source")]
    # a [[repo]] member that is not a table, beside one that is, whose
    # [paths] value is a bare string
    assert absolute_path_faults(
        {"repo": ["x", {"name": "a", "paths": {"docs": "~/d"}}]}
    ) == [("a", "docs")]
    assert absolute_path_faults({}) == []


#: The kind of each absolute matrix value, in the test's own words
#: (C1-2 (3)): the expectation below spells the whole sentence out and
#: reads nothing from the product's own
#: ``path_class_fault``/``paths_sentence``.
KIND_WORD_OF = {
    "/tally/**": "an absolute path",
    "\\tally\\**": "an absolute path",
    "~/tally/**": "a path that begins with a tilde",
    "~amy/tally/**": "a path that begins with a tilde",
    "C:/tally/**": "a drive letter",
    "C:\\tally\\**": "a drive letter",
    "C:x": "a drive letter",
    "1:x": "a drive letter",
}


@pytest.mark.parametrize("value", ABSOLUTE_MATRIX)
@pytest.mark.parametrize("placement", ("top", "member"))
@pytest.mark.parametrize("cls", ("tests", "harness", "ci", "repo_config",
                                 "manifests", "docs", "source"))
def test_the_file_check_refuses_an_absolute_paths_value(cls, placement, value):
    """The file's own check, over every class of [paths] and a member's
    entry: a value that is no glob relative to the project's root refuses
    the file whole (D9), the sentence naming the key — and the entry, where
    it is a member's — never the value (D33-21). OLD: every sentence said
    ``an absolute path``, then (ORCH-915 (i)) the expectation was computed
    from the product's own builders; NEW (C1-2 (3)) it is written out in
    the test's own words, the tilde and drive-letter cells naming their
    kind."""
    from vsdd.config import SPECS
    from vsdd.state.toolchain import file_refusal

    assert cls in SPECS["paths"]
    body = COMMANDS_ONLY + f"\n[paths]\n{cls} = ['{value}']\n"
    expected = (
        f"[paths].{cls} holds {KIND_WORD_OF[value]}: a path class holds "
        "globs relative to the project's root; the file is refused whole (D9)"
    )
    if placement == "member":
        body = (COMMANDS_ONLY + f"\n[[repo]]\nname = \"sub\"\n"
                f"[repo.paths]\n{cls} = ['{value}']\n")
        expected = (
            f"[[repo]] sub: [paths].{cls} holds {KIND_WORD_OF[value]}: a "
            "path class holds globs relative to the project's root; the "
            "file is refused whole (D9)"
        )
    answer = file_refusal(body)
    assert answer == expected, (body, answer)


@pytest.mark.parametrize("value", RELATIVE_MATRIX)
def test_the_file_check_takes_the_relative_globs(value):
    """The bound: no relative glob is refused — a plain glob, the catch-all,
    its keeper spelling, and a leading ``./`` (ORCH-915 (ii) reads it away
    and classes what the plain form classes) — in every class and in a
    member's entry. A glob that holds ``..`` is refused now, and is pinned
    in test_co_final_product_71_round.py."""
    from vsdd.config import SPECS
    from vsdd.state.toolchain import file_refusal

    for cls in SPECS["paths"]:
        body = COMMANDS_ONLY + f"\n[paths]\n{cls} = ['{value}']\n"
        assert file_refusal(body) == "", (cls, value, file_refusal(body))
        member = (COMMANDS_ONLY + f"\n[[repo]]\nname = \"sub\"\n"
                  f"[repo.paths]\n{cls} = ['{value}']\n")
        assert file_refusal(member) == "", (cls, value)


#: ORCH-917: the lists the mixed-list case gives the file's check — two
#: and of three members, the one absolute member first, in the middle and
#: last (in a list of two there is no middle). Every other member is a
#: clean relative glob, so the refusal hangs on the ONE absolute member,
#: whichever seat it sits in.
MIXED_LISTS = (
    # two members, the absolute one first
    ("/tally/**", "tally/**"),
    # two members, the absolute one last
    ("tally/**", "/tally/**"),
    # three members, first
    ("/tally/**", "tally/**", "docs/*.md"),
    # three members, middle
    ("tally/**", "/tally/**", "docs/*.md"),
    # three members, last
    ("tally/**", "docs/*.md", "/tally/**"),
)


@pytest.mark.parametrize("members", MIXED_LISTS)
@pytest.mark.parametrize("placement", ("top", "member"))
def test_the_file_check_refuses_a_list_with_one_absolute_member(
        placement, members):
    """ORCH-917: a ``[paths]`` list that holds ONE absolute member among
    relative ones refuses the file whole — the fault is read in any member,
    first, middle or last, of a list of two or of three, in the top table
    and in a member's entry. The sentence names the key (and the entry),
    never the value as typed (D33-21). OLD: every matrix test of this file
    gave its ``[paths]`` value as a list of one member, so with ``any``
    read as ``all`` in ``config.absolute_path_faults`` the whole round's
    three test files passed (189 of 189) and the line stood guarded by no
    test."""
    from vsdd.state.toolchain import file_refusal

    listing = ", ".join(f"'{one}'" for one in members)
    expected = (
        "[paths].source holds an absolute path: a path class holds globs "
        "relative to the project's root; the file is refused whole (D9)"
    )
    body = COMMANDS_ONLY + f"\n[paths]\nsource = [{listing}]\n"
    if placement == "member":
        body = (COMMANDS_ONLY + "\n[[repo]]\nname = \"sub\"\n"
                f"[repo.paths]\nsource = [{listing}]\n")
        expected = (
            "[[repo]] sub: [paths].source holds an absolute path: a path "
            "class holds globs relative to the project's root; the file is "
            "refused whole (D9)"
        )
    answer = file_refusal(body)
    assert answer == expected, (body, answer)
    for one in members:  # never the value as typed
        assert one not in answer, (one, answer)


SHAPE_REFUSAL = "[paths].source must be a list of strings, got a string"


def test_the_shape_refusal_names_the_kind_never_the_value(tmp_path):
    """ORCH-916: the shape check's refusal of a ``[paths]`` value that is no
    list of strings names the KIND it got and never the value (D33-21: the
    sentence is printed in the packets a person approves by, and the value
    can hold the project's absolute path). OLD: the sentence carried the
    value under ``{value!r}`` — a bare string, a nested list or a table
    holding the project's own path printed the machine's path into the
    plan's error and the ingest row; NEW it carries the kind (a string, a
    list that holds a list, a table, a number, a boolean, and TOML's date
    and time kinds: a date, a date and time, a time — the fallback's
    ``type(value).__name__`` spelled ``got date``, a Python type name).
    Through ``toolchain_plan`` and the ingest row, the project's path
    standing in neither."""
    from vsdd.state.toolchain import toolchain_plan

    root = sup.make(tmp_path)
    _write_toolchain(root, COMMANDS_ONLY + f'\n[paths]\nsource = "{root}/tally/**"\n')
    plan = toolchain_plan(root)
    assert plan["state"] == "refused", plan
    assert plan["error"] == SHAPE_REFUSAL, plan
    assert str(root) not in plan["error"], plan

    _other, _run_id, lines = _ingest_world(
        tmp_path / "row", source=["**"],
        body=lambda project: COMMANDS_ONLY
        + f'\n[paths]\nsource = "{project}/tally/**"\n')
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        "- the recovered toolchain would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: " + SHAPE_REFUSAL), lines
    assert str(tmp_path) not in lines[0], lines
    assert "/tally/**" not in lines[0], lines

    # the kind in the test's own words for every shape the check refuses,
    # each pinned, none of the sentences carrying a value
    from vsdd.state.toolchain import file_refusal

    for raw, kind in (
        ('"x/**"', "a string"),
        ("5", "a number"),
        ("true", "a boolean"),
        ('{ a = "x" }', "a table"),
        ('[["x/**"]]', "a list that holds a list"),
        ('["x/**", 5]', "a list that holds a number"),
        ('[{ a = "x" }]', "a list that holds a table"),
        ('["x/**", [5]]', "a list that holds a list that holds a number"),
        ("1979-05-27", "a date"),
        ("1979-05-27T07:32:00Z", "a date and time"),
        ("07:32:00", "a time"),
        ("[1979-05-27]", "a list that holds a date"),
    ):
        answer = file_refusal(COMMANDS_ONLY + f"\n[paths]\nsource = {raw}\n")
        assert answer == f"[paths].source must be a list of strings, got {kind}", (
            raw, answer)
