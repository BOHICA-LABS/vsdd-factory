"""The project builder the wf-maintain tests start from (plan
widen/wave-4/wf-maintain.md 2).

On ``survey_build_project`` (which is on ``survey_plan_project``,
``story_ready``, ``state_fixtures`` and ``wave_project``) and on
``sweep_project`` (the sample whose path carries a space and ``é``). Real
stores throughout; the artefacts the sweeps are due against are written
and committed by ``state_fixtures.spec_file``; no record JSON by hand.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import survey_build_project as sbp
from tests.unit.survey_build_project import (  # noqa: F401
    CYCLE, SESSION, STORY, await_merge, caller_key, deliver, head_of,
    vsdd as _sbp_vsdd,
)

NEXT = Path(__file__).resolve().parents[2]

NAME = "léAtion projet maintain"


def artifact(root, rel: str, kind: str, ident: str, title: str = "",
             status: str = "", **fields) -> Path:
    """One catalogue entry, written and committed: the flat frontmatter the
    kinds' own files carry (inline lists, lower-case booleans — a nested
    line is ``frontmatter_invalid``), then a body. The kind itself is the
    path's; the registry globs it."""
    lines = ["---", f"id: {ident}", f"title: {title or ident}"]
    if status:
        lines.append(f"status: {status}")
    for key, value in fields.items():
        if isinstance(value, list):
            lines.append(f"{key}: [{', '.join(str(one) for one in value)}]")
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        else:
            lines.append(f"{key}: {value}")
    lines.extend(["---", "", "The body of the artefact.", ""])
    return sbp_import().spec_file(root, rel, "\n".join(lines))


def sbp_import():
    from tests.unit import state_fixtures

    return state_fixtures


_MADE = 0


def make(tmp_path, *, product_cycle: bool = True, ui: bool = True,
         docs: bool = True, sources: bool = True, sweeps: list | None = None,
         scenarios: str = "one-active") -> Path:
    """The maintain project: a story-ready project; with no product cycle,
    the standing cycle is the run's. Everything that makes a sweep due is
    written when its flag holds: the UI product, the docs paths, the
    discover sources, the scenario set (``none``, ``one-retired``,
    ``one-active``, ``many``). One call makes one fresh project; a test
    that wants several passes a fresh directory each time, as ``make``
    lays the counter down itself."""
    global _MADE
    _MADE += 1
    root = sbp.make(Path(tmp_path) / f"{NAME} {_MADE}")
    if not product_cycle:
        import shutil

        shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    if docs:
        from tests.unit import state_fixtures

        state_fixtures.spec_file(root, "docs/INDEX.md", "# The docs\n")
        from tests.unit._repo import set_keys

        set_keys(root, "paths", docs=["docs"], source=["src"])
    if ui:
        from tests.unit._repo import set_keys

        set_keys(root, "project", ui=True)
    if sources:
        from tests.unit._repo import set_keys

        rows = [{"name": "support", "command": "printf 'feedback\\n'"}]
        set_keys(root, "discover", source=rows)
    if sweeps:
        from tests.unit._repo import set_keys

        set_keys(root, "maintain", sweeps=list(sweeps))
    populate(root, scenarios=scenarios)
    return root


def populate(root, *, scenarios: str = "one-active") -> None:
    """The catalogue entries the due table reads, one file each."""
    artifact(root, ".factory/specs/architecture/conventions.md",
             "project-conventions", "PC-1", title="The conventions")
    if scenarios != "none":
        if scenarios in ("one-active", "many"):
            artifact(root, ".factory/holdout/HS-001.md", "holdout-scenario",
                     "HS-001", status="active", contracts=["BC-1.01.001"],
                     must_pass=True)
        if scenarios == "one-retired":
            artifact(root, ".factory/holdout/HS-002.md", "holdout-scenario",
                     "HS-002", status="retired", contracts=["BC-1.01.001"])
        if scenarios == "many":
            for n in range(2, 14):
                artifact(root, f".factory/holdout/HS-{n:03d}.md",
                         "holdout-scenario", f"HS-{n:03d}", status="active",
                         contracts=["BC-1.01.001"])
    artifact(root, ".factory/specs/ux/overview.md", "ux-overview", "UX-MAIN",
             title="The UX overview")
    artifact(root, ".factory/specs/ux/screens/SCR-001.md", "screen", "SCR-001",
             title="The screen")
    artifact(root, ".factory/specs/ux/design-system/tokens.md", "design-system",
             "DS-1", title="The design system")
    artifact(root, ".factory/specs/product/domain/assumptions.md",
             "domain-spec", "DOM-1", title="Assumptions and risks")
    artifact(root, ".factory/specs/product/brief.md", "brief", "BRIEF-1",
             title="The brief")


def _parsed(answer):
    code, out, err = answer
    return code, (json.loads(out) if out else {}), err


def maintenance_cycle(root, cycle: str = "maint-1") -> str:
    """One open maintenance cycle, written by the real store: the frame's
    cycle, whose runs take the lock."""
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    queued = request_new(root, title="the maintenance request",
                         body="A change request\n")
    cycle_open(root, kind="maintenance", title="the maintenance",
               request=queued.get("id", "CR-001"), id=cycle)
    return cycle


def survey(root, *extra, key=None):
    """One ``vsdd survey maintain`` in this process, answered
    ``(code, object, stderr)``."""
    return _parsed(_sbp_vsdd(root, "survey", "maintain", *extra, "--json",
                             key=key or caller_key(root)))


def checkpoint(root, run_id, *extra, key=None):
    return _parsed(_sbp_vsdd(root, "checkpoint", "maintain", "--run", run_id,
                             *extra, "--json", key=key or caller_key(root)))


def decide(root, ident, choice, *extra, key=None):
    """One ``vsdd decide`` as the remedy's row types it: a person's call —
    no caller marker, the tool refuses an agent's decide — answered
    ``(code, object, stderr)``."""
    from tests.unit.story_ready import run_vsdd

    if key:
        return _parsed(_sbp_vsdd(root, "decide", ident, choice, *extra,
                                 "--json", key=key))
    return _parsed(run_vsdd(root, "decide", ident, choice, *extra, "--json",
                            environ={"HOME": str(Path(root).parent)}))
