"""The step store's door (O-STORE; plan widen/wave-4/origin-refusals.md 7,
``st``): the product default is ``None`` — no verdict at all is a refusal —
and the suite's fixture bends it for every call that passes none."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from vsdd.state.store import StoreRefused
from vsdd.state.steps import store_step

FRESH = (
    "import sys;"
    "sys.path.insert(0, {py!r});"
    "from vsdd.state.steps import store_step;"
    "print(store_step.__kwdefaults__['origin']);"
    "print([m for m in sys.modules if m.startswith('vsdd.rules')])"
)


def a_result(p, **changes) -> dict:
    from tests.hooks import rule_projects

    result = rule_projects.step_result(p)
    result.update(changes)
    return result


def test_door(tmp_path):
    """With the suite's default put back: no verdict and each state refuse,
    nothing written; shipped stores."""
    from tests.hooks import rule_projects
    from tests.unit.caller_markers import shipped

    p = rule_projects.story_project(tmp_path)

    def snapshot() -> dict:
        state = {}
        for path in sorted((p.root / ".factory").rglob("*")):
            if path.is_file():
                state[str(path.relative_to(p.root))] = path.read_bytes()
        return state

    before = snapshot()

    with pytest.raises(StoreRefused) as excinfo:
        store_step(p.root, a_result(p), "vsdd-factory:implementer", "", agent_id="a-1",
                   origin=None)
    assert excinfo.value.code == "not_shipped_run"
    message = excinfo.value.args[0]
    assert message.startswith("[origin/unjudged] ")
    assert "Do not return this result again." in message
    for state, keys in (("main_session", []), ("not_shipped", []),
                        ("not_shipped", ["scriptPath"]),
                        ("unreadable", []), ("session_cleared", [])):
        origin = dict(shipped())
        origin["state"] = state
        origin["keys"] = list(keys)
        with pytest.raises(StoreRefused) as state_exc:
            store_step(p.root, a_result(p), "vsdd-factory:implementer", "", agent_id="a-1",
                       origin=origin)
        assert state_exc.value.code == "not_shipped_run"
        assert state_exc.value.args[0].startswith(f"[origin/{state}] "), (state, keys)

    # The refusals wrote nothing at all (O-STORE's row: nothing is written,
    # so no verdict counts the pass and no checkpoint reads it).
    assert snapshot() == before

    stored = store_step(p.root, a_result(p), "vsdd-factory:implementer", "",
                        agent_id="a-1", origin=shipped())
    assert stored["agent_type"] == "vsdd-factory:implementer"
    from vsdd.state.steps import step_read

    read = step_read(p.root, p.run, "story/%s/implement.1" % p.story)
    assert read is not None and read["status"] == "done"


def test_door_default_put_back(tmp_path, monkeypatch):
    """ORDER 1.2 rule 3, the leg later units copy: with the suite's fixture
    default put back by ``monkeypatch``, a call that passes no ``origin``
    takes the product's ``None`` — refused, nothing written."""
    from tests.hooks import rule_projects

    p = rule_projects.story_project(tmp_path)
    monkeypatch.setitem(store_step.__kwdefaults__, "origin", None)
    before = state_snapshot(p.root)
    with pytest.raises(StoreRefused) as excinfo:
        store_step(p.root, a_result(p), "vsdd-factory:implementer", "", agent_id="a-1")
    assert excinfo.value.code == "not_shipped_run"
    assert excinfo.value.args[0].startswith("[origin/unjudged] ")
    assert state_snapshot(p.root) == before


def state_snapshot(root) -> dict:
    state = {}
    for path in sorted((root / ".factory").rglob("*")):
        if path.is_file():
            state[str(path.relative_to(root))] = path.read_bytes()
    return state


def test_no_origin_key(tmp_path):
    """The stored record holds no ``origin``: the verdict rides the hook
    context, never the step record."""
    from tests.hooks import rule_projects
    from tests.unit.caller_markers import shipped

    p = rule_projects.story_project(tmp_path)
    record = store_step(p.root, a_result(p), "vsdd-factory:implementer", "",
                        agent_id="a-1", origin=shipped())
    assert "origin" not in record


def test_fresh(tmp_path):
    """A fresh interpreter's default is ``None``, and importing the store
    imports no module of ``vsdd.rules`` (rn::light's store side)."""
    plugin_py = str(Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py")
    proc = subprocess.run(
        [sys.executable, "-B", "-c", FRESH.format(py=plugin_py)],
        capture_output=True, text=True, env={"HOME": str(tmp_path), "PATH": ""},
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert lines[0] == "None"
    assert lines[1] == "[]"
