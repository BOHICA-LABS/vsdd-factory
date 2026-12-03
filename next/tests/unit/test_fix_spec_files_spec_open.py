"""A spec decision carries no file list (co-spec-state-C1-3, package S2a).

``decision_open`` stores no ``files`` for kind ``spec``, whatever its callers
pass: the specification set of a mid-sized project (about sixty files) passes
the record's 4,000-byte cap, so the spec stop of a mid-sized project could not
be opened, and nothing reads the list — the digest's own file set is the
truth, and staleness is judged by recomputing the digest over the set as it
stands (records/decision.md). Measured on the round's base, commit 4a6dcf3c
(2026-12-02): 40 paths opened, 60, 80 and 200 refused ``over_cap``; through
the real checkpoint a specification of 100 files answered exit 1, "spec.json
is 8088 bytes; the cap is 4000". The break table beside this file
(``fix_spec_files_breaks.json``) holds the breaks.

The last test keeps the [F-APPROVE] row of the flag-checks table honest
about the drop (fix-spec-files-C1-1): the row reads the toolchain file at
its fixed path in the specification set as it stands, not among the
record's ``files``.

The two checkpoint tests run on the survey-build tree, where the close of
a judged frame is the tool verdict's (WR-survey-build-4): a spec run
whose review passed nowhere is held, not closed (ORCH-193). The close
test stands the review verdict in converged, as the module-local twins
of ``survey_plan_project``'s ``plan_review_ok`` do; the test beside it
takes no stand-in and asserts the hold exactly, so the pair shows what
the checkpoint does on both sides of a counted review pass.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from . import survey_plan_project as spp
from . import state_fixtures as fx
from .state_fixtures import CYCLE, spec_file

from vsdd.state import gate_evidence
from vsdd.state.decisions import (
    decision_open,
    decision_read,
    decision_status,
    decisions_list,
    settle_decision,
)
from vsdd.state.digests import digest, spec_digest


def _wide_paths(n: int) -> list[str]:
    return [
        ".factory/specs/behavioral-contracts/"
        f"BC-{i:03d}.000-contract-name.md"
        for i in range(n)
    ]


@pytest.fixture()
def review_ok():
    """The stand-in verdict the unit's convention gives the close
    mechanics (WR-survey-build-4, RS P9 a): a frame whose project holds no
    review record is held, so the checkpoint test stands the plan, spec,
    ingest and feature review verdict in converged. Its own patch and
    restore of ``vsdd.state.verdicts.verdict``, not the shared
    monkeypatch — a test's ``monkeypatch.undo()`` would undo this patch
    with its own — and with it the facade's flat name
    ``vsdd.state.verdict`` (WR-survey-upkeep-C2-F1): the facade's
    ``__getattr__`` caches its first resolve while a patch stands, so a
    stand-in of the module name alone leaks into later readers of the
    process. Neither patch outlives the test that asks for the fixture."""
    import vsdd.state
    from vsdd.state import verdicts

    real = verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        # "scenarios" is the specification's second unit (RS P9 b): it keeps
        # the real verdict, so a test's exact stage list holds.
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    verdicts.verdict = fake
    cached = "verdict" in vars(vsdd.state)
    previous = vars(vsdd.state).get("verdict")
    vsdd.state.verdict = fake
    yield
    verdicts.verdict = real
    if cached:
        vsdd.state.verdict = previous
    else:
        vars(vsdd.state).pop("verdict", None)


def _wide_spec_run(tmp_path, monkeypatch):
    """The arrangement the two checkpoint tests share: a real spec run
    over the hundred-file set, the spec gate's evidence stood in, and bare
    step records for ``review`` and ``checks`` stored. What the run holds
    no record of is a counted review pass — that difference is the
    fixture's, never the arrangement's."""
    root = spp.make(tmp_path / "wide")
    for i in range(100):
        spec_file(
            root,
            ".factory/specs/product/behavioral-contracts/"
            f"BC-{i:03d}.000-contract-name.md",
            f"# BC-{i:03d}\n",
        )
    _digest, files = spec_digest(root)
    assert len(files) >= 100  # the wide set is what the decision binds

    monkeypatch.setitem(
        gate_evidence._REGISTERED, "spec",
        lambda *args, **kwargs: {"ok": True, "passed": True, "state": "ok",
                                 "error": ""},
    )
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, out + err
    run_id = json.loads(out)["run_id"]
    for stage in ("review", "checks"):
        spp.step_record(root, run_id, stage, workflow="spec", subject="")
    return root, key, run_id


def test_open_of_two_hundred_paths_carries_no_files(tmp_path):
    """The open of a spec decision over 200 paths succeeds, stores no
    ``files``, and the digest alone judges approval and staleness."""
    root = fx.make_project(tmp_path)
    for i in range(3):
        spec_file(root, f".factory/specs/product/contract-{i}.md", f"# C{i}\n")
    stored_digest, _files = spec_digest(root)
    record = decision_open(
        root, cycle=CYCLE, kind="spec", packet="# spec\n",
        digest=stored_digest, files=_wide_paths(200),
    )
    assert "files" not in record
    assert decision_read(root, f"spec@{CYCLE}").get("files") is None
    settle_decision(root, f"spec@{CYCLE}", "approve", {}, "", "sess-1")
    assert decision_status(root, f"spec@{CYCLE}") == "approved"
    # The set moving is what stales the decision, not any stored list.
    spec_file(root, ".factory/specs/product/contract-3.md", "# C3\n")
    assert decision_status(root, f"spec@{CYCLE}") == "stale"


def test_a_non_spec_decision_keeps_the_files_it_stored(tmp_path):
    """A kind whose staleness digests exactly the files it stored keeps
    them: the drop is the spec kind's alone."""
    root = fx.make_project(tmp_path)
    brief = spec_file(root, ".factory/specs/product/brief.md", "# the brief\n")
    files = [".factory/specs/product/brief.md"]
    record = decision_open(
        root, cycle=CYCLE, kind="brief", packet="# brief\n",
        digest=digest(files, root=root), files=files,
    )
    assert record["files"] == files
    settle_decision(root, f"brief@{CYCLE}", "approve", {}, "", "sess-1")
    assert decision_status(root, f"brief@{CYCLE}") == "approved"
    brief.write_text("# the brief, moved on\n", encoding="utf-8")
    assert decision_status(root, f"brief@{CYCLE}") == "stale"


def test_the_spec_checkpoint_over_100_files_opens(tmp_path, monkeypatch,
                                                  review_ok):
    """At the checkpoint: the close of a specification of 100 files opens
    the spec decision, where the cap once refused it. The close is the
    tool verdict's (WR-survey-build-4), so the run's review verdict is
    stood in converged — the ``review_ok`` fixture — exactly as the
    module-local twins of the close-mechanics tests do (ORCH-193)."""
    root, _key, run_id = _wide_spec_run(tmp_path, monkeypatch)

    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert "spec" in [row["id"] for row in data["decisions"]], data
    record = decision_read(root, f"spec@{CYCLE}")
    assert "files" not in record


def test_the_spec_checkpoint_without_a_review_pass_holds(tmp_path, monkeypatch):
    """The same arrangement with no stand-in: the run holds no counted
    review pass, and the close of a frame is the tool verdict's
    (WR-survey-build-4), so the checkpoint answers exit 1, ``ok`` false,
    the hold's sentence, and opens no decision. This is the guard of the
    close test beside it: the pair differ by the ``review_ok`` fixture
    alone (ORCH-193)."""
    root, _key, run_id = _wide_spec_run(tmp_path, monkeypatch)

    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert data["ok"] is False, data
    assert "the review verdict is failed (no_result)" in data["error"], data
    assert data["decisions"] == [], data


def test_a_record_written_before_the_drop_still_reads(tmp_path):
    """A spec record that holds ``files``, as one written before the drop
    has it, validates and reads by the recompute exactly as before."""
    root = fx.make_project(tmp_path)
    spec_file(root, ".factory/specs/product/contract-0.md", "# C0\n")
    stored_digest, files = spec_digest(root)
    old = {
        "id": "spec", "kind": "spec", "status": "approved",
        "choice": "approve", "values": {}, "note": "",
        "digest": stored_digest, "opened": "2026-01-01T00:00:00Z",
        "settled": "2026-01-01T00:00:00Z", "settled_by": "import",
        "settled_by_session": "",
        "files": files + [".factory/specs/product/gone-already.md"],
    }
    directory = root / ".factory" / "cycles" / CYCLE / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "spec.json").write_text(json.dumps(old, indent=1) + "\n",
                                         encoding="utf-8")
    (directory / "spec.md").write_text("# spec\n", encoding="utf-8")
    # The schema-validating list read accepts the old record, list and all.
    pairs = decisions_list(root, kind="spec")
    assert pairs and pairs[0][1]["files"]
    # The status read ignores the list: the recompute over the set as it
    # stands answers, approved now and stale when the set moves.
    assert decision_status(root, f"spec@{CYCLE}") == "approved"
    spec_file(root, ".factory/specs/product/contract-1.md", "# C1\n")
    assert decision_status(root, f"spec@{CYCLE}") == "stale"


def _spec_table(name: str) -> dict:
    """The parsed spec table of that name, found above the plugin tree."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "rewrite" / "spec" / "tables" / name
        if candidate.is_file():
            return tomllib.loads(candidate.read_text(encoding="utf-8"))
    raise AssertionError(f"no rewrite/spec/tables/{name} above {here}")


def test_the_approve_row_reads_the_toolchain_at_its_fixed_path():
    """The [F-APPROVE] row reads the toolchain file at its fixed path in the
    specification set as it stands, not among the record's ``files``
    (fix-spec-files-C1-1): since the drop a ``spec`` decision stores no
    ``files``, so a check built on the list would never find the file and
    never refuse. Measured on mark 79609fc7 (2026-12-02): a ``spec`` record
    opened over 40 to 200 paths holds no ``files``, and with the statement
    put back 40 paths made a 2,996-byte record and 60 a 4,376-byte one,
    both against the 4,000-byte cap."""
    row = _spec_table("flag-checks.toml")["F-APPROVE"]
    reads = row["reads"]
    assert "specs/architecture/toolchain.toml" in reads
    assert "among the decision's `files`" not in reads
