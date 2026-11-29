"""``vsdd story new-fix`` (plan widen/wave-3/delivery-governed.md 3.5, D8
to D10, 5.1, 5.2; tests ``nf``; Q9, Q10). The sweep source of N9 and the
verdict source of N4 stand in as the one patched attribute of the module
that reads them; the wave gate's ``fix_units`` runs for real.
"""

from __future__ import annotations

import pytest

from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready

STORY = fx.STORY


def _survey_problems(out: dict) -> list:
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    return validate(out, schema_of("survey"), _registry())


def _new(root, run: str, **kw):
    from vsdd.delivery.newfix import new_fix

    return new_fix(root, run_id=run, **kw)


# ----------------------------------------------------------------- the modes ---


def test_wave_serves_blocking_findings(tmp_path, monkeypatch):
    """1.4 row 6, D9: the blocking findings of the wave verdict, one story
    each, admitted; ``fixes`` the finding's key."""
    gf.rebuilt_with(monkeypatch, workflow="wave", blocking=[
        gf.finding("wave:1:code:a"), gf.finding("wave:1:code:b", owner="devops"),
    ])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    out = _new(ns, run, wave="W-01", round_number=2)
    assert out["ok"] and out["error"] == ""
    assert not _survey_problems(out), _survey_problems(out)
    assert out["workflow"] == "wave" and out["subject"] == "W-01" and out["run_id"] == run
    assert [unit["fixes"] for unit in out["units"]] == [["wave:1:code:a"],
                                                       ["wave:1:code:b"]]
    assert out["units"][0]["kind"] == "fix"
    assert out["units"][1]["kind"] == "chore"  # the devops finding's kind
    assert out["cycle"] == "c-1"


def test_verify_serves_the_verify_verdict(tmp_path, monkeypatch):
    """D8: ``--verify`` is the run's workflow; the origin names the round."""
    gf.rebuilt_with(monkeypatch, workflow="verify", blocking=[
        gf.finding("verify:1:code:a"),
    ])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="verify")
    out = _new(ns, run, verify=True, round_number=1)
    assert out["ok"] and out["workflow"] == "verify"
    assert len(out["units"]) == 1
    unit = out["units"][0]
    text = gf.story_file(ns, unit["id"]).read_text(encoding="utf-8")
    assert "Fix verify:r1 integration findings" in text


def test_maintain_serves_the_measured_sweeps(tmp_path, monkeypatch):
    """D9: the fixable findings of the run's sweep step records, then of the
    measured sweeps (N9 stood in)."""
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": [gf.finding("audit:1", owner="devops")], "fixable": ["audit:1"],
    }])
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain", cycle="")
    out = _new(ns, run, maintain=True)
    assert out["ok"], out["error"]
    assert len(out["units"]) == 1 and out["units"][0]["kind"] == "chore"
    assert out["cycle"] == "c-1"  # the run's cycle records the join (Q9)


def test_again_writes_nothing_new(tmp_path, monkeypatch):
    """5.2 (nf::again): a second call finds the stories again and admits
    them, never written twice."""
    gf.rebuilt_with(monkeypatch, workflow="wave", blocking=[gf.finding("wave:1:code:a")])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    first = _new(ns, run, wave="W-01", round_number=2)
    assert len(first["units"]) == 1
    second = _new(ns, run, wave="W-01", round_number=2)
    assert len(second["units"]) == 1
    assert second["units"][0]["id"] == first["units"][0]["id"]


# ------------------------------------------------------------ kinds, criteria ---


def test_kind_table(tmp_path):
    """Q10: the kind of every owner of finding.schema.json, over the shipped
    table; a row added for a new agent changes the answer with no code."""
    from vsdd.delivery.newfix import kind_of

    assert kind_of({"owner": "implementer"}) == "fix"
    assert kind_of({"owner": "test-writer"}) == "fix"
    assert kind_of({"owner": "technical-writer"}) == "docs"
    assert kind_of({"owner": "devops"}) == "chore"
    assert kind_of({"owner": "verifier"}) == "harness"
    for owner in ("product-owner", "architect", "ux-designer", "story-writer",
                  "codebase-analyzer", "demo-recorder"):
        assert kind_of({"owner": owner}) is None, owner
    assert kind_of({"owner": "product-owner", "category": "holdout"}) == "fix"


def test_criteria_the_expected_else_the_title(tmp_path, monkeypatch):
    """Q10: a finding that names a command gets ``commands.<c>``; any other
    its ``expected``, else its ``title``, on one line; the regression test
    only for a kind whose row has red_gate; no criterion ever names an
    empty command."""
    finding_no_check = gf.finding("wave:1:docs:a", owner="technical-writer",
                                  expected="the proof of VP-012\n  passes,  spaced")
    finding_title = gf.finding("wave:1:docs:b", owner="technical-writer")
    finding_title["expected"] = ""
    finding_check = gf.finding("wave:1:fix:c", owner="implementer")
    finding_check["_check"] = "suite"
    gf.rebuilt_with(monkeypatch, workflow="wave",
                    blocking=[finding_no_check, finding_title, finding_check])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    out = _new(ns, run, wave="W-01", round_number=2)
    assert out["ok"]
    texts = []
    for unit in out["units"]:
        text = gf.story_file(ns, unit["id"]).read_text(encoding="utf-8")
        texts.append((unit["kind"], text))
    docs = [text for kind, text in texts if kind == "docs"]
    fixes = [text for kind, text in texts if kind == "fix"]
    assert any("the proof of VP-012 passes, spaced" in text for text in docs)  # one line
    assert any("the defect wave:1:docs:b" in text for text in docs)
    assert any("`commands.test` passes" in text for text in fixes)  # the named check
    for _kind, text in texts:
        assert "commands. passes" not in text  # no empty command
    for _kind, text in texts:
        if "kind: docs" in text:
            assert "A regression test keeps the defect" not in text  # docs: red_gate false


def test_path_table(tmp_path, monkeypatch):
    """3.5 on each path, against the schemas (nf::path_table): the served
    and the refused answers are the survey object the relay reads, whole."""
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": [gf.finding("audit:1", owner="devops")], "fixable": ["audit:1"],
    }])
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain")
    out = _new(ns, run, maintain=True)
    assert not _survey_problems(out), _survey_problems(out)
    assert out["ok"] and out["units"] and out["cycle"] == "c-1"

    unknown = _new(ns, "r-unknown", maintain=True)
    assert not _survey_problems(unknown), _survey_problems(unknown)
    assert unknown["ok"] is False and unknown["units"] == []


# -------------------------------------------------------------- the refusals ---


def test_refusals_name_the_cause(tmp_path, monkeypatch):
    """3.5: the run unknown, ended, of another workflow; no mode or two; an
    unsafe id; --round absent."""
    from vsdd.cli.dispatch import Refuse
    from vsdd.delivery.cmd_story_new_fix import _positive
    from vsdd.state.runs import run_end

    ns = story_ready.make_project(tmp_path)
    out = _new(ns, "r-unknown", wave="W-01", round_number=1)
    assert not out["ok"] and "r-unknown" in out["error"]
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    out = _new(ns, run, wave="W-02", round_number=1)  # another subject
    assert not out["ok"] and "W-02" in out["error"]
    out = _new(ns, run, verify=True, round_number=1)  # another workflow
    assert not out["ok"] and "verify" in out["error"]
    run_end(ns, run)
    out = _new(ns, run, wave="W-01", round_number=1)  # ended
    assert not out["ok"] and "ended" in out["error"]
    with pytest.raises(Refuse):
        _positive(0)
    with pytest.raises(Refuse):
        _positive("x")


def test_report_only_beside_another_cycle(tmp_path, monkeypatch):
    """D10: ``--maintain`` beside an open cycle of another kind is
    report-only: refused with the line, nothing written."""
    gf.rebuilt_with(monkeypatch, workflow="maintain", blocking=[])
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": [gf.finding("audit:1", owner="devops")], "fixable": ["audit:1"],
    }])
    ns = story_ready.make_project(tmp_path)  # the project's product cycle is open
    run = gf.make_run(ns, workflow="maintain")
    out = _new(ns, run, maintain=True)
    assert not out["ok"]
    assert out["error"] == "cycle c-1 is open: maintain is report-only until it closes"
    assert out["units"] == []


def test_no_sweep_source_refuses(tmp_path, monkeypatch):
    """N9 (nf::no_sweep_source): without the sweep source the measured
    sweeps cannot be read, and the command refuses — also when the run's own
    step records hold servable findings (5.1, WR-delivery-governed-6): a
    source line refuses the whole command, nothing is written. The provider
    is made absent here by patching the one attribute, so the test holds
    with gate-sweep on the tree too."""
    from vsdd.delivery import newfix

    def absent():
        raise ImportError("gate-sweep is not on the tree")

    monkeypatch.setattr(newfix, "_sweep_data", absent)
    ns = story_ready.make_project(tmp_path)
    gf.close_cycle(ns)  # no open cycle: the creation path is reachable
    run = gf.make_run(ns, workflow="maintain", cycle="")
    gf.store_sweep_step(ns, run, "sweep-a", "audit", [gf.finding("audit:1", owner="devops")],
                        ["audit:1"])
    out = _new(ns, run, maintain=True)
    assert not out["ok"]
    assert out["units"] == []  # nothing written
    assert "the measured sweeps cannot be read" in out["error"]


def test_unreadable_sources_answer_ok_false(tmp_path, monkeypatch):
    """5.1 (nf::unreadable): problems in the sources answer ok false, exit
    1, and nothing is written."""
    gf.rebuilt_with(monkeypatch, workflow="wave", blocking=[], problems=["the round is lost"])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    out = _new(ns, run, wave="W-01", round_number=2)
    assert not out["ok"] and out["units"] == []
    assert "the round is lost" in out["error"]


def test_a_corrupt_step_record_answers_ok_false(tmp_path):
    """5.1 (nf::unreadable, WR-delivery-governed-5): a corrupt sweep step
    record is a source that cannot be read: ok false, units [], no story
    file, and exit 1 through ``py/launch.sh cli`` — never the crash exit 2
    a ``StoreCorrupt`` escaping the command would give."""
    import json
    from pathlib import Path

    from tests.unit.test_delivery_governed_cmd import _launch
    from vsdd.state.steps import steps_dir

    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain", cycle="")
    gf.store_sweep_step(ns, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    record = next(steps_dir(ns, run).rglob("*.json"))
    record.write_text("{ not json", encoding="utf-8")

    done, _env = _launch(ns, "story", "new-fix", "--maintain", "--run", run, "--json")
    assert done.returncode == 1, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["ok"] is False and out["units"] == []
    assert not (Path(ns) / ".factory" / "stories" / "E-0").exists()


def test_empty_serves_nothing_but_succeeds(tmp_path, monkeypatch):
    """5.1 (nf::empty): nothing blocks or is fixable: ok true, []."""
    gf.sweep_data_with(monkeypatch, [])
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain")
    out = _new(ns, run, maintain=True)
    assert out["ok"] and out["units"] == [] and out["error"] == ""


def test_nothing_served_answers_ok_false(tmp_path, monkeypatch):
    """3.5: findings exist and none is served: ok false, the lines named."""
    gf.rebuilt_with(monkeypatch, workflow="wave", blocking=[
        gf.finding("wave:1:plan:a", owner="product-owner"),
    ])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject="W-01")
    out = _new(ns, run, wave="W-01", round_number=2)
    assert not out["ok"]
    assert "owner product-owner builds no story kind" in out["error"]


# ------------------------------------------------------------ run_cycle, limit ---


def test_run_cycle_q9(tmp_path):
    """Q9's cases (nf::run_cycle): the record's cycle must be empty,
    ``_standing`` or this value; unsafe ids refuse."""
    import pytest

    from vsdd.state.runs import run_end, run_set
    from vsdd.state.store import StoreRefused

    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="maintain", cycle="", session="s-q9-a",
                      scope="test-q9-a")
    record = run_set(ns, run, cycle="c-9")
    assert record["cycle"] == "c-9"
    record = run_set(ns, run, cycle="c-9")  # the same value again: unchanged
    assert record["cycle"] == "c-9"
    run_end(ns, run)
    standing = gf.make_run(ns, workflow="maintain", cycle="_standing",
                           session="s-q9-b", scope="test-q9-b")
    record = run_set(ns, standing, cycle="c-8")
    assert record["cycle"] == "c-8"  # a standing run may join maintenance
    run_end(ns, standing)
    other = gf.make_run(ns, workflow="maintain", cycle="", session="s-q9-c",
                        scope="test-q9-c")
    run_set(ns, other, cycle="c-7")
    with pytest.raises(StoreRefused):
        run_set(ns, other, cycle="c-8")  # a run of another cycle: refused
    with pytest.raises(StoreRefused) as excinfo:
        run_set(ns, other, cycle="../x")
    assert excinfo.value.code == "unsafe_id"


def test_limit_ten_per_run(tmp_path, monkeypatch):
    """D9 (nf::limit): 0, 1, 10, 11 fixable findings give 0, 1, 10, 10
    stories; a second call after ten, none new."""
    gf.sweep_data_with(monkeypatch, [])
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain")
    assert _new(ns, run, maintain=True)["units"] == []

    for count, served in ((1, 1), (10, 10), (11, 10)):
        gf.sweep_data_with(monkeypatch, [{
            "sweep": "audit", "run": run, "sha": "0" * 40, "truncated": False,
            "findings": [gf.finding(f"audit:{count}:{i}", owner="devops")
                         for i in range(count)],
            "fixable": [f"audit:{count}:{i}" for i in range(count)],
        }])
        ns2 = story_ready.make_project(tmp_path / f"w{count}")
        gf.set_cycle_kind(ns2, "maintenance")
        run2 = gf.make_run(ns2, workflow="maintain")
        out = _new(ns2, run2, maintain=True)
        assert out["ok"], out["error"]
        assert len(out["units"]) == served, (count, served, len(out["units"]))

    # a second call after ten: the ten stories the run admitted are served
    # again — the relay never loses them (3.5 row 1, WR-delivery-governed-7)
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": run, "sha": "0" * 40, "truncated": False,
        "findings": [gf.finding(f"audit:first:{i}", owner="devops") for i in range(10)],
        "fixable": [f"audit:first:{i}" for i in range(10)],
    }])
    ten = _new(ns, run, maintain=True)
    assert ten["ok"] and len(ten["units"]) == 10
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": run, "sha": "0" * 40, "truncated": False,
        "findings": [gf.finding(f"audit:first:{i}", owner="devops") for i in range(10)]
        + [gf.finding(f"audit:new:{i}", owner="devops") for i in range(2)],
        "fixable": [f"audit:first:{i}" for i in range(10)]
        + [f"audit:new:{i}" for i in range(2)],
    }])
    second = _new(ns, run, maintain=True)
    assert second["ok"], second["error"]
    assert len(second["units"]) == 10  # the ten found again
    first_ids = sorted(one["id"] for one in ten["units"])
    assert sorted(one["id"] for one in second["units"]) == first_ids
    assert "audit:new:0" in second["error"] and "audit:new:1" in second["error"]
    assert "maintain.fixes_per_run" in second["error"]  # the two new are at the limit


def test_kill_points_hold_one_of_each(tmp_path, monkeypatch):
    """5.2 (nf::kill_points): a raise at each write and the call run again:
    one request, one cycle, each story once."""
    from vsdd.delivery import newfix

    findings = [gf.finding("audit:1", owner="devops"), gf.finding("audit:2", owner="devops")]
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": findings, "fixable": ["audit:1", "audit:2"],
    }])
    ns = story_ready.make_project(tmp_path)
    gf.close_cycle(ns)  # the maintenance cycle is created, not joined
    run = gf.make_run(ns, workflow="maintain", cycle="")
    real_new = newfix.requests_new if hasattr(newfix, "requests_new") else None
    for point in ("request", "cycle", "run_cycle"):
        real_point = newfix._point

        def raiser(name, _real=real_point, _point=point):
            _real(name)
            if name == _point:
                raise RuntimeError(f"killed at {_point}")

        saved = newfix._point
        newfix._point = raiser
        try:
            with pytest.raises(RuntimeError):
                _new(ns, run, maintain=True)
        finally:
            newfix._point = saved
    out = _new(ns, run, maintain=True)
    assert out["ok"] and len(out["units"]) == 2
    # exactly one request titled for the run, one maintenance cycle open
    from vsdd.state import cycles, requests

    titled = [one for one in requests.requests_list(ns)
              if one.get("title") == f"Maintenance fixes of run {run}"]
    assert len(titled) == 1
    open_maintenance = [one for one in cycles.cycles_open(ns)
                        if one.get("kind") == "maintenance"]
    assert len(open_maintenance) == 1
    assert out["cycle"] == open_maintenance[0]["id"]
    _ = real_new


def test_kill_mid_serve_serves_the_found_again(tmp_path, monkeypatch):
    """5.2's kill mid-serve (nf::kill_points, WR-delivery-governed-7): a kill
    after some stories were written and admitted, the call run again: the
    found-again stories are served, the cap of ten holds over the writes."""
    from vsdd.gates import fixstories

    findings = [gf.finding(f"audit:{i}", owner="devops") for i in range(11)]
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": findings, "fixable": [one["key"] for one in findings],
    }])
    ns = story_ready.make_project(tmp_path)
    gf.close_cycle(ns)
    run = gf.make_run(ns, workflow="maintain", cycle="")

    real_fix = fixstories.fix_units
    state = {"n": 0}

    def third_writes_then_raises(*args, **kw):
        made = real_fix(*args, **kw)
        state["n"] += 1
        if state["n"] == 3:
            raise RuntimeError("killed mid-serve")
        return made

    monkeypatch.setattr(fixstories, "fix_units", third_writes_then_raises)
    with pytest.raises(RuntimeError):
        _new(ns, run, maintain=True)  # three stories written and admitted
    monkeypatch.setattr(fixstories, "fix_units", real_fix)
    out = _new(ns, run, maintain=True)
    assert out["ok"], out["error"]
    assert len(out["units"]) == 10  # the three found again, seven written
    assert "maintain.fixes_per_run" in out["error"]  # the eleventh at the cap
    again = _new(ns, run, maintain=True)
    assert sorted(one["id"] for one in again["units"]) == \
        sorted(one["id"] for one in out["units"])


def test_severity_tie_orders_by_key(tmp_path, monkeypatch):
    """D9 (nf::severity_tie): the story's criticality is the finding's
    severity; the order is the kind's own: kinds in the ``[[story-kind]]``
    row order, a kind's findings severity, then key — docs before chore in
    the shipped table, the two high chores by key; and the tie inside one
    kind (WR-delivery-governed-9): two devops findings, one low and one
    critical, order severity, then key, though the low key sorts first."""
    from vsdd.state.artifacts import load_artifact

    findings = [
        gf.finding("audit:b", owner="devops", severity="high"),
        gf.finding("audit:a", owner="devops", severity="high"),
        gf.finding("audit:c", owner="technical-writer", severity="critical"),
    ]
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": findings, "fixable": [one["key"] for one in findings],
    }])
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain")
    out = _new(ns, run, maintain=True)
    assert out["ok"]
    # kind-then-severity: the docs story first, then the chores by key
    assert [one["fixes"][0] for one in out["units"]] == ["audit:c", "audit:a", "audit:b"]
    criticalities = {}
    for unit in out["units"]:
        meta = load_artifact(ns, unit["id"]).frontmatter
        criticalities[unit["id"]] = str(meta.get("criticality", ""))
    by_fixes = {tuple(unit["fixes"]): unit["id"] for unit in out["units"]}
    assert criticalities[by_fixes[("audit:c",)]] == "critical"
    assert criticalities[by_fixes[("audit:a",)]] == "high"
    assert criticalities[by_fixes[("audit:b",)]] == "high"

    # the tie inside one kind (WR-delivery-governed-9): one kind, devops
    # (chore), severity low and critical — the critical finding first though
    # its key sorts later; a sort by the key alone orders audit:a first and
    # this case fails
    tied = [
        gf.finding("audit:a", owner="devops", severity="low"),
        gf.finding("audit:b", owner="devops", severity="critical"),
    ]
    gf.sweep_data_with(monkeypatch, [{
        "sweep": "audit", "run": "r", "sha": "0" * 40, "truncated": False,
        "findings": tied, "fixable": [one["key"] for one in tied],
    }])
    tie_ns = story_ready.make_project(tmp_path / "tie")
    gf.set_cycle_kind(tie_ns, "maintenance")
    tie_out = _new(tie_ns, gf.make_run(tie_ns, workflow="maintain"), maintain=True)
    assert tie_out["ok"], tie_out["error"]
    assert [one["fixes"][0] for one in tie_out["units"]] == ["audit:b", "audit:a"]
    tie_criticalities = {}
    for unit in tie_out["units"]:
        meta = load_artifact(tie_ns, unit["id"]).frontmatter
        tie_criticalities[tuple(unit["fixes"])] = str(meta.get("criticality", ""))
    assert tie_criticalities[("audit:b",)] == "critical"
    assert tie_criticalities[("audit:a",)] == "low"
