"""The hub project builder (plan widen/wave-4/hub-state.md, "Test support").

``make_hub(tmp_path)`` builds a hub with the members ``api`` at
``repos/api`` and ``web é`` at ``repos/web é``, each a clone of its own
bare seed repository, and runs the real ``vsdd init --hub`` over it. Markers
come from :func:`tests.unit.story_ready.write_caller` — the suite's one
marker helper (RS P5) — never from a file written by hand.

The names the five cross tests of the workflow seam read (ORCH-328 c): ``single`` —
one plain, ready project; ``hub`` — the hub; ``make`` — both, a :class:`World`
that is itself the hub's root path and carries the two projects beside it.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from tests.unit.story_ready import run_vsdd, write_caller

IDENTITY = ("git", ["-c", "user.email=factory@example.test", "-c", "user.name=Factory Test"])

MEMBERS = (("api", "repos/api"), ("web", "repos/web é"))

SESSION = "hub-session"


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *IDENTITY[1], *args],
        cwd=root,
        check=check,
        capture_output=True,
        text=True,
    )


def make_seed(tmp_path: Path, name: str) -> Path:
    """A bare seed repository with one commit on ``main``."""
    seed = tmp_path / f"seed-{name}.git"
    seed.mkdir()
    _git(seed, "init", "--bare", "-b", "main")
    return seed


def clone_member(tmp_path: Path, hub: Path, name: str, rel: str) -> Path:
    """One member: a clone of its bare seed at ``hub/<rel>``, with a commit
    so ``git ls-files`` answers and the seed holds it (a delivery mode ``pr``
    reads the remote's head)."""
    seed = make_seed(tmp_path, name)
    directory = hub / rel
    directory.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", str(seed), str(directory)], check=True,
                   capture_output=True, text=True)
    (directory / "readme.md").write_text(f"# {name}\n", encoding="utf-8")
    (directory / "app.py").write_text(
        f"VALUE = {name!r}\n", encoding="utf-8"
    )
    _git(directory, "add", "-A")
    _git(directory, "commit", "-qm", "seed")
    _git(directory, "push", "-q", "origin", "HEAD:main")
    return directory


def make_hub(tmp_path, *, members=MEMBERS, ui: bool = False, **_ignored) -> Path:
    """The hub: the members cloned, ``vsdd init --hub`` run for real. The
    base is made when absent, so a caller's own ``hub`` directory beneath it
    is a base too (the release seam passes ``tmp_path / "hub"``). With
    ``ui`` the hub's ``[project]`` carries ``ui = true``: every member's
    view then answers ui true, where the hub as built (the default) leaves
    both members without a UI (ORCH-447)."""
    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    hub = tmp_path / "hub"
    hub.mkdir()
    _git(hub, "init", "-q", "-b", "develop")
    for key, value in (("user.email", "factory@example.test"),
                       ("user.name", "Factory Test")):
        _git(hub, "config", key, value)
    (hub / "README.md").write_text("# hub\n", encoding="utf-8")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "hub")
    arguments: list[str] = ["init", "--hub"]
    for name, rel in members:
        clone_member(tmp_path, hub, name, rel)
        arguments.append(f"--member={name}={rel}")
    code, out, err = run_vsdd(hub, *arguments)
    if code != 0:
        raise AssertionError(f"init --hub failed: {err or out}")
    if ui:
        # the hub's own [project]: the member's view takes project from it
        # (D2), so its ui key is every member's view ui true (ORCH-447);
        # init wrote the key, the value is turned
        config_path = hub / ".factory" / "factory.toml"
        lines = config_path.read_text(encoding="utf-8").splitlines()
        out: list[str] = []
        in_project = False
        changed = False
        for line in lines:
            head = line.strip()
            if head.startswith("["):
                in_project = head == "[project]"
            elif in_project and not changed and (
                    head.startswith("ui ") or head.startswith("ui=")):
                line = "ui = true"
                changed = True
            out.append(line)
        assert changed, "\n".join(out)
        config_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return hub


def caller(hub: Path, session: str = SESSION) -> str:
    """The caller marker of a shipped run, through the suite's one writer."""
    return write_caller(hub, session_id=session)


def admitted_story(hub: Path, tmp: Path, *, story: str = "S-1.01",
                   repo: str = "api") -> str:
    """One story admitted the tool's way (delivery's rows 1 and 2): the
    cycle open, the story naming its member, a run begun at the member's
    scope, ``admit`` run, and a commit on the story branch after its base.
    Returns the run id."""
    from tests.e2e.fixtures.load import make_ready

    code, out, err = vsdd(hub, "config", "set", "commands.test",
                          "echo '<testsuite/>' > report.xml", tmp=tmp)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "config", "set", "commands.test_report",
                          "junit:report.xml", tmp=tmp)
    assert code == 0, (out, err)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"w1": [story]}, session=SESSION, flush=False)
    path = hub / ".factory" / "stories" / f"E-{story[2:].split('.', 1)[0]}" / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                "cycle: c-1",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.admission import admit
    from vsdd.state.commits import flush

    result = flush(hub, "the hub story file")
    assert result["state"] in ("committed", "clean"), result
    site = SH.unit_site(hub, "story", story)
    begun = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="story", subject=story,
        session=SESSION, cycle="c-1", repository=site.name, stories=[story],
    )
    admit(hub, cycle="c-1", story=story, run=begun["run"]["id"],
          admitted_by=SESSION)
    # a commit on the story branch after its base: the work red and green
    # judge, and the range deliver's own check reads
    tree = hub / ".worktrees" / story
    (tree / "work.md").write_text("work\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True,
                   capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(tree), "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", "commit", "-qm", "the story's work"],
        check=True, capture_output=True, text=True,
    )
    return begun["run"]["id"]


def vsdd(root, *args: str, key: str = "", session: str = SESSION,
         tmp: Path | None = None) -> tuple[int, str, str]:
    """One run of ``vsdd`` with the caller marker in the environment."""
    environ = {"HOME": str(tmp or root)}
    if key:
        environ["VSDD_CALLER"] = key
    return run_vsdd(root, *args, environ=environ)


def data(out: str) -> dict:
    """The object of a ``--json`` reply."""
    import json

    return json.loads(out)


# ---------------------------------------------------------- the seam names ---
#
# The shapes the five cross tests use (ORCH-328 c), each read before it was
# written: wf_feature's ``single(tmp_path)`` and ``hub(tmp_path)``; wf_release's
# ``single(tmp_path / "single")`` and ``hub(tmp_path / "hub")``; wf_verify's
# ``make(tmp_path / "hub")`` read for its ``.root``; wf_maintain's
# ``with make() as root:`` reading ``root.single`` and ``root.hub``; wf_wave's
# ``make()`` used straight as the hub's path.


class World:
    """The ``make()`` answer: the hub's root, carrying the single project
    (``world.single``) and the hub (``world.hub``, and ``world.root`` — the
    attribute wf_verify's leg reads, the hub itself, never a guessed one),
    standing as a path wherever a path is read (``os.fspath``). Entering a
    ``with`` yields the world, wf_maintain's leg."""

    def __init__(self, hub_path: Path, single_path: Path,
                 base: Path | None = None):
        self._hub = Path(hub_path)
        self.single = Path(single_path)
        # the base make() made for itself — remembered only then, and
        # removed when the world is left (widen-hub-state-r2-C1-1)
        self._base = Path(base) if base is not None else None

    @property
    def root(self) -> Path:
        """The hub's root: the world's own hub (the wf_verify attribute)."""
        return self._hub

    @property
    def hub(self) -> Path:
        """The hub's root."""
        return self._hub

    def __fspath__(self) -> str:
        return str(self._hub)

    def __str__(self) -> str:
        return str(self._hub)

    def __repr__(self) -> str:
        return f"World({self._hub})"

    def __truediv__(self, other):
        return self._hub / other

    def __eq__(self, other):
        if isinstance(other, World):
            return self._hub == other._hub
        return self._hub == other

    def __hash__(self) -> int:
        return hash(self._hub)

    def __enter__(self) -> "World":
        return self

    def __exit__(self, *_exc) -> None:
        if self._base is not None:
            shutil.rmtree(self._base)
        return None


def _bare_project(base, name: str, branch: str, mark: str) -> Path:
    """One git repository with a commit on ``branch``, ``vsdd init`` run over
    it for real — the recipe of :func:`make_hub` without the members."""
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)
    project = base / name
    project.mkdir()
    _git(project, "init", "-q", "-b", branch)
    for key, value in (("user.email", "factory@example.test"),
                       ("user.name", "Factory Test")):
        _git(project, "config", key, value)
    (project / "README.md").write_text(mark, encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", name)
    code, out, err = run_vsdd(project, "init")
    if code != 0:
        raise AssertionError(f"init of the {name} project failed: {err or out}")
    return project


def single(tmp_path=None) -> Path:
    """One plain, ready project — the not-a-hub side of the seam (M1)."""
    base = Path(tmp_path) if tmp_path is not None else Path(tempfile.mkdtemp(
        prefix="hub-state-single-"))
    return _bare_project(base, "single", "develop", "# single\n")


def hub(tmp_path=None) -> Path:
    """The hub of :func:`make_hub` — the at-a-hub side of the seam."""
    return make_hub(tmp_path or Path(tempfile.mkdtemp(prefix="hub-state-hub-")))


def make(tmp_path=None) -> World:
    """The whole world of the seam: the hub's root, carrying ``.single`` and
    ``.hub``/``.root`` beside it, both built for real. When ``tmp_path`` is
    not given the base is made for the caller and removed again when the
    world is left; a base the caller brought is never the world's to
    remove."""
    made = None if tmp_path is not None else Path(tempfile.mkdtemp(
        prefix="hub-state-make-"))
    base = Path(tmp_path) if tmp_path is not None else made
    hub_path = hub(base)
    single_path = _bare_project(base, "single", "develop", "# single\n")
    return World(hub_path, single_path, base=made)
