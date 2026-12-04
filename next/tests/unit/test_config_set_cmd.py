"""``vsdd config set`` through its command surface (plan 7, T16 to T22; the
rows of 3.1 and 5.1). T16 to T19 and T22 run ``bin/vsdd``; T20 and T21 run
``dispatch.main`` in process. Every subprocess runs with ``-B`` behaviour
(``PYTHONDONTWRITEBYTECODE``) and a ``PATH`` that carries uv and the
interpreter, as ``test_init_through_bin_vsdd`` takes it."""

from __future__ import annotations

import io
import json
import os
import pty
import shutil
import subprocess
import sys
import threading
import tomllib
from pathlib import Path

import pytest

from vsdd.cli import dispatch
from vsdd.schema import load_registry, validate

from ._repo import make_project

NEXT = Path(__file__).resolve().parents[2]
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"
PLUGIN = NEXT / "plugins" / "vsdd-factory"

BUSY_ERROR = "state is busy; run the same command again"


def _path_env():
    parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in parts:
                parts.insert(0, parent)
    return {"PATH": ":".join(parts), "PYTHONDONTWRITEBYTECODE": "1"}


def _run_bin(root, *args, tty=True, env_extra=None):
    """One run of bin/vsdd; with a pty as standard input, as a person. HOME
    sits above the root: the walk stops below the home, never at it."""
    env = _path_env()
    env["HOME"] = str(Path(root).parent)
    if env_extra:
        env.update(env_extra)
    stdin = subprocess.DEVNULL
    if tty:
        master, slave = pty.openpty()
        stdin = slave
    try:
        proc = subprocess.run(
            [str(BIN_VSDD), "-C", str(root), *args],
            capture_output=True,
            text=True,
            env=env,
            stdin=stdin,
            timeout=60,
        )
    finally:
        if tty:
            os.close(master)
            os.close(slave)
    return proc


def _validate(root) -> list:
    registry = load_registry(PLUGIN / "schemas")
    schema = registry["config.schema.json"]
    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    return list(validate(tomllib.loads(text), schema, registry))


def _root_named_pro_je(tmp_path) -> Path:
    """The ordinary-use root: ``make_project``'s real init, renamed to the
    name with a space and an accent the plan's rows run in."""
    built = make_project(tmp_path / "built")
    root = tmp_path / "pro jé"
    built.rename(root)
    return root


def test_ordinary_rows(tmp_path):
    """T16: rows 1 to 5 — exit 0, the value loads, the file validates, other
    lines are kept."""
    root = _root_named_pro_je(tmp_path)
    factory = root / ".factory" / "factory.toml"
    # A comment after the value, for row 1.
    text = factory.read_text(encoding="utf-8")
    text = text.replace("gate_minutes = 60", "gate_minutes = 60  # the longest a gate job may run")
    factory.write_text(text, encoding="utf-8")

    rows = [
        ["config", "set", "limits.gate_minutes", "90"],
        ["config", "set", "commands.test", "pytest -q"],
        ["config", "set", "delivery.mode", "pr"],
        ["config", "set", "evidence.wave_demo", "true"],
        ["config", "set", "holdout.mean_min", "0.9"],
        ["config", "set", "paths.tests", '["tests/**", "spec/**"]'],
        ["config", "set", "hooks.rules.tests-first.strength", "advise"],
        ["config", "set", "hooks.rules.auto-allow.scope", "core"],
        ["config", "set", "caps.story", "20000"],
        ["config", "set", "commands.env.SCCACHE_DIR", "/c"],
    ]
    for argv in rows:
        proc = _run_bin(root, *argv, "--json")
        assert proc.returncode == 0, (argv, proc.stderr)
        payload = json.loads(proc.stdout)
        assert payload["ok"] is True and payload["state"] == "set", payload
        assert payload["error"] == ""
    # Rows 5: a key the file lacks, and a value on three lines.
    proc = _run_bin(root, "config", "set", "maintain.fixes_per_run", "5", "--json")
    assert proc.returncode == 0, proc.stderr
    three_lines = '["fuzz/**",\n  "benches/**",\n  "proofs/**"]'
    proc = _run_bin(root, "config", "set", "paths.harness", three_lines, "--json")
    assert proc.returncode == 0, proc.stderr
    assert '"proofs/**"' in proc.stdout

    from vsdd.config import load

    config = load(factory)
    assert config.get("limits", "gate_minutes") == 90
    assert config.get("commands", "test") == "pytest -q"
    assert config.get("delivery", "mode") == "pr"
    assert config.get("evidence", "wave_demo") is True
    assert config.get("holdout", "mean_min") == 0.9
    assert config.get("paths", "tests") == ["tests/**", "spec/**"]
    assert config.get("paths", "harness") == ["fuzz/**", "benches/**", "proofs/**"]
    assert config.hook_rules()["tests-first"] == {"strength": "advise"}
    assert config.hook_rules()["auto-allow"] == {"scope": "core"}
    assert config.get("caps", "story") == 20000
    assert config.get("commands", "env") == {"SCCACHE_DIR": "/c"}
    assert config.get("maintain", "fixes_per_run") == 5
    # The file validates against the schema.
    assert _validate(root) == [], _validate(root)
    # Other lines are kept: the commented line kept its comment, and the
    # neighbouring keys of [limits] still stand.
    kept = factory.read_text(encoding="utf-8")
    assert "gate_minutes = 90  # the longest a gate job may run" in kept
    assert "agents_per_run = 900" in kept
    assert _ROOT_MARKERS(root)


def test_crlf_file_keeps_its_ends(tmp_path):
    """The person's line endings survive (review WR-config-set-4): a CRLF
    file comes out CRLF, every line but the replaced one byte for byte."""
    import re

    root = _root_named_pro_je(tmp_path)
    factory = root / ".factory" / "factory.toml"
    lf_text = factory.read_text(encoding="utf-8")
    assert "\r\n" not in lf_text
    crlf_text = lf_text.replace("\n", "\r\n")
    factory.write_bytes(crlf_text.encode("utf-8"))
    before_count = crlf_text.count("\r\n")

    proc = _run_bin(root, "config", "set", "limits.parallel_gates", "5", "--json")
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert json.loads(proc.stdout)["state"] == "set"
    after = factory.read_bytes().decode("utf-8")
    assert after.count("\r\n") == before_count, "a line end was flattened"
    expected = re.sub(r"parallel_gates = \d+", "parallel_gates = 5", crlf_text, count=1)
    assert after == expected
    assert tomllib.loads(after)["limits"]["parallel_gates"] == 5


def _ROOT_MARKERS(root) -> bool:
    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    return "[project]" in text and "[hooks.rules.auto-allow]" in text


def _assert_row_shape(payload: dict, state: str) -> None:
    """The exact key set and value types of 3.1's first three rows — no
    other shape answers (review WR-config-set-5: 'another shape for
    unchanged' must fail)."""
    assert set(payload) == {
        "ok", "state", "key", "value", "previous", "changed", "path", "error",
    }, payload
    assert payload["state"] == state
    assert isinstance(payload["key"], str)
    assert isinstance(payload["path"], str) and payload["path"].endswith("factory.toml")
    assert isinstance(payload["changed"], bool)
    assert isinstance(payload["error"], str)
    assert payload["ok"] is (state != "busy")


def test_path_table(tmp_path):
    """T17: keys, types and exit code of each row of 3.1; busy while the test
    holds the lock, then ``set``."""
    root = make_project(tmp_path / "paths")
    factory = root / ".factory" / "factory.toml"

    proc = _run_bin(root, "config", "set", "limits.gate_minutes", "90", "--json")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    _assert_row_shape(payload, "set")
    assert payload["key"] == "limits.gate_minutes"
    assert payload["value"] == 90 and isinstance(payload["value"], int)
    assert payload["previous"] == 60 and isinstance(payload["previous"], int)
    assert payload["changed"] is True and payload["error"] == ""
    assert payload["path"] == str(factory.absolute())

    before = factory.read_bytes()
    proc = _run_bin(root, "config", "set", "limits.gate_minutes", "90", "--json")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    _assert_row_shape(payload, "unchanged")
    assert payload["value"] == 90 and isinstance(payload["value"], int)
    assert payload["previous"] == 90
    assert factory.read_bytes() == before  # written once only

    # Busy: another holder keeps the flush lock past the three seconds.
    release = threading.Event()
    held = threading.Event()

    def holder():
        from vsdd.state import store

        with store.locked(root):
            held.set()
            release.wait(20)

    worker = threading.Thread(target=holder)
    worker.start()
    try:
        assert held.wait(5)
        started = _mtime_or_zero(factory)
        proc = _run_bin(root, "config", "set", "limits.gate_minutes", "120", "--json")
        assert proc.returncode == 1, (proc.stdout, proc.stderr)
        payload = json.loads(proc.stdout)
        _assert_row_shape(payload, "busy")
        assert payload["ok"] is False and payload["state"] == "busy"
        assert payload["previous"] is None and payload["changed"] is False
        assert payload["error"] == BUSY_ERROR
        assert payload["key"] == "limits.gate_minutes"
        assert _mtime_or_zero(factory) == started  # the old file is whole
    finally:
        release.set()
        worker.join(5)
    # The remedy: run the same command again.
    proc = _run_bin(root, "config", "set", "limits.gate_minutes", "120", "--json")
    assert proc.returncode == 0 and json.loads(proc.stdout)["state"] == "set"

    # Refused: the dispatcher's object alone.
    proc = _run_bin(root, "config", "set", "not.a.key", "1", "--json")
    assert proc.returncode == 2
    payload = json.loads(proc.stdout)
    assert payload["ok"] is False and "error" in payload and "state" not in payload
    assert set(payload) == {"ok", "error"}, payload

    # A value that is exactly the token --json goes after -- (finding
    # WB-catalogue-6): the file takes it, and the token after -- is a value,
    # never the output switch (review WR-config-set-7) — the reply prints
    # without --json, as the indented object no one-line printer gives.
    proc = _run_bin(root, "config", "set", "notify.command", "--", "--json")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.count("\n") >= 2, proc.stdout
    from vsdd.config import load

    assert load(factory).get("notify", "command") == "--json"


def test_unresolved_command_honours_the_separator():
    """A command that does not resolve, followed by ``-- --json``, prints the
    text failure and no JSON object, at exit 2 (review WR-config-set-C1-3):
    the read of ``--json`` before the command resolves takes the token only
    before the first lone ``--``, never as a value after it."""
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["nonsuch-command", "--", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    assert code == 2
    assert out.getvalue().strip() == "", out.getvalue()
    assert "no command matches 'nonsuch-command'" in err.getvalue()


def _mtime_or_zero(path: Path) -> float:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0.0


def test_person_only(tmp_path):
    """T18: passes with a terminal and no caller; with ``VSDD_CALLER`` or no
    terminal, exit 2 and equal bytes."""
    root = make_project(tmp_path / "person")
    factory = root / ".factory" / "factory.toml"

    proc = _run_bin(root, "config", "set", "limits.gate_minutes", "90", "--json", tty=True)
    assert proc.returncode == 0, proc.stderr
    after = factory.read_bytes()
    proc = _run_bin(root, "config", "set", "limits.gate_minutes", "60", "--json", tty=False)
    assert proc.returncode == 2
    assert factory.read_bytes() == after
    proc = _run_bin(
        root,
        "config", "set", "limits.gate_minutes", "60", "--json",
        tty=True,
        env_extra={"VSDD_CALLER": "vsdd-factory:clerk"},
    )
    assert proc.returncode == 2
    assert factory.read_bytes() == after


def test_refusals_leave_the_file(tmp_path):
    """T19: the rows of 5.1, each beside its valid twin; row 7 of 1.4: a file
    invalid in the key being set is repaired, and another faulty key still
    refuses."""
    root = make_project(tmp_path / "refusals")
    factory = root / ".factory" / "factory.toml"
    original = factory.read_bytes()

    def set_(key, value, other_root=None):
        return _run_bin(other_root or root, "config", "set", key, value, "--json")

    # Key rows: each refused, the file byte for byte as before.
    for key in (
        "", "a..b", "limits", "with space", "é", "*", "x" * 600,
        "schema", "mutation.kill_rate", "repo.name", "flags.approved.enabled",
    ):
        proc = set_(key, "1")
        assert proc.returncode == 2, (key, proc.stderr)
        assert factory.read_bytes() == original, key
    # The remedy for a table names an editor.
    proc = set_("limits", "1")
    assert "in an editor" in proc.stdout + proc.stderr
    # A rule id the registry lacks; a rule head outside the grammar.
    for key in ("hooks.rules.zzz-rule.strength", "hooks.rules.../x.strength"):
        proc = set_(key, "off")
        assert proc.returncode == 2, (key, proc.stderr)
        assert factory.read_bytes() == original, key
    proc = set_("hooks.rules.zzz-rule.strength", "off")
    assert "unknown rule zzz-rule" in (proc.stdout + proc.stderr)
    proc = set_("commands.env.1X", "1")
    assert proc.returncode == 2 and factory.read_bytes() == original

    # Value rows: refused with the one-TOML-value sentence, or the loader's.
    for value in ("yes", "1 2", "1\n2", "1979-05-27", "[1"):
        proc = set_("limits.gate_minutes", value)
        assert proc.returncode == 2, (value, proc.stderr)
        assert factory.read_bytes() == original, value
        assert "is not one TOML value" in proc.stdout or "must be" in proc.stdout, value
    # A list kind whose only fault is a string holding U+007F is refused by
    # set_key_text with the editor remedy (review WR-config-set-C2-2), as a
    # text kind's already is: the escape typed as text, as the other rows.
    proc = set_("paths.tests", '["a\\u007fb"]')
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert factory.read_bytes() == original
    assert "in an editor" in (proc.stdout + proc.stderr), (proc.stdout, proc.stderr)

    # The result does not load: the loader's sentence, the file unchanged.
    for key, value in (
        ("limits.gate_minutes", "0"),
        ("delivery.mode", "prx"),
        ("caps.nonsuch", "5"),
        ("commands.fuzz", "f"),
        ("hooks.rules.write-scopes.strength", "off"),
    ):
        proc = set_(key, value)
        assert proc.returncode == 2, (key, proc.stderr)
        assert factory.read_bytes() == original, key

    # A file invalid in the key being set is repaired (row 7 of 1.4)...
    text = original.decode("utf-8").replace("gate_minutes = 60", 'gate_minutes = "lots"')
    factory.write_text(text, encoding="utf-8")
    proc = set_("limits.gate_minutes", "90")
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    reloaded = tomllib.loads(factory.read_text(encoding="utf-8"))
    assert reloaded["limits"]["gate_minutes"] == 90
    assert _validate(root) == []
    # ...and a file invalid in another key still refuses, unchanged.
    text = factory.read_text(encoding="utf-8").replace("agents_per_run = 900", "agents_per_run = 0")
    factory.write_text(text, encoding="utf-8")
    broken_otherwise = factory.read_bytes()
    proc = set_("limits.parallel_gates", "2")
    assert proc.returncode == 2
    assert factory.read_bytes() == broken_otherwise
    # The unchanged answer never bypasses the load check (review
    # WR-config-set-8): setting a value the file already holds refuses too.
    proc = set_("limits.step_attempts", "2")
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert factory.read_bytes() == broken_otherwise
    # And a rule whose strength the loader reports as a hook problem does
    # not answer unchanged either.
    ws_root = make_project(tmp_path / "wscopes")
    ws_file = ws_root / ".factory" / "factory.toml"
    ws_text = ws_file.read_text(encoding="utf-8")
    ws_file.write_text(ws_text + '[hooks.rules.write-scopes]\nstrength = "off"\n', encoding="utf-8")
    ws_before = ws_file.read_bytes()
    proc = set_("hooks.rules.write-scopes.strength", "off", other_root=ws_root)
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert ws_file.read_bytes() == ws_before

    # A value holding a lone surrogate does not encode as UTF-8: refused,
    # the file byte for byte as before (review WR-config-set-3).
    surrogate = json.loads('"\\udcff"')
    before_surrogate = factory.read_bytes()
    proc = set_("notify.command", surrogate)
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert factory.read_bytes() == before_surrogate
    assert "not one TOML value" in proc.stdout or "UTF-8" in proc.stdout

    # A value holding U+007F is a placement row of the command spec: refused
    # with the editor remedy, the file byte for byte as before (review
    # WR-config-set-C1-2).
    before_del = factory.read_bytes()
    proc = set_("commands.test", "a\x7fb")
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert factory.read_bytes() == before_del
    assert "in an editor" in (proc.stdout + proc.stderr), (proc.stdout, proc.stderr)

    # A symbolic link is refused.
    link_root = make_project(tmp_path / "linked")
    target = link_root / ".factory" / "factory.toml"
    elsewhere = tmp_path / "elsewhere.toml"
    elsewhere_bytes = target.read_bytes()
    elsewhere.write_bytes(elsewhere_bytes)
    target.unlink()
    target.symlink_to(elsewhere)
    proc = set_("limits.gate_minutes", "90", other_root=link_root)
    assert proc.returncode == 2
    assert elsewhere.read_bytes() == elsewhere_bytes

    # A file that is not TOML — a byte-order mark, say — refuses naming the
    # file, and the bytes stand.
    bom_root = make_project(tmp_path / "bom")
    bom_file = bom_root / ".factory" / "factory.toml"
    bom_bytes = b"\xef\xbb\xbf" + bom_file.read_bytes()
    bom_file.write_bytes(bom_bytes)
    proc = set_("limits.gate_minutes", "90", other_root=bom_root)
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert "not TOML" in (proc.stdout + proc.stderr)
    assert bom_file.read_bytes() == bom_bytes
    # A file invalid in another key still refuses, unchanged (row 7's twin).
    ok_root = make_project(tmp_path / "ok")
    proc = set_("limits.gate_minutes", "90", other_root=ok_root)
    assert proc.returncode == 0, (proc.stdout, proc.stderr)

    # A file whose key holds the wrong kind (wave_demo = 1) is repaired by
    # setting the right one: 1 is not true, whatever Python's equality says.
    kind_root = make_project(tmp_path / "kind")
    kind_file = kind_root / ".factory" / "factory.toml"
    kind_file.write_text(
        kind_file.read_text(encoding="utf-8").replace("wave_demo = false", "wave_demo = 1"),
        encoding="utf-8",
    )
    proc = set_("evidence.wave_demo", "true", other_root=kind_root)
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    payload = json.loads(proc.stdout)
    assert payload["state"] == "set" and payload["previous"] == 1, payload
    assert tomllib.loads(kind_file.read_text(encoding="utf-8"))["evidence"]["wave_demo"] is True
    # And the same value again is now unchanged, byte for byte.
    after = kind_file.read_bytes()
    proc = set_("evidence.wave_demo", "true", other_root=kind_root)
    assert json.loads(proc.stdout)["state"] == "unchanged"
    assert kind_file.read_bytes() == after


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_unreadable_file(tmp_path):
    """5.1: an unreadable file is refused."""
    root = make_project(tmp_path / "unreadable")
    factory = root / ".factory" / "factory.toml"
    before = factory.read_bytes()
    factory.chmod(0)
    try:
        proc = _run_bin(root, "config", "set", "limits.gate_minutes", "90", "--json")
        assert proc.returncode == 2
    finally:
        factory.chmod(0o644)
    assert factory.read_bytes() == before


def test_failed_replace(tmp_path, monkeypatch):
    """T20: ``os.replace`` raising — exit 2, the old bytes; the next run
    sets."""
    root = make_project(tmp_path / "failed")
    factory = root / ".factory" / "factory.toml"
    original = factory.read_bytes()

    def boom(src, dst):
        raise OSError("disk went away")

    monkeypatch.setattr(os, "replace", boom)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "set", "limits.gate_minutes", "90", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    assert code == 2, err.getvalue()
    # The refusal names the file and the fault; it is never the dispatcher's
    # crash handler (review WR-config-set-3).
    printed = out.getvalue() + err.getvalue()
    assert "cannot write" in printed
    assert str(factory.absolute()) in printed
    assert "; the old file stays" in printed
    assert "internal error" not in printed
    assert factory.read_bytes() == original
    # The failed replace leaves no temporary file behind in the temporary
    # directory every record's write uses.
    tmp_dir = root / ".factory" / "local" / "tmp"
    assert not tmp_dir.exists() or not any(tmp_dir.iterdir()), list(tmp_dir.iterdir())

    monkeypatch.undo()
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "set", "limits.gate_minutes", "90", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    assert code == 0, err.getvalue()
    assert tomllib.loads(factory.read_text(encoding="utf-8"))["limits"]["gate_minutes"] == 90


def test_one_lock(tmp_path, monkeypatch):
    """T21: a second thread finds the lock held at the read and at the
    write."""
    root = make_project(tmp_path / "locked")
    from vsdd.state import store
    from vsdd.state import cmd_config_set as cmd

    seen = {}
    real_read = cmd._read
    real_write = store.write_via_tmp

    def read_with_probe(ft):
        seen["read"] = _holding(root)
        return real_read(ft)

    def write_with_probe(path, data):
        seen["write"] = _holding(root)
        return real_write(path, data)

    monkeypatch.setattr(cmd, "_read", read_with_probe)
    monkeypatch.setattr(store, "write_via_tmp", write_with_probe)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "set", "limits.gate_minutes", "90"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    assert code == 0, err.getvalue()
    assert seen.get("read") is True, seen
    assert seen.get("write") is True, seen


def _holding(root) -> bool:
    """Whether this thread holds the root's flush lock."""
    from vsdd.state import store

    lock = root / ".factory" / "local" / "flush.lock"
    return (str(lock), threading.get_ident()) in store._held_locks


def test_config_json(tmp_path):
    """T22: ``config --json`` with no terminal, as the methods run it; the
    new keys shown."""
    root = make_project(tmp_path / "printed")
    proc = _run_bin(root, "config", "--json", tty=False)
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["config"]["schema"] == 1
    assert payload["config"]["limits"]["fuzz_seconds"] == 300
    assert payload["config"]["coverage"] == {"min": {}}
    assert payload["config"]["perf"] == {"regression_pct": 10}
    assert payload["config"]["commands"]["fidelity"] == ""
    assert payload["config"]["commands"]["lint_report"] == ""
