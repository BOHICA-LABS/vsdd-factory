"""P11/P23 cross test (plan widen/wave-2/gate-plan.md 4): the readiness
``ci`` lack reads ``vsdd.delivery.checks.ci_required`` when delivery-pr is
on the stack — exercising the real rule over a delivered ``ci`` chore, not
a stand-in — and ``delivery.ci = "none"`` alone when it is not
(WR-gate-plan-19)."""

import subprocess
from pathlib import Path

from tests.unit import gate_plan_project as gp
from vsdd.gates import planlib as PL


def _delivery_pr_on_stack() -> bool:
    """P11's name on the stack — the module predates the promise; the
    function is what delivery-pr adds."""
    try:
        from vsdd.delivery.checks import ci_required  # noqa: F401
        return True
    except ImportError:
        return False


def _add_remote(root) -> None:
    subprocess.run(["git", "remote", "add", "origin", "https://x.test/r.git"],
                   cwd=str(root), check=True, capture_output=True)


def test_ci_lack_follows_the_promise(tmp_path):
    """P11: with a remote and ``ci_required`` false the lack is named; with
    a ci chore delivered it is not. With delivery-pr on the stack the real
    rule reads a delivered chore of the cycle."""
    from tests.unit._repo import set_keys
    from vsdd.config import load

    root = gp.project(tmp_path)
    _add_remote(root)
    set_keys(root, "delivery", mode="local", ci="none")
    config = load(Path(root) / ".factory" / "factory.toml")
    with gp.ci_required(False):
        lacks = PL.lacks(root, config)
        assert "ci" in lacks, lacks
    with gp.ci_required(True):
        lacks = PL.lacks(root, config)
        assert "ci" not in lacks, lacks
    if _delivery_pr_on_stack():
        from vsdd.delivery.checks import ci_required as real_ci_required
        from vsdd.state.locks import run_begin

        # the ci chore of the cycle, admitted through a real run of it: the
        # real rule answers False before the delivery and True after
        # (WR-gate-plan-19; the break admits through a run that is none)
        gp.write_story(root, "S-0.01", gp.story_md(
            "S-0.01", kind="chore", cycle="c-1").replace(
            "kind: chore", "kind: chore\nimpl_method: ci"))
        assert real_ci_required(root, config) is False
        record = run_begin(root, scope="plan", workflow="plan", subject="",
                           session=gp.SESSION, cycle="c-1")
        begun_run = record["run"]
        run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
        gp.admit_story(root, run, "S-0.01", delivered=True, cycle="c-1")
        assert real_ci_required(root, config) is True


def test_no_provider_degrades_to_none_alone(tmp_path, monkeypatch):
    """5.1: no ``ci_required`` on the stack — the ci lack answers by
    ``delivery.ci = "none"`` alone (and a remote, per D9). The attribute is
    stripped here by hand, so the ImportError branch of ``_ci_required`` is
    proved on any tree, with delivery-pr stacked or not
    (widen-gate-plan-r3-C1-1)."""
    import vsdd.delivery.checks
    from tests.unit._repo import set_keys
    from vsdd.config import load

    monkeypatch.delattr(vsdd.delivery.checks, "ci_required", raising=False)
    root = gp.project(tmp_path)
    _add_remote(root)
    set_keys(root, "delivery", mode="local", ci="none")
    config = load(Path(root) / ".factory" / "factory.toml")
    assert PL._ci_required(root, config) is False
    set_keys(root, "delivery", ci="required")
    config = load(Path(root) / ".factory" / "factory.toml")
    assert PL._ci_required(root, config) is True


# ------------------------------------------------------------- the stand-ins ---
# widen-gate-plan-r3-C1-1, part 4: a stand-in puts back what was there.


def test_stand_in_leaves_the_shipped_module_its_place():
    """Entering and leaving ``gp.ci_required`` restores the module the tree
    ships: the ``sys.modules`` entry and the parent's attribute are the one
    object imported before the stand-in, never a second import."""
    import sys

    import vsdd.delivery
    import vsdd.delivery.checks as shipped

    assert sys.modules["vsdd.delivery.checks"] is shipped
    with gp.ci_required(True):
        pass
    assert sys.modules.get("vsdd.delivery.checks") is shipped
    assert vsdd.delivery.checks is shipped


def test_stand_in_restores_a_prior_stand_in(monkeypatch):
    """On any tree: a module installed under ``vsdd.delivery.checks`` before
    the stand-in — the shape a stack without delivery holds — is restored
    after it, on ``sys.modules`` and the parent alike. The break is the pop
    teardown, which assumes the name was absent."""
    import sys
    import types

    import vsdd.delivery

    earlier = types.ModuleType("vsdd.delivery.checks")
    earlier.ci_required = lambda root, config: True
    monkeypatch.setitem(sys.modules, "vsdd.delivery.checks", earlier)
    monkeypatch.setattr(vsdd.delivery, "checks", earlier, raising=False)
    with gp.ci_required(False):
        pass
    assert sys.modules.get("vsdd.delivery.checks") is earlier
    assert vsdd.delivery.checks is earlier
