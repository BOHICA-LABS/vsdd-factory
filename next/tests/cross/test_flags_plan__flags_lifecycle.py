"""The cross test of flags-plan's F-FILL against this unit's settle (plan
widen/wave-5/ORDER.md 6.1; flags-lifecycle.md 4, seams): the real ``fill``
after ``flags=<source>`` and after ``decline``, the project built through
the promised builders ``flags_plan_project.proposal`` and ``.approve``, the
decline settled on the ``existing`` source its words belong to
(WR-flags-lifecycle-2). Skips until flags-plan is on the tree: the promise
is ``fill(root, *, now=None)`` in ``vsdd/flags/fill.py`` (FL 3.2) and
``flags_plan_project.{proposal, approve}``."""

from __future__ import annotations

import pytest

pytest.importorskip(
    "vsdd.flags.fill",
    reason="waits for flags-plan: F-FILL's fill is not on the tree")


def _worlds(tmp_path, *, source="named"):
    """The promised builders: the builder ``flags_plan_project`` itself is
    built on makes the project, ``.proposal`` writes the proposal naming
    ``source`` into it (its return is not a root), ``.approve`` settles the
    spec approval ``flags=<source>`` through this unit's helper. The
    proposal's rewrite re-binds the open spec decision's digest, whose
    walk the rewrite postdates."""
    from pathlib import Path

    from tests.unit import flags_plan_project as FP
    from vsdd.state import digests
    from vsdd.state.store import read_record, write_record

    root = FP.project(tmp_path)
    FP.proposal(root, source=source)
    path = Path(root) / ".factory/cycles/c-1/decisions/spec.json"
    record = read_record(path, "decision-record")
    digest, files = digests.spec_digest(root)
    record["digest"] = digest
    record["files"] = list(files)
    record["accepted"] = [_promised().ADR]
    write_record(path, record, cap=None, schema="decision-record")
    return root


def test_fill_after_named(tmp_path):
    """2 — the real ``fill`` after ``flags=named``, settled through the
    promised builders: the approved table's ``enabled`` true."""
    from vsdd.config import load
    from vsdd.flags.fill import fill

    root = _worlds(tmp_path, source="named")
    _promised().approve(root, flags="named")
    fill(root, now=None)
    config = load(root / ".factory" / "factory.toml")
    assert config.data["flags"].get("approved", {}).get("enabled") is True


def test_fill_after_decline(tmp_path):
    """2 — the real ``fill`` after ``flags=decline`` with its note, settled
    on the ``existing`` source: the only source a decline with words is
    taken on (WR-flags-lifecycle-2); ``enabled`` false."""
    from tests.unit.flags_lifecycle_project import settle
    from vsdd.config import load
    from vsdd.flags.fill import fill
    from vsdd.state import digests
    from vsdd.state.decisions import decision_open
    from vsdd.state.store import root_of

    root = _worlds(tmp_path, source="existing")
    # the planning-gate project's own spec decision is settled approved;
    # the decline is taken on one open decision of the same kind, opened
    # over the tree as it stands (the promise's open door)
    digest, files = digests.spec_digest(root_of(root))
    from tests.unit.state_fixtures import open_cycle

    open_cycle(root, "c-2")
    decision_open(root, cycle="c-2", kind="spec", packet="# Spec\n",
                  digest=digest, files=files, accepted=[_promised().ADR])
    settle(root, "spec", "approve", {"flags": "decline"},
           note="the team declines", now="2026-12-05T00:00:00Z")
    fill(root, now=None)
    config = load(root / ".factory" / "factory.toml")
    assert config.data["flags"].get("approved", {}).get("enabled") is False


def test_both_packets(tmp_path):
    """2 — both packets with the real module: the spec packet's counts from
    ``PC.choice``, the plan packet's departures from ``PC.departures``,
    and the packets' own counts of them."""
    from vsdd.flags.fill import fill
    from vsdd.flags.lifecycle import packet_plan, packet_spec

    root = _worlds(tmp_path, source="named")
    _promised().approve(root, flags="named")
    fill(root, now=None)
    # one flagged story of the cycle, planted the plan's own way: its
    # departure is the line the plan packet prints
    _FP = _promised()
    _FP.write_story(root, "S-1.09", _FP.flagged_story("S-1.09",
                                                      flag="checkout-v2"))

    spec = packet_spec(root, "c-1", {"_kind": "spec",
                                     "accepted": ["ADR-010"]})
    assert not any("wait for flags-plan" in line for line in spec)
    counts = [line for line in spec if "counts" in line]
    assert counts, spec

    plan = packet_plan(root, "c-1", {"_kind": "plan"})
    assert not any("wait for flags-plan" in line for line in plan)
    assert plan, "a departure the real module plans, a line a departure"


def _promised():
    """The promise's ``approve``: imported here so the skip above is the
    test's only word about the absent module."""
    import tests.unit.flags_plan_project as FP

    return FP


def test_record_default_is_text(tmp_path):
    """ORCH-360 — a record the tool writes carries its default as text
    (``default: "false"``: the registry's cell is ``str?``, a flag has four
    types and one cell): the write judge takes that text, and the plan
    checks over the project holding that very text answer no F-RECORD and
    no F-REQUIRE finding; the bare boolean beside it is refused at the
    write, in the judge's words."""
    from tests.unit import flags_plan_project as FP
    from tests.unit.state_fixtures import spec_file
    from vsdd.config import load
    from vsdd.flags import plan_checks as PC
    from vsdd.state import artifacts

    root = FP.on_project(tmp_path)
    FP.write_story(root, "S-1.01", FP.flagged_story(
        "S-1.01", criticality="critical", security="true",
                                    flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    rel = ".factory/stories/flags/wizard.md"
    judged_text = (
        "---\n"
        'id: "wizard"\n'
        "title: Wizard\n"
        "status: active\n"
        "type: boolean\n"
        'default: "false"\n'
        'origin: "new"\n'
        'story: "S-1.01"\n'
        "lifetime: temporary\n"
        'remove_when: "date:2027-01-31"\n'
        "---\n\n## Notes\nThe wizard flag.\n")
    config = load(root / ".factory" / "factory.toml")
    problems = artifacts.check_text(rel, judged_text, config=config)
    assert not problems, [str(one) for one in problems]
    # the bare boolean beside it: refused at the write, the judge's words
    bare = judged_text.replace('default: "false"\n', "default: false\n")
    refused = artifacts.check_text(rel, bare, config=config)
    assert refused, "the judge takes a bare boolean default"
    assert "default must be a string" in str(refused[0]), refused
    # the project holds that very text, committed as a record is
    spec_file(root, rel, judged_text)
    outcome = PC.plan(root, "c-1")
    refs = [str(one.get("key", "")) for one in outcome.findings]
    mine = [one for one in refs if one.startswith(("F-RECORD", "F-REQUIRE"))]
    assert not mine, (refs, [str(one) for one in outcome.findings][:5])
