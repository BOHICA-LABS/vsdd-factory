"""The gate registry fixture proves itself (STACK-status-2).

The autouse fixture in ``tests/conftest.py`` stands over every test: it
loads the gate modules, and after each test it takes the registry and the
loaded marks back and fails the test that left a lookup's name changed.
Half of that promise is shown here by calling the fixture's two halves in
place — a stand-in left behind fails the caller and names the gate, a
taken-back one does not — and the whole of it by a child pytest session:
a test that leaves a stand-in behind fails there, a test that installs it
with ``monkeypatch.setitem`` passes.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import _gate_registry_judge, _gate_registry_snapshot

NEXT = Path(__file__).resolve().parents[2]


def _stand_in(root, subject, run, wait=0, retry=""):
    return {"ok": True, "passed": True, "state": "ok", "error": ""}


def test_a_stand_in_left_behind_fails_the_test_that_made_it():
    snapshot = _gate_registry_snapshot()
    if snapshot is None:
        pytest.skip("the shipped package is not importable")
    module, _registry, _marks = snapshot
    real = module._REGISTERED.get("spec")

    module.register_gate("spec", _stand_in)
    with pytest.raises(pytest.fail.Exception) as raised:
        _gate_registry_judge(snapshot)
    message = str(raised.value)
    assert "replaced" in message and "'spec'" in message, message
    # The marks stand as they were, so the message names the registry only.
    assert ", and the loaded marks" not in message
    # The judge took the snapshot back: the real gate stands again, so the
    # next test in the process is none the poorer for the leak.
    assert module._REGISTERED.get("spec") is real


def test_a_removed_real_gate_fails_the_test_that_made_it():
    snapshot = _gate_registry_snapshot()
    if snapshot is None:
        pytest.skip("the shipped package is not importable")
    module, _registry, _marks = snapshot
    real = module._REGISTERED.get("plan")

    del module._REGISTERED["plan"]
    with pytest.raises(pytest.fail.Exception) as raised:
        _gate_registry_judge(snapshot)
    message = str(raised.value)
    assert "removed" in message and "'plan'" in message, message
    assert ", and the loaded marks" not in message
    assert module._REGISTERED.get("plan") is real


def test_a_stand_in_under_an_unregistered_gate_fails_the_test_that_made_it():
    snapshot = _gate_registry_snapshot()
    if snapshot is None:
        pytest.skip("the shipped package is not importable")
    module, registry, marks = snapshot
    # One real gate is taken out of the snapshot lent to the judge, so a
    # stand-in under it is an addition, not a replacement — whatever the
    # gate modules of this tree register.
    real = module._REGISTERED["spec"]

    module.register_gate("spec", _stand_in)
    module._GATES_LOADED = False
    lent = (module, {k: v for k, v in registry.items() if k != "spec"}, marks)
    with pytest.raises(pytest.fail.Exception) as raised:
        _gate_registry_judge(lent)
    message = str(raised.value)
    assert "installed a stand-in gate over 'spec'" in message, message
    # The marks were left down, and the message says the judge took them
    # back with the registry.
    assert ", and the loaded marks" in message, message
    assert "spec" not in module._REGISTERED
    assert module._GATES_LOADED is True
    module._REGISTERED["spec"] = real


def test_a_test_that_takes_what_it_borrows_back_passes():
    snapshot = _gate_registry_snapshot()
    if snapshot is None:
        pytest.skip("the shipped package is not importable")
    module, _registry, _marks = snapshot
    stood_in = module._REGISTERED.get("spec")

    module.register_gate("spec", _stand_in)
    module._REGISTERED["spec"] = stood_in  # the test's own clean-up
    _gate_registry_judge(snapshot)  # no raise: the registry stands as it was

    module._REGISTERED["new-gate"] = _stand_in
    del module._REGISTERED["new-gate"]
    _gate_registry_judge(snapshot)  # no raise here either


LEAKING_TEST = '''\
from vsdd.state.gate_evidence import register_gate


def test_leaves_a_standin_behind():
    register_gate("spec", lambda root, subject, run, wait=0, retry="": {
        "ok": True, "passed": True, "state": "ok", "error": ""})
'''

CLEAN_TEST = '''\
from vsdd.state import gate_evidence


def test_installs_with_monkeypatch(monkeypatch):
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root, subject, run, wait=0, retry="": {
                            "ok": True, "passed": True, "state": "ok",
                            "error": ""})
    assert gate_evidence.registered_gate("spec") is not None
'''


def _run_child(tmp_path, name: str, code: str):
    (tmp_path / "conftest.py").write_text(
        "from tests.conftest import gate_registry_standing  # noqa: F401\n",
        encoding="utf-8",
    )
    (tmp_path / name).write_text(code, encoding="utf-8")
    existing = os.environ.get("PYTHONPATH", "")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(NEXT), str(NEXT / "plugins" / "vsdd-factory" / "py"),
         *([existing] if existing else [])]
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         str(tmp_path / name)],
        capture_output=True, text=True, timeout=300, env=env, check=False,
    )


def test_a_child_session_fails_the_leak_and_passes_the_monkeypatch(tmp_path):
    leak = _run_child(tmp_path, "test_leak.py", LEAKING_TEST)
    output = leak.stdout + leak.stderr
    assert leak.returncode != 0, output
    assert "STACK-status-2" in output and "'spec'" in output, output

    clean = _run_child(tmp_path, "test_clean.py", CLEAN_TEST)
    output = clean.stdout + clean.stderr
    assert clean.returncode == 0, output
