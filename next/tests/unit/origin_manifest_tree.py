"""The ``next/``-shaped tree the origin-manifest tests build in (plan
origin-manifest.md 2).

The existing builders (:mod:`tests.unit._repo` and its kin) make factory
projects; the manifest's build product needs a miniature ``next/`` instead:
``<next>/plugins/vsdd-factory`` with a ``workflows/`` directory of script
bytes, the ``py/vsdd/hooks`` directory the manifest lands in, and the
``.gitattributes`` line of packaging/workflow-manifest.md. Every test writes
its own scripts; no fixture file is read.

:func:`git` runs with the environment the plan's section 7 states
(``GIT_CONFIG_GLOBAL``/``GIT_CONFIG_NOSYSTEM``/``LC_ALL``); :func:`repo`
makes the tree a repository so ``git check-attr`` is answered at all.
"""

from __future__ import annotations

import itertools
import os
import subprocess
from pathlib import Path

from vsdd.hooks import workflow_manifest as wm

#: The attributes file the build's tree carries, exactly as the unit ships it.
GITATTRIBUTES = "plugins/vsdd-factory/workflows/*.js -text\n"

#: git's own environment for the plan's section 7: no user or system
#: configuration leaks in, and git's messages are in English.
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "LC_ALL": "C",
}

DEFAULT_SCRIPTS = {
    "story": b"export const meta = {\n  name: 'story',\n}\nconst RUN = 1\n",
}


def make_tree(tmp, scripts: dict[str, bytes] | None = None) -> tuple[Path, Path]:
    """A ``next/``-shaped tree under ``tmp``: returns ``(next_root, plugin)``."""
    root = Path(tmp) / "next"
    plugin = root / "plugins" / "vsdd-factory"
    (plugin / "py" / "vsdd" / "hooks").mkdir(parents=True, exist_ok=True)
    (plugin / "workflows").mkdir(parents=True, exist_ok=True)
    for name, data in (scripts if scripts is not None else DEFAULT_SCRIPTS).items():
        (plugin / "workflows" / f"{name}.js").write_bytes(data)
    (root / ".gitattributes").write_text(GITATTRIBUTES, encoding="utf-8")
    return root, plugin


def unshipped_name(plugin) -> str:
    """A workflow-script name ``plugin`` does not ship.

    The names ``not-shipped-0``, ``not-shipped-1``, ... are counted up
    until one is absent from :func:`wm.script_files` of the plugin. A test
    that works on a copy of the real tree reads from the copy both the
    scripts it has and one it has not: no name is chosen in advance
    (widen-origin-manifest-r4-C1-1).
    """
    taken = set(wm.script_files(plugin))
    return next(name for name in (f"not-shipped-{n}" for n in itertools.count())
                if name not in taken)


def git(root, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    """One git command on ``root`` in the section-7 environment."""
    env = dict(os.environ)
    env.update(GIT_ENV)
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, input="", env=env)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done


def repo(tmp, *, autocrlf=False, scripts: dict[str, bytes] | None = None,
         attributes: bool = True, nested: bool = False) -> tuple[Path, Path]:
    """:func:`make_tree` committed as a repository.

    ``autocrlf`` sets ``core.autocrlf`` before the commit; ``attributes``
    keeps the ``.gitattributes`` line out of the commit when false, so a
    clone made before the line exists can be staged (4.4 c).

    ``nested`` puts the repository's top level one level above ``next/``:
    the layout of this repository until cutover, where the index speaks of
    ``next/plugins/...`` while the pathspecs are spoken from ``next/``
    (WR-origin-manifest-C2-1). The returned root is ``next/`` either way.
    """
    root, plugin = make_tree(tmp, scripts)
    if not attributes:
        (root / ".gitattributes").unlink()
    top = root.parent if nested else root
    git(top, "init", "-q", "-b", "main")
    if autocrlf is not False:
        git(top, "config", "core.autocrlf", "true" if autocrlf else "false")
    git(top, "config", "user.email", "factory@example.test")
    git(top, "config", "user.name", "Factory Test")
    git(top, "add", "-A")
    git(top, "commit", "-qm", "tree")
    return root, plugin
