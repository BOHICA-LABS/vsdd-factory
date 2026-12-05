"""ORCH-546 (fix-wave-descoped-pending): the wave gate reads the survey's
descope. A story the wave's survey has descoped is not pending: the gate
measures the wave with the delivered stories alone, the round is written and
the wave closes at the checkpoint by the survey's own close rule. A rejected
decision whose story the survey has not yet descoped stays pending (the
landed meanwhile, ``test_gate_wave_settle.py::test_rejected_pending``); a
closure that cannot be read is never measured past.

Every gate call runs through the real dispatcher (``vsdd gate wave``,
``vsdd survey wave``, ``vsdd checkpoint wave``, ``vsdd decide``) with the
schedule stood in, as ``test_gate_wave_cli.py`` arranges it; the verdict of
the wave close is stood in with the survey-build builder
(:func:`survey_build_project.stand_verdict`), as ``test_wave_close`` does.
"""

import json
import pytest
import subprocess
import sys
import time
import types

from tests.unit import gate_project, survey_build_project as sbp
from tests.unit import wave_project
from tests.unit.gate_project import STORY
from vsdd.cli import dispatch
from vsdd.gates import gate_wave

GOOD = gate_project.BLADE_FIXED
SECOND = "S-9.02"
THIRD = "S-9.03"


def _head(ns) -> str:
    return subprocess.run(["git", "rev-parse", "develop"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()


def _cli(ns, *argv, caller=None, person=False):
    """One real dispatch call in this process; the parsed JSON answer."""
    env = {"HOME": str(ns.root.parent)}
    if caller is not None:
        env["VSDD_CALLER"] = caller
    import io

    o, e = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.root), *argv], stdout=o, stderr=e,
                         stdin_tty=True, environ=env)
    return code, (json.loads(o.getvalue()) if o.getvalue().strip() else {}), e.getvalue()


def _caller(ns) -> str:
    from tests.unit import story_ready

    return story_ready.write_caller(ns.root)


def _age_locks(ns) -> None:
    """Make the lock entries stale (``test_gate_wave_cli._age_locks``), so
    the seeded story run's live locks do not hold the survey."""
    from datetime import datetime, timedelta, timezone
    from vsdd.state.locks import _write_entries, lock_entries

    old = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    aged = []
    for entry in lock_entries(ns.root):
        entry["taken"] = old
        entry["seen"] = old
        aged.append(entry)
    _write_entries(ns.root, aged)


def _survey(ns):
    _age_locks(ns)
    code, data, err = _cli(ns, "survey", "wave", "--json", caller=_caller(ns))
    assert code == 0, (data, err)
    return data


def _gate(ns, run_id):
    """The real ``vsdd gate wave`` on the wave run: the first call starts the
    job and answers pending, the loop collects the final answer."""
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        first = _gate_once(ns, run_id, wait="0")
        deadline = time.monotonic() + 120
        final = first
        while final.get("state") == "pending" and time.monotonic() < deadline:
            time.sleep(1)
            final = _gate_once(ns, run_id, wait="30")
        return final
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def _gate_once(ns, run_id, *, wait):
    code, data, err = _cli(ns, "gate", "wave", "--wave", ns.wave,
                           "--run", run_id, "--settle", "--wait", wait,
                           "--json", caller=_caller(ns))
    assert code in (0, 1), (code, data, err)
    return data


def _closure_of(ns, story):
    from vsdd.state.cycles import closure_read

    return closure_read(ns.root, ns.cycle, "story", story) or {}


def _make(tmp_path, name, kinds, *, delivered=True):
    """The wave of two stories: ``STORY`` delivered, the other story blocked
    on a decision of each kind in ``kinds``; the commands configured as
    ``test_gate_wave_cli._ready`` does."""
    stories = [STORY, SECOND][: 1 + len(kinds)] if delivered else [SECOND, THIRD]
    ns = wave_project.make(tmp_path / name, stories)
    if delivered:
        wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD})
    wave_project.set_keys(ns.root, "commands", build="true", lint="true",
                          test_report="junit:build/junit.xml")
    undelivered = stories[1:] if delivered else stories
    for story, kind in zip(undelivered, kinds):
        from vsdd.state.decisions import BLOCKED_REASONS, decision_open

        if kind == "blocked":
            decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                          packet=f"# blocked {story}\n\nWaiting.\n",
                          subject=story, reason=BLOCKED_REASONS[0])
        else:
            decision_open(ns.root, cycle=ns.cycle, kind=kind, subject=story,
                          packet=f"# {kind} {story}\n")
    return ns


def _decide_descope(ns, kind, story):
    """The person settles the decision through the real command."""
    choice = "reject" if kind == "merge" else "descope"
    code, data, err = _cli(ns, "decide", f"{kind}.{story}", choice,
                           "--", "not wanted", person=True)
    assert code == 0, (data, err)
    assert (data.get("decision") or {}).get("status") == "rejected", data


def _stand_wave_verdict(monkeypatch, ns):
    """The survey's own builders (``survey_build_project``): the wave verdict
    converged at the integration head, as ``test_wave_close`` stands it."""
    from vsdd.state import verdicts as verdicts_mod

    head = _head(ns)
    real = verdicts_mod.verdict
    verdict = {"perimeter": "wave", "subject": ns.wave, "head": head,
               "passes": 1, "rounds_used": 1, "outcome": "converged",
               "reason": "clean", "blocking": [], "advisory": [],
               "deferred": [], "dismissed": [], "coverage_missing": []}

    def stand(project, subject, workflow="story", waivers_from=""):
        if workflow == "wave":
            return dict(verdict, subject=subject)
        return real(project, subject, workflow=workflow, waivers_from=waivers_from)

    sbp.stand_verdict(monkeypatch, stand)


def test_descoped_story_is_not_pending_and_the_wave_closes(tmp_path, monkeypatch):
    """The leg's case: the decision settled ``descope``, the survey's descope
    written, the gate measures with the delivered story alone, the round is
    written and the wave closes at the checkpoint."""
    ns = _make(tmp_path, "leg", ("blocked",))
    _decide_descope(ns, "blocked", SECOND)

    # the meanwhile (the landed test_rejected_pending): no survey yet, the
    # story stays pending
    final = _gate(ns, ns.run)
    assert final.get("passed") is False, final
    assert final.get("pending") == [SECOND], final

    # the survey descopes: the closure says so, the units list is empty
    survey = _survey(ns)
    closure = _closure_of(ns, SECOND)
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.{SECOND}@{ns.cycle}", closure
    assert survey.get("units") == [], survey

    # the gate measures the wave with the delivered story alone
    final = _gate(ns, survey["run_id"])
    assert final.get("passed") is True, (final.get("error"), final.get("pending"))
    assert final.get("pending") in (None, []), final
    assert [one["id"] for one in final.get("stories", [])] == [STORY], final
    rounds = gate_wave.review_rounds(ns.root, ns.wave)
    assert rounds and rounds[-1].get("passed") is True, rounds
    assert rounds[-1].get("sha") == _head(ns), rounds

    # the wave's checkpoint closes the wave (the survey's close rule)
    _stand_wave_verdict(monkeypatch, ns)
    code, data, err = _cli(ns, "checkpoint", "wave", "--run", survey["run_id"],
                           "--json", caller=_caller(ns))
    assert data.get("status") in ("done", "needs_human"), (data, err)
    from vsdd.state.cycles import closure_read

    wave_closure = closure_read(ns.root, ns.cycle, "wave", ns.wave) or {}
    assert wave_closure.get("state") == "closed", wave_closure

    # the next survey of the cycle no longer names the wave open
    _age_locks(ns)
    code, data, err = _cli(ns, "survey", "wave", "--json", caller=_caller(ns))
    assert "no wave of the plan closure is open" in (err + str(data.get("error", ""))), \
        (code, data, err)


def test_rejected_decision_before_the_survey_stays_pending(tmp_path):
    """The meanwhile holds beside the fix: a rejected decision whose story
    the survey has not yet descoped is pending, and nothing is measured."""
    ns = _make(tmp_path, "meanwhile", ("blocked",))
    _decide_descope(ns, "blocked", SECOND)
    final = _gate(ns, ns.run)
    assert final.get("passed") is False, final
    assert final.get("pending") == [SECOND], final
    assert final.get("error") == f"stories not yet delivered: {SECOND}", final
    assert not (ns.root / ".factory" / "local" / "evidence" / ns.wave).exists()


def test_wave_whose_every_story_is_descoped(tmp_path):
    """No delivered story at all, every story descoped: the wave is measured
    with none, the integration head its own base."""
    ns = _make(tmp_path, "every", ("blocked", "blocked"), delivered=False)
    _decide_descope(ns, "blocked", SECOND)
    _decide_descope(ns, "blocked", THIRD)
    survey = _survey(ns)
    assert _closure_of(ns, SECOND).get("descoped")
    assert _closure_of(ns, THIRD).get("descoped")
    final = _gate(ns, survey["run_id"])
    assert final.get("pending") in (None, []), final
    assert final.get("passed") is True, (final.get("error"), final.get("failures"))
    assert final.get("stories", []) == [], final


def test_descope_roads_finding_and_merge(tmp_path):
    """The survey's other roads to a descope (plan survey-build rows 7 and
    8): a rejected ``finding.<s>`` and a rejected ``merge.<s>`` close the
    story ``descoped``, and the gate measures without it."""
    for name, kind, choice in (("road-finding", "finding", "descope"),
                               ("road-merge", "merge", "reject")):
        ns = _make(tmp_path / "roots", name, (kind,))
        _decide_descope(ns, kind, SECOND)
        survey = _survey(ns)
        closure = _closure_of(ns, SECOND)
        assert closure.get("descoped") == f"{kind}.{SECOND}@{ns.cycle}", closure
        final = _gate(ns, survey["run_id"])
        assert final.get("passed") is True, (name, final.get("error"),
                                             final.get("pending"))
        assert final.get("pending") in (None, []), final
        assert [one["id"] for one in final.get("stories", [])] == [STORY], final


def test_unreadable_closure_stays_pending(tmp_path):
    """Fail closed: a story whose closure record does not parse is named in
    a refusal (the base's own answer, ``StoreCorrupt``), never measured."""
    ns = _make(tmp_path, "corrupt", ("blocked",))
    _decide_descope(ns, "blocked", SECOND)
    survey = _survey(ns)
    from vsdd.state.cycles import closure_path

    path = closure_path(ns.root, ns.cycle, "story", SECOND)
    text = path.read_text(encoding="utf-8")
    path.write_text(text[: len(text) // 2], encoding="utf-8")  # cut mid-record
    code, final, err = _cli(ns, "gate", "wave", "--wave", ns.wave,
                            "--run", survey["run_id"], "--settle", "--json",
                            caller=_caller(ns))
    assert final.get("passed") in (False, None), final
    error = str(final.get("error", "")) + err
    assert "S-9.02" in error and "does not parse" in error, (code, final, err)
    assert not (ns.root / ".factory" / "local" / "evidence" / ns.wave).exists()


def test_descoped_reader_lets_storecorrupt_rise(tmp_path):
    """fix-wave-descoped-pending-C1-1: the reader carries no guard of its
    own. _pending's position read of the same closure raises StoreCorrupt
    before the reader is reached, so the gate answers the named refusal,
    exit 2, nothing measured; read directly on a closure cut mid-record, the
    reader raises too instead of answering a silent no."""
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import StoreCorrupt

    ns = _make(tmp_path, "reader-corrupt", ("blocked",))
    _decide_descope(ns, "blocked", SECOND)
    _survey(ns)
    path = closure_path(ns.root, ns.cycle, "story", SECOND)
    text = path.read_text(encoding="utf-8")
    path.write_text(text[: len(text) // 2], encoding="utf-8")  # cut mid-record
    with pytest.raises(StoreCorrupt):
        gate_wave._descoped(ns.root, ns.cycle, SECOND)
