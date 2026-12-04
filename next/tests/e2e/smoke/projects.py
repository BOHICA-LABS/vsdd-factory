"""The smoke tier's project recipes (plan widen/wave-4/e2e-smoke.md 3.2).

Three shapes, each built through ``e2e-story``'s own makers -- never a copy
of the sample (finding SL1-29; ``pj::no_copy``):

- ``bare``    ``make_sample_repo.sh -n``: the uninitialised project;
- ``ready``   the ``story-ready`` loader form, the driver's own;
- ``holdout`` the same, with the hidden holdout fragment laid over by the
  loader's ``extra`` (RE 3.1, item 6) -- never a second copy of the
  fixture (finding E1-1 part 4).

``build`` raises the loader's ``LoadRefused`` (an unknown recipe too) or
``LoadFailed``; it creates nothing for a refused recipe.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.e2e.fixtures import load as _load
from tests.e2e.fixtures.load import LoadFailed, LoadRefused  # noqa: F401 (re-exported)

E2E = Path(__file__).resolve().parent.parent
MAKE_SAMPLE_REPO = E2E / "make_sample_repo.sh"
PLUGIN_SOURCE = E2E.parents[1] / "plugins" / "vsdd-factory"

#: The recipes, in the order the spec names them (packaging/sample-project.md
#: as amended: bare, ready and holdout; the other four shapes come with the
#: proofs' drivers).
RECIPES = ("bare", "ready", "holdout")


def build(recipe: str, directory: str | Path) -> dict | None:
    """Build ``recipe`` in ``directory`` and return the loader's summary
    (``None`` for ``bare``, which the script makes)."""
    directory = Path(directory)
    if recipe == "bare":
        return _bare(directory)
    if recipe == "ready":
        return _load.load("story-ready", directory, local=True)
    if recipe == "holdout":
        return _load.load(
            "story-ready", directory, local=True, extra=(_load.FIXTURES / "holdout",)
        )
    raise LoadRefused(
        f"unknown recipe {recipe!r}: the smoke tier builds "
        f"{', '.join(RECIPES)}"
    )


def _bare(directory: Path) -> None:
    if not MAKE_SAMPLE_REPO.is_file():
        raise LoadFailed("make_sample_repo", f"the script is missing: {MAKE_SAMPLE_REPO}")
    directory.parent.mkdir(parents=True, exist_ok=True)
    import os

    done = subprocess.run(
        ["sh", str(MAKE_SAMPLE_REPO), "-n", str(directory)],
        capture_output=True,
        text=True,
        timeout=300,
        # A recipe is built before any runner hides uv (D5): the caller's
        # own PATH, HOME in the environment that started this command.
        env={"PATH": os.environ.get("PATH", "") or os.defpath,
             "HOME": str(Path.home()), "LC_ALL": "C"},
    )
    if done.returncode != 0:
        raise LoadFailed(
            "make_sample_repo", done.stderr.strip() or f"exit {done.returncode}"
        )


def validate(project: Path, plugin: Path | None = None) -> tuple[int, str]:
    """The project held to the shipped plugin: ``vsdd validate`` through a
    ``bin/vsdd``, as the driver validates a run's own copy. Returns
    ``(exit code, the error's first line)``."""
    bin_vsdd = Path(plugin or PLUGIN_SOURCE) / "bin" / "vsdd"
    if not bin_vsdd.is_file():
        return 2, f"no bin/vsdd in the plugin ({bin_vsdd})"
    import os

    done = subprocess.run(
        ["sh", str(bin_vsdd), "-C", str(project), "validate", "--json"],
        capture_output=True,
        text=True,
        timeout=300,
        env={**os.environ, "LC_ALL": "C"},
    )
    first = ""
    for line in (done.stderr or "").splitlines():
        if line.strip():
            first = line.strip()
            break
    return done.returncode, first
