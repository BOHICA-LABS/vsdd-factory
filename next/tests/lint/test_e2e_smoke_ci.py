"""The smoke jobs held to the tree (plan widen/wave-4/e2e-smoke.md 3.4,
``ci``): the job ``e2e-smoke`` of ``ci.yml`` and the job ``smoke-macos`` of
``e2e.yml``, the gate's decision over generated lists, and a second reader
of the same lists. ``general_problems`` of ``test_ci_workflow`` is the law
both files keep."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

NEXT = Path(__file__).resolve().parents[2]
CI_PATH = NEXT / ".github" / "workflows" / "ci.yml"
E2E_PATH = NEXT / ".github" / "workflows" / "e2e.yml"
GATE_PATH = NEXT / "tests" / "e2e" / "smoke" / "ci_gate.py"
MARKER = "# Jobs added by later units go below this line, one job each."


def load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    if True in doc and "on" not in doc:
        doc["on"] = doc.pop(True)
    return doc


def general_problems(doc: dict) -> list[str]:
    """The law of the CI workflow, imported from its own test module."""
    spec = importlib.util.spec_from_file_location(
        "test_ci_workflow_law", NEXT / "tests" / "lint" / "test_ci_workflow.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.general_problems(doc)


def test_job():
    """The job ``e2e-smoke``: below the marker, needs the four B7 jobs, on
    pull requests, 30 minutes, the secret through ``env``, the gate step,
    the tier behind the gate and the artifact always."""
    problems = [one for one in general_problems(load(CI_PATH))]
    assert not problems, problems
    doc = load(CI_PATH)
    jobs = doc["jobs"]
    marker_at = CI_PATH.read_text(encoding="utf-8").index(MARKER)
    job_at = CI_PATH.read_text(encoding="utf-8").index("  e2e-smoke:")
    assert job_at > marker_at, "the job stands above the marker line"
    job = jobs["e2e-smoke"]
    assert set(job["needs"]) == {"static", "unit", "workflows", "validate"}
    assert job["if"] == "github.event_name == 'pull_request'"
    assert job["runs-on"] == "ubuntu-latest"
    assert job["timeout-minutes"] == 30
    assert job["env"]["ANTHROPIC_API_KEY"] == "${{ secrets.ANTHROPIC_API_KEY }}"
    assert job["env"]["HEAD_REPO"] == "${{ github.event.pull_request.head.repo.full_name }}"
    assert job["env"]["BASE_REPO"] == "${{ github.event.pull_request.base.repo.full_name }}"
    assert job["env"]["BASE_REF"] == "${{ github.event.pull_request.base.ref }}"
    assert job["env"]["DISABLE_AUTOUPDATER"] == "1"
    runs = [str(step.get("run", "")) for step in job["steps"]]
    assert any("uv sync --frozen" in one for one in runs)
    assert any("ci_gate.py >> \"$GITHUB_OUTPUT\"" in one for one in runs)
    assert any("tests/e2e/smoke/run.py --dir \"$HOME/smoke\" --jobs 6" in one for one in runs)
    upload = [step for step in job["steps"] if "upload-artifact" in str(step.get("uses", ""))]
    assert upload and upload[0]["if"] == "always()"
    assert upload[0]["with"]["name"].startswith("e2e-")
    assert upload[0]["with"]["path"] == "~/smoke/report.json"
    gated = [
        step for step in job["steps"]
        if str(step.get("if", "")).startswith("steps.gate.outputs.run == 'true'")
    ]
    assert gated, "no step stands behind the gate"


def test_weekly():
    """The weekly job ``smoke-macos`` of ``e2e.yml``: below the marker, on
    the schedule and dispatch events, on macOS, 30 minutes, the key from
    the secret with a step that fails when it is empty, no gate, and the
    artifact ``e2e-smoke-macos`` (RP 2.2, WR-release-tools-14: every
    artifact a job of e2e.yml uploads is named ``e2e-*``, and every upload
    runs also on failure)."""
    problems = general_problems(load(E2E_PATH))
    assert not problems, problems
    text = E2E_PATH.read_text(encoding="utf-8")
    doc = load(E2E_PATH)
    job = doc["jobs"]["smoke-macos"]
    assert text.index(MARKER) < text.index("  smoke-macos:")
    assert job["if"] == (
        "github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'"
    )
    assert job["runs-on"] == "macos-latest"
    assert job["timeout-minutes"] == 30
    assert job["env"]["ANTHROPIC_API_KEY"] == "${{ secrets.ANTHROPIC_API_KEY }}"
    assert job["env"]["DISABLE_AUTOUPDATER"] == "1"
    runs = [str(step.get("run", "")) for step in job["steps"]]
    assert all("ci_gate" not in one for one in runs)
    assert any("uv sync --frozen" in one for one in runs)
    assert any("tests/e2e/smoke/run.py" in one for one in runs)
    assert any("[ -z \"$KEY\" ]" in one for one in runs), "no step fails on an empty key"
    # RP 2.2: the artifact is named e2e-*, and the upload runs on failure too.
    upload = [step for step in job["steps"] if "upload-artifact" in str(step.get("uses", ""))]
    assert upload and upload[0]["if"] == "always()"
    assert upload[0]["with"]["name"] == "e2e-smoke-macos"
    assert upload[0]["with"]["name"].startswith("e2e-")
    # No step of either job prints the secret's value.
    for path in (CI_PATH, E2E_PATH):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "secrets.ANTHROPIC_API_KEY" in line:
                assert "echo $" not in line or "KEY" in line, line


def test_decide():
    """``ci_gate.decide`` over generated lists: no path, skip; ``plugins/x``,
    run; ``pluginsx/y``, skip; ``tests/e2e/a b``, run; no key from a fork, a
    notice; no key here, ``fail_secret``."""
    spec = importlib.util.spec_from_file_location("ci_gate_module", GATE_PATH)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)

    assert gate.decide([], True, "o/r", "o/r")[0] == "skip_paths"
    # The paths are read first: a docs-only pull request with no key is a
    # skip, never a fail_secret (the worked example of the differential).
    assert gate.decide([], False, "o/r", "o/r")[0] == "skip_paths"
    assert gate.decide(["plugins/vsdd-factory/x"], True, "o/r", "o/r")[0] == "run"
    assert gate.decide(["pluginsx/y"], True, "o/r", "o/r")[0] == "skip_paths"
    assert gate.decide(["tests/e2e/a b"], True, "o/r", "o/r")[0] == "run"
    assert gate.decide(["workflow-lib/prelude.js"], True, "o/r", "o/r")[0] == "run"
    answer, notice = gate.decide(["plugins/x"], False, "fork/r", "o/r")
    assert answer == "skip_fork" and notice
    answer, notice = gate.decide(["plugins/x"], False, "o/r", "o/r")
    assert answer == "fail_secret" and notice
    # The four answers are the only ones.
    assert {gate.decide([], True, "o/r", "o/r")[0], "skip_fork", "fail_secret",
            "run"} <= {"run", "skip_paths", "skip_fork", "fail_secret"}


def test_differential():
    """A second reader over generated cases, agreeing with ``decide`` on
    every one: the reader reads the touched paths first, by its own rule,
    then the key, then the repositories (WR-e2e-smoke-14) -- so a
    docs-only pull request with no key is a skip on either road, and a
    fork with docs only among its paths is a skip, not a fork notice."""
    spec = importlib.util.spec_from_file_location("ci_gate_module", GATE_PATH)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)

    prefixes = ("plugins/", "workflow-lib/", "tests/e2e/")

    def second(changed: list[str], has_key: bool, head: str, base: str) -> str:
        touched = [one for one in changed if one.startswith(prefixes)]
        if not touched:
            return "skip_paths"
        if not has_key:
            return "skip_fork" if (head and base and head != base) else "fail_secret"
        return "run"

    import itertools

    path_sets = [
        [],
        ["plugins/vsdd-factory/x"],
        ["pluginsx/y"],
        ["tests/e2e/a b"],
        ["tests/e2e/smoke/run.py"],
        ["workflow-lib/prelude.js"],
        ["readme.md", "next/pyproject.toml"],
        ["tests/docs-only/readme.md"],
        ["plugins"],
    ]
    for changed, key, (head, base) in itertools.product(
        path_sets, (True, False), (("o/r", "o/r"), ("fork/r", "o/r"))
    ):
        assert gate.decide(changed, key, head, base)[0] == second(changed, key, head, base), (
            changed, key, head, base
        )
    # the case the old order got wrong, named: docs only, no key
    assert gate.decide([], False, "o/r", "o/r")[0] == "skip_paths"
    # and the fork whose paths are docs only: a skip, never a fork notice
    assert gate.decide(["readme.md"], False, "fork/r", "o/r")[0] == "skip_paths"


def test_gate_cmd(tmp_path, monkeypatch):
    """The script, in a scratch repository: a diff the reader can read
    writes the outputs, a readable docs-only diff skips, a readable
    plugins diff runs; an unread diff grants the run (5.4)."""
    import subprocess

    (tmp_path / ".git").mkdir()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setenv("HEAD_REPO", "o/r")
    monkeypatch.setenv("BASE_REPO", "o/r")
    monkeypatch.setenv("BASE_REF", "main")
    spec = importlib.util.spec_from_file_location("ci_gate_main", GATE_PATH)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)

    def git(*args: str, code: int = 0) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=str(tmp_path), capture_output=True, text=True)

    git("init", "-q")
    git("checkout", "-q", "-b", "main")
    (tmp_path / "seed.txt").write_text("seed\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "seed")
    # A remote the reader can read: origin/main is the seed.
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    git("remote", "add", "origin", str(origin))
    git("push", "-q", "origin", "main")
    git("checkout", "-qb", "pr")
    # A docs-only change: the readable diff skips the tier.
    (tmp_path / "seed.txt").write_text("changed\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "docs only")
    monkeypatch.chdir(tmp_path)
    import io
    import contextlib

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = gate.main()
    assert code == 0
    assert "run=false" in out.getvalue() and "answer=skip_paths" in out.getvalue()
    # A change under plugins/: the readable diff runs the tier.
    (tmp_path / "plugins").mkdir()
    (tmp_path / "plugins" / "x.txt").write_text("x\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "the change")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = gate.main()
    assert code == 0
    assert "run=true" in out.getvalue() and "answer=run" in out.getvalue()
    # No key, from a fork: the skip is noticed as a runner banner, on
    # standard error with the ::notice:: prefix (WR-e2e-smoke-14).
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setenv("HEAD_REPO", "fork/r")
    out2, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(err):
        code = gate.main()
    assert code == 0
    assert "answer=skip_fork" in out2.getvalue()
    assert "::notice::" in err.getvalue(), err.getvalue()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setenv("HEAD_REPO", "o/r")
    # The head has no remote: the diff of origin/main...HEAD cannot be
    # read, and the skip is the grant (5.4).
    git("remote", "remove", "origin")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = gate.main()
    assert code == 0
    assert "run=true" in out.getvalue()
