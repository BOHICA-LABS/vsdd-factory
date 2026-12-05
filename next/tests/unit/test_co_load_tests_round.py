"""The close-out round co-load-tests: the tests its entries ask for, and the
reader of the round's table of breaks (next/tests/unit/co_load_tests_
breaks.json). Each test names the finding it holds."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import types
from pathlib import Path

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
TABLE = NEXT / "tests" / "unit" / "co_load_tests_breaks.json"


def test_call_helper_repeats_a_runner_timeout_once(monkeypatch):
    """fix-walls-anchor-r2-C2-4: the call helper of test_tests_first.py
    repeats a first answer tagged ``tests-first/runner_timeout`` once and
    asserts on the second answer — a real timeout repeats and still fails,
    and a descheduled runner under the machine's load does not fail the
    test. Fed one timeout answer then a pass, the helper calls the hook
    exactly twice and returns the pass."""
    import tests.hooks.test_tests_first as ttf

    answers = iter([
        (10, "", "PreToolUse:Bash hook error: tests-first/runner_timeout"),
        (0, "", "clean"),
    ])
    calls: list[dict] = []

    def fake(payload, mode, **kwargs):
        calls.append({"payload": payload, "mode": mode})
        return next(answers)

    monkeypatch.setattr(ttf, "run_hook", fake)

    class Project:
        worktree = Path("/whatever/worktree")
        root = Path("/whatever")

    code, err = ttf.call(Project(), "vsdd-factory:implementer", file_path="src/lib.rs")
    assert len(calls) == 2, f"the helper must repeat once, it called {len(calls)} times"
    assert calls[1]["payload"] == calls[0]["payload"], "the repeat is the same call"
    assert (code, err) == (0, "clean")


def test_rules_fail_closed_holds_under_a_spaced_path(tmp_path):
    """WR-rules-order-C1-4: build()'s harness quotes the worktree path it
    puts into the shell command line, so the rule and the launcher answer
    rightly under a directory whose resolved path holds a space — the Edit
    before red is refused with ``tests-first/no_red_evidence``."""
    from tests.hooks.test_rules_fail_closed import build

    spaced = tmp_path / "dir with space"
    spaced.mkdir()
    p, run, _stored, _plugin = build(spaced)
    result = run("sed -i 's/a/b/' {worktree}/src/lib.rs")
    assert "tests-first/no_red_evidence" in result.stderr, (
        result.returncode,
        result.stderr,
    )


def test_write_fault_leg_b_skips_under_a_root_stand_in(tmp_path):
    """widen-origin-verdict-r3-C2-1: leg B of test_write_fault (the launches
    directory at mode 0o500) runs only when ``os.geteuid() != 0``. Under the
    root stand-in — a pytest plugin that makes ``os.geteuid`` answer 0 and
    ``chmod`` to 0o500 do nothing — the test passes because the leg is
    skipped; without the guard the leg runs, the write succeeds, and the
    leg's ``assert not LN.read(...)`` fails."""
    plugin = tmp_path / "stand_in_root.py"
    plugin.write_text(
        "import os\n"
        "_real_chmod = os.chmod\n"
        "def pytest_configure(config):\n"
        "    os.geteuid = lambda: 0\n"
        "    def chmod(path, mode, *parts):\n"
        "        if mode == 0o500:\n"
        "            return None\n"
        "        return _real_chmod(path, mode, *parts)\n"
        "    os.chmod = chmod\n",
        encoding="utf-8",
    )
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-p", "stand_in_root",
         "tests/hooks/test_origin_verdict_recorder.py::test_write_fault"],
        cwd=str(NEXT), env=env, capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_launcher_gate_leg_allows_on_a_quarantined_retry(tmp_path, monkeypatch):
    """fix-story-pr-note-C2-1: the launcher check's gate leg accepts the
    documented ``runner_timeout`` block as ``the runner was reached`` and
    asserts the allow of ``echo ok`` on a retry with the timed-out rule
    quarantined — two fault lines arm the quarantine (HD5). Fed a first gate
    call that answers ``gate-guard/runner_timeout``, the check arms the
    quarantine for gate-guard and the retry through the real launcher
    allows."""
    spec = importlib.util.spec_from_file_location("co_load_tests_check_mod",
                                                  NEXT / "tools" / "check.py")
    check_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check_mod)

    real_launch = check_mod.launch
    real_arm = check_mod._arm_quarantine
    seen = {"faked": 0, "retry": 0, "quarantine": ""}
    armed: list[tuple[str, str, int]] = []

    def fake_launch(process_args, base, stdin_text: str = "", **env_overrides):
        if (process_args == ["hook", "gate"]
                and "echo ok" in stdin_text
                and "VSDD_FACTORY_HOOKS_QUARANTINE" not in env_overrides):
            seen["faked"] += 1
            return types.SimpleNamespace(
                returncode=2, stdout="",
                stderr="PreToolUse:Bash hook error: [sh launch.sh hook gate]: "
                       "vsdd-factory blocked this Bash call. [gate-guard/runner_timeout] "
                       "Why: the gate-guard rule was still running when its 4 s deadline "
                       "passed",
            )
        if "VSDD_FACTORY_HOOKS_QUARANTINE" in env_overrides:
            seen["retry"] += 1
            seen["quarantine"] = env_overrides["VSDD_FACTORY_HOOKS_QUARANTINE"]
        return real_launch(process_args, base, stdin_text=stdin_text, **env_overrides)

    def fake_arm(base, rule, env=None):
        real_arm(base, rule, env=env)
        # the runner reads VSDD_EVENTS_DIR when the launch environment sets
        # one, else .factory/local/events (fix-story-pr-note-C2-1)
        directory = Path(env["VSDD_EVENTS_DIR"]) if env and env.get("VSDD_EVENTS_DIR") \
            else base / ".factory" / "local" / "events"
        log = directory / (time.strftime("%Y-%m-%d") + ".jsonl")
        armed.append((str(base), rule, log.read_text(encoding="utf-8").count("rule.timeout")))

    monkeypatch.setattr(check_mod, "launch", fake_launch)
    monkeypatch.setattr(check_mod, "_arm_quarantine", fake_arm)

    check_mod.launcher_modes_on_a_live_project()
    assert seen["faked"] == 1, seen
    assert seen["retry"] == 1 and seen["quarantine"] == "gate-guard", seen
    assert len(armed) == 1 and armed[0][1] == "gate-guard", armed
    assert armed[0][2] >= 2, "two fault lines arm the quarantine"


def test_breaks_table_old_texts_stand_exactly_once():
    """Every break of the round's table names text that stands exactly once
    in its file, so the tool's measure applies the break it named."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the table is a non-empty JSON array"
    for entry in table:
        for key in ("id", "file", "old", "new", "tests", "why"):
            assert key in entry, f"{entry} lacks {key}"
        text = tree_path(entry["file"]).read_text(encoding="utf-8")
        found = text.count(entry["old"])
        assert found == 1, (
            f"{entry['id']}: the old text stands {found} times in {entry['file']}, not once"
        )


def _check_module(tmp_path, rules=None):
    """tools/check.py freshly loaded, and a launch copy of the plugin (py/,
    schemas/, bin/ and .claude-plugin/) at a path no cache has seen; the copy
    backs the module's PLUGIN (set by the caller with monkeypatch)."""
    from tests.hooks import runner_helpers as helpers

    spec = importlib.util.spec_from_file_location("co_load_tests_check_mod",
                                                  NEXT / "tools" / "check.py")
    check_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check_mod)
    _launch_sh, plugin = helpers.launch_copy(tmp_path / "copy", rules=rules)
    shutil.copytree(NEXT / "plugins" / "vsdd-factory" / "bin", plugin / "bin")
    shutil.copytree(NEXT / "plugins" / "vsdd-factory" / ".claude-plugin",
                    plugin / ".claude-plugin")
    return check_mod, plugin


def test_clear_note_write_fault_skips_under_a_root_stand_in(tmp_path):
    """widen-origin-verdict-r3-C2-1 (part 2): the part 'A fault on the write'
    of test_clear_note (the launches directory at mode 0o500) runs only when
    ``os.geteuid() != 0``. Under the root stand-in — a pytest plugin that
    makes ``os.geteuid`` answer 0 and ``chmod`` to 0o500 do nothing — the
    test passes because the part is skipped; without the guard the part
    runs, the write succeeds, and the part's launch_unread assertion fails."""
    plugin = tmp_path / "stand_in_root.py"
    plugin.write_text(
        "import os\n"
        "_real_chmod = os.chmod\n"
        "def pytest_configure(config):\n"
        "    os.geteuid = lambda: 0\n"
        "    def chmod(path, mode, *parts):\n"
        "        if mode == 0o500:\n"
        "            return None\n"
        "        return _real_chmod(path, mode, *parts)\n"
        "    os.chmod = chmod\n",
        encoding="utf-8",
    )
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-p", "stand_in_root",
         "tests/hooks/test_origin_verdict_runner.py::test_clear_note"],
        cwd=str(NEXT), env=env, capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_launcher_gate_leg_survives_a_real_deadline(tmp_path, monkeypatch):
    """fix-story-pr-note-C2-1: the first gate call REALLY answers
    ``<rule>/runner_timeout`` — the check's PLUGIN points at a launch copy
    that holds a stand-in rule on PreToolUse Bash which sleeps past the
    runner's 4 s deadline — and the check passes only if the retry's
    quarantine takes effect: the retry skips the sleeper and the allow path
    answers. The arming lands where the runner reads it, the
    ``VSDD_EVENTS_DIR`` the launch environment carries."""
    check_mod, plugin = _check_module(tmp_path, rules=[(
        {"id": "wall_sitter", "on": (("PreToolUse", ("Bash",)),),
         "kind": "gate", "fail": "closed", "module": "vsdd.rules.wall_sitter"},
        "import time\n"
        "\n"
        "\n"
        "def check(ctx, cfg):\n"
        "    time.sleep(30)\n"
        "    return None\n")])

    events = tmp_path / "persons-events"
    monkeypatch.setenv("VSDD_EVENTS_DIR", str(events))
    monkeypatch.setattr(check_mod, "PLUGIN", plugin)

    check_mod.launcher_modes_on_a_live_project()

    written = "\n".join(
        one.read_text(encoding="utf-8") for one in sorted(events.glob("*.jsonl"))
    )
    assert written.count('"rule": "wall_sitter"') >= 2, written


def test_check_children_write_nothing_under_the_persons_cache(tmp_path, monkeypatch):
    """ORCH-85: every child of the check runs under the scratch cache
    ``launcher_env`` names. With HOME and XDG_CACHE_HOME set below tmp_path
    (they stand for the person's own; the launcher's pycache prefix reads
    ``${XDG_CACHE_HOME:-$HOME/.cache}/vsdd-factory/pycache``) and the check's
    PLUGIN pointed at a launch copy of the plugin at a path no cache has
    seen, the check's launcher function runs green and leaves no file under
    the person's cache folders. uv's own cache is directed aside by
    UV_CACHE_DIR, for it is not this finding's subject."""
    check_mod, plugin = _check_module(tmp_path)
    monkeypatch.setattr(check_mod, "PLUGIN", plugin)

    persons_home = tmp_path / "persons-home"
    persons_home.mkdir()
    persons_cache = tmp_path / "persons-cache"
    persons_cache.mkdir()
    monkeypatch.setenv("HOME", str(persons_home))
    monkeypatch.setenv("XDG_CACHE_HOME", str(persons_cache))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "persons-config"))
    monkeypatch.setenv("UV_CACHE_DIR", str(tmp_path / "uv-cache"))

    # The children's environment is recorded, not only its consequences: the
    # tool of breaks runs the tests with PYTHONDONTWRITEBYTECODE=1 inherited,
    # under which no child writes bytecode and the walk cannot see a scratch
    # miss. The recorded environment can.
    seen: list[tuple[list, dict | None]] = []
    real_run = check_mod.run

    def recording_run(cmd, **kwargs):
        seen.append((list(cmd), kwargs.get("env")))
        return real_run(cmd, **kwargs)

    monkeypatch.setattr(check_mod, "run", recording_run)
    check_mod.launcher_modes_on_a_live_project()

    for walked in (persons_home, persons_cache):
        assert list(walked.rglob("*")) == [], (
            f"{walked} was written under: {[str(p) for p in walked.rglob('*')]}"
        )
    bin_calls = [(cmd, env) for cmd, env in seen
                 if cmd and cmd[0].endswith(str(Path("bin") / "vsdd"))]
    assert len(bin_calls) == 2, [cmd for cmd, _env in seen]
    for _cmd, env in bin_calls:
        assert env is not None and "XDG_CACHE_HOME" in env, (
            f"a bin/vsdd child ran without the scratch cache environment: {_cmd}"
        )
        assert env["XDG_CACHE_HOME"] not in ("", str(persons_cache)), env


def test_doctor_hooks_helper_repeats_a_runner_timeout_once(monkeypatch):
    """ORCH-89 (break for the repeat): the helper of
    test_doctor_hooks.py repeats a first answer whose failing case records
    carry the load's shape -- every case not blocked a wrong_block whose
    detail begins ``blocked as <its own rule>/runner_timeout`` -- once and
    asserts on the second answer. Fed the measured case records, one
    runner_timeout failure then a pass, the helper calls doctor exactly twice
    and returns the pass."""
    import tests.hooks.test_doctor_hooks as tdh

    def built(status, summary):
        return {"checks": [{"id": "hooks.selftest", "status": status,
                            "summary": summary}]}

    answers = iter([
        (1, json.dumps(built("fail", "the selftest failed: "
                             "tests-first:no_red_evidence (wrong_block) "
                             "tests-first:door (runner_timeout)")), ""),
        (0, json.dumps(built("ok", "the selftest ran 10 cases over 10 gates, "
                             "all blocked as asked")), ""),
    ])
    calls: list[dict] = []

    def fake_doctor(project, *args, **kwargs):
        calls.append({"project": project, "args": args})
        return next(answers)

    monkeypatch.setattr(tdh.sup, "doctor", fake_doctor)
    monkeypatch.setattr(
        tdh, "selftest_case_records",
        lambda _home: [{"rule": "tests-first", "code": "no_red_evidence",
                        "status": "wrong_block",
                        "detail": "blocked as tests-first/runner_timeout"}])
    line = tdh.doctor_selftest_line(Path("/whatever/project"), Path("/whatever/home"))
    assert len(calls) == 2, f"the helper must repeat once, it called {len(calls)} times"
    assert line["status"] == "ok", line
    assert "all blocked as asked" in line["summary"]
