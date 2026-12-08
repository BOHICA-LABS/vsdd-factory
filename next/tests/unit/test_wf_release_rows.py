"""The release frame's two rows, by hand (widen wave-5 wf-release.md 7, rows
``rw``): the facts' example, the release's published keys, the faults of 5.1,
the real ledger entry, the other frames and the checkpoint row.

The frame itself is ``survey-build``'s: the Ctx objects here are built by hand
against :class:`vsdd.state.surveys.Ctx`, with a ``release`` frame of the same
shape the frame machine builds. Standard library only, plus the shipped
package.
"""

import json
from pathlib import Path

from tests.unit.state_fixtures import make_project
from vsdd.state import cycles, decisions, runs, steps
from vsdd.state.surveys import Ctx, Frame, rows_after

NEXT = Path(__file__).resolve().parents[2]

RELEASE_FRAME = Frame(
    workflow="release", lock=True, options=("retro", "cycle", "repo"),
    preconditions=("cycle_open", "release_approved"), gates=(("release", "ok"),),
    decision="release", module=None,
)
PLAN_FRAME = Frame(
    workflow="plan", lock=True, options=("guidance",), preconditions=("spec_approved",),
    gates=(), decision="spec", module=None,
)

#: The r6 example's aggregate over ``story``, held once so the two facts
#: producers (this file and the scenario's ``facts()``) cannot drift apart:
#: the eight counts are pairwise distinct (3, 9, 6, 1, 2, 4, 5, 7), so a
#: count read under the wrong name fails (WR-wf-release-6).
STORY_ROW = {
    "perimeter": "story", "units": 3, "passes": 9, "rounds": 6, "converged": 1,
    "open": 2, "advisory": 4, "dismissed": 5, "waived": 7,
}
VERIFY_ROW = {
    "perimeter": "verify", "units": 1, "passes": 1, "rounds": 1, "converged": 1,
    "open": 0, "advisory": 0, "dismissed": 0, "waived": 0,
}


def _ctx(root, frame=RELEASE_FRAME, cycle="c-1", output=None, assessed=None):
    ctx = Ctx(root=root, frame=frame, cycle=cycle, subject="", run_id="r-1")
    if output is not None:
        ctx.output = output
    if assessed is not None:
        ctx.assessed = assessed
    return ctx


def _fact_rows():
    found = {name: fn for name, fn in rows_after("survey", "answer")}
    assert "release_facts" in found, sorted(found)
    checkpoint = {name: fn for name, fn in rows_after("checkpoint", "assess")}
    assert "release_published" in checkpoint, sorted(checkpoint)
    return found["release_facts"], checkpoint["release_published"]


def _verdict(perimeter, *, passes, rounds, outcome, advisory=0, dismissed=0, waived=0):
    return {
        "perimeter": perimeter, "head": "h1", "patch_id": "", "passes": passes,
        "rounds_used": rounds, "outcome": outcome, "advisory": advisory,
        "dismissed": dismissed, "waived": waived,
    }


def _closure(root, cycle, workflow, subject, *, verdict=None, extra=None):
    def mutate(record):
        if verdict is not None:
            record["verdict"] = verdict
        if extra:
            record.update(extra)

    cycles.closure_update(root, cycle, workflow, subject, mutate)


def _step(root, run_id, workflow, name, status, subject=""):
    return steps.store_step(
        root,
        {
            "step": {"run": run_id, "workflow": workflow, "subject": subject, "name": name,
                     "attempt": 1, "method": "tdd"},
            "status": status,
            "summary": "",
            "head": "h1",
            "data": {},
        },
        "vsdd-factory:implementer",
        "h1",
    )


def test_examples(tmp_path):
    """``rw::examples``: the cycle's closures and records, read into facts;
    nothing at all: empty lists. One project path holds a space and an
    accented character (wf-release.md 2, test support)."""
    root = make_project(tmp_path / "café projet")
    _closure(root, "c-1", "story", "S-1.01", verdict=_verdict("story", passes=2, rounds=1, outcome="converged", advisory=4))
    _closure(root, "c-1", "story", "S-1.02", verdict=_verdict("story", passes=3, rounds=2, outcome="blocked", dismissed=5))
    _closure(root, "c-1", "story", "S-1.03", verdict=_verdict("story", passes=4, rounds=3, outcome="blocked", waived=7))
    _closure(root, "c-1", "verify", "", verdict=_verdict("verify", passes=1, rounds=1, outcome="converged"))
    _closure(root, "c-1", "plan", "")  # no verdict: no row of any perimeter
    _closure(root, "c-1", "release", "", extra={"version": "1.2.3", "tag": "v1.2.3"})

    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess")
    _step(root, run["id"], "story", "implement", "blocked")
    _step(root, run["id"], "story", "test", "failed")
    _step(root, run["id"], "story", "review", "done")  # a done step is not a failure
    # Another cycle's run: its records are not this cycle's facts.
    other = runs.run_open(root, workflow="story", cycle="c-2", session="sess")
    _step(root, other["id"], "story", "implement", "blocked")
    # A decision of this cycle, and one of another cycle.
    decisions.decision_open(root, cycle="c-1", kind="merge", packet="# merge\n")
    decisions.decision_open(root, cycle="c-2", kind="merge", packet="# other\n")

    facts_row, _ = _fact_rows()
    ctx = _ctx(root, output={"ok": True, "config": {"tier_override": None, "frame": {}}})
    facts_row(ctx)
    frame = ctx.output["config"]["frame"]
    # no release decision in this world: the day is the '' of ORCH-1245
    assert frame["released"] == {"version": "1.2.3", "tag": "v1.2.3", "day": ""}
    facts = frame["retro"]
    assert facts["perimeters"] == [STORY_ROW, VERIFY_ROW]
    assert facts["runs"] == [{"workflow": "story", "count": 1}]
    assert facts["decisions"] == [{"kind": "merge", "count": 1}]
    assert facts["failures"] == [{"workflow": "story", "count": 2}]
    assert facts["not_measured"] == []

    # No closure and no record: empty lists.
    root2 = make_project(tmp_path / "empty")
    facts_row(_ctx(root2, output={"ok": True, "config": {"frame": {}}}))
    ctx2 = _ctx(root2, output={"ok": True, "config": {"frame": {}}})
    facts_row(ctx2)
    bare = ctx2.output["config"]["frame"]["retro"]
    assert bare["perimeters"] == [] and bare["runs"] == [] and bare["decisions"] == []
    assert bare["failures"] == [] and bare["spikes"] == []
    assert bare["not_measured"] == []


def test_published(tmp_path):
    """``rw::published``: both keys, one, none, a number."""
    root = make_project(tmp_path)
    from vsdd.state.surveys.row_release import published

    _closure(root, "c-1", "release", "", extra={"version": "1.2.3", "tag": "v1.2.3"})
    assert published(root, "c-1") == ("1.2.3", "v1.2.3")
    _closure(root, "c-2", "release", "", extra={"version": "1.2.3"})
    assert published(root, "c-2") == ("", "")
    _closure(root, "c-3", "release", "", extra={"version": "", "tag": ""})
    assert published(root, "c-3") == ("", "")
    _closure(root, "c-4", "release", "", extra={"version": 3, "tag": "v3"})
    assert published(root, "c-4") == ("", "")


def test_faults(monkeypatch, tmp_path):
    """``rw::faults``: a source that does not read is an empty list, its name
    in not_measured, and one line in config.notes per failing source
    (wf-release.md 5.1); nothing raised. The shape faults of 5.1 ride beside
    them, over records the closure schema would admit."""
    from vsdd.state import cycles as cycles_mod
    from vsdd.state.surveys import row_release

    root = make_project(tmp_path)
    units = root / ".factory" / "cycles" / "c-1" / "units"
    units.mkdir(parents=True, exist_ok=True)
    (units / "story.S-1.01.json").write_text("{not json", encoding="utf-8")

    # The closure source reads nothing: the record does not parse.
    read = row_release.facts(root, "c-1")
    assert read["perimeters"] == []
    assert "perimeters" in read["not_measured"]

    # A verdict with no string perimeter, and a count that is no integer.
    verdicts = [
        {"passes": 1, "rounds_used": 1, "outcome": "converged"},  # no perimeter
        {"perimeter": "story", "passes": "many", "rounds_used": 1, "outcome": "converged"},  # no count
    ]
    for verdict in verdicts:
        monkeypatch.setattr(
            cycles_mod, "closures_list", lambda root, cycle: [{"verdict": dict(verdict)}]
        )
        read = row_release.facts(root, "c-1")
        assert read["perimeters"] == []
        assert "perimeters" in read["not_measured"]

    # Each source, refusing once: its list empty, its name named, and - when
    # the row attaches the facts - one note in config.notes naming the reason.
    facts_row, _ = _fact_rows()
    for name in ("runs", "spikes", "decisions", "failures", "perimeters"):
        def boom(root, cycle, _name=name):
            raise ValueError(f"the {_name} do not read")
        monkeypatch.setitem(row_release._READERS, name, boom)
        read = row_release.facts(root, "c-1")
        assert read[name] == []
        assert name in read["not_measured"]
        ctx = _ctx(root, output={"ok": True, "config": {"tier_override": None, "frame": {}}})
        facts_row(ctx)
        notes = ctx.output["config"].get("notes", [])
        matching = [note for note in notes if f"the release facts: {name} did not read:" in note]
        assert matching, f"{name}: no note in config.notes ({notes})"
        assert "do not read" in matching[0]
        assert ctx.output["config"]["frame"]["retro"][name] == []
        monkeypatch.undo()

    # The rows survive every fault: config written whole, the facts attached,
    # a line in config.notes where config was no dict.
    ctx = _ctx(root, output={"ok": True, "config": "no dict"})
    facts_row(ctx)
    assert isinstance(ctx.output["config"], dict)
    assert ctx.output["config"]["frame"]["released"] == {"version": "", "tag": "", "day": ""}
    assert any("facts" in str(note) for note in ctx.output["config"].get("notes", []))


def test_spikes_real(tmp_path):
    """``rw::spikes_real``: a real ledger entry counted under its run's cycle,
    another cycle's not."""
    from tests.unit import test_registers_spikes_support as sup

    root = make_project(tmp_path)
    mine = runs.run_open(root, workflow="story", cycle="c-1", session="sess")
    other = runs.run_open(root, workflow="story", cycle="c-2", session="sess")
    key = "story/S-9.01/implement.1"
    sup.needs_spike_step(root, mine["id"], key, "does the fold hold?")
    sup.needs_spike_step(root, other["id"], key, "does the fold hold the other way?")
    env = sup.marker_for(root)
    code, reply = sup.spike(root, "spike", "open", "--run", mine["id"], "--step", key, "--json", environ=env)
    assert code == 0, reply
    code2, reply2 = sup.spike(root, "spike", "open", "--run", other["id"], "--step", key, "--json", environ=env)
    assert code2 == 0, reply2

    from vsdd.state.surveys.row_release import facts

    read = facts(root, "c-1")
    assert read["spikes"] == [{"verdict": "", "count": 1}]
    assert "spikes" not in read["not_measured"]

    # A second cycle's entry is not counted under the first cycle.
    read = facts(root, "c-1")
    assert read["spikes"] == [{"verdict": "", "count": 1}]
    other_read = facts(root, "c-2")
    assert other_read["spikes"] == [{"verdict": "", "count": 1}]


def test_other_frames(tmp_path):
    """``rw::other_frames``: a plan frame's ctx untouched, and the rows return
    at once in any frame but release. The plan-frame project holds a published
    release closure, so a dropped frame test of ``published_row`` is caught."""
    root = make_project(tmp_path)
    _closure(root, "c-1", "release", "", extra={"version": "1.2.3", "tag": "v1.2.3"})
    facts_row, published_row = _fact_rows()
    output = {"ok": True, "config": {"frame": {}}}
    facts_row(_ctx(root, frame=PLAN_FRAME, output=output))
    assert output["config"]["frame"] == {}
    assessed = {"decision": {"kind": "merge", "unit": "S-1.01", "detail": "stuck"}, "stuck": 0}
    published_row(_ctx(root, frame=PLAN_FRAME, assessed=assessed))
    assert assessed["decision"] is not None

    # The real survey plan through bin/vsdd holds no retro: whatever the tool
    # answers over a plain project, its frame carries no facts. The call
    # carries a judged caller, in the form the suite's other real-survey
    # tests use, so the answer is the tool's own and not the script-origin
    # refusal a call with no verdict earns (widen-origin-refusals-r3-C1-2).
    import os
    import subprocess

    from tests.unit.caller_markers import write as write_caller_marker

    bin_vsdd = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"
    proc = subprocess.run(
        [str(bin_vsdd), "-C", str(root), "survey", "plan", "--json"],
        capture_output=True, text=True, timeout=300,
        env={"HOME": str(tmp_path), "PATH": os.environ["PATH"],
             "VSDD_CALLER": write_caller_marker(root, session_id="sess-rel-rows")},
    )
    assert proc.stdout.strip(), proc.stderr
    answer = json.loads(proc.stdout)
    assert "frame" in answer["config"], answer
    assert "[origin/" not in json.dumps(answer), answer
    # the frame is what carries no retro; the answer whole is read too, with
    # the path spellings it carries masked away — the plugin's root and the
    # project's own, given and resolved, since either may spell the word in
    # any tree whose name holds it — so a notes line or a config key outside
    # the frame that says "retro" is caught as well (fix-release-retro-day-C1-2)
    text = json.dumps(answer)
    for spelling in (str(NEXT), os.path.realpath(str(NEXT)),
                     str(tmp_path), os.path.realpath(str(tmp_path))):
        text = text.replace(spelling, "")
    assert "retro" not in text, answer
    assert "retro" not in json.dumps(answer["config"]["frame"]), answer


def test_assess_row(tmp_path):
    """``rw::assess_row``: published, the decision assess named is dropped;
    not published, an unreadable closure, a plan frame, assessed no dict:
    untouched. The stuck case is the record ``outcome.assess`` builds for a
    stuck unit: a ``blocked`` decision whose reason is ``stuck``."""
    _, published_row = _fact_rows()
    root = make_project(tmp_path)
    _closure(root, "c-1", "release", "", extra={"version": "1.2.3", "tag": "v1.2.3"})

    def blocked_record(unit, reason):
        return {
            "kind": "blocked",
            "unit": unit,
            "detail": {"id": f"blocked.{unit}", "reason": reason,
                       "summary": f"step: {reason}", "detail": reason},
        }

    blocked = {"decision": blocked_record("S-1.01", "conflict"), "stuck": 0}
    ctx = _ctx(root, assessed=json.loads(json.dumps(blocked)))
    published_row(ctx)
    assert ctx.assessed["decision"] is None

    # The stuck unit's own decision: published, dropped with the rest.
    stuck = {"decision": blocked_record("release", "stuck"), "stuck": 2}
    ctx_stuck = _ctx(root, assessed=json.loads(json.dumps(stuck)))
    published_row(ctx_stuck)
    assert ctx_stuck.assessed["decision"] is None

    # No decision named, only the stuck count: nothing to drop.
    counted = {"decision": None, "stuck": 2}
    ctx2 = _ctx(root, assessed=dict(counted))
    published_row(ctx2)
    assert ctx2.assessed == counted

    # Not published: the decision stands.
    root2 = make_project(tmp_path / "closed")
    _closure(root2, "c-1", "release", "", extra={"version": "1.2.3"})
    ctx3 = _ctx(root2, assessed=json.loads(json.dumps(blocked)))
    published_row(ctx3)
    assert ctx3.assessed["decision"] is not None

    # An unreadable release closure: the row changes nothing.
    root3 = make_project(tmp_path / "broken")
    units = root3 / ".factory" / "cycles" / "c-1" / "units"
    units.mkdir(parents=True, exist_ok=True)
    (units / "release.json").write_text("{not json", encoding="utf-8")
    ctx4 = _ctx(root3, assessed=json.loads(json.dumps(blocked)))
    published_row(ctx4)
    assert ctx4.assessed["decision"] is not None

    # Assessed no dict: untouched, never raised.
    ctx5 = _ctx(root, assessed=None)
    published_row(ctx5)  # no assessed attribute at all
    ctx6 = _ctx(root, assessed="no dict")
    published_row(ctx6)
    assert ctx6.assessed == "no dict"
