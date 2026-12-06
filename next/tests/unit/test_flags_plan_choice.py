"""F-CHOICE (plan widen/wave-3/flags-plan.md 7, c1, c2, c7, c8): the part
``flags`` of ``vsdd gate spec``, the nine keys on every path, the exit
codes, the ``--only`` parts, and the clauses of the ``refuses`` cell."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import flags_plan_project as fp
from tests.unit.gate_plan_project import story_md
from vsdd.flags import plan_checks as PC
from vsdd.gates import gate_spec


def _run(root, *args):
    """``gate spec`` through the tool (finding WR-flags-plan-13): the
    launcher answers the row in a subprocess."""
    import os
    import subprocess

    bin_vsdd = Path(__file__).resolve().parents[2] \
        / "plugins/vsdd-factory/bin/vsdd"
    return subprocess.run(
        [str(bin_vsdd), "-C", str(root), "gate", "spec", "--json", *args],
        capture_output=True, text=True, timeout=120,
        # the home sits beside the project, as a person's would
        env={**os.environ, "HOME": str(Path(root).parent)},
        stdin=subprocess.DEVNULL)


def test_c1_nine_keys_on_every_path(tmp_path):
    """3.1's table: the nine keys stand on every path, flags off included;
    exit 0 with no finding; the evidence record carries the counts."""
    root = fp.project(tmp_path, flags=False)
    result = gate_spec.measure(str(root), "", "")
    flags = result["metrics"]["flags"]
    assert set(flags) == {"state", "ran", "head", "counts", "would_require",
                          "exempt", "permanent", "unmeasured", "more"}
    assert flags["ran"] == [] and flags["counts"] is None
    assert result["passed"] is True
    root = fp.project(tmp_path / "full")  # the product files, runbook included
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    result = gate_spec.measure(str(root), "", "")
    flags = result["metrics"]["flags"]
    assert flags["ran"] == ["F-CHOICE"] and result["passed"] is True
    assert flags["counts"] == {"keyed": 1, "unkeyed": 0, "bypasses": 0}
    # the evidence record holds counts and ids only (PC.evidence_form)
    record = json.loads((Path(root) / result["evidence"]).read_text(encoding="utf-8"))
    assert record["metrics"]["flags"]["counts"] == flags["counts"]
    assert "more" not in record["metrics"]["flags"]


def test_c1_evidence_record_at_the_maxima(tmp_path):
    """The evidence record at the maxima is written: 41 would_require ids,
    a 200-character unmeasured line, ``would_require_n`` carrying the
    total (RESOLUTIONS-state P7)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    metrics = PC._metrics(
        "on", ["F-CHOICE"], head="0" * 40,
        counts={"keyed": 0, "unkeyed": 0, "bypasses": 0},
        would_require=[f"S-{n}.01" for n in range(41)],
        # 41 ids: 8 listed, the count carried beside (P7)
        unmeasured=["x" * 200])
    form = PC.evidence_form(metrics)
    from vsdd.flags import story_checks as SCK

    assert len(form["would_require"]) == SCK.LIST_MAX
    assert form["would_require_n"] == 41
    assert metrics["more"]["would_require"] == 1
    assert len(form["unmeasured"][0]) == 100 and form["unmeasured_n"] == 1
    assert "more" not in form
    assert len(json.dumps(form, ensure_ascii=False)) < 8000


def test_c2_kill_switch_zero_is_a_value(tmp_path):
    """``kill_switch_seconds = 0`` is a value, not an empty (plan 3.1)."""
    root = fp.project(tmp_path)
    fp.proposal(root, kill_switch_seconds=0)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    outcome = PC.choice(root)
    assert "F-CHOICE:required_empty:kill_switch_seconds" not in [
        one["key"] for one in outcome.findings]


def test_c2_clauses_by_clause(tmp_path):
    """F-CHOICE by clause: a failing and a passing case of each clause of
    the ``refuses`` cell; a refusal test runs the accepted twin first."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    assert PC.choice(root).findings == ()
    # enabled = false with no declined
    fp.proposal(root, enabled=False)
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:no_declined") for one in outcome.findings)
    fp.proposal(root, enabled=False, declined="we do not want flags")
    assert PC.choice(root).findings == ()
    # detected = true with no enabled
    fp.proposal(root, detected=True, enabled=None)
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:no_enabled") for one in outcome.findings)
    # the proposal's table does not parse as a proposal: the one invalid
    fp.proposal(root, require="all")
    outcome = PC.choice(root)
    keys = [one["key"] for one in outcome.findings]
    assert keys and keys[0].startswith("F-CHOICE:invalid:"), keys
    # a missing contract carries product-owner
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    fp.proposal(root, contracts={"fallback": "BC-9.99.999"})
    outcome = PC.choice(root)
    rows = [one for one in outcome.findings
            if one["key"].startswith("F-CHOICE:no_contract:")]
    assert rows and rows[0]["owner"] == "product-owner"


def test_c7_unmeasured_never_passes(tmp_path):
    """5.1: a decision record that cannot be read is unmeasured, never a
    pass and never counts (plan flags-plan 5.1)."""
    root = fp.project(tmp_path)
    fp.proposal(root, decision="ADR-999")
    fp.approve(root, flags="named", decision="ADR-999")
    outcome = PC.choice(root)
    assert any("no_decision_record" in one["key"] for one in outcome.findings)
    assert outcome.metrics["counts"] is None


def test_c5_heading_needs_text(tmp_path):
    """D4 by hand: the heading present but blank under it is refused; with
    a line of text it passes; the comparison is without case; a heading
    alone, and text under it; a conditional heading only in its case."""
    root = fp.project(tmp_path)
    fp.proposal(root, source="home-built")
    fp.approve(root, flags="home-built")
    # every heading but the home-built one, and "Why no established system
    # fits" with no text under it
    body = """---
id: ADR-010
title: The flag system
status: proposed
subsystems: [SS-01]
---

## Source of the choice
Named.

## Interface
Files.

## Where flags are evaluated
Server.

## Defaults and failure
The fallback.

## Tests and local runs
In process.

## Kill switch
Thirty seconds.

## Definitions and keys
Repository.

## why no established system fits

"""
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    keys = [one["key"] for one in outcome.findings]
    assert any("no_heading_text" in one and "fits" in one for one in keys), keys
    assert not any(":no_heading:" in one and "why no established" in one.lower()
                   for one in keys), keys
    body = body + "Nothing fits: the product runs offline.\n"
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-CHOICE:no_heading")], outcome.findings


def test_c8_only_flags(tmp_path):
    """1.4 row 2: ``--only flags`` runs that row alone; ``--only
    architecture`` leaves it out; no proposal is the nothing-to-check."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    only = gate_spec.measure(str(root), "", "", only="flags")
    assert only["passed"] is True and only["metrics"]["part"] == "flags"
    assert only["metrics"]["flags"]["ran"] == ["F-CHOICE"]
    # a class part does not run F-CHOICE
    arch = gate_spec.measure(str(root), "", "", only="architecture")
    assert arch["metrics"]["flags"]["ran"] == []
    with pytest.raises(Exception) as exc:
        gate_spec.measure(str(root), "", "", only="nope")
    assert "unknown part" in str(exc.value)
    # row 2 through the tool (finding WR-flags-plan-13): ``vsdd gate spec
    # --only flags --json`` exits 0 with ran == ['F-CHOICE']
    proc = _run(root, "--only", "flags")
    assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
    answer = json.loads(proc.stdout)
    assert answer["metrics"]["flags"]["ran"] == ["F-CHOICE"], answer
    # the tool part tells `--only flags` from the whole gate: the part is
    # named ('' on the whole gate) and the files are the flag part's own
    # three (the toolchain file, the decision record and the one contract
    # the fixture names; measured 2026-12-04, whole gate: 6), finding
    # widen-flags-plan-r2-C1-3
    assert answer["metrics"]["part"] == "flags", answer
    assert answer["metrics"]["files"] == 3, answer
    # exit 1 with F-CHOICE:no_detected on the ingested project whose
    # toolchain file holds no [flags]
    root2 = fp.project(tmp_path / "notable", flags=False)
    from vsdd.state.cycles import STANDING, closure_update

    closure_update(root2, STANDING, "ingest", "", lambda record: None)
    proc = _run(root2, "--only", "flags")
    assert proc.returncode == 1, (proc.returncode, proc.stdout, proc.stderr)
    assert "no_detected" in proc.stdout, proc.stdout


def test_c8_no_table_is_nothing_to_check(tmp_path):
    """3.1: ``--only flags`` with no ``[flags]`` table is the gate's
    nothing-to-check: passed False, the failure line, ``ran`` empty
    (finding WR-flags-plan-9)."""
    root = fp.project(tmp_path, flags=False)
    result = gate_spec.measure(str(root), "", "", only="flags")
    assert result["passed"] is False
    assert any("nothing to check" in one for one in result["failures"]), result
    assert result["metrics"]["flags"]["ran"] == []


def test_c1_evidence_unmeasured_total_counts_the_more(tmp_path):
    """P7: ``unmeasured_n`` is the total, the entries past the list cap
    included (finding WR-flags-plan-20): 45 lines give 45."""
    metrics = PC._metrics("on", ["F-CHOICE"], unmeasured=[f"line {n}" for n in range(45)])
    form = PC.evidence_form(metrics)
    assert len(form["unmeasured"]) == 8
    assert form["unmeasured_n"] == 45


def test_c3_second_checker_over_seeded_tables(tmp_path):
    """5.4.1: a second checker written from the ``refuses`` cell over 300
    seeded tables answers the codes the check finds."""
    import random

    from tests.unit.state_fixtures import integration_branch
    from vsdd.state import cycles
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.store import write_record

    rng = random.Random(20261202)
    root = fp.project(tmp_path, product_files=False)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # the runbook and one flagged read on the integration head: with no
    # product files the head carries none, and the head clauses (the
    # runbook, nothing_matched) would speak beside the refuses cell
    fp.product(root, {"src/app.py": 'FLAGS = {}\n\n\ndef read():\n'
                                    '    return flag("wizard", False)\n',
                      "docs/runbook.md": fp.RUNBOOK})
    # D9's baseline, so `require`'s domain is the production one
    record = cycles.cycle_read(root, "c-1") or {}
    record["baseline"] = integration_branch(root)
    write_record(cycle_dir(root, "c-1") / "cycle.json", record,
                 cap=None, schema="cycle-record")
    base = dict(fp._PROPOSAL_TABLE)
    list_keys = [key for key, value in base.items() if isinstance(value, list)]

    def second_checker(table):
        """The refuses cell, read again from the topic's list."""
        codes: list[str] = []
        # D1 first: a table that does not parse as a proposal carries the
        # one invalid finding and no clause speaks beside it
        source = table.get("source")
        if source and source not in ("existing", "named", "researched",
                                     "home-built"):
            return ["invalid"]
        detected = table.get("detected") is True
        enabled = table.get("enabled")
        if detected and enabled is None:
            codes.append("no_enabled")
        if enabled is False and not table.get("declined"):
            codes.append("no_declined")
        # the source clauses hold whatever the enabled key says: a declined
        # proposal is judged as a proposal all the same
        source = table.get("source")
        if detected and isinstance(source, str) and source not in ("existing",
                                                                   "named"):
            codes.append("source_detected")
        if source == "existing" and not detected:
            codes.append("existing_not_detected")
        if enabled is not True:
            return codes
        for key in PC.CHOICE_REQUIRED:
            value = table.get(key)
            if value is None or value == "" or (isinstance(value, (list, dict))
                                                and not value):
                codes.append(f"required_empty:{key}")
        contracts = table.get("contracts")
        if enabled is True and isinstance(contracts, dict):
            for name in PC.CONTRACT_NAMES:
                if name not in contracts:
                    codes.append(f"no_contract_name:{name}")
        if enabled is not True:
            return codes
        # D6: detected = true and nothing matched on the integration head
        # — the check speaks only while no other clause spoke (the scan
        # runs when the clauses found nothing)
        if detected and not codes and not (table.get("read_patterns") or ()) \
                and not (table.get("bypass_patterns") or ()):
            codes.append("nothing_matched")
        return codes

    for _seed in range(300):
        table = dict(base)
        for key in ("decision", "runbook", "override_env", "definitions_check"):
            if rng.random() < 0.15:
                table[key] = ""
        for key in list_keys:
            if rng.random() < 0.1:
                table[key] = []
        if rng.random() < 0.2:
            table["detected"] = True
        if rng.random() < 0.2:
            table["enabled"] = False
            if rng.random() < 0.5:
                table["declined"] = "not wanted"
        if rng.random() < 0.15:
            table["source"] = rng.choice(["existing", "named", "bogus"])
        if rng.random() < 0.15:
            table["contracts"] = dict(base["contracts"])
            if rng.random() < 0.5:
                table["contracts"].pop(rng.choice(list(base["contracts"])))
        fp.proposal(root, **table)
        outcome = PC.choice(root)

        def _code_subject(key: str) -> str:
            # the finding key is <check>:<code>:<file>:<subject>; the codes
            # whose subject the refuses cell names (a key, a contract name)
            # carry it, the rest are bare
            parts = key.split(":")
            code = parts[1]
            if code in ("required_empty", "no_contract_name"):
                return code + ":" + ":".join(parts[3:])
            return code

        mine = sorted(_code_subject(one["key"])
                      for one in outcome.findings
                      if one["key"].startswith("F-CHOICE:")
                      and ":unmeasured:" not in one["key"])
        theirs = sorted(second_checker(table))
        assert mine == theirs, (table, mine, theirs)


def test_c4_counts_by_hand(tmp_path):
    """D6 by hand: ``flag("a")`` and ``flag("a", true)`` are two keyed, a
    variable's read is one unkeyed; a bypass in an interface file counts 0,
    elsewhere 1; an empty tree is all 0."""
    root = fp.project(tmp_path, product_files=False)
    fp.proposal(root, read_patterns=[
        # the quoted reads carry the key; an unquoted read matches keyless
        r'flag\((?P<key>"[a-z0-9_.-]+")?[^)]*\)'])
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # the runbook on the head: the head clauses are quiet, the tree is
    # empty of reads
    fp.product(root, {"docs/runbook.md": fp.RUNBOOK})
    empty = PC.choice(root)
    assert empty.metrics["counts"] == {"keyed": 0, "unkeyed": 0, "bypasses": 0}
    # the head carries the three reads and the bypass constants: FLAGS_API
    # in the interface file (counted 0), one FLAGS_APP elsewhere (counted 1)
    fp.product(root, {
        "src/flags/api.py": 'FLAGS_API = 1\n\ndef get(key, default=None):\n'
                            '    return FLAGS_API\n',
        "src/app.py": 'def read():\n'
                      '    _ = flag("a")\n'
                      '    _ = flag(name)\n'
                      '    _ = flag("a", true)\n'
                      '    return FLAGS_APP\n',
    })
    outcome = PC.choice(root)
    assert outcome.metrics["counts"] == {"keyed": 2, "unkeyed": 1, "bypasses": 1}, \
        (outcome.metrics, outcome.findings)


def test_c6_glob_classes(tmp_path):
    """D3 by hand: a glob under the ``source`` paths passes; a glob that
    samples into another class fails; a matched head file of another class
    fails; the sample check runs with no head, too; ``../x``, ``/abs`` and
    a backslash are refused; the runbook is judged in and out of ``docs``
    and on the head."""
    from tests.unit._repo import set_keys

    root = fp.project(tmp_path, product_files=False)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    # a tests-classed head file the interface glob matches: the sample is
    # source, the matched file is not
    set_keys(root, "paths", source=["src/**", "defs/**"], tests=["tests/**",
                                                               "src/custom/**"],
             docs=["docs/**"])
    fp.product(root, {"src/custom/helper.py": "CUSTOM = 1\n",
                      "src/flags/more.py": 'x = flag("extra", 1)\n',
                      "docs/runbook.md": fp.RUNBOOK})
    fp.proposal(root, interface=["src/**"])
    outcome = PC.choice(root)
    rows = [one for one in outcome.findings if one["key"].startswith("F-CHOICE:glob_class")]
    assert rows and "src/custom/helper.py" in rows[0]["observed"], outcome.findings
    # a glob whose sample is of another class fails
    fp.proposal(root, interface=["lib/*.py"])
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:glob_class")
               for one in outcome.findings), outcome.findings
    # the same glob passes under the source paths, on the head and without
    fp.proposal(root, interface=["src/flags/**/*.py"])
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-CHOICE:glob_class")], outcome.findings
    # ../x and /abs and a backslash are refused
    for bad in ("../x", "/abs", "src\\x"):
        fp.proposal(root, interface=[bad])
        outcome = PC.choice(root)
        assert any(one["key"].startswith("F-CHOICE:glob_class")
                   for one in outcome.findings), (bad, outcome.findings)
    fp.proposal(root)
    # the runbook out of docs is refused; in docs it passes
    fp.proposal(root, runbook="notes/runbook.md")
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:runbook") for one in outcome.findings)
    fp.proposal(root, runbook="docs/runbook.md")
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-CHOICE:runbook")], outcome.findings


def test_c6_runbook_missing_from_the_head(tmp_path):
    """The runbook must exist on the head, where the table judges its
    class: a proposal naming a docs file the head does not carry is
    refused (finding WR-flags-plan-8)."""
    root = fp.project(tmp_path, product_files=False)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    fp.product(root, {"src/app.py": 'x = flag("wizard", False)\n'})  # no runbook
    outcome = PC.choice(root)
    assert any(one["key"].startswith("F-CHOICE:runbook")
               and "not on the integration head" in one["observed"]
               for one in outcome.findings), outcome.findings


def test_c6_sample_check_without_a_head(tmp_path):
    """The sample check runs always: a glob out of the source paths is
    refused with no head at all, by the sample mismatch; an in-class glob
    passes (finding WR-flags-plan-8). The integration branch is unborn, so
    no head listing can help the judgement."""
    from tests.unit._repo import set_keys

    root = fp.project(tmp_path, product_files=False)
    set_keys(root, "branches", integration="unborn-branch")
    fp.proposal(root, interface=["lib/*.py"])
    fp.decision_record(root)
    fp.approve(root, flags="named")
    outcome = PC.choice(root)
    rows = [one for one in outcome.findings
            if one["key"].startswith("F-CHOICE:glob_class")]
    assert rows and "samples into" in rows[0]["observed"], outcome.findings
    fp.proposal(root, interface=["src/flags/*.py"])
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-CHOICE:glob_class")], outcome.findings


def test_c7_stopped_scan_is_a_failure(tmp_path, monkeypatch):
    """5.1: a stopped scan is unmeasured and a finding, so the gate exits 1
    and never passes (finding WR-flags-plan-3)."""
    from vsdd.flags import story_checks as SCK

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")

    def stopped(*args, **kwargs):
        return SCK.Found(items=(), problems=("cannot measure: the scan of "
                                             "src/app.py was stopped",))

    monkeypatch.setattr(SCK, "reads", stopped)
    outcome = PC.choice(root)
    assert outcome.metrics["counts"] is None
    assert any(":unmeasured:" in one["key"] for one in outcome.findings), \
        outcome.findings
    result = gate_spec.measure(str(root), "", "")
    assert result["passed"] is False


def test_c7_git_failure_is_unmeasured(tmp_path, monkeypatch):
    """5.1: a git fault at the head is unmeasured, never an empty tree."""
    from vsdd.state.gitrun import GitError

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")

    def boom(*args, **kwargs):
        raise GitError("git failed", 128, "fatal: not a repository")

    monkeypatch.setattr(PC, "integration_head", boom)
    outcome = PC.choice(root)
    assert any(":unmeasured:" in one["key"] for one in outcome.findings), \
        outcome.findings
    assert outcome.metrics["counts"] is None


def test_c7_hub_layout_is_unmeasured(tmp_path):
    """5.1: a hub at the choice level is unmeasured, the sentence naming the
    member remedy — at a hub the flag checks run once a member — in choice
    and in plan, a finding of both gates (finding WR-flags-plan-3; the
    widening's hub-gates rules the sentence, its round r2 leg c); the fill
    copies but scans nothing (finding WR-flags-plan-3, FP-6)."""
    from tests.unit._repo import set_keys

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    set_keys(root, "project", layout="hub")
    outcome = PC.choice(root)
    assert any("at a hub the flag checks run once a member" in one["observed"]
               for one in outcome.findings), outcome.findings
    result = gate_spec.measure(str(root), "", "")
    assert result["passed"] is False
    from vsdd.flags import fill as FL

    filled = FL.fill(root)
    assert filled["scanned"] is False, filled



def _second_reader(body: str, wanted: str) -> bool:
    """5.4.2's second reader, written by regular expressions: the wanted
    heading is present at any level outside a code fence and carries a
    non-blank, non-heading line outside a fence before the next heading of
    its level or above."""
    import re as _re

    lines = body.splitlines()
    heads = []
    fenced = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = _re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if match:
            heads.append((index, len(match.group(1)), match.group(2).casefold()))
    hit = next((place for place, (_i, _l, text) in enumerate(heads)
                if text == wanted.casefold()), None)
    if hit is None:
        return False
    start, level, _text = heads[hit]
    end = next((_i for _i, lvl, _t in heads[hit + 1:] if lvl <= level), len(lines))
    fenced = False
    for line in lines[start + 1:end]:
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not stripped or stripped.startswith("#"):
            continue
        return True
    return False


def test_c5_levels_fences_and_the_second_reader(tmp_path):
    """D4 at any level with fences skipped (finding WR-flags-plan-8): a
    required heading at level 3 passes; a heading inside a fence is not
    present; text only inside a fence is no text; a sub-heading alone, then
    with text; and a second reader over 200 generated bodies answers what
    ``PC._text_under`` answers."""
    root = fp.project(tmp_path, product_files=False)
    fp.proposal(root)
    fp.approve(root, flags="named")
    base = fp.ADR_MD
    section = "## Interface\nThe one interface is src/flags, whose files hold the reads.\n"
    # a required heading at level 3 satisfies (presence at any level)
    body = base.replace(section, "### Interface\nThe one interface is src/flags, whose files hold the reads.\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if "Interface" in one["key"]], outcome.findings
    # a heading inside a fence is not present
    body = base.replace(section, "```\n## Interface\n```\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert any("no_heading" in one["key"] and "Interface" in one["key"]
               for one in outcome.findings), outcome.findings
    # text only inside a fence is no text under the heading
    body = base.replace(section, "## Interface\n```\nfenced text\n```\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert any("no_heading_text" in one["key"] and "Interface" in one["key"]
               for one in outcome.findings), outcome.findings
    # a sub-heading alone is no text; with text under it, it is
    body = base.replace(section, "## Interface\n### Deeper\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert any("no_heading_text" in one["key"] and "Interface" in one["key"]
               for one in outcome.findings), outcome.findings
    body = base.replace(section, "## Interface\n### Deeper\nIts own text.\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if "Interface" in one["key"]], outcome.findings
    # the heading lines come from the one public walker (ORCH-259): a
    # heading with no space after the hashes is a heading still — `#x` of
    # level 1 ends the wanted section, the indented `   ### x` of level 3
    # does not
    body = base.replace(section, "## Interface\n#x\nText under.\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert any("no_heading_text" in one["key"] and "Interface" in one["key"]
               for one in outcome.findings), outcome.findings
    body = base.replace(section, "## Interface\n   ### x\nText under.\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert not [one for one in outcome.findings
                if "Interface" in one["key"]], outcome.findings
    # the indented `   ## x` of level 2 is a heading by the walker and ends
    # the wanted section, so 'Text under.' lies outside it and the section
    # keeps no text (finding WR-flags-plan-8)
    body = base.replace(section, "## Interface\n   ## x\nText under.\n", 1)
    fp.decision_record(root, body=body)
    outcome = PC.choice(root)
    assert any("no_heading_text" in one["key"] and "Interface" in one["key"]
               for one in outcome.findings), outcome.findings
        # 5.4.2: the generated second reader over 200 bodies
    import random

    rng = random.Random(20261202)
    names = [wanted for wanted, _when in PC.HEADINGS]
    for _case in range(200):
        rows = []
        for name in names:
            if rng.random() < 0.15:
                continue  # the heading is absent
            level = rng.choice(["##", "###", "####"])
            rows.append(f"{level} {name}")
            if rng.random() < 0.2:
                rows.append("```")
                rows.append(f"## {name} in a fence")
                rows.append("fenced line")
                rows.append("```")
            if rng.random() < 0.75:
                rows.append(rng.choice([
                    "Plain prose of the section.",
                    "",
                    "Two lines stand here.",
                ]))
        body = "---\nid: ADR-010\ntitle: t\nstatus: proposed\nsubsystems: [SS-01]\n---\n\n" \
            + "\n\n".join(rows) + "\n"
        for name in names:
            assert PC._text_under(body, name) == _second_reader(body, name), \
                (name, body)


def test_c7_and_c2_ingested_through_bin_vsdd(tmp_path):
    """5.1 row 1 and 1.4 row 8 through the tool (finding WR-flags-plan-9):
    an ingested project whose toolchain file is absent, and one whose file
    lacks ``[flags]``, each give ``F-CHOICE:no_detected`` and exit 1; a file
    that is not TOML gives an unmeasured finding naming the file and exit
    1. ``--only flags`` keeps the finding (finding WR-flags-plan-C1-2)."""
    import os
    import subprocess

    from tests.unit.story_ready import write_caller
    from vsdd.gates import gate_spec

    def _project(where):
        root = fp.project(where, flags=False)  # a TC without [flags]
        from vsdd.state.cycles import STANDING, closure_update

        closure_update(root, STANDING, "ingest", "", lambda record: None)
        return root

    def _run(root, *args):
        bin_vsdd = Path(__file__).resolve().parents[2] \
            / "plugins/vsdd-factory/bin/vsdd"
        # one marker per call: the run consumes the caller marker that the
        # hook runner writes for it (the gate works for a run)
        caller = write_caller(root)
        proc = subprocess.run(
            [str(bin_vsdd), "-C", str(root), "gate", "spec", "--json", *args],
            capture_output=True, text=True, timeout=120,
            # the home sits beside the project, as a person's would
            env={**os.environ, "HOME": str(root.parent), "VSDD_CALLER": caller},
            stdin=subprocess.DEVNULL)
        return proc

    # the file absent after an ingest
    root = _project(tmp_path / "absent")
    (root / ".factory/specs/architecture/toolchain.toml").unlink()
    proc = _run(root)
    assert proc.returncode == 1, (proc.returncode, proc.stdout, proc.stderr)
    assert "no_detected" in proc.stdout, proc.stdout
    # the file present without a [flags] table
    root = _project(tmp_path / "notable")
    proc = _run(root)
    assert proc.returncode == 1, (proc.returncode, proc.stdout, proc.stderr)
    assert "no_detected" in proc.stdout, proc.stdout
    # --only flags keeps the finding: no nothing-to-check (C1-2)
    only = gate_spec.measure(str(root), "", "", only="flags")
    assert only["passed"] is False
    assert any(one["key"].startswith("F-CHOICE:no_detected")
               for one in only["findings"]), only
    assert not [one for one in only["failures"] if "nothing to check" in one], \
        only["failures"]
    # the part ran: the outcome carries its check id (C1-2's break answers
    # an empty ran on the no_detected path)
    assert only["metrics"]["flags"]["ran"] == ["F-CHOICE"], only["metrics"]
    # a file that is not TOML is unmeasured, naming the file. Past the
    # 'none' condition the tool refuses the command before measuring, so
    # this clause is measured through the gate in process
    root = fp.project(tmp_path / "broketoml", flags=False)
    (root / ".factory/specs/architecture/toolchain.toml").write_text(
        "[[ not toml\n", encoding="utf-8")
    result = gate_spec.measure(str(root), "", "")
    assert result["passed"] is False, result
    assert any(one["key"].startswith("F-CHOICE:unmeasured")
               and "not TOML" in one["observed"]
               for one in result["findings"]), result
    assert any(".factory/specs/architecture/toolchain.toml" in one["location"]["path"]
               for one in result["findings"]
               if ":unmeasured:" in one["key"]), result


def test_c1_evidence_record_carries_flags_on_both_gates(tmp_path):
    """The evidence record carries ``metrics.flags`` on the plan gate, whole
    and ``--story``, and on the spec gate's class part (finding
    WR-flags-plan-12): the record's view is ``PC.evidence_form`` of the
    result's metrics."""
    import json as _json

    from vsdd.gates import gate_plan
    from vsdd.state.runs import run_open

    root = fp.on_project(tmp_path)
    result = gate_plan.measure(root, "", "")
    evidence = Path(result["evidence"] or "/")
    assert evidence.is_file(), result
    record = _json.loads(evidence.read_text("utf-8"))
    assert record["metrics"]["flags"] == PC.evidence_form(
        result["metrics"]["flags"])
    fp.write_story(root, "S-1.02", story_md("S-1.02"))
    run_id = run_open(root, workflow="story", cycle="c-1",
                      session="fixture-session", subject="S-1.02")["id"]
    story_result = gate_plan.measure_story(root, "S-1.02", run_id)
    evidence = Path(story_result["evidence"] or "/")
    assert evidence.is_file(), story_result
    record = _json.loads(evidence.read_text("utf-8"))
    assert record["metrics"]["flags"] == PC.evidence_form(
        story_result["metrics"]["flags"])
    # the spec gate's class part carries the key as well
    spec_result = gate_spec.measure(str(root), "", "", only="architecture")
    evidence = Path(spec_result["evidence"] or "/")
    assert evidence.is_file(), spec_result
    record = _json.loads(evidence.read_text("utf-8"))
    assert record["metrics"]["flags"] == PC.evidence_form(
        spec_result["metrics"]["flags"])


def test_c1_rows_1_and_3_through_bin_vsdd(tmp_path):
    """1.4 rows 1 and 3 through the tool (finding WR-flags-plan-13): the
    clerk's valid proposal gives gate spec exit 0; gate plan passes on a
    judged plan with no flag story and fails with one."""
    import os
    import subprocess

    from tests.unit.story_ready import write_caller

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/bin/vsdd"

    def vsdd(*args):
        # one marker per call: the run consumes the caller marker that the
        # hook runner writes for it (the gates work for a run)
        caller = write_caller(root)
        return subprocess.run(
            [str(bin_vsdd), "-C", str(root), *args],
            capture_output=True, text=True, timeout=120,
            env={**os.environ, "HOME": str(tmp_path), "VSDD_CALLER": caller},
            stdin=subprocess.DEVNULL)

    # row 1: gate spec, a valid proposal with enabled = true
    spec = vsdd("gate", "spec", "--json")
    assert spec.returncode == 0, (spec.returncode, spec.stdout, spec.stderr)
    # row 3 on: the fill turns the flags on, and the plan gate passes while
    # no story names a flag; the base story carries the flag with security
    # true and the flag-off criterion, so F-REQUIRE and F-READY are quiet
    from vsdd.flags.fill import fill

    assert fill(root)["state"] == "filled"
    fp.flag_record(root, "wizard")  # the inherited record, now boolean
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard", security="true",
        extra="\n## Criteria\nflag off.\n"))
    plan = vsdd("gate", "plan", "--json")
    assert plan.returncode == 0, (plan.returncode, plan.stdout, plan.stderr)
    # row 3: a story behind a flag with no record is refused, exit 1
    fp.write_story(root, "S-1.02", fp.flagged_story(
        "S-1.02", criticality="critical", flag="nosuchflag",
        extra="\n## Criteria\nflag off.\n"))
    plan = vsdd("gate", "plan", "--json")
    assert plan.returncode == 1, (plan.returncode, plan.stdout)
    assert "F-REQUIRE:no_record" in plan.stdout, plan.stdout
