"""The ``behind-flag`` leg of the story tier (plan flags-duties.md 3.5, 7;
rows ``lg``): the leg on the stand-in, the checks' order, the flag check's
paths over the stored records, the oracle of C3, the refusals of R2 and
the workflow's matrix of C4.

The stand-in is ``e2e_scripted.build_scripted_run`` -- the real survey, the
real gates, the real delivery -- whose stored green and review records a
plant completes with the ``metrics.flags`` evidence and the ``flag-off``
coverage (the shapes of flags-story's F-STAMP and the review-data schema).
No test starts a session.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.e2e import legs
from tests.e2e.probe import collect, run_checks
from tests.e2e.probes.story import NotMeasurable, _oracle, _leg_overlay, PROBE

RUN_ID = "r-scripted"
SESSION = "sess-1234-5678"
STORY = "S-1.01"

#: The ``metrics.flags`` evidence of a passing green (flags-story's F-STAMP,
#: the shape its ``evidence`` answers, every key on every path).
FLAGS_EVIDENCE = {
    "settings": {},
    "key": "median",
    "change": "enable",
    "states": {"on": 3, "off": 2, "default": 1},
    "moved": [],
    "moved_n": 0,
    "back": [],
    "back_n": 0,
    "missing": [],
    "missing_n": 0,
    "not_a_flag": [],
    "not_a_flag_n": 0,
    "withdraw": False,
    "reads": {"added": 1, "unkeyed": 0, "fallback_unmeasured": 0},
    "on_suite": {"ran": 1, "tests": 6, "failed": 0, "left_out": 0, "moved_passing": 0},
    "unmeasured": [],
}


def _flags_evidence(**changes) -> dict:
    evidence = json.loads(json.dumps(FLAGS_EVIDENCE))
    evidence.update(changes)
    return evidence


def _names(results) -> list[str]:
    return [one.name for one in results]


# --------------------------------------------------------------------------
# lg::stand_in -- the leg on the stand-in


def _plant_flag_evidence(project: Path, run: str, head: str) -> None:
    """The green entry's ``metrics.flags`` and the review's
    ``flag-off:median`` coverage, stored the way F-STAMP and the review
    step leave them. The run has ended at the checkpoint, so the records
    are written through the store's own writer at the store's own paths,
    cloning the stored green record -- the gate result it closes is the
    real one, and the evidence goes into that ENTRY (WR-flags-duties-2:
    the step-result schema's gate-result objects carry ``metrics``; the
    step record has none of its own) -- and the stored review record,
    whose coverage gains the flag-off entry."""
    import copy

    from vsdd.events import EventLog
    from vsdd.state.steps import STEP_CAP, _literal_segment, steps_dir, steps_list
    from vsdd.state.store import write_record

    def stored(name):
        matches = [
            record for record in steps_list(project)
            if str((record.get("step") or {}).get("name", "")) == name
        ]
        assert matches, name
        return copy.deepcopy(matches[0])

    green = stored("implement")
    green["step"]["name"] = "flag-evidence"
    green["summary"] = "the flags evidence"
    green.pop("metrics", None)
    for entry in green.get("gates") or []:
        if entry.get("gate") == "green" and entry.get("passed") is True:
            metrics = dict(entry.get("metrics") or {})
            metrics["flags"] = _flags_evidence()
            entry["metrics"] = metrics

    review = stored("review-a-l1-p1")
    review["step"]["name"] = "review-flag"
    review["data"] = dict(review.get("data") or {})
    review["data"]["coverage"] = list(review["data"].get("coverage") or []) + [
        {"item": "flag-off:median", "state": "checked", "note": ""},
    ]

    for record, agent_id in ((green, "a-impl"), (review, "a-review")):
        record["agent_id"] = agent_id
        path = (
            steps_dir(project, run)
            / "story"
            / _literal_segment(STORY)
            / f'{record["step"]["name"]}.1.json'
        )
        write_record(path, record, cap=STEP_CAP, schema="step-record")

    log = EventLog(project / ".factory" / "local" / "events", SESSION)
    log.log("step.recorded", "info", run=run, workflow="story", subject=STORY,
            name="flag-evidence", attempt=1)
    log.log("step.recorded", "info", run=run, workflow="story", subject=STORY,
            name="review-flag", attempt=1)


def test_stand_in(tmp_path):
    """The behind-flag leg over the stand-in: the leg's own check passes
    once the green carries the flags evidence and the review accounts for
    the flag-off state, and the origin driver's check stands last."""
    from tests.e2e import flag_leg
    from tests.unit import e2e_scripted

    built = e2e_scripted.build_scripted_run(tmp_path / "run")
    record = json.loads((built.run_dir / "run.json").read_text())
    record["leg"] = {"mode": "local", "kill": "", "slow_gate": 0.0,
                     "spikes": "none", "holdout": False,
                     "overlay": "story-behind-flag"}
    (built.run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")

    # Before the plant: the check cannot measure, and it says what is
    # missing (5.1).
    before = flag_leg.check_flag_story(collect(built.run_dir))
    assert before.ok is False and "not measurable" in before.text, before

    _plant_flag_evidence(built.project, built.run, built.head)

    probe = legs.probe_for("behind-flag", built.run_dir)
    results = run_checks(collect(built.run_dir), probe.checks)
    names = _names(results)
    assert "flag_story" in names, names
    assert names[-1] == "origin_driver", names
    assert names[-2] == "flag_story", names
    verdict = [one for one in results if one.name == "flag_story"][0]
    assert verdict.ok is True, verdict
    assert verdict.group == "enforceable", verdict
    assert "flag-off:median" in verdict.text, verdict


# --------------------------------------------------------------------------
# lg::probe -- the checks' order (C1, OP5's check last)


def test_probe_keeps_the_origin_check_last():
    """``probe_for("behind-flag")`` is the story probe with the flag check
    between its checks and the origin driver's, which stays last."""
    from tests.e2e import flag_leg
    from tests.e2e import origin_driver

    probe = legs.probe_for("behind-flag", Path(
        __file__))
    assert probe.allowed_tools == PROBE.allowed_tools
    assert probe.env == PROBE.env
    checks = probe.checks
    assert checks[-1] == origin_driver.check_origin_driver
    assert checks[-2] == flag_leg.check_flag_story
    assert checks[:-2] == list(PROBE.checks)
    # Any other named leg gains no flag check; the default leg is PROBE's
    # own list, which no named leg's check changes.
    for other in ("plain", "gate11"):
        assert legs.probe_for(other, Path(__file__)).checks[-1] == (
            origin_driver.check_origin_driver
        )
        assert flag_leg.check_flag_story not in legs.probe_for(
            other, Path(__file__)).checks
    assert legs.probe_for("", Path(__file__)).checks == list(PROBE.checks)


# --------------------------------------------------------------------------
# lg::check -- the flag check's paths (5.1)


def _evidence_with(records, tmp_path: Path):
    project = tmp_path / "proj"
    project.mkdir(parents=True, exist_ok=True)
    import vsdd.state.steps as steps_module

    holder = SimpleNamespace(project=project)
    real = steps_module.steps_list
    steps_module.steps_list = lambda *a, **kw: records
    try:
        from tests.e2e import flag_leg

        return flag_leg.check_flag_story(holder)
    finally:
        steps_module.steps_list = real


def _green_record(metrics=None, *, sha="0" * 40, name="implement") -> dict:
    """A step record whose passing green ENTRY carries the flags evidence
    (WR-flags-duties-2: the gate-result object holds `metrics`; the step
    record has none of its own)."""
    entry = {"gate": "green", "passed": True, "sha": sha}
    if metrics is not None:
        entry["metrics"] = {"flags": metrics}
    record = {
        "step": {"run": RUN_ID, "workflow": "story", "name": name,
                 "subject": STORY, "attempt": 1, "method": "implement",
                 "loop": 1, "pass": 1},
        "status": "done", "summary": "s", "head": sha,
        "data": {}, "gates": [entry],
    }
    return record


def _review_record(coverage, *, name="review-a") -> dict:
    return {
        "step": {"run": RUN_ID, "workflow": "story", "name": name,
                 "subject": STORY, "attempt": 1, "method": "review-story-diff",
                 "loop": 1, "pass": 1},
        "status": "done", "summary": "s", "head": "0" * 40,
        "data": {"reviewed_sha": "0" * 40, "findings": [], "claim_checks": [],
                 "coverage": coverage},
    }


def test_check_paths(tmp_path):
    """The check's every miss names what it could not measure, and the
    whole evidence passes: no record; no ``metrics.flags``; only a
    record-level metrics; a foreign key; a state empty, a list, a number,
    a bool, a missing key; no on-suite; no review account."""
    # No passing green at all.
    missed = _evidence_with([], tmp_path)
    assert missed.ok is False and missed.counted, missed
    assert "no passing green" in missed.text, missed

    # A passing green without the flags evidence.
    missed = _evidence_with([_green_record()], tmp_path)
    assert missed.ok is False and "no flags evidence" in missed.text, missed

    # Only a record-level metrics (a shape no writer produces,
    # WR-flags-duties-2): not measurable.
    record = _green_record()
    record["metrics"] = {"flags": _flags_evidence()}
    missed = _evidence_with([record], tmp_path)
    assert missed.ok is False and "no flags evidence" in missed.text, missed

    # A foreign key.
    missed = _evidence_with(
        [_green_record(_flags_evidence(key="other")), ], tmp_path)
    assert missed.ok is False and "key 'other'" in missed.text, missed

    # States missing, not a mapping, a key absent, empty, zero, a bool:
    # not measurable (5.1; WR-flags-duties-4). The review account stands
    # in every case here, so the states shape is the only possible miss:
    # a whole-`states` list or number -- one measured state standing for
    # three nobody measured -- cannot slip through as a pass.
    reviewed = _review_record(
        [{"item": "flag-off:median", "state": "checked", "note": ""}])
    for broken in (None, [], ["on"], 5, True,
                   {"on": 3, "off": 2}, {"on": 0, "off": 2, "default": 1},
                   {"on": [], "off": [1], "default": [2]},
                   {"on": True, "off": True, "default": True}):
        missed = _evidence_with(
            [_green_record(_flags_evidence(states=broken)), reviewed], tmp_path)
        assert missed.ok is False, (broken, missed)
        assert "not measurable" in missed.text, missed
        assert "states" in missed.text, (broken, missed)
    missed = _evidence_with(
        [_green_record(_flags_evidence(states=0)), reviewed], tmp_path)
    assert missed.ok is False and "not measurable" in missed.text, missed

    # The on-suite did not run.
    missed = _evidence_with([_green_record(_flags_evidence(
        on_suite={"ran": 0, "tests": 6, "failed": 0}))], tmp_path)
    assert missed.ok is False and "on-suite did not run" in missed.text, missed

    # No review record marks the flag-off state checked.
    missed = _evidence_with(
        [_green_record(_flags_evidence()),
         _review_record([{"item": "flag-off:median", "state": "skipped",
                          "note": ""}])],
        tmp_path)
    assert missed.ok is False and "flag-off:median" in missed.text, missed

    # The whole evidence: ok.
    ok = _evidence_with(
        [_green_record(_flags_evidence()),
         _review_record([{"item": "flag-off:median", "state": "checked",
                          "note": ""}])],
        tmp_path)
    assert ok.ok is True, ok
    assert ok.group == "enforceable", ok


# --------------------------------------------------------------------------
# lg::oracle -- C3: the run record's leg.overlay picks the oracle


def test_oracle_of_the_leg(tmp_path):
    """No key and ``""`` pick ``story-ready``; ``story-behind-flag`` picks
    its own; anything else -- an edited ``run.json``'s ``../x``, or
    ``holdout`` -- raises ``NotMeasurable``, a failed check: no oracle file
    is run for a name no overlay holds."""
    from tests.e2e.probes import story as story_probe

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    evidence = SimpleNamespace(run_dir=run_dir)
    story_oracle = story_probe.OVERLAY / "oracle.py"
    flag_oracle = story_probe.OVERLAY.parent / "story-behind-flag" / "oracle.py"

    (run_dir / "run.json").write_text("{}", encoding="utf-8")
    assert _leg_overlay(evidence) == "story-ready"
    assert _oracle(evidence) == story_oracle

    (run_dir / "run.json").write_text(json.dumps(
        {"leg": {"overlay": ""}}), encoding="utf-8")
    assert _leg_overlay(evidence) == "story-ready"

    (run_dir / "run.json").write_text(json.dumps(
        {"leg": {"overlay": "story-behind-flag"}}), encoding="utf-8")
    assert _leg_overlay(evidence) == "story-behind-flag"
    assert _oracle(evidence) == flag_oracle
    assert flag_oracle.is_file(), flag_oracle

    for unknown in ("../x", "holdout", "story-ready/../../escape"):
        (run_dir / "run.json").write_text(json.dumps(
            {"leg": {"overlay": unknown}}), encoding="utf-8")
        with pytest.raises(NotMeasurable) as excinfo:
            _leg_overlay(evidence)
        assert f"unknown overlay {unknown}" in str(excinfo.value), excinfo.value
        # the failed check form: run_checks hears the raise, never a crash
        results = run_checks(evidence, [story_probe.check_integration_holds_change])
        assert results[0].ok is False and "not measurable" in results[0].text, results


# --------------------------------------------------------------------------
# lg::refusals -- R2's rows, and the refused load through RN's main


def test_refusals(tmp_path, monkeypatch, capsys):
    """R2: an unknown overlay names the remedy -- and its remedy runs; the
    overlay rides alone; a resume under another overlay is refused; and a
    refused flag load answers through ``run.py``'s ``main`` -- one
    ``load:`` line, exit 2, no traceback. The driver runs with a stand-in
    ``claude`` and its own claude home (WR-flags-duties-3): the test holds
    on a machine with no ``claude`` on PATH, and the stand-in's log names
    every call, so a regression that starts a session from a unit test is
    a red here, never a real session."""
    from types import SimpleNamespace as NS

    fresh = tmp_path / "fresh"
    fresh.mkdir()

    def args(**kw):
        values = {"mode": "", "kill": "", "slow_gate": 0.0, "spikes": "none",
                  "holdout": False, "overlay": ""}
        values.update(kw)
        return NS(**values)

    # The unknown overlay's row names its remedy, word for word.
    problems = legs.refusals(args(overlay="nope"), fresh)
    assert any(p == "unknown overlay 'nope': pass --overlay story-behind-flag, "
               "or none for story-ready" for p in problems), problems

    # The overlay rides alone (R2's second row).
    problems = legs.refusals(args(overlay="story-behind-flag", kill="boundary"), fresh)
    assert any("--overlay rides alone" in p for p in problems), problems
    problems = legs.refusals(args(overlay="story-behind-flag", mode="pr"), fresh)
    assert any("--overlay rides alone" in p for p in problems), problems

    # The leg's own values refuse nothing on a fresh run.
    assert legs.refusals(args(overlay="story-behind-flag"), fresh) == []

    # The unknown-mode refusal's remedy runs under --overlay too
    # (WR-flags-duties-11): the mode the remedy spells is the leg's own.
    assert legs.refusals(args(overlay="story-behind-flag", mode="local"), fresh) == []

    # A resume under another overlay: the run's leg is the stored one.
    resumed = tmp_path / "resumed"
    resumed.mkdir()
    (resumed / "run.json").write_text(json.dumps(
        {"attempts": [{"n": 1}], "leg": {"mode": "local", "kill": "",
                                         "slow_gate": 0.0, "spikes": "none",
                                         "holdout": False, "overlay": ""}}),
        encoding="utf-8")
    problems = legs.refusals(args(overlay="story-behind-flag"), resumed)
    assert any("a resume under another leg is refused" in p for p in problems), problems
    # ...and a bare resume takes the stored leg.
    assert legs.refusals(args(), resumed) == []

    # The refused flag load through RN's main (WG6-duties-12): the loader
    # raises the fixture loader's own classes and defines none, so the
    # driver's _load_problems catches them -- one `load:` line, no
    # traceback. A real load fails at the flags step here (a fill that
    # refuses), a step only the flag layer owns.
    #
    # The stand-in (WR-flags-duties-3): a wrapper that logs every call,
    # then delegates to the driver tests' fake claude -- `--version`
    # answers at the roster's floor, anything deeper records a call no
    # unit test may make.
    from tests.e2e import run as run_module
    from tests.unit.test_e2e_probe import FAKE as FAKE_CLAUDE
    from vsdd.flags import fill as fill_module

    home = tmp_path / "claude-home"
    home.mkdir()
    caller_home = tmp_path / "caller-home"
    caller_home.mkdir()
    monkeypatch.setenv("HOME", str(caller_home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    calls = tmp_path / "claude-calls.log"
    standin = tmp_path / "claude-standin.sh"
    standin.write_text(
        "#!/bin/sh\n"
        f'printf \'%s\\n\' "$*" >> "{calls}"\n'
        f'exec "{sys.executable}" -B "{FAKE_CLAUDE}" "$@"\n',
        encoding="utf-8",
    )
    standin.chmod(0o755)

    def main_argv(directory):
        return ["--dir", str(directory), "--overlay", "story-behind-flag",
                "--claude", str(standin), "--claude-home", str(home)]

    def refused_fill(root, *, now=None):
        return {"state": "refused", "error": "the store is busy"}

    monkeypatch.setattr(fill_module, "fill", refused_fill)
    code = run_module.main(main_argv(tmp_path / "loaded"))
    # A load problem is a refusal row: the driver answers exit 2 with the
    # loader's own `load:` line (S6R-first-run-4).
    assert code == 2, code
    err = capsys.readouterr().err
    assert "load: flags: the store is busy" in err, err
    assert "Traceback" not in err, err

    # A real refusal on the leg's own path: a used directory, before the
    # session, no traceback.
    monkeypatch.undo()
    monkeypatch.setenv("HOME", str(caller_home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    used = tmp_path / "used"
    used.mkdir()
    (used / "taken.txt").write_text("x", encoding="utf-8")
    assert run_module.main(main_argv(used)) == 2
    err = capsys.readouterr().err
    assert "the directory is not empty" in err, err
    assert "Traceback" not in err, err

    # No call beyond the version probe: a unit test starts no session
    # (WR-flags-duties-3).
    logged = (calls.read_text(encoding="utf-8").splitlines()
              if calls.is_file() else [])
    deeper = [line for line in logged if not line.startswith("--version")]
    assert logged, "the stand-in heard no call: the driver never answered the roster"
    assert not deeper, deeper


# --------------------------------------------------------------------------
# lg::matrix -- C4: the workflow's matrix is the built legs


def test_matrix_carries_the_leg():
    """C4: the story job's matrix lists every built leg, ``behind-flag`` and
    ``team`` among them, and stays one row a leg -- what `tier.py --list-legs`
    prints. Other jobs carry their own matrices; the story job's is the one
    that reads the built legs. The two pins below hold all eight names in
    their order: the last two places (``behind-flag``, then ``team``, the leg
    the team proof added) and the first six."""
    workflow = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "e2e.yml"
    lines = [
        one.strip() for one in workflow.read_text(encoding="utf-8").splitlines()
        if one.strip().startswith("leg:")
    ]
    matrices = [
        [name.strip() for name in one[len("leg:"):].strip().strip("[]").split(",")]
        for one in lines
    ]
    assert [one for one in matrices if "behind-flag" in one] == [list(legs.LEGS)], (
        matrices, legs.LEGS)
    story_matrix = [one for one in matrices if "behind-flag" in one][0]
    assert story_matrix[-2:] == ["behind-flag", "team"]
    assert story_matrix[: len(legs.LEGS) - 2] == [
        "plain", "boundary", "midstep", "pr", "ciwait", "gate11",
    ]


def test_list_legs_covers_the_leg(capsys):
    """The tier's --list-legs and LEGS agree: the workflow's matrix test
    reads the same list."""
    from tests.e2e import tier

    assert tier.main(["--list-legs"]) == 0
    printed = capsys.readouterr().out.split()
    assert tuple(printed) == legs.LEGS


# --------------------------------------------------------------------------
# lg::old_records -- a five-key leg record reads


def test_old_records(tmp_path):
    """A run.json whose leg record carries the five keys and no overlay --
    every record written before this leg -- reads as the default leg; a
    six-key record reads as ``behind-flag``; and a parsed command line with
    no ``--overlay`` attribute at all reads as the empty overlay."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps(
        {"leg": {"mode": "local", "kill": "", "slow_gate": 0.0,
                 "spikes": "none", "holdout": False}}), encoding="utf-8")
    assert legs.stored(run_dir) == ""

    (run_dir / "run.json").write_text(json.dumps(
        {"leg": {"mode": "local", "kill": "", "slow_gate": 0.0,
                 "spikes": "none", "holdout": False,
                 "overlay": "story-behind-flag"}}), encoding="utf-8")
    assert legs.stored(run_dir) == "behind-flag"

    bare = SimpleNamespace(mode="", kill="", slow_gate=0.0, spikes="none",
                           holdout=False)
    assert legs.values_of(bare)["overlay"] == ""
    assert legs.leg_of(**legs.values_of(bare)) == ""


# --------------------------------------------------------------------------
# The knot of the flag record's default, cut (WB-flags-duties-1, ORCH-360)


def test_wb_flags_duties_1_a_boolean_default_is_writable_and_parseable():
    """The knot of the flag record's ``default`` and how it was cut. The
    artifact write judge, through the registry's ``[flag.frontmatter]
    default`` cell, takes a string and refuses a bare boolean; F-REQUIRE
    refuses a story's flag whose type is not boolean; and F-RECORD
    (``flags.plan_checks._parses_as``) once needed a boolean default to
    BE a boolean, so no record of a story behind a boolean flag could be
    written. ORCH-360 cut it in the reader: the cell stays ``str?``, the
    record carries the text of the two words, and F-RECORD parses that
    text as the boolean it names. Shown on the real cell, the real reader
    and the overlay's own record."""
    from vsdd.flags.plan_checks import _parses_as
    from vsdd.state import artifacts

    registry_cell = artifacts.registry().kinds["flag"].fm_spec["default"]
    assert registry_cell == "str?", registry_cell
    # The judge takes the text of the two words...
    assert artifacts._type_problem(registry_cell, "false", "default") is None
    # ...which F-RECORD parses as the boolean it names...
    assert _parses_as("boolean", "false") is True
    # ...while the bare boolean is still refused by the judge, in its words,
    problem = artifacts._type_problem(registry_cell, False, "default")
    assert problem is not None and "default must be a string" in problem, problem
    # and F-RECORD takes a parsed boolean as before.
    assert _parses_as("boolean", False) is True
    # The overlay's record carries the form all three rules accept.
    record = (Path(legs.__file__).resolve().parent / "fixtures"
              / "story-behind-flag" / "factory" / "stories" / "flags"
              / "median.md").read_text(encoding="utf-8")
    assert 'type: boolean\ndefault: "false"\n' in record
