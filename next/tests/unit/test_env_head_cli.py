"""``env start --head`` on the command line (round fix-env-head).

The handlers are ``test_env_head_flow.py``'s; these tests exercise the
wrapping and the faces a break must show: a story start unchanged byte for
byte, the usage errors of ``--head``, one launch through the real
``launch.sh``, the single caller of ``env.start``, the schema's ``head`` tie
and the page's sentences.
"""

from __future__ import annotations

import ast
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.design import design_path
from tests.tree import ROOT, tree_path
from tests.unit import _jobs_rest, _repo
from tests.unit._repo import set_keys
from tests.unit.test_cmd_env import _launch_cli, _launcher_environ, write_marker
from tests.unit.test_env import RUN
from tests.unit.test_env_head_flow import commit_file
from vsdd.cli import dispatch
from vsdd.gates import env
from vsdd.gates.baseline import _HEAD_RE
from vsdd.gates.jobs import job_key, root_of

# ``patches`` and ``finish`` come from the support module, registered as a
# plugin; they are not imported from the test module ``test_env_head_flow``
pytest_plugins = ["tests.unit.env_head_fixtures"]

BREAKS = Path(__file__).resolve().parent / "env_head_breaks.json"
PAGE = design_path("commands/env-start.md")
SHIPPED_SCHEMA = ROOT / "plugins" / "vsdd-factory" / "schemas" / "env-result.schema.json"

requires_uv = pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")

#: The eighteen keys of ``_product_record``, a literal: the base's seventeen
#: and ``leader_start``, the start mark of the product's first process, which
#: every start writes into the record since ORCH-1310 (co-final-product-229).
PRODUCT_KEYS = {
    "v", "key", "kind", "command", "subject", "commit", "state", "created",
    "started", "finished", "pid", "nonce", "session_id", "agent_id", "port",
    "url", "cwd", "leader_start",
}


def _start(root: Path, subject: str, head: str | None, tmp: Path) -> tuple[int, dict]:
    argv = ["-C", str(root), "env", "start", "--subject", subject, "--json"]
    if head is not None:
        argv += ["--head", head]
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(argv, stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(tmp)})
    payload = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, payload


# --- row 1: a story subject is unchanged -------------------------------------


def test_story_unchanged(tmp_path, patches, finish, home_calls_of):
    """Row 1: a story start answers the base's bytes, and the home is not
    entered - ``head`` is never added for a story."""
    root = _repo.make_project(tmp_path)
    finish.append(root)
    set_keys(root, "commands", run=RUN)
    (root / ".worktrees" / "S-1.01").mkdir(parents=True, exist_ok=True)
    code, payload = _start(root, "S-1.01", None, tmp_path)
    assert code == 0, payload
    assert list(payload) == ["ok", "url", "port", "pid", "ready", "log"]
    record_path = (
        root_of(root) / ".factory" / "local" / "jobs" / f"{job_key('env', 'S-1.01', '')}.json"
    )
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert set(record) == PRODUCT_KEYS
    assert len(record) == 18
    assert home_calls_of == []


@pytest.fixture
def home_calls_of(monkeypatch):
    """The calls the home received (the flow file's counter, rebinding the
    name the cli tests read)."""
    from vsdd.gates import gatelib

    calls = []
    original = gatelib.integration_under_lock

    def spy(root, head, *, wait):
        calls.append(head)
        return original(root, head, wait=wait)

    monkeypatch.setattr(gatelib, "integration_under_lock", spy)
    return calls


# --- rows 2 to 4: the usage errors -------------------------------------------

_M1 = "--head <commit> is required for subject {subject}: its product runs in " \
    "the integration worktree, at the commit given"
_M2 = "--head is not taken for a story: S-1.01 runs in its own worktree"
_M3 = "--head must be a full commit id in lower-case hexadecimal, not '{head}'"

_NON_STORY = ("W-01", "c-1", "maintain", "spike-x", "demo-1")


def _usage_cases():
    cases = []
    for tag, head in (("full", "b" * 40), ("word", "HEAD"), ("short", "a" * 39),
                      ("upper", "B" * 40)):
        cases.append(pytest.param("S-1.01", head, _M2, id=f"story-{tag}"))
    for subject in _NON_STORY:
        cases.append(pytest.param(subject, None, _M1.format(subject=subject),
                                  id=f"{subject}-none"))
        for tag, head in (("word", "HEAD"), ("short", "a" * 39), ("upper", "C" * 40)):
            cases.append(pytest.param(subject, head, _M3.format(head=head),
                                      id=f"{subject}-{tag}"))
    return cases


@pytest.fixture(scope="module")
def usage_project(tmp_path_factory):
    root = _repo.make_project(tmp_path_factory.mktemp("env-head-usage"))
    (root / ".worktrees" / "S-1.01").mkdir(parents=True, exist_ok=True)
    return root


@pytest.mark.parametrize("subject,head,message", _usage_cases())
def test_usage(usage_project, subject, head, message):
    """Each case exits 2, names ``--head`` and the row's message, and leaves
    the job store untouched."""
    root = usage_project
    code, payload = _start(root, subject, head, root.parent)
    assert code == 2, (subject, head, payload)
    assert payload["ok"] is False
    assert payload["error"] == message
    assert "--head" in payload["error"]
    made = [
        path
        for pattern in ("*.json", "*.lock", "*.log")
        for path in (root_of(root) / ".factory" / "local" / "jobs").glob(pattern)
    ]
    assert made == []


# --- row 6 through the launcher ----------------------------------------------


@requires_uv
def test_launched(tmp_path, patches, finish):
    """Row 6 once through ``launch.sh``: the head reaches the answer, the
    record and the integration tree - and the product itself runs while the
    delivery lock is held, which its run command records."""
    stubs = tmp_path / "stub"
    _jobs_rest.stub_curl(stubs, "upfile")
    root = _repo.make_project(tmp_path / "with a space")
    finish.append(root)
    # The product's first act, before the up-file names it ready: a flock probe
    # of the delivery lock, its verdict written into the stub directory.
    deliver = root / ".factory" / "local" / "deliver.lock"
    verdict = stubs / "lock-verdict.txt"
    probe = stubs / "lockprobe.py"
    probe.write_text(
        "import fcntl, sys\n"
        "handle = open(sys.argv[1], 'a+')\n"
        "try:\n"
        "    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
        "    verdict = 'free'\n"
        "    fcntl.flock(handle, fcntl.LOCK_UN)\n"
        "except OSError:\n"
        "    verdict = 'held'\n"
        "handle.close()\n"
        "with open(sys.argv[2], 'w') as out:\n"
        "    out.write(verdict)\n",
        encoding="utf-8",
    )
    run = (
        "echo $$ >> started.txt; "
        f"python3 {shlex.quote(str(probe))} {shlex.quote(str(deliver))} "
        f"{shlex.quote(str(verdict))}; "
        f": > {shlex.quote(str(stubs))}/up-$VSDD_PORT; exec sleep 60"
    )
    set_keys(root, "commands", run=run)
    h1 = env._head(root)
    h2 = commit_file(root, "docs/launched.txt", "launched\n")
    from vsdd.state.worktrees import set_integration

    set_integration(root, h1)
    env_vars = _launcher_environ("fixenvhead1")
    env_vars["PATH"] = f"{stubs}:{env_vars['PATH']}"
    write_marker(root, "fixenvhead1", "sess-fix-head", "agent-fix-head")
    proc = _launch_cli(
        env_vars, root, tmp_path, "env", "start", "--subject", "W-01", "--head", h2, "--json"
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["ok"] is True
    assert payload["head"] == h2
    record_path = (
        root_of(root) / ".factory" / "local" / "jobs" / f"{job_key('env', 'W-01', '')}.json"
    )
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["commit"] == h2
    assert env._head(root / ".worktrees" / "_integration") == h2
    # The product ran while the home held the delivery lock.
    assert verdict.read_text(encoding="utf-8") == "held"


# --- the guard rails ---------------------------------------------------------


def test_one_caller():
    """No module of the plugin but ``gates/env.py`` and ``gates/cmd_env.py``
    calls ``env.start`` or imports ``start`` from ``gates.env``."""
    plugin_py = ROOT / "plugins" / "vsdd-factory" / "py" / "vsdd"
    allowed = {"gates/env.py", "gates/cmd_env.py"}
    offenders = []
    for path in sorted(plugin_py.rglob("*.py")):
        rel = path.relative_to(plugin_py).as_posix()
        if rel in allowed:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            calls_env_start = (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "start"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "env"
            )
            imports_start = (
                isinstance(node, ast.ImportFrom)
                and node.module is not None
                and (node.module == "env" or node.module.endswith("gates.env"))
                and any(alias.name == "start" for alias in node.names)
            )
            if calls_env_start or imports_start:
                offenders.append(rel)
                break
    assert offenders == []


def test_schema_tie():
    """The schema's ``head`` ties ``_HEAD_RE``: forty and sixty-four fit,
    thirty-nine, fifty and sixty-five fit neither; a refusal takes none."""
    from vsdd.schema import validate
    from vsdd.state.store import schema_of

    schema = schema_of("env-result")
    ok = {
        "ok": True,
        "url": "http://127.0.0.1:28100",
        "port": 28100,
        "pid": 1,
        "ready": True,
        "log": "/proj/.factory/local/jobs/env-W-01.log",
    }
    for size in (40, 64):
        head = "a" * size
        assert _HEAD_RE.fullmatch(head) is not None
        assert validate({**ok, "head": head}, schema) == []
    for size in (39, 50, 65):
        head = "a" * size
        assert _HEAD_RE.fullmatch(head) is None
        assert validate({**ok, "head": head}, schema) != []
    refused = {"ok": False, "error": "refused", "log": "/x.log", "head": "a" * 40}
    assert validate(refused, schema) != []


def test_spec():
    """The page's sentences: the syntax, the added passage, the two amended
    sentences and the three refusal phrases of the plan's section 5."""
    text = PAGE.read_text(encoding="utf-8")
    assert "`vsdd env start --subject <id> [--head <commit>]`" in text
    assert "A subject that is no story id names the commit its product runs" in text
    assert "required for it and refused for a story id" in text
    assert "under the local delivery lock ([[command:story-deliver]])" in text
    assert "held until the launch has answered" in text
    assert "never in the spike's own worktree" in text
    assert "with `--head` up to 170: the wait for the delivery lock is added" in text
    assert (
        "a gate's job, a local delivery or a start with `--head` for another "
        "subject re-sets the tree" in text
    )
    assert "beneath the running product, which is not told" in text
    assert "the step that started it starts it again" in text
    assert (
        "a story worktree directory that does not exist is the negative answer, "
        "and an absent integration worktree is made at the `--head` commit" in text
    )
    assert "the story's worktree does not exist" in text
    for phrase in (
        "the commit is not a commit of this repository",
        "is on the history of neither the integration branch nor a hotfix branch",
        "the integration worktree could not be set",
    ):
        assert phrase in text, phrase


def test_ruff_clean():
    """Ruff holds no finding against this file (wave-2 ORDER 7, rule 4). The
    fixture parameters come from the support module ``env_head_fixtures``,
    registered as a plugin above; no line needs a ``noqa`` consent."""
    done = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", str(Path(__file__))],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        timeout=300,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_break_table_is_honest():
    """Every entry of the table of breaks: the file exists, the old text
    stands in it exactly once, old and new differ, and every named test id
    names a test that exists - collected, not run."""
    entries = json.loads(BREAKS.read_text(encoding="utf-8"))
    assert isinstance(entries, list) and entries
    listing = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "--collect-only", "-q",
         "-p", "no:cacheprovider",
         "tests/unit/test_env_head_flow.py", "tests/unit/test_env_head_cli.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        timeout=300,
    )
    collected = {line.strip() for line in listing.stdout.splitlines() if "::" in line}
    for entry in entries:
        assert {"id", "file", "old", "new", "tests", "why"} <= set(entry), entry["id"]
        path = tree_path(entry["file"])
        assert path.exists(), entry["id"]
        text = path.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        for test in entry["tests"]:
            assert test in collected, (entry["id"], test)
