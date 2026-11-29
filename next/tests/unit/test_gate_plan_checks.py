"""T7 to T14 of the ``plan`` gate (plan widen/wave-2/gate-plan.md 7): the
cycle's stories, the checks by hand, the wave rules (D11, D13) and the
readiness lacks (D9)."""

from pathlib import Path
import time

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit.test_gate_plan_schedule import _work
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.gates import schedule


def _evaluated(root, cycle: str = "c-1"):
    passed, findings, failures, metrics = gate_plan.evaluate(root, cycle)
    return passed, findings, failures, metrics


def test_t7_story_selection(tmp_path):
    """T7: another cycle's story, a dropped one and one of an unsafe cycle
    are out; the selection reads a path with a space and an accent."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", cycle="c-2"))
    gp.write_story(root, "S-1.03",
                   gp.story_md("S-1.03").replace("status: draft", "status: dropped"))
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", cycle="c-1x"))
    passed, findings, failures, metrics = _evaluated(root)
    assert metrics["stories"] == 1, metrics
    stories = PL.stories_of(root, "c-1")
    assert [one["id"] for one in stories] == ["S-1.01"]


def test_t8_coverage(tmp_path):
    """T8: P-COVER by hand — an uncovered contract, a story closed before the
    change and one closed after; the break ignores ``closed``. The cycle
    record committed before the second contract is the delta's base (D6,
    fact 1), so the delta rows below read from it (WR-gate-plan-3)."""
    import subprocess

    from tests.unit.state_fixtures import spec_file
    from tests.unit.state_fixtures import git as state_git
    from vsdd.state.cycles import closure_update

    root = gp.project(tmp_path)
    # a second contract, added after the story was written: uncovered
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002"))
    # the cycle record committed after the contract: the delta's base (D6,
    # fact 1) — until the contract changes again below, no contract differs
    # from it (tolerant: a store commit may already carry the record)
    state_git(root / ".factory", "add", "--", "cycles/c-1/cycle.json")
    first_commit = subprocess.run(
        ["git", "-c", "user.name=Factory Test", "-c", "user.email=factory@example.test",
         "commit", "-qm", "factory: the cycle record"],
        cwd=str(root / ".factory"), capture_output=True)
    assert first_commit.returncode in (0, 1), first_commit.stderr
    from tests.unit.state_fixtures import approve_spec

    approve_spec(root, "c-1")  # the added contract re-approves the set
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" in keys
    assert any("BC-1.01.002" in one["title"] for one in findings)
    # a done story whose closure is closed before the contract's change does
    # not cover; closed after, it does (D6)
    gp.write_story(root, "S-1.04", gp.story_md(
        "S-1.04", cycle="c-1", contracts=["BC-1.01.002"]))
    from vsdd.state.locks import run_begin

    begun = run_begin(root, scope="plan", workflow="plan", subject="",
                      session=gp.SESSION, cycle="c-1")
    run = begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"]
    gp.admit_story(root, str(run), "S-1.04", delivered=True, cycle="c-1")

    def closed(record: dict) -> None:
        record["closed"] = "1970-06-01T00:00:00Z"  # after the epoch, before the change

    closure_update(root, "c-1", "story", "S-1.04", closed)
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" in keys, findings  # closed before the change
    # delta scope, the base committed above: no contract file changed since
    # it, so the delta carries no contract and no P-COVER — though the full
    # set carries the uncovered BC-1.01.002 (the fallback to the whole set
    # is the break; WR-gate-plan-3)
    with gp.surveys_installed("delta"):
        passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" not in keys, findings
    # the contract changes after the base: the delta names it alone
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002")
              + "\n## Amended\nThe behaviour holds.\n")
    with gp.surveys_installed("delta"):
        passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" in keys, findings
    assert "BC-1.01.002" in " ".join(one["title"] for one in findings)
    # full scope names it whatever the delta says
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" in keys, findings
    # a done story whose closure carries no readable `closed` stamp covers
    # nothing (the break reads the stamp loosely, WR-gate-plan-3)
    gp.write_story(root, "S-1.05", gp.story_md(
        "S-1.05", cycle="c-1", contracts=["BC-1.01.002"]))
    gp.admit_story(root, str(run), "S-1.05", delivered=True, cycle="c-1")
    with gp.surveys_installed("delta"):
        passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" in keys, findings
    assert "BC-1.01.002" in " ".join(one["title"] for one in findings)
    closure_update(root, "c-1", "story", "S-1.04",
                   lambda record: record.update(closed="2099-01-01T00:00:00Z"))
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-COVER:uncovered" not in keys, findings  # closed after it


def test_t9_graph_and_approval(tmp_path):
    """T9: P-VALID, P-APPROVED (a disapproved set fails and an approved one
    passes); P-GRAPH's none, self, ring of three and a done dependency; a
    dangling contract citation is named (the break accepts one)."""
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import decisions

    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", depends_on=["S-1.01"], contracts=[gp.CONTRACT]))
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", depends_on=["S-1.02"], contracts=[gp.CONTRACT]))
    passed, findings, failures, _ = _evaluated(root)
    assert passed, failures
    # an invalid story file: P-VALID names it (WR-gate-plan-17)
    spec_file(root, ".factory/stories/E-1/S-1.07.md",
              gp.story_md("S-1.07").replace("status: draft", "status: fossil"))
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-VALID" in keys, findings
    assert any(one["location"]["path"].endswith("S-1.07.md") for one in findings)
    gp.write_story(root, "S-1.07", gp.story_md("S-1.07"))
    # a disapproved set: P-APPROVED fails, and the remedy passes
    digest, files = _digest_and_files(root)
    decisions.decision_open(root, cycle="c-1", kind="spec", packet="# Spec\n",
                            digest=digest, files=files, accepted=())
    decisions.settle_decision(root, "spec", "drop", [], "", "fixture-session")
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-APPROVED" in keys, findings
    approve_spec_again(root)
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-APPROVED" not in keys, findings
    # a ring of three
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-1.03"]))
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-GRAPH:ring" in keys, failures
    # a dependency neither in the cycle nor done
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-9.99"]))
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-GRAPH:dangling" in keys
    assert "S-9.99" in " ".join(one["title"] for one in findings)
    # a story citing a contract no delta contract defines: P-CITE, the row
    # that also refuses it on the story path (WR-gate-plan-C1-1)
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", contracts=["BC-9.99.001"]))
    passed, findings, failures, _ = _evaluated(root)
    keys = " ".join(one["key"] for one in findings)
    assert "P-CITE:unknown_contract" in keys
    # two disjoint rings are two distinct P-GRAPH:ring keys (WR-gate-plan-26:
    # the break gives every ring one key, deduplicated away)
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-1.03"]))
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", contracts=[gp.CONTRACT]))
    gp.write_story(root, "S-1.05", gp.story_md(
        "S-1.05", depends_on=["S-1.04"], contracts=[gp.CONTRACT]))
    gp.write_story(root, "S-1.04", gp.story_md(
        "S-1.04", depends_on=["S-1.05"], contracts=[gp.CONTRACT]))
    passed, findings, failures, _ = _evaluated(root)
    rings = {one["key"] for one in findings if "P-GRAPH:ring" in one["key"]}
    assert len(rings) == 2, rings
    assert any("S-1.04" in one for one in rings) \
        and any("S-1.01" in one for one in rings), rings


def _digest_and_files(root):
    from vsdd.state import digests

    return digests.spec_digest(root)


def approve_spec_again(root):
    from tests.unit.state_fixtures import approve_spec

    approve_spec(root, "c-1")


def test_t10_points(tmp_path):
    """T10: P-SIZE — absent, 0, 13, 14; the break compares with ``>=``."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", points=14))
    gp.write_story(root, "S-1.03", gp.story_md("S-1.03", points=13))
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", points=0))
    gp.write_story(root, "S-1.05", gp.story_md("S-1.05", points=None))
    passed, findings, failures, _ = _evaluated(root)
    overs = [one for one in findings if one["key"].startswith("P-SIZE")]
    ids = " ".join(one["title"] for one in overs)
    assert "S-1.02" in ids and "S-1.05" in ids
    assert "S-1.03" not in ids and "S-1.04" not in ids


def test_t11_placeholder_text(tmp_path, monkeypatch):
    """T11: P-TEXT — the skeleton line, an empty criterion, an empty title;
    the words as a heading pass (the break strips ``#`` first)."""
    root = gp.project(tmp_path)
    skeleton_line = "One line saying what belongs under Acceptance criteria."
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", title="The second",
                                               extra=skeleton_line))
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", title="The third",
        extra="### AC-2\n"))
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", title=" "))
    passed, findings, failures, _ = _evaluated(root)
    text = [one for one in findings if one["key"].startswith("P-TEXT")]
    assert any("P-TEXT:placeholder" in one["key"] for one in text), text
    assert any("P-TEXT:empty_criterion" in one["key"] for one in text), text
    assert any("P-TEXT:title" in one["key"] for one in text), text
    # the skeleton words as a heading are no placeholder
    gp.write_story(root, "S-1.05", gp.story_md(
        "S-1.05", title="The fifth", extra="## " + skeleton_line))
    passed, findings, _, _ = _evaluated(root)
    placeholders = [one for one in findings if "P-TEXT:placeholder" in one["key"]]
    assert all("S-1.02" in one["key"] for one in placeholders)
    # a heading followed by blank lines and then the next heading: "under it"
    # spans to the next heading, so blank lines alone are still empty — but an
    # ordinary blank line after the criterion's first line is Markdown, not
    # emptiness (WR-gate-plan-13; the break reads the next line only)
    gp.write_story(root, "S-1.06", gp.story_md(
        "S-1.06", title="The sixth",
        extra="### AC-2 (BC-1.01.001)\n\n\n## Later\nText."))
    gp.write_story(root, "S-1.07", gp.story_md(
        "S-1.07", title="The seventh",
        extra="### AC-2 (BC-1.01.001)\nThe contract is implemented.\n\nMore."))
    # a blank line between the criterion's heading and its first text is
    # ordinary Markdown: "under it" spans to the next heading, blank lines
    # skipped (WR-gate-plan-13; the break reads the next line only)
    gp.write_story(root, "S-1.08", gp.story_md(
        "S-1.08", title="The eighth",
        extra="### AC-2 (BC-1.01.001)\n\nThe contract is implemented."))
    passed, findings, failures, _ = _evaluated(root)
    empties = [one for one in findings if "P-TEXT:empty_criterion" in one["key"]]
    assert any("S-1.06" in one["key"] for one in empties), empties
    assert not any("S-1.07" in one["key"] for one in empties), empties
    assert not any("S-1.08" in one["key"] for one in empties), empties
    # the placeholder's subject is the skeleton line itself, so a template
    # of two placeholder lines gives two findings with two distinct keys —
    # no shipped input shows it (the template has one non-heading line), the
    # two lines stand in (fix-gate-plan-C2-1 part 2)
    monkeypatch.setattr(gate_plan, "_SKELETON_LINES",
                        ("First placeholder line.", "Second placeholder line."))
    gp.write_story(root, "S-1.09", gp.story_md(
        "S-1.09", title="The ninth",
        extra="First placeholder line.\nSecond placeholder line.\n"))
    passed, findings, _, _ = _evaluated(root)
    placeholders = [one for one in findings
                    if "P-TEXT:placeholder" in one["key"]
                    and "S-1.09" in one["key"]]
    assert len(placeholders) == 2, placeholders
    keys = {one["key"] for one in placeholders}
    assert len(keys) == 2, placeholders
    assert any(one["key"].endswith(":First placeholder line.")
               for one in placeholders), placeholders
    assert any(one["key"].endswith(":Second placeholder line.")
               for one in placeholders), placeholders


def test_t12_lacks(tmp_path, monkeypatch):
    """T12: D9 — an empty tree cannot be measured; each lack (scaffold,
    harness, ci) is met by its epic ``E-0`` chore alone: a story ``S-0.NN``
    of the cycle, kind ``chore``, resolved method the lack's (the break
    looks the chores up by cycle ``E-0`` again, and accepts any chore)."""
    import subprocess

    from tests.unit._repo import set_keys

    # the harness lack: no test command; met by a toolchain chore of E-0
    root = gp.project(tmp_path / "harness")
    set_keys(root, "commands", test="", test_report="")
    passed, findings, failures, metrics = _evaluated(root)
    assert "harness" in metrics["lacks"], metrics
    assert any("P-READY" in one["key"] for one in findings), findings
    # a chore of the wrong method does not meet the lack, and neither does a
    # story outside the epic
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: toolchain"))
    passed, findings, failures, metrics = _evaluated(root)
    assert any("P-READY" in one["key"] for one in findings), findings
    gp.write_story(root, "S-0.02", gp.story_md(
        "S-0.02", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: ci"))
    passed, findings, failures, metrics = _evaluated(root)
    assert any("P-READY" in one["key"] for one in findings), findings
    # the epic chore itself: S-0.01, in the cycle, method toolchain
    gp.write_story(root, "S-0.01", gp.story_md(
        "S-0.01", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: toolchain"))
    passed, findings, failures, metrics = _evaluated(root)
    assert not [one for one in findings if one["key"].startswith("P-READY")], findings

    # the scaffold lack: no source file at the head; met by a repo-setup chore
    root = gp.project(tmp_path / "scaffold")
    set_keys(root, "paths", source=["gone/**"])
    passed, findings, failures, metrics = _evaluated(root)
    assert "scaffold" in metrics["lacks"], metrics
    assert any("P-READY" in one["key"] for one in findings), findings
    gp.write_story(root, "S-0.01", gp.story_md(
        "S-0.01", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: repo-setup"))
    passed, findings, failures, metrics = _evaluated(root)
    assert not [one for one in findings if one["key"].startswith("P-READY")], findings

    # the ci lack: a remote and delivery.ci = none, with and without P11;
    # met by a ci chore of E-0
    for with_p11 in (False, True):
        root = gp.project(tmp_path / f"ci{with_p11}")
        subprocess.run(["git", "remote", "add", "origin", "https://x.test/r.git"],
                       cwd=str(root), check=True, capture_output=True)
        set_keys(root, "delivery", ci="none")
        if not with_p11:
            # P11 made absent by make_absent: the lack stands on
            # delivery.ci = "none" alone, on any tree
            # (widen-gate-plan-r3-C2-1); the True rows stand the provider's
            # answer in with the stand-in
            gp.make_absent(monkeypatch, "vsdd.delivery.checks.ci_required")
        passed, findings, failures, metrics = _evaluated(root)
        assert "ci" in metrics["lacks"], (metrics, with_p11)
        assert any("P-READY" in one["key"] for one in findings), findings
        if with_p11:
            with gp.ci_required(False):
                passed, findings, failures, metrics = _evaluated(root)
                assert "ci" in metrics["lacks"], metrics
            with gp.ci_required(True):
                passed, findings, failures, metrics = _evaluated(root)
                assert "ci" not in metrics["lacks"], metrics
            continue
        gp.write_story(root, "S-0.01", gp.story_md(
            "S-0.01", kind="chore").replace(
            "kind: chore", "kind: chore\nimpl_method: ci"))
        passed, findings, failures, metrics = _evaluated(root)
        assert not [one for one in findings if one["key"].startswith("P-READY")], findings

    # no remote: no ci lack whatever delivery.ci says (D9)
    root = gp.project(tmp_path / "noremote")
    set_keys(root, "delivery", ci="none")
    passed, findings, failures, metrics = _evaluated(root)
    assert "ci" not in metrics["lacks"], metrics

    # 5.1: a ``[paths].source`` with no glob cannot be measured — the
    # P-READY finding says so (WR-gate-plan-17)
    root = gp.project(tmp_path / "nosource")
    set_keys(root, "paths", source=[])
    passed, findings, failures, metrics = _evaluated(root)
    assert any("P-READY" in one["key"] and "unmeasurable" in one["key"]
               for one in findings), findings


def test_t12_two_lacks_two_keys(tmp_path):
    """T12's second half (WR-gate-plan-26): scaffold and harness lacking
    together are two findings with two distinct keys — one per lack (the
    break gives every lack one key, deduplicated away)."""
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    set_keys(root, "paths", source=["gone/**"])
    set_keys(root, "commands", test="", test_report="")
    passed, findings, failures, metrics = _evaluated(root)
    assert "scaffold" in metrics["lacks"] and "harness" in metrics["lacks"], metrics
    keys = sorted(one["key"] for one in findings
                  if one["key"].startswith("P-READY"))
    assert len(keys) == 2 and keys[0] != keys[1], keys
    assert any("scaffold" in one for one in keys), keys
    assert any("harness" in one for one in keys), keys


def test_two_subjects_two_findings_two_keys(tmp_path):
    """The rule of WR-gate-plan-26, differential over the rows that can find
    two subjects: one cycle where every such row has two — two cited unknown
    ids from two citing stories, two dangling dependencies of one story, two
    uncovered waves, two rings, two lacks, two unknown frontmatter keys of
    one story and two empty criteria of it — and every row answers two
    findings with two distinct keys. The break drops the subject from
    ``PL.finding``'s key — in ``_p_cite``, ``_p_graph``, ``_p_scen``,
    ``_p_valid`` or ``_p_text`` — or the story from P-CITE's title, and its
    row's assertion fails."""
    import subprocess

    from tests.unit._repo import set_keys
    from vsdd.state.cycles import closure_update

    root = gp.project(tmp_path)
    # two lacks: no source at the head (scaffold) and no CI arranged (ci)
    set_keys(root, "paths", source=["gone/**"])
    subprocess.run(["git", "remote", "add", "origin", "https://x.test/r.git"],
                   cwd=str(root), check=True, capture_output=True)
    set_keys(root, "delivery", ci="none")
    # two unknown ids cited by S-1.01 (P-CITE) — and a second story citing
    # one of them, so one id has two citing stories and the P-CITE titles
    # must tell the stories apart (fix-gate-plan-C1-1)
    gp.write_story(root, "S-1.01", gp.story_md(
        "S-1.01", contracts=["BC-9.99.001", "BC-9.99.002"]))
    gp.write_story(root, "S-1.07", gp.story_md(
        "S-1.07", contracts=["BC-9.99.001"]))
    # ... two dangling dependencies of one story (P-GRAPH:dangling) ...
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", contracts=[gp.CONTRACT], depends_on=["S-9.98", "S-9.99"]))
    # ... and two disjoint rings (P-GRAPH:ring)
    gp.write_story(root, "S-1.03", gp.story_md(
        "S-1.03", contracts=[gp.CONTRACT], depends_on=["S-1.04"]))
    gp.write_story(root, "S-1.04", gp.story_md(
        "S-1.04", contracts=[gp.CONTRACT], depends_on=["S-1.03"]))
    gp.write_story(root, "S-1.05", gp.story_md(
        "S-1.05", contracts=[gp.CONTRACT], depends_on=["S-1.06"]))
    gp.write_story(root, "S-1.06", gp.story_md(
        "S-1.06", contracts=[gp.CONTRACT], depends_on=["S-1.05"]))
    # two unknown frontmatter keys and two empty criteria of one story
    # (P-VALID, P-TEXT:empty_criterion); the empty criteria cite the defined
    # contract in their headings, as a valid criterion must
    gp.write_story(root, "S-1.08", gp.story_md(
        "S-1.08", extra="### AC-2 (BC-1.01.001)\n\n### AC-3 (BC-1.01.001)\n").replace(
        "status: draft", "status: draft\nfoo: 1\nbar: 2"))
    # two stored waves, neither covered by a scenario (no scenario file sits
    # in the holdout): the schedule job stores only a passing plan and the
    # two lacks stand, so the closure takes the layout as the job would
    closure_update(root, "c-1", "plan", "",
                   lambda record: record.update(
                       waves={"W-01": ["S-1.01"], "W-02": ["S-1.02"]}))
    _passed, findings, _failures, _metrics = _evaluated(root)
    for check_id, subs in (("P-GRAPH:dangling", ("S-9.98", "S-9.99")),
                           ("P-GRAPH:ring", ("S-1.03", "S-1.05")),
                           ("P-SCEN", ("W-01", "W-02")),
                           ("P-READY", ("scaffold", "ci")),
                           ("P-VALID", ("foo", "bar")),
                           ("P-TEXT:empty_criterion", ("AC-2", "AC-3"))):
        rows = [one for one in findings
                if one["key"].startswith(f"{check_id}:")]
        assert len(rows) == 2, (check_id, rows)
        keys = {one["key"] for one in rows}
        assert len(keys) == 2, (check_id, rows)
        for subject in subs:
            assert any(subject in one["key"] for one in rows), (check_id, rows)
        assert all(one["location"]["path"] for one in rows), (check_id, rows)
    # P-TEXT:empty_criterion's subject is the criterion's id, not the whole
    # heading line, and the title names the criterion as the story writes it
    # (fix-gate-plan-C2-1)
    empty = [one for one in findings
             if one["key"].startswith("P-TEXT:empty_criterion:")]
    assert len(empty) == 2, empty
    for ident in ("AC-2", "AC-3"):
        row = next(one for one in empty if one["key"].endswith(f":{ident}"))
        assert ident in row["title"], (ident, row)
        assert f"criterion {ident} with no text under it" in row["title"], row
    # P-CITE: one finding per citing story and unknown id — three here; the
    # one id cited by both stories carries two keys, and the failure lines
    # are pairwise distinct, each naming the story to fix
    # (fix-gate-plan-C1-1); each sits at its citing story
    cite = [one for one in findings if one["key"].startswith("P-CITE")]
    assert len(cite) == 3, cite
    assert len({one["key"] for one in cite}) == 3, cite
    assert len({one["key"] for one in cite if "BC-9.99.001" in one["key"]}) == 2, cite
    titles = [one["title"] for one in cite]
    assert len(set(titles)) == 3, titles
    for row in cite:
        story_id = row["location"]["path"].rsplit("/", 1)[-1].removesuffix(".md")
        assert story_id in row["title"], (story_id, row)
        assert row["location"]["path"].startswith(".factory/stories/E-1/"), row
    assert len({one["location"]["path"] for one in cite}) == 2, cite


def _run_schedule(root, run: str = "r-1"):
    """The schedule job's work, in process, with P24's ``base_cases`` stood
    in: it keeps a passing two-case report at the head."""

    from vsdd.config import load
    from vsdd.gates import schedule
    from vsdd.gates.jobs import JobContext
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.worktrees import target_head

    config = load(Path(root) / ".factory" / "factory.toml")
    job = schedule.job_spec(cycle="c-1", plan_digest=gate_plan.plan_sha(root, "c-1"),
                            run=run, sha=gate_plan.plan_sha(root, "c-1"))
    log = root / ".factory" / "local" / "tmp" / "sched-test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(Path(root), key="sched-test", args=dict(job.args), config=config,
                     log=log, deadline=time.monotonic() + 60, guard={})

    def base_cases(ctx_, spec, report_rel, outputs):
        _branch, head = target_head(root, config)
        kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(
            "<testsuite tests=\"2\" failures=\"0\">"
            "<testcase classname=\"t\" name=\"one\"/>"
            "<testcase classname=\"t\" name=\"two\"/>"
            "</testsuite>", encoding="utf-8")
        return {}

    with gp.surveys_installed("delta"), gp.base_cases_installed(base_cases):
        return schedule.work(ctx)


def test_t13_waves_current_and_stale(tmp_path):
    """T13: without waves ``scheduled`` is false; the schedule judges the
    layout it is about to store over the covering scenario, stores it, and
    the plan gate is current (rows 3 and 4: ``passed`` and
    ``metrics.scheduled``); a dependency gained afterwards stales the
    stored layout."""
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    # S-1.02 cites nothing: its wave is self-sufficient (D13); W-01 cites
    # the contract, and the scenario that covers it is judged over the
    # fresh layout before the job stores anything (fix-gate-plan-C2-2)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[]))
    spec_file(root, ".factory/holdout/HS-001.md",
              "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
              "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
              "## The scenario\nIt holds.\n")
    passed, findings, failures, metrics = _evaluated(root)
    assert metrics["scheduled"] is False
    output = _run_schedule(root)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["waves"], output["metrics"]
    result = gate_plan.measure(root, "", "")
    assert result["passed"] is True, result["failures"]
    assert result["metrics"]["scheduled"] is True, result["failures"]
    # a dependency gained afterwards stales the stored layout: S-1.01 now
    # waits for S-1.02, so the stored W-01 is wrong
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01",
                                               depends_on=["S-1.02"],
                                               contracts=[gp.CONTRACT]))
    passed, findings, failures, metrics = _evaluated(root)
    assert metrics["scheduled"] is False
    assert any("stale" in one["title"] for one in findings), findings


def test_t14_scenarios(tmp_path):
    """T14: D13 by hand — one wave, one scenario; a scenario across two
    waves; a wave whose contracts no scenario cites; ids sorted; the counts
    carry no id."""
    from tests.unit.state_fixtures import spec_file
    from vsdd.state.cycles import closure_update

    root = gp.project(tmp_path)
    set_limits(root, 1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002"))
    from tests.unit.state_fixtures import approve_spec

    approve_spec(root, "c-1")  # the added contract re-approves the set
    spec_file(root, ".factory/holdout/HS-002.md",
              "---\nid: HS-002\ntitle: Second\nstatus: active\n"
              "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
              "## The second\nIt holds.\n")
    gp.write_story(root, "S-1.03", gp.story_md("S-1.03", contracts=["BC-1.01.002"]))
    spec_file(root, ".factory/holdout/HS-003.md",
              "---\nid: HS-003\ntitle: Third\nstatus: active\n"
              "contracts: [BC-1.01.001, BC-1.01.002]\ncategory: ui\n"
              "must_pass: true\n---\n\n## The third\nIt holds.\n")
    output = _work(root)
    assert output["passed"] is True, output["failures"]
    waves = output["metrics"]["waves"]
    assert sorted(waves) == ["W-01", "W-02", "W-03"], waves
    assigned, unassigned = schedule.scenario_assignment(
        root, waves, PL.stories_of(root, "c-1"))
    # HS-002's contract is built by W-01 and HS-003 waits for W-03, where
    # its second contract is built (the break takes the first wave citing
    # any of its contracts)
    assert assigned.get("W-01") == ["HS-002"], assigned
    assert assigned.get("W-03") == ["HS-003"], assigned
    # every wave's contracts are cited by an assigned scenario, so the gate
    # raises no P-SCEN finding here
    scen = _p_scen_findings(root)
    assert scen == [], scen
    # a wave whose contracts no scenario cites fails P-SCEN: the schedule
    # stores the layout, and the plan gate that measures it names the wave
    # (WR-gate-plan-17)
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.003"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.003"))
    approve_spec(root, "c-1")
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", contracts=["BC-1.01.003"]))
    # the job judges the layout before it stores (fix-gate-plan-C2-2), so
    # the uncovered wave is stored by no schedule: the stored waves the
    # plain gate judges are seeded with the layout the layering computes
    closure_update(root, "c-1", "plan", "", lambda record: record.update(
        waves={"W-01": ["S-1.01"], "W-02": ["S-1.02"], "W-03": ["S-1.03"],
               "W-04": ["S-1.04"]}))
    passed, findings, failures, _ = _evaluated(root)
    assert passed is False
    assert any("no scenario covers" in one for one in failures), failures
    # a scenario assigned to no wave — its last contract is built by no wave
    # — excuses nothing: the wave stays named (WR-gate-plan-26; the break
    # lets any scenario excuse a wave)
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.004"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.004"))
    approve_spec(root, "c-1")
    spec_file(root, ".factory/holdout/HS-004.md",
              "---\nid: HS-004\ntitle: Fourth\nstatus: active\n"
              "contracts: [BC-1.01.003, BC-1.01.004]\ncategory: ui\n"
              "must_pass: true\n---\n\n## The fourth\nIt holds.\n")
    passed, findings, failures, _ = _evaluated(root)
    assert passed is False
    assert any("no scenario covers" in one for one in failures), failures
    from vsdd.state.cycles import closure_read

    stored = (closure_read(root, "c-1", "plan", "") or {}).get("waves") or {}
    assigned, unassigned = schedule.scenario_assignment(
        root, stored, PL.stories_of(root, "c-1"))
    assert "HS-004" in unassigned, (assigned, unassigned)


def _p_scen_findings(root):
    passed, findings, failures, metrics = gate_plan.evaluate(root, "c-1")
    return [one for one in findings if one["key"].startswith("P-SCEN")]


def set_limits(root, limit: int) -> None:
    from tests.unit._repo import set_keys

    set_keys(root, "limits", stories_per_wave_run=limit)


def test_layer_pure(tmp_path):
    """T23's basis: ``layer`` is pure and orders by stage chores, priority
    and the limit."""
    rows = {
        "S-2": {"priority": (1, "S-2"), "depends_on": [], "kind": "feature",
                "method": "tdd", "done": False},
        "S-1": {"priority": (0, "S-1"), "depends_on": [], "kind": "feature",
                "method": "tdd", "done": False},
        "S-3": {"priority": (0, "S-3"), "depends_on": ["S-1"], "kind": "feature",
                "method": "tdd", "done": False},
    }
    waves = schedule.layer(rows, fixed={}, done=set(), limit=2)
    assert waves == {"W-01": ["S-1", "S-2"], "W-02": ["S-3"]}, waves
    stage = {
        "S-1": {"priority": (0, "S-1"), "depends_on": [], "kind": "feature",
                "method": "tdd", "done": False},
        "C-1": {"priority": (0, "C-1"), "depends_on": [], "kind": "chore",
                "method": "repo-setup", "done": False},
        "C-2": {"priority": (0, "C-2"), "depends_on": [], "kind": "chore",
                "method": "toolchain", "done": False},
    }
    waves = schedule.layer(stage, fixed={}, done=set(), limit=24)
    assert waves == {"W-01": ["C-1"], "W-02": ["C-2"], "W-03": ["S-1"]}, waves
    with pytest.raises(ValueError):
        many = {f"S-{n:03d}": {"priority": (0, f"S-{n:03d}"), "depends_on": [],
                               "kind": "feature", "method": "tdd", "done": False}
                for n in range(1, 102)}
        schedule.layer(many, fixed={}, done=set(), limit=1)


