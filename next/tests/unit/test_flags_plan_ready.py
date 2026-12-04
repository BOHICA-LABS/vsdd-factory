"""F-READY (plan widen/wave-3/flags-plan.md 7, y1): the chain of D10 and
the clauses over the integration head. The interface and runbook clauses
are refused unless a story of the chain, the story itself left out, cites
the contract id (finding WR-flags-plan-7)."""

from __future__ import annotations

from pathlib import Path

from tests.unit import flags_plan_project as fp
from tests.unit.gate_plan_project import story_md
from vsdd.flags import plan_checks as PC


def _record(root: Path, key: str, **fields) -> None:
    fp.flag_record(root, key, **fields)  # the one home (WR-flags-plan-21)


def test_y1_chain_and_clauses(tmp_path):
    """D10 by hand: no chain, a chain story, the story itself, a ring; a
    ``docs`` story and a ``feature`` story citing ``kill_switch``; the
    runbook and interface on the head."""
    root = fp.on_project(tmp_path, product_files=False)
    _record(root, "wizard")
    # S-1.01 cites the kill_switch contract; kind feature, not docs, no
    # security: true — refused while no interface file is on the head, and
    # no story of its (empty) chain cites the contract
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert any(k.startswith("F-READY:interface_lacking") for k in keys), keys
    assert any(k.startswith("F-READY:contract_security") for k in keys)
    # a chain story citing the same contract quiets the clause for S-1.01;
    # S-1.01 rewritten cites nothing now, so S-4.01's own chain — which
    # cites nothing back — leaves its interface lacking
    fp.write_story(root, "S-4.01", fp.flagged_story(
        "S-4.01", kind="feature", criticality="critical", flag="wizard",
        depends_on=["S-1.01"],
        extra="\n## Criteria\nCite kill_switch: BC-1.01.001 and flag off.\n"))
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        depends_on=["S-4.01"], contracts=[],
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    # S-1.01 no longer cites the contract itself; S-4.01 does and is
    # refused through its own chain, which cites nothing back
    assert any(k.startswith("F-READY:interface_lacking") and "S-4.01" in k
               for k in keys), keys
    # the runbook on the head and a docs story whose chain cites
    # kill_switch: the runbook clause is quiet
    fp.product(root, {"docs/runbook.md": fp.RUNBOOK})
    fp.write_story(root, "S-2.01", fp.flagged_story(
        "S-2.01", kind="docs", criticality="low", depends_on=["S-1.01"],
        flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:runbook_lacking")], keys
    # a ring over depends_on ends: S-3.01 -> S-3.02 -> S-3.01, neither
    # citing a contract of the table
    fp.write_story(root, "S-3.01", story_md("S-3.01", depends_on=["S-3.02"]))
    fp.write_story(root, "S-3.02", story_md("S-3.02", depends_on=["S-3.01"]))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:interface_lacking")
                and ("S-3.01" in k or "S-3.02" in k)], keys


def test_y1_the_story_itself_does_not_count(tmp_path):
    """The plan's break: a story that itself cites the contract is still
    refused while its chain cites nothing (finding WR-flags-plan-7)."""
    root = fp.on_project(tmp_path, product_files=False)
    _record(root, "wizard")
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        extra="\n## Criteria\nCite kill_switch: BC-1.01.001 and flag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert any(k.startswith("F-READY:interface_lacking") and "S-1.01" in k
               for k in keys), keys


def test_y1_runbook_lacking_for_a_docs_story(tmp_path):
    """Without the runbook on the head, a docs story behind the flag whose
    chain cites nothing is refused; a chain mate citing kill_switch quiets
    it (finding WR-flags-plan-7)."""
    root = fp.on_project(tmp_path, product_files=False)
    _record(root, "wizard")
    # the chain mate cites nothing (contracts=[]), so the docs story's
    # chain gives the runbook clause nothing to hold on to
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        contracts=[],
        extra="\n## Criteria\nflag off.\n"))
    fp.write_story(root, "S-2.01", fp.flagged_story(
        "S-2.01", kind="docs", criticality="low", depends_on=["S-1.01"],
        flag="wizard",
        extra="\n## Criteria\nCite kill_switch: BC-1.01.001 and flag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert any(k.startswith("F-READY:runbook_lacking") and "S-2.01" in k
               for k in keys), keys
    fp.product(root, {"docs/runbook.md": fp.RUNBOOK})
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:runbook_lacking")], keys


def test_y1_security_true_passes(tmp_path):
    """The passing twin of the contract-security clause (finding
    WR-flags-plan-C1-1): a feature story whose frontmatter carries the
    boolean ``security: true`` and cites a flag contract draws no
    ``contract_security``."""
    root = fp.on_project(tmp_path, product_files=False)
    _record(root, "wizard")
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        security="true",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:contract_security")], keys
    # a docs story is out of the clause anyway
    fp.write_story(root, "S-2.01", fp.flagged_story(
        "S-2.01", kind="docs", criticality="low", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:contract_security")], keys


def test_y1_chain_clauses_by_key(tmp_path):
    """The chain clauses asserted by key (finding WR-flags-plan-7): a behind
    story with a feature chain mate carrying ``security: true`` gets no
    ``interface_lacking``; a docs chain mate citing ``kill_switch`` quiets
    the ``runbook_lacking`` a feature mate alone leaves; a ring of two
    behind stories that cite nothing is refused on both and ends; and a
    ``flag_change: enable`` story draws no F-READY clause at all."""
    root = fp.on_project(tmp_path, product_files=False)
    _record(root, "wizard")
    # (1) S-1.01 behind, citing nothing; its chain mate S-4.01 is a feature
    # story with security: true citing a contract of flags.contracts
    fp.write_story(root, "S-4.01", fp.flagged_story(
        "S-4.01", kind="feature", criticality="critical", security="true",
        extra="\n## Criteria\nCite kill_switch: BC-1.01.001 and flag off.\n"))
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        contracts=[], depends_on=["S-4.01"],
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:interface_lacking")
                and "S-1.01" in k], keys
    # (3) with only the feature chain story citing it, the runbook clause
    # is not quieted: the docs condition is the chain's
    assert any(k.startswith("F-READY:runbook_lacking") and "S-1.01" in k
               for k in keys), keys
    # (2) a docs chain story citing the kill_switch contract quiets it
    fp.write_story(root, "S-2.01", fp.flagged_story(
        "S-2.01", kind="docs", criticality="low",
        extra="\n## Criteria\nCite kill_switch: BC-1.01.001 and flag off.\n"))
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        contracts=[], depends_on=["S-4.01", "S-2.01"],
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY:runbook_lacking")
                and "S-1.01" in k], keys
    # (4) a ring of two behind stories that cite nothing: refused on both,
    # and the walk ends
    fp.write_story(root, "S-3.01", fp.flagged_story(
        "S-3.01", kind="feature", criticality="critical", flag="wizard",
        contracts=[], depends_on=["S-3.02"],
        extra="\n## Criteria\nflag off.\n"))
    fp.write_story(root, "S-3.02", fp.flagged_story(
        "S-3.02", kind="feature", criticality="critical", flag="wizard",
        contracts=[], depends_on=["S-3.01"],
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    # each story of the ring is judged and refused by its own key (finding
    # WR-flags-plan-7 (4)): a story an earlier chain reached is judged
    # still, so both carry the clause and the walk ends
    assert [k for k in keys if k.startswith("F-READY:interface_lacking")
            and "S-3.01" in k], keys
    assert [k for k in keys if k.startswith("F-READY:interface_lacking")
            and "S-3.02" in k], keys
    # (5) a flag_change: enable story with the flag set is behind no clause
    fp.write_story(root, "S-5.01", fp.flagged_story(
        "S-5.01", kind="feature", criticality="critical", flag="wizard",
        contracts=[], flag_change="enable",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert not [k for k in keys if k.startswith("F-READY")
                and "S-5.01" in k], keys
