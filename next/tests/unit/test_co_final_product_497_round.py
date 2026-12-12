"""co-final-product-497 r2 (ORCH-2508): a ``StoreBusy`` that reaches the
dispatcher is answered with the busy words and the way on, never with the
fault's words.

Worlds of the round, both from landed builders: the real ``cycle close``
typed through the dispatcher while a holder thread of the test's own process
keeps ``flush.lock`` (it ends by its own events inside ``finally``; no limit
to break, no signal, no second process), and a command module written in the
test whose ``run`` raises, in the landed form of tests/unit/test_dispatch.py.
Every asserted line is written here as words; nothing of the product is
compared with itself.
"""

from __future__ import annotations

import json
import sys
import threading

from vsdd.cli import dispatch
from vsdd.schema import validate
from vsdd.state import cycles
from vsdd.state.store import locked

from .state_fixtures import CYCLE, make_project
from .test_cycles_close import _close_command, _release_approved
from .test_dispatch import make_pkg, run

BUSY_MESSAGE = (
    "the state is busy: flush.lock is held by another process; "
    "run the same command again"
)
CLOSE_BUSY_LINE = f"vsdd cycle close: {BUSY_MESSAGE}"
FAULT_SUFFIX = (
    "This is a fault of the factory's own code: report it as it stands and stop; "
    "change nothing of the plugin, its installed copy or its repository."
)


def _hold_while(root, act) -> None:
    """Keep ``flush.lock`` in a thread of this process while ``act`` runs."""
    release = threading.Event()
    held = threading.Event()

    def hold():
        with locked(root, "flush.lock", wait=10.0):
            held.set()
            release.wait(30.0)

    holder = threading.Thread(target=hold)
    holder.start()
    assert held.wait(10.0), "the holder never took the lock"
    try:
        act()
    finally:
        release.set()
        holder.join()


# --- the close under a held flush.lock -------------------------------------


def test_busy_close_of_an_open_cycle_names_the_busy_state(tmp_path):
    root = make_project(tmp_path)
    _release_approved(root, CYCLE)

    def under_holder():
        code, out, err = _close_command(
            root, "cycle", "close", "--cycle", CYCLE, "--version", "1.0.0"
        )
        assert code == 2, (code, err)
        assert out == "", out
        assert err == f"{CLOSE_BUSY_LINE}\n", repr(err)
        assert "internal error" not in err, repr(err)
        assert FAULT_SUFFIX not in err, repr(err)

    _hold_while(root, under_holder)
    # the busy close wrote nothing: the cycle's record still reads open
    record = cycles.cycle_read(root, CYCLE)
    assert record is not None and not record.get("closed"), record


def test_busy_close_with_json_prints_one_object(tmp_path):
    root = make_project(tmp_path)
    _release_approved(root, CYCLE)

    def under_holder():
        code, out, err = _close_command(
            root, "cycle", "close", "--cycle", CYCLE, "--version", "1.0.0", "--json"
        )
        assert code == 2, (code, err)
        assert err == f"{CLOSE_BUSY_LINE}\n", repr(err)
        assert [json.loads(out)] == [{"ok": False, "error": BUSY_MESSAGE}], repr(out)

    _hold_while(root, under_holder)


def test_the_same_line_typed_again_goes_through(tmp_path):
    root = make_project(tmp_path)
    _release_approved(root, CYCLE)

    def busy_open():
        code, out, err = _close_command(
            root, "cycle", "close", "--cycle", CYCLE, "--version", "1.0.0"
        )
        assert (code, out, err) == (2, "", f"{CLOSE_BUSY_LINE}\n"), (code, out, err)

    _hold_while(root, busy_open)
    # once the holder let go, the very same line goes through: the way on
    code, out, err = _close_command(
        root, "cycle", "close", "--cycle", CYCLE, "--version", "1.0.0"
    )
    assert code == 0, (code, err)
    assert "closed" in out, out

    def busy_closed():
        code, out, err = _close_command(root, "cycle", "close", "--cycle", CYCLE)
        assert code == 2, (code, err)
        assert err == f"{CLOSE_BUSY_LINE}\n", repr(err)
        code, out, err = _close_command(root, "cycle", "close", "--cycle", CYCLE, "--json")
        assert code == 2, (code, err)
        assert err == f"{CLOSE_BUSY_LINE}\n", repr(err)
        assert [json.loads(out)] == [{"ok": False, "error": BUSY_MESSAGE}], repr(out)

    _hold_while(root, busy_closed)
    code, out, err = _close_command(root, "cycle", "close", "--cycle", CYCLE)
    assert code == 0, (code, err)
    assert "finished" in out, out


# --- the arm itself, typed at a command module -----------------------------

_PROBE_BODY = (
    "from vsdd.cli.dispatch import Command\n"
    "from vsdd.config import ConfigError\n"
    "from vsdd.state.store import StoreBusy, StoreCorrupt, StoreRefused\n"
    "def run(inv, args):\n"
    "    target = args.target\n"
    "    if target == 'busy':\n"
    "        raise StoreBusy('busy', 'flush.lock is held by another process')\n"
    "    if target == 'runtime':\n"
    "        raise RuntimeError('exploded')\n"
    "    if target == 'corrupt':\n"
    "        raise StoreCorrupt('corrupt', 'records/9.json does not parse')\n"
    "    if target == 'refused':\n"
    "        raise StoreRefused('refused', 'the cycle is not there')\n"
    "    if target == 'config':\n"
    "        raise ConfigError('[limits]: agents_per_run must be at least 1')\n"
    "    raise RuntimeError('unreached')\n"
    "def cfg(parser):\n"
    "    parser.add_argument('target')\n"
)


def _probe(relayed: bool, name: str = "probe") -> str:
    extra = ", output='survey', failure={'status': 'blocked'}" if relayed else ""
    return _PROBE_BODY + (
        "COMMANDS = (Command(words=('" + name + "',), summary='', run=run, configure=cfg, "
        f"needs='none'{extra}),)\n"
    )


def test_a_store_busy_raised_by_any_command_takes_the_arm(monkeypatch, tmp_path):
    pkg = make_pkg(
        monkeypatch,
        tmp_path,
        "co497_arm",
        {"cmd_probe.py": _probe(False), "cmd_relaid.py": _probe(True, "relaid")},
    )

    # plain: the busy sentence on standard error, exit 2
    code, out, err = run(["probe", "busy"], packages=(pkg,))
    assert code == 2, (code, err)
    assert out == "", out
    assert err == f"vsdd probe: {BUSY_MESSAGE}\n", repr(err)

    # with --json: the one object
    code, out, err = run(["probe", "busy", "--json"], packages=(pkg,))
    assert code == 2, (code, err)
    assert err == f"vsdd probe: {BUSY_MESSAGE}\n", repr(err)
    assert json.loads(out) == {"ok": False, "error": BUSY_MESSAGE}, repr(out)

    # relayed: the whole object, schema-valid, its error the busy sentence
    schema = json.loads(
        (dispatch._PLUGIN_ROOT / "schemas" / "survey.schema.json").read_text(encoding="utf-8")
    )
    code, out, err = run(["relaid", "busy", "--json"], packages=(pkg,))
    assert code == 2, (code, err)
    assert err == f"vsdd relaid: {BUSY_MESSAGE}\n", repr(err)
    payload = json.loads(out.splitlines()[-1])
    assert validate(payload, schema) == [], payload
    assert payload["ok"] is False and payload["status"] == "blocked", payload
    assert payload["error"] == BUSY_MESSAGE, payload


def test_a_real_fault_still_answers_the_last_arms_words(monkeypatch, tmp_path):
    pkg = make_pkg(
        monkeypatch,
        tmp_path,
        "co497_fault",
        {"cmd_probe.py": _probe(False), "cmd_relaid.py": _probe(True, "relaid")},
    )

    for target, words in (
        ("runtime", "RuntimeError: exploded"),
        ("corrupt", "StoreCorrupt: records/9.json does not parse"),
        ("refused", "StoreRefused: the cycle is not there"),
    ):
        code, out, err = run(["probe", target], packages=(pkg,))
        assert code == 2, (code, err)
        assert err == f"vsdd probe: internal error: {words}. {FAULT_SUFFIX}\n", repr(err)

    code, out, err = run(["probe", "runtime", "--json"], packages=(pkg,))
    assert json.loads(out) == {
        "ok": False,
        "error": f"internal error: RuntimeError: exploded. {FAULT_SUFFIX}",
    }, repr(out)

    # a ConfigError keeps its own message
    code, out, err = run(["probe", "config"], packages=(pkg,))
    assert code == 2, (code, err)
    assert err == "vsdd probe: [limits]: agents_per_run must be at least 1\n", repr(err)

    # relayed, a fault keeps the whole object with the fault's words
    code, out, err = run(["relaid", "runtime", "--json"], packages=(pkg,))
    assert code == 2, (code, err)
    payload = json.loads(out.splitlines()[-1])
    assert payload["ok"] is False and payload["status"] == "blocked", payload
    assert payload["error"] == f"internal error: RuntimeError: exploded. {FAULT_SUFFIX}", payload

    # the store's module not loadable: the same words, and nothing leaves
    # main as an exception (the class is read from the module as loaded)
    monkeypatch.setitem(sys.modules, "vsdd.state.store", None)
    code, out, err = run(["probe", "runtime"], packages=(pkg,))
    assert code == 2, (code, err)
    assert err == f"vsdd probe: internal error: RuntimeError: exploded. {FAULT_SUFFIX}\n", repr(err)
