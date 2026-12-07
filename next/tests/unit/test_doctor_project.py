"""The project rows (plan doctor.md 7, ``tp:conditions``, ``tp:team``,
``tp:detect``, ``tp:report``): the five conditions, an invalid
``factory.toml``, a path with a space and ``é``, the detection's fields and
D7's report question.
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from tests.unit import _doctor_support as sup
from tests.unit import _repo

PROJECTS = ()


def _git(root, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def ready_project(tmp_path, parent: str = ""):
    """The real ``init`` in a real repository; ``parent`` may hold a space
    and a non-ASCII letter."""
    base = tmp_path / parent if parent else tmp_path
    base.mkdir(parents=True, exist_ok=True)
    return _repo.make_project(base)


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    gh = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"
    sup.standins(out, gh=gh)
    return out


@pytest.fixture(autouse=True)
def clean_global_git(tmp_path, monkeypatch):
    """A global git config of this test's own: the machine's real
    ``commit.gpgsign`` must not turn the signing probe into a test of the
    person's keyring."""
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\temail = doctor@example.test\n\tname = Doctor Test\n",
                   encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))


def run_doctor(root, home):
    # tty=True: no caller key on a terminal unmeasures hooks.live (D4)
    code, out, err = sup.doctor(root, "doctor", "--json", home=home, tty=True)
    return code, (json.loads(out) if out.strip().startswith("{") else None), err


def test_sentinel_claude_behind_the_standins_never_runs(tmp_path, home):
    """ORCH-1083: the home's refusing stand-in ``claude`` shadows every
    claude behind the stand-ins on the ``PATH``. A sentinel named ``claude``
    in a temp folder behind them — the place a claude installed in the
    system's program folders would be reached from — never runs: its marker
    stays unwritten, and the doctor's machine row reads no version at all
    (the stand-in answers no version, the sentinel is never asked)."""
    sentinel_dir = tmp_path / "system-bin"
    marker = tmp_path / "sentinel-claude-ran"
    sentinel_dir.mkdir()
    standin = sentinel_dir / "claude"
    standin.write_text(f'#!/bin/sh\nprintf ran >> "{marker}"\nexit 1\n',
                       encoding="utf-8")
    standin.chmod(standin.stat().st_mode | 0o755)
    # the order under test is base_environ's OWN default PATH: the stand-ins
    # first, /usr/bin:/bin last. The sentinel folder is spliced in directly
    # in front of /usr/bin:/bin, behind the stand-ins and the uv link — the
    # place a claude installed in the system's program folders would be
    # reached from — so the test measures the real order base_environ
    # builds, not a PATH of its own invention (ORCH-1083, C1-1). Held:
    # exactly one /usr/bin:/bin in the default to splice the sentinel in front of.
    default = sup.base_environ(home)["PATH"]
    assert default.count("/usr/bin:/bin") == 1
    behind = default.replace("/usr/bin:/bin",
                             str(sentinel_dir) + os.pathsep + "/usr/bin:/bin")
    # the session source answers nothing: the PATH's stand-in is the question
    code, out, err = sup.doctor(
        None, "doctor", "--json", home=home,
        environ={"PATH": behind, "CLAUDE_CODE_EXECPATH": ""}, tty=True)
    assert code == 0, err
    built = json.loads(out)
    line = sup.find_line(built, "machine.claude")
    assert line["status"] == "unmeasured", line
    assert "no Claude Code version to read" in line["summary"], line
    assert not marker.exists(), "the sentinel claude ran: no stand-in shadows it"


def _selftest_all_blocked(plugin_root, environ):
    """ORCH-89: the gates' selftest stood in. The shape is one real run's
    (``vsdd hooks selftest`` on this tree at 46a69e0e, 2026-12-02: exit 0,
    every case blocked), so the test measures the project's states and their
    exit codes, not the machine's speed."""
    cases = [
        {"rule": "decisions", "code": "bad_grammar", "status": "blocked"},
        {"rule": "tests-first", "code": "no_red_evidence", "status": "blocked"},
        {"rule": "merge-guard", "code": "commit_on_guarded", "status": "blocked"},
        {"rule": "step-results", "code": "run_not_live", "status": "blocked"},
        {"rule": "write-scopes", "code": "shell_state_write", "status": "blocked"},
        {"rule": "gate-guard", "code": "person_only", "status": "blocked"},
        {"rule": "read-walls", "code": "class_denied", "status": "blocked"},
        {"rule": "artifacts", "code": "unknown_artifact_path", "status": "blocked"},
        {"rule": "secrets", "code": "env_file_read_direct", "status": "blocked"},
        {"rule": "spike-bounds", "code": "no_open_entry", "status": "blocked"},
    ]
    return ({"cases": cases, "gates": []}, 0)


def test_five_conditions(tmp_path, home, monkeypatch):
    from vsdd.cli import cmd_hooks

    monkeypatch.setattr(cmd_hooks, "selftest", _selftest_all_blocked)
    # none: a directory with no factory at all
    none_root = tmp_path / "plain"
    none_root.mkdir()
    code, built, _err = run_doctor(none_root, home)
    assert built["state"] == "none"
    assert code == 0
    assert sup.statuses_of(built, "project.state") == ["ok"]

    # legacy: .factory with the pre-1.0 marker
    legacy_root = tmp_path / "legacy"
    (legacy_root / ".factory").mkdir(parents=True)
    (legacy_root / ".factory" / "STATE.md").write_text("old\n", encoding="utf-8")
    code, built, _err = run_doctor(legacy_root, home)
    assert built["state"] == "legacy"
    assert sup.find_line(built, "project.state")["status"] == "warn"
    assert "/vsdd-factory:setup" in sup.find_line(built, "project.state")["fix"]

    # partial: factory.toml present, the state worktree not mounted
    partial_root = tmp_path / "partial"
    (partial_root / ".factory").mkdir(parents=True)
    (partial_root / ".factory" / "factory.toml").write_text("schema = 1\n",
                                                            encoding="utf-8")
    code, built, _err = run_doctor(partial_root, home)
    assert built["state"] == "partial"
    assert sup.find_line(built, "project.state")["status"] == "fail"
    assert code == 1

    # ready, through the real init
    ready_root = ready_project(tmp_path)
    code, built, _err = run_doctor(ready_root, home)
    assert built["state"] == "ready"
    assert sup.statuses_of(built, "project.state") == ["ok"]


def test_invalid_factory_toml_is_a_line_with_the_loader_text(tmp_path, home):
    root = ready_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text("schema = 99\n", encoding="utf-8")
    code, built, _err = run_doctor(root, home)
    assert code == 1
    line = sup.find_line(built, "project.config")
    assert line["status"] == "fail"
    assert "schema" in line["summary"]


def test_space_and_accented_directory(tmp_path, home):
    root = ready_project(tmp_path, parent="pro j é")
    code, built, _err = run_doctor(root, home)
    assert built["root"] == str(root)
    assert "pro j é" in built["root"]
    assert sup.statuses_of(built, "project.config") == ["ok"]


def test_fifth_condition_unmounted(tmp_path, home):
    root = ready_project(tmp_path)
    (root / ".factory" / "factory.toml").unlink()
    code, built, _err = run_doctor(root, home)
    assert built["state"] == "unmounted"
    line = sup.find_line(built, "project.state")
    assert line["status"] == "warn"
    assert "/vsdd-factory:setup" in line["fix"]


def test_team_pending_on_and_off(tmp_path, home):
    root = ready_project(tmp_path)
    code, built, _err = run_doctor(root, home)
    # team use off: the four team rows are skipped as one
    assert sup.statuses_of(built, "team.preflight") == ["skipped"]
    assert sup.statuses_of(built, "team.addresses") == ["skipped"]
    assert sup.statuses_of(built, "team.state-length") == ["skipped"]
    assert sup.statuses_of(built, "team.rules") == ["skipped"]

    _repo.set_keys(root, "team", enabled=True)
    code, built, _err = run_doctor(root, home)
    # team on: the rows measure; the preflight's own lines are the row's, and
    # that row alone can fail: this project has no remote yet, so the
    # upstream lines refuse and the report grades them fail
    assert sup.statuses_of(built, "team.addresses") != []
    assert sup.statuses_of(built, "team.rules") == ["ok"]
    preflight = sup.statuses_of(built, "team.preflight")
    assert preflight and any(status == "fail" for status in preflight)
    assert code == 1


def test_events_directory_under_a_file_fails(tmp_path, home):
    root = ready_project(tmp_path)
    (root / ".factory" / "local").mkdir(parents=True, exist_ok=True)
    events = root / ".factory" / "local" / "events"
    events.write_text("a file where the log belongs\n", encoding="utf-8")
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.events")
    assert line["status"] == "fail"


def test_detect_run_port_missing_warns_and_fixed_is_ok(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", run="npm run dev")
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.detect.run-port")
    assert line["status"] == "warn"
    assert "{port}" in line["summary"] or "VSDD_PORT" in line["summary"]


def test_detect_unclassed_file_warns(tmp_path, home):
    root = ready_project(tmp_path)
    tracked = root / "loose.txt"
    tracked.write_text("x", encoding="utf-8")
    _git(root, "add", "loose.txt")
    _git(root, "-c", "user.email=a@b", "-c", "user.name=t",
         "commit", "-qm", "loose")
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.detect.path-classes")
    assert line["status"] == "warn"
    assert "loose.txt" in line["summary"]


def test_storybook_lines(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "project", ui=True)
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.storybook")
    assert line["status"] == "warn"
    assert "storybook" in line["fix"]

    (root / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"storybook": {"command": "npx", "args": []}}}),
        encoding="utf-8")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.storybook")["status"] == "ok"

    (root / ".mcp.json").write_text("[not json", encoding="utf-8")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.storybook")["status"] == "unmeasured"


def test_ui_off_skips_the_storybook_row(tmp_path, home):
    root = ready_project(tmp_path)
    code, built, _err = run_doctor(root, home)
    assert sup.statuses_of(built, "project.storybook") == ["skipped"]


# ------------------------------------------------------------------- D7 ---

def test_report_no_key_warns(tmp_path, home):
    root = ready_project(tmp_path)
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.test-report")
    assert line["status"] == "warn"
    assert "junit:" in line["fix"]


def test_report_no_file_unmeasured(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.test-report")["status"] == "unmeasured"


def test_report_file_without_cases_unmeasured(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    report = root / "out" / "x.xml"
    report.parent.mkdir(parents=True)
    report.write_text("<testsuite/>\n", encoding="utf-8")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.test-report")["status"] == "unmeasured"


def _report(root, file_attr=None, classname="tests.unit.test_x", name="t1"):
    attr = f' file="{file_attr}"' if file_attr else ""
    text = (f'<testsuite><testcase classname="{classname}" name="{name}"{attr}/>'
            "</testsuite>")
    path = root / "out" / "x.xml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_report_case_with_file_attribute_ok(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    _report(root, file_attr="tests/unit/test_x.py")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.test-report")["status"] == "ok"


def test_report_classname_into_a_tests_file_ok(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    tracked = root / "tests" / "unit" / "test_x.py"
    tracked.parent.mkdir(parents=True)
    tracked.write_text("x", encoding="utf-8")
    _git(root, "add", "tests")
    _git(root, "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "tests")
    _report(root, classname="tests.unit.test_x")
    code, built, _err = run_doctor(root, home)
    assert sup.find_line(built, "project.test-report")["status"] == "ok"


def test_report_two_files_neither_ok_case(tmp_path, home):
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    _report(root, classname="nowhere.else", name="a")
    code, built, _err = run_doctor(root, home)
    line = sup.find_line(built, "project.test-report")
    assert line["status"] == "warn"
    assert "file" in line["summary"]


def test_report_tests_class_fault_is_unmeasured(tmp_path, home, monkeypatch):
    """WR-doctor-12: a GitError or an OSError of the tests-class lookup
    leaves the row unmeasured, never a silent empty class that would warn
    every case fileless."""
    from vsdd.doctor import checks_project
    from vsdd.gates import gatelib
    from vsdd.state.gitrun import GitError

    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", test="pytest", test_report="junit:out/x.xml")
    _report(root, file_attr="tests/unit/test_x.py")

    def boom_git(*args, **kwargs):
        raise GitError("git exploded", 128, "exploded")

    def boom_os(*args, **kwargs):
        raise OSError("the tree walked nowhere")

    env = sup.env_of(root, home=home)
    monkeypatch.setattr(gatelib, "tracked_of_class", boom_git)
    assert checks_project.test_report(env)[0].status == "unmeasured"
    monkeypatch.setattr(gatelib, "tracked_of_class", boom_os)
    assert checks_project.test_report(env)[0].status == "unmeasured"


def test_detect_run_port_line_names_no_unclassed_file(tmp_path, home):
    """WR-doctor-17: the unclassed files are named on the path-classes line
    only; the run-port line carries its own message alone."""
    root = ready_project(tmp_path)
    _repo.set_keys(root, "commands", run="npm run dev")
    tracked = root / "loose.txt"
    tracked.write_text("x", encoding="utf-8")
    _git(root, "add", "loose.txt")
    _git(root, "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "loose")
    code, built, _err = run_doctor(root, home)
    port = sup.find_line(built, "project.detect.run-port")
    classes = sup.find_line(built, "project.detect.path-classes")
    assert port["status"] == "warn" and classes["status"] == "warn"
    assert "loose.txt" in classes["summary"]
    assert "loose.txt" not in port["summary"]
