"""The cross tests of the promises survey-build provides to gate-release
and gate-sweep (wave-3/ORDER.md 6.1, promises 2 and 3; RG3 Q2, Q3, Q6).

They first run when both units are on one tree. ``gate-release`` and
``gate-sweep`` are cut beside this unit, so on this tree the tests skip,
naming the unit and the promise; when the modules are present the tests
exercise the real functions against this unit's.
"""

from __future__ import annotations

import pytest


def _provider():
    try:
        import vsdd.gates.gate_release  # noqa: F401

        return
    except ImportError:
        pytest.skip(
            "gate-release is not on the tree yet: the promises are RS P2's "
            "worktrees.target_of and surveys.verify.required_checks "
            "(wave-3/ORDER.md 6.1, promises 2 and 3)"
        )


def test_target_of_and_required_checks(tmp_path):
    """Q2 and Q3: the hotfix branch made at the tag when absent, the
    integration head otherwise; the required checks name the route's steps
    and the gate's requirements."""
    _provider()
    from tests.unit import survey_build_project as sbp
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    config = load(root / ".factory" / "factory.toml")
    branch, head = worktrees.target_of(root, config, cycle_read(root, hotfix))
    assert branch == f"hotfix/{sbp.VERSION}"
    tag_commit = sbp.head_of(root)
    assert head == tag_commit  # the branch is at the tag's commit
    # made again, the same answer, the branch not moved
    branch2, head2 = worktrees.target_of(root, config, cycle_read(root, hotfix))
    assert (branch2, head2) == (branch, head)
    # a standard cycle: target_head's answer
    target = worktrees.target_of(root, config, cycle_read(root, "c-none") or {})
    assert target[1] == worktrees.target_head(root, config)[1]

    from vsdd.state.surveys.verify import required_checks

    standard = required_checks("standard", "product", False)
    assert set(("adversarial", "security", "scenarios", "ui-review")) <= set(
        standard.checks)  # the route's steps stand in every case (D4)
    trivial = required_checks("trivial", "product", False)
    assert not set(trivial.checks) & {"adversarial", "security", "scenarios",
                                      "ui-review"}  # trivial launches none
    first = required_checks("standard", "product", True)
    assert first.checks == standard.checks  # a first release walks standard
    maintenance = required_checks("standard", "maintenance", False)
    assert maintenance.checks == standard.checks


def test_verify_checkpoint_consumes_the_real_standing(tmp_path, monkeypatch):
    """RS P2's consumer side (WR-survey-build-23): the verify checkpoint
    consults the real ``GR.standing`` — the close is the verdict's, the
    closure carries ``proven`` where the standing stands, and the packet's
    review lines name what does not."""
    _provider()
    import json

    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.survey_plan_project import caller_key

    story, cycle, wave = (story_progress.STORY, story_progress.CYCLE, "w1")
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {wave: [story]})
    sbp.admit(root, cycle, story)
    sbp.wave_closed(root, wave)
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.cycles import closure_read

    head = sbp.head_of(root)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": cycle, "sha": head, "base": "",
        "route": "standard", "required": (), "checks": {}, "out_of_date": [],
        "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    real_verdict = verdicts_mod.verdict
    monkeypatch.setattr(verdicts_mod, "verdict",
                        lambda project, subject, workflow="story", waivers_from="", cycle="": {
                            "perimeter": "release", "subject": subject,
                            "head": sbp.head_of(project), "passes": 1,
                            "rounds_used": 1, "outcome": "converged",
                            "reason": "clean", "blocking": [], "advisory": [],
                            "deferred": [], "dismissed": [],
                            "coverage_missing": [],
                        } if workflow == "verify" else real_verdict(
                            project, subject, workflow=workflow,
                            waivers_from=waivers_from),
                        raising=False)
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json",
                              key=caller_key(root))
    assert code == 0, err
    data = json.loads(out)
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run",
                              data["run_id"], "--json", key=caller_key(root))
    assert code == 0, err
    from vsdd.state.catalogue import entries
    from vsdd.state.decisions import decision_read, proven_properties

    record = decision_read(root, f"release@{cycle}")
    assert record is not None and record["status"] == "open", out
    closure = closure_read(root, cycle, "verify", "") or {}
    from vsdd.state.cycles import cycle_dir

    packet = (cycle_dir(root, cycle) / "decisions" / "release.md").read_text(
        encoding="utf-8")
    # the standing stands: the closure carries the standing's proven,
    # filtered by the property registry — an id no record holds is named in
    # the packet, not proven (WR-survey-build-23)
    known = (proven_properties(root)
             | {entry.id for entry in entries(root, "verification-property")})
    assert closure.get("proven") == [p for p in ["prop-1"] if p in known], closure
    assert "prop-1 is no verification property on record" in packet, packet

    # state two: the standing does not stand — ``proven`` is absent and the
    # packet's review lines name each failing check
    root2 = sbp.make(tmp_path / "not-standing")
    sbp.plan_waves(root2, {wave: [story]})
    sbp.admit(root2, cycle, story)
    sbp.wave_closed(root2, wave)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": False, "error": "the suite gate does not stand", "cycle": cycle,
        "sha": sbp.head_of(root2), "base": "", "route": "standard",
        "required": (), "checks": {"suite": "failed", "traceability": "failed"},
        "out_of_date": [], "complete": False, "proven": [], "flaky": [],
    })
    code, out, err = sbp.vsdd(root2, "survey", "verify", "--json",
                              key=caller_key(root2))
    assert code == 0, err
    data = json.loads(out)
    code, out, err = sbp.vsdd(root2, "checkpoint", "verify", "--run",
                              data["run_id"], "--json", key=caller_key(root2))
    assert code == 0, err
    record2 = decision_read(root2, f"release@{cycle}")
    assert record2 is not None and record2["status"] == "open", out
    closure2 = closure_read(root2, cycle, "verify", "") or {}
    assert "proven" not in closure2, closure2  # nothing is proven
    packet2 = (cycle_dir(root2, cycle) / "decisions" / "release.md").read_text(
        encoding="utf-8")
    assert "the suite check is failed" in packet2, packet2
    assert "the traceability check is failed" in packet2, packet2
