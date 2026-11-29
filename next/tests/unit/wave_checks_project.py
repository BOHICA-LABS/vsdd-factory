"""The wave-checks sample (plan wave-checks.md 2, "Test support"): the
project the ``test_wave_checks_*`` files run on.

Built on gate-wave's ``wave_project`` (``make``, ``deliver``,
``job_context``), so every store, worktree and artifact is real and no
record JSON is written by hand. The one stand-in this file holds is none:
the check table runs against real git, a real integration worktree and a
real ``JobContext``; the fake mutation tool is ``cp <a report the test
wrote> {report}``. No fixture file.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.unit import wave_project
from tests.unit.gate_project import STORY

MAP_REL = ".factory/specs/architecture/modules.toml"


def write_modules(root, rows) -> Path:
    """Write the module map from ``rows`` of ``{name, paths, criticality}``
    — the registry's path, ``[[module]]`` tables, nothing else."""
    path = Path(root) / MAP_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for row in rows:
        paths = ", ".join(f'"{one}"' for one in row["paths"])
        lines.append("[[module]]")
        lines.append(f'name = "{row["name"]}"')
        lines.append(f"paths = [{paths}]")
        lines.append(f'criticality = "{row["criticality"]}"')
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_report(root, payload, *, key: str = "wave0000checks00") -> Path:
    """A mutation report the fake tool copies to ``{report}``: written where
    the command can read it, outside the trees it rewrites."""
    path = Path(root) / ".factory" / "local" / "tmp" / "report-source.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    import json

    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def edit_story(ns, story: str, **fields) -> None:
    """Add flat frontmatter keys to a story's file (``ui``, ``impl_method``,
    ``kind``), before the delivered units are built. A key the frontmatter
    already holds is replaced, never written twice."""
    path = next((ns.root / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text(encoding="utf-8")
    head, sep, rest = text.partition("---\n")
    block, sep2, body = rest.partition("---\n")
    lines = block.splitlines()
    for key, value in fields.items():
        line = f"{key}: {value}"
        placed = False
        for index, one in enumerate(lines):
            if one.startswith(f"{key}:"):
                lines[index] = line
                placed = True
                break
        if not placed:
            lines.append(line)
    path.write_text(head + sep + "\n".join(lines) + "\n" + sep2 + body,
                    encoding="utf-8")


def project(tmp_path, *, commands=None, modules=None, changes=None, stories=(),
            story_fields=None, name="proj"):
    """The sample: a wave whose ``stories`` are admitted, ``changes``
    delivered as their files, ``story_fields`` added to the first member's
    frontmatter, the module map written, ``[commands]`` set; answers ``ns``
    with ``ns.scope``, a real ``treejob.Scope`` on the integration tree at
    the delivered head and the wave's base, its ``stories`` the delivered
    units."""
    ns = wave_project.make(tmp_path, list(stories) or [STORY], name=name)
    members = list(stories) or [STORY]
    base = _head(ns.root)
    for story in members:
        files = dict((changes or {}).get(story, {}))
        wave_project.deliver(ns, story, files)
    if story_fields and members:
        edit_story(ns, members[0], **story_fields)
    if commands:
        wave_project.set_keys(ns.root, "commands", **commands)
    if modules is not None:
        write_modules(ns.root, modules)
    from vsdd.config import load
    from vsdd.gates import treejob
    from vsdd.state import worktrees
    from vsdd.state.story_unit import build as story_build

    head = _head(ns.root)
    worktrees.set_integration(ns.root, head)
    ns.scope = treejob.Scope(
        root=ns.root,
        gate="wave",
        subject=ns.wave,
        cycle=ns.cycle,
        base=base,
        head=head,
        tree=worktrees.integration_path(ns.root),
        config=load(Path(ns.root) / ".factory" / "factory.toml"),
        stories=[story_build(ns.root, ns.cycle, story) for story in members],
        key="wave0000checks00",
    )
    return ns


def run(ns, rows=None, *, only: str = ""):
    """``TJ.run_checks`` over ``TJ.load(rows)`` with a real ``JobContext``:
    the table's answer on the sample's project."""
    from vsdd.gates import treejob
    from vsdd.gates import checks as check_rows

    checks = treejob.load(rows if rows is not None else check_rows.ROWS)
    ctx = wave_project.job_context(ns.root, key=ns.scope.key)
    return treejob.run_checks(ctx, ns.scope, checks, only=only)


def _head(root) -> str:
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()
