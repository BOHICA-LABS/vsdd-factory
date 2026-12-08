"""ORCH-1345, the measurement's pins: at a hub a planned ``[paths].tests``
that claims every file the planned source glob matches, and the applied
answer.

A reading first, no product line (the orchestrating session's word V5 of
18:07 on 2026-12-07): what is pinned here is AS MEASURED on the base
67243256 on 2026-12-07, not as ruled right. Three answers, each measured
through the plan and the application of a real project:

- At a hub whose loaded tests class stands (init's detection wrote
  ``tests/**``), the toolchain file's planned ``tests = ["api/**"]`` is
  NEVER PLANNED: ``_unset_lines`` leaves a set class alone (D9), so the
  hold-back reads a planned table whose tests class is the loaded one and
  the source line is applied (the play's world hub-planned-tests-claims:
  plan pending, the apply writes ``source = ["api/**"]``).
- Its single-project twin — a loaded tests class that claims the tree the
  planned source glob names — holds the line back (the play's world
  claimed-above-only: current, waited).
- At a hub whose loaded tests class is UNSET, the planned tests row is
  genuinely pending and the hold-back honors it: the hub holds the source
  line back like a single project. The hold-back misses no class of higher
  precedence at the hub; the planner leaves the planned line out, not the
  member's view.

Every assertion here repeats a measured answer word for word; if a later
round changes D9's reading, these pins are re-measured with it.
"""

from __future__ import annotations

import tomllib

from . import survey_plan_project as spp
from ._repo import make_project, set_keys
from .test_fix_toolchain_source_catch_all import (
    WHOLE,
    _source,
    _write_toolchain,
)


def _hub_with_member(tmp_path, *, tests):
    """A hub of one member (api) beside web, no paths of the member's own,
    the loaded ``[paths]`` the catch-all for source and ``tests`` as given
    (``None`` leaves init's detection standing; a list sets the class)."""
    root = make_project(tmp_path)
    set_keys(root, "project", layout="hub")
    factory = root / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text(encoding="utf-8")
        + '[[repo]]\nname = "api"\npath = "api"\nurl = "u"\n',
        encoding="utf-8",
    )
    (root / "api" / "deep").mkdir(parents=True)
    (root / "api" / "deep" / "x.py").write_text("X = 1\n", encoding="utf-8")
    (root / "web").mkdir()
    (root / "web" / "w.py").write_text("X = 1\n", encoding="utf-8")
    if tests is None:
        set_keys(root, "paths", source=["**"])
    else:
        set_keys(root, "paths", source=["**"], tests=list(tests))
    return root


def test_at_the_hub_a_set_tests_class_leaves_the_planned_line_applied(
        tmp_path):
    """ORCH-1345, the rider's world (hub-planned-tests-claims) AS MEASURED:
    a hub of two members with no paths of their own, a toolchain file with
    ``tests = ["api/**"]`` and ``source = ["api/**"]``, the loaded tests
    class standing (init's ``tests/**``): the plan reads pending and the
    application writes ``source = ["api/**"]`` — the planned tests line is
    not planned at all (D9 leaves a set class alone), so the hold-back sees
    no tests class claiming api/**. AS MEASURED, not as ruled right."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = _hub_with_member(tmp_path, tests=None)
    _write_toolchain(
        root, '[paths]\ntests = ["api/**"]\nsource = ["api/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert not plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["api/**"], _source(root)
    # the loaded tests class stands: the planned tests line was never applied
    answer = tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    assert (answer.get("paths") or {}).get("tests") == ["tests/**"], answer


def test_the_single_project_twin_holds_the_line_back(tmp_path):
    """ORCH-1345, the single-project twin (the play's world
    claimed-above-only) AS MEASURED: a loaded tests class that claims the
    tree the planned source glob names holds the line back — the plan waits
    and the catch-all stands."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = make_project(tmp_path / "twin")
    set_keys(root, "paths", source=["**"], tests=["lib/**"])
    (root / "lib").mkdir()
    (root / "lib" / "core.py").write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(
        root, '[paths]\ntests = ["lib/**"]\nsource = ["lib/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "current", plan
    assert plan.get("waited"), plan
    toolchain_apply(root)
    assert _source(root) == ["**"], "the catch-all must stand"


def test_the_hub_holds_the_line_back_while_the_planned_tests_row_is_pending(
        tmp_path):
    """ORCH-1345, the hub with the planned tests row genuinely pending AS
    MEASURED: the loaded tests class unset, the toolchain file planning
    ``tests = ["api/**"]`` and ``source = ["api/**"]`` — the hub holds the
    source line back (plan waits, the catch-all stands) exactly as a single
    project does: the member's view of the planned table carries the
    planned top-level tests class, and the hold-back misses no class of
    higher precedence at the hub. AS MEASURED on the base 67243256, not as
    ruled right."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = _hub_with_member(tmp_path / "hub-unset", tests=[])
    _write_toolchain(
        root, '[paths]\ntests = ["api/**"]\nsource = ["api/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["**"], "the catch-all must stand"
    # the planned tests line IS applied: it was genuinely pending
    answer = tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    assert (answer.get("paths") or {}).get("tests") == ["api/**"], answer


def test_at_a_hub_whose_members_are_repositories_the_planned_line_applies(
        tmp_path):
    """ORCH-1444, the ruling of 2026-12-07 (V3): at a hub WHOSE MEMBERS ARE
    REPOSITORIES OF THEIR OWN — the recipe's shape, each member a clone
    with a `.git` of its own under the hub — the planned top-level source
    line was held back for ever on the base (the walk pruned every folder
    that holds a `.git`, so no member's file was ever of the planned
    class, and the status's fix line named a file that could never arise).
    The walk now reads a member that is a repository of its own and judges
    the member's files as the read walls judge a member's file
    (`vsdd.project.path_class`, the walls' one reader: the member's view of
    the configuration governs, the path read from the member's own
    worktree root): the plan reads pending with no waited line and the
    application writes the planned line. The walls agree before and after —
    the member's tracked file is of the class `source` through the
    member's own `[paths]` — so no file of the project falls in no class
    through the narrowing (measured on the base 73f77970 on 2026-12-08:
    plan pending with the waited sentence, the application leaving the
    catch-all standing, and the status's readiness_source_waits printed
    with the fix line)."""
    from tests.unit import hub_project
    from vsdd.project import path_class
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = hub_project.make_hub(
        tmp_path / "recipe-hub",
        members=(("api", "repos/api"), ("web", "repos/web")))
    api, web = root / "repos" / "api", root / "repos" / "web"
    assert (api / ".git").exists() and (web / ".git").exists()
    (api / "tally").mkdir()
    (api / "tally" / "summary.py").write_text("VALUE = 1\n", encoding="utf-8")
    (web / "report").mkdir()
    (web / "report" / "render.py").write_text("VALUE = 2\n", encoding="utf-8")
    hub_project._git(api, "add", "-A")
    hub_project._git(api, "commit", "-qm", "tally")
    hub_project._git(web, "add", "-A")
    hub_project._git(web, "commit", "-qm", "report")

    _write_toolchain(
        root,
        WHOLE + 'source = ["repos/api/tally/**", "repos/web/report/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert not plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == ["repos/api/tally/**", "repos/web/report/**"], \
        _source(root)
    # the walls agree before and after: the member's tracked file stays of
    # the class through the member's own [paths] — no file of the project
    # falls in no class through the narrowing
    assert path_class(str(api / "tally" / "summary.py"),
                      root=root) == "source"
