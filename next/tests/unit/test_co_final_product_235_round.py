"""The round co-final-product-235's own tests: the entries whose home is no
landed file. ORCH-581's two polls through the real dispatcher, and the
words of ORCH-580 pinned where they stand."""

import io
import json
import sys
import types
from pathlib import Path

from tests.design import design_path
from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.cli import dispatch
from vsdd.gates import gate_wave


def _two_story_world(tmp_path):
    """A wave of two stories: the first delivered, the second waiting on a
    person — the settle builders' world
    (tests/unit/test_gate_wave_settle.py)."""
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open

    ns = wave_project.make(tmp_path, [STORY, "S-9.02"], name="proj")
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED})
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked S-9.02\n\nWaiting.\n",
                  subject="S-9.02", reason=BLOCKED_REASONS[0])
    wave_project.set_keys(ns.root, "commands", build="", lint="",
                          test=f"{sys.executable} tools/junit_runner.py",
                          test_report="junit:build/junit.xml")
    return ns


def _moving_schedule(monkeypatch):
    """The schedule stand-in that really moves (the settle builders' move)."""
    module = types.ModuleType("vsdd.gates.schedule")

    def move(root, cycle, wave, stories):
        from vsdd.state.cycles import closure_update

        def mutate(record: dict) -> None:
            waves = record.setdefault("waves", {})
            left = [one for one in waves.get(wave, []) if one not in stories]
            waves[wave] = left
            nxt = waves.setdefault("W-02", [])
            nxt.extend(one for one in stories if one not in nxt)

        closure_update(root, cycle, "plan", "", mutate)
        return "W-02"

    module.move_stories = move
    module.wave_scenarios = lambda *a, **k: []
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", module)


def test_second_settle_poll_carries_the_moved_stories(tmp_path, monkeypatch):
    """ORCH-581 through the real dispatcher with two polls: the answer of
    the poll that collects the final one carries the stories the call that
    started the job moved. Measured on the base: the second poll answered
    ``metrics.moved: []`` (2026-12-07)."""
    ns = _two_story_world(tmp_path)
    _moving_schedule(monkeypatch)

    from tests.unit import story_ready

    def play():
        o, e = io.StringIO(), io.StringIO()
        env = {"HOME": str(tmp_path),
               "VSDD_CALLER": story_ready.write_caller(ns.root)}
        code = dispatch.main(["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
                              "--run", ns.run, "--settle", "--json", "--wait", "120"],
                             stdout=o, stderr=e, stdin_tty=True, environ=env)
        answer = json.loads(o.getvalue().strip()) if o.getvalue().strip() else {}
        assert answer, e.getvalue()
        return code, answer

    code, first = play()
    assert code == 0, first
    assert (first.get("metrics") or {}).get("moved") == ["S-9.02"], first
    code, second = play()
    assert code == 0 and second.get("passed") is True, second
    assert (second.get("metrics") or {}).get("moved") == ["S-9.02"], second


def test_cached_answer_keeps_the_record_moved_stories(tmp_path, monkeypatch):
    """ORCH-581, the record half: the evidence record keeps the moved
    stories of the call that started the job, and a later poll's answer
    carries them even when that poll itself moved nothing."""
    ns = _two_story_world(tmp_path)
    _moving_schedule(monkeypatch)
    from tests.unit import story_ready

    def play():
        o, e = io.StringIO(), io.StringIO()
        env = {"HOME": str(tmp_path),
               "VSDD_CALLER": story_ready.write_caller(ns.root)}
        code = dispatch.main(["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
                              "--run", ns.run, "--settle", "--json", "--wait", "120"],
                             stdout=o, stderr=e, stdin_tty=True, environ=env)
        answer = json.loads(o.getvalue().strip()) if o.getvalue().strip() else {}
        assert answer, e.getvalue()
        return code, answer

    _code, _first = play()
    import subprocess

    head = subprocess.run(["git", "rev-parse", "develop"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    from vsdd.state.gate_evidence import evidence_read

    record = evidence_read(ns.root, ns.wave, "wave", head)
    assert record is not None and record.get("passed") is True
    assert record.get("moved") == ["S-9.02"], record
    _code, second = play()
    assert (second.get("metrics") or {}).get("moved") == ["S-9.02"], second


def test_descoped_docstring_says_internal_error():
    """ORCH-580: the reader's docstring says what the gate answers for a
    closure that does not parse — the dispatcher's internal error that
    names the path, exit 2, nothing measured."""
    text = gate_wave._descoped.__doc__ or ""
    assert "the dispatcher's internal error" in text
    assert "exit 2" in text and "nothing measured" in text


def test_page_says_a_closure_that_cannot_be_read_stops_the_gate():
    """ORCH-580: the command's page carries the sentence."""
    page = design_path("commands/gate-wave.md").read_text(encoding="utf-8")
    assert "A story closure that cannot be read stops the gate" in page


def test_page_names_the_suite_row_for_a_record_that_cannot_be_applied():
    """C1-2: the page's sentence on a record that is served and cannot be
    applied names the refusal the hand-commit listing gives wherever the
    listing is on — when the record's file does not parse, and when its
    summary cannot be applied while the listing starts at the baseline —
    and the suite row's line elsewhere; the lint row is judged by its exit
    where the summary cannot be applied, and is a crash of the check where
    the file does not parse."""
    page = " ".join(
        design_path("commands/gate-wave.md").read_text(encoding="utf-8").split())
    assert ("a record that is served and cannot be applied refuses the part "
            "before any measurement with `history_unmeasured: <reason>` "
            "wherever the gate's hand-commit listing is on — the target "
            "branch's configured remote is one the repository lists and "
            "fetches the branch of its own name, or the branch names none "
            "and the repository has one remote — when the record's file does "
            "not parse, for the listing reads every record first (at a hub "
            "every member's part whose listing is on is refused by one "
            "member's file), and when its summary cannot be applied while "
            "the listing starts at the baseline, no wave before this one "
            "being closed; elsewhere it fails the suite row with `the "
            "baseline could not be applied: <reason>`, and the lint row is "
            "judged by its exit, its metrics naming the error, where the "
            "summary cannot be applied, or fails as a crash of its check, "
            "`check lint crashed: StoreCorrupt: <reason>`, where the file "
            "does not parse.") in page


def test_evidence_schema_declares_moved():
    """C1-3: the evidence record's schema names the wave record's `moved`
    key the ORCH-581 fix writes, and the shipped copy carries the same
    schema (the two are kept in step)."""
    spec = json.loads(
        design_path("schemas/evidence-record.schema.json").read_text(encoding="utf-8"))
    moved = spec["properties"]["moved"]
    assert moved["type"] == "array"
    assert moved["items"] == {"type": "string"}
    assert "Wave records" in moved["description"]
    assert "moved" not in spec["required"]
    schema_path = (
        Path(__file__).resolve().parents[2]
        / "plugins" / "vsdd-factory" / "schemas" / "evidence-record.schema.json"
    )
    shipped = json.loads(schema_path.read_text(encoding="utf-8"))
    assert shipped == spec, "the shipped evidence-record schema follows the spec's"
