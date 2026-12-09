"""The round co-final-product-326 (fix-feature-close-packet-C2-1): a
standard feature cycle closes while a hotfix cycle is open, and the
review-verdict hold names the whys its sources could not be read.

Measured on the base 841177c3 (2026-12-08, the standard world of
``test_fix_feature_close_packet.py`` with one clean pass): the verdict at
(workflow ``feature``, subject ``''``) read converged, 1 pass, with the
feature cycle open; after ``cycle_open(kind='hotfix')`` beside it the same
verdict read failed, ``no_result``, and ``verdicts.rebuilt`` named
``no items for spec: vsdd.gates.gate_spec.items returned nothing`` —
``gate_spec.items`` asked the cycle with none named and
``planlib.cycle_of`` refused while several cycles were open — and
``vsdd checkpoint feature --run <the run> --json`` answered exit 1,
``ok`` false, status ``partial``, ``decisions []``, error ``the review
verdict is failed (no_result)``, the feature closure open with no verdict
stored. The hold named no cause: the computed verdict carries no
``problems``, so the hold could not say why. With the cycle the judged
verdicts read, the close's own stage markers still withheld the ``review``
stage: ``row_stages._stages_row`` and ``_other_loops`` read the verdict at
the judged cycle too, or the close does not close.

The world is the landed one (the imported project, the real survey, the
standard route, the dumped records through the real hook runner, the real
checkpoint in process with a scratch HOME). No case starts a session or
reaches a network."""

from __future__ import annotations

import json

from tests.unit.test_fix_feature_close_packet import _feature_world


def _open_hotfix(root) -> str:
    """A hotfix cycle opened beside the standard one: a queued change
    request and ``cycle_open(kind='hotfix')`` — the route ``cycle_open``
    allows beside a standard cycle (a second feature cycle is the one it
    refuses). Answers the hotfix cycle's id."""
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    return str(opened.get("id", ""))


def test_a_standard_feature_cycle_closes_while_a_hotfix_cycle_is_open(
        tmp_path):
    """The standard world, one clean pass, a hotfix cycle opened before the
    checkpoint: the verdict at (workflow ``feature``, subject ``''``) reads
    converged before the hotfix cycle is opened and reads converged with it
    open — the judged cycle named, as the close's own readers name it —
    ``vsdd checkpoint feature --run <the run> --json`` answers exit 0,
    ``ok`` true, status ``needs_human``, decisions ``[spec]``, the closure
    stores the verdict converged, and the close's packet
    (``decisions/spec.md`` of the feature cycle) says so in the judged
    cycle's words. RED ON THE BASE 841177c3: the verdict read failed
    (no_result) with the hotfix cycle open and the checkpoint answered
    exit 1, ``the review verdict is failed (no_result)``."""
    measured: dict = {}

    def before_checkpoint(root, cycle):
        from vsdd.state import verdicts

        measured["before"] = verdicts.verdict(root, "", workflow="feature")
        measured["hotfix"] = _open_hotfix(root)
        measured["after"] = verdicts.verdict(root, "", workflow="feature",
                                             cycle=cycle)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    before = measured["before"]
    assert before["outcome"] == "converged", (before, data)
    assert before["reason"] == "clean" and before["passes"] == 1, before
    after = measured["after"]
    assert after["outcome"] == "converged", (after, data)
    assert after["reason"] == "clean" and after["passes"] == 1, after
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle, "feature", "") or {}
    assert closure.get("state") == "closed", closure
    verdict = closure.get("verdict")
    assert isinstance(verdict, dict), closure
    assert verdict["outcome"] == "converged", closure
    assert verdict["passes"] == 1 and verdict["rounds_used"] == 1, verdict
    # the close's packet: the judged cycle's own words. With
    # ``packet.close_review`` asking the cycle with none named the packet's
    # review lines read 'failed (no_result)' beside the open hotfix cycle
    # while the close itself converged (co-final-product-326-C1-2 part 1).
    packet = (root / ".factory" / "cycles" / cycle / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert "the specification is ready to approve" in packet, packet
    assert "the review converged (clean): 1 pass, 1 round used" in packet, packet
    assert ("the scenario review converged (clean): 1 pass, 1 round used"
            in packet), packet


def test_the_hold_names_the_items_problem(tmp_path):
    """The spec scope's product folder standing as a link (ORCH-961), so
    ``gate_spec.items`` really cannot be read: the close holds and the hold
    line names the whys the rebuilt read gave — ``no items for spec: ...``
    — and not a bare ``failed (no_result)``. RED ON THE BASE 841177c3: the
    hold read ``the review verdict is failed (no_result)`` with no cause,
    the computed verdict carrying no ``problems``."""
    def before_checkpoint(root, cycle):
        specs = root / ".factory" / "specs" / "product"
        aside = specs.parent / "product-aside"
        specs.rename(aside)
        specs.symlink_to("product-aside")

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert "the review verdict is failed" in error, data
    assert "no items for spec:" in error, data
    assert "vsdd.gates.gate_spec.items returned nothing" in error, data


def test_the_hold_blames_no_items_where_the_pass_does_not_count(tmp_path):
    """A hotfix cycle open beside the judged one, and a feature verdict that
    fails for a reason of its own: the product reviewer's pass retried at
    another ``reviewed_sha``, so the pass's two reviewers disagree on what
    they read and the pass does not count. The hold names the verdict and
    no more — ``no items for spec:`` is a false cause here, for the items of
    the judged cycle read fine. RED WITHOUT THE FIX (the break row
    ``c2-1-the-holds-cycle-dropped``): the hold's rebuilt read asked the
    cycle with none named, refused while two cycles were open, and the hold
    blamed the items — ``the review verdict is failed (no_result): no items
    for spec: vsdd.gates.gate_spec.items returned nothing``
    (co-final-product-326-C1-2 part 2)."""
    def before_checkpoint(root, cycle):
        from vsdd.hooks.gitfs import head_sha
        from vsdd.state import steps as steps_store

        hotfix = _open_hotfix(root)
        assert hotfix, cycle
        runs = root / ".factory" / "local" / "runs"
        run_dirs = sorted(one for one in runs.iterdir() if one.is_dir())
        assert len(run_dirs) == 1, run_dirs
        sha = str(head_sha(root))
        # the product reviewer's retry of pass 1: a valid record whose
        # ``reviewed_sha`` disagrees with the architecture reviewer's, so
        # the pass's heads differ and the pass does not count
        retry = {
            "step": {"name": "review-product-l1-p1-retry1",
                     "workflow": "feature", "subject": "", "run":
                     run_dirs[0].name, "pass": 1, "loop": 1, "attempt": 1,
                     "method": "review-specs"},
            "data": {"coverage": [], "findings": [], "claim_checks": [],
                     "reviewed_sha": "0" * 40},
            "status": "done", "head": sha, "summary": "", "gates": [],
        }
        steps_store.store_step(root, retry, "vsdd-factory:adversary", sha)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert "no items for spec:" not in error, data


def test_a_feature_close_with_no_scenario_pass_closes_while_a_hotfix_cycle_is_open(
        tmp_path):
    """The scenario loop skipped (the project holds no scenario file and the
    scenario review has no pass on record), a hotfix cycle opened before the
    checkpoint: the close is judged at the scenario loop's read too, and
    that read asks the judged cycle — the close answers as it answers with
    one cycle, exit 0, ``ok`` true, status ``needs_human``, decisions
    ``[spec]``, and the hold names neither an unreadable scenario read nor
    the next run running the scenario review. RED WITHOUT THE FIX (ruling
    (Y2) of co-final-product-326-r2; the break row
    ``c2-1-the-loop-owed-cycle-dropped``): ``row_stages._loop_owed`` asked
    the cycle with none named, planlib.cycle_of refused while two cycles
    were open, and the checkpoint answered exit 1 with ``the scenarios
    items cannot be read: the scenarios review is owed its end; ... the
    next run runs the scenario review``."""
    def open_hotfix(root, cycle):
        _open_hotfix(root)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        scen_passes=0, before_checkpoint=open_hotfix)
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    error = str(data.get("error", ""))
    assert "the scenarios items cannot be read" not in error, data
    assert "the next run runs the scenario review" not in error, data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle, "feature", "") or {}
    assert closure.get("state") == "closed", closure


def test_a_spec_close_with_one_clean_pass_closes_while_a_hotfix_cycle_is_open(
        tmp_path, monkeypatch):
    """The same read at the spec close (ruling (Y2)): the landed spec
    builder's one clean pass, a hotfix cycle opened before the checkpoint —
    the close answers as with one cycle (exit 0, ``needs_human``,
    ``[spec]``) and the hold blames no unreadable scenario read. RED WITHOUT
    THE FIX (the break row ``c2-1-the-loop-owed-cycle-dropped``): the
    checkpoint answered exit 1 with ``the scenarios items cannot be read``."""
    from tests.unit.test_fix_spec_close_packet import _spec_world

    def open_hotfix(root, run_id):
        _open_hotfix(root)

    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])],
                                   before_checkpoint=open_hotfix)
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    error = str(data.get("error", ""))
    assert "the scenarios items cannot be read" not in error, data


def test_a_source_whose_fourth_parameter_is_not_the_cycle_is_called_with_three(
        monkeypatch):
    """The judged cycle is handed over by name (ORCH-1810): a source with a
    parameter named ``cycle`` takes it by keyword, and a source whose fourth
    parameter is any other option — keyword-only, say — is called with
    three, as the base called it. RED WITHOUT THE FIX (the break row
    ``orch-1810-the-cycle-taken-by-count``): the protocol counted
    parameters and handed four positionals, the stand-in source raised
    ``takes 3 positional arguments but 4 were given`` and its list was not
    taken."""
    import sys
    import types

    from vsdd.state import verdicts

    calls: dict = {}

    def stand_in(project, workflow, subject, *, full=False):
        calls["seen"] = (project, workflow, subject, full)
        return ["stand-in item"]

    module = types.ModuleType("test_co_final_product_326_stand_in_source")
    module.items = stand_in
    monkeypatch.setitem(sys.modules, "test_co_final_product_326_stand_in_source",
                        module)
    monkeypatch.setattr(verdicts, "ITEM_SOURCES",
                        (("spec", "test_co_final_product_326_stand_in_source",
                          "items"),))
    values, problems = verdicts._items_from_sources(object(), "spec", "")
    assert values == ["stand-in item"], (values, problems)
    assert problems == [], problems
    assert calls["seen"][3] is False, calls


def test_a_source_taking_the_cycle_has_it_handed_by_keyword(monkeypatch):
    """The judged cycle crosses to a source by keyword, by name (ORCH-1810,
    ruling (Y4)): ``_items_from_sources`` calls a source that takes
    ``cycle`` with ``cycle=<the judged cycle>``, so the cycle is read even
    by a source whose ``cycle`` parameter is keyword-only. RED WITHOUT THE
    FIX (the break row ``r2-c1-1-the-cycle-handed-by-position``): the cycle
    was handed by position, the keyword-only source raised ``takes 3
    positional arguments but 4 were given`` and its list was not taken —
    the base read of the verdict lost the source's items."""
    import sys
    import types

    from vsdd.state import verdicts

    calls: dict = {}

    def kw(project, workflow, subject, *, cycle=""):
        calls["cycle"] = cycle
        return ["kw item"]

    module = types.ModuleType("test_co_final_product_326_kw_source")
    module.items = kw
    monkeypatch.setitem(sys.modules, "test_co_final_product_326_kw_source",
                        module)
    monkeypatch.setattr(verdicts, "ITEM_SOURCES",
                        (("spec", "test_co_final_product_326_kw_source",
                          "items"),))
    values, problems = verdicts._items_from_sources(object(), "spec", "",
                                                    "c-1")
    assert values == ["kw item"], (values, problems)
    assert problems == [], problems
    assert calls["cycle"] == "c-1", calls


def test_the_plan_close_closes_while_a_hotfix_cycle_is_open(tmp_path,
                                                           monkeypatch):
    """The plan checkpoint of a standard cycle with two clean review passes,
    a hotfix cycle opened before the checkpoint: the plan row's items source
    reads the judged cycle — the plan close answers as with one cycle, exit
    0, ``ok`` true, the decision ``plan``. RED WITHOUT THE FIX (ORCH-1809;
    the break row ``orch-1809-the-plan-rows-cycle-dropped``): the source
    read ``the one open cycle``, answered ``None`` with two cycles open, and
    the checkpoint answered exit 1, ``the review verdict is failed
    (no_result): no items for plan: vsdd.gates.gate_plan.items returned
    nothing``. Played as the landed plan closes play it (the real checkpoint
    in process, a real cycle, a real run, real review passes, the plan
    gate's evidence a stand-in)."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-326",
                   subject="", request="")
    head = head_sha(root)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[], method="review-stories",
                          coverage=[{"item": story, "state": "checked",
                                     "note": "ok"}]),
            "vsdd-factory:adversary", head)
    _open_hotfix(root)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"],
                              "--json")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["plan"], data


def test_the_plan_items_read_answers_none_for_a_cycle_without_a_record(
        tmp_path):
    """The plan row's named-cycle read, judged on its own (ORCH-1809,
    ruling (Y3): ``None`` where it cannot be read): a named cycle whose
    record cannot be read answers ``None`` — never an empty list, which
    would read as a readable perimeter owing no items and judge a plan
    verdict over nothing. RED WITHOUT THE FIX (the break row
    ``r2-c1-1-the-plan-guards-named-cycle-condition-flipped``): the guard's
    condition was flipped, the read walked the record-less cycle and
    answered ``[]`` where the fix answers ``None``."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from vsdd.gates import gate_plan
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run_open(root, workflow="plan", cycle=cycle, session="s-326",
             subject="", request="")
    assert gate_plan.items(root, "plan", "", cycle="c-no-such") is None
    assert gate_plan.items(root, "plan", "", cycle=cycle) == sorted([story])


def test_an_ingest_close_closes_while_a_hotfix_cycle_is_open(tmp_path):
    """The project ingest (the landed ingest builder's own world), a hotfix
    cycle opened before the checkpoint: the ingest close answers as with no
    hotfix — exit 0, ``ok`` true, status ``needs_human``, decisions
    ``[spec]``. The ingest's own cycle is ``_standing``, so the hotfix is
    the one open cycle and no read may take its items for the standing
    close's verdict. RED WITHOUT THE FIX (ORCH-1812; the report's
    eighteenth mutant, the break row
    ``orch-1812-m18-the-one-open-cycle-taken-where-it-succeeds``): the
    items read took the one open cycle wherever the read with none named
    succeeded, the hotfix cycle's items stood for the standing close's, and
    the close was held ``the review verdict is failed (no_result)``."""
    def open_hotfix(root, run_id):
        _open_hotfix(root)

    root, code, data = _ingest_close_world(tmp_path, open_hotfix)
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    # the close's own words in the closure: the verdict stored for the
    # standing ingest is the judged close's converged one, not the hotfix's
    from vsdd.state.cycles import closure_read

    stored = (closure_read(root, "_standing", "ingest") or {}).get("verdict")
    assert isinstance(stored, dict), data
    assert stored.get("outcome") == "converged", stored


def _ingest_close_world(tmp_path, before_checkpoint=None):
    """A real project ingest closed on needs_human (the body of the landed
    builder ``test_fix_spec_close_packet._ingest_world``, with a
    ``before_checkpoint(root, run_id)`` before the real checkpoint): the
    coverage gate measured passing, the report's synthesis stored, and two
    clean passes stored as the review loop's adversary records."""
    from tests.unit import baseline_project
    from tests.unit import survey_plan_project as spp
    from tests.unit.test_fix_spec_close_packet import FIXTURES, _review
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(
        (FIXTURES / "toolchain-commands.toml").read_text(encoding="utf-8"),
        encoding="utf-8")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--guidance-uri",
                              "packet", "--wait", "60", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, f"the real survey failed: {out}\n{err}"
    run_id = json.loads(out)["run_id"]
    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]
    steps_store.store_step(root, {
        "step": {"run": run_id, "workflow": "ingest", "name": "synthesis",
                 "subject": "", "method": "ingest-synthesis", "attempt": 1},
        "status": "done", "summary": "the recovered shape", "head": head,
        "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run_id, head, workflow="ingest", pass_=pass_,
                          findings=[], coverage=[]),
            "vsdd-factory:adversary", head)
    if before_checkpoint is not None:
        before_checkpoint(root, run_id)
    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert out.strip(), (code, err)
    return root, code, json.loads(out)


def _stamp_closed(root, cycle) -> None:
    """The hand-made world of ORCH-1811: the judged cycle's record stamped
    ``closed`` with the cycle's run still standing (a kill inside
    ``cycle_close`` between its close stamp and the pruning of the runs
    leaves this world until the next cycle_close finishes the order)."""
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.store import now as now_stamp

    record = cycle_read(root, cycle)
    assert record is not None, cycle
    record["closed"] = now_stamp()
    cycle_write(root, record)


def test_a_closed_judged_cycle_holds_its_checkpoint(tmp_path):
    """ORCH-1811, the hand-made world, the judged cycle's record stamped
    ``closed`` before the checkpoint and no other cycle open: the
    checkpoint is held as on the base — exit 1, ``ok`` false, the hold's
    own sentence ``the review verdict is failed (no_result): no items for
    spec: ... returned nothing`` — where the mark without the closed-cycle
    answer let it through (exit 0, the closure closed, the verdict
    converged). RED WITHOUT THE FIX (the break row
    ``orch-1811-the-closed-cycle-read-as-open``): the closed cycle's items
    were read and the close went through."""
    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=_stamp_closed)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert ("no items for spec: vsdd.gates.gate_spec.items returned nothing"
            in error), data


def test_a_closed_judged_cycle_with_a_hotfix_beside_holds_too(tmp_path):
    """ORCH-1811, the careful direction: the judged cycle's record stamped
    ``closed`` and a hotfix cycle open beside it — the base let the
    checkpoint through there by the other cycle's items, and the closed
    judged cycle is held too. RED WITHOUT THE FIX (the break row
    ``orch-1811-the-closed-cycle-read-as-open``)."""
    def stamp_and_open(root, cycle):
        _stamp_closed(root, cycle)
        _open_hotfix(root)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=stamp_and_open)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data


def test_a_closed_judged_cycle_holds_the_plan_checkpoint(tmp_path, monkeypatch):
    """ORCH-1811 at the plan row (ruling (Y6) with (Y3)): the plan close's
    judged cycle stamped ``closed`` before the checkpoint — the plan
    checkpoint is held, ``no items for plan: vsdd.gates.gate_plan.items
    returned nothing`` behind the failed verdict. RED WITHOUT THE FIX (the
    break row ``orch-1811-the-plan-rows-closed-cycle-read-as-open``)."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-326",
                   subject="", request="")
    head = head_sha(root)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[], method="review-stories",
                          coverage=[{"item": story, "state": "checked",
                                     "note": "ok"}]),
            "vsdd-factory:adversary", head)
    _stamp_closed(root, cycle)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"],
                              "--json")
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert ("no items for plan: vsdd.gates.gate_plan.items returned nothing"
            in error), data


def _product_finding() -> list:
    """The product reviewer's blocking finding, the landed one."""
    from tests.unit.test_fix_feature_close_packet import (
        PRODUCT_KEY,
        PRODUCT_TITLE,
        _finding,
    )

    return [_finding(PRODUCT_KEY, PRODUCT_TITLE)]


def _product_story_finding(story: str) -> dict:
    """The plan reviewer's blocking finding, keyed at the story."""
    from tests.unit.test_fix_feature_close_packet import _finding

    return _finding(story, "The story names no acceptance criterion")


def _later_stamp(root) -> str:
    """The judged runs' latest start, a whole second on (ORCH-993): the
    second cycle's run is opened at this stamp, never by a sleep."""
    from datetime import datetime, timezone

    from vsdd.state.runs import runs_list
    from vsdd.state.store import parse_time

    latest = max(
        (parse_time(str(record.get("start", "") or ""))
         for record in runs_list(root)),
        default=0.0,
    )
    return datetime.fromtimestamp(latest + 1.0, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _store_copies(root, run_id: str, *, pass_no: int, blocking: bool,
                  judged_only: bool = False) -> None:
    """The judged cycle's own pass-1 review records stored again under
    ``run_id`` — clean, or with the product reviewer's blocking finding —
    each covering the judged cycle's items by its copied coverage. With
    ``judged_only`` the copies come from the earliest run's records alone
    (a copy taken beside runs that hold copies of their own)."""
    from tests.unit.test_fix_feature_close_packet import (
        PRODUCT_KEY,
        PRODUCT_TITLE,
        _finding,
    )
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import runs_list

    sha = str(head_sha(root))
    records = steps_store.steps_list(root, workflow="feature", subject="")
    if judged_only:
        starts = {str(one.get("id", "")): str(one.get("start", "") or "")
                  for one in runs_list(root)}
        first = min(set(starts.values()) or {""}, default="")
        records = [one for one in records
                   if starts.get(str((one.get("step") or {}).get("run", "") or ""))
                   == first]
    for rec in records:
        step = dict(rec.get("step") or {})
        name = str(step.get("name", ""))
        if (not name.startswith("review-") or step.get("pass") != 1
                or "retry" in name):
            continue
        new = {"step": step,
               "data": json.loads(json.dumps(rec.get("data") or {})),
               "status": "done", "head": sha, "summary": "", "gates": []}
        new["step"]["run"] = run_id
        new["step"]["pass"] = pass_no
        new["step"]["name"] = name.replace("-p1", f"-p{pass_no}")
        new["data"]["findings"] = (
            [_finding(PRODUCT_KEY, PRODUCT_TITLE)]
            if blocking and "-product-" in name else [])
        agent = (rec.get("agent_type") or rec.get("agent")
                 or (rec.get("origin") or {}).get("agent_type")
                 or "vsdd-factory:adversary")
        steps_store.store_step(root, new, str(agent), sha)


def _hotfix_run(root, hotfix: str) -> str:
    """The hotfix cycle's feature run, opened a whole second after every run
    that stands (a stamp, never a sleep: ORCH-993). Answers its run id."""
    from vsdd.state.runs import run_open

    run = run_open(root, workflow="feature", cycle=hotfix,
                   session="s-326r3-hotfix", subject="", request="",
                   now=_later_stamp(root))
    return str(run["id"])


def test_a_second_cycle_clean_pass_holds_the_judged_review(tmp_path):
    """ORCH-1906, (T3)(i): the judged review holds a blocking finding in its
    one pass and a hotfix cycle's later feature run holds the two reviewers'
    clean records covering the judged items — the close is held, the base's
    sentence. RED WITHOUT THE FIX (the break row
    ``orch-1906-the-records-of-another-cycle-read-again``): the verdict read
    the hotfix run's records, the close went through (exit 0) and the
    packet's line said ``the review converged (clean): 1 pass, 2 rounds
    used``."""
    measured: dict = {}

    def before_checkpoint(root, cycle):
        from vsdd.state import verdicts

        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=1, blocking=False)
        measured["run"] = run
        read = verdicts.verdict(root, "", workflow="feature", cycle=cycle)
        measured["verdict"] = [read.get("outcome"), read.get("reason"),
                               read.get("passes")]

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert measured["verdict"][0] == "failed", measured
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_read

    rebuilt = verdicts.rebuilt(root, "", workflow="feature", cycle=cycle)
    skipped = [one for one in rebuilt["skipped"]
               if one["why"] == "cycle" and one["run"] == measured["run"]]
    assert skipped, rebuilt["skipped"]
    closure = closure_read(root, cycle, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_a_second_cycle_later_clean_pass_holds_the_judged_review(tmp_path):
    """ORCH-1906, (T3)(i) as pass 2: the hotfix cycle's clean records stored
    as its second pass read the same — the judged review with its blocking
    finding holds. RED WITHOUT THE FIX (the same break row): the close went
    through (exit 0) over the hotfix run's records."""
    def before_checkpoint(root, cycle):
        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=2, blocking=False)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data


def test_a_capped_judged_review_says_blocked_cap_beside_a_second_cycle(
        tmp_path):
    """ORCH-1906, (T3)(i) capped: the judged review stopped at its cap with
    a finding open and the hotfix cycle's later run holds a clean fourth
    pass — the packet a person decides on says the judged review's own
    words, ``the review blocked (cap): 3 passes, 3 rounds used``, where it
    said ``the review converged (clean): 1 pass, 4 rounds used`` without the
    fix (the break row
    ``orch-1906-the-records-of-another-cycle-read-again``). The one-cycle
    twin answers exit 0, needs_human, the decision spec, the verdict
    blocked at the cap."""
    def before_checkpoint(root, cycle):
        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=4, blocking=False)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[], own_passes=3,
        before_checkpoint=before_checkpoint)
    # the one-cycle twin of this world answers exit 0, needs_human, the
    # decision spec, the verdict blocked at the cap (the r2 report's kept
    # answers, x-feature-capped's twin): the close goes through and the
    # person decides on the judged review's own words.
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / cycle / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert "the review blocked (cap): 3 passes, 3 rounds used" in packet, (
        packet)
    assert ("the review converged (clean): 1 pass, 4 rounds used"
            not in packet), packet


def test_a_second_cycle_blocking_pass_holds_nothing(tmp_path):
    """ORCH-1906, (T3)(ii), the careful direction: the judged review is
    clean and the hotfix cycle's later run holds a blocking pass — the
    judged cycle closes as it closes alone, for the second cycle's finding
    is not the judged cycle's. RED WITHOUT THE FIX (the break row
    ``orch-1906-the-records-of-another-cycle-read-again``): the verdict read
    the hotfix run's blocking record and the close was held
    ``the review verdict is failed (no_result)``."""
    def before_checkpoint(root, cycle):
        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=2, blocking=True)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    from vsdd.state.cycles import closure_read

    stored = (closure_read(root, cycle, "feature", "") or {}).get("verdict")
    assert isinstance(stored, dict), data
    assert stored.get("outcome") == "converged", stored


def test_a_second_cycle_plan_run_clean_holds_the_judged_plan(tmp_path,
                                                             monkeypatch):
    """ORCH-1906, (T3)(iii): the judged plan review is blocking in both
    passes and the hotfix cycle's later plan run holds one clean pass that
    names the story — the plan checkpoint is held as its one-cycle twin is.
    RED WITHOUT THE FIX (the break row
    ``orch-1906-the-records-of-another-cycle-read-again``): the close went
    through (exit 0, the decision ``plan``)."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-326",
                   subject="", request="")
    head = head_sha(root)
    bad = [_product_story_finding(story)]
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=bad, method="review-stories",
                          coverage=[{"item": story, "state": "checked",
                                     "note": "ok"}]),
            "vsdd-factory:adversary", head)
    hotfix = _open_hotfix(root)
    hotfix_run = run_open(root, workflow="plan", cycle=hotfix,
                          session="s-326r3-plan", subject="", request="",
                          now=_later_stamp(root))
    steps_store.store_step(
        root, _review(hotfix_run["id"], head, workflow="plan", pass_=3,
                      findings=[], method="review-stories",
                      coverage=[{"item": story, "state": "checked",
                                 "note": "ok"}]),
        "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"],
                              "--json")
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data


def test_a_second_cycle_plan_blocking_pass_holds_nothing(tmp_path,
                                                         monkeypatch):
    """ORCH-1906, (T3)(iii), the careful direction: the judged plan review
    is clean in both passes and the hotfix cycle's later plan run holds a
    blocking pass — the judged plan closes as it closes alone. RED WITHOUT
    THE FIX (the break row
    ``orch-1906-the-records-of-another-cycle-read-again``): the hold read
    ``the review verdict is failed (no_result)``."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-326",
                   subject="", request="")
    head = head_sha(root)
    bad = [_product_story_finding(story)]
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[], method="review-stories",
                          coverage=[{"item": story, "state": "checked",
                                     "note": "ok"}]),
            "vsdd-factory:adversary", head)
    hotfix = _open_hotfix(root)
    hotfix_run = run_open(root, workflow="plan", cycle=hotfix,
                          session="s-326r3-plan", subject="", request="",
                          now=_later_stamp(root))
    steps_store.store_step(
        root, _review(hotfix_run["id"], head, workflow="plan", pass_=3,
                      findings=bad, method="review-stories",
                      coverage=[{"item": story, "state": "checked",
                                 "note": "ok"}]),
        "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"],
                              "--json")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["plan"], data


def test_a_second_run_of_the_same_cycle_counts_as_today(tmp_path):
    """ORCH-1906, (T3)(iv) the control: a second run of the SAME cycle with
    a later clean pass converges as it does today — the run record names the
    judged cycle, the scoping keeps it."""
    def before_checkpoint(root, cycle):
        from vsdd.state.runs import run_open

        run = run_open(root, workflow="feature", cycle=cycle,
                       session="s-326r3-again", subject="", request="",
                       now=_later_stamp(root))
        _store_copies(root, str(run["id"]), pass_no=2, blocking=False)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 0, data
    assert data["ok"] is True, data
    from vsdd.state.cycles import closure_read

    stored = (closure_read(root, cycle, "feature", "") or {}).get("verdict")
    assert isinstance(stored, dict), data
    assert stored.get("outcome") == "converged", stored


def test_a_record_of_no_cycle_never_converges_beside_a_second_cycle(tmp_path):
    """ORCH-1906, (T3)'s (N3) arm: the judged review is clean; beside it a
    hotfix cycle's later run holds a clean pass, and one more run — its run
    record written by the store's own ``run_open`` with an empty ``cycle``,
    the schema's ``empty for _standing work`` — holds a clean pass too. The
    record nobody can tell to a cycle is no reason to close: the verdict is
    held, its sentence names the record, and the rebuilt read names it
    skipped with ``cycle``. RED WITHOUT THE FIX (the break row
    ``orch-1906-the-record-of-no-cycle-converges``): the stray pass counted
    and the close went through."""
    hold_words = "cannot be told to the judged cycle"

    def before_checkpoint(root, cycle):
        from vsdd.state.runs import run_open

        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=1, blocking=False)
        stray = run_open(root, workflow="feature", cycle="",
                         session="s-326r3-stray", subject="", request="",
                         now=_later_stamp(root))
        _store_copies(root, str(stray["id"]), pass_no=1, blocking=False,
                      judged_only=True)
        measured["stray"] = str(stray["id"])

    measured: dict = {}
    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert hold_words in error, data
    # the stray run holds the builder's two reviewer records; each is named
    assert error.count(hold_words) == 2, data
    assert "review-product-l1-p1.1" in error, data
    assert "review-architecture-l1-p1.1" in error, data
    from vsdd.state import verdicts

    rebuilt = verdicts.rebuilt(root, "", workflow="feature", cycle=cycle)
    stray_skips = [one for one in rebuilt["skipped"]
                   if one["run"] == measured["stray"] and one["why"] == "cycle"]
    assert stray_skips, rebuilt["skipped"]
    assert rebuilt["verdict"]["outcome"] == "failed", rebuilt["verdict"]


def test_a_record_of_no_cycle_reads_as_today_with_one_cycle(tmp_path):
    """ORCH-1906, (N3)'s one-cycle world: the same stray run record that
    names no cycle, its clean pass stored beside the judged cycle's, and no
    other cycle in the store — the record reads as it reads today, the
    base's read, and the close goes through. GREEN WITHOUT THE FIX, as the
    ruling rules the world (the control of the (N3) arm)."""
    def before_checkpoint(root, cycle):
        from vsdd.state.runs import run_open

        stray = run_open(root, workflow="feature", cycle="",
                         session="s-326r3-stray", subject="", request="",
                         now=_later_stamp(root))
        _store_copies(root, str(stray["id"]), pass_no=1, blocking=False)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def _close_hotfix_with_runs_standing(root, hotfix) -> None:
    """The second cycle's record closed by the store's own writer, its runs
    standing: ``cycle_close`` with the prunes off (``state.prune_closed_cycles``)."""
    from tests.unit._repo import set_keys
    from vsdd.state.cycles import cycle_close

    set_keys(root, "state", prune_closed_cycles=False)
    closed = cycle_close(root, hotfix, version="1.2.1")
    assert closed["state"] == "closed", closed


def test_a_closed_second_cycle_standing_clean_pass_holds(tmp_path):
    """ORCH-1906, the closed cycle's standing runs: the judged review holds
    a blocking finding, the hotfix cycle is closed by the store's own writer
    and its clean pass still stands — the closed cycle's runs are another
    cycle's runs, and the judged cycle is held. RED WITHOUT THE FIX (the
    break row ``orch-1906-the-closed-cycle-runs-read-as-judged``): the
    standing clean pass closed the judged cycle over its own finding."""
    def before_checkpoint(root, cycle):
        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=1, blocking=False)
        _close_hotfix_with_runs_standing(root, hotfix)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data


def test_a_closed_second_cycle_standing_blocking_pass_holds_nothing(
        tmp_path):
    """ORCH-1906, the closed cycle's standing runs, the careful direction:
    the judged review is clean and the closed hotfix cycle's blocking pass
    still stands — the judged cycle closes, for the closed cycle's finding
    is not the judged cycle's. RED WITHOUT THE FIX (the break row
    ``orch-1906-the-closed-cycle-runs-read-as-judged``): the standing
    blocking pass held the judged cycle."""
    def before_checkpoint(root, cycle):
        hotfix = _open_hotfix(root)
        run = _hotfix_run(root, hotfix)
        _store_copies(root, run, pass_no=2, blocking=True)
        _close_hotfix_with_runs_standing(root, hotfix)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=before_checkpoint)
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def _earlier_stamp(root) -> str:
    """The judged runs' earliest start, a whole second before (ORCH-993): a
    run opened at this stamp stands before every run of the store."""
    from datetime import datetime, timezone

    from vsdd.state.runs import runs_list
    from vsdd.state.store import parse_time

    earliest = min(
        (parse_time(str(record.get("start", "") or ""))
         for record in runs_list(root)),
        default=0.0,
    )
    return datetime.fromtimestamp(max(earliest - 1.0, 0.0), tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _judge_run_id(root) -> str:
    """The surveyed run's id: the run the judged records name."""
    from vsdd.state import steps as steps_store

    records = steps_store.steps_list(root, workflow="feature", subject="")
    assert records, "the judged world holds no feature records"
    return str((records[0].get("step") or {}).get("run", ""))


def _id_less_run(root, named_cycle: str) -> None:
    """A hand-made run record whose ``id`` is empty and whose ``cycle``
    names another cycle: the store's own ``run_open`` writes an id of its
    own, and this world wants the record an id-less run leaves (finding
    co-final-product-326-r3-C1-2)."""
    import json

    from vsdd.state.runs import runs_dir

    directory = runs_dir(root) / "id-less"
    directory.mkdir(parents=True, exist_ok=True)
    record = {
        "id": "",
        "workflow": "feature",
        "subject": "",
        "repository": "",
        "cycle": named_cycle,
        "session": "s-326r3-idless",
        "start": _later_stamp(root),
        "agents": 0,
        "parent": "",
        "stories": [],
        "request": "",
        "amendment": False,
        "ended": "",
    }
    (directory / "run.json").write_text(
        json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _settle_waiver(root, cycle: str, key: str, session: str) -> None:
    """One ``waive`` decision settled on ``finding.feature`` in ``cycle``:
    the packet opened and the settlement made, as the person's own command
    settles it."""
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=cycle, kind="finding", subject="feature",
                  packet="# the feature review's findings")
    settle_decision(root, f"finding.feature@{cycle}", "waive",
                    [("key", key)], "the person waives it", session)


def test_an_open_hotfixs_waiver_does_not_close_the_judged_cycle(tmp_path):
    """The waiver read ruled under (N1)'s rule (finding
    co-final-product-326-r3-C1-1): the judged review holds the blocking
    finding ``code:specs:f1`` in its one pass, and the person waives that
    very key on ``finding.feature`` in the hotfix cycle open beside it — an
    open cycle's waiver stands with that cycle, and the judged cycle does
    not close over its own finding: exit 1, the base's sentence. RED WITHOUT
    THE FIX (the break row
    ``r3-c1-1-the-open-cycles-waivers-read-again``): the verdict read the
    open hotfix's decision, the pass read clean and the close went through
    (exit 0, ``needs_human``, the decision ``spec``)."""
    from tests.unit.test_fix_feature_close_packet import PRODUCT_KEY, SESSION
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_read

    def waived(root, cycle):
        hotfix = _open_hotfix(root)
        _settle_waiver(root, hotfix, PRODUCT_KEY, SESSION)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[],
        own_passes=1, before_checkpoint=waived)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    read = verdicts.verdict(root, "", workflow="feature", cycle=cycle)
    assert read.get("outcome") == "failed", read
    closure = closure_read(root, cycle, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_the_judged_cycles_own_waiver_converges_as_today(tmp_path):
    """The waiver read's control: the person waives the blocking key in the
    judged cycle itself — the waiver counts, and the judged cycle closes as
    it closes today (exit 0, ``needs_human``, the decision ``spec``). GREEN
    without the fix; the scoping keeps the judged cycle's own decisions."""
    from tests.unit.test_fix_feature_close_packet import PRODUCT_KEY, SESSION

    def waived(root, cycle):
        _settle_waiver(root, cycle, PRODUCT_KEY, SESSION)

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[],
        own_passes=3, before_checkpoint=waived)
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def test_a_closed_hotfixs_waiver_counts_for_the_judged_cycle(tmp_path):
    """The waiver read's closed cycle: the person waives the blocking key in
    the hotfix cycle and the hotfix closes before the judged cycle's
    checkpoint — the closed cycle's settled waiver speaks for the defect, and
    the judged cycle closes as it closes on the base (exit 0,
    ``needs_human``, the decision ``spec``). Scoping the read to the judged
    cycle's decisions alone would change this answer."""
    from tests.unit.test_fix_feature_close_packet import PRODUCT_KEY, SESSION
    from vsdd.state.cycles import cycle_close

    def waived_closed(root, cycle):
        hotfix = _open_hotfix(root)
        _settle_waiver(root, hotfix, PRODUCT_KEY, SESSION)
        closed = cycle_close(root, hotfix, version="1.2.1")
        assert closed.get("state") == "closed", closed

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=_product_finding(), own_architecture=[],
        own_passes=1, before_checkpoint=waived_closed)
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def test_an_id_less_run_record_names_no_other_cycle(tmp_path):
    """The scope's id-less guard (finding co-final-product-326-r3-C1-2): a
    run record whose ``id`` is empty is no run's record — it does not enter
    the scope's map of run cycles, so the reviewer record whose ``step.run``
    is empty stays a record nobody can tell to a cycle, and beside another
    cycle's run it is skipped and held. The scope is read directly: the
    store's own walk of every run's steps refuses an id-less run's empty
    path segment, so the checkpoint cannot carry this world. RED WITHOUT THE
    FIX (the break row ``r3-c1-2-the-id-less-run-record-reads``): the
    id-less record entered the map, the empty run was told to the hotfix,
    and no hold named the record."""
    from vsdd.state import verdicts
    from vsdd.state.runs import run_open

    root = tmp_path / "scope"
    judged = run_open(root, workflow="feature", cycle="feature-1",
                      session="s-326r3-idless", subject="", request="")
    run_open(root, workflow="feature", cycle="hotfix-1",
             session="s-326r3-idless-hotfix", subject="", request="",
             now=_later_stamp(root))
    _id_less_run(root, "hotfix-1")
    judged_record = {"step": {"run": str(judged["id"]),
                              "name": "review-product-l1-p1", "attempt": 1,
                              "workflow": "feature", "subject": ""},
                     "status": "done", "data": {}}
    stranger = {"step": {"run": "", "name": "review-stranger-l1-p1",
                         "attempt": 1, "workflow": "feature", "subject": ""},
                "status": "done", "data": {}}
    kept, _kept_at, skipped, holds = verdicts._cycle_scope(
        root, [stranger, judged_record], "feature-1")
    assert [str((one.get("step") or {}).get("run", "")) for one in kept] == [
        str(judged["id"])], kept
    assert [one["run"] for one in skipped] == [""], skipped
    assert len(holds) == 1, holds
    assert "review-stranger-l1-p1.1" in holds[0], holds
    assert "cannot be told to the judged cycle" in holds[0], holds


def test_the_skipped_entries_are_ordered_by_the_records_order(tmp_path):
    """The rebuilt read's skipped entries stand in the records' order
    (finding co-final-product-326-r3-C1-2): the cycle scope counts the full
    record list while _classify counts the kept records, so a kept entry's
    index is translated back before the lists merge. The world: a stray run
    without a cycle opened before the judged one and holding its four copied
    records, the hotfix run naming another cycle, and a third, ownerless
    review record under the judged run. RED WITHOUT THE FIX (the break row
    ``r3-c1-2-the-skipped-order-mixed-spaces``): the plain index sort
    interleaved the two spaces and the ownerless entry landed among the
    cycle's."""
    def seed(root, cycle):
        from vsdd.hooks.gitfs import head_sha
        from vsdd.state import steps as steps_store
        from vsdd.state.runs import run_open

        hotfix = _open_hotfix(root)
        _hotfix_run(root, hotfix)
        stray = run_open(root, workflow="feature", cycle="",
                         session="s-326r3-ord", subject="", request="",
                         now=_earlier_stamp(root))
        judged = _judge_run_id(root)
        records = steps_store.steps_list(root, workflow="feature", subject="")
        mine = [one for one in records
                if str((one.get("step") or {}).get("run", "")) == judged
                and str((one.get("step") or {}).get("name", "")).startswith(
                    "review-")
                and (one.get("step") or {}).get("pass") == 1]
        assert len(mine) == 2, records
        for pass_no in (1, 2):
            for one in mine:
                record = json.loads(json.dumps(one))
                record["step"]["run"] = str(stray["id"])
                record["step"]["pass"] = pass_no
                record["step"]["name"] = str(record["step"]["name"]).replace(
                    "-p1", f"-p{pass_no}")
                steps_store.store_step(root, record, "vsdd-factory:adversary",
                                       str(head_sha(root)))
        records = steps_store.steps_list(root, workflow="feature", subject="")
        mine = [one for one in records
                if str((one.get("step") or {}).get("run", "")) == judged
                and str((one.get("step") or {}).get("name", "")).startswith(
                    "review-product-")]
        assert mine, records
        record = json.loads(json.dumps(mine[0]))
        record["step"]["name"] = "review-zed-l1-p1"
        steps_store.store_step(root, record, "vsdd-factory:stranger",
                               str(head_sha(root)))

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        before_checkpoint=seed)
    assert code == 1, data
    from vsdd.state import verdicts

    rebuilt = verdicts.rebuilt(root, "", workflow="feature", cycle=cycle)
    whys = [one["why"] for one in rebuilt["skipped"]
            if one["why"] in ("cycle", "agent_type")]
    assert whys == ["cycle"] * 4 + ["agent_type"], rebuilt["skipped"]
    assert rebuilt["verdict"]["outcome"] == "failed", rebuilt["verdict"]


def test_the_empty_read_carries_the_cycle_skip(tmp_path, monkeypatch):
    """The empty path of the scoped read (finding
    co-final-product-326-r3-C1-3): the judged plan run holds no record, the
    hotfix cycle open beside it names another cycle, and a plan run naming
    no cycle holds one clean pass — the computed verdict is the empty
    ``failed (no_result)``, and the rebuilt read carries the skip and the
    hold instead of computing again over the unscoped records: the skipped
    entry named with ``cycle``, no pass used, the (N3) sentence in the
    problems and in the checkpoint's error. RED WITHOUT THE FIX (the break
    row ``r3-c1-3-the-empty-path-rebuild-lost``): the fallback's read named
    no record, used the stray pass and carried no problems."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_spec_close_packet import _review
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-326r3-empty",
                   subject="", request="")
    head = str(head_sha(root))
    hotfix = _open_hotfix(root)
    _hotfix_run(root, hotfix)
    stray = run_open(root, workflow="plan", cycle="",
                     session="s-326r3-empty-stray", subject="", request="",
                     now=_later_stamp(root))
    steps_store.store_step(
        root, _review(stray["id"], head, workflow="plan", pass_=1,
                      findings=[], method="review-stories",
                      coverage=[{"item": story, "state": "checked",
                                 "note": "ok"}]),
        "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"],
                              "--json")
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert "cannot be told to the judged cycle" in error, data
    from vsdd.state import verdicts

    rebuilt = verdicts.rebuilt(root, "", workflow="plan", cycle=cycle)
    skipped = [one for one in rebuilt["skipped"] if one["why"] == "cycle"]
    assert skipped and skipped[0]["run"] == str(stray["id"]), rebuilt["skipped"]
    assert rebuilt["passes_used"] == 0, rebuilt
    hold = [one for one in rebuilt["problems"]
            if "cannot be told to the judged cycle" in str(one)]
    assert hold, rebuilt["problems"]


def test_a_record_of_no_cycle_holds_a_blocked_cap_close(tmp_path, monkeypatch):
    """The blocked close beside a record nobody can tell to a cycle (finding
    co-final-product-326-r3-C1-3): the judged specification review stopped at
    its cap with its finding open, a hotfix cycle open beside it names
    another cycle, and a spec run naming no cycle holds one clean pass — the
    record never lets the judged cycle through, so the blocked cap that the
    row's rule would close is held instead: exit 1, the hold's sentence
    names the record. RED WITHOUT THE FIX (the break row
    ``r3-c1-3-the-blocked-cap-closes``): the cap close stood and the
    checkpoint answered exit 0, ``needs_human``, the decision ``spec``."""
    from tests.unit.test_fix_spec_close_packet import (
        ITER,
        ITER_TITLE,
        _capped,
        _finding,
        _review,
        _spec_world,
    )
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    def seed(root, run_id):
        hotfix = _open_hotfix(root)
        _hotfix_run(root, hotfix)
        stray = run_open(root, workflow="spec", cycle="",
                         session="s-326r3-spec-stray", subject="", request="",
                         now=_later_stamp(root))
        head = str(head_sha(root))
        live = [one for one in (gate_spec.items(root, "spec", "") or [])
                if isinstance(one, str)]
        coverage = [{"item": one, "state": "checked", "note": "shown"}
                    for one in live]
        steps_store.store_step(
            root, _review(stray["id"], head, workflow="spec", pass_=1,
                          findings=[], coverage=coverage),
            "vsdd-factory:adversary", head)

    root, code, data = _spec_world(
        tmp_path, monkeypatch, _capped(_finding(ITER, ITER_TITLE)),
        before_checkpoint=seed)
    assert code == 1, data
    assert data["ok"] is False, data
    error = str(data.get("error", ""))
    assert error.startswith("the review verdict is failed (no_result)"), data
    assert "cannot be told to the judged cycle" in error, data
