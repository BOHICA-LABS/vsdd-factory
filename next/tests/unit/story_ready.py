"""Builds a story-ready project: the sample every survey and checkpoint test
starts from (plan survey.md section 7; step-4 ORDER.md section 5, R1).

Everything is written through the real init (``_repo.make_project``), the
stores and the loader — never hand-written record JSON. Init leaves
``[commands]`` empty, so the helper sets ``commands.test`` and
``commands.test_report``, sets ``delivery.mode = local`` (the slice runs
local; the pr test builds its own remote), and flushes, so a survey's
opening flush starts from ``clean``.

``product`` is a directory or a callable: its contents are copied into the
project, ``[paths]`` is set, and the product is committed on the integration
branch — before the story is admitted, so the sample product is in the
story's base (R1). The record-writing steps are the ``story-ready`` loader's
``make_ready`` (E1; decision D1): one recipe, called here with ``flush=False``
and one flush of this builder's own.
"""

from __future__ import annotations

import io
import shutil
import subprocess
import tomllib
from pathlib import Path

from vsdd.cli import dispatch

from ._repo import make_project as _make_project
from ._repo import set_keys

SESSION = "sess-1234-5678"


def make_project(tmp_path, *, product=None, story: str = "S-9.01", cycle: str = "c-1") -> Path:
    """A project ready for ``vsdd survey story --subject <story>``."""
    root = _make_project(Path(tmp_path), remote=False)
    # -B (ORCH-174): the fixture's test command imports the project's product
    # in the project itself; a run that wrote bytecode there would let a
    # stale .pyc of equal source length stand for a later source, and two
    # sources of one length would not be seen apart by class.
    set_keys(root, "commands", test="python -B -m pytest -q", test_report="report.xml")
    set_keys(root, "delivery", mode="local")
    # The record-writing steps are the loader's one recipe (decision D1:
    # ``tests/e2e/fixtures/load.py`` owns them); this builder calls it and
    # keeps its own flush, so the story file lands before the state commit.
    from tests.e2e.fixtures.load import make_ready

    make_ready(
        root,
        cycle=cycle,
        title="Sample cycle",
        waves={"w1": [story]},
        session=SESSION,
        flush=False,
    )
    _story_file(root, story, cycle=cycle)
    if product is not None:
        _install_product(root, product)
    from vsdd.state.commits import flush

    result = flush(root, "story ready")
    if result["state"] not in ("committed", "clean"):
        raise AssertionError(f"story_ready flush did not settle: {result}")
    return root


def _story_file(root: Path, story: str, *, cycle: str) -> str:
    """A real story artifact the registry validates at flush. The registry
    derives the epic directory from the id: ``S-9.01`` lives in ``E-9``."""
    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = f".factory/stories/{epic}/{story}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Sample story",
                "status: draft",
                f"cycle: {cycle}",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The sample behaves as the contract says.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return rel


def _install_product(root: Path, product) -> None:
    """Copy a sample product in and commit it on the integration branch, so
    the story's base holds it (step-4 ORDER.md section 5, R1).

    The product's ``.factory`` and ``.git`` are never copied: the project
    keeps the configuration ``vsdd init`` gave it. When the product carries
    ``.factory/factory.toml``, its ``[paths]`` table is applied to the
    project — the table describes the layout the copy recreates — and
    nothing else is taken from that file, so ``delivery.mode`` and
    ``[state]`` stay the project's own. Without one, the source class is
    every copied top-level directory, never a file.
    """
    tops: list[str] = []
    if callable(product):
        product(root)
        tops = ["src"]
    else:
        source = Path(product)
        for child in sorted(source.iterdir()):
            if child.name in (".factory", ".git"):
                continue
            if child.is_dir():
                shutil.copytree(child, root / child.name, dirs_exist_ok=True)
                tops.append(child.name)
            else:
                shutil.copy2(child, root / child.name)
        product_config = source / ".factory" / "factory.toml"
        if product_config.is_file():
            paths = tomllib.loads(product_config.read_text(encoding="utf-8")).get("paths", {})
            set_keys(root, "paths", **paths)
        else:
            set_keys(root, "paths", source=[f"{name}/**" for name in tops])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "sample product")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


# ------------------------------------------------------------------ helpers ---


def write_caller(root, *, session_id: str = SESSION) -> str:
    """Write one caller marker; the hook runner does this for real. Returns
    the key to pass as ``VSDD_CALLER``. The verdict is the shipped one, via
    the suite's one marker writer (RS P5, Q1)."""
    from tests.unit.caller_markers import write

    return write(root, session_id=session_id)


def run_vsdd(root, *args: str, environ=None) -> tuple[int, str, str]:
    """One in-process run of ``vsdd`` through S1's dispatcher."""
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=environ if environ is not None else {"HOME": str(root)},
    )
    return code, out.getvalue(), err.getvalue()
