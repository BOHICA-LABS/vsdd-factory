"""The five perimeters of ``vsdd.state.verdicts`` (plan widen wave-2
verdicts-rest.md 3.2, 3.3): the table, the sources, the derived ``used``
(D4) and the measured rows (R7). Story behaviour is held to what the base
computed; every record goes through the real ``store_step``.
"""

from __future__ import annotations

import importlib
import subprocess
from pathlib import Path

import pytest

from vsdd.state import runs, verdicts
from vsdd.state.store import StoreRefused

from . import story_ready, verdicts_rest_fixtures as support

SUBJECT = "S-9.01"

FINDING = {
    "key": "code:a", "title": "t", "severity": "high", "category": "code",
    "scope": "unit", "owner": "implementer",
    "location": {"path": "src/module.py", "line_start": 1, "line_end": 2},
    "spec_ref": "BC-1.00.001", "repro": "", "observed": "o", "expected": "e",
}


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def _ready(tmp_path, story: str = SUBJECT):
    root = story_ready.make_project(tmp_path, story=story)
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / story
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", f"story/{story}", str(tree), base],
        check=True, capture_output=True,
    )
    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess", subject=story)
    return root, tree, base, run["id"]


def test_story_same(tmp_path):
    """Row 4: a story's verdict through the perimeter table is the story
    verdict as built — same outcome, same inputs, the row tied to the names
    the module always carried."""
    row = verdicts.PERIMETERS["story"]
    assert row.workflows == ("story",)
    assert row.methods == verdicts.REVIEW_METHODS
    assert row.arbiter == verdicts.ARBITER
    assert row.fix == "gated" and not row.measured
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT)
    rebuilt = verdicts.rebuilt(root, SUBJECT, workflow="story")
    assert rebuilt["verdict"]["outcome"] == "converged"
    assert rebuilt["verdict"]["reason"] == "clean"
    assert rebuilt["verdict"]["perimeter"] == "story"
    assert rebuilt["chain"] is True
    assert rebuilt["problems"] == []


def _commit(tree) -> str:
    (Path(tree) / "work.txt").write_text("work\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "work")
    return _git(tree, "rev-parse", "HEAD")


def test_table_ties(tmp_path):
    """Every owner of the table is a roster row with an agent file on disk;
    every method is owned by the row the roster gives (no retyped table)."""
    import tomllib

    roster = Path(__file__).resolve().parents[1] / "lint" / "roster.toml"
    agents_dir = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "agents"
    table = tomllib.loads(roster.read_text(encoding="utf-8"))
    roster_names = {
        name.removeprefix("vsdd-factory:") for name in table.get("agents", {})
    }
    owners = set()
    for row in verdicts.PERIMETERS.values():
        if row.arbiter:
            owners.add(row.arbiter[1])
        owners.update(owner for owner, _accounts in row.methods.values())
        if row.scores:
            owners.add(row.scores[1])
    for owner in owners:
        assert owner in roster_names, owner
    for path in agents_dir.glob("*.md"):
        assert path.stem in roster_names, path.name


def test_bad_perimeter(tmp_path):
    """A workflow of no row refuses ``bad_perimeter``; the table's workflows
    all answer."""
    root = story_ready.make_project(tmp_path)
    with pytest.raises(StoreRefused) as exc:
        verdicts.verdict(root, "x", workflow="nosuch")
    assert exc.value.code == "bad_perimeter"
    with pytest.raises(StoreRefused) as exc:
        verdicts.cap_of(root, "nosuch")
    assert exc.value.code == "bad_perimeter"
    with pytest.raises(StoreRefused) as exc:
        verdicts.items(root, "nosuch", "")
    assert exc.value.code == "bad_perimeter"
    assert set(verdicts.WORKFLOW_PERIMETER) == {
        "story", "spec", "feature", "ingest", "plan", "wave", "verify", "multi"
    }


def test_caps(tmp_path):
    """The cap is the row's key of ``[convergence]`` or its own number, with
    the ingest override: plan and ingest 2, story and spec 3, wave and
    release the rounds key."""
    root = story_ready.make_project(tmp_path)
    assert verdicts.cap_of(root, "story") == 3
    assert verdicts.cap_of(root, "spec") == 3
    assert verdicts.cap_of(root, "ingest") == 2
    assert verdicts.cap_of(root, "plan") == 2
    assert verdicts.cap_of(root, "wave") == 3
    assert verdicts.cap_of(root, "verify") == 3
    assert verdicts.cap_of(root, "multi") == 3


def test_items_measured(tmp_path):
    """A measured row has no items: ``items`` answers ``[]`` — not ``None`` —
    for every workflow it serves (R8, LAUNCH-NOTES [2])."""
    root = story_ready.make_project(tmp_path)
    for workflow in ("wave", "verify", "multi"):
        assert verdicts.items(root, workflow, "W-01") == []


def test_paths(tmp_path, monkeypatch):
    """3.3's paths through the store: the empty answer carries no loops and
    keeps its ``problems`` key, and a round source that fails names itself
    there even where nothing is stored (5.1)."""
    root = story_ready.make_project(tmp_path)
    rebuilt = verdicts.rebuilt(root, "S-9.01")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["verdict"]["passes"] == 0
    assert rebuilt["loops"] == []
    assert "problems" in rebuilt and rebuilt["problems"] == []

    # A wave with a broken round source and no records: the why is named.
    table = dict(verdicts.ROUND_SOURCES)
    table["wave"] = ("vsdd.state.not_a_module_of_this_plugin", "review_rounds")
    monkeypatch.setattr(verdicts, "ROUND_SOURCES", table)
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["passes"] == 0
    assert rebuilt["loops"] == []
    assert any("no measured rounds for wave" in p for p in rebuilt["problems"]), rebuilt


def test_summary_patch_id_story_only(tmp_path, monkeypatch):
    """The closure form's ``patch_id`` is a story's: a measured row carries
    ``""`` even where a worktree and a base and a head name a real diff (a
    wave is covered by its rounds). The wave's subject here is story-shaped,
    so the worktree, base and head it would be computed from exist."""
    import subprocess

    root = story_ready.make_project(tmp_path)
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / "S-9.01"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", "story/S-9.01", str(tree), base],
        check=True, capture_output=True,
    )
    # A change in the worktree: head is no longer the base, so the diff from
    # the base has an id to compute.
    (tree / "work.txt").write_text("work\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "wave work")
    head = _git(tree, "rev-parse", "HEAD")
    from vsdd.state.gate_evidence import patch_id

    assert patch_id(tree, base, head), "the test's own premise"

    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="S-9.01")
    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "wave", "S-9.01",
        lambda record: record.setdefault("delivery", {}).update({"base": base, "head": head}),
    )
    support.store_pass(
        root, run["id"], head, "S-9.01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary", name="review-a-l1-p1",
    )
    support.use_rounds(
        monkeypatch,
        [{
            "run": run["id"], "round": 1, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 0, "holdout": {"seed": "", "contracts": {}},
        }],
    )
    closed = verdicts.summary(root, "S-9.01", workflow="wave")
    assert closed is not None and closed["outcome"] == "converged", closed
    assert closed["head"] == head
    assert closed["patch_id"] == ""

    # The story row of the same worktree, base and head computes it.
    story_run = runs.run_open(
        root, workflow="story", cycle="c-1", session="sess", subject="S-9.01"
    )
    cycles.closure_update(
        root, "c-1", "story", "S-9.01",
        lambda record: record.setdefault("delivery", {}).update({"base": base, "head": head}),
    )
    support.store_pass(root, story_run["id"], head, "S-9.01")
    story_closed = verdicts.summary(root, "S-9.01", workflow="story")
    assert story_closed["outcome"] == "converged"
    assert story_closed["patch_id"] == patch_id(tree, base, head)


def _absent_source(monkeypatch, how: str) -> None:
    """R8's three absences, made in process by patching the one thing the
    code reads (STACK-verdicts-rest-1): the shipped row for the perimeter
    (no source), the real module's ``items`` attribute through
    :func:`support.make_absent` (a failed import), or the stand-in answering
    ``None``. Never a whole module in ``sys.modules`` where the real module
    stands; ``monkeypatch`` puts back exactly what was there."""
    if how == "no_source":
        rows = [row for row in verdicts.ITEM_SOURCES if row[0] != "spec"]
        monkeypatch.setattr(verdicts, "ITEM_SOURCES", rows)
    elif how == "failed_import":
        support.make_absent(monkeypatch, "vsdd.gates.gate_spec.items")
    else:
        monkeypatch.setattr(support, "stub_items", lambda *args: None)
        support.use_items(monkeypatch, [], perimeter="spec")


@pytest.mark.parametrize("how", ["no_source", "failed_import", "returns_none"])
def test_no_source(tmp_path, monkeypatch, how):
    """With the item source absent — no source, a failed import or a
    ``None`` (R8) — the loop's passes are not ok and ``problems`` says why.
    The absence is the test's own making, not the tree's (STACK-verdicts-rest-1):
    gate-plan's ``gate_spec.items`` is a real provider here, so resting on its
    absence broke on the first stack that held it."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="SPEC-1")
    support.store_pass(
        root, run["id"], "", "SPEC-1", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary",
    )
    _absent_source(monkeypatch, how)
    rebuilt = verdicts.rebuilt(root, "SPEC-1", workflow="spec")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["verdict"]["reason"] == "no_result"
    assert rebuilt["problems"], rebuilt
    assert rebuilt["problems"][0].startswith("no items for spec:")
    assert verdicts.items(root, "spec", "SPEC-1") is None


def test_real_source_converges(tmp_path):
    """The twin of ``test_no_source`` for the present source (P21): with
    gate-plan's real ``gate_spec.items`` on the tree, the same stored pass
    rebuilds converged, with no problems and the gate's items answer. Skips,
    naming the provider, on a stack that does not hold gate-plan yet
    (STACK-verdicts-rest-1)."""
    if not support.provider("vsdd.gates.gate_spec.items"):
        pytest.skip("gate-plan (P21, vsdd.gates.gate_spec.items) is not on this stack yet")
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="SPEC-1")
    support.store_pass(
        root, run["id"], "", "SPEC-1", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary",
    )
    rebuilt = verdicts.rebuilt(root, "SPEC-1", workflow="spec")
    assert rebuilt["problems"] == [], rebuilt["problems"]
    assert rebuilt["verdict"]["outcome"] == "converged"
    assert rebuilt["verdict"]["reason"] == "clean"
    assert verdicts.items(root, "spec", "SPEC-1") == []


def test_make_absent_module_stops_every_import_form(monkeypatch):
    """The module mask of :func:`support.make_absent` stops every import
    form (STACK-verdicts-rest-1, confirm C1-1): ``importlib.import_module``
    and the ``from <parent> import <module>`` form alike, because the mask
    drops the attribute any earlier import left on the parent — not just the
    ``sys.modules`` entries. ``monkeypatch.undo()`` puts both back."""
    import vsdd.gates.gate_spec as real

    def from_import():
        from vsdd.gates import gate_spec as module

        return module

    support.make_absent(monkeypatch, "vsdd.gates.gate_spec")

    with pytest.raises(ImportError):
        importlib.import_module("vsdd.gates.gate_spec")
    with pytest.raises(ImportError):
        from_import()

    monkeypatch.undo()

    assert importlib.import_module("vsdd.gates.gate_spec") is real
    assert from_import() is real


def test_items_stood_in_converge(tmp_path, monkeypatch):
    """With the source there the same records converge (R8) — the stand-in
    gives the items, the pass accounts for them, and ``problems`` is empty."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="SPEC-1")
    support.store_pass(
        root, run["id"], "", "SPEC-1", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary",
        coverage=[{"item": "specs/core.md", "state": "checked", "note": ""}],
    )
    support.use_items(monkeypatch, ["specs/core.md"])
    rebuilt = verdicts.rebuilt(root, "SPEC-1", workflow="spec")
    assert rebuilt["verdict"]["outcome"] == "converged"
    assert rebuilt["verdict"]["reason"] == "clean"
    assert rebuilt["problems"] == []


def _rebuild_used(records, cap=3):
    rebuilt = verdicts.rebuild(
        records, subject="S-9.01", cap=cap, waived=[], acs=["AC-1"],
        changed=lambda a, b: None,
    )
    return rebuilt["loops"][-1]["input"]["used"]


def _review_record(run, pass_, method="review-story-diff", agent="vsdd-factory:adversary", attempt=1):
    return {
        "step": {"run": run, "workflow": "story", "name": f"review-{pass_}-{method}-{attempt}",
                 "subject": SUBJECT, "attempt": attempt, "method": method,
                 "loop": 1, "pass": pass_},
        "status": "done", "summary": "", "head": "",
        "agent_type": agent,
        "data": {"reviewed_sha": "", "findings": [], "claim_checks": [], "coverage": []},
    }


def _arbitration_record(run, pass_, attempt=1):
    return {
        "step": {"run": run, "workflow": "story", "name": f"arbitrate-{pass_}-{attempt}",
                 "subject": SUBJECT, "attempt": attempt, "method": "arbitrate",
                 "loop": 1, "pass": pass_},
        "status": "done", "summary": "", "head": "",
        "agent_type": "vsdd-factory:architect",
        "data": {"rulings": []},
    }


def test_used(tmp_path):
    """D4, worked: nothing earlier, no arbitration 0; two earlier passes 2;
    arbitration at pass 2 gives 1; at pass 3, 0; at pass 1 with three earlier
    passes 2; at pass 4, 0; a later loop, 0."""
    assert _rebuild_used([_review_record("r1", 1)]) == 0
    assert _rebuild_used(
        [_review_record("r1", 1), _review_record("r1", 2), _review_record("r2", 1)]
    ) == 2
    assert _rebuild_used(
        [_review_record("r1", 1), _review_record("r1", 2), _arbitration_record("r1", 2)]
    ) == 1
    assert _rebuild_used(
        [_review_record("r1", 1), _review_record("r1", 2), _review_record("r1", 3),
         _arbitration_record("r1", 3)]
    ) == 0
    assert _rebuild_used(
        [_review_record("r1", 1), _review_record("r1", 2), _review_record("r1", 3),
         _review_record("r2", 1), _arbitration_record("r2", 1)]
    ) == 2
    assert _rebuild_used(
        [_review_record("r1", 1), _review_record("r1", 2), _review_record("r1", 3),
         _review_record("r2", 4), _arbitration_record("r2", 4)]
    ) == 0
    records = [
        _review_record("r1", 1), _review_record("r1", 2), _arbitration_record("r1", 2)
    ]
    for record in records:
        record["step"]["loop"] = 2
        record["step"]["pass"] = 1
    records[2]["step"]["pass"] = 1
    rebuilt = verdicts.rebuild(
        records, subject=SUBJECT, cap=3, waived=[], acs=["AC-1"], changed=lambda a, b: None
    )
    assert rebuilt["loops"][0]["input"]["used"] == 0


def test_clone_probe(tmp_path):
    """S4R-verdicts-15 part 4: a clone whose closure carries a count, cap 3,
    no earlier record and a dispute ruled not_defect reads converged and
    clean, with rounds_used 3 — and the count survives storing the
    summary."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    # The clone's closure carries a stored count from the hand-off.
    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "story", SUBJECT,
        lambda record: record.update(verdict={"perimeter": "story", "subject": SUBJECT, "head": "", "passes": 1, "rounds_used": 1, "outcome": "converged", "reason": "clean", "blocking": [], "advisory": 0, "deferred": [], "dismissed": 0, "coverage_missing": []}),
    )
    support.store_pass(root, run, head, SUBJECT, findings=[dict(FINDING)])
    support.store_pass(
        root, run, head, SUBJECT, name="fix-i-l1-p1", method="fix-findings",
        agent_type="vsdd-factory:implementer",
        resolutions=[{"key": "code:a", "resolution": "disputed", "commit": "", "note": "b"}],
        gates=[{"gate": "green", "passed": True, "sha": head}],
    )
    support.store_pass(
        root, run, head, SUBJECT, name="review-a-l1-p2", pass_=2,
        checks=[{"key": "code:a", "outcome": "not_resolved"}],
    )
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {
            "step": {"run": run, "workflow": "story", "name": "arbitrate-u-l1",
                     "subject": SUBJECT, "attempt": 1, "method": "arbitrate",
                     "loop": 1, "pass": 2},
            "status": "done", "summary": "", "head": "",
            "data": {"rulings": [{"key": "code:a", "ruling": "not_defect", "reason": "r"}]},
        },
        "vsdd-factory:architect",
        head,
    )
    computed = verdicts.verdict(root, SUBJECT)
    assert computed["outcome"] == "converged" and computed["reason"] == "clean"
    assert computed["rounds_used"] == 3
    assert [entry["key"] for entry in computed["dismissed"]] == ["code:a"]
    stored = verdicts.summary(root, SUBJECT)
    cycles.closure_update(root, "c-1", "story", SUBJECT, lambda record: record.update(verdict=stored))
    after = verdicts.verdict(root, SUBJECT)
    assert after == computed
    assert verdicts.rounds_used(root, SUBJECT) == 3
    # Part 4's "covered": with the story's base recorded, the review lookup
    # answers from the computed verdict — the chain holds and the head is
    # the worktree's (evidence-lookup's review gate).
    cycles.closure_update(
        root, "c-1", "story", SUBJECT,
        lambda record: record.setdefault("delivery", {}).update({"base": base, "head": head}),
    )
    assert verdicts.covering(root, SUBJECT) is not None


def test_rounds_stable(tmp_path):
    """Storing the summary moves no verdict (D4 changes the figure only where
    the arbitration identity carries it)."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT)
    before = (verdicts.verdict(root, SUBJECT), verdicts.summary(root, SUBJECT))
    from vsdd.state import cycles

    cycles.closure_update(root, "c-1", "story", SUBJECT, lambda record: record.update(verdict=before[1]))
    after = (verdicts.verdict(root, SUBJECT), verdicts.summary(root, SUBJECT))
    assert after == before


def test_wave(tmp_path, monkeypatch):
    """R7 through the store: a failed round skips its reviewer records; a
    passed round needs the row's first method, the needs-extra methods and
    the batches scores records; the holdout thresholds join the round's
    seed."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    failed_round = {
        "run": run["id"], "round": 1, "sha": "ccc000000033", "passed": False,
        "findings": [dict(FINDING, key="wave:failed")],
        "needs": {"security": False, "ui": False}, "batches": 0,
        "holdout": {"seed": "", "contracts": {}},
    }
    support.use_rounds(monkeypatch, [failed_round])
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["skipped"] == []
    review = rebuilt["loops"][0]["input"]["passes"][0]["review"]
    # R7: a failed round is reviewed ok with the round's findings and head,
    # so the replay judges the gate's finding.
    assert review["ok"] is True
    assert review["head"] == "ccc000000033"
    assert review["findings"] == [dict(FINDING, key="wave:failed")]
    assert [entry["key"] for entry in rebuilt["verdict"]["blocking"]] == ["wave:failed"]

    # A passed round whose needs are not met by records: not ok.
    passed_round = {
        "run": run["id"], "round": 1, "sha": "ddd000000044", "passed": True,
        "findings": [], "needs": {"security": True, "ui": False}, "batches": 0,
        "holdout": {"seed": "s1", "contracts": {}},
    }
    support.use_rounds(monkeypatch, [passed_round])
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["loops"][0]["input"]["passes"][0]["review"]["ok"] is False

    # The records that meet the needs: the wave's first method, the
    # security-review, and the batches scores records — the holdout scores
    # under the floor build one blocking finding.
    from vsdd.state import steps as steps_store

    head = "ddd000000044"
    support.store_pass(
        root, run["id"], head, "W-01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary",
    )
    support.store_pass(
        root, run["id"], head, "W-01", workflow="wave", method="security-review",
        agent_type="vsdd-factory:security-reviewer", name="review-s-l1-p1",
    )
    steps_store.store_step(
        root,
        {
            "step": {"run": run["id"], "workflow": "wave", "name": "hs-eval-l1-p1",
                     "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "", "head": head,
            "data": {
                "scores": [{"scenario": "HS-001", "satisfaction": 0.25,
                            "must_pass": True, "ran": True}],
                "symptoms": [{"scenario": "HS-001", "observed": "o2", "expected": "e2"}],
            },
        },
        "vsdd-factory:holdout-evaluator",
        head,
    )
    passed_round["batches"] = 1
    passed_round["needs"] = {"security": True, "ui": False}
    support.use_rounds(monkeypatch, [passed_round], workflow="wave")
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert verdict["outcome"] == "failed"
    holdout = [f for f in verdict["blocking"] if f["key"] == "holdout:HS-001"]
    assert holdout, verdict
    assert holdout[0]["scope"] == "integration"
    assert "rotation seed s1" in holdout[0]["repro"]
    assert holdout[0]["observed"] == "o2"

    # R4, implicit, over a two-round run: every pass of the loop but the last
    # carries the implicit fix — the script claims every open finding fixed —
    # and the last pass's input has none (WR-verdicts-rest-11 (1)).
    later = {
        "run": run["id"], "round": 2, "sha": head, "passed": True,
        "findings": [], "needs": {"security": False, "ui": False},
        "batches": 0, "holdout": {"seed": "", "contracts": {}},
    }
    support.use_rounds(monkeypatch, [passed_round, later], workflow="wave")
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    passes = rebuilt["loops"][0]["input"]["passes"]
    assert len(passes) == 2, passes
    assert passes[0]["fix"] == {"ok": True, "resolutions": []}
    assert passes[-1]["fix"] is None


def test_bad_rounds(tmp_path, monkeypatch):
    """A round lacking a key of the promise measures nothing: the passes are
    not ok and ``problems`` names it (5.1)."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    broken = {
        "run": run["id"], "round": 1, "sha": "eee000000055", "passed": True,
        "findings": [], "needs": {"security": False, "ui": False},
        # batches and holdout are missing: not a measurable round
    }
    support.use_rounds(monkeypatch, [broken], workflow="wave")
    support.store_pass(
        root, run["id"], "eee000000055", "W-01", workflow="wave",
        method="review-wave", agent_type="vsdd-factory:adversary",
    )
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["loops"][0]["input"]["passes"][0]["review"]["ok"] is False
    assert any("no measured rounds for wave" in problem for problem in rebuilt["problems"])


def test_scenario_apart(tmp_path):
    """A loop is read by workflow and subject: records of another workflow or
    subject never enter the verdict, through the real stores."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    support.store_pass(
        root, run["id"], "", "S-9.01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary", name="review-wrong-subject",
        findings=[dict(FINDING, key="wrong:subject")],
    )
    other_run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="W-01")
    support.store_pass(
        root, other_run["id"], "", "W-01", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary", name="review-wrong-workflow",
        findings=[dict(FINDING, key="wrong:workflow")],
    )
    assert verdicts.passes_used(root, "W-01", workflow="wave") == 0
    assert verdicts.passes_used(root, "S-9.01", workflow="wave") == 1
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["passes"] == 0
    assert rebuilt["problems"] == []


def test_scores_owner(tmp_path, monkeypatch):
    """R2's owner test: a scores record stored by an agent that is not the
    row's evaluator is skipped with ``agent_type``, and the pass it would
    have fed is not ok (WR-verdicts-rest-5)."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    head = "ddd000000066"
    support.store_pass(
        root, run["id"], head, "W-01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary",
    )
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {
            "step": {"run": run["id"], "workflow": "wave", "name": "hs-eval-l1-p1",
                     "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "", "head": head,
            "data": {
                "scores": [{"scenario": "HS-001", "satisfaction": 0.9,
                            "must_pass": True, "ran": True}],
                "symptoms": [],
            },
        },
        "vsdd-factory:implementer",  # not the row's holdout-evaluator
        head,
    )
    support.use_rounds(
        monkeypatch,
        [{
            "run": run["id"], "round": 1, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 1, "holdout": {"seed": "", "contracts": {}},
        }],
    )
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert {
        "run": run["id"], "step": "hs-eval-l1-p1.1", "why": "agent_type"
    } in rebuilt["skipped"], rebuilt["skipped"]
    review = rebuilt["loops"][0]["input"]["passes"][0]["review"]
    assert review["ok"] is False
    assert rebuilt["verdict"]["outcome"] == "failed"


def test_release_measured(tmp_path, monkeypatch):
    """The release row is measured through ``ROUND_SOURCES`` keyed by the row's
    name: a verify run and a multi run with a stood-in release round and a
    review-system record converge, with no problems (WR-verdicts-rest-C1-1)."""
    for workflow in ("verify", "multi"):
        root = story_ready.make_project(tmp_path / workflow)
        run = runs.run_open(
            root, workflow=workflow, cycle="c-1", session="sess", subject="V-01"
        )
        head = "aaa000000011"
        support.store_pass(
            root, run["id"], head, "V-01", workflow=workflow, method="review-system",
            agent_type="vsdd-factory:adversary",
        )
        support.use_rounds(
            monkeypatch,
            [{
                "run": run["id"], "round": 1, "sha": head, "passed": True,
                "findings": [], "needs": {"security": False, "ui": False},
                "batches": 0, "holdout": {"seed": "", "contracts": {}},
            }],
            workflow=workflow,
        )
        rebuilt = verdicts.rebuilt(root, "V-01", workflow=workflow)
        assert rebuilt["problems"] == [], rebuilt["problems"]
        assert rebuilt["verdict"]["perimeter"] == "release"
        assert rebuilt["verdict"]["outcome"] == "converged", rebuilt["verdict"]


def test_items_source_artifact_error(tmp_path, monkeypatch):
    """A spec source that cannot read its artifact is a problems line, not an
    error (5.1): the loop's passes are not ok and nothing is raised
    (WR-verdicts-rest-11 (4))."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="spec", cycle="c-1", session="sess", subject="SPEC-1")
    support.store_pass(
        root, run["id"], "", "SPEC-1", workflow="spec", method="review-specs",
        agent_type="vsdd-factory:adversary",
    )
    from vsdd.state.artifacts import ArtifactError

    def gone(project, workflow, subject):
        raise ArtifactError("the spec artifact is gone")

    monkeypatch.setattr(support, "stub_items", gone)
    support.use_items(monkeypatch, [], perimeter="spec")
    rebuilt = verdicts.rebuilt(root, "SPEC-1", workflow="spec")
    assert rebuilt["verdict"]["outcome"] == "failed"
    assert rebuilt["verdict"]["reason"] == "no_result"
    assert rebuilt["problems"] == [
        "no items for spec: tests.unit.verdicts_rest_fixtures.stub_items failed"
    ], rebuilt["problems"]
