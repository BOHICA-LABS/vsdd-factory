"""The sweep sample (plan gate-sweep.md, "Test support"): the project the
``test_gate_sweep_*`` files run on.

Built on ``story_ready.make_project(tmp_path, product=gate_project.SAMPLE)``
and ``_repo.set_keys``: real init, real stores, real worktrees — no record
JSON by hand, no fixture file. The run is a ``maintain`` run with no cycle;
the specification files are written by ``state_fixtures.spec_file``; the
caller marker by ``gate_project.write_caller``. The project path carries a
space and ``é`` (U4), like every path a sweep must survive.
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

from tests.unit import gate_project, state_fixtures, story_ready, wave_project
from tests.unit._repo import set_keys

SESSION = story_ready.SESSION
IMPL = wave_project.IMPL

#: The project directory's name: a space and an accented letter in it.
NAME = "léAtion projet sweep"

#: The holder a test installs a fixture check into (a row's ``module:ATTR``
#: needs an importable home; a test patches this attribute with
#: ``monkeypatch.setattr`` and no file is written).
FIXTURE_CHECK = None


class Sweep:
    """The sample project and everything a test needs to steer it."""

    def __init__(self, root: Path, run: str, head: str):
        self.root = root
        self.run = run
        self.head = head

    @property
    def integration(self) -> Path:
        return self.root / ".worktrees" / "_integration"

    @property
    def sweep_data_dir(self) -> Path:
        return self.root / ".factory" / "local" / "evidence" / "sweep" / "data" / self.run

    def env(self, agent_type: str = IMPL) -> dict:
        return gate_project.env_with(self.root, agent_type)

    def marker(self, agent_type: str = IMPL) -> str:
        """A fresh caller marker of one agent type (the fence's form F2):
        a new key per call, the marker consumed by its first read."""
        return gate_project.write_caller(self.root, agent_type)


def project(tmp_path, *, commands=None, sources=(), spec=True) -> Sweep:
    """The sample: a story-ready project with the sample product, the given
    ``[commands]`` keys, the given ``[[discover.source]]`` rows, the
    specification files written when ``spec``, and one ``maintain`` run."""
    root = story_ready.make_project(Path(tmp_path) / NAME, product=gate_project.SAMPLE)
    if commands:
        set_keys(root, "commands", **commands)
    if sources:
        rows = [{"name": name, "command": command} for name, command in sources]
        set_keys(root, "discover", source=rows)
    if spec:
        spec_file(root, "specs/product/domain/core.md",
                  "---\ntitle: The domain\n---\n\n"
                  "## CAP-001: The capability\nThe capability the sample specifies.\n")
    run = runs_open(root)
    head = _head(root)
    return Sweep(root, run, head)


def spec_file(root, rel: str, text: str) -> Path:
    """One specification file of the sample, committed to the state tree."""
    return state_fixtures.spec_file(root, rel, text)


def runs_open(root) -> str:
    """One open ``maintain`` run with no cycle; answers its id."""
    from vsdd.state import runs

    record = runs.run_open(root, workflow="maintain", cycle="", session=SESSION)
    return str(record["id"])


def end_run(root, run: str) -> None:
    """End the run, so a sweep refuses it (5.1 b)."""
    from vsdd.state import runs

    runs.run_end(root, run)


def sweep(ns, *words, caller: str = "") -> tuple:
    """One in-process run of the dispatcher: ``gate sweep`` with ``words``,
    answered ``(code, json_object_or_empty, stderr)``."""
    return run_vsdd(ns.root, "gate", "sweep", *words, caller=caller)


def run_vsdd(root, *words, caller: str = "") -> tuple:
    home = Path(root).parents[1]
    o, e = io.StringIO(), io.StringIO()
    environ = {"HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    if caller:
        key = story_ready.write_caller(root) if caller == "@" else caller
        environ["VSDD_CALLER"] = key
    from vsdd.cli import dispatch

    code = dispatch.main(
        ["-C", str(root), *words, "--json"],
        stdout=o, stderr=e, stdin_tty=True, environ=environ)
    out = o.getvalue()
    return code, (json.loads(out) if out else {}), e.getvalue()


def in_process(ns, rows=None, only="", **extra) -> dict:
    """The worker's body over the sample, in this process: ``GS.work`` with a
    real ``wave_project.job_context``. ``rows`` replaces ``CHECKS`` for the
    call, back again afterwards."""
    from vsdd.gates import gate_sweep as gs

    ctx = wave_project.job_context(ns.root, run=ns.run, head=ns.head,
                                   only=only, **extra)
    if rows is None:
        return gs.work(ctx)
    original = gs.CHECKS
    gs.CHECKS = rows
    try:
        return gs.work(ctx)
    finally:
        gs.CHECKS = original


def counter_command(counter: Path) -> str:
    """An audit command that appends to the file at ``counter`` — the
    counter ``cli::measures_again`` reads (the tool cannot tell which files
    are a service clone's, so the command runs at every sweep that is due)."""
    return f"printf 'x\\n' >> {json.dumps(str(counter))}"


def write_note(root, name: str = "note.txt", text: str = "the note\n") -> Path:
    """One file a ``[[discover.source]]`` of the sample reads."""
    path = Path(root) / name
    path.write_text(text, encoding="utf-8")
    return path


def hold_delivery_lock(root, name: str = "deliver.lock"):
    """A held delivery lock file object, for ``job::lock_busy``: the caller
    closes it."""
    import fcntl

    handle = (Path(root) / ".factory" / "local" / name).open("a+")
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    return handle


def _head(root) -> str:
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def repro_config(root) -> str:
    """The one repro line of a sweep finding: the project's configuration,
    through the checks package's one repro builder."""
    from vsdd.gates.checks import repro

    return repro("config", root=root)
