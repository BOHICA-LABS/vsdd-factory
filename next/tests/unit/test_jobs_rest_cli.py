"""The command surface of ``env start`` and the promises around it (plan
jobs-rest.md 1.4, P-READY, JR-4, E2RUN-5).

Row 1 and the checkpoint go through the real launcher, as
``tests/unit/test_cmd_env.py`` runs it; the refusals run in process. The
loud failure is ``test_repo_refused``: an option the command does not take is
a usage error, exit 2, and not a start.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit import _jobs_rest, story_ready
from vsdd.cli import dispatch
from vsdd.gates import env
from vsdd.gates.jobs import job_key, root_of, stop_products, store_of

LAUNCH_SH = dispatch._PLUGIN_ROOT / "py" / "launch.sh"

READY_SENTENCE = (
    "`ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names."
)

RUN = "echo {port} > started.txt; echo $VSDD_PORT >> started.txt; sleep 30"


@pytest.fixture
def project(tmp_path, monkeypatch):
    stubs = tmp_path / "stub"
    _jobs_rest.stub_curl(stubs, "upfile")
    root = _jobs_rest.project(tmp_path, _jobs_rest.listen_run(stubs))
    (root / ".worktrees" / "S-1.01").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    yield root
    stop_products(root, grace=1.5)


def write_marker(root: Path, key: str, session: str, agent: str) -> str:
    """The marker file the hook runner would have written for a marked call."""
    calls = root / ".factory" / "local" / "hooks" / "calls"
    calls.mkdir(parents=True, exist_ok=True)
    marker = {
        "v": 1,
        "key": key,
        "session_id": session,
        "agent_id": agent,
        "agent_type": "vsdd-factory:clerk",
        "cwd": str(root),
        "ts": "2026-01-01T00:00:00.000Z",
    }
    (calls / f"{key}.json").write_text(json.dumps(marker), encoding="utf-8")
    return key


def _launcher_environ(caller_key: str | None, stubs: Path) -> dict:
    env_vars = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("VSDD_") and not key.startswith("UV_")
    }
    path_parts = [str(stubs), "/usr/bin", "/bin"]
    uv = shutil.which("uv")
    if uv:
        path_parts.append(str(Path(uv).parent))
    env_vars["PATH"] = ":".join(path_parts)
    if caller_key is not None:
        env_vars["VSDD_CALLER"] = caller_key
    return env_vars


def _launch(env_vars, project, cwd, *args):
    return subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", "-C", str(project), *args],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env_vars,
        cwd=str(cwd),
        timeout=180,
    )


def record_path(root: Path, subject: str) -> Path:
    key = job_key("env", subject, "")
    return root_of(root) / ".factory" / "local" / "jobs" / f"{key}.json"


def test_start(project, tmp_path):
    """Row 1: a marked agent's start, again at that commit, again after a
    commit: the same pid, then a new one with the old product gone."""
    stubs = tmp_path / "stub"
    env_vars = _launcher_environ("clijob0001", stubs)
    write_marker(project, "clijob0001", "sess-cli", "agent-cli")
    pids: list[int] = []
    for _leg in ("first", "again at the same commit"):
        proc = _launch(env_vars, project, tmp_path, "env", "start", "--subject", "S-1.01", "--json")
        assert proc.returncode == 0, (proc.stdout, proc.stderr)
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        assert payload["ok"] is True
        assert set(payload) == {"ok", "url", "port", "pid", "ready", "log"}
        assert payload["ready"] is True, payload
        if pids:
            assert payload["pid"] == pids[-1], "the same commit answered a new product"
        pids.append(payload["pid"])
    record = json.loads(record_path(project, "S-1.01").read_text(encoding="utf-8"))
    assert record["session_id"] == "sess-cli" and record["agent_id"] == "agent-cli"
    # A commit on the head the worktree reports: the product is replaced.
    commit = subprocess.run(
        ["git", "-C", str(project), "commit", "-qm", "next", "--allow-empty"],
        capture_output=True,
        text=True,
    )
    assert commit.returncode == 0, commit.stderr
    proc = _launch(env_vars, project, tmp_path, "env", "start", "--subject", "S-1.01", "--json")
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert payload["pid"] != pids[-1]
    started = (project / ".worktrees" / "S-1.01" / "started.txt").read_text().splitlines()
    assert len(started) == 2, started  # one launch line per product, two products
    _jobs_rest.wait_until(lambda: not _alive(pids[-1]))


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_checkpoint_stops(tmp_path):
    """Row 4: the checkpoint after a start - product stopped, record gone.
    The product is the story's (the checkpoint stops products by subject), so
    the story's worktree is a real git worktree the story's survey accepts."""
    from tests.unit._repo import set_keys

    root = story_ready.make_project(tmp_path)
    set_keys(root, "commands", run=RUN)
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", ".worktrees/S-9.01", "-b", "story/S-9.01"],
        check=True, capture_output=True, text=True,
    )
    try:
        started, code = env.start(root, "S-9.01", None)
        assert code == 0, started
        assert record_path(root, "S-9.01").exists()

        session = story_ready.SESSION
        key = story_ready.write_caller(root, session_id=session)
        survey_environ = {"HOME": str(tmp_path), "VSDD_CALLER": key}
        code, out, err = story_ready.run_vsdd(
            root, "survey", "story", "--subject", "S-9.01", "--json", environ=survey_environ
        )
        assert code == 0, err or out
        run_id = json.loads(out)["run_id"]

        key = story_ready.write_caller(root, session_id=session)
        environ = {"HOME": str(tmp_path), "VSDD_CALLER": key}
        code, out, err = story_ready.run_vsdd(
            root, "checkpoint", "story", "--run", run_id, "--subject", "S-9.01", "--json",
            environ=environ,
        )
        assert code == 0, err or out
        assert not record_path(root, "S-9.01").exists(), "the checkpoint left the product"
        assert _alive(started["pid"]) is False
    finally:
        stop_products(root, grace=1.5)


def run_main(argv, *, stdin_tty=True, environ):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(argv, stdout=out, stderr=err, stdin_tty=stdin_tty, environ=environ)
    return code, out.getvalue(), err.getvalue()


def test_repo_refused(project, tmp_path):
    """1.3: the hub's ``--repo`` is not built: a usage error, exit 2."""
    code, out, err = run_main(
        ["-C", str(project), "env", "start", "--subject", "S-1.01", "--repo", "x", "--json"],
        environ={"HOME": str(tmp_path)},
    )
    assert code == 2, (out, err)
    assert "--repo" in err
    payload = json.loads(out)
    assert payload["ok"] is False
    made = [
        path
        for pattern in ("*.json", "*.lock", "*.log")
        for path in store_of(project).glob(pattern)
    ]
    assert made == []


def test_odd_path(tmp_path, monkeypatch):
    """A project path with a space and a non-ASCII letter: the starts go
    through launch.sh, the readiness look is answered, and a second start at
    the same commit is answered from the record (5.1, WR-jobs-rest-8)."""
    holder = tmp_path / "a ödd próject"
    holder.mkdir()
    stubs = holder / "stub"
    _jobs_rest.stub_curl(stubs, "upfile")
    root = _jobs_rest.project(holder, _jobs_rest.listen_run(stubs))
    (root / ".worktrees" / "S-1.01").mkdir(parents=True, exist_ok=True)
    env_vars = _launcher_environ(None, stubs)  # no marker: a person's call
    pids: list[int] = []
    try:
        for _leg in ("first", "answered again at the same commit"):
            proc = _launch(env_vars, root, tmp_path, "env", "start", "--subject", "S-1.01", "--json")
            assert proc.returncode == 0, (proc.stdout, proc.stderr)
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
            assert payload["ok"] is True
            assert payload["ready"] is True, payload
            if pids:
                assert payload["pid"] == pids[-1], "the same commit answered a new product"
            pids.append(payload["pid"])
        page = (root / ".worktrees" / "S-1.01" / "started.txt").read_text()
        assert page.splitlines() == [str(pids[0])], "the second start launched again"
        stopped, code = env.stop(root, None, terminal=True)
        assert code == 0, stopped
        assert not record_path(root, "S-1.01").exists()
        _jobs_rest.wait_until(lambda: not _alive(pids[-1]))
    finally:
        stop_products(root, grace=1.5)


def test_callers():
    """P-READY: every shipped method that starts the product holds the
    sentence, word for word, where it starts it. A method of the three that
    exists and names ``env start`` is selected whether or not it still says
    ``ready`` - a sentence cut from a method fails here, not in a skip
    (WR-jobs-rest-8)."""
    methods = Path(dispatch._PLUGIN_ROOT) / "methods"
    named = ("demo.md", "holdout-eval.md", "ui-review.md")
    on_disk = []
    for name in named:
        path = methods / name
        if path.is_file():
            on_disk.append((name, path.read_text(encoding="utf-8")))
    relevant = [(name, text) for name, text in on_disk if "env start" in text]
    if not relevant:
        pytest.skip("no named method on disk starts the product yet")
    for name, text in relevant:
        assert READY_SENTENCE in " ".join(text.split()), (
            f"{name} does not hold the P-READY sentence"
        )


def test_doctor_curl(project, tmp_path, monkeypatch):
    """R-CURL through ``vsdd doctor --json``: warn without ``curl``, ok with
    the stub. The row never fails and never raises, so it is never the line
    that changes the exit status (JR-4): the doctor's exit code is the same
    with the row warning and with it ok (WR-jobs-rest-8)."""
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(env, "probe_tool", lambda: None)
    out = io.StringIO()
    warn_code = dispatch.main(
        ["-C", str(project), "doctor", "--json"],
        stdout=out,
        stderr=io.StringIO(),
        stdin_tty=True,
        environ={"HOME": str(tmp_path), "PATH": ""},
    )
    report = json.loads(out.getvalue())
    line = next(one for one in report["checks"] if one["id"] == "machine.curl")
    assert line["status"] == "warn"
    assert "curl was not found on PATH" in line["summary"]
    assert line["fix"] == "install curl"
    # The row never fails and never raises (JR-4): it is never the reason the
    # report is not ok, whatever the machine looks like.
    assert line["status"] != "fail"

    stubs = tmp_path / "stub"
    _jobs_rest.stub_curl(stubs, "always")
    monkeypatch.setenv("PATH", f"{stubs}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setattr(env, "probe_tool", lambda: shutil.which("curl"))
    out = io.StringIO()
    ok_code = dispatch.main(
        ["-C", str(project), "doctor", "--json"],
        stdout=out,
        stderr=io.StringIO(),
        stdin_tty=True,
        environ={"HOME": str(tmp_path), "PATH": f"{stubs}"},
    )
    report = json.loads(out.getvalue())
    line = next(one for one in report["checks"] if one["id"] == "machine.curl")
    assert line["status"] == "ok"
    assert "curl found at" in line["summary"]
    assert ok_code == warn_code, "the machine.curl row changed the doctor's exit status"


def test_job_events_for_a_terminal_session(project, tmp_path, monkeypatch):
    """E2RUN-5: a delivery with no session - a person at a terminal - leaves
    its ``job.started`` and ``job.done`` under the fixed name ``terminal``."""
    from vsdd.events import EventLog, events_dir_for
    from vsdd.gates.jobs import JobSpec, attach

    events_dir = tmp_path / "events"
    monkeypatch.setenv("VSDD_EVENTS_DIR", str(events_dir))
    sp = JobSpec(
        command="gate red",
        subject="S-9.01",
        commit="",
        work="vsdd.gates.jobs:run_shell",
        args={"command": "echo ok", "cwd": str(project)},
        error_shape={},
        session_id=None,
    )
    outcome = attach(project, sp, wait=30, retry="retry")
    assert outcome.pending is False and outcome.output["ok"] is True
    events = EventLog(events_dir_for(project), "terminal").read()
    types = {event["type"] for event in events}
    assert {"job.started", "job.done"} <= types, types
    for event in events:
        assert event["session_id"] == "terminal"


def test_terminal_session_has_one_home():
    """The fixed session name of a caller with no session is spelled once, as
    ``vsdd.events.TERMINAL_SESSION`` (E2RUN-5): every consumer imports it, and
    no consumer spells the literal again (WR-jobs-rest-13). The ``settled_by``
    value in ``state/decisions.py`` is another field and stays."""
    import ast

    py_root = dispatch._PLUGIN_ROOT / "py" / "vsdd"
    consumers = (
        "gates/jobs.py",
        "state/cmd_decide.py",
        "delivery/pr.py",
        "delivery/deliver.py",
    )

    def parsed(rel: str):
        return ast.parse((py_root / rel).read_text(encoding="utf-8"))

    homes = [
        node
        for node in ast.walk(parsed("events.py"))
        if isinstance(node, ast.Assign)
        and any(getattr(target, "id", None) == "TERMINAL_SESSION" for target in node.targets)
        and isinstance(node.value, ast.Constant)
        and node.value.value == "terminal"
    ]
    assert len(homes) == 1, "the session name 'terminal' lost its one home in vsdd.events"
    for rel in consumers:
        tree = parsed(rel)
        literals = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and node.value == "terminal"
        ]
        assert not literals, f"{rel} spells the literal instead of importing TERMINAL_SESSION"
        imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            and any(alias.name == "TERMINAL_SESSION" for alias in node.names)
        ]
        assert imports, f"{rel} no longer imports TERMINAL_SESSION"
