"""Settle (plan gate-wave.md D10, 5.1 b-d, rows 6 and 7): the stories that
wait on a person move with their dependents, pending blocks the measurement,
and an emptied wave is measured with base ``H``."""

import sys
import types

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import gate_wave

GOOD = gate_project.BLADE_FIXED


def _make(tmp_path, stories, deps=None, name="proj"):
    return wave_project.make(tmp_path, stories, deps=deps, name=name)


def _waiting(ns, story):
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open

    decision_open(
        ns.root,
        cycle=ns.cycle,
        kind="blocked",
        packet=f"# blocked {story}\n\nWaiting.\n",
        subject=story,
        reason=BLOCKED_REASONS[0],
    )


def _head(root) -> str:
    import subprocess

    return subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def _base(ns, story) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "story", story) or {}
    return (closure.get("delivery") or {}).get("base", "") or _head(ns.root)


def _patch_schedule(monkeypatch, moves):
    module = types.ModuleType("vsdd.gates.schedule")

    def move(root, cycle, wave, stories):
        """P4's promise: one ``closure_update`` of the plan closure that
        moves the stories to the next wave in id order."""
        from vsdd.state.cycles import closure_update

        moves.append(list(stories))

        def mutate(record: dict) -> None:
            waves = record.setdefault("waves", {})
            left = [one for one in waves.get(wave, []) if one not in stories]
            waves[wave] = left
            nxt = waves.setdefault("W-02", [])
            nxt.extend(one for one in stories if one not in nxt)

        closure_update(root, cycle, "plan", "", mutate)
        return "W-02"

    module.move_stories = move
    module.wave_scenarios = lambda root, cycle, wave: []
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", module)


def _case(tmp_path, letters, deps, states, name):
    """One example: the named stories admitted; ``d`` delivered, ``w``
    waiting on a person, ``u`` neither."""
    rename = dict(zip(["A", "B", "C", "D"], ["S-9.01", "S-9.02", "S-9.03", "S-9.04"]))
    parsed = {rename[k]: [rename[one] for one in v] for k, v in (deps or {}).items()}
    ns = wave_project.make(tmp_path, [rename[a] for a in letters], deps=parsed, name=name)
    for letter, state in states.items():
        story = rename[letter]
        if state == "w":
            _waiting(ns, story)
        elif state == "d":
            wave_project.deliver(ns, story, {"tally/blade.py": GOOD} if story == STORY else {})
    return ns, rename


EXAMPLES = [
    # (letters, deps, states), moved-letters, pending-letters
    (["A", "B"], {}, {"A": "d", "B": "d"}, [], []),
    (["A", "B"], {}, {"A": "d", "B": "w"}, ["B"], []),
    (["A", "B", "C"], {"C": ["B"]}, {"A": "d", "B": "w", "C": "u"}, ["B", "C"], []),
    (["A", "B"], {"A": ["B"]}, {"A": "d", "B": "w"}, [], ["B"]),
    (["B", "C"], {"C": ["B"]}, {"B": "w", "C": "u"}, ["B", "C"], []),
    (["B", "C", "D"], {"C": ["B"], "D": ["C"]},
     {"B": "w", "C": "u", "D": "d"}, [], ["B", "C"]),
]


def test_settle_examples(tmp_path, monkeypatch):
    """D10 by hand: for each example, the moved stories and those still
    pending (plan section 7, ``settle::examples``)."""
    for n, ((letters, deps, states, want_moved, want_pending),) in enumerate(
            [(example,) for example in EXAMPLES]):
        ns, rename = _case(tmp_path, letters, deps, states, name=f"case{n}")
        moves: list = []
        _patch_schedule(monkeypatch, moves)
        moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
        pending = gate_wave._pending(ns.root, ns.cycle, ns.wave)
        got_moved = sorted(moved)
        got_pending = sorted(pending)
        assert got_moved == sorted(rename[m] for m in want_moved), (n, states)
        assert got_pending == sorted(rename[p] for p in want_pending), (n, states)
        monkeypatch.undo()
        _patch_schedule(monkeypatch, moves)


def test_no_settle_flag_moves_nothing(tmp_path, monkeypatch):
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "w"}, "noflag")[0]
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, False)
    assert moved == []
    assert gate_wave._pending(ns.root, ns.cycle, ns.wave) == ["S-9.02"]


def test_settle_moves_waiting_and_measures_without_it(tmp_path, monkeypatch):
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "w"}, "moves")[0]
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert moved == ["S-9.02"]
    assert gate_wave._pending(ns.root, ns.cycle, ns.wave) == []
    ctx = wave_project.job_context(
        ns.root, wave=ns.wave, cycle=ns.cycle, run=ns.run, head=_head(ns.root),
        base=_base(ns, STORY), branch="develop", moved=moved)
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", schedule)
    output = gate_wave.work(ctx)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["moved"] == ["S-9.02"]
    assert [one["id"] for one in output["stories"]] == [STORY]


def test_pending_blocks(tmp_path, monkeypatch):
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "u"}, "pending")[0]
    _patch_schedule(monkeypatch, [])
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is True and result["passed"] is False
    assert result["pending"] == ["S-9.02"]
    assert result["error"] == "stories not yet delivered: S-9.02"
    assert result["metrics"]["moved"] == []
    # nothing was measured: no evidence directory for the wave
    assert not (ns.root / ".factory" / "local" / "evidence" / ns.wave).exists()


def test_settle_emptied_wave(tmp_path, monkeypatch):
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "w", "B": "w"}, "empty")[0]
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert sorted(moved) == sorted(ns.stories)
    assert gate_wave._pending(ns.root, ns.cycle, ns.wave) == []


def test_schedule_missing(tmp_path, monkeypatch):
    """5.1 b: without the schedule a settle needs, the measure refuses loud —
    proved with the module made absent, on a tree that ships it too."""
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "w"}, "missing")[0]
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", None)  # the import halts
    result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=True)
    assert result["ok"] is False
    assert result["error"].startswith("the schedule is not built:")


def test_corrupt_closure_and_unsafe_waves(tmp_path, monkeypatch):
    ns = _case(tmp_path, ["A"], {}, {"A": "u"}, "corrupt")[0]
    plan = ns.root / ".factory" / "cycles" / ns.cycle / "units" / "plan.json"
    plan.write_text("{not json")
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is False
    assert "plan.json" in result["error"]
    plan.unlink()
    wave_project._place(ns.root, ns.cycle, ns.wave, [STORY])
    for unsafe in ("../x", "W 1", "W-é"):
        result = gate_wave.measure(ns.root, unsafe, ns.run)
        assert result["ok"] is False
        assert "places no wave" in result["error"]


def test_delivered_never_moved(tmp_path, monkeypatch):
    """5.3's proof: a delivered story never moves, whatever its decisions
    say; only an undelivered waiter moves."""
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "w"}, "delivered")[0]
    _waiting(ns, "S-9.01")  # the delivered story waits on a person too
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert moved == ["S-9.02"]
    assert moves == [["S-9.02"]]
    from vsdd.state.story_unit import position

    assert position(ns.root, ns.cycle, "S-9.01") == "delivered"


def test_unreadable_story(tmp_path, monkeypatch):
    """5.1 c: a story whose file does not load refuses, naming it, and
    nothing moves."""
    ns = _case(tmp_path, ["A", "B"], {"B": ["A"]}, {"A": "d", "B": "u"}, "unread")[0]
    _waiting(ns, "S-9.02")  # it waits, so the settle walks the dependencies
    (ns.root / ".factory" / "stories" / "E-9" / "S-9.02.md").write_text(
        "---\nid: S-9.02\ntitle: \"x\nstatus: draft\n", encoding="utf-8")  # no frontmatter
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    result = gate_wave.measure(ns.root, ns.wave, ns.run, settle=True)
    assert result["ok"] is False
    assert "S-9.02" in result["error"] and "does not load" in result["error"]
    assert result["subject"] == ns.wave
    assert moves == []  # nothing moved


def test_rejected_pending(tmp_path, monkeypatch):
    """A story whose blocking decision was settled as rejected does not
    wait: it stays pending, and no story moves for it."""
    ns = _case(tmp_path, ["A", "B"], {}, {"A": "d", "B": "w"}, "rejected")[0]
    _waiting(ns, "S-9.02")
    from vsdd.state.decisions import decisions_list, settle_decision

    settled = [
        ident
        for ident, _record in decisions_list(ns.root, cycle=ns.cycle)
        if ident.startswith("blocked.")
    ]
    assert settled, "the fixture opened no blocked decision"
    settle_decision(ns.root, settled[0], "descope", [], "not wanted", "the session")
    moves: list = []
    _patch_schedule(monkeypatch, moves)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert moved == []
    assert gate_wave._pending(ns.root, ns.cycle, ns.wave) == ["S-9.02"]
